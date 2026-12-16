---
description: Split a long code file by role/topic — plan first, behaviour unchanged, build + same test after.
argument-hint: <file> [topic]
---
Use the `workspace-2` skill, section 7. File and optional topic: $ARGUMENTS
If no file is given, run `python <skill dir>/scripts/longfiles.py . --top 5` (skill dir is usually `~/.claude/skills/workspace-2`), show the list and stop.

1. Under the threshold (3,000 lines by default)? Say so and ask whether to split anyway.
2. Build and run the tests once before touching anything. Keep the result for step 6.
3. Read the file's outline (declarations, function list, line counts per topic) — not the whole body unless needed.
4. Propose a plan, max 10 lines: `role/topic → new file`, what stays, how they connect (declarations and function calls only, no shared file-level globals). Same class: topic files (C++: one header + `Class_Topic.cpp`; C#: `partial class`; others: modules). Independent work: a subsystem or component. Wait for a yes.
5. Move code without changing behaviour. Update includes, imports and build files only as needed.
6. Build, then run the same tests as in step 2. If either differs, fix or revert the move — do not leave it broken.
7. Report: `Result / Changed (old file: N → M lines, new files) / Not verified / Next`.
