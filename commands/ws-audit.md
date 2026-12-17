---
description: Put every linked session on the right model and fix unclear names. Shows a table first.
---
Use the `workspace-2` skill, section 6.

1. `list_sessions` with `linked: true`. For each, title + last 3–6 events only.
2. Pick the model and effort by job (`route.py`, which applies `shift` and `effort` from `models.json`). Idle for a long time → one tier lower (never below light). Mid-work or waiting on the user's answer → keep the model. At most one frontier.
3. Unclear name = `session-N`, `fork-N`, `Untitled`, vague verbs ("fix stuff", "continue…"), or over 45 characters → propose `[Category] verb + object — scope` in the user's language. Leave clear names alone.
4. Show: `session | state | model now → new | effort now → new | new name | reason` — only rows that change.
5. Apply with `set_session_model`, `set_session_effort` and `set_session_title`. Report: "<n> changed, <m> unchanged", plus any that failed and why.
6. List sessions that are done and will not resume as archive candidates. Do not archive without a yes.
