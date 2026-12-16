"""Draw the animated README diagrams: docs/{flow,models,split}-{light,dark}.svg

python tools/make_svgs.py
No scripts, external fonts or links, so GitHub shows them as they are. The still state is the finished
diagram, and moving parts are hidden or stopped for readers who prefer reduced motion.
"""
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
FONT = "-apple-system,'Segoe UI','Malgun Gothic','Apple SD Gothic Neo','Noto Sans KR',sans-serif"
MONO = "Consolas,Menlo,'DejaVu Sans Mono',monospace"

THEMES = {
    "light": dict(bg="#fbfaf7", edge="#dcd8ce", ink="#1d2430", soft="#5a6372", line="#8b93a1", card="#ffffff",
                  opus="#b4480f", opusbg="#fdeee2", sonnet="#0b6e69", sonnetbg="#e0f3f0",
                  haiku="#3550b8", haikubg="#e8ecfb", bad="#b3261e", good="#1f7a3d", on="#ffffff"),
    "dark": dict(bg="#12161d", edge="#2c333f", ink="#eef1f6", soft="#a5aebd", line="#6d7788", card="#1a2029",
                 opus="#ff9d66", opusbg="#33211a", sonnet="#5fd6c9", sonnetbg="#15302f",
                 haiku="#9db2ff", haikubg="#1e2744", bad="#ff8a80", good="#79d897", on="#12161d"),
}


def svg(w, h, title, desc, css, body, t):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">{desc}</desc>
<style>
text{{font-family:{FONT};fill:{t['ink']}}}
.h{{font-size:21px;font-weight:700}} .b{{font-size:16px}} .s{{font-size:15px;fill:{t['soft']}}} .m{{font-family:{MONO};font-size:15px}}
.mid{{text-anchor:middle}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}} .move{{display:none}}}}
</style>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" fill="{t['bg']}" stroke="{t['edge']}" stroke-width="1.5"/>
{body}
</svg>
"""


def rect(x, y, w, h, fill, stroke, rx=12, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5" {extra}/>'


def text(x, y, s, cls="b", extra=""):
    return f'<text x="{x}" y="{y}" class="{cls}" {extra}>{s}</text>'


def arrow_defs(t):
    def marker(name, color):
        return (f'<marker id="{name}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{color}"/></marker>')
    return "<defs>" + marker("a", t["line"]) + marker("bad", t["bad"]) + marker("up", t["opus"]) + "</defs>"


def flow(t):
    """One brief walks plan -> code -> test -> verdict, fails once, goes back, then passes."""
    nodes = [("계획", "통과 기준 먼저", "Opus", "opus"), ("코딩", "브리프대로 구현", "Sonnet", "sonnet"),
             ("시험", "수치 재서 보고", "Sonnet", "sonnet"), ("판정", "안 만든 세션이", "Opus", "opus")]
    w, gap, x0, y, h = 150, 36, 28, 78, 116
    b = [arrow_defs(t), text(28, 42, "맡긴 일 하나가 지나가는 길", "h")]
    for i, (name, sub, model, c) in enumerate(nodes):
        x = x0 + i * (w + gap)
        cx = x + w / 2
        b += [rect(x, y, w, h, t[c + "bg"], t[c], 14, f'class="n n{i}"'),
              text(cx, y + 36, name, "h mid"), text(cx, y + 62, sub, "s mid"),
              f'<rect x="{cx - 38}" y="{y + 77}" width="76" height="26" rx="13" fill="{t[c]}"/>',
              text(cx, y + 95, model, "b mid", f'style="font-size:14px;font-weight:700;fill:{t["on"]}"')]
        b.append(f'<path d="M{x + w + 5} {y + h / 2}H{x + w + gap - 5}" stroke="{t["line"]}" stroke-width="2.5" fill="none" marker-end="url(#a)"/>')
    ex, ey = x0 + 4 * (w + gap) + 24, y + h / 2
    b += [f'<circle class="end" cx="{ex}" cy="{ey}" r="24" fill="{t["good"]}"/>',
          f'<path d="M{ex - 10} {ey}l7 8 13-15" fill="none" stroke="{t["on"]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>',
          text(ex, ey + 46, "통과", "s mid", f'style="fill:{t["good"]};font-weight:700"')]
    jx, cx, low = x0 + 3 * (w + gap) + w / 2, x0 + (w + gap) + w / 2, y + h + 44
    back = f"M{jx} {y + h + 5}V{low - 12}Q{jx} {low} {jx - 12} {low}H{cx + 12}Q{cx} {low} {cx} {low - 12}V{y + h + 7}"
    b += [f'<path d="{back}" stroke="{t["bad"]}" stroke-width="2.5" stroke-dasharray="7 6" fill="none" marker-end="url(#bad)"/>',
          text((jx + cx) / 2, low - 12, "기준 미달이면 되돌리기", "s mid", f'style="fill:{t["bad"]}"'),
          text((jx + cx) / 2, low + 27, "같은 문제로 두 번 실패하면 코딩도 Opus가 맡는다", "b mid")]
    # The travelling brief: first lap fails, second lap passes.
    mid = y + h / 2
    c = [x0 + i * (w + gap) + w / 2 for i in range(4)]
    edge = y - 8
    lap = (f"M{c[0]} {edge}H{c[3]}V{low}H{c[1]}V{edge}H{c[3]}H{ex}V{mid - 24}")
    seg = [c[3] - c[0], low - edge, c[3] - c[1], low - edge, c[3] - c[1], ex - c[3], mid - 24 - edge]
    total = sum(seg)
    s, acc = [], 0
    for v in seg:
        acc += v
        s.append(acc / total)
    d1, d2 = (c[1] - c[0]) / total, (c[2] - c[0]) / total
    pts = [(0, 0), (.06, 0), (.12, d1), (.17, d1), (.23, d2), (.28, d2), (.34, s[0]), (.42, s[0]), (.56, s[3]),
           (.62, s[3]), (.68, s[3] + (c[2] - c[1]) / total), (.73, s[3] + (c[2] - c[1]) / total), (.79, s[4]),
           (.86, s[4]), (.92, 1), (1, 1)]
    times = ";".join(f"{a:.3f}" for a, _ in pts)
    keys = ";".join(f"{k:.4f}" for _, k in pts)
    b.append(f'<g class="move"><g><rect x="-15" y="-19" width="30" height="38" rx="5" fill="{t["card"]}" stroke="{t["ink"]}" stroke-width="2"/>'
             f'<path d="M-8 -9H8M-8 -1H8M-8 7H3" stroke="{t["soft"]}" stroke-width="2.5" stroke-linecap="round"/>'
             f'<animateMotion dur="14s" repeatCount="indefinite" calcMode="linear" keyTimes="{times}" keyPoints="{keys}" path="{lap}"/></g></g>')
    css = "@keyframes pop{0%,90%,100%{transform:scale(1)}94%{transform:scale(1.16)}}.end{transform-box:fill-box;transform-origin:center;animation:pop 14s infinite}"
    return svg(840, 300, "작업 흐름", "계획, 코딩, 시험, 판정 순서로 가고 기준에 못 미치면 코딩으로 되돌아간다", css, "\n".join(b), t)


def models(t):
    """Tasks drop into the lane of the model that fits the job."""
    lanes = [("opus", "Opus 5.5", "생각하고 판정하기", ["계획", "원인 찾기", "브리프", "그림·영상 판정", "코드 리뷰"]),
             ("sonnet", "Sonnet 5.5", "만들고 재기", ["코딩", "시험", "수치 확인", "번역", "업로드"]),
             ("haiku", "Haiku 5.5", "단순 반복", ["로그 모으기", "파일 정리", "상태 묻기"])]
    b = [arrow_defs(t), text(28, 42, "일의 종류가 모델을 정한다", "h")]
    widths = {"계획": 62, "원인 찾기": 94, "브리프": 76, "그림·영상 판정": 132, "코드 리뷰": 94, "코딩": 62, "시험": 62,
              "수치 확인": 94, "번역": 62, "업로드": 76, "로그 모으기": 110, "파일 정리": 94, "상태 묻기": 94}
    n = 0
    for i, (c, name, role, jobs) in enumerate(lanes):
        y = 66 + i * 102
        b += [rect(28, y, 784, 76, t[c + "bg"], t[c], 14),
              text(54, y + 33, name, "h", f'style="fill:{t[c]}"'), text(54, y + 58, role, "s")]
        x = 236
        for job in jobs:
            cw = widths[job]
            b.append(f'<g class="chip" style="animation-delay:{n * .22:.2f}s">' + rect(x, y + 20, cw, 36, t["card"], t[c], 18) +
                     text(x + cw / 2, y + 44, job, "b mid") + "</g>")
            x += cw + 12
            n += 1
    ax = 768
    b += [f'<path class="up" d="M{ax} 184V150" stroke="{t["opus"]}" stroke-width="3" fill="none" marker-end="url(#up)"/>',
          text(28, 384, "Sonnet이 같은 문제로 두 번 실패하거나, 복제·물리·AI 중 둘 이상이 섞인 버그면 Opus로 올린다", "s")]
    css = ("@keyframes drop{0%{opacity:0;transform:translateY(-22px)}5%,94%{opacity:1;transform:none}100%{opacity:0;transform:none}}"
           ".chip{animation:drop 12s ease-out infinite backwards}"
           "@keyframes lift{0%,100%{transform:translateY(4px)}50%{transform:translateY(-3px)}}.up{animation:lift 1.8s ease-in-out infinite}")
    return svg(840, 406, "모델 나누기", "계획과 판정은 Opus, 코딩과 시험은 Sonnet, 단순 반복은 Haiku", css, "\n".join(b), t)


def split(t):
    """One long file comes apart into topic files that meet only at the header."""
    topics = [("장바구니", "Shop_Cart.cpp", "1,200줄", "opus", 1200), ("결제", "Shop_Payment.cpp", "1,400줄", "sonnet", 1400),
              ("검색", "Shop_Search.cpp", "1,000줄", "haiku", 1000), ("후기", "Shop_Review.cpp", "800줄", "good", 800)]
    b = [arrow_defs(t), text(28, 42, "긴 파일은 역할별로 나눈다", "h"),
         text(812, 42, "파일 이름과 줄 수는 예시", "s", 'text-anchor="end"')]
    b += [rect(28, 70, 200, 260, t["card"], t["line"], 12), text(128, 98, "Shop.cpp", "m mid", 'style="font-weight:700"'),
          text(128, 120, "4,400줄", "s mid")]
    y = 132
    css = ["@keyframes wire{0%,42%{opacity:0}52%,100%{opacity:1}}.wire{animation:wire 10s infinite}",
           "@keyframes done{0%,60%{opacity:0}66%,100%{opacity:1}}.done{animation:done 10s infinite}"]
    for i, (topic, name, lines, c, size) in enumerate(topics):
        h = size / 4400 * 186
        fill = t.get(c + "bg", t["card"])
        b += [f'<rect x="38" y="{y:.1f}" width="180" height="{h - 4:.1f}" rx="6" fill="{fill}" stroke="{t[c]}" stroke-width="1.5" stroke-dasharray="5 4"/>',
              text(128, round(y + h / 2 + 4, 1), topic, "s mid", f'style="fill:{t[c]}"')]
        ty = 70 + i * 66
        dy = round(y + h / 2 - (ty + 27), 1)
        css.append(f"@keyframes f{i}{{0%,{6 + i * 7}%{{opacity:0;transform:translate(-266px,{dy}px)}}{8 + i * 7}%{{opacity:1;transform:translate(-266px,{dy}px)}}"
                   f"{18 + i * 7}%,100%{{opacity:1;transform:none}}}}.f{i}{{animation:f{i} 10s ease-in-out infinite}}")
        b += [f'<path class="wire" d="M{556} {ty + 27}C600 {ty + 27} 590 200 {634} 200" fill="none" stroke="{t["line"]}" stroke-width="2"/>',
              f'<g class="f{i}">' + rect(294, ty, 262, 54, t["card"], t[c], 10) +
              text(314, ty + 33, name, "m") + text(544, ty + 33, lines, "s", 'text-anchor="end"') + "</g>"]
        y += h
    b += [f'<g class="wire">' + rect(634, 160, 178, 80, t["card"], t["ink"], 12) + text(723, 193, "Shop.h", "m mid", 'style="font-weight:700"') +
          text(723, 218, "선언과 호출로만", "s mid") + "</g>",
          f'<g class="done">' + text(723, 284, "✓ 빌드", "b mid", f'style="fill:{t["good"]};font-weight:700"') +
          text(723, 310, "✓ 같은 시험, 같은 결과", "b mid", f'style="fill:{t["good"]};font-weight:700"') + "</g>",
          text(28, 360, "3,000줄을 넘으면 계획부터 세우고, 동작은 그대로 둔 채 옮긴다. 전역 변수는 나눠 쓰지 않는다", "s")]
    return svg(840, 382, "긴 파일 나누기", "4,400줄짜리 예시 파일을 역할별 파일 네 개로 나누고 헤더로만 잇는다", "\n".join(css), "\n".join(b), t)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in (flow, models, split):
        for theme, colors in THEMES.items():
            with open(os.path.join(OUT, f"{fn.__name__}-{theme}.svg"), "w", encoding="utf-8", newline="\n") as f:
                f.write(fn(colors))
    print("written to docs/")
