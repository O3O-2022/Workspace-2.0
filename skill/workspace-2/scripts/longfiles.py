#!/usr/bin/env python3
"""List code files that are long enough to split.

Usage:
  python longfiles.py [folder]              # files over the limit (split_lines in models.json, default 3000)
  python longfiles.py [folder] --top 5      # the 5 longest files, whatever their length
  python longfiles.py [folder] --limit 1500 # another limit

Exit code: 1 if a file is over the limit, else 0. Reads only; changes nothing.
"""
import argparse
import json
import os
import subprocess
import sys

CODE = {".py", ".js", ".jsx", ".mjs", ".ts", ".tsx", ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".inl", ".cs",
        ".java", ".kt", ".go", ".rs", ".swift", ".m", ".mm", ".rb", ".php", ".lua", ".gd", ".dart", ".scala",
        ".sh", ".ps1", ".vue", ".svelte", ".usf", ".ush", ".hlsl", ".glsl"}
SKIP = {".git", "node_modules", "vendor", "third_party", "thirdparty", "dist", "build", "out", "target", "bin",
        "obj", "intermediate", "binaries", "saved", "__pycache__", ".venv", "venv"}


def default_limit():
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models.json"), encoding="utf-8-sig") as f:
            return int(json.load(f).get("split_lines", 3000))
    except (OSError, ValueError, TypeError, AttributeError):
        return 3000


def code_files(root):
    """Files git knows (so .gitignore is respected); a plain walk outside a git repo."""
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, check=True).stdout.decode("utf-8", "replace")
        names = [n for n in out.split("\0") if n]
    except (OSError, subprocess.CalledProcessError):
        names = []
        for folder, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d.lower() not in SKIP]
            names += [os.path.relpath(os.path.join(folder, f), root).replace(os.sep, "/") for f in files]
    for name in names:
        folders = {p.lower() for p in name.split("/")[:-1]}
        if os.path.splitext(name)[1].lower() in CODE and not folders & SKIP:
            yield name


def count(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f)


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", nargs="?", default=".")
    p.add_argument("--limit", type=int, default=default_limit())
    p.add_argument("--top", type=int, default=0)
    a = p.parse_args(argv)
    if not os.path.isdir(a.folder):
        p.error(f"not a folder: {a.folder}")
    rows = []
    for name in code_files(a.folder):
        path = os.path.join(a.folder, name)
        if os.path.isfile(path):
            rows.append((count(path), name))
    rows.sort(key=lambda r: (-r[0], r[1]))
    over = [r for r in rows if r[0] > a.limit]
    for lines, name in (rows[:a.top] if a.top else over):
        print(f"{lines:>7}  {name}{'  <- split' if lines > a.limit else ''}")
    print(f"{len(over)} of {len(rows)} code files over {a.limit} lines")
    return 1 if over else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
