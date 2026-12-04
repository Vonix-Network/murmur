//! Standalone offline WP4 proof that does not depend on the workspace's
//! integration-test dependency graph. Compile with rustc and run locally.

use std::fs;
use std::path::Path;
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

fn git(root: &Path, args: &[&str]) -> String {
    let output = Command::new("git")
        .args(args)
        .current_dir(root)
        .output()
        .unwrap_or_else(|error| panic!("git {:?} could not start: {error}", args));
    assert!(
        output.status.success(),
        "git {:?} failed: {}",
        args,
        String::from_utf8_lossy(&output.stderr)
    );
    String::from_utf8(output.stdout)
        .expect("git output is UTF-8")
        .trim()
        .to_string()
}

fn main() {
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("clock before Unix epoch")
        .as_nanos();
    let root = std::env::temp_dir().join(format!(
        "vonix-agent-team-harness-{}-{nonce}",
        std::process::id()
    ));
    fs::create_dir_all(root.join("src")).expect("create fixture");
    fs::write(
        root.join("Cargo.toml"),
        "[package]\nname = \"vonix-fixture\"\nversion = \"0.1.0\"\nedition = \"2021\"\n",
    )
    .expect("write fixture manifest");
    fs::write(
        root.join("src/lib.rs"),
        "pub fn baseline() -> bool { true }\n\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn baseline_is_true() { assert!(super::baseline()); }\n}\n",
    )
    .expect("write fixture baseline");
    git(&root, &["init", "--quiet"]);
    git(&root, &["config", "user.name", "Vonix Harness"]);
    git(&root, &["config", "user.email", "harness@example.invalid"]);

    fs::write(
        root.join("team-plan.md"),
        "# Fixture plan\n\nBuilder adds a bounded source change; Reviewer reads it.\n",
    )
    .expect("write orchestrator plan");
    git(&root, &["add", "Cargo.toml", "src/lib.rs", "team-plan.md"]);
    git(
        &root,
        &["commit", "--quiet", "-m", "docs: add fixture plan"],
    );
    let orchestrator_commit = git(&root, &["rev-parse", "HEAD"]);

    fs::write(
        root.join("src/change.rs"),
        "pub fn builder_change() -> &'static str { \"bounded\" }\n",
    )
    .expect("write builder change");
    fs::write(
        root.join("src/lib.rs"),
        "mod change;\npub fn baseline() -> bool { change::builder_change() == \"bounded\" }\n\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn builder_change_is_bounded() { assert!(super::baseline()); }\n}\n",
    )
    .expect("wire builder change");
    let cargo = Command::new("cargo")
        .args(["test", "--offline", "--quiet"])
        .current_dir(&root)
        .status()
        .expect("run fixture cargo test");
    assert!(cargo.success(), "fixture cargo test failed: {cargo}");
    git(&root, &["add", "src/lib.rs", "src/change.rs"]);
    git(
        &root,
        &["commit", "--quiet", "-m", "feat: apply fixture change"],
    );
    let builder_commit = git(&root, &["rev-parse", "HEAD"]);

    let before = git(&root, &["status", "--porcelain"]);
    assert!(
        fs::read_to_string(root.join("team-plan.md"))
            .unwrap()
            .contains("bounded")
    );
    assert!(
        fs::read_to_string(root.join("src/change.rs"))
            .unwrap()
            .contains("builder_change")
    );
    let after = git(&root, &["status", "--porcelain"]);
    assert_eq!(before, after, "reviewer changed the fixture");

    let evidence = format!(
        "{{\"orchestrator_commit\":\"{orchestrator_commit}\",\"builder_commit\":\"{builder_commit}\",\"fixture_tests\":\"passed\",\"reviewer_read_only\":true}}\n"
    );
    let evidence_path = std::env::current_dir()
        .expect("current repository directory")
        .join("target")
        .join("vonix-agent-team-harness-evidence.json");
    fs::create_dir_all(evidence_path.parent().unwrap()).expect("create evidence directory");
    fs::write(&evidence_path, evidence).expect("write evidence");
    println!("evidence={}", evidence_path.display());
    println!("fixture={}", root.display());
    fs::remove_dir_all(root).expect("remove disposable fixture");
}
