---
name: workspace-2
description: Workspace 2.0 — run sub-sessions and sub-agents cheaply. Use whenever you are about to start a sub-session (start_session), spawn a sub-agent (Agent tool), hand off a task, split a code file of a few thousand lines, or when the user complains about token usage, weekly/5-hour limits, messy session names, or asks to "put each session on the right model". Picks the model by job (plan and judge / code and test / simple repetition), gives the session a clean name, writes a short brief with pass criteria, and keeps the hub light.
---

# Workspace 2.0

Every new session starts on **the same model as its parent**. A hub on the top model spawns ten workers on the top model, and most of them only upload files, run tests or rename strings. That is where the tokens go.

## 1. Split models by job

| Job | What it covers | Tier | Default model |
| --- | --- | --- | --- |
| `plan` | planning, finding a root cause, writing the work brief | `deep` | Opus 5.5 |
| `judge` | final verdict on pictures, video and results; code review before commit | `deep` | Opus 5.5 |
| `code` | writing and changing code | `standard` | Sonnet 5.5 |
| `hard-code` | a bug that mixes multiplayer replication, physics and AI decisions (two or more of them at once) | `deep` | Opus 5.5 |
| `test` | writing and running tests, checking numbers | `standard` | Sonnet 5.5 |
| `routine` | translation, uploads, form filling, exports | `standard` | Sonnet 5.5 |
| `repeat` | collecting logs, tidying files, status questions, one lookup | `light` | Haiku 5.5 |

When unsure, run the helper:

```bash
python scripts/route.py "fix the date format in the report"
# → {"job": "code", "tier": "standard", "model": "claude-sonnet-5-5", "name": "[Bug] Fix the date format in the report", ...}
```

It matches keywords, so it can be wrong. An `unsure` line means the text was ambiguous: ignore the pick and decide by the table. Do the same when its `reason` does not fit the task.

Rules:
- **Pass criteria come first.** The planner writes them into the brief before any code: numbers, a test, a file. Not "looks better".
- **The author does not judge.** Whoever wrote the code reports measurements; another session (`judge`) gives the final verdict against the criteria. `/ws-judge` does this.
- **Size the verdict to the change.** A second reader is not free, so:

  | Change | Who judges | What they get |
  | --- | --- | --- |
  | up to ~50 changed lines, tests pass, nothing to look at or listen to | the planner or the hub itself, in this conversation | the diff and the test output, read once |
  | anything bigger, or a picture, video, sound | one fresh sub-agent on the `judge` model | the criteria and where the result is; it answers in 10 lines or fewer |
  | login, payment, deleting data, publishing | always the fresh sub-agent, whatever the size | the same |

  If the hub wrote the change itself, it is the author: use the sub-agent.
- **Cause unknown → plan first.** Find the cause on `deep`, then hand the fix to `standard`.
- **Effort stays at `medium` or `low`.** Higher effort barely changes coding results, so thinking jobs (plan, judge, hard-code, code) run on `medium`, the rest on `low`.
- **Escalate on failure, not on fear.** Failed once on the same problem → effort one step up, same model (`route.py --fails 1`). Failed twice → one tier up and effort `high` (`--fails 2`); coding goes from Sonnet to Opus this way. On its own the router never goes past `high`.
- **`xhigh` and `max` only when the user asks.** Pass `--effort max` (or set it with `/ws-model`); the user's value is used as given, failures or not.
- **`frontier` is opt-in.** Only for something that failed twice on `deep`, one session at a time, and tell the user first.
- **Idle sessions go down a tier**, but only after a long pause (see section 2).
- Sub-agents (Agent tool): pass `model` explicitly, and `effort` when the router gives one. Without them they run on the parent's.

**These are rules, so they can be forgotten.** `python scripts/guard.py --on` adds a hook that refuses a sub-agent or sub-session started without a model and answers with the suggested one. It edits the user's `settings.json` (with a backup), so run it only when they ask; `--off` removes it.

**Other models, lower models, effort:** all in `scripts/models.json`, which `route.py` reads:

| Key | Means | Example |
| --- | --- | --- |
| `light` … `frontier` | the model id each tier uses (from the app's model picker) | `"light": "claude-haiku-5-5"` |
| `jobs` | which tier does which job | `"code": "light"` puts coding on the light model |
| `effort` | thinking effort per job: `low` `medium` `high` `xhigh` `max`; left out = not set. Failures raise it (see the rules above) | `"test": "low"` |
| `shift` | moves every job down (`-1`, `-2`…) or up (`+1`); down stops at light, up never passes deep | `-1`: Opus jobs → Sonnet, Sonnet jobs → Haiku |

Change it with `/ws-model` or `route.py --set code=light --set effort.test=low --set shift=-1`; `route.py --show` prints the result. Every value is checked; a bad one changes nothing. Lower models and lower effort cost less but miss more: keep `plan`, `judge` and `hard-code` on `deep` with at least `medium` unless the user asks otherwise.

## 2. Switch the model at the start, not in the middle

If `start_session` takes a `model`, pass it. If not, call `set_session_model` right after it returns. Pass the router's `effort` to `start_session` too (it takes `effort`); otherwise call `set_session_effort` right after. Skip it when the router gives none.

**Limit:** a new session can only use the hub's model family or a cheaper one, and effort at or below the hub's. A hub on Sonnet cannot start an Opus planner, and a hub on `medium` cannot start a `high` session. When the pick is above the hub, start it anyway and tell the user in one line to raise that session's model or effort in the app.

**Do not switch a session that is mid-work.** The prompt cache belongs to one model, so after a switch the whole conversation is read again at full price. Good moments: right after the start, or after a long pause when the cache has expired anyway.

**Known quirk:** in auto permission mode a hook may rewrite the call (it adds a `session` label) and the classifier then asks you to re-issue it. Re-send the call **once, with exactly the input the error quotes**, and nothing else in that response. If it is refused again, tell the user which session to switch by hand.

You cannot switch your own session. Tell the user to pick the model in the app's model menu.

## 3. Name it so the sidebar reads like a task list

Format: `[Category] verb + object — scope`, at most 45 characters, in the user's language.

`[Bug]` broken · `[Feature]` new behaviour · `[Test]` measuring, QA · `[Content]` sound, text, images · `[Store]` store page, trailer, release · `[Research]` read-only investigation · `[Ops]` builds, CI, housekeeping

Bad: `session-15`, `Fix stuff`. Good: `[Bug] Login button stays grey — mobile`.

`route.py` proposes a name; edit it if it reads badly. Rename with `set_session_title`.

## 4. Brief short, report once

The brief is the only context a fresh session has, and every word is re-read on every turn.

```
Goal: <one sentence>
Already known: <facts that save it a search; nothing it can grep in seconds>
Look at: <2-5 files or docs>
Pass criteria: <numbers, a test, a file — written by the planner, before the work>
Judged by: <another session on the judge model, not the author>
Rules: <only the ones it would otherwise break>
Report: once, at the end: Result / Changed / Not done / Next, in <language>.
Do not end your turn while waiting on a build or a long run — keep going until done.
```

Leave out `Judged by` when nothing needs a verdict (collecting logs, uploads).
Never write "read the whole CLAUDE.md" (it is already loaded). Never paste file contents the session can read itself.

**Why "do not end your turn while waiting":** in hosts that do not wake a session, ending the turn leaves it idle, and the hub burns tokens nudging it.

## 5. Keep the hub light

The hub's context is re-read on every turn, so the hub is usually the biggest spender.

- Relay only decisions and finished results to the user, not every child note.
- Give new work to a new, small session. Send a follow-up to the old one only if it needs what that session knows.
- Use `get_session` / `list_events` with a small `limit` instead of full transcripts.
- When the hub's context passes ~200k tokens, ask the user to run `/compact`.
- Check `get_usage` before fanning out. If the 5-hour window is above ~60%, run two or three sessions, not six.
- `python scripts/usage.py --days 7` shows what each model really used on this computer, at list prices, next to the same tokens on the top model.
- Offer to archive sessions that are done and will not be resumed.

## 6. Audit on demand ("put every session on the right model")

1. `list_sessions` with `linked: true`.
2. For each session, read its title and the last few events (`limit` 3-6).
3. Classify with the table in section 1. Idle for a long time → one tier lower. Mid-work → leave the model alone. Unclear name (`session-15`) → propose a real one.
4. Show the user a table: session · new model · new name · one-line reason. Then apply.

## 7. Split code files that reach a few thousand lines

**Threshold: 3,000 lines** (`split_lines` in `models.json`). Find them with `python scripts/longfiles.py <project>`.

- **Plan first.** List `role/topic → new file` and what stays; get a yes. The plan is a `plan` job, the move is a `code` job.
- **Behaviour unchanged.** Only move code. No fixes, renames or clean-ups in the same step.
- **Build and run the same test right after** each move, and compare with the result from before it. If it differs, fix or undo the move.
- **Connect only through declarations and function calls** (headers, imports, public functions). No shared file-level globals: pass the value, or keep it behind a function in the one file that owns it.
- A new feature starts in its own file, so the old one does not grow.
- Under the threshold, leave the file alone unless the user asks.

`/ws-split <file>` runs this step by step.

## 8. Talk short, stay exact

- Cut filler, restating, narrating next steps, repeating tool output, options you won't take.
- Never cut numbers, paths, names, commands, error text, risks, or "not / only if / except".
- Plain whole sentences. If two readings are possible, reword.
- End-of-task report, same order every time: `Result / Changed / Not done / Next`.
- Be longer only when short would cause a wrong action.

For every session, install `output-styles/workspace-terse.md` as the output style. For one session, `/ws-terse`.

## 9. Plan first on big work

- **Big work** (a new feature, edits across several files, a design): before starting, show what will be built, in what order, and the pass criteria, in 10 lines or fewer. Start only after the user says yes.
- **Small work** (a typo, a one-spot edit, a question): just do it.
- Do not ask again if the user already approved a plan or said "just do it". Loops and sub-agents that run on their own take the pass criteria in their brief as the plan.

`/ws-plan <task>` makes the plan on request.

## Slash commands

`/ws` list · `/ws-spawn` sections 1–4 in one go · `/ws-route` section 1, table only · `/ws-brief` section 4 · `/ws-judge` verdict against the pass criteria · `/ws-audit` section 6 · `/ws-model` models and effort (section 1) · `/ws-lighten` section 5 · `/ws-handoff` handoff note · `/ws-split` section 7 · `/ws-terse` section 8 · `/ws-plan` section 9

## What this skill does not do

- It does not change permission modes, push code, or publish anything.
- It does not pick a model more expensive than the user's current one without saying so.
- It does not know your bill. `usage.py` uses API list prices; a subscription counts differently.
