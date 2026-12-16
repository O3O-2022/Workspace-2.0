#!/usr/bin/env python3
"""Workspace 2.0 router: task description -> job, model tier, model id, clean session name.

Usage:
  python route.py "task description"               # JSON
  python route.py --table "task one" "task two"    # Markdown table
  python route.py --fails 2 "task"                 # failed twice on the same problem: one tier up
  python route.py --idle "task"                    # idle session: one tier lower

Jobs: plan, judge, hard-code, code, test, routine, repeat. models.json maps job -> tier -> model id.
Deterministic keyword matching (English + Korean). No network, no dependencies.
"""
import argparse
import json
import os
import re
import sys

TIERS = ["light", "standard", "deep", "frontier"]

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
    "code": ["fix", "implement", "add", "write code", "coding", "improve", "refactor", "rewrite", "write a function", "patch", "debug",
             "build a", "create", "optimi", "split", "rename", "support", "hook up", "port$", "update", "change", "make",
             "고치", "고쳐", "수정", "구현", "추가", "만들", "리팩", "최적화", "코딩", "나누", "바꾸", "변경"],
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


def load_config():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models.json")
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    except ValueError as e:
        sys.exit(f"models.json is not valid JSON: {e}")
    if not isinstance(data, dict) or not isinstance(data.get("jobs", {}), dict):
        sys.exit('models.json: expected {"light": "<model id>", ..., "jobs": {"code": "standard", ...}}')
    models = {t: data.get(t, t) for t in TIERS}
    jobs = dict(DEFAULT_JOBS)
    for job, tier in data.get("jobs", {}).items():
        if job not in DEFAULT_JOBS or tier not in TIERS:
            sys.exit(f'models.json: "{job}": "{tier}" - job must be one of {list(DEFAULT_JOBS)}, tier one of {TIERS}')
        jobs[job] = tier
    return models, jobs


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
    """Return (job, reason). English names the action first, Korean names it last."""
    low = text.lower()
    cause = hits(UNKNOWN_CAUSE, low)
    if cause:
        return "plan", f"cause unknown: {cause[0]}"
    korean = bool(HANGUL.search(text))
    best = None
    for job, words in JOB_WORDS.items():
        for w in words:
            m = find(w, low)
            if not m:
                continue
            pos = -m.end() if korean else m.start()
            if best is None or pos < best[0]:
                best = (pos, job, w.strip(" $"))
    _, job, word = best or (0, "routine", "no strong signal: default")
    if job == "code" or best is None:
        areas = [a for a, words in AREAS.items() if hits(words, low)]
        if len(areas) >= 2:
            return "hard-code", "mixes " + " + ".join(areas)
    return job, word


def pick_tier(text, jobs, idle=False, fails=0):
    job, reason = pick_job(text)
    if hits(FAILED, text.lower()):
        fails = max(fails, 2)
    level = TIERS.index(jobs[job])
    if fails >= 2:
        level = min(len(TIERS) - 1, level + fails // 2)
        reason += f"; failed {fails}x, up to {TIERS[level]}"
    if idle:
        level = max(0, level - 1)
        reason += "; idle, one tier down"
    return job, TIERS[level], reason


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


def route(text, idle=False, fails=0):
    models, jobs = load_config()
    job, tier, reason = pick_tier(text, jobs, idle, fails)
    out = {"job": job, "tier": tier, "model": models[tier], "name": make_name(text), "reason": reason}
    if job in ("code", "hard-code"):
        out["verdict_by"] = f"another session on {models[jobs['judge']]}, not the author"
    return out


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tasks", nargs="+", metavar="task")
    p.add_argument("--table", action="store_true", help="print a Markdown table")
    p.add_argument("--idle", action="store_true", help="the session is idle: one tier lower")
    p.add_argument("--fails", type=int, default=0, metavar="N", help="times it already failed on the same problem")
    a = p.parse_args(argv)
    results = [route(t, a.idle, a.fails) for t in a.tasks]
    if a.table:
        print("| Session name | Job | Tier | Model | Why |")
        print("| --- | --- | --- | --- | --- |")
        for r in results:
            r = {k: v.replace("|", "\\|") for k, v in r.items()}
            print(f"| {r['name']} | {r['job']} | {r['tier']} | `{r['model']}` | {r['reason']} |")
    else:
        print(json.dumps(results[0] if len(results) == 1 else results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
