//! Durable, profile-authorized task board for the Vonix Agent Team.
//!
//! The board is runtime state, not configuration or a second agent registry.
//! It is resolved from the canonical `Config.data_dir` supplied by the caller,
//! and actor capabilities are resolved from the active agent's existing risk
//! profile. Every mutation runs under a sibling advisory file lock, re-reads the
//! committed state inside that lock, and publishes an atomic replacement
//! through a uniquely named staging file, so a restart observes the same board
//! without keeping a stale policy snapshot and concurrent CLI/Discord writers
//! cannot clobber each other. Normal mutations retain the previous generation
//! as the single bounded backup. A missing, malformed, or unsupported primary
//! can recover from that backup when it validates.
//! The first Discord presentation also uses a separate atomically-created
//! reservation record under the same lock. An owner binds the message in both
//! copies before clearing the reservation. An unresolved reservation prevents
//! another create even if the board recovers from an unbound backup.

use anyhow::{Context, Result, bail};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::fs::{self, File, OpenOptions, TryLockError};
use std::io::{ErrorKind, Write as _};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Mutex, MutexGuard};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use zeroclaw_config::schema::Config;

pub const BOARD_DIRECTORY: &str = "vonix";
pub const BOARD_FILE: &str = "kanban.json";
/// Schema version this build reads and writes. A board carrying any other
/// version is refused rather than parsed optimistically or downgraded.
pub const BOARD_SCHEMA_VERSION: u32 = 1;

/// Sibling files the store owns next to [`BOARD_FILE`]: the advisory lock that
/// serializes read-modify-write mutations across processes, and the single
/// bounded backup of the last known-good state.
const BOARD_LOCK_FILE: &str = "kanban.lock";
const BOARD_BACKUP_FILE: &str = "kanban.json.bak";
/// Durable first-presentation reservation. This is separate from the bounded
/// board backup because an in-flight reservation must survive recovery from a
/// previous board generation.
const BOARD_PRESENTATION_RESERVATION_FILE: &str = "kanban.presentation.reserve";
/// How long a mutation waits for the cross-process lock before failing loud.
/// Writes are a cheap file replace, so a holder that outlives this is wedged.
const LOCK_WAIT_TIMEOUT: Duration = Duration::from_secs(15);
const LOCK_RETRY_INTERVAL: Duration = Duration::from_millis(5);
/// Process-wide writer gate: the file lock is the cross-process authority, and
/// this mutex keeps same-process writers from contending on it at all (and from
/// depending on a platform lock primitive that is process-scoped).
static BOARD_WRITER_GATE: Mutex<()> = Mutex::new(());
static TEMP_FILE_SEQUENCE: AtomicU64 = AtomicU64::new(0);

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
pub struct BoardPresentationReservation {
    pub owner: String,
    pub channel: String,
    pub channel_alias: String,
    pub recipient: String,
    pub thread_id: String,
}

impl BoardPresentationReservation {
    fn matches_presentation(&self, presentation: &BoardPresentation) -> bool {
        self.channel == presentation.channel
            && self.channel_alias == presentation.channel_alias
            && self.recipient == presentation.recipient
            && self.thread_id == presentation.thread_id
    }

    fn validate(&self, source: &Path) -> Result<()> {
        for (field, value) in [
            ("owner", self.owner.as_str()),
            ("channel", self.channel.as_str()),
            ("recipient", self.recipient.as_str()),
            ("thread_id", self.thread_id.as_str()),
        ] {
            if value.trim().is_empty() {
                bail!(
                    "board presentation reservation {} has an empty {field}",
                    source.display()
                );
            }
        }
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum PresentationReservationOutcome {
    Acquired,
    AlreadyBound(BoardPresentation),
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
            schema_version: BOARD_SCHEMA_VERSION,
            tasks: BTreeMap::new(),
            presentation: None,
        }
    }
}

impl BoardState {
    /// Refuse a parsed board that is structurally valid JSON but not a board
    /// this build can act on. Runs on both the primary and the backup, so the
    /// recovery path never accepts data the primary would be refused for.
    fn validate(self, source: &Path) -> Result<Self> {
        if self.schema_version != BOARD_SCHEMA_VERSION {
            bail!(
                "board state {} has unsupported schema version {} (this build supports {})",
                source.display(),
                self.schema_version,
                BOARD_SCHEMA_VERSION
            );
        }
        for (key, task) in &self.tasks {
            if task.id != *key {
                bail!(
                    "board state {} has task key `{key}` describing task id `{}`",
                    source.display(),
                    task.id
                );
            }
            for (field, value) in [
                ("id", task.id.as_str()),
                ("title", task.title.as_str()),
                ("brief", task.brief.as_str()),
                ("created_by", task.created_by.as_str()),
            ] {
                if value.trim().is_empty() {
                    bail!(
                        "board state {} has task `{key}` with an empty {field}",
                        source.display()
                    );
                }
            }
        }
        if let Some(presentation) = self.presentation.as_ref() {
            for (field, value) in [
                ("channel", presentation.channel.as_str()),
                ("recipient", presentation.recipient.as_str()),
                ("thread_id", presentation.thread_id.as_str()),
                ("message_id", presentation.message_id.as_str()),
            ] {
                if value.trim().is_empty() {
                    bail!(
                        "board state {} has a presentation with an empty {field}",
                        source.display()
                    );
                }
            }
        }
        Ok(self)
    }

    /// Test hook for the unsupported-version cases. No production path can
    /// mint a board with a foreign schema version.
    #[cfg(test)]
    fn with_schema_version(mut self, version: u32) -> Self {
        self.schema_version = version;
        self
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

    fn backup_path(&self) -> PathBuf {
        self.path.with_file_name(BOARD_BACKUP_FILE)
    }

    fn lock_path(&self) -> PathBuf {
        self.path.with_file_name(BOARD_LOCK_FILE)
    }

    fn presentation_reservation_path(&self) -> PathBuf {
        self.path
            .with_file_name(BOARD_PRESENTATION_RESERVATION_FILE)
    }

    fn read_presentation_reservation(&self) -> Result<Option<BoardPresentationReservation>> {
        let path = self.presentation_reservation_path();
        match fs::read(&path) {
            Ok(bytes) => {
                let reservation: BoardPresentationReservation = serde_json::from_slice(&bytes)
                    .with_context(|| {
                        format!(
                            "failed to parse board presentation reservation {}",
                            path.display()
                        )
                    })?;
                reservation.validate(&path)?;
                Ok(Some(reservation))
            }
            Err(error) if error.kind() == ErrorKind::NotFound => Ok(None),
            Err(error) => Err(error).with_context(|| {
                format!(
                    "failed to read board presentation reservation {}",
                    path.display()
                )
            }),
        }
    }

    fn create_presentation_reservation(
        &self,
        reservation: &BoardPresentationReservation,
    ) -> Result<()> {
        let path = self.presentation_reservation_path();
        let bytes = serde_json::to_vec_pretty(reservation)
            .context("failed to serialize board presentation reservation")?;
        let mut file = OpenOptions::new()
            .create_new(true)
            .write(true)
            .open(&path)
            .with_context(|| {
                format!(
                    "failed to atomically acquire board presentation reservation {}",
                    path.display()
                )
            })?;
        if let Err(error) = file.write_all(&bytes).and_then(|()| file.sync_all()) {
            // If cleanup fails, leave the record in place: a later process
            // must fail closed rather than risk a duplicate external message.
            let cleanup = fs::remove_file(&path);
            return match cleanup {
                Ok(()) => Err(error).with_context(|| {
                    format!(
                        "failed to persist board presentation reservation {}",
                        path.display()
                    )
                }),
                Err(cleanup_error) => Err(error).context(format!(
                    "failed to persist board presentation reservation {} and cleanup also failed: {}",
                    path.display(),
                    cleanup_error
                )),
            };
        }
        self.sync_board_directory()
    }

    /// Load the board, recovering from the last known-good backup when the
    /// primary is missing, malformed, or carries an unsupported schema version.
    ///
    /// Recovery is bounded to exactly the one sibling backup this store
    /// writes, and the backup passes the same validation as the primary: a
    /// corrupt pair fails closed instead of yielding an empty board. A
    /// recovered state is written back over the primary so the next load sees
    /// a valid file; that rewrite is a restore of already-accepted state, not
    /// a new mutation. A failed or unverifiable restore fails closed without
    /// discarding the backup the caller is reading from.
    pub fn load(&self) -> Result<BoardState> {
        self.load_state("read")
    }

    fn load_state(&self, actor: &str) -> Result<BoardState> {
        let (state, recovered) = self.load_with_recovery(actor)?;
        if !recovered {
            return Ok(state);
        }
        self.restore_primary().map_err(|error| {
            ::zeroclaw_log::record!(
                WARN,
                ::zeroclaw_log::Event::new(module_path!(), ::zeroclaw_log::Action::Note)
                    .with_outcome(::zeroclaw_log::EventOutcome::Failure)
                    .with_attrs(::serde_json::json!({
                        "path": self.path.display().to_string(),
                        "error": format!("{error:#}"),
                    })),
                "Kanban board recovered from backup but the primary could not be restored"
            );
            error.context("failed to restore recovered Kanban board primary")
        })
    }

    /// Classify the primary file. A read error (permissions, I/O) is an
    /// operational failure and propagates; only a missing file or *unusable
    /// content* is eligible for backup recovery, so a permissions problem
    /// cannot be silently resolved by reading different data.
    fn read_primary(&self) -> Result<PrimaryRead> {
        match fs::read(&self.path) {
            Ok(bytes) => Ok(match parse_board(&bytes, &self.path) {
                Ok(state) => PrimaryRead::Valid(state),
                Err(error) => PrimaryRead::Unusable(error),
            }),
            Err(error) if error.kind() == ErrorKind::NotFound => Ok(PrimaryRead::Missing),
            Err(error) => Err(error)
                .with_context(|| format!("failed to read board state {}", self.path.display())),
        }
    }

    fn read_backup(&self) -> Result<Option<BoardState>> {
        let backup_path = self.backup_path();
        match fs::read(&backup_path) {
            Ok(bytes) => parse_board(&bytes, &backup_path).map(Some),
            Err(error) if error.kind() == ErrorKind::NotFound => Ok(None),
            Err(error) => Err(error)
                .with_context(|| format!("failed to read board backup {}", backup_path.display())),
        }
    }

    /// Read the canonical state, falling back to the bounded backup. Returns
    /// whether the value came from the backup, so the caller can restore the
    /// primary.
    fn load_with_recovery(&self, actor: &str) -> Result<(BoardState, bool)> {
        let primary_error = match self.read_primary()? {
            PrimaryRead::Valid(state) => return Ok((state, false)),
            PrimaryRead::Missing => {
                let backup_path = self.backup_path();
                return match self.read_backup()? {
                    Some(state) => {
                        ::zeroclaw_log::record!(
                            WARN,
                            ::zeroclaw_log::Event::new(
                                module_path!(),
                                ::zeroclaw_log::Action::Note,
                            )
                            .with_outcome(::zeroclaw_log::EventOutcome::Unknown)
                            .with_attrs(::serde_json::json!({
                                "primary": self.path.display().to_string(),
                                "backup": backup_path.display().to_string(),
                                "error": "primary is missing",
                                "actor": actor,
                            })),
                            "Kanban board state recovered from backup"
                        );
                        Ok((state, true))
                    }
                    None => Ok((BoardState::default(), false)),
                };
            }
            PrimaryRead::Unusable(error) => error,
        };
        let backup_path = self.backup_path();
        let backup = match self.read_backup() {
            Ok(Some(state)) => state,
            Ok(None) => {
                return Err(primary_error.context(format!(
                    "board state is unusable and no backup exists at {}",
                    backup_path.display()
                )));
            }
            Err(backup_error) => {
                bail!(
                    "board state {} is unusable and its backup {} is unusable too; refusing \
                     to continue with unknown state (primary: {primary_error:#}; backup: \
                     {backup_error:#})",
                    self.path.display(),
                    backup_path.display()
                );
            }
        };
        ::zeroclaw_log::record!(
            WARN,
            ::zeroclaw_log::Event::new(module_path!(), ::zeroclaw_log::Action::Note)
                .with_outcome(::zeroclaw_log::EventOutcome::Unknown)
                .with_attrs(::serde_json::json!({
                    "primary": self.path.display().to_string(),
                    "backup": backup_path.display().to_string(),
                    "error": format!("{primary_error:#}"),
                    "actor": actor,
                })),
            "Kanban board state recovered from backup"
        );
        Ok((backup, true))
    }

    /// Recover from the current backup under the writer lock. A writer may
    /// have advanced either generation since the read that prompted recovery.
    fn restore_primary(&self) -> Result<BoardState> {
        self.with_writer_lock(|| {
            if let PrimaryRead::Valid(state) = self.read_primary()? {
                return Ok(state);
            }
            let recovered = self
                .read_backup()?
                .context("board backup disappeared before primary recovery")?;
            self.persist(&recovered)?;
            match self.read_primary()? {
                PrimaryRead::Valid(state) => Ok(state),
                PrimaryRead::Missing => bail!(
                    "restored board primary {} is still missing",
                    self.path.display()
                ),
                PrimaryRead::Unusable(error) => Err(error).context(format!(
                    "restored board primary {} is not readable",
                    self.path.display()
                )),
            }
        })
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
        self.mutate(actor, |state| {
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
            Ok(task)
        })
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
        self.mutate(actor, |state| {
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
                    if task.state == TaskState::Blocked {
                        bail!(
                            "task `{task_id}` is already Blocked; unblock it before blocking again"
                        );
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
                .or_else(|| {
                    (action == TaskAction::Complete).then(|| "evidence recorded".to_string())
                });
            task.state_history.push(StateHistoryEntry {
                state: task.state,
                changed_by: actor.to_string(),
                reason: history_reason,
                timestamp: now,
            });
            debug_assert_ne!(prior, task.state, "accepted transition must change state");
            Ok(BoardMutation {
                task: task.clone(),
                action,
            })
        })
    }

    /// Reserve the one presentation slot before an external message create.
    /// The reservation is an atomically-created durable record, so it remains
    /// authoritative even when the board primary is recovered from its prior
    /// generation. An existing reservation is never treated as stale here:
    /// callers fail closed until its owner either binds or releases it.
    pub fn reserve_presentation(
        &self,
        reservation: BoardPresentationReservation,
    ) -> Result<PresentationReservationOutcome> {
        reservation.validate(&self.presentation_reservation_path())?;
        self.with_writer_lock(|| {
            let (state, _) = self.load_with_recovery("presentation-reservation")?;
            if let Some(existing) = state.presentation {
                if reservation.matches_presentation(&existing) {
                    return Ok(PresentationReservationOutcome::AlreadyBound(existing));
                }
                bail!(
                    "board presentation is already bound to {}:{}",
                    existing.channel,
                    existing.thread_id
                );
            }
            if self.read_presentation_reservation()?.is_some() {
                bail!("board presentation creation is already reserved; refusing a second message");
            }
            self.create_presentation_reservation(&reservation)?;
            Ok(PresentationReservationOutcome::Acquired)
        })
    }

    /// Bind the external message returned to the owner of the durable
    /// reservation. A failed bind leaves the reservation in place, which is a
    /// deliberate fail-closed state because the external message may exist.
    pub fn bind_presentation(&self, owner: &str, presentation: BoardPresentation) -> Result<()> {
        self.with_writer_lock(|| {
            let (mut state, _) = self.load_with_recovery("presentation-bind")?;
            if let Some(existing) = state.presentation {
                bail!(
                    "board presentation is already bound to {}:{}",
                    existing.channel,
                    existing.thread_id
                );
            }
            let reservation = self
                .read_presentation_reservation()?
                .context("no active board presentation reservation to bind")?;
            if reservation.owner != owner {
                bail!("board presentation reservation is owned by another process");
            }
            if !reservation.matches_presentation(&presentation) {
                bail!("board presentation binding does not match its reservation");
            }
            if presentation.message_id.trim().is_empty() {
                bail!("board presentation binding has an empty message id");
            }
            state.presentation = Some(presentation.clone());
            let bytes = serde_json::to_vec_pretty(&state)
                .context("failed to serialize bound board state")?;
            // Both copies need the binding before it is safe to release the
            // reservation. Keep the previous backup available while replacing
            // the primary, then publish the same bound state as the backup.
            write_board_copy(&self.path, "tmp", &bytes)?;
            write_board_copy(&self.backup_path(), "bak.tmp", &bytes)?;
            self.verify_bound_presentation(&presentation)?;
            self.sync_board_directory()?;
            if let Err(error) = fs::remove_file(self.presentation_reservation_path()) {
                return Err(error).with_context(|| {
                    format!(
                        "failed to clear board presentation reservation after binding {}",
                        self.path.display()
                    )
                });
            }
            Ok(())
        })
    }

    fn verify_bound_presentation(&self, expected: &BoardPresentation) -> Result<()> {
        let primary = match self.read_primary()? {
            PrimaryRead::Valid(state) => state,
            PrimaryRead::Missing => {
                bail!(
                    "bound board presentation primary {} is missing after persist",
                    self.path.display()
                )
            }
            PrimaryRead::Unusable(error) => {
                return Err(error).context("bound board presentation primary read-back failed");
            }
        };
        if primary.presentation.as_ref() != Some(expected) {
            bail!(
                "bound board presentation primary {} did not retain message `{}`",
                self.path.display(),
                expected.message_id
            );
        }
        let backup = self
            .read_backup()?
            .context("bound board presentation backup is missing after persist")?;
        if backup.presentation.as_ref() != Some(expected) {
            bail!(
                "bound board presentation backup {} did not retain message `{}`",
                self.backup_path().display(),
                expected.message_id
            );
        }
        Ok(())
    }

    fn sync_board_directory(&self) -> Result<()> {
        #[cfg(unix)]
        {
            let parent = self
                .path
                .parent()
                .context("board state path has no parent directory")?;
            sync_directory(parent)?;
            // The first reservation can also be the first use of the board
            // directory. Persist its entry in the data directory as well.
            let data_dir = parent.parent().context("board directory has no parent")?;
            sync_directory(data_dir)?;
        }
        Ok(())
    }

    /// Release a reservation only when the caller proves it owns the record.
    /// If cleanup fails, the record remains and future creators fail closed.
    pub fn release_presentation_reservation(&self, owner: &str) -> Result<()> {
        self.with_writer_lock(|| {
            let Some(reservation) = self.read_presentation_reservation()? else {
                return Ok(());
            };
            if reservation.owner != owner {
                bail!("board presentation reservation is owned by another process");
            }
            fs::remove_file(self.presentation_reservation_path()).with_context(|| {
                format!(
                    "failed to release board presentation reservation {}",
                    self.presentation_reservation_path().display()
                )
            })?;
            Ok(())
        })
    }

    pub fn presentation(&self) -> Result<Option<BoardPresentation>> {
        Ok(self.load()?.presentation)
    }

    pub fn render(&self) -> Result<String> {
        Ok(render_board(&self.load()?))
    }

    /// Render the board into at most `max_chars` characters, keeping the
    /// one-message contract and disclosing any withheld rows. See
    /// [`render_board_with_limit`].
    pub fn render_with_limit(&self, max_chars: usize) -> Result<String> {
        Ok(render_board_with_limit(&self.load()?, max_chars))
    }

    /// Apply one read-modify-write transaction under the writer lock.
    ///
    /// The state is re-read *inside* the lock, so the decision that can lose a
    /// sibling update is made against what is actually committed, never a
    /// snapshot taken before another writer ran. A validation failure drops
    /// the mutation and leaves the committed board untouched; no restore is
    /// attempted here because the successful branch rewrites the primary.
    fn mutate<T>(
        &self,
        actor: &str,
        apply: impl FnOnce(&mut BoardState) -> Result<T>,
    ) -> Result<T> {
        self.with_writer_lock(|| {
            let (mut state, _) = self.load_with_recovery(actor)?;
            let result = apply(&mut state)?;
            self.persist(&state)?;
            Ok(result)
        })
    }

    /// Run `body` while holding both the process-wide gate and the advisory
    /// file lock. The file lock is scoped to an open file description, so it
    /// is released by the kernel if the holder exits.
    fn with_writer_lock<T>(&self, body: impl FnOnce() -> Result<T>) -> Result<T> {
        let _gate: MutexGuard<'_, ()> = BOARD_WRITER_GATE
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        let parent = self
            .path
            .parent()
            .context("board state path has no parent directory")?;
        fs::create_dir_all(parent)
            .with_context(|| format!("failed to create board directory {}", parent.display()))?;
        let lock_path = self.lock_path();
        let file = OpenOptions::new()
            .create(true)
            .read(true)
            .write(true)
            .truncate(false)
            .open(&lock_path)
            .with_context(|| format!("failed to open board lock {}", lock_path.display()))?;
        acquire_file_lock(&file, &lock_path)?;
        body()
    }

    /// Atomically publish `state`, retaining the previous valid generation as
    /// the single bounded backup. Both paths are replaced by staged files.
    fn persist(&self, state: &BoardState) -> Result<()> {
        let bytes = serde_json::to_vec_pretty(state).context("failed to serialize board state")?;
        // Backup the previous committed generation before replacing it, so a
        // crash between these two steps leaves either the old primary or the
        // new one. Leave the backup alone when the primary is missing or
        // unusable, since it may be the only valid recovery source.
        let backup_path = self.backup_path();
        match fs::read(&self.path) {
            Ok(previous) if parse_board(&previous, &self.path).is_err() => {}
            Ok(previous) => {
                write_board_copy(&backup_path, "bak.tmp", &previous)?;
            }
            Err(error) if error.kind() == ErrorKind::NotFound => {}
            Err(error) => {
                return Err(error).with_context(|| {
                    format!(
                        "failed to read previous board state {}",
                        self.path.display()
                    )
                });
            }
        }
        write_board_copy(&self.path, "tmp", &bytes)
    }
}

/// Outcome of inspecting the primary file. Separating missing/unusable/valid
/// keeps I/O failures (`Err`) distinct from content this build refuses
/// (`Unusable`), which is the only case backup recovery may answer.
enum PrimaryRead {
    Missing,
    Valid(BoardState),
    Unusable(anyhow::Error),
}

fn parse_board(bytes: &[u8], source: &Path) -> Result<BoardState> {
    let state: BoardState = serde_json::from_slice(bytes)
        .with_context(|| format!("failed to parse board state {}", source.display()))?;
    state.validate(source)
}

#[cfg(unix)]
fn sync_directory(path: &Path) -> Result<()> {
    // A single-component relative data path has an empty parent.
    let path = if path.as_os_str().is_empty() {
        Path::new(".")
    } else {
        path
    };
    File::open(path)
        .and_then(|directory| directory.sync_all())
        .with_context(|| format!("failed to sync board directory {}", path.display()))
}

fn write_board_copy(path: &Path, staging_suffix: &str, bytes: &[u8]) -> Result<()> {
    let parent = path
        .parent()
        .context("board state path has no parent directory")?;
    let staged = stage_bytes(parent, staging_suffix, bytes)?;
    if let Err(error) = fs::rename(&staged, path) {
        let _ = fs::remove_file(&staged);
        return Err(error).with_context(|| {
            format!(
                "failed to atomically replace board state {}",
                path.display()
            )
        });
    }
    Ok(())
}

/// Stage `bytes` in a fresh file whose name carries the pid plus a
/// process-local sequence, so concurrent writers in one process and writers in
/// different processes never share a staging path. `create_new` additionally
/// refuses a path left behind by an earlier crash; that is retried under a new
/// sequence number instead of failing the mutation.
fn stage_bytes(parent: &Path, suffix: &str, bytes: &[u8]) -> Result<PathBuf> {
    for _ in 0..16 {
        let sequence = TEMP_FILE_SEQUENCE.fetch_add(1, Ordering::Relaxed);
        let path = parent.join(format!(
            ".kanban.json.{}.{sequence}.{suffix}",
            std::process::id()
        ));
        match OpenOptions::new().create_new(true).write(true).open(&path) {
            Ok(mut file) => {
                file.write_all(bytes)
                    .with_context(|| format!("failed to write {}", path.display()))?;
                file.sync_all()
                    .with_context(|| format!("failed to sync {}", path.display()))?;
                return Ok(path);
            }
            Err(error) if error.kind() == ErrorKind::AlreadyExists => {}
            Err(error) => {
                return Err(error)
                    .with_context(|| format!("failed to create staging file {}", path.display()));
            }
        }
    }
    bail!(
        "failed to allocate an unused board staging file in {} after repeated collisions",
        parent.display()
    )
}

/// Wait for the advisory exclusive lock, failing loud instead of blocking
/// forever on a wedged holder.
fn acquire_file_lock(file: &File, path: &Path) -> Result<()> {
    let started = Instant::now();
    loop {
        match file.try_lock() {
            Ok(()) => return Ok(()),
            Err(TryLockError::WouldBlock) if started.elapsed() < LOCK_WAIT_TIMEOUT => {
                std::thread::sleep(LOCK_RETRY_INTERVAL);
            }
            Err(TryLockError::WouldBlock) => bail!(
                "timed out after {}s waiting for board lock {}",
                LOCK_WAIT_TIMEOUT.as_secs(),
                path.display()
            ),
            Err(TryLockError::Error(error)) => {
                return Err(error)
                    .with_context(|| format!("failed to lock board state at {}", path.display()));
            }
        }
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
    render_board_entries(&board_entries(state), None)
}

/// Render the board into one bounded message for transports with a hard
/// character cap.
///
/// The one-message contract is preserved by keeping the leading task rows that
/// fit and appending an explicit footer naming how many were withheld, so a
/// large board degrades visibly instead of losing rows silently. The unit of
/// the cap is a whole row: a task line or column header is never split, so a
/// multi-byte character can never be cut in half. The result is at most
/// `max_chars` characters; only a cap smaller than the header plus footer is
/// clamped, still on a character boundary.
#[must_use]
pub fn render_board_with_limit(state: &BoardState, max_chars: usize) -> String {
    let entries = board_entries(state);
    let total_tasks = entries.iter().filter(|entry| entry.task).count();
    let full = render_board_entries(&entries, None);
    if full.chars().count() <= max_chars {
        return full;
    }
    // Text size is monotonic in `keep`: adding a row only adds text, and a
    // column whose rows all dropped disappears entirely. Binary search is
    // therefore exact, and stays cheap for a large board.
    let (mut low, mut high, mut best) = (0usize, total_tasks, 0usize);
    while low <= high {
        let mid = low + (high - low) / 2;
        let rendered = render_board_entries(&entries, Some((mid, total_tasks - mid)));
        if rendered.chars().count() <= max_chars {
            best = mid;
            if mid == total_tasks {
                break;
            }
            low = mid + 1;
        } else if mid == 0 {
            break;
        } else {
            high = mid - 1;
        }
    }
    clamp_chars(
        render_board_entries(&entries, Some((best, total_tasks - best))),
        max_chars,
    )
}

/// One rendered row of the board plus the column it belongs to, so a bounded
/// render can drop rows without inventing empty columns.
struct BoardEntry {
    column: &'static str,
    text: String,
    task: bool,
}

const BOARD_COLUMNS: [TaskState; 6] = [
    TaskState::Backlog,
    TaskState::Ready,
    TaskState::InProgress,
    TaskState::InReview,
    TaskState::Done,
    TaskState::Blocked,
];

fn board_entries(state: &BoardState) -> Vec<BoardEntry> {
    let mut entries = Vec::new();
    for column in BOARD_COLUMNS {
        let tasks = state.tasks.values().filter(|task| task.state == column);
        let mut count = 0;
        for task in tasks {
            count += 1;
            let assignee = task.assignee.as_deref().unwrap_or("unassigned");
            let mut text = String::from("• `");
            text.push_str(&task.id);
            text.push_str("` ");
            text.push_str(&task.title);
            text.push_str(" — ");
            text.push_str(assignee);
            if column == TaskState::Blocked
                && let Some(reason) = task.blocked_reason.as_deref()
            {
                text.push_str(" (reason: ");
                text.push_str(reason);
                text.push(')');
            }
            text.push('\n');
            entries.push(BoardEntry {
                column: column.label(),
                text,
                task: true,
            });
        }
        if count == 0 {
            entries.push(BoardEntry {
                column: column.label(),
                text: "_empty_\n".to_string(),
                task: false,
            });
        }
    }
    entries
}

/// Render entries in board order. `keep` selects the leading
/// `total_tasks - omitted` task rows; keep it `None` for the complete board.
fn render_board_entries(entries: &[BoardEntry], keep: Option<(usize, usize)>) -> String {
    let mut sections: Vec<String> = Vec::new();
    let mut seen_tasks = 0usize;
    let mut current: Option<(&str, String)> = None;
    for entry in entries {
        if entry.task {
            seen_tasks += 1;
            if keep.is_some_and(|(keep, _)| seen_tasks > keep) {
                continue;
            }
        }
        match current.as_mut() {
            Some((column, body)) if *column == entry.column => body.push_str(&entry.text),
            _ => {
                if let Some((column, body)) = current.take() {
                    sections.push(format!("**{column}**\n{}", body.trim_end()));
                }
                current = Some((entry.column, entry.text.clone()));
            }
        }
    }
    if let Some((column, body)) = current {
        sections.push(format!("**{column}**\n{}", body.trim_end()));
    }

    let mut out = String::from("**Vonix Kanban**");
    for section in &sections {
        out.push_str("\n\n");
        out.push_str(section);
    }
    if let Some((_, omitted)) = keep
        && omitted > 0
    {
        out.push_str(&format!(
            "\n\n_+{omitted} more tasks not shown; run `/task list`._"
        ));
    }
    out
}

/// Last-resort cap, still on a character boundary: only a limit smaller than
/// the board header can reach it.
fn clamp_chars(mut text: String, max_chars: usize) -> String {
    if text.chars().count() <= max_chars {
        return text;
    }
    let end = text
        .char_indices()
        .nth(max_chars)
        .map_or(text.len(), |(index, _)| index);
    text.truncate(end);
    text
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
    let suffix = raw_task_command_suffix(content)?;
    Some(tokenize_command(suffix).and_then(|tokens| {
        let (subcommand, args) = tokens
            .split_first()
            .context("usage: /task add|list|state ...")?;
        parse_discord_subcommand(&subcommand.value.to_ascii_lowercase(), args)
    }))
}

fn raw_task_command_suffix(content: &str) -> Option<&str> {
    let trimmed = content.trim_start();
    if let Some(suffix) = take_task_prefix(trimmed) {
        return Some(suffix);
    }

    let (mention, rest) = trimmed.strip_prefix("<@")?.split_once('>')?;
    let id = mention.strip_prefix('!').unwrap_or(mention);
    if id.is_empty() || !id.bytes().all(|byte| byte.is_ascii_digit()) {
        return None;
    }
    if !rest.starts_with(char::is_whitespace) {
        return None;
    }
    take_task_prefix(rest.trim_start())
}

fn take_task_prefix(content: &str) -> Option<&str> {
    const TASK_PREFIX: &str = "/task";
    let (prefix, suffix) = content.split_at_checked(TASK_PREFIX.len())?;
    if prefix.eq_ignore_ascii_case(TASK_PREFIX)
        && suffix.chars().next().is_none_or(char::is_whitespace)
    {
        Some(suffix)
    } else {
        None
    }
}

fn parse_discord_subcommand(
    subcommand: &str,
    tokens: &[CommandToken],
) -> Result<DiscordTaskCommand> {
    match subcommand {
        "add" => {
            let id = tokens
                .first()
                .context("usage: /task add <id> --title <title> --brief <brief>")?
                .value
                .clone();
            let (title, brief) = parse_named_fields(&tokens[1..], &["title", "brief"])?;
            Ok(DiscordTaskCommand::Add(NewTask { id, title, brief }))
        }
        "list" => {
            let (named, flags) = split_flags(tokens, &["state", "assignee", "mine"])?;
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
                .value
                .clone();
            let action = tokens
                .get(1)
                .and_then(|token| TaskAction::parse(&token.value))
                .with_context(
                    || "task state requires ready, claim, complete, checkoff, block, or unblock",
                )?;
            let (named, flags) = split_flags(&tokens[2..], &["evidence", "reason"])?;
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

fn parse_named_fields(tokens: &[CommandToken], names: &[&str]) -> Result<(String, String)> {
    let (named, flags) = split_flags(tokens, names)?;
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

fn split_flags(
    tokens: &[CommandToken],
    allowed_names: &[&str],
) -> Result<(Vec<String>, Vec<(String, String)>)> {
    // Check for a value before rejecting an unknown name so malformed flags
    // keep the established `--name requires a value` diagnostic.
    let mut positional = Vec::new();
    let mut flags = Vec::new();
    let mut index = 0;
    while index < tokens.len() {
        let token = &tokens[index].value;
        if let Some(name) = token.strip_prefix("--") {
            if name == "mine" && allowed_names.contains(&name) {
                if flags.iter().any(|(candidate, _)| candidate == name) {
                    bail!("--{name} may only be provided once");
                }
                flags.push((name.to_string(), String::new()));
                index += 1;
                continue;
            }
            let value = tokens
                .get(index + 1)
                .filter(|token| {
                    !token.value.is_empty() && (token.literal || !token.value.starts_with("--"))
                })
                .with_context(|| format!("--{name} requires a value"))?;
            if !allowed_names.contains(&name) {
                bail!("unknown task flag `--{name}`");
            }
            flags.push((name.to_string(), value.value.clone()));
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

struct CommandToken {
    value: String,
    // A leading quote or escape explicitly marks a value like "--debug" as text.
    literal: bool,
}

fn tokenize_command(content: &str) -> Result<Vec<CommandToken>> {
    let mut tokens = Vec::new();
    let mut current = String::new();
    let mut literal = None;
    let mut quote = None;
    let mut escaped = false;
    for ch in content.trim().chars() {
        if ch.is_whitespace() && quote.is_none() && !escaped {
            if let Some(literal) = literal.take() {
                tokens.push(CommandToken {
                    value: std::mem::take(&mut current),
                    literal,
                });
            }
            continue;
        }
        literal.get_or_insert(matches!(ch, '\'' | '"' | '\\'));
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
    if let Some(literal) = literal {
        tokens.push(CommandToken {
            value: current,
            literal,
        });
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
    fn repeated_block_is_rejected_without_mutating_the_task() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let permissions = permissions(&[CAP_ADD, CAP_READY, CAP_CLAIM, CAP_COMPLETE, CAP_BLOCK]);
        store
            .add(
                "builder",
                &permissions,
                NewTask {
                    id: "WPK-BLOCK-ONCE".into(),
                    title: "block once".into(),
                    brief: "a second block must be a normal refusal".into(),
                },
            )
            .expect("add");
        store
            .transition(
                "builder",
                &permissions,
                "WPK-BLOCK-ONCE",
                TaskAction::Ready,
                None,
                None,
            )
            .expect("ready");
        store
            .transition(
                "builder",
                &permissions,
                "WPK-BLOCK-ONCE",
                TaskAction::Claim,
                None,
                None,
            )
            .expect("claim");
        store
            .transition(
                "builder",
                &permissions,
                "WPK-BLOCK-ONCE",
                TaskAction::Complete,
                Some("commit=abc tree=def tests=passed"),
                None,
            )
            .expect("complete");
        store
            .transition(
                "builder",
                &permissions,
                "WPK-BLOCK-ONCE",
                TaskAction::Block,
                None,
                Some("waiting on upstream"),
            )
            .expect("first block");
        let before = store
            .load()
            .expect("board before repeated block")
            .tasks
            .remove("WPK-BLOCK-ONCE")
            .expect("blocked task");

        let error = store
            .transition(
                "builder",
                &permissions,
                "WPK-BLOCK-ONCE",
                TaskAction::Block,
                Some("ignored evidence"),
                Some("a different reason must not replace the first one"),
            )
            .expect_err("a blocked task must require unblock before block");
        assert!(error.to_string().contains("already Blocked"));

        let after = store
            .load()
            .expect("board after repeated block")
            .tasks
            .remove("WPK-BLOCK-ONCE")
            .expect("blocked task");
        assert_eq!(after, before, "a rejected block must not mutate any field");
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
        for command in ["/task list", "<@123> /task list", "  <@!123>\t/TASK list"] {
            assert!(matches!(
                parse_discord_command(command),
                Some(Ok(DiscordTaskCommand::List(_)))
            ));
        }
        for chat in [
            "hello",
            "don't retry",
            "ordinary text '",
            "\"/task\" list",
            "/tasks '",
            "<@123> don't retry",
            "<@&123> /task '",
        ] {
            assert!(
                parse_discord_command(chat).is_none(),
                "ordinary chat: {chat}"
            );
        }
        for command in [
            "/task",
            "/task add WPK-BAD --title \"unterminated",
            "<@!123> /task list --state '",
        ] {
            assert!(
                matches!(parse_discord_command(command), Some(Err(_))),
                "reserved command: {command}"
            );
        }
    }

    #[test]
    fn discord_parser_rejects_unknown_flags_for_every_subcommand() {
        for command in [
            "/task add WPK-UNKNOWN --title title --brief brief --unexpected value",
            "/task list --unexpected value",
            "/task state WPK-UNKNOWN ready --unexpected value",
        ] {
            let error = parse_discord_command(command)
                .expect("/task command is reserved")
                .expect_err("unknown flags must be rejected");
            assert!(
                error
                    .to_string()
                    .contains("unknown task flag `--unexpected`"),
                "unexpected parser error for {command}: {error:#}"
            );
        }
    }

    #[test]
    fn discord_parser_reports_missing_values_for_unknown_flags() {
        for command in [
            "/task add WPK-UNKNOWN --title title --brief brief --unexpected",
            "/task list --unexpected",
            "/task state WPK-UNKNOWN ready --unexpected",
        ] {
            let error = parse_discord_command(command)
                .expect("/task command is reserved")
                .expect_err("an unknown flag without a value must be rejected");
            assert!(
                error.to_string().contains("--unexpected requires a value"),
                "unexpected parser error for {command}: {error:#}"
            );
        }
    }

    #[test]
    fn discord_parser_rejects_a_flag_as_the_value_of_a_known_option() {
        for (command, name) in [
            ("/task add WPK-1 --title --unexpected", "title"),
            (
                "/task add WPK-1 --title trial --brief --unexpected",
                "brief",
            ),
            ("/task list --state --unexpected", "state"),
            ("/task list --assignee --unexpected", "assignee"),
            (
                "/task state WPK-1 complete --evidence --unexpected",
                "evidence",
            ),
            ("/task state WPK-1 block --reason --unexpected", "reason"),
        ] {
            let error = parse_discord_command(command)
                .expect("/task command is reserved")
                .expect_err("an unquoted flag cannot be a value");
            assert_eq!(error.to_string(), format!("--{name} requires a value"));
        }
        let literal = parse_discord_command(r#"/task state WPK-1 block --reason "--debug""#)
            .expect("reserved")
            .expect("quoted literal");
        assert!(
            matches!(literal, DiscordTaskCommand::State { reason: Some(value), .. } if value == "--debug")
        );

        let duplicate =
            parse_discord_command("/task state WPK-1 block --reason first --reason second")
                .expect("reserved")
                .expect_err("duplicate value-taking flag");
        assert_eq!(duplicate.to_string(), "--reason may only be provided once");
    }

    #[test]
    fn failed_bind_keeps_reservation_across_primary_loss() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let reservation = BoardPresentationReservation {
            owner: "first-owner".into(),
            channel: "discord".into(),
            channel_alias: "orchestrator".into(),
            recipient: "channel-1".into(),
            thread_id: "thread-1".into(),
        };
        store
            .reserve_presentation(reservation.clone())
            .expect("reserve");
        store
            .with_writer_lock(|| store.persist(&BoardState::default()))
            .expect("unbound board");
        fs::create_dir(store.backup_path()).expect("block backup installation");
        let error = store
            .bind_presentation(
                &reservation.owner,
                BoardPresentation {
                    channel: reservation.channel.clone(),
                    channel_alias: reservation.channel_alias.clone(),
                    recipient: reservation.recipient.clone(),
                    thread_id: reservation.thread_id.clone(),
                    message_id: "first-message".into(),
                },
            )
            .expect_err("second generation cannot be persisted");
        assert!(error.to_string().contains("kanban.json.bak"), "{error:#}");
        assert_eq!(
            store
                .presentation()
                .expect("primary is readable")
                .expect("primary was bound")
                .message_id,
            "first-message"
        );
        assert_eq!(
            store
                .read_presentation_reservation()
                .expect("reservation read"),
            Some(reservation.clone()),
        );
        fs::remove_dir(store.backup_path()).expect("remove unusable backup path");
        fs::remove_file(store.path()).expect("simulate primary loss");
        let error = store
            .reserve_presentation(BoardPresentationReservation {
                owner: "second-owner".into(),
                ..reservation
            })
            .expect_err("an uncertain bind must prevent a second creation");
        assert!(error.to_string().contains("already reserved"));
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
        let reservation = BoardPresentationReservation {
            owner: "owner-1".into(),
            channel: presentation.channel.clone(),
            channel_alias: presentation.channel_alias.clone(),
            recipient: presentation.recipient.clone(),
            thread_id: presentation.thread_id.clone(),
        };
        assert_eq!(
            store
                .reserve_presentation(reservation)
                .expect("reserve presentation"),
            PresentationReservationOutcome::Acquired
        );
        store
            .bind_presentation("owner-1", presentation.clone())
            .expect("presentation");
        assert_eq!(
            store.presentation().expect("reload"),
            Some(presentation.clone())
        );
        let second = BoardPresentation {
            message_id: "message-2".into(),
            ..presentation
        };
        assert!(store.bind_presentation("owner-1", second).is_err());
    }

    #[test]
    fn bound_presentation_recovery_retains_identity_before_any_later_mutation() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let presentation = BoardPresentation {
            channel: "discord".into(),
            channel_alias: "orchestrator".into(),
            recipient: "channel-1".into(),
            thread_id: "thread-1".into(),
            message_id: "message-bound-once".into(),
        };
        store
            .reserve_presentation(BoardPresentationReservation {
                owner: "owner-1".into(),
                channel: presentation.channel.clone(),
                channel_alias: presentation.channel_alias.clone(),
                recipient: presentation.recipient.clone(),
                thread_id: presentation.thread_id.clone(),
            })
            .expect("reserve presentation");
        store
            .bind_presentation("owner-1", presentation.clone())
            .expect("bind presentation");
        assert!(!store.presentation_reservation_path().exists());

        let backup_bytes = fs::read(store.backup_path()).expect("bound recovery backup");
        let backup: BoardState = serde_json::from_slice(&backup_bytes).expect("backup parses");
        assert_eq!(backup.presentation, Some(presentation.clone()));

        fs::remove_file(store.path()).expect("simulate primary loss");
        let store = BoardStore::new(dir.path());
        let recovered = store.load().expect("recover bound presentation");
        assert_eq!(recovered.presentation, Some(presentation.clone()));

        assert!(matches!(
            store
                .reserve_presentation(BoardPresentationReservation {
                    owner: "second-owner".into(),
                    channel: presentation.channel.clone(),
                    channel_alias: presentation.channel_alias.clone(),
                    recipient: presentation.recipient.clone(),
                    thread_id: presentation.thread_id.clone(),
                })
                .expect("same scope is an existing binding"),
            PresentationReservationOutcome::AlreadyBound(bound) if bound == presentation
        ));
        assert!(
            store
                .reserve_presentation(BoardPresentationReservation {
                    owner: "second-owner".into(),
                    channel: "discord".into(),
                    channel_alias: "orchestrator".into(),
                    recipient: "channel-1".into(),
                    thread_id: "different-thread".into(),
                })
                .is_err(),
            "recovery must refuse a second presentation scope"
        );
    }

    #[test]
    fn independent_store_contexts_race_for_one_reservation_and_only_owner_binds() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path().to_path_buf();
        let barrier = std::sync::Arc::new(std::sync::Barrier::new(2));
        let owners = ["owner-a", "owner-b"];
        let handles: Vec<_> = owners
            .iter()
            .map(|owner| {
                let root = root.clone();
                let barrier = std::sync::Arc::clone(&barrier);
                let owner = (*owner).to_string();
                std::thread::spawn(move || {
                    barrier.wait();
                    BoardStore::new(&root).reserve_presentation(BoardPresentationReservation {
                        owner,
                        channel: "discord".into(),
                        channel_alias: "orchestrator".into(),
                        recipient: "channel-1".into(),
                        thread_id: "thread-1".into(),
                    })
                })
            })
            .collect();
        let results: Vec<_> = handles
            .into_iter()
            .map(|handle| handle.join().expect("reservation racer"))
            .collect();

        assert_eq!(
            results
                .iter()
                .filter(|result| matches!(result, Ok(PresentationReservationOutcome::Acquired)))
                .count(),
            1,
            "exactly one independent store context acquires the durable reservation"
        );
        assert_eq!(
            results.iter().filter(|result| result.is_err()).count(),
            1,
            "the losing context must fail closed"
        );

        let store = BoardStore::new(&root);
        let owner = store
            .read_presentation_reservation()
            .expect("read reservation")
            .expect("winning reservation")
            .owner;
        let presentation = BoardPresentation {
            channel: "discord".into(),
            channel_alias: "orchestrator".into(),
            recipient: "channel-1".into(),
            thread_id: "thread-1".into(),
            message_id: "message-1".into(),
        };
        assert!(
            store
                .bind_presentation("not-the-owner", presentation.clone())
                .is_err(),
            "a non-owner cannot bind the external message id"
        );
        store
            .bind_presentation(&owner, presentation.clone())
            .expect("owner binds presentation");
        assert_eq!(
            store.presentation().expect("bound presentation"),
            Some(presentation)
        );
        assert!(
            store
                .read_presentation_reservation()
                .expect("reservation cleanup")
                .is_none(),
            "binding clears the reservation after the durable message binding"
        );
    }

    #[test]
    fn stale_presentation_reservation_fails_closed() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let reservation = BoardPresentationReservation {
            owner: "crashed-process".into(),
            channel: "discord".into(),
            channel_alias: "orchestrator".into(),
            recipient: "channel-1".into(),
            thread_id: "thread-1".into(),
        };
        assert_eq!(
            store
                .reserve_presentation(reservation.clone())
                .expect("initial reservation"),
            PresentationReservationOutcome::Acquired
        );
        assert!(
            BoardStore::new(dir.path())
                .reserve_presentation(BoardPresentationReservation {
                    owner: "new-process".into(),
                    ..reservation
                })
                .is_err(),
            "a stale reservation must not silently permit a duplicate"
        );
    }

    #[test]
    fn failed_presentation_creation_can_release_only_its_own_reservation() {
        let dir = tempdir().expect("tempdir");
        let store = BoardStore::new(dir.path());
        let reservation = BoardPresentationReservation {
            owner: "owner-a".into(),
            channel: "discord".into(),
            channel_alias: "orchestrator".into(),
            recipient: "channel-1".into(),
            thread_id: "thread-1".into(),
        };
        store
            .reserve_presentation(reservation.clone())
            .expect("initial reservation");
        assert!(
            store
                .release_presentation_reservation("not-the-owner")
                .is_err(),
            "a failed create cannot release another owner's reservation"
        );
        store
            .release_presentation_reservation(&reservation.owner)
            .expect("failed create releases its reservation");
        assert_eq!(
            store
                .reserve_presentation(BoardPresentationReservation {
                    owner: "owner-b".into(),
                    ..reservation
                })
                .expect("next creator can reserve after release"),
            PresentationReservationOutcome::Acquired
        );
    }

    fn ready_worker_permissions() -> BoardPermissions {
        permissions(&[CAP_ADD, CAP_READY, CAP_CLAIM])
    }

    #[test]
    fn concurrent_threaded_mutations_never_lose_an_accepted_task() {
        const WRITERS: usize = 8;
        const TASKS_PER_WRITER: usize = 12;
        let dir = tempdir().expect("tempdir");
        let root = dir.path().to_path_buf();
        let perms = ready_worker_permissions();
        let barrier = std::sync::Arc::new(std::sync::Barrier::new(WRITERS));
        let handles: Vec<_> = (0..WRITERS)
            .map(|writer| {
                let root = root.clone();
                let barrier = std::sync::Arc::clone(&barrier);
                let perms = perms.clone();
                std::thread::spawn(move || {
                    barrier.wait();
                    let store = BoardStore::new(&root);
                    for index in 0..TASKS_PER_WRITER {
                        let id = format!("W-{writer}-{index}");
                        store
                            .add(
                                "orchestrator",
                                &perms,
                                NewTask {
                                    id: id.clone(),
                                    title: format!("task {id}"),
                                    brief: "concurrency pressure".into(),
                                },
                            )
                            .unwrap_or_else(|error| panic!("add {id} lost: {error}"));
                        store
                            .transition("orchestrator", &perms, &id, TaskAction::Ready, None, None)
                            .unwrap_or_else(|error| panic!("ready {id} lost: {error}"));
                    }
                })
            })
            .collect();
        for handle in handles {
            handle.join().expect("writer thread");
        }

        let state = BoardStore::new(&root).load().expect("final board");
        assert_eq!(
            state.tasks.len(),
            WRITERS * TASKS_PER_WRITER,
            "every accepted add must survive sibling writers"
        );
        for (key, task) in &state.tasks {
            assert_eq!(
                task.state,
                TaskState::Ready,
                "task {key} lost its transition"
            );
            assert_eq!(
                task.state_history.len(),
                2,
                "task {key} lost history under contention"
            );
            assert_eq!(task.state_history[1].state, TaskState::Ready);
        }
    }

    /// Real second process: the advisory lock is the only thing that can
    /// serialize writers that do not share memory, so this exercises the
    /// production path across a genuine process boundary.
    #[cfg(unix)]
    #[test]
    fn concurrent_child_process_mutations_never_lose_a_task() {
        const CHILDREN: usize = 4;
        const TASKS_PER_CHILD: usize = 6;
        let dir = tempdir().expect("tempdir");
        let root = dir.path().to_path_buf();
        // Seed the file so a child never races board creation itself.
        BoardStore::new(&root)
            .add(
                "orchestrator",
                &permissions(&[CAP_ADD]),
                NewTask {
                    id: "seed".into(),
                    title: "seed".into(),
                    brief: "seed".into(),
                },
            )
            .expect("seed board");

        let exe = std::env::current_exe().expect("current test binary");
        let mut children = Vec::new();
        for child in 0..CHILDREN {
            children.push(
                std::process::Command::new(&exe)
                    .arg("kanban::tests::child_process_board_writer")
                    .arg("--exact")
                    .arg("--ignored")
                    .arg("--nocapture")
                    .env(CHILD_BOARD_DIR_ENV, &root)
                    .env(CHILD_WRITER_ENV, child.to_string())
                    .env(CHILD_TASK_COUNT_ENV, TASKS_PER_CHILD.to_string())
                    .spawn()
                    .expect("spawn board writer child"),
            );
        }
        for mut child in children {
            let status = child.wait().expect("wait board writer child");
            assert!(status.success(), "board writer child failed: {status}");
        }

        let state = BoardStore::new(&root).load().expect("final board");
        assert_eq!(
            state.tasks.len(),
            1 + CHILDREN * TASKS_PER_CHILD,
            "a cross-process writer lost an accepted task"
        );
        for child in 0..CHILDREN {
            for index in 0..TASKS_PER_CHILD {
                let id = format!("C-{child}-{index}");
                let task = state
                    .tasks
                    .get(&id)
                    .unwrap_or_else(|| panic!("task {id} missing after child writers"));
                assert_eq!(task.state, TaskState::InProgress);
                assert_eq!(task.assignee.as_deref(), Some("builder"));
                assert_eq!(task.state_history.len(), 3);
            }
        }
        // No staging or lock leftovers that could collide with the next run.
        let board_dir = root.join(BOARD_DIRECTORY);
        let leftovers: Vec<_> = fs::read_dir(&board_dir)
            .expect("board directory")
            .filter_map(|entry| entry.ok())
            .map(|entry| entry.file_name().to_string_lossy().into_owned())
            .filter(|name| name.ends_with(".tmp"))
            .collect();
        assert!(leftovers.is_empty(), "staging files leaked: {leftovers:?}");
    }

    #[cfg(unix)]
    const CHILD_BOARD_DIR_ENV: &str = "ZEROCLAW_KANBAN_TEST_CHILD_DIR";
    #[cfg(unix)]
    const CHILD_WRITER_ENV: &str = "ZEROCLAW_KANBAN_TEST_CHILD_WRITER";
    #[cfg(unix)]
    const CHILD_TASK_COUNT_ENV: &str = "ZEROCLAW_KANBAN_TEST_CHILD_TASKS";

    /// Body for the child process in
    /// [`concurrent_child_process_mutations_never_lose_a_task`]. Ignored so a
    /// normal test run never executes it directly.
    #[cfg(unix)]
    #[test]
    #[ignore = "spawned only by concurrent_child_process_mutations_never_lose_a_task"]
    fn child_process_board_writer() {
        let Ok(root) = std::env::var(CHILD_BOARD_DIR_ENV) else {
            return;
        };
        let writer: usize = std::env::var(CHILD_WRITER_ENV)
            .expect("writer index")
            .parse()
            .expect("numeric writer index");
        let tasks: usize = std::env::var(CHILD_TASK_COUNT_ENV)
            .expect("task count")
            .parse()
            .expect("numeric task count");
        let store = BoardStore::new(Path::new(&root));
        let perms = ready_worker_permissions();
        for index in 0..tasks {
            let id = format!("C-{writer}-{index}");
            store
                .add(
                    "orchestrator",
                    &perms,
                    NewTask {
                        id: id.clone(),
                        title: format!("child task {id}"),
                        brief: "cross-process pressure".into(),
                    },
                )
                .unwrap_or_else(|error| panic!("child add {id} lost: {error}"));
            store
                .transition("orchestrator", &perms, &id, TaskAction::Ready, None, None)
                .unwrap_or_else(|error| panic!("child ready {id} lost: {error}"));
            store
                .transition("builder", &perms, &id, TaskAction::Claim, None, None)
                .unwrap_or_else(|error| panic!("child claim {id} lost: {error}"));
        }
    }

    fn write_raw_board(root: &Path, name: &str, bytes: &[u8]) {
        let board_dir = root.join(BOARD_DIRECTORY);
        fs::create_dir_all(&board_dir).expect("board directory");
        fs::write(board_dir.join(name), bytes).expect("write raw board file");
    }

    fn valid_state_with_task(id: &str) -> BoardState {
        let now = now_secs();
        let mut state = BoardState::default();
        state.tasks.insert(
            id.to_string(),
            Task {
                id: id.to_string(),
                title: format!("task {id}"),
                brief: "recovery fixture".into(),
                assignee: None,
                state: TaskState::Backlog,
                created_by: "orchestrator".into(),
                evidence: Vec::new(),
                created_at: now,
                updated_at: now,
                state_history: vec![StateHistoryEntry {
                    state: TaskState::Backlog,
                    changed_by: "orchestrator".into(),
                    reason: Some("task created".into()),
                    timestamp: now,
                }],
                blocked_reason: None,
            },
        );
        state
    }

    fn write_state(root: &Path, name: &str, state: &BoardState) {
        let bytes = serde_json::to_vec_pretty(state).expect("serialize fixture");
        write_raw_board(root, name, &bytes);
    }

    #[test]
    fn unsupported_schema_version_fails_closed_without_backup() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        write_state(
            root,
            BOARD_FILE,
            &valid_state_with_task("V1").with_schema_version(2),
        );
        let error = store
            .load()
            .expect_err("unsupported version must be refused");
        assert!(
            format!("{error:#}").contains("unsupported schema version 2"),
            "error must name the version problem: {error:#}"
        );
        assert!(
            store
                .add(
                    "orchestrator",
                    &permissions(&[CAP_ADD]),
                    NewTask {
                        id: "V2".into(),
                        title: "t".into(),
                        brief: "b".into(),
                    },
                )
                .is_err(),
            "a mutation must not overwrite state it cannot read"
        );
    }

    #[test]
    fn unsupported_schema_version_recovers_from_bounded_backup() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        write_state(
            root,
            BOARD_FILE,
            &valid_state_with_task("OLD").with_schema_version(7),
        );
        write_state(root, BOARD_BACKUP_FILE, &valid_state_with_task("GOOD"));

        let recovered = store.load().expect("backup must satisfy the load");
        assert!(recovered.tasks.contains_key("GOOD"));
        assert!(!recovered.tasks.contains_key("OLD"));
        // The primary is restored, and the backup stays untouched.
        assert_eq!(
            BoardStore::new(root)
                .load()
                .expect("restored primary loads")
                .tasks
                .len(),
            1
        );
        assert!(fs::read(root.join(BOARD_DIRECTORY).join(BOARD_FILE)).is_ok());
        assert_eq!(
            BoardStore::new(root)
                .presentation()
                .expect("presentation after restore"),
            None
        );
    }

    #[test]
    fn malformed_primary_recovers_and_preserves_backup_until_next_write() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        write_raw_board(root, BOARD_FILE, b"{not json");
        write_state(root, BOARD_BACKUP_FILE, &valid_state_with_task("KEEP"));

        let recovered = store.load().expect("backup must satisfy the load");
        assert_eq!(recovered.tasks.len(), 1);
        let backup_bytes = fs::read(root.join(BOARD_DIRECTORY).join(BOARD_BACKUP_FILE))
            .expect("backup must survive the restore");
        let backup: BoardState = serde_json::from_slice(&backup_bytes).expect("backup parses");
        assert!(backup.tasks.contains_key("KEEP"));
    }

    #[test]
    fn missing_primary_recovers_valid_backup_and_restores_it() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        let presentation = BoardPresentation {
            channel: "discord".into(),
            channel_alias: "orchestrator".into(),
            recipient: "channel-1".into(),
            thread_id: "thread-1".into(),
            message_id: "message-1".into(),
        };

        store
            .add(
                "orchestrator",
                &permissions(&[CAP_ADD]),
                NewTask {
                    id: "KEEP".into(),
                    title: "accepted task".into(),
                    brief: "survive a missing primary".into(),
                },
            )
            .expect("seed task");
        let reservation = BoardPresentationReservation {
            owner: "owner-1".into(),
            channel: presentation.channel.clone(),
            channel_alias: presentation.channel_alias.clone(),
            recipient: presentation.recipient.clone(),
            thread_id: presentation.thread_id.clone(),
        };
        store
            .reserve_presentation(reservation)
            .expect("reserve presentation");
        store
            .bind_presentation("owner-1", presentation.clone())
            .expect("bind presentation");
        store
            .add(
                "orchestrator",
                &permissions(&[CAP_ADD]),
                NewTask {
                    id: "NEWER".into(),
                    title: "newer task".into(),
                    brief: "the backup is the prior generation".into(),
                },
            )
            .expect("create backup generation");

        fs::remove_file(store.path()).expect("remove only the primary generation");
        let recovered = store.load().expect("valid backup must be recovered");
        let task = recovered.tasks.get("KEEP").expect("backup task");
        assert_eq!(task.brief, "survive a missing primary");
        assert_eq!(task.state_history.len(), 1, "history must survive recovery");
        assert_eq!(recovered.presentation, Some(presentation));
        assert!(
            !recovered.tasks.contains_key("NEWER"),
            "the backup is the prior generation, not the lost primary"
        );

        let restored = fs::read(store.path()).expect("recovery restores the primary");
        let restored: BoardState = serde_json::from_slice(&restored).expect("restored board");
        assert_eq!(restored, recovered);
    }

    #[test]
    fn recovery_restore_failure_fails_closed_and_preserves_backup() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        let backup = valid_state_with_task("KEEP");
        write_state(root, BOARD_BACKUP_FILE, &backup);
        // The lock path is a directory, so the recovery read succeeds but the
        // restore cannot acquire the existing writer lock. This is deterministic
        // and does not rely on filesystem permissions or the test user.
        fs::create_dir(root.join(BOARD_DIRECTORY).join(BOARD_LOCK_FILE))
            .expect("lock-path fixture");

        assert!(
            store.load().is_err(),
            "recovery must fail when the canonical primary cannot be restored"
        );
        let backup_bytes = fs::read(root.join(BOARD_DIRECTORY).join(BOARD_BACKUP_FILE))
            .expect("backup survives failed restore");
        let preserved: BoardState = serde_json::from_slice(&backup_bytes).expect("backup parses");
        assert_eq!(preserved, backup);
    }

    #[test]
    fn missing_primary_and_backup_start_with_an_empty_board() {
        let dir = tempdir().expect("tempdir");
        let state = BoardStore::new(dir.path()).load().expect("first load");
        assert_eq!(state, BoardState::default());
    }

    #[test]
    fn missing_primary_with_invalid_backup_fails_closed() {
        let dir = tempdir().expect("tempdir");
        write_raw_board(dir.path(), BOARD_BACKUP_FILE, b"[]");
        assert!(
            BoardStore::new(dir.path()).load().is_err(),
            "an invalid backup must not be replaced with an empty board"
        );
    }

    #[test]
    fn missing_primary_with_unreadable_backup_fails_closed() {
        let dir = tempdir().expect("tempdir");
        let board_dir = dir.path().join(BOARD_DIRECTORY);
        fs::create_dir_all(&board_dir).expect("board directory");
        // A directory where the backup belongs makes `read` fail with an I/O
        // error rather than "unusable content".
        fs::create_dir(board_dir.join(BOARD_BACKUP_FILE)).expect("backup as directory");
        assert!(
            BoardStore::new(dir.path()).load().is_err(),
            "a backup read failure must not yield an empty board"
        );
    }

    #[test]
    fn malformed_primary_and_malformed_backup_fail_closed() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        write_raw_board(root, BOARD_FILE, b"{not json");
        write_raw_board(root, BOARD_BACKUP_FILE, b"[]");
        let error = store.load().expect_err("both copies are unusable");
        assert!(
            format!("{error:#}").contains("backup"),
            "the failure must name the unusable pair: {error:#}"
        );
    }

    #[test]
    fn malformed_primary_without_backup_fails_closed() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        write_raw_board(root, BOARD_FILE, b"{broken");
        assert!(
            store.load().is_err(),
            "a lone corrupt board must not read as empty"
        );
    }

    #[test]
    fn read_errors_are_not_papered_over_by_the_backup() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        let board_dir = root.join(BOARD_DIRECTORY);
        fs::create_dir_all(&board_dir).expect("board directory");
        // A directory where the primary file belongs makes `read` fail with an
        // I/O error rather than "unusable content".
        fs::create_dir(board_dir.join(BOARD_FILE)).expect("primary as directory");
        write_state(root, BOARD_BACKUP_FILE, &valid_state_with_task("BACKUP"));
        assert!(
            store.load().is_err(),
            "an I/O failure must not be answered from different data"
        );
    }

    #[test]
    fn recovered_unsupported_backup_is_refused() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        write_raw_board(root, BOARD_FILE, b"{broken");
        write_state(
            root,
            BOARD_BACKUP_FILE,
            &valid_state_with_task("FUTURE").with_schema_version(9),
        );
        let error = store
            .load()
            .expect_err("an unsupported backup is not a recovery source");
        assert!(
            format!("{error:#}").contains("unusable too"),
            "error must reject the pair: {error:#}"
        );
    }

    #[test]
    fn writes_rotate_one_bounded_backup_generation() {
        let dir = tempdir().expect("tempdir");
        let root = dir.path();
        let store = BoardStore::new(root);
        let add = permissions(&[CAP_ADD]);
        store
            .add(
                "orchestrator",
                &add,
                NewTask {
                    id: "ONE".into(),
                    title: "one".into(),
                    brief: "one".into(),
                },
            )
            .expect("first add");
        store
            .add(
                "orchestrator",
                &add,
                NewTask {
                    id: "TWO".into(),
                    title: "two".into(),
                    brief: "two".into(),
                },
            )
            .expect("second add");
        let backup = fs::read(root.join(BOARD_DIRECTORY).join(BOARD_BACKUP_FILE))
            .expect("backup exists after the second write");
        let backup: BoardState = serde_json::from_slice(&backup).expect("backup parses");
        assert!(backup.tasks.contains_key("ONE"));
        assert!(
            !backup.tasks.contains_key("TWO"),
            "the backup is the previous generation, not the current one"
        );
        let backups = fs::read_dir(root.join(BOARD_DIRECTORY))
            .expect("board directory")
            .filter_map(|entry| entry.ok())
            .filter(|entry| {
                entry
                    .file_name()
                    .to_string_lossy()
                    .starts_with(BOARD_BACKUP_FILE)
            })
            .count();
        assert_eq!(backups, 1, "recovery surface stays bounded to one file");
    }

    fn many_task_state(count: usize, title: &str) -> BoardState {
        let mut state = BoardState::default();
        for index in 0..count {
            let id = format!("WPK-{index:04}");
            let mut task_state = valid_state_with_task(&id);
            let task = task_state.tasks.remove(&id).expect("task");
            let task = Task {
                title: format!("{title} {index}"),
                state: match index % 6 {
                    0 => TaskState::Backlog,
                    1 => TaskState::Ready,
                    2 => TaskState::InProgress,
                    3 => TaskState::InReview,
                    4 => TaskState::Done,
                    _ => TaskState::Blocked,
                },
                blocked_reason: (index % 6 == 5).then(|| "waiting on upstream".to_string()),
                ..task
            };
            state.tasks.insert(id, task);
        }
        state
    }

    #[test]
    fn bounded_render_keeps_the_limit_and_discloses_withheld_rows() {
        let state = many_task_state(400, "stress task");
        let full = render_board(&state);
        assert!(full.chars().count() > 2000, "fixture must exceed the cap");
        let bounded = render_board_with_limit(&state, 2000);
        assert!(
            bounded.chars().count() <= 2000,
            "bounded board is {} chars",
            bounded.chars().count()
        );
        assert!(bounded.contains("more tasks not shown"), "{bounded}");
        // Every rendered task row is a complete row from the full render: no
        // row was cut in half.
        for line in bounded.lines().filter(|line| line.starts_with("• `")) {
            assert!(
                full.contains(line),
                "bounded render invented a partial row: {line}"
            );
        }
        // The disclosure count matches the rows actually withheld.
        let shown = bounded
            .lines()
            .filter(|line| line.starts_with("• `"))
            .count();
        let omitted: usize = bounded
            .lines()
            .find_map(|line| {
                line.strip_prefix("_+")
                    .and_then(|rest| rest.split(' ').next())
            })
            .expect("footer count")
            .parse()
            .expect("numeric footer count");
        assert_eq!(
            shown + omitted,
            400,
            "
{bounded}"
        );
    }

    #[test]
    fn bounded_render_counts_tag_like_task_rows_before_transport_normalization() {
        let state = many_task_state(400, "before <tool_call>hidden</tool_call> after");
        let bounded = render_board_with_limit(&state, 2000);
        assert!(bounded.chars().count() <= 2000);
        let shown = bounded
            .lines()
            .filter(|line| line.starts_with("• `"))
            .count();
        let omitted: usize = bounded
            .lines()
            .find_map(|line| {
                line.strip_prefix("_+")
                    .and_then(|rest| rest.split(' ').next())
            })
            .expect("tag-like board footer")
            .parse()
            .expect("numeric tag-like footer count");
        assert_eq!(shown + omitted, 400);
    }

    #[test]
    fn bounded_render_is_exact_at_the_cap_and_unchanged_below_it() {
        let state = many_task_state(6, "small task");
        let full = render_board(&state);
        let exact = render_board_with_limit(&state, full.chars().count());
        assert_eq!(exact, full, "a board that fits must render identically");
        let one_short = full.chars().count() - 1;
        let bounded = render_board_with_limit(&state, one_short);
        assert!(
            bounded.chars().count() <= one_short,
            "a board one char over must shrink"
        );
        assert!(bounded.contains("more tasks not shown"));
    }

    #[test]
    fn bounded_render_never_splits_a_multibyte_row() {
        let mut state = BoardState::default();
        for index in 0..80 {
            let id = format!("Ü-{index:03}");
            let mut task_state = valid_state_with_task(&id);
            let task = task_state.tasks.remove(&id).expect("task");
            state.tasks.insert(
                id,
                Task {
                    title: "naïve façade — 設計 ラベル".repeat(3),
                    ..task
                },
            );
        }
        let bounded = render_board_with_limit(&state, 2000);
        assert!(bounded.chars().count() <= 2000);
        // A row cut mid-codepoint could not be a whole line of the full render.
        let full = render_board(&state);
        for line in bounded.lines().filter(|line| line.starts_with("• `")) {
            assert!(full.contains(line), "multibyte row was split: {line}");
        }
    }

    #[test]
    fn bounded_render_honours_a_cap_below_one_row() {
        let state = many_task_state(3, "tiny cap");
        let bounded = render_board_with_limit(&state, 10);
        assert_eq!(bounded.chars().count(), 10);
        assert_eq!(bounded, "**Vonix Ka");
    }
}
