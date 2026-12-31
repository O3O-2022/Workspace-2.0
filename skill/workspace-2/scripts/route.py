#!/usr/bin/env python3
"""Workspace 2.0 router: task description -> job, model tier, model id, clean session name.

Usage:
  python route.py "task description"               # JSON
  python route.py --table "task one" "task two"    # Markdown table
  python route.py --fails 1 "task"                 # failed once: effort one step up (never past high)
  python route.py --fails 2 "task"                 # failed twice: one tier up and effort high
  python route.py --effort max "task"              # the user asked for this effort: used as given
  python route.py --idle "task"                    # idle session: one tier lower
  python route.py --show                           # current settings: job -> tier, model, effort
  python route.py --set code=light --set effort.test=low --set shift=-1   # change models.json

Jobs: plan, judge, hard-code, code, test, routine, repeat. models.json maps job -> tier -> model id,
job -> effort (low, medium, high, xhigh, max; left out = not set), and "shift" moves every job down (-1, -2…)
or up (+1, never past deep).
Deterministic keyword matching (English + Korean). No network, no dependencies.
When the text is ambiguous the result has an "unsure" line: the caller decides by the table in SKILL.md.
"""
import argparse
import json
import os
import re
import sys

TIERS = ["light", "standard", "deep", "frontier"]
EFFORTS = ["low", "medium", "high", "xhigh", "max"]
AUTO_EFFORT_CAP = "high"  # failures raise effort up to here; xhigh and max only when the user asks
SHIFT_RANGE = (-3, 1)
CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models.json")

DEFAULT_JOBS = {
    "plan": "deep",          # planning, root cause, writing the brief
    "judge": "deep",         # final verdict on pictures/video/results, code review before commit
    "hard-code": "deep",     # a bug that mixes replication, physics and AI decisions
    "code": "standard",      # writing and changing code
    "test": "standard",      # writing and running tests, checking numbers
    "routine": "standard",   # translation, uploads, forms, exports
    "repeat": "light",       # collecting logs, tidying files, status questions, lookups
}

# English keywords match at the start of a word ("test" does not match "latest");
# a trailing "$" also requires the word to end there. Korean keywords match anywhere.
JOB_WORDS = {
    "plan": ["plan", "design", "root cause", "diagnos", "investigat", "architect", "write the brief",
             "write a brief", "brief for", "break down", "figure out",
             "계획", "기획", "설계", "브리프", "진단", "조사", "구조 잡"],
    "judge": ["review", "judge", "verdict", "pick the best", "choose", "approve", "look and feel",
              "critique", "final check", "final look", "check the screenshot", "check the video", "check the picture",
              "검토", "리뷰", "판정", "판단", "고르", "골라", "심사", "최종 확인"],
    "code": ["fix", "implement", "add", "write code", "write a script", "coding", "bug$", "broken", "improve", "refactor", "rewrite", "write a function", "patch", "debug",
             "build a", "create", "optimi", "split", "rename", "support", "hook up", "port$", "update", "change", "make",
             "고치", "고쳐", "수정", "구현", "추가", "만들", "리팩", "최적화", "코딩", "나누", "바꾸", "변경", "안 돼", "안돼", "안 됨", "안됨", "버그"],
    "test": ["test", "measure", "benchmark", "verify", "check the number", "check number", "re-run", "rerun",
             "profile", "수치 재", "시험", "테스트", "측정", "벤치마크", "수치 확인", "숫자 확인", "검사"],
    "routine": ["translat", "localiz", "upload", "fill", "form$", "commit", "export", "package", "screenshot",
                "re-shoot", "reshoot", "bump", "번역", "업로드", "올리", "저장", "커밋", "내보내", "패키징",
                "스크린샷", "다시 찍"],
    "repeat": ["status", "how far", "progress", "what percent", "side chat", "몇퍼", "어디까지", "진행 상황", "상태 알려",
               "collect", "gather", "tidy", "clean up", "cleanup", "sort", "list$", "move file", "move the file",
               "copy", "delete", "archive", "summar", "look up", "lookup", "read the log", "show me",
               "모으", "모아", "수집", "정리", "목록", "옮기", "요약", "찾아봐", "보여줘", "잡담"],
}

# Too vague to win when the text also names another job ("make a plan", "sort out the tests").
WEAK = {"make", "change", "sort"}
# Two steps in one task: each may belong to a different job.
STEPS = re.compile(r"\b(and|then)\b|[,;]|하고|그리고|해서|한 뒤|한 다음")

# An unknown cause needs a planner even when the sentence also says "fix".
UNKNOWN_CAUSE = ["root cause", "why$", "unknown cause", "원인", "왜 "]
FAILED = ["failed twice", "keeps failing", "failed again", "두 번 실패", "계속 실패", "또 실패"]

# Two or more of these in one coding task = hard-code.
AREAS = {
    "replication": ["replicat", "multiplayer", "netcode", "desync", "server and client", "복제", "멀티플레이", "동기화"],
    "physics": ["physic", "ragdoll", "collision", "rigid body", "rigidbody", "물리", "충돌", "래그돌"],
    "ai": ["ai$", "npc", "behavior tree", "behaviour tree", "pathfind", "bots$", "bot$", "인공지능", "길찾기", "행동 트리"],
}

CATEGORIES = [
    ("[Test]", ["test", "verify", "measure", "qa$", "benchmark", "시험", "테스트", "측정", "검사"]),
    ("[Bug]", ["bug", "fix", "broken", "crash", "glitch", "버그", "고치", "고쳐", "깨짐", "튕김", "안 됨", "안됨"]),
    ("[Store]", ["store$", "steam$", "trailer", "release", "스팀", "상점", "트레일러", "출시"]),
    ("[Research]", ["research", "investigat", "root cause", "find out", "compare", "조사", "리서치", "비교", "원인"]),
    ("[Ops]", ["build$", "ci$", "package", "deploy", "cleanup", "clean up", "tidy", "archive", "log$", "logs$",
               "빌드", "패키징", "배포", "정리", "로그"]),
    ("[Content]", ["sound", "sfx", "texture", "image", "video", "text$", "translat",
                   "소리", "텍스처", "그림", "영상", "번역"]),
    ("[Feature]", ["add", "new$", "implement", "support", "만들", "추가", "새 ", "넣", "구현"]),
]

FILLER = re.compile(r"^(please|can you|could you|i want you to|let's|go ahead and)\s+", re.I)
HANGUL = re.compile(r"[가-힣]")


def read_config():
    try:
        with open(CONFIG, encoding="utf-8-sig") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    except ValueError as e:
        sys.exit(f"models.json is not valid JSON: {e}")
    if not isinstance(data, dict):
        sys.exit('models.json: expected {"light": "<model id>", ..., "jobs": {"code": "standard", ...}}')
    return data


def check_config(data):
    """Return an error message for a bad models.json, or None."""
    for key in ("jobs", "effort"):
        if not isinstance(data.get(key, {}), dict):
            return f'models.json: "{key}" must be an object like {{"code": "..."}}'
    for t in TIERS:
        if t in data and (not isinstance(data[t], str) or not data[t].strip()):
            return f'models.json: "{t}" must be a model id from your app\'s model picker'
    for job, tier in data.get("jobs", {}).items():
        if job not in DEFAULT_JOBS or tier not in TIERS:
            return f'models.json: jobs "{job}": "{tier}" - job must be one of {list(DEFAULT_JOBS)}, tier one of {TIERS}'
    for job, effort in data.get("effort", {}).items():
        if job not in DEFAULT_JOBS or effort not in EFFORTS:
            return f'models.json: effort "{job}": "{effort}" - job must be one of {list(DEFAULT_JOBS)}, effort one of {EFFORTS}'
    shift = data.get("shift", 0)
    if isinstance(shift, bool) or not isinstance(shift, int) or not SHIFT_RANGE[0] <= shift <= SHIFT_RANGE[1]:
        return f'models.json: "shift" must be a whole number from {SHIFT_RANGE[0]} to +{SHIFT_RANGE[1]}'
    return None


def load_config():
    """Return (models, jobs, efforts, shift). Anything left out of models.json uses the built-in default."""
    data = read_config()
    error = check_config(data)
    if error:
        sys.exit(error)
    models = {t: data.get(t, t) for t in TIERS}
    jobs = dict(DEFAULT_JOBS, **data.get("jobs", {}))
    return models, jobs, dict(data.get("effort", {})), data.get("shift", 0)


def set_config(pairs):
    """Apply "key=value" changes to models.json. Every pair is checked first; nothing is written on an error."""
    data = read_config()
    for pair in pairs:
        key, sep, value = (x.strip() for x in pair.partition("="))
        if not sep or not key:
            sys.exit(f'--set "{pair}": expected key=value, e.g. code=light, effort.code=low, shift=-1, deep=<model id>')
        if key in TIERS:
            data[key] = value
        elif key in DEFAULT_JOBS:
            data.setdefault("jobs", {})[key] = value
        elif key.startswith("effort."):
            job = key[len("effort."):]
            efforts = data.setdefault("effort", {})
            if value.lower() in ("", "none", "off"):
                efforts.pop(job, None)
            else:
                efforts[job] = value
        elif key == "shift":
            try:
                data["shift"] = int(value)
            except ValueError:
                sys.exit(f'--set "{pair}": shift must be a whole number, e.g. -1')
        else:
            sys.exit(f'--set "{pair}": unknown key. Use a tier ({", ".join(TIERS)}), a job '
                     f'({", ".join(DEFAULT_JOBS)}), effort.<job> or shift')
        error = check_config(data)
        if error:
            sys.exit(f'--set "{pair}": {error}')
    if data.get("effort") == {}:
        del data["effort"]
    with open(CONFIG, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def show_config():
    models, jobs, efforts, shift = load_config()
    print("| Job | Tier | Model | Effort |")
    print("| --- | --- | --- | --- |")
    for job in DEFAULT_JOBS:
        tier = shifted(jobs[job], shift)
        print(f"| {job} | {tier} | `{models[tier]}` | {efforts.get(job, '-')} |")
    if shift:
        print(f"\nshift {shift:+d}: every job moved {abs(shift)} tier(s) {'down' if shift < 0 else 'up'} (light at the bottom, never up past deep)")


def shifted(tier, shift):
    """Move a tier by shift. Going down stops at light. Going up stops at deep: frontier stays opt-in."""
    level, deep = TIERS.index(tier), TIERS.index("deep")
    if shift < 0:
        return TIERS[max(0, level + shift)]
    if level >= deep:
        return tier
    return TIERS[min(deep, level + shift)]


def find(word, text):
    """Match object of the keyword in lower-case text, or None."""
    if HANGUL.search(word):
        return re.search(re.escape(word), text)
    whole = word.endswith("$")
    pattern = r"(?<![a-z0-9])" + re.escape(word.rstrip("$")) + (r"(?![a-z0-9])" if whole else "")
    return re.search(pattern, text)


def hits(words, text):
    return [w.strip(" $") for w in words if find(w, text)]


def pick_job(text):
    """Return (job, reason, doubt). English names the action first, Korean names it last."""
    text = FILLER.sub("", text.strip())
    low = text.lower()
    cause = hits(UNKNOWN_CAUSE, low)
    if cause:
        return "plan", f"cause unknown: {cause[0]}", None
    korean = bool(HANGUL.search(text))
    found = []  # (distance from where the action is named, job, keyword)
    for job, words in JOB_WORDS.items():
        near = [(len(low) - m.end() if korean else m.start(), job, w.strip(" $"))
                for w in words for m in [find(w, low)] if m]
        found += [min(near, key=lambda n: n[0])] if near else []
    found.sort(key=lambda n: (n[2] in WEAK, n[0]))
    areas = [a for a, words in AREAS.items() if hits(words, low)]
    if len(areas) >= 2 and (not found or found[0][1] == "code"):
        return "hard-code", "mixes " + " + ".join(areas), None
    if not found:
        return "routine", "no keyword matched", "nothing in the text says what kind of job it is"
    distance, job, word = found[0]
    # The action sits at the very start (English) or end (Korean). Further in, it may be something else.
    other = next((n for n in found[1:] if DEFAULT_JOBS[n[1]] != DEFAULT_JOBS[job]), None)
    if other and (distance > 4 or STEPS.search(low)):
        return job, word, f"could also be {other[1]} ({other[2]})"
    if distance > 15 and len(found) == 1:
        return job, word, f'the only clue is "{word}"'
    return job, word, None


def pick_tier(text, jobs, idle=False, fails=0, shift=0):
    job, reason, doubt = pick_job(text)
    if hits(FAILED, text.lower()):
        fails = max(fails, 2)
    level = TIERS.index(shifted(jobs[job], shift))
    if shift:
        reason += f"; shift {shift:+d}"
    if fails >= 2:
        level = min(len(TIERS) - 1, level + fails // 2)
        reason += f"; failed {fails}x, up to {TIERS[level]}"
    if idle:
        level = max(0, level - 1)
        reason += "; idle, one tier down"
    return job, TIERS[level], reason, doubt


def make_name(text, limit=45):
    low = text.lower()
    category = next((cat for cat, words in CATEGORIES if hits(words, low)), "[Task]")
    body = FILLER.sub("", text.strip())
    body = re.split(r"(?<=[.!?。])\s|\n|,\s*and\s| and verify| and then|그리고|하고 나서", body)[0]
    body = re.sub(r"\s+", " ", body).strip(" .")
    if body[:1].islower():
        body = body[0].upper() + body[1:]
    room = limit - len(category) - 1
    if len(body) > room:
        cut = body[:room - 1].rsplit(" ", 1)[0]
        body = (cut if len(cut) > room * 0.6 else body[:room - 1]).rstrip(" ,·-") + "…"
    return f"{category} {body}"


def pick_effort(base, fails=0, asked=None):
    """Return (effort or None, note). Failures raise it, never past AUTO_EFFORT_CAP; a value the user asked for wins."""
    if asked:
        return asked, f"effort {asked}, asked by the user"
    if not fails:
        return base, ""
    cap = EFFORTS.index(AUTO_EFFORT_CAP)
    level = EFFORTS.index(base or "medium")
    if level >= cap:  # already high, or set higher on purpose: leave it
        return EFFORTS[level], ""
    new = EFFORTS[min(cap, level + 1) if fails == 1 else cap]
    return new, f"effort up to {new}"


def route(text, idle=False, fails=0, effort=None):
    if effort is not None and effort not in EFFORTS:
        sys.exit(f"--effort {effort}: use one of {EFFORTS}")
    if hits(FAILED, text.lower()):
        fails = max(fails, 2)
    models, jobs, efforts, shift = load_config()
    job, tier, reason, doubt = pick_tier(text, jobs, idle, fails, shift)
    out = {"job": job, "tier": tier, "model": models[tier], "name": make_name(text), "reason": reason}
    chosen, note = pick_effort(efforts.get(job), fails, effort)
    if chosen:
        out["effort"] = chosen
    if note:
        out["reason"] += "; " + note
    if doubt:
        out["unsure"] = f"{doubt}; decide by the table in SKILL.md"
    if job in ("code", "hard-code"):
        out["verdict_by"] = f"another session on {models[jobs['judge']]}, not the author"
    return out


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tasks", nargs="*", metavar="task")
    p.add_argument("--table", action="store_true", help="print a Markdown table")
    p.add_argument("--idle", action="store_true", help="the session is idle: one tier lower")
    p.add_argument("--fails", type=int, default=0, metavar="N", help="times it already failed on the same problem")
    p.add_argument("--effort", choices=EFFORTS, help="effort the user asked for; used as given, even xhigh or max")
    p.add_argument("--show", action="store_true", help="print the current job -> tier, model, effort table")
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                   help="change models.json: code=light, effort.code=low, effort.code=none, shift=-1, deep=<model id>")
    a = p.parse_args(argv)
    if a.set:
        set_config(a.set)
    if a.set or a.show:
        show_config()
        return 0
    if not a.tasks:
        p.error("give a task, or use --show / --set")
    results = [route(t, a.idle, a.fails, a.effort) for t in a.tasks]
    if a.table:
        print("| Session name | Job | Tier | Model | Effort | Why |")
        print("| --- | --- | --- | --- | --- | --- |")
        for r in results:
            r = {k: v.replace("|", "\\|") for k, v in r.items()}
            if "unsure" in r:
                r["job"] += " ?"
                r["reason"] += " - unsure: " + r["unsure"].split(";")[0]
            print(f"| {r['name']} | {r['job']} | {r['tier']} | `{r['model']}` | {r.get('effort', '-')} | {r['reason']} |")
    else:
        print(json.dumps(results[0] if len(results) == 1 else results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
