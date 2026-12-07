//! Durable, profile-authorized task board for the Vonix Agent Team.
//!
//! The board is runtime state, not configuration or a second agent registry.
//! It is resolved from the canonical `Config.data_dir` supplied by the caller,
//! and actor capabilities are resolved from the active agent's existing risk
//! profile. Every mutation reloads the file and publishes an atomic replacement
//! so a restart observes the same board without keeping a stale policy snapshot.

use anyhow::{Context, Result, bail};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fs::{self, OpenOptions};
use std::io::Write as _;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use zeroclaw_config::schema::Config;

pub const BOARD_DIRECTORY: &str = "vonix";
pub const BOARD_FILE: &str = "kanban.json";

// These are intentionally capability names, not tool registrations. They use
// the existing risk-profile allowlist as the canonical authorization source,
// while keeping the new board surface closed unless a profile opts in.
pub const CAP_LIST: &str = "kanban.task.list";
pub const CAP_LIST_ALL: &str = "kanban.task.list_all";
pub const CAP_ADD: &str = "kanban.task.add";
pub const CAP_READY: &str = "kanban.task.ready";
pub const CAP_CLAIM: &str = "kanban.task.claim";
pub const CAP_COMPLETE: &str = "kanban.task.complete";
pub const CAP_CHECKOFF: &str = "kanban.task.checkoff";
pub const CAP_BLOCK: &str = "kanban.task.block";
pub const CAP_UNBLOCK: &str = "kanban.task.unblock";
pub const CAP_PRESENT: &str = "kanban.task.present";
const CAP_ALL: &str = "kanban.task.*";
const SCHEMA_VERSION: u32 = 1;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "PascalCase")]
pub enum TaskState {
    Backlog,
    Ready,
    InProgress,
    InReview,
    Done,
    Blocked,
}

impl TaskState {
    #[must_use]
    pub fn parse(value: &str) -> Option<Self> {
        match value
            .trim()
            .to_ascii_lowercase()
            .replace(['-', '_', ' '], "")
            .as_str()
        {
            "backlog" => Some(Self::Backlog),
            "ready" => Some(Self::Ready),
            "inprogress" => Some(Self::InProgress),
            "inreview" => Some(Self::InReview),
            "done" => Some(Self::Done),
            "blocked" => Some(Self::Blocked),
            _ => None,
        }
    }

    #[must_use]
    pub fn label(self) -> &'static str {
        match self {
            Self::Backlog => "Backlog",
            Self::Ready => "Ready",
            Self::InProgress => "In Progress",
            Self::InReview => "In Review",
            Self::Done => "Done",
            Self::Blocked => "Blocked",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TaskAction {
    Ready,
    Claim,
    Complete,
    Checkoff,
    Block,
    Unblock,
}

impl TaskAction {
    #[must_use]
    pub fn parse(value: &str) -> Option<Self> {
        match value
            .trim()
            .to_ascii_lowercase()
            .replace(['-', '_', ' '], "")
            .as_str()
        {
            "ready" => Some(Self::Ready),
            "claim" | "claimed" => Some(Self::Claim),
            "complete" | "completed" => Some(Self::Complete),
            "checkoff" | "check" => Some(Self::Checkoff),
            "block" | "blocked" => Some(Self::Block),
            "unblock" => Some(Self::Unblock),
            _ => None,
        }
    }

    #[must_use]
    fn required_capability(self) -> &'static str {
        match self {
            Self::Ready => CAP_READY,
            Self::Claim => CAP_CLAIM,
            Self::Complete => CAP_COMPLETE,
            Self::Checkoff => CAP_CHECKOFF,
            Self::Block => CAP_BLOCK,
            Self::Unblock => CAP_UNBLOCK,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct EvidenceRecord {
    pub value: String,
    pub recorded_by: String,
    pub recorded_at: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct StateHistoryEntry {
    pub state: TaskState,
    pub changed_by: String,
    pub reason: Option<String>,
    pub timestamp: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct Task {
    pub id: String,
    pub title: String,
    pub brief: String,
    pub assignee: Option<String>,
    pub state: TaskState,
    pub created_by: String,
    #[serde(default)]
    pub evidence: Vec<EvidenceRecord>,
    pub created_at: u64,
    pub updated_at: u64,
    #[serde(default)]
    pub state_history: Vec<StateHistoryEntry>,
    #[serde(default)]
    pub blocked_reason: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct BoardPresentation {
    pub channel: String,
    pub channel_alias: String,
    pub recipient: String,
    pub thread_id: String,
    pub message_id: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq)]
pub struct BoardState {
    pub schema_version: u32,
    #[serde(default)]
    pub tasks: BTreeMap<String, Task>,
    #[serde(default)]
    pub presentation: Option<BoardPresentation>,
}

impl Default for BoardState {
    fn default() -> Self {
        Self {
            schema_version: SCHEMA_VERSION,
            tasks: BTreeMap::new(),
            presentation: None,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BoardPermissions {
    capabilities: Vec<String>,
}

impl BoardPermissions {
    #[must_use]
    pub fn from_capabilities(capabilities: impl IntoIterator<Item = String>) -> Self {
        Self {
            capabilities: capabilities.into_iter().collect(),
        }
    }

    #[must_use]
    pub fn allows(&self, capability: &str) -> bool {
        self.capabilities
            .iter()
            .any(|entry| entry == capability || entry == CAP_ALL)
    }
}

/// Resolve board capabilities from the same configured risk profile used by
/// the runtime's tool/path/approval policy. Empty `allowed_tools` remains the
/// historical unrestricted-tool value, but it grants no board capability: a
/// new external surface is closed unless explicitly named.
pub fn permissions_for_agent(config: &Config, agent_alias: &str) -> Result<BoardPermissions> {
    let agent = config
        .agents
        .get(agent_alias)
        .with_context(|| format!("agent profile `{agent_alias}` is not configured"))?;
    let risk_profile = config
        .risk_profiles
        .get(agent.risk_profile.trim())
        .with_context(|| {
            format!(
                "agent profile `{agent_alias}` names missing risk profile `{}`",
                agent.risk_profile
            )
        })?;
    Ok(BoardPermissions::from_capabilities(
        risk_profile.allowed_tools.clone(),
    ))
}

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct TaskFilter {
    pub state: Option<TaskState>,
    pub assignee: Option<String>,
    pub mine: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct NewTask {
    pub id: String,
    pub title: String,
    pub brief: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BoardMutation {
    pub task: Task,
    pub action: TaskAction,
}

#[derive(Debug, Clone)]
pub struct BoardStore {
    path: PathBuf,
}

impl BoardStore {
    #[must_use]
    pub fn new(data_dir: &Path) -> Self {
        Self {
            path: data_dir.join(BOARD_DIRECTORY).join(BOARD_FILE),
        }
    }

    #[must_use]
    pub fn path(&self) -> &Path {
        &self.path
    }

    pub fn load(&self) -> Result<BoardState> {
        if !self.path.exists() {
            return Ok(BoardState::default());
        }
        let bytes = fs::read(&self.path)
            .with_context(|| format!("failed to read board state {}", self.path.display()))?;
        let state = serde_json::from_slice(&bytes)
            .with_context(|| format!("failed to parse board state {}", self.path.display()))?;
        Ok(state)
    }

    pub fn list(
        &self,
        actor: &str,
        permissions: &BoardPermissions,
        filter: &TaskFilter,
    ) -> Result<Vec<Task>> {
        require_capability(permissions, CAP_LIST)?;
        let state = self.load()?;
        let mut tasks = state
            .tasks
            .values()
            .filter(|task| filter.state.is_none_or(|wanted| task.state == wanted))
            .filter(|task| {
                filter
                    .assignee
                    .as_deref()
                    .is_none_or(|wanted| task.assignee.as_deref() == Some(wanted))
            })
            .filter(|task| !filter.mine || task.assignee.as_deref() == Some(actor))
            .filter(|task| {
                permissions.allows(CAP_LIST_ALL)
                    || task.assignee.as_deref() == Some(actor)
                    || task.created_by == actor
                    || task.state == TaskState::Ready
            })
            .cloned()
            .collect::<Vec<_>>();
        tasks.sort_by_key(|task| (task.created_at, task.id.clone()));
        Ok(tasks)
    }

    pub fn add(&self, actor: &str, permissions: &BoardPermissions, input: NewTask) -> Result<Task> {
        require_capability(permissions, CAP_ADD)?;
        let id = required_text("task id", &input.id)?;
        let title = required_text("task title", &input.title)?;
        let brief = required_text("task brief", &input.brief)?;
        let mut state = self.load()?;
        if state.tasks.contains_key(id) {
            bail!("task `{id}` already exists");
        }
        let now = now_secs();
        let task = Task {
            id: id.to_string(),
            title: title.to_string(),
            brief: brief.to_string(),
            assignee: None,
            state: TaskState::Backlog,
            created_by: actor.to_string(),
            evidence: Vec::new(),
            created_at: now,
            updated_at: now,
            state_history: vec![StateHistoryEntry {
                state: TaskState::Backlog,
                changed_by: actor.to_string(),
                reason: Some("task created".to_string()),
                timestamp: now,
            }],
            blocked_reason: None,
        };
        state.tasks.insert(task.id.clone(), task.clone());
        self.write(&state)?;
        Ok(task)
    }

    pub fn transition(
        &self,
        actor: &str,
        permissions: &BoardPermissions,
        task_id: &str,
        action: TaskAction,
        evidence: Option<&str>,
        reason: Option<&str>,
    ) -> Result<BoardMutation> {
        require_capability(permissions, action.required_capability())?;
        let mut state = self.load()?;
        let task = state
            .tasks
            .get_mut(task_id.trim())
            .with_context(|| format!("task `{task_id}` was not found"))?;
        let prior = task.state;
        let now = now_secs();
        let mut transition_reason = reason.map(str::trim).filter(|value| !value.is_empty());

        match action {
            TaskAction::Ready => {
                ensure_state(task, TaskState::Backlog, action)?;
                task.state = TaskState::Ready;
            }
            TaskAction::Claim => {
                ensure_state(task, TaskState::Ready, action)?;
                task.assignee = Some(actor.to_string());
                task.state = TaskState::InProgress;
            }
            TaskAction::Complete => {
                ensure_state(task, TaskState::InProgress, action)?;
                if task.assignee.as_deref() != Some(actor) {
                    bail!(
                        "task `{task_id}` can only be completed by its assigned worker ({})",
                        task.assignee.as_deref().unwrap_or("unassigned")
                    );
                }
                let value = required_text("completion evidence", evidence.unwrap_or_default())?;
                task.evidence.push(EvidenceRecord {
                    value: value.to_string(),
                    recorded_by: actor.to_string(),
                    recorded_at: now,
                });
                task.state = TaskState::InReview;
            }
            TaskAction::Checkoff => {
                ensure_state(task, TaskState::InReview, action)?;
                let worker = task
                    .assignee
                    .as_deref()
                    .with_context(|| format!("task `{task_id}` has no worker to check off"))?;
                if worker == actor {
                    bail!("checkoff requires a different profile from worker `{worker}`");
                }
                task.state = TaskState::Done;
            }
            TaskAction::Block => {
                if task.state == TaskState::Done {
                    bail!("task `{task_id}` is Done and cannot be blocked");
                }
                let value = required_text("block reason", reason.unwrap_or_default())?;
                task.blocked_reason = Some(value.to_string());
                task.state = TaskState::Blocked;
                transition_reason = Some(value);
            }
            TaskAction::Unblock => {
                ensure_state(task, TaskState::Blocked, action)?;
                let value = required_text("unblock reason", reason.unwrap_or_default())?;
                task.blocked_reason = None;
                task.state = TaskState::Ready;
                transition_reason = Some(value);
            }
        }

        task.updated_at = now;
        let history_reason = transition_reason
            .map(ToString::to_string)
            .or_else(|| {
                (action == TaskAction::Block)
                    .then(|| task.blocked_reason.clone())
                    .flatten()
            })
            .or_else(|| (action == TaskAction::Complete).then(|| "evidence recorded".to_string()));
        task.state_history.push(StateHistoryEntry {
            state: task.state,
            changed_by: actor.to_string(),
            reason: history_reason,
            timestamp: now,
        });
        debug_assert_ne!(prior, task.state, "accepted transition must change state");
        let updated_task = task.clone();
        self.write(&state)?;
        Ok(BoardMutation {
            task: updated_task,
            action,
        })
    }

    pub fn set_presentation(&self, presentation: BoardPresentation) -> Result<()> {
        let mut state = self.load()?;
        if let Some(existing) = state.presentation.as_ref()
            && existing != &presentation
        {
            bail!(
                "board presentation is already bound to {}:{}",
                existing.channel,
                existing.thread_id
            );
        }
        state.presentation = Some(presentation);
        self.write(&state)
    }

    pub fn presentation(&self) -> Result<Option<BoardPresentation>> {
        Ok(self.load()?.presentation)
    }

    pub fn render(&self) -> Result<String> {
        Ok(render_board(&self.load()?))
    }

    fn write(&self, state: &BoardState) -> Result<()> {
        let parent = self
            .path
            .parent()
            .context("board state path has no parent directory")?;
        fs::create_dir_all(parent)
            .with_context(|| format!("failed to create board directory {}", parent.display()))?;
        let temp = parent.join(format!(".kanban.json.{}.tmp", std::process::id()));
        let bytes = serde_json::to_vec_pretty(state).context("failed to serialize board state")?;
        let mut file = OpenOptions::new()
            .create(true)
            .truncate(true)
            .write(true)
            .open(&temp)
            .with_context(|| format!("failed to open board temp file {}", temp.display()))?;
        file.write_all(&bytes)
            .with_context(|| format!("failed to write board temp file {}", temp.display()))?;
        file.sync_all()
            .with_context(|| format!("failed to sync board temp file {}", temp.display()))?;
        drop(file);
        fs::rename(&temp, &self.path).with_context(|| {
            format!(
                "failed to atomically replace board state {} with {}",
                self.path.display(),
                temp.display()
            )
        })?;
        Ok(())
    }
}

fn required_text<'a>(field: &str, value: &'a str) -> Result<&'a str> {
    let value = value.trim();
    if value.is_empty() {
        bail!("{field} must not be empty");
    }
    Ok(value)
}

fn require_capability(permissions: &BoardPermissions, capability: &str) -> Result<()> {
    if permissions.allows(capability) {
        Ok(())
    } else {
        bail!("profile is not authorized for `{capability}`")
    }
}

fn ensure_state(task: &Task, expected: TaskState, action: TaskAction) -> Result<()> {
    if task.state == expected {
        Ok(())
    } else {
        bail!(
            "cannot {:?} task `{}` from {} (expected {})",
            action,
            task.id,
            task.state.label(),
            expected.label()
        )
    }
}

fn now_secs() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_or(0, |duration| duration.as_secs())
}

#[must_use]
pub fn render_board(state: &BoardState) -> String {
    let mut out = String::from("**Vonix Kanban**\n");
    for column in [
        TaskState::Backlog,
        TaskState::Ready,
        TaskState::InProgress,
        TaskState::InReview,
        TaskState::Done,
        TaskState::Blocked,
    ] {
        out.push_str("\n**");
        out.push_str(column.label());
        out.push_str("**\n");
        let tasks = state.tasks.values().filter(|task| task.state == column);
        let mut count = 0;
        for task in tasks {
            count += 1;
            let assignee = task.assignee.as_deref().unwrap_or("unassigned");
            out.push_str("• `");
            out.push_str(&task.id);
            out.push_str("` ");
            out.push_str(&task.title);
            out.push_str(" — ");
            out.push_str(assignee);
            if column == TaskState::Blocked
                && let Some(reason) = task.blocked_reason.as_deref()
            {
                out.push_str(" (reason: ");
                out.push_str(reason);
                out.push(')');
            }
            out.push('\n');
        }
        if count == 0 {
            out.push_str("_empty_\n");
        }
    }
    out.trim_end().to_string()
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum DiscordTaskCommand {
    Add(NewTask),
    List(TaskFilter),
    State {
        task_id: String,
        action: TaskAction,
        evidence: Option<String>,
        reason: Option<String>,
    },
}

/// Parse the plain-text command form used by the existing Discord message
/// ingress. Returning `Some(Err(_))` reserves `/task` from the model even when
/// its arguments are malformed, so an authorization or syntax error cannot be
/// turned into an accidental prompt-driven action.
pub fn parse_discord_command(content: &str) -> Option<Result<DiscordTaskCommand>> {
    let tokens = match tokenize_command(content) {
        Ok(tokens) => tokens,
        Err(error) => return Some(Err(error.into())),
    };
    let mut tokens = tokens.into_iter();
    let first = tokens.next()?;
    if first.starts_with("<@") {
        if !first.ends_with('>') {
            return None;
        }
        if tokens.next().as_deref() != Some("/task") {
            return None;
        }
    } else if !first.eq_ignore_ascii_case("/task") {
        return None;
    }
    let subcommand = tokens.next().unwrap_or_default().to_ascii_lowercase();
    Some(parse_discord_subcommand(&subcommand, tokens.collect()))
}

fn parse_discord_subcommand(subcommand: &str, tokens: Vec<String>) -> Result<DiscordTaskCommand> {
    match subcommand.as_ref() {
        "add" => {
            let id = tokens
                .first()
                .context("usage: /task add <id> --title <title> --brief <brief>")?
                .clone();
            let (title, brief) = parse_named_fields(&tokens[1..], &["title", "brief"])?;
            Ok(DiscordTaskCommand::Add(NewTask { id, title, brief }))
        }
        "list" => {
            let (named, flags) = split_flags(&tokens)?;
            if !named.is_empty() {
                bail!("usage: /task list [--state <state>] [--assignee <profile>] [--mine]");
            }
            let state = named_value(&flags, "state")?
                .map(|value| {
                    TaskState::parse(value).with_context(|| format!("unknown task state `{value}`"))
                })
                .transpose()?;
            Ok(DiscordTaskCommand::List(TaskFilter {
                state,
                assignee: named_value(&flags, "assignee")?.map(ToString::to_string),
                mine: flags.iter().any(|(name, _)| name == "mine"),
            }))
        }
        "state" => {
            let task_id = tokens
                .first()
                .context("usage: /task state <id> <action> [--evidence <text>] [--reason <text>]")?
                .clone();
            let action = tokens
                .get(1)
                .and_then(|value| TaskAction::parse(value))
                .with_context(
                    || "task state requires ready, claim, complete, checkoff, block, or unblock",
                )?;
            let (named, flags) = split_flags(&tokens[2..])?;
            if !named.is_empty() {
                bail!("unexpected task state arguments: {named:?}");
            }
            Ok(DiscordTaskCommand::State {
                task_id,
                action,
                evidence: named_value(&flags, "evidence")?.map(ToString::to_string),
                reason: named_value(&flags, "reason")?.map(ToString::to_string),
            })
        }
        _ => bail!("usage: /task add|list|state ..."),
    }
}

fn parse_named_fields(tokens: &[String], names: &[&str]) -> Result<(String, String)> {
    let (named, flags) = split_flags(tokens)?;
    if !named.is_empty() {
        bail!("task add requires --title and --brief named fields");
    }
    let title = named_value(&flags, names[0])?
        .context("task title is required: use --title <title>")?
        .to_string();
    let brief = named_value(&flags, names[1])?
        .context("task brief is required: use --brief <brief>")?
        .to_string();
    Ok((title, brief))
}

fn split_flags(tokens: &[String]) -> Result<(Vec<String>, Vec<(String, String)>)> {
    let mut positional = Vec::new();
    let mut flags = Vec::new();
    let mut index = 0;
    while index < tokens.len() {
        let token = &tokens[index];
        if let Some(name) = token.strip_prefix("--") {
            if name == "mine" {
                flags.push((name.to_string(), String::new()));
                index += 1;
                continue;
            }
            let value = tokens
                .get(index + 1)
                .with_context(|| format!("--{name} requires a value"))?;
            flags.push((name.to_string(), value.clone()));
            index += 2;
        } else {
            positional.push(token.clone());
            index += 1;
        }
    }
    Ok((positional, flags))
}

fn named_value<'a>(flags: &'a [(String, String)], name: &str) -> Result<Option<&'a str>> {
    let values = flags
        .iter()
        .filter(|(candidate, _)| candidate == name)
        .map(|(_, value)| value.as_str())
        .collect::<Vec<_>>();
    if values.len() > 1 {
        bail!("--{name} may only be provided once");
    }
    Ok(values.first().copied())
}

fn tokenize_command(content: &str) -> Result<Vec<String>> {
    let mut tokens = Vec::new();
    let mut current = String::new();
    let mut quote = None;
    let mut escaped = false;
    for ch in content.trim().chars() {
        if escaped {
            current.push(ch);
            escaped = false;
        } else if ch == '\\' {
            escaped = true;
        } else if let Some(delimiter) = quote {
            if ch == delimiter {
                quote = None;
            } else {
                current.push(ch);
            }
        } else if ch == '\'' || ch == '"' {
            quote = Some(ch);
        } else if ch.is_whitespace() {
            if !current.is_empty() {
                tokens.push(std::mem::take(&mut current));
            }
        } else {
            current.push(ch);
        }
    }
    if escaped {
        bail!("unterminated escape in task command");
    }
    if quote.is_some() {
        bail!("unterminated quote in task command");
    }
    if !current.is_empty() {
        tokens.push(current);
    }
    Ok(tokens)
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::tempdir;

    fn permissions(names: &[&str]) -> BoardPermissions {
        BoardPermissions::from_capabilities(names.iter().map(|name| (*name).to_string()))
    }

    fn worker_permissions() -> BoardPermissions {
        permissions(&[CAP_LIST, CAP_CLAIM, CAP_COMPLETE, CAP_BLOCK])
    }

    #[test]
    fn board_persists_fields_and_history_under_data_dir() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let task = store
            .add(
                "orchestrator",
                &permissions(&[CAP_ADD]),
                NewTask {
                    id: "WPK-1".into(),
                    title: "Board trial".into(),
                    brief: "Prove persistence".into(),
                },
            )
            .expect("task add");
        assert_eq!(task.state, TaskState::Backlog);
        assert!(store.path().ends_with("vonix/kanban.json"));
        let reloaded = BoardStore::new(dir.path()).load().expect("reload");
        let saved = reloaded.tasks.get("WPK-1").expect("saved task");
        assert_eq!(saved.created_by, "orchestrator");
        assert_eq!(saved.brief, "Prove persistence");
        assert_eq!(saved.state_history.len(), 1);
        assert!(saved.created_at > 0);
    }

    #[test]
    fn transitions_enforce_state_evidence_and_different_checkoff_profile() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let add = permissions(&[CAP_ADD]);
        let orchestrator = permissions(&[CAP_READY]);
        let worker = worker_permissions();
        let reviewer = permissions(&[CAP_CHECKOFF]);
        store
            .add(
                "orchestrator",
                &add,
                NewTask {
                    id: "WPK-2".into(),
                    title: "Trial".into(),
                    brief: "Runtime path".into(),
                },
            )
            .expect("add");
        store
            .transition(
                "orchestrator",
                &orchestrator,
                "WPK-2",
                TaskAction::Ready,
                None,
                None,
            )
            .expect("ready");
        store
            .transition("builder", &worker, "WPK-2", TaskAction::Claim, None, None)
            .expect("claim");
        let no_evidence = store.transition(
            "builder",
            &worker,
            "WPK-2",
            TaskAction::Complete,
            Some("  "),
            None,
        );
        assert!(no_evidence.is_err());
        store
            .transition(
                "builder",
                &worker,
                "WPK-2",
                TaskAction::Complete,
                Some("commit=abc tree=def tests=passed"),
                None,
            )
            .expect("complete");
        assert!(
            store
                .transition(
                    "builder",
                    &worker,
                    "WPK-2",
                    TaskAction::Checkoff,
                    None,
                    None,
                )
                .is_err()
        );
        let done = store
            .transition(
                "reviewer",
                &reviewer,
                "WPK-2",
                TaskAction::Checkoff,
                None,
                None,
            )
            .expect("checkoff");
        assert_eq!(done.task.state, TaskState::Done);
        assert_eq!(done.task.evidence.len(), 1);
        assert_eq!(done.task.state_history.len(), 5);
    }

    #[test]
    fn list_filters_ready_and_owned_tasks_without_list_all() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let all = permissions(&[CAP_ADD, CAP_READY, CAP_LIST, CAP_LIST_ALL, CAP_CLAIM]);
        store
            .add(
                "orchestrator",
                &all,
                NewTask {
                    id: "A".into(),
                    title: "A".into(),
                    brief: "A".into(),
                },
            )
            .expect("add a");
        store
            .add(
                "orchestrator",
                &all,
                NewTask {
                    id: "B".into(),
                    title: "B".into(),
                    brief: "B".into(),
                },
            )
            .expect("add b");
        store
            .transition("orchestrator", &all, "B", TaskAction::Ready, None, None)
            .expect("ready b");
        let visible = store
            .list("builder", &permissions(&[CAP_LIST]), &TaskFilter::default())
            .expect("list");
        assert_eq!(visible.len(), 1);
        assert_eq!(visible[0].id, "B");
    }

    #[test]
    fn discord_parser_is_reserved_and_supports_quoted_fields() {
        let command = parse_discord_command(
            "/task add WPK-3 --title \"Board trial\" --brief \"real evidence payload\"",
        )
        .expect("reserved")
        .expect("parsed");
        assert_eq!(
            command,
            DiscordTaskCommand::Add(NewTask {
                id: "WPK-3".into(),
                title: "Board trial".into(),
                brief: "real evidence payload".into(),
            })
        );
        assert!(parse_discord_command("/task state WPK-3 complete").is_some());
        assert!(parse_discord_command("hello").is_none());
    }

    #[test]
    fn presentation_persists_as_one_bound_message() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let presentation = BoardPresentation {
            channel: "discord".into(),
            channel_alias: "orchestrator".into(),
            recipient: "thread-1".into(),
            thread_id: "thread-1".into(),
            message_id: "message-1".into(),
        };
        store
            .set_presentation(presentation.clone())
            .expect("presentation");
        assert_eq!(
            store.presentation().expect("reload"),
            Some(presentation.clone())
        );
        let second = BoardPresentation {
            message_id: "message-2".into(),
            ..presentation
        };
        assert!(store.set_presentation(second).is_err());
    }
}
