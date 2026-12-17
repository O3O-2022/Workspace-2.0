#!/usr/bin/env python3
"""Workspace 2.0 guard: stop a sub-agent or sub-session that was started without choosing a model.

  python guard.py --on     # add the hook to ~/.claude/settings.json (a backup is written first)
  python guard.py --off    # take it out again
  python guard.py          # what Claude Code runs: PreToolUse hook, JSON on stdin

Off until you turn it on. A refused call comes back with the router's suggestion, so Claude only adds the
model and sends it again. Agent types you wrote yourself are left alone: their file sets the model. If anything goes wrong in here, the call goes through.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MATCHER = "^(Agent|Task|mcp__.*__start_session)$"
INHERITS = {"", "general-purpose", "claude", "explore", "plan"}  # your own agent types set a model in their file


def needs_model(tool, args):
    """True when this call would silently run on the parent's model."""
    if args.get("model") or os.environ.get("CLAUDE_CODE_SUBAGENT_MODEL"):
        return False
    if tool in ("Agent", "Task"):
        return (args.get("subagent_type") or "").lower() in INHERITS
    if tool.endswith("__start_session"):
        # A fork keeps its parent's model; a preset, the cloud and an accepted proposal choose their own.
        return bool(args.get("prompt")) and args.get("context") != "fork" and args.get("target") != "cloud" \
            and not args.get("preset") and not args.get("proposal_id")
    return False


def check(event):
    """Return the hook's answer for one tool call, or None to let it through."""
    tool, args = event.get("tool_name") or "", event.get("tool_input") or {}
    if not needs_model(tool, args):
        return None
    import route
    r = route.route(args.get("title") or args.get("description") or (args.get("prompt") or "")[:200])
    model = r["model"]
    if tool in ("Agent", "Task"):  # the Agent tool takes family names, not full ids
        model = next((f for f in ("haiku", "sonnet", "opus", "fable") if f in model), model)
    why = f"unsure: {r['unsure']}" if "unsure" in r else f"job: {r['job']}"
    effort = ""
    if "effort" in r:
        effort = (f' and effort "{r["effort"]}"' if tool in ("Agent", "Task")
                  else f', then set effort "{r["effort"]}" with set_session_effort')
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": f'Workspace 2.0: no model was chosen, so this would run on the parent\'s model. '
                                    f'Send the same call again with model "{model}"{effort} ({why}), or another one that fits better.'}}


def settings_path():
    folder = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    return os.path.realpath(os.path.join(folder, "settings.json"))


# Runs this file only if it is still there: a missing script would exit with 2, which blocks every call.
RUN = "import os,runpy,sys; p=sys.argv.pop(1); os.path.isfile(p) and runpy.run_path(p, run_name='__main__')"


def is_guard(hook):
    return "workspace-2/scripts/guard.py" in json.dumps(hook)


def switch(on):
    path = settings_path()
    data = {}
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8-sig") as f:
                data = json.load(f)
            hooks = data.get("hooks") or {}
            before = hooks.get("PreToolUse") or []
            groups = [{**g, "hooks": [h for h in g.get("hooks") or [] if not is_guard(h)]} if is_guard(g) else g for g in before]
        except (ValueError, AttributeError, TypeError) as e:
            sys.exit(f"Nothing changed: {path} is not in a shape I can edit ({e})")
        if groups == before:  # no guard in it yet: this is the original worth keeping
            shutil.copy2(path, path + ".before-guard")
        groups = [g for g, old in zip(groups, before) if g.get("hooks") or g == old] if groups != before else groups
    else:
        hooks, groups = {}, []
    if on:
        here = os.path.abspath(__file__).replace("\\", "/")
        groups = groups + [{"matcher": MATCHER, "hooks": [
            {"type": "command", "command": sys.executable.replace("\\", "/"), "args": ["-c", RUN, here], "timeout": 10}]}]
    hooks = {k: v for k, v in hooks.items() if k != "PreToolUse"}
    if groups:
        hooks["PreToolUse"] = groups
    data.pop("hooks", None)
    if hooks:
        data["hooks"] = hooks
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".new", "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(path + ".new", path)
    print(f"Guard is {'on' if on else 'off'}: {path}")


def main(argv):
    if argv in (["--on"], ["--off"]):
        switch(argv == ["--on"])
    elif argv:
        print(__doc__)
    else:
        try:
            answer = check(json.loads(sys.stdin.buffer.read().decode("utf-8")))
        except (Exception, SystemExit):
            answer = None
        if answer:
            print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
