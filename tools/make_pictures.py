"""Draw the README pictures with PhotoCraft: docs/{hero,sidebar}-{light,dark}.png and docs/icon.png

python tools/make_pictures.py [path to photocraft-cli]
"""
import json
import math
import os
import shutil
import subprocess
import sys

from look import DOT, STROKE, THEMES, TIPS, W

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
FONT = "Noto Sans KR"


class Picture:
    """Collects PhotoCraft commands, then runs them in one call. The background stays transparent."""

    def __init__(self, w, h):
        self.size, self.args = (w, h), []

    def do(self, cmd, **params):
        self.args += ["--cmd", cmd, "--params", json.dumps(params, ensure_ascii=False)]

    def box(self, x, y, w, h, r, fill):
        self.do("shape.create", kind="roundedRect", rect=[x, y, w, h], radii=r, fill=fill)

    def dot(self, x, y, r, fill):
        self.do("shape.create", kind="ellipse", rect=[x - r, y - r, 2 * r, 2 * r], fill=fill)

    def stroke(self, points, width, fill):
        """A thick line with round ends and corners."""
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            d = math.dist((x1, y1), (x2, y2))
            nx, ny = (y2 - y1) / d * width / 2, (x1 - x2) / d * width / 2
            knots = [[round(v, 2) for v in q] for q in ((x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny))]
            self.do("shape.create", kind="path", path={"subpaths": [{"closed": True, "knots": knots}]}, fill=fill)
        for x, y in points:
            self.dot(x, y, width / 2, fill)

    def icon(self, x, y, size, t):
        tips = THEMES["dark"] if t is THEMES["light"] else THEMES["light"]
        s = size / 100 * .84
        at = lambda p: (x + size / 2 + (p[0] - 50) * s, y + size / 2 + (p[1] - 51) * s)
        self.box(x, y, size, size, size * .23, t["ink"])
        self.stroke([at(p) for p in W], STROKE * s, t["page"])
        for k, p in TIPS.items():
            self.dot(*at(p), DOT * s, tips[k])

    def text(self, x, y, s, size, color, bold=False, align="left"):
        self.do("type.create", x=x, y=y, text=s, size=size, color=color, font=FONT, align=align, weight=700 if bold else 400)

    def save(self, cli, path):
        new = json.dumps({"width": self.size[0], "height": self.size[1], "resolution": 72, "background": "transparent"})
        r = subprocess.run([cli, "run", "--new", new, *self.args, "--out", path], capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            sys.exit(r.stderr or r.stdout)
        print("wrote", os.path.relpath(path))


def icon(t):
    p = Picture(512, 512)
    p.icon(0, 0, 512, t)
    return p


def hero(t):
    p = Picture(1680, 440)
    p.icon(4, 90, 260, t)
    p.text(324, 206, "Workspace 2.0", 96, t["ink"], True)
    p.text(328, 276, "일에 맞는 모델, 알아보기 쉬운 이름, 짧은 지시", 34, t["soft"])
    p.text(328, 328, "Claude Code 서브 세션을 알뜰하게 쓰는 스킬", 34, t["soft"])
    for i, (c, job, model) in enumerate((("opus", "계획과 판정", "Opus"), ("sonnet", "코딩과 시험", "Sonnet"), ("haiku", "단순 반복", "Haiku"))):
        y = 124 + i * 96
        p.dot(1272, y, 15, t[c])
        p.text(1312, y + 12, job, 34, t["ink"], True)
        p.text(1676, y + 12, model, 34, t[c], True, "right")
        if i:
            p.box(1256, y - 49, 420, 2, 0, t["line"])
    return p


BEFORE = ["session-15", "Continue the previous work", "fork-2", "Fix stuff", "Untitled", "new session"]
AFTER = [("[Feature] 검색 화면 계획", "opus"), ("[Feature] 검색 화면 구현", "sonnet"), ("[Test] 검색 속도 재기", "sonnet"),
         ("[Test] 검색 화면 판정", "opus"), ("[Content] 메뉴 번역", "sonnet"), ("[Ops] 빌드 로그 모으기", "haiku")]


def sidebar(t):
    p = Picture(1680, 620)

    def column(x, title, note, rows):
        p.text(x, 50, title, 38, t["ink"], True)
        p.text(x + 72, 50, note, 30, t["soft"])
        for i, (name, model, color, ink) in enumerate(rows):
            y = 86 + i * 88
            p.box(x, y, 780, 2, 0, t["line"])
            p.dot(x + 14, y + 45, 11, color)
            p.text(x + 46, y + 56, name, 31, ink)
            p.text(x + 776, y + 56, model, 31, color, True, "right")

    column(4, "전", "모두 부모와 같은 모델", [(n, "Opus", t["opus"], t["soft"]) for n in BEFORE])
    column(896, "후", "일에 맞는 모델과 이름", [(n, c.capitalize(), t[c], t["ink"]) for n, c in AFTER])
    return p


if __name__ == "__main__":
    cli = (sys.argv[1:] or [shutil.which("photocraft-cli") or r"C:\Program Files\PhotoCraft\photocraft-cli.exe"])[0]
    icon(THEMES["light"]).save(cli, os.path.join(OUT, "icon.png"))
    for draw in (hero, sidebar):
        for theme, colors in THEMES.items():
            draw(colors).save(cli, os.path.join(OUT, f"{draw.__name__}-{theme}.png"))
