---
description: Show or change which model and effort each job uses (code=light, effort.test=low, shift=-1).
argument-hint: [key=value …]
---
Settings to change: $ARGUMENTS

Use the `workspace-2` skill's router (skill dir is usually `~/.claude/skills/workspace-2`).

- Empty → run `python <skill dir>/scripts/route.py --show`.
- Otherwise → run it once with one `--set` per pair, e.g.
  `python <skill dir>/scripts/route.py --set code=light --set effort.test=low --set shift=-1`

Keys: a job (`plan judge hard-code code test routine repeat`) = a tier (`light standard deep frontier`); `effort.<job>` = `low medium high xhigh max` or `none`; `shift` = -3 … +1 (moves every job down or up, never up past deep); a tier = a model id from the app's model picker.

Print the table it prints, nothing else. If it refuses a value, print its one-line error. Lower models and lower effort cost less but can miss more: say so in one line only when the change puts `plan`, `judge` or `hard-code` below `deep`, or their effort below `medium`.
