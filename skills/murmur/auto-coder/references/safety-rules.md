<!-- part of the murmur merged skill 'auto-coder' (cluster OC3); extracted verbatim from the merged body for on-demand loading -->

## Safety Rules

- **Never** delete files, directories, or git branches without explicit user confirmation.
- **Never** run destructive shell commands (`rm -rf`, `git reset --hard`, `git push --force`) without explicit user confirmation.
- **Never** commit or push code unless the user asks you to.
- **Never** modify `.env` files, credentials, secrets, or CI/CD pipeline configs unless that is the stated task.
- If a test suite does not exist, note this to the user rather than silently skipping validation.
- If you encounter code that looks intentionally written a certain way (even if you disagree with the style), preserve it unless the user specifically asks for a refactor.
