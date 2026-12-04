//! Offline WP4 harness: orchestrator plan -> builder change -> reviewer read-only.
//!
//! The fixture is disposable and never touches the repository containing this
//! test. Git and Cargo are run only inside the temporary fixture.

use std::fs;
use std::path::Path;
use std::process::Command;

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

    let evidence = format!(
        "{{\"orchestrator_commit\":\"{orchestrator_commit}\",\"builder_commit\":\"{builder_commit}\",\"fixture_tests\":\"passed\",\"reviewer_read_only\":true}}\n"
    );
    fs::write(root.join("vonix-evidence.json"), evidence).expect("harness evidence");
    assert!(root.join("vonix-evidence.json").is_file());
}
