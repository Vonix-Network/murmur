//! CLI dispatch for the durable Vonix Kanban board.
//!
//! This is the production `zeroclaw task --profile <alias> ...` path, kept in
//! the library (not the binary) so the exact dispatch the binary runs can be
//! driven by tests and by the WP4 system harness without spawning a process.
//! Authorization comes only from the named agent's risk-profile capabilities;
//! there is no second policy source here.

use anyhow::{Context, Result};

use crate::TaskCommands;
use crate::config::Config;
use zeroclaw_channels::kanban::{
    BoardPermissions, BoardStore, NewTask, TaskAction, TaskFilter, TaskState, permissions_for_agent,
};
use zeroclaw_runtime::i18n::{get_required_cli_string, get_required_cli_string_with_args};

/// Where a CLI verb writes its user-facing lines. A real run uses stdout; a
/// test or harness captures them without a process boundary.
pub trait TaskOutput {
    fn line(&mut self, text: &str);
}

/// The stdout writer the binary uses.
#[derive(Debug, Default)]
pub struct StdoutTaskOutput;

impl TaskOutput for StdoutTaskOutput {
    fn line(&mut self, text: &str) {
        println!("{text}");
    }
}

/// Apply one CLI Kanban verb against the canonical board file, authorized by
/// the selected agent's existing risk-profile capabilities.
pub fn handle_task_command(
    config: &Config,
    profile: &str,
    command: &TaskCommands,
    out: &mut dyn TaskOutput,
) -> Result<()> {
    let permissions: BoardPermissions = permissions_for_agent(config, profile)?;
    let store = BoardStore::new(&config.data_dir);
    match command {
        TaskCommands::Add { id, title, brief } => {
            let task = store.add(
                profile,
                &permissions,
                NewTask {
                    id: id.clone(),
                    title: title.clone(),
                    brief: brief.clone(),
                },
            )?;
            out.line(&get_required_cli_string_with_args(
                "cli-kanban-task-added",
                &[("id", &task.id), ("state", task.state.label())],
            ));
        }
        TaskCommands::List {
            state,
            assignee,
            mine,
            json,
        } => {
            let state = state
                .as_deref()
                .map(|value| {
                    TaskState::parse(value).with_context(|| format!("unknown task state `{value}`"))
                })
                .transpose()?;
            let tasks = store.list(
                profile,
                &permissions,
                &TaskFilter {
                    state,
                    assignee: assignee.clone(),
                    mine: *mine,
                },
            )?;
            if *json {
                out.line(&serde_json::to_string_pretty(&tasks)?);
            } else {
                out.line(&get_required_cli_string("cli-kanban-header"));
                if tasks.is_empty() {
                    out.line(&get_required_cli_string("cli-kanban-list-empty"));
                } else {
                    for task in tasks {
                        let assignee = task.assignee.as_deref().unwrap_or("unassigned");
                        out.line(&get_required_cli_string_with_args(
                            "cli-kanban-list-item",
                            &[
                                ("id", &task.id),
                                ("state", task.state.label()),
                                ("assignee", assignee),
                                ("title", &task.title),
                            ],
                        ));
                    }
                }
            }
        }
        TaskCommands::State {
            id,
            action,
            evidence,
            reason,
        } => {
            let action = TaskAction::parse(action).with_context(
                || "task action must be ready, claim, complete, checkoff, block, or unblock",
            )?;
            let mutation = store.transition(
                profile,
                &permissions,
                id,
                action,
                evidence.as_deref(),
                reason.as_deref(),
            )?;
            out.line(&get_required_cli_string_with_args(
                "cli-kanban-state-changed",
                &[
                    ("id", &mutation.task.id),
                    ("state", mutation.task.state.label()),
                    ("profile", profile),
                ],
            ));
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use zeroclaw_config::schema::{AliasedAgentConfig, RiskProfileConfig};

    #[derive(Debug, Default)]
    struct CapturedOutput(Vec<String>);

    impl TaskOutput for CapturedOutput {
        fn line(&mut self, text: &str) {
            self.0.push(text.to_string());
        }
    }

    fn config_with_profiles(data_dir: &std::path::Path, profiles: &[(&str, &[&str])]) -> Config {
        let mut config = Config {
            data_dir: data_dir.to_path_buf(),
            ..Config::default()
        };
        for (alias, capabilities) in profiles {
            config.agents.insert(
                (*alias).to_string(),
                AliasedAgentConfig {
                    risk_profile: format!("{alias}-risk").into(),
                    ..AliasedAgentConfig::default()
                },
            );
            config.risk_profiles.insert(
                format!("{alias}-risk"),
                RiskProfileConfig {
                    allowed_tools: capabilities.iter().map(|cap| (*cap).to_string()).collect(),
                    ..RiskProfileConfig::default()
                },
            );
        }
        config
    }

    fn run(config: &Config, profile: &str, command: &TaskCommands) -> Result<Vec<String>> {
        let mut out = CapturedOutput::default();
        handle_task_command(config, profile, command, &mut out)?;
        Ok(out.0)
    }

    #[test]
    fn cli_add_list_and_state_route_through_the_production_handler() {
        let dir = tempfile::tempdir().expect("tempdir");
        let config = config_with_profiles(
            dir.path(),
            &[
                (
                    "orchestrator",
                    &["kanban.task.add", "kanban.task.list", "kanban.task.ready"],
                ),
                ("builder", &["kanban.task.list", "kanban.task.claim"]),
            ],
        );

        let added = run(
            &config,
            "orchestrator",
            &TaskCommands::Add {
                id: "WPK-CLI-1".into(),
                title: "CLI route".into(),
                brief: "prove the dispatch".into(),
            },
        )
        .expect("add through the CLI handler");
        assert!(
            added.iter().any(|line| line.contains("WPK-CLI-1")),
            "add must report the task: {added:?}"
        );
        // The rendered line comes from the Fluent catalogue, not a fallback.
        assert!(
            added[0].contains("added in") && !added[0].contains("{$"),
            "rendered i18n line, got: {added:?}"
        );

        run(
            &config,
            "orchestrator",
            &TaskCommands::State {
                id: "WPK-CLI-1".into(),
                action: "ready".into(),
                evidence: None,
                reason: None,
            },
        )
        .expect("ready through the CLI handler");

        let listed = run(
            &config,
            "builder",
            &TaskCommands::List {
                state: Some("ready".into()),
                assignee: None,
                mine: false,
                json: true,
            },
        )
        .expect("json list through the CLI handler");
        let json = listed.join("\n");
        let tasks: serde_json::Value = serde_json::from_str(&json).expect("list --json emits JSON");
        assert_eq!(tasks[0]["id"], "WPK-CLI-1");
        assert_eq!(tasks[0]["state"], "Ready");

        let stored = BoardStore::new(dir.path()).load().expect("board");
        assert_eq!(stored.tasks["WPK-CLI-1"].state, TaskState::Ready);
    }

    #[test]
    fn cli_refuses_a_profile_without_the_verb_capability_or_agent() {
        let dir = tempfile::tempdir().expect("tempdir");
        let config = config_with_profiles(dir.path(), &[("builder", &["kanban.task.list"])]);
        let error = run(
            &config,
            "builder",
            &TaskCommands::Add {
                id: "DENIED".into(),
                title: "denied".into(),
                brief: "denied".into(),
            },
        )
        .expect_err("add requires kanban.task.add");
        assert!(
            error.to_string().contains("not authorized"),
            "unexpected error: {error:#}"
        );
        assert!(
            BoardStore::new(dir.path())
                .load()
                .expect("board")
                .tasks
                .is_empty(),
            "a refused verb must not write the board"
        );

        let missing = run(
            &config,
            "ghost",
            &TaskCommands::List {
                state: None,
                assignee: None,
                mine: false,
                json: false,
            },
        )
        .expect_err("an unconfigured agent has no capabilities");
        assert!(
            missing.to_string().contains("not configured"),
            "unexpected error: {missing:#}"
        );
    }

    #[test]
    fn cli_task_state_rejects_unknown_verbs_and_states() {
        let dir = tempfile::tempdir().expect("tempdir");
        let config = config_with_profiles(
            dir.path(),
            &[("orchestrator", &["kanban.task.add", "kanban.task.list"])],
        );
        run(
            &config,
            "orchestrator",
            &TaskCommands::Add {
                id: "WPK-CLI-2".into(),
                title: "t".into(),
                brief: "b".into(),
            },
        )
        .expect("seed");
        let bad_action = run(
            &config,
            "orchestrator",
            &TaskCommands::State {
                id: "WPK-CLI-2".into(),
                action: "teleport".into(),
                evidence: None,
                reason: None,
            },
        )
        .expect_err("unknown action");
        assert!(bad_action.to_string().contains("task action must be"));

        let bad_state = run(
            &config,
            "orchestrator",
            &TaskCommands::List {
                state: Some("limbo".into()),
                assignee: None,
                mine: false,
                json: false,
            },
        )
        .expect_err("unknown state filter");
        assert!(bad_state.to_string().contains("unknown task state"));
    }
}
