"""Draw the README pictures with PhotoCraft: docs/{hero,sidebar}-{light,dark}.png

python tools/make_pictures.py [path to photocraft-cli]
"""
import json
import math
import os
import shutil
import subprocess
import sys

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
THEMES = {
    "light": dict(bg=["#fdfbf6", "#ece7db"], ink="#1d2430", soft="#5a6372", card="#ffffff", edge="#d8d2c4", shade="#8a7f6a", row="#f1ede3",
                  opus=("#f08a4b", "#b4480f"), sonnet=("#35b5aa", "#0b6e69"), haiku=("#7d95f0", "#3550b8"), top=("#9aa1ad", "#5a6372"), glow=35),
    "dark": dict(bg=["#1b2230", "#0c1017"], ink="#f2f4f8", soft="#a5aebd", card="#1c232e", edge="#323b49", shade="#000000", row="#2a3340",
                 opus=("#ffb07f", "#d9601f"), sonnet=("#6fe3d6", "#128a82"), haiku=("#a9bbff", "#4560d0"), top=("#c3c9d3", "#8b93a1"), glow=75),
}
FONT = "Noto Sans KR"


class Picture:
    """Collects PhotoCraft commands, then runs them in one call."""

    def __init__(self, w, h):
        self.size, self.args = (w, h), []

    def do(self, cmd, **params):
        self.args += ["--cmd", cmd, "--params", json.dumps(params, ensure_ascii=False)]

    def fill(self, colors, angle=-90):
        return {"gradient": {"stops": [[0, colors[0]], [1, colors[1]]], "angle": angle, "style": "linear"}}

    def poly(self, points, fill, **kw):
        self.do("shape.create", kind="path", path={"subpaths": [{"closed": True, "knots": [[round(x, 1), round(y, 1)] for x, y in points]}]},
                fill=fill, **kw)

    def box(self, x, y, w, h, r, fill, **kw):
        self.do("shape.create", kind="roundedRect", rect=[x, y, w, h], radii=r, fill=fill, **kw)

    def line(self, a, b, weight, color):
        self.do("shape.create", kind="line", **{"from": [round(v, 1) for v in a], "to": [round(v, 1) for v in b]}, weight=weight, fill=color)

    def text(self, x, y, s, size, color, bold=False, align="left"):
        self.do("type.create", x=x, y=y, text=s, size=size, color=color, font=FONT, align=align, weight=700 if bold else 400)

    def save(self, cli, path):
        new = json.dumps({"width": self.size[0], "height": self.size[1], "resolution": 72})
        r = subprocess.run([cli, "run", "--new", new, *self.args, "--out", path], capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            sys.exit(r.stderr or r.stdout)
        print("wrote", os.path.relpath(path))


def rounded(points, r=22, steps=5):
    """Cut every corner of a polygon into a short curve."""
    out, n = [], len(points)
    for i, p in enumerate(points):
        ends = []
        for q in (points[i - 1], points[(i + 1) % n]):
            d = math.dist(p, q)
            ends.append((p[0] + (q[0] - p[0]) * r / d, p[1] + (q[1] - p[1]) * r / d))
        for k in range(steps + 1):
            t = k / steps
            out.append(tuple((1 - t) ** 2 * ends[0][j] + 2 * t * (1 - t) * p[j] + t * t * ends[1][j] for j in (0, 1)))
    return out


def hero(t):
    p = Picture(1680, 600)
    p.do("paint.gradient", **{"from": [1170, 250], "to": [1170, 1300]}, style="radial", colors=t["bg"])
    cx, a, b, thick = 1170, 250, 125, 26

    def tile(cy, colors, marks):
        iso = lambda u, v: (cx + (u - v) * a / 2, cy + (u + v) * b / 2)
        top = rounded([iso(-1, -1), iso(1, -1), iso(1, 1), iso(-1, 1)], 34)
        low = [(x, y + thick) for x, y in top]
        # Side: the bottom outline plus the band that joins it to the top.
        left, right = min(top), max(top)
        side = [q for q in top if q[1] >= cy - 1]
        p.poly(sorted(low, key=lambda q: math.atan2(q[1] - cy - thick, q[0] - cx)), colors[1])
        p.do("layer.layerStyle.dropShadow", color=t["shade"], opacity=45, angle=90, distance=26, size=44)
        p.poly([left, *sorted(side), right, (right[0], right[1] + thick), *sorted([(x, y + thick) for x, y in side], reverse=True), (left[0], left[1] + thick)], colors[1])
        p.poly(top, p.fill(colors))
        p.do("layer.layerStyle.outerGlow", color=colors[0], opacity=t["glow"], size=30)
        for m in marks:
            if m[0] == "line":
                p.line(iso(*m[1]), iso(*m[2]), 9, "#ffffff")
            elif m[0] == "px":  # offsets from the tile's centre, for marks that must stay below the tile above
                p.line(*[(cx + x, cy + y) for x, y in m[1:]], 9, "#ffffff")
            else:
                u, v, s = m[1]
                p.poly(rounded([iso(u - s, v - s), iso(u + s, v - s), iso(u + s, v + s), iso(u - s, v + s)], 6), "#ffffff")

    # Bottom to top: repetition (a grid), code (< / >), plan and verdict (a tick).
    tile(425, t["haiku"], [("dot", (u, v, .13)) for u in (-.5, 0, .5) for v in (-.5, 0, .5)])
    tile(285, t["sonnet"], [("px", (-95, -6), (-155, 22)), ("px", (-155, 22), (-95, 50)), ("px", (14, 34), (-14, 92)),
                            ("px", (95, -6), (155, 22)), ("px", (155, 22), (95, 50))])
    tile(145, t["opus"], [("line", (-.45, .3), (.1, .45)), ("line", (.1, .45), (.35, -.55))])
    for y, name, c in ((153, "계획과 판정", "opus"), (293, "코딩과 시험", "sonnet"), (433, "단순 반복", "haiku")):
        p.text(1458, y, name, 25, t[c][0 if t["glow"] > 50 else 1], True)
    p.text(96, 262, "Workspace 2.0", 92, t["ink"], True)
    p.text(100, 340, "일마다 맞는 모델로, 이름은 또렷하게,", 35, t["soft"])
    p.text(100, 392, "지시는 짧게.", 35, t["soft"])
    p.text(100, 470, "Claude Code 서브 세션을 알뜰하게 쓰는 스킬", 26, t["soft"])
    return p


BEFORE = ["session-15", "Continue the previous work", "fork-2", "Fix stuff", "Untitled", "new session"]
AFTER = [("[Feature] 검색 화면 계획과 통과 기준", "Opus"), ("[Feature] 검색 화면 구현", "Sonnet"), ("[Test] 검색 속도 재기", "Sonnet"),
         ("[Test] 검색 화면 최종 판정", "Opus"), ("[Content] 메뉴 번역", "Sonnet"), ("[Ops] 빌드 로그 모으기", "Haiku")]


def sidebar(t):
    p = Picture(1680, 720)
    p.do("paint.gradient", **{"from": [840, 0], "to": [840, 720]}, colors=t["bg"])

    def panel(x, title, rows):
        p.box(x, 40, 770, 640, 26, t["card"])
        p.do("layer.layerStyle.dropShadow", color=t["shade"], opacity=35, angle=90, distance=10, size=30)
        p.do("layer.layerStyle.stroke", size=2, position="inside", color=t["edge"])
        p.text(x + 40, 104, title, 32, t["ink"], True)
        for i, (name, model) in enumerate(rows):
            y = 138 + i * 86
            p.box(x + 28, y, 714, 70, 14, t["row"])
            p.text(x + 54, y + 45, name, 27, t["ink"])
            colors = t[{"Opus": "opus", "Sonnet": "sonnet", "Haiku": "haiku"}.get(model, "top")]
            p.box(x + 590, y + 14, 132, 42, 21, p.fill(colors))
            p.text(x + 656, y + 43, model, 22, "#ffffff" if t["glow"] < 50 else "#0c1017", True, "center")

    panel(50, "전: 모두 부모와 같은 모델", [(n, "최상위") for n in BEFORE])
    panel(860, "후: 일에 맞는 모델과 이름", AFTER)
    return p


if __name__ == "__main__":
    cli = (sys.argv[1:] or [shutil.which("photocraft-cli") or r"C:\Program Files\PhotoCraft\photocraft-cli.exe"])[0]
    for name, draw in (("hero", hero), ("sidebar", sidebar)):
        for theme, colors in THEMES.items():
            draw(colors).save(cli, os.path.join(OUT, f"{name}-{theme}.png"))
