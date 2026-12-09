<!-- part of the murmur merged skill 'x-twitter-scraper' (cluster OC15); extracted verbatim from the merged body for on-demand loading -->

## Surface selection

Both surfaces keep live requests blocked until the user configures credentials
outside the conversation: an Xquik API key in the local runtime for Xquik, and a
manually completed `xurl auth` setup for xurl. Neither surface permits secrets
in prompts, code, logs, markdown, or command history, and neither permits
reporting a state change or data result without verification from the actual
surface output.
