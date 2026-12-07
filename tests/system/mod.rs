mod first_run_setup;
mod full_stack;
mod multi_agent_e2e;
// The harness drives the production CLI handler, which exists only in the
// agent-runtime build (the same gate `zeroclaw task` itself carries).
#[cfg(feature = "agent-runtime")]
mod vonix_agent_team_harness;
