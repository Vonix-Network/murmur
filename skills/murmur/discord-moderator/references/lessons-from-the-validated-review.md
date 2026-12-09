<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Lessons from the validated review

- A service being active, source being present, a public HTTP 200, or a static test passing is not proof of a real admin/customer user path.
- Provisioning all bot-owned webhooks and verifying encrypted storage does not prove an admin message displayed the correct profile name/avatar; keep that gate separate.
- Current admin realtime does not imply customer realtime. Check room authorization and event consumers for both audiences.
- A ticket list capped at 100 with client-side filtering is not search/pagination. Inspect both server query contracts and UI behavior.
- Filesystem transcripts and Discord-hosted attachment URLs are not durable transcript/attachment retention or restore proof.
- Partial-effect rows without an operator-visible reconciliation queue are operationally stranded even when the backend records reconciliation state.
- Close controls need an explicit opener/staff authorization policy; channel access alone may be too broad.
- Unknown-delivery matching needs duplicate/ambiguity handling, and pending/unknown states need durable health visibility and alerting.
- Do not inject synthetic customer messages merely to prove delivery. Use an explicitly authorized disposable ticket/channel and identity, or label the live user-path gate unverified.

Keep deployment records, review packets, and SOL output paths in the deployment evidence directory; do not copy credential values or customer ticket contents into the skill reference.

# Ticket webhook identity, live delivery, and reconciliation

Use this reference when adding live admin replies to Venary Discord tickets.
