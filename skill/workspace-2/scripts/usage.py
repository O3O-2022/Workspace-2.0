#!/usr/bin/env python3
"""Workspace 2.0 usage: what each model really used on this computer, from Claude Code's own transcripts.

  python usage.py              # last 7 days
  python usage.py --days 1

Reads ~/.claude/projects only. Nothing is sent or saved. Costs are API list prices in dollars: good for
comparing models with each other, not your bill on a subscription.
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys

# $ per million tokens: input, output, cache read. Cache writes cost 1.25x input (5 minutes) or 2x (1 hour).
# List prices as of November 2026. Add or change models under "prices" in models.json.
PRICES = {
    "claude-fable-5-2": [8, 40, 0.20],
    "claude-opus-5-5": [4, 20, 0.20],
    "claude-opus-5": [5, 25, 0.50],
    "claude-sonnet-5-5": [2, 10, 0.10],
    "claude-sonnet-5": [2, 10, 0.20],
    "claude-haiku-5-5": [0.10, 0.50, 0.01],
    "claude-haiku-4-5": [1, 5, 0.10],
}
LONG_PROMPT = {"claude-haiku-5-5": (100_000, 5)}  # above this many prompt tokens the price is 5x


def load_prices():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models.json")
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
        mine, deep = data.get("prices") or {}, data.get("deep")
        good = {k: v for k, v in mine.items() if isinstance(v, list) and len(v) == 3 and all(type(n) in (int, float) for n in v)}
    except (OSError, ValueError, AttributeError):
        mine, good, deep = {}, {}, None
    for name in set(mine) - set(good):
        print(f'models.json: ignored the price of "{name}", expected [input, output, cache read]', file=sys.stderr)
    return {**PRICES, **good}, deep if isinstance(deep, str) else "claude-opus-5-5"


def tokens(usage):
    """(input, 5-minute writes, 1-hour writes, cache reads, output)"""
    made = usage.get("cache_creation") or {}
    hour = made.get("ephemeral_1h_input_tokens") or 0
    written = usage.get("cache_creation_input_tokens") or 0
    return (usage.get("input_tokens") or 0, max(0, written - hour), hour,
            usage.get("cache_read_input_tokens") or 0, usage.get("output_tokens") or 0)


def cost(model, t, prices, fast=False):
    """Dollars for one request, or None when the price is unknown."""
    if model not in prices:
        return None
    inp, out, read = prices[model]
    total = (t[0] * inp + t[1] * inp * 1.25 + t[2] * inp * 2 + t[3] * read + t[4] * out) / 1e6
    limit, times = LONG_PROMPT.get(model, (0, 1))
    if limit and sum(t[:4]) > limit:
        total *= times
    return total * (2 if fast else 1)


def requests(root, since):
    """One (model, tokens, fast, is_subagent) per request. The same message is logged on several lines, and again in forks."""
    seen = {}
    for path in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True):
        try:
            if os.path.getmtime(path) < since.timestamp():
                continue
            sub = "subagents" in path.replace("\\", "/").split("/")
            with open(path, "rb") as f:
                for line in f:
                    if b'"assistant"' not in line or b'"usage"' not in line:
                        continue
                    try:
                        d = json.loads(line)
                        m = d["message"]
                        when = datetime.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
                        if d.get("type") != "assistant" or when < since or m["model"].startswith("<"):
                            continue
                        model = re.sub(r"(\[.*\]|-\d{8})$", "", m["model"])
                        seen[m["id"]] = (model, tokens(m["usage"]), m["usage"].get("speed") == "fast", sub)
                    except (ValueError, KeyError, TypeError, AttributeError):
                        continue
        except OSError:
            continue
    return seen.values()


def report(rows, prices, deep):
    total, as_deep, sub_cost = 0, 0, 0
    models = {}
    for model, t, fast, sub in rows:
        c = cost(model, t, prices, fast)
        m = models.setdefault(model, {"n": 0, "t": [0] * 5, "cost": None if c is None else 0})
        m["n"] += 1
        m["t"] = [a + b for a, b in zip(m["t"], t)]
        if c is not None:
            m["cost"] += c
            total += c
            as_deep += cost(deep, t, prices, fast) or 0
            sub_cost += c if sub else 0
    if not models:
        return "No usage found in this period."
    out = ["| Model | Requests | New input | Re-read | Output | List price | Share |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name, m in sorted(models.items(), key=lambda kv: -(kv[1]["cost"] or 0)):
        t = m["t"]
        money = "no price" if m["cost"] is None else f"${m['cost']:,.2f}"
        share = "" if m["cost"] is None or not total else f"{m['cost'] / total:.0%}"
        out.append(f"| {name} | {m['n']:,} | {sum(t[:3]) / 1e6:,.1f}M | {t[3] / 1e6:,.1f}M | {t[4] / 1e6:,.1f}M | {money} | {share} |")
    out.append("")
    out.append(f"Total ${total:,.2f}, sub-agents {sub_cost / total:.0%} of it." if total else "No priced models.")
    if total and deep in prices and as_deep:
        diff = 1 - total / as_deep
        out.append(f"The same tokens all on {deep}: ${as_deep:,.2f} ({abs(diff):.0%} {'saved' if diff >= 0 else 'more spent'} by the mix you used).")
        out.append("An estimate: another model would have written a different number of tokens.")
    return "\n".join(out)


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--days", type=float, default=7)
    p.add_argument("--root", default=os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "projects"))
    a = p.parse_args(argv)
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=a.days)
    prices, deep = load_prices()
    print(report(requests(a.root, since), prices, deep))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
