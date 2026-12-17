---
description: Workspace 2.0 — list all /ws commands.
---
Print exactly this table and nothing else:

| Command | What it does |
| --- | --- |
| `/ws-spawn <task>` | Start a sub-session the cheap way: right model, clean name, short brief |
| `/ws-route <task; task…>` | Show job, model and name for tasks (no session started) |
| `/ws-plan <task>` | Plan first: what, order, pass criteria in 10 lines, then wait for a yes |
| `/ws-brief <task>` | Write a short brief with pass criteria only |
| `/ws-judge <work>` | Final verdict against the pass criteria, not by the author |
| `/ws-audit` | Put every linked session on the right model and effort, fix unclear names |
| `/ws-model [key=value…]` | Show or change model and effort per job (`code=light`, `effort.test=low`, `shift=-1`) |
| `/ws-lighten` | Check the hub: context size, 5-hour usage, spend by model, sessions to archive |
| `/ws-handoff` | Write a short handoff note for a new session |
| `/ws-split [file]` | List long code files, or split one by role (plan first, then build + test) |
| `/ws-terse [on\|off]` | Short, exact replies for this session |
