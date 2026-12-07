//! Offline WP4 harness: orchestrator plan -> builder change -> reviewer read-only.
//!
//! The fixture is disposable and never touches the repository containing this
//! test. Git and Cargo are run only inside the temporary fixture.
//!
//! The board half of the trial runs through the **production** surfaces, not a
//! private copy of them: the orchestrator add/ready verbs call
//! `zeroclaw::task_cli::handle_task_command` (the exact handler
//! `zeroclaw task --profile …` uses), the builder claim and reviewer checkoff
//! call the Discord `/task` parser plus `BoardStore`, and the returned
//! `DiscordTaskCommand` is what the channel route executes. Live Discord
//! Gateway/thread delivery is unavailable offline and is not claimed here.

use std::fs;
use std::path::Path;
use std::process::Command;

use zeroclaw::TaskCommands;
use zeroclaw::task_cli::{TaskOutput, handle_task_command};
use zeroclaw_channels::kanban::{
    BoardStore, CAP_ADD, CAP_CHECKOFF, CAP_CLAIM, CAP_COMPLETE, CAP_LIST, CAP_PRESENT, CAP_READY,
    DiscordTaskCommand, TaskState, parse_discord_command, permissions_for_agent,
};
use zeroclaw_config::schema::{AliasedAgentConfig, Config, RiskProfileConfig};

#[derive(Default)]
struct CapturedLines(Vec<String>);

impl TaskOutput for CapturedLines {
    fn line(&mut self, text: &str) {
        self.0.push(text.to_string());
    }
}

fn config_for_fixture(data_dir: &Path) -> Config {
    let mut config = Config {
        data_dir: data_dir.to_path_buf(),
        ..Config::default()
    };
    for (alias, capabilities) in [
        (
            "orchestrator",
            vec![CAP_ADD, CAP_READY, CAP_LIST, CAP_PRESENT],
        ),
        ("builder", vec![CAP_CLAIM, CAP_COMPLETE, CAP_LIST]),
        ("reviewer", vec![CAP_CHECKOFF, CAP_LIST]),
    ] {
        config.agents.insert(
            alias.to_string(),
            AliasedAgentConfig {
                risk_profile: format!("{alias}-risk").into(),
                ..AliasedAgentConfig::default()
            },
        );
        config.risk_profiles.insert(
            format!("{alias}-risk"),
            RiskProfileConfig {
                allowed_tools: capabilities.into_iter().map(str::to_string).collect(),
                ..RiskProfileConfig::default()
            },
        );
    }
    config
}

/// Drive the production CLI handler and assert the write it reports.
fn cli_task(config: &Config, profile: &str, command: &TaskCommands) {
    let mut out = CapturedLines::default();
    handle_task_command(config, profile, command, &mut out)
        .unwrap_or_else(|error| panic!("CLI task verb for {profile} failed: {error:#}"));
    assert!(
        !out.0.is_empty(),
        "a successful CLI verb must report through stdout"
    );
}

/// Parse the production Discord `/task` command and require the shape the
/// route executes.
fn discord_command(content: &str) -> DiscordTaskCommand {
    parse_discord_command(content)
        .unwrap_or_else(|| panic!("{content:?} must be reserved by the Discord parser"))
        .unwrap_or_else(|error| panic!("{content:?} must parse: {error:#}"))
}

fn run_git(root: &Path, args: &[&str]) -> String {
    let output = Command::new("git")
        .args(args)
        .current_dir(root)
        .output()
        .unwrap_or_else(|error| panic!("git {:?} failed to start: {error}", args));
    assert!(
        output.status.success(),
        "git {:?} failed: {}",
        args,
        String::from_utf8_lossy(&output.stderr)
    );
    String::from_utf8(output.stdout)
        .unwrap_or_else(|error| panic!("git {:?} returned non-UTF-8 output: {error}", args))
        .trim()
        .to_string()
}

#[test]
fn vonix_team_fixture_produces_commit_test_and_read_only_review_evidence() {
    let fixture = tempfile::tempdir().expect("temporary fixture");
    let root = fixture.path();
    fs::create_dir_all(root.join("src")).expect("fixture source directory");
    fs::write(
        root.join("Cargo.toml"),
        "[package]\nname = \"vonix-fixture\"\nversion = \"0.1.0\"\nedition = \"2021\"\n",
    )
    .expect("fixture manifest");
    fs::write(
        root.join("src/lib.rs"),
        "pub fn baseline() -> bool { true }\n\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn baseline_is_true() { assert!(super::baseline()); }\n}\n",
    )
    .expect("fixture baseline");

    run_git(root, &["init", "--quiet"]);
    run_git(root, &["config", "user.name", "Vonix Harness"]);
    run_git(root, &["config", "user.email", "harness@example.invalid"]);

    // Runtime board phase — production entrypoints only.
    //
    // The orchestrator adds and promotes the task through the same library
    // handler the `zeroclaw task` binary dispatches. The builder/reviewer verbs
    // are expressed as the Discord `/task` text the channel ingress reserves;
    // the production parser yields the command the route executes. This keeps
    // the harness on routed surfaces without pretending a live Gateway exists.
    let data_dir = root.join("runtime-data");
    let config = config_for_fixture(&data_dir);
    cli_task(
        &config,
        "orchestrator",
        &TaskCommands::Add {
            id: "WPK-2026-12-07-trial".to_string(),
            title: "Board-driven WP4 trial".to_string(),
            brief: "Move a real fixture change through the runtime board".to_string(),
        },
    );
    cli_task(
        &config,
        "orchestrator",
        &TaskCommands::State {
            id: "WPK-2026-12-07-trial".to_string(),
            action: "ready".to_string(),
            evidence: None,
            reason: None,
        },
    );

    let board = BoardStore::new(&data_dir);
    let mut loaded = board.load().expect("board after the CLI phase");
    let task = loaded
        .tasks
        .remove("WPK-2026-12-07-trial")
        .expect("CLI-created task");
    assert_eq!(task.state, TaskState::Ready);
    assert_eq!(task.created_by, "orchestrator");

    // Builder claim through the Discord command grammar the ingress reserves.
    let DiscordTaskCommand::State {
        task_id: claimed_id,
        action: claim,
        ..
    } = discord_command("/task state WPK-2026-12-07-trial claim")
    else {
        panic!("the claim command must parse into a state transition");
    };
    assert_eq!(claimed_id, task.id);
    let worker = permissions_for_agent(&config, "builder").expect("builder capabilities");
    board
        .transition("builder", &worker, &claimed_id, claim, None, None)
        .expect("board claim transition via the routed command");

    // Completion without evidence is refused by the state machine, through the
    // same routed command shape.
    let DiscordTaskCommand::State { action, .. } =
        discord_command("/task state WPK-2026-12-07-trial complete")
    else {
        panic!("the completion command must parse into a state transition");
    };
    assert!(
        board
            .transition("builder", &worker, &task.id, action, None, None)
            .is_err(),
        "completion without evidence must be refused by runtime state enforcement"
    );

    // Orchestrator phase: write and commit an explicit plan.
    fs::write(
        root.join("team-plan.md"),
        "# Fixture plan\n\nBuilder adds a bounded source change; Reviewer reads it.\n",
    )
    .expect("orchestrator plan");
    run_git(root, &["add", "Cargo.toml", "src/lib.rs", "team-plan.md"]);
    run_git(root, &["commit", "--quiet", "-m", "docs: add fixture plan"]);
    let orchestrator_commit = run_git(root, &["rev-parse", "HEAD"]);

    // Builder phase: change only inside the disposable workspace and prove the
    // fixture compiles without resolving any external dependency.
    fs::write(
        root.join("src/change.rs"),
        "pub fn builder_change() -> &'static str { \"bounded\" }\n",
    )
    .expect("builder change");
    fs::write(
        root.join("src/lib.rs"),
        "mod change;\npub fn baseline() -> bool { change::builder_change() == \"bounded\" }\n\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn builder_change_is_bounded() { assert!(super::baseline()); }\n}\n",
    )
    .expect("builder integration");
    let cargo = Command::new("cargo")
        .args(["test", "--offline", "--quiet"])
        .current_dir(root)
        .output()
        .expect("cargo test in fixture");
    assert!(
        cargo.status.success(),
        "fixture cargo test failed: {}",
        String::from_utf8_lossy(&cargo.stderr)
    );
    run_git(root, &["add", "src/lib.rs", "src/change.rs"]);
    run_git(
        root,
        &["commit", "--quiet", "-m", "feat: apply fixture change"],
    );
    let builder_commit = run_git(root, &["rev-parse", "HEAD"]);
    let builder_tree = run_git(root, &["rev-parse", "HEAD^{tree}"]);
    let fixture_tests = "cargo test --offline --quiet: passed";
    let evidence = format!("commit={builder_commit} tree={builder_tree} tests={fixture_tests}");
    // The evidence carries spaces, so the routed command must quote it exactly
    // as an operator would in Discord.
    let completion = format!("/task state {} complete --evidence \"{evidence}\"", task.id);
    let DiscordTaskCommand::State { action, .. } = discord_command(&completion) else {
        panic!("the evidence command must parse into a state transition");
    };
    board
        .transition("builder", &worker, &task.id, action, Some(&evidence), None)
        .expect("board completion with real evidence");
    assert_eq!(
        board.load().expect("board after completion").tasks[&task.id].state,
        TaskState::InReview
    );

    // Reviewer checkoff through the reserved command, authorized by the
    // reviewer profile's own capability resolution.
    let DiscordTaskCommand::State {
        task_id: checkoff_id,
        action: checkoff,
        ..
    } = discord_command(&format!("/task state {id} checkoff", id = task.id))
    else {
        panic!("the checkoff command must parse into a state transition");
    };
    let reviewer = permissions_for_agent(&config, "reviewer").expect("reviewer capabilities");
    let reviewer_checkoff = board
        .transition("reviewer", &reviewer, &checkoff_id, checkoff, None, None)
        .expect("board reviewer checkoff");
    assert_eq!(reviewer_checkoff.task.state, TaskState::Done);
    assert_eq!(reviewer_checkoff.task.assignee.as_deref(), Some("builder"));
    assert_eq!(reviewer_checkoff.task.evidence[0].value, evidence);
    assert_eq!(reviewer_checkoff.task.state_history.len(), 5);

    // Reviewer phase: snapshot Git state, read the plan/change, and do not
    // write to the fixture. The evidence file is produced by the harness after
    // the read-only assertion, not by the reviewer operation.
    let before_review = run_git(root, &["status", "--porcelain"]);
    let plan = fs::read_to_string(root.join("team-plan.md")).expect("reviewer plan read");
    let change = fs::read_to_string(root.join("src/change.rs")).expect("reviewer change read");
    assert!(plan.contains("bounded source change"));
    assert!(change.contains("builder_change"));
    let after_review = run_git(root, &["status", "--porcelain"]);
    assert_eq!(before_review, after_review, "reviewer must be read-only");

    let evidence_report = format!(
        "{{\"orchestrator_commit\":\"{orchestrator_commit}\",\"builder_commit\":\"{builder_commit}\",\"builder_tree\":\"{builder_tree}\",\"fixture_tests\":\"passed\",\"cli_route\":\"zeroclaw::task_cli::handle_task_command\",\"discord_route\":\"kanban::parse_discord_command\",\"board_task\":\"{}\",\"board_state\":\"Done\",\"reviewer_read_only\":true}}\n",
        task.id
    );
    fs::write(root.join("vonix-evidence.json"), evidence_report).expect("harness evidence");
    assert!(root.join("vonix-evidence.json").is_file());
}
