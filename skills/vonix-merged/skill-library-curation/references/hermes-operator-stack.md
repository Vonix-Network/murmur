# Hermes operator stack vs external agent runtimes

Pointer-only. Full procedure lives in the class-level skill `hermes-operator-stack`.

IF the owner asks to replace Hermes, add Letta/Agent Zero, or upgrade the orchestration setup, THEN load `hermes-operator-stack` and keep Hermes as the only live-host operator.

IF `web_search`/`web_extract` fails during research, THEN treat search and extract as independent backends; do not loop extract; continue from official pages via curl. Details are in that skill's `references/`.
