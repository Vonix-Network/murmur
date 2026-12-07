//! Offline WP4 harness: orchestrator plan -> builder change -> reviewer read-only.
//!
//! The fixture is disposable and never touches the repository containing this
//! test. Git and Cargo are run only inside the temporary fixture.

use std::fs;
use std::path::Path;
use std::process::Command;

use zeroclaw_channels::kanban::{
    BoardPermissions, BoardStore, CAP_ADD, CAP_CHECKOFF, CAP_CLAIM, CAP_COMPLETE, CAP_LIST,
    CAP_READY, NewTask, TaskAction, TaskState,
};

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

    // Runtime board phase: this uses the real persistent board implementation
    // against the disposable fixture's canonical data directory. The profiles
    // below model the least-privilege WP4 route, rather than bypassing it with
    // prompt text or test-only mutation helpers.
    let board = BoardStore::new(root.join("runtime-data").as_path());
    let orchestrator = BoardPermissions::from_capabilities(
        [CAP_ADD, CAP_READY, CAP_LIST]
            .into_iter()
            .map(str::to_string),
    );
    let worker = BoardPermissions::from_capabilities(
        [CAP_CLAIM, CAP_COMPLETE, CAP_LIST]
            .into_iter()
            .map(str::to_string),
    );
    let reviewer = BoardPermissions::from_capabilities(
        [CAP_CHECKOFF, CAP_LIST].into_iter().map(str::to_string),
    );
    let task = board
        .add(
            "orchestrator",
            &orchestrator,
            NewTask {
                id: "WPK-2026-12-07-trial".to_string(),
                title: "Board-driven WP4 trial".to_string(),
                brief: "Move a real fixture change through the runtime board".to_string(),
            },
        )
        .expect("board task creation");
    assert_eq!(task.state, TaskState::Backlog);
    board
        .transition(
            "orchestrator",
            &orchestrator,
            &task.id,
            TaskAction::Ready,
            None,
            None,
        )
        .expect("board ready transition");
    board
        .transition("builder", &worker, &task.id, TaskAction::Claim, None, None)
        .expect("board claim transition");
    let refused_without_evidence = board.transition(
        "builder",
        &worker,
        &task.id,
        TaskAction::Complete,
        None,
        None,
    );
    assert!(
        refused_without_evidence.is_err(),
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
    board
        .transition(
            "builder",
            &worker,
            &task.id,
            TaskAction::Complete,
            Some(&evidence),
            None,
        )
        .expect("board completion with real evidence");
    assert_eq!(
        board.load().expect("board after completion").tasks[&task.id].state,
        TaskState::InReview
    );
    let reviewer_checkoff = board
        .transition(
            "reviewer",
            &reviewer,
            &task.id,
            TaskAction::Checkoff,
            None,
            None,
        )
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
        "{{\"orchestrator_commit\":\"{orchestrator_commit}\",\"builder_commit\":\"{builder_commit}\",\"builder_tree\":\"{builder_tree}\",\"fixture_tests\":\"passed\",\"board_task\":\"{}\",\"board_state\":\"Done\",\"reviewer_read_only\":true}}\n",
        task.id
    );
    fs::write(root.join("vonix-evidence.json"), evidence_report).expect("harness evidence");
    assert!(root.join("vonix-evidence.json").is_file());
}
