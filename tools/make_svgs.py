"""Draw the icon and the animated README diagrams: docs/{icon,flow,models,split}-{light,dark}.svg

python tools/make_svgs.py
No scripts, external fonts or links, so GitHub shows them as they are. The still state is the finished
diagram, and moving parts are hidden or stopped for readers who prefer reduced motion.
"""
import math
import os

from look import DOT, FONT, MONO, STROKE, THEMES, TIPS, W

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
EASE = ".5 0 .15 1"  # leave gently, settle slowly


def svg(w, h, title, desc, css, body, t):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">{desc}</desc>
<style>
text{{font-family:{FONT};fill:{t['ink']};font-size:16px}}
.h{{font-size:20px;font-weight:700}} .s{{fill:{t['soft']}}} .m{{font-family:{MONO}}} .w{{font-weight:700}}
.mid{{text-anchor:middle}} .halo{{transform-box:fill-box;transform-origin:center;opacity:0}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}} .move{{display:none}}}}
</style>
{body}
</svg>
"""


def text(x, y, s, cls="", color=None):
    return f'<text x="{x:g}" y="{y:g}" class="{cls}"' + (f' style="fill:{color}"' if color else "") + f">{s}</text>"


def dot(x, y, r, color, extra=""):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{color}" {extra}/>'


def line(d, color, width=3, extra=""):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def ripple(name, at, length=.12):
    """Keyframes for a ring that spreads and fades at each moment in `at` (0..1 of the loop)."""
    k = ["0%{opacity:0;transform:scale(1)}"]
    for a in at:
        k += [f"{a * 100:.1f}%{{opacity:0;transform:scale(1)}}", f"{a * 100 + 1:.1f}%{{opacity:.38;transform:scale(1.05)}}",
              f"{min(a + length, .999) * 100:.1f}%{{opacity:0;transform:scale(2.1)}}"]
    return f"@keyframes {name}{{{''.join(k)}100%{{opacity:0;transform:scale(1)}}}}"


def curve(p0, p1, p2, p3, n=200):
    """Length of a cubic curve."""
    at = lambda u: tuple((1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * b + 3 * (1 - u) * u * u * c + u ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))
    return sum(math.dist(at(i / n), at((i + 1) / n)) for i in range(n))


def icon(t):
    """Dark tile on light pages, light tile on dark pages. The tips take the colours that stand out on the tile."""
    tips = THEMES["dark"] if t is THEMES["light"] else THEMES["light"]
    path = "M" + "L".join(f"{x} {y}" for x, y in W)
    marks = "".join(dot(x, y, DOT, tips[k]) for k, (x, y) in TIPS.items())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="256" height="256" role="img" aria-label="Workspace 2.0">\n'
            f'<rect width="100" height="100" rx="23" fill="{t["ink"]}"/>\n<g transform="translate(50 50) scale(.84) translate(-50 -51)">'
            f'{line(path, t["page"], STROKE)}{marks}</g>\n</svg>\n')


def flow(t):
    """A route map: one task rides plan -> code -> test -> verdict, is sent back once, then passes."""
    xs, end, y, loop = [90, 290, 490, 690], 796, 150, 12
    stops = [("계획", "통과 기준 먼저", "Opus", "opus"), ("코딩", "브리프대로 구현", "Sonnet", "sonnet"),
             ("시험", "수치 재서 보고", "Sonnet", "sonnet"), ("판정", "안 만든 세션이", "Opus", "opus")]
    up = [((xs[3], y), (xs[3], 88), (610, 76), (490, 76)), ((490, 76), (370, 76), (xs[1], 88), (xs[1], y))]
    arc = "C" + " ".join(f"{a:g} {b:g}" for a, b in up[0][1:]) + "S" + " ".join(f"{a:g} {b:g}" for a, b in up[1][2:])
    b = [text(0, 24, "맡긴 일 하나가 지나가는 길", "h"),
         line(f"M{xs[0]} {y}H{end}", t["line"], 4),
         line(f"M{xs[3]} {y}{arc}", t["line"], 3, 'stroke-dasharray="1 9"'), text(490, 62, "기준 미달이면 되돌리기", "s mid")]
    # Where the task is at which part of the loop: (time, distance along the ride)
    a = curve(*up[0]) + curve(*up[1])
    d = [0, 200, 400, 600, 600 + a, 800 + a, 1000 + a, 1000 + a + end - xs[3]]
    ride = [(0, 0), (.05, 0), (.13, 1), (.16, 1), (.24, 2), (.27, 2), (.35, 3), (.41, 3), (.55, 4), (.58, 4), (.66, 5), (.69, 5),
            (.77, 6), (.83, 6), (.91, 7), (1, 7)]
    arrive = {0: [.01], 1: [.12, .54], 2: [.23, .65], 3: [.34, .76], 4: [.90]}
    css = []
    for i, x in enumerate(xs + [end]):
        c = t[stops[i][3]] if i < 4 else t["sonnet"]
        css.append(ripple(f"r{i}", arrive[i]) + f".r{i}{{animation:r{i} {loop}s cubic-bezier(.2,.7,.3,1) infinite}}")
        b.append(dot(x, y, 18, c, f'class="halo r{i}"'))
        if i == 4:
            b += [dot(x, y, 18, c), line(f"M{x - 7} {y}l5 6 9-11", t["page"], 3.5), text(x, y + 48, "통과", "mid w", c)]
            continue
        name, sub, model, _ = stops[i]
        b += [f'<circle cx="{x}" cy="{y}" r="16" fill="{t["page"]}" stroke="{c}" stroke-width="5"/>',
              text(x, y + 50, name, "h mid"), text(x, y + 76, sub, "s mid"), text(x, y + 102, model, "w mid", c)]
    times, keys = ";".join(f"{p:g}" for p, _ in ride), ";".join(f"{d[k] / d[-1]:.4f}" for _, k in ride)
    path = f"M{xs[0]} {y}H{xs[3]}{arc}H{end}"
    for k in range(5, -1, -1):  # a short tail that catches up at every stop
        b.append(f'<g class="move"><circle r="{8 - k * .9:g}" fill="{t["ink"]}" opacity="{1 if k == 0 else .34 - k * .05:.2f}">'
                 f'<animateMotion dur="{loop}s" begin="{-loop + k * .045:g}s" repeatCount="indefinite" calcMode="spline" keyTimes="{times}" keyPoints="{keys}" '
                 f'keySplines="{";".join([EASE] * (len(ride) - 1))}" path="{path}"/>'
                 f'<animate attributeName="r" dur="{loop}s" begin="{-loop + k * .045:g}s" repeatCount="indefinite" calcMode="spline" values="0;{8 - k * .9:g};{8 - k * .9:g};0;0" '
                 f'keyTimes="0;.03;.9;.94;1" keySplines="{";".join([EASE] * 4)}"/></circle></g>')
    b.append(text(0, 300, "같은 문제로 두 번 실패하면 코딩도 Opus가 맡는다", "s"))
    return svg(840, 314, "작업 흐름", "계획, 코딩, 시험, 판정 순서로 가고 기준에 못 미치면 코딩으로 되돌아간다", "\n".join(css), "\n".join(b), t)


def models(t):
    """Tasks leave one point and flow to the model that fits the job."""
    lanes = [("opus", "Opus 5.5", "생각하고 판정하기", "계획, 원인 찾기, 브리프, 코드 리뷰", 15),
             ("sonnet", "Sonnet 5.5", "만들고 재기", "코딩, 시험, 수치 확인, 번역, 업로드", 12),
             ("haiku", "Haiku 5.5", "단순 반복", "로그 모으기, 파일 정리, 상태 묻기", 9)]
    sx, lx, ys, loop = 40, 236, [92, 184, 276], 7.2
    b, css, dots = [text(0, 24, "일의 종류가 모델을 정한다", "h")], [], []
    sends = [(1, 0), (0, .16), (2, .32), (1, .48), (2, .64), (0, .8)]  # (lane, start in the loop)
    for i, (c, name, role, jobs, r) in enumerate(lanes):
        y = ys[i]
        path = f"M{sx} {ys[1]}C{sx + 110} {ys[1]} {lx - 120} {y} {lx} {y}" if i != 1 else f"M{sx} {y}H{lx}"
        b.append(line(path, t["line"], 3))
        at = sorted((s + .21) % 1 for lane, s in sends if lane == i)
        css.append(ripple(f"m{i}", at, .13) + f".m{i}{{animation:m{i} {loop}s cubic-bezier(.2,.7,.3,1) infinite}}")
        if i:
            b.append(line(f"M{lx + 34} {y - 46}H838", t["line"], 1))
        dots += [dot(lx, y, r, t[c], f'class="halo m{i}"'), dot(lx, y, r, t[c])]
        b += [text(lx + 34, y - 3, name, "h", t[c]), text(lx + 34, y + 21, role, "s"), text(lx + 222, y + 8, jobs)]
        for lane, s in sends:
            if lane == i:
                timing = f'dur="{loop}s" begin="{s * loop - loop:.2f}s" repeatCount="indefinite" calcMode="spline"'
                b.append(f'<g class="move"><circle r="0" fill="{t[c]}"><animateMotion {timing} keyTimes="0;.24;1" keyPoints="0;1;1" '
                         f'keySplines="{EASE};0 0 1 1" path="{path}"/><animate attributeName="r" {timing} values="0;7;7;0;0" keyTimes="0;.06;.2;.25;1" '
                         f'keySplines="{";".join([EASE] * 4)}"/></circle></g>')
    b += dots + [dot(sx, ys[1], 11, t["ink"]), text(sx, ys[1] + 40, "맡길 일", "mid w"),
                 text(0, 352, "같은 문제로 두 번 실패하거나 복제·물리·AI 중 둘 이상이 섞인 버그면 Sonnet 대신 Opus", "s")]
    return svg(840, 366, "모델 나누기", "계획과 판정은 Opus, 코딩과 시험은 Sonnet, 단순 반복은 Haiku", "\n".join(css), "\n".join(b), t)


def split(t):
    """One long file comes apart into topic files that meet only at the header."""
    parts = [("장바구니", "Shop_Cart.cpp", 1200), ("결제", "Shop_Payment.cpp", 1400), ("검색", "Shop_Search.cpp", 1000), ("후기", "Shop_Review.cpp", 800)]
    c, loop, w, x0, x1 = t["sonnet"], 11, 150, 2, 246
    b = [text(0, 24, "긴 파일은 역할별로 나눈다", "h"), '<text x="838" y="24" class="s" text-anchor="end">파일 이름과 줄 수는 예시</text>',
         f'<rect x="{x0}" y="76" width="{w}" height="226" rx="10" fill="none" stroke="{t["line"]}" stroke-width="2" stroke-dasharray="2 7" stroke-linecap="round"/>',
         text(x0 + w / 2, 326, f'<tspan class="m w">Shop.cpp</tspan> <tspan class="s">4,400줄</tspan>', "mid")]
    run = f"{loop}s infinite"
    css = [f".lab{{animation:lab {run}}}.wire{{stroke-dasharray:1;animation:wire {run}}}.head{{animation:head {run}}}.ok1{{animation:ok1 {run}}}.ok2{{animation:ok2 {run}}}",
           "@keyframes lab{0%,24%{opacity:0}34%,82%{opacity:1}87%,100%{opacity:0}}",
           "@keyframes wire{0%,34%{stroke-dashoffset:1;animation-timing-function:cubic-bezier(.5,0,.15,1)}46%,80%{stroke-dashoffset:0}87%,100%{stroke-dashoffset:-1}}",
           "@keyframes head{0%,38%{opacity:0}46%,82%{opacity:1}87%,100%{opacity:0}}",
           "@keyframes ok1{0%,50%{opacity:0}55%,82%{opacity:1}87%,100%{opacity:0}}", "@keyframes ok2{0%,56%{opacity:0}61%,82%{opacity:1}87%,100%{opacity:0}}"]
    wires, blocks, from_y, to_y = [], [], 79, 56
    for i, (topic, name, size) in enumerate(parts):
        h = size / 20
        mid = to_y + h / 2
        go, back = 8 + i * 2.5, 86 + (3 - i) * 1.2
        hold = f"{go + 17:.1f}%,{back:.1f}%{{transform:none"
        for axis, dist, ease in (("X", x0 - x1, ".6,0,.2,1"), ("Y", round(from_y - to_y, 1), ".25,0,.05,1")):  # two easings make the path a curve
            start, e = f"transform:translate{axis}({dist}px)", f"animation-timing-function:cubic-bezier({ease})"
            css.append(f"@keyframes {axis.lower()}{i}{{0%,{go:.1f}%{{{start};{e}}}{hold};{e}}}{back + 9:.1f}%,100%{{{start}}}}}"
                       f".{axis.lower()}{i}{{animation:{axis.lower()}{i} {run}}}")
        blocks.append(f'<g class="x{i}"><g class="y{i}"><rect x="{x1}" y="{to_y:g}" width="{w}" height="{h - 4:g}" rx="8" fill="{c}"/>'
                      + text(x1 + w / 2, mid + 4, topic, "mid w", t["page"]) + "</g></g>")
        b.append('<g class="lab">' + text(x1 + w + 18, mid - 5, name, "m") + text(x1 + w + 18, mid + 17, f"{size:,}줄", "s") + "</g>")
        wires.append(line(f"M570 {mid:g}C620 {mid:g} 606 150 656 150", t["line"], 3, 'class="wire" pathLength="1"'))
        from_y += h
        to_y += h + 18
    b += wires + blocks
    b += [f'<g class="head"><rect x="656" y="114" width="182" height="72" rx="10" fill="{t["page"]}" stroke="{t["ink"]}" stroke-width="2.5"/>',
          text(747, 145, "Shop.h", "m mid w"), text(747, 169, "선언과 호출만", "s mid"), "</g>"]
    for i, s in enumerate(("빌드 통과", "같은 시험, 같은 결과")):
        y = 226 + i * 32
        b.append(f'<g class="ok{i + 1}">' + line(f"M660 {y - 5}l5 6 10-12", c, 3.5) + text(686, y, s, "w") + "</g>")
    b.append(text(0, 366, "3,000줄을 넘으면 계획부터 세우고, 동작은 그대로 둔 채 옮긴다", "s"))
    return svg(840, 380, "긴 파일 나누기", "4,400줄짜리 예시 파일을 역할별 파일 네 개로 나누고 헤더로만 잇는다", "\n".join(css), "\n".join(b), t)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (icon, flow, models, split):
        for theme, colors in THEMES.items():
            with open(os.path.join(OUT, f"{fn.__name__}-{theme}.svg"), "w", encoding="utf-8", newline="\n") as f:
                f.write(fn(colors))
    print("written to docs/")
