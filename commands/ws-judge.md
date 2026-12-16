---
description: Final verdict on finished work against its pass criteria, by someone other than the author.
argument-hint: <session, branch, file or picture>
---
Use the `workspace-2` skill, section 1 ("The author does not judge"). Judge: $ARGUMENTS

1. Find the pass criteria in the brief. None written → propose some, wait for a yes, then judge.
2. Size it first: `git diff --shortstat`.
   - Up to ~50 changed lines, tests pass, nothing to look at or listen to, and this conversation did not write it → judge here from the diff and the test output. No new session.
   - Everything else, and always for login, payment, deleting data or publishing → one fresh sub-agent on the `judge` model. Give it the criteria and where the result is, not your opinion and not the history. Ask for 10 lines or fewer.
3. The judge looks at the real thing: opens the picture or video, reads the diff, runs the test again. The author's report is not proof. Read only what a criterion needs.
4. Show: `criterion | required | measured | pass / fail / not checked`.
5. Verdict in one line: `PASS`, or `FAIL: <what is missing>`. "Not checked" is not a pass.
6. On fail, send the table back to the author. Second fail on the same problem → one tier up (`route.py --fails 2`).

Change nothing while judging.
