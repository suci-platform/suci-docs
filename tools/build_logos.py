#!/usr/bin/env python3
# Copyright (c) 2026 Ashutosh Sinha. All rights reserved.
"""Builds the Suci logo proposals (brand/proposals/*.svg).

Each proposal has a mark (icon) and a lockup (mark + wordmark + slogan),
shown on dark and light grounds and at small sizes. Text is converted to
paths afterwards with Inkscape (see README) so the files render the same everywhere.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "brand" / "proposals"
NAVY, NAVY2, INK = "#0e1628", "#16213a", "#1b2540"
AMBER, AMBER2, AMBER_D = "#e8a33a", "#f6c76a", "#985b0a"
TEAL, PAPER, MUTED = "#3cc6b4", "#f7f5f0", "#9fb0d0"
FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
DEVA = "'Noto Sans Devanagari', sans-serif"

DEFS = f"""<defs>
<linearGradient id="am" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{AMBER2}"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>
<linearGradient id="amd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c07a14"/><stop offset="1" stop-color="{AMBER_D}"/></linearGradient>
<linearGradient id="nv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a2747"/><stop offset="1" stop-color="{NAVY}"/></linearGradient>
</defs>"""


# ---- marks: each draws into a 120x120 box; `dark` selects the colours for a dark ground
def mark_threaded(dark=True):
    """A · Threaded S: a needle with a thread drawn through its eye as an S."""
    fg = "url(#am)" if dark else "url(#amd)"
    th = TEAL if dark else "#0f8a7a"
    return f"""
<g transform="rotate(38 60 60)">
  <path d="M60,6 C64.5,6 66,10 66,16 L66,78 L60,114 L54,78 L54,16 C54,10 55.5,6 60,6 Z" fill="{fg}"/>
  <rect x="58" y="12" width="4" height="20" rx="2" fill="{NAVY if dark else PAPER}"/>
</g>
<path d="M88,28 C70,12 34,18 36,40 C38,60 84,58 84,80 C84,102 46,106 30,92" fill="none" stroke="{th}" stroke-width="7" stroke-linecap="round"/>"""


def mark_stacks(dark=True):
    """B · The Stacks: book spines on a shelf; one amber spine leans out: the answer."""
    sp = "#2f4371" if dark else "#c9d3e6"
    sp2 = "#3d5590" if dark else "#aebbd6"
    fg = "url(#am)" if dark else "url(#amd)"
    base = MUTED if dark else "#5d6c8c"
    return f"""
<rect x="14" y="30" width="14" height="72" rx="3" fill="{sp}"/>
<rect x="31" y="20" width="16" height="82" rx="3" fill="{sp2}"/>
<rect x="50" y="36" width="12" height="66" rx="3" fill="{sp}"/>
<g transform="rotate(16 74 102)"><rect x="66" y="10" width="17" height="92" rx="3" fill="{fg}"/>
  <rect x="69" y="22" width="11" height="3" rx="1.5" fill="{NAVY if dark else PAPER}" opacity=".55"/>
  <rect x="69" y="28" width="11" height="3" rx="1.5" fill="{NAVY if dark else PAPER}" opacity=".55"/></g>
<rect x="92" y="44" width="14" height="58" rx="3" fill="{sp2}"/>
<rect x="8" y="104" width="104" height="5" rx="2.5" fill="{base}"/>"""


def mark_pinpoint(dark=True):
    """C · Pinpoint: a needle tip lands on the exact point of time-rings (as-of)."""
    ring = "#3d5590" if dark else "#aebbd6"
    fg = "url(#am)" if dark else "url(#amd)"
    dot = TEAL if dark else "#0f8a7a"
    return f"""
<ellipse cx="60" cy="88" rx="50" ry="17" fill="none" stroke="{ring}" stroke-width="3"/>
<ellipse cx="60" cy="88" rx="32" ry="10.5" fill="none" stroke="{ring}" stroke-width="3"/>
<ellipse cx="60" cy="88" rx="13" ry="4.5" fill="{dot}"/>
<path d="M60,8 C65,8 67,12 67,18 L67,64 L60,88 L53,64 L53,18 C53,12 55,8 60,8 Z" fill="{fg}"/>
<rect x="58" y="15" width="4" height="18" rx="2" fill="{NAVY if dark else PAPER}"/>"""


def mark_deva(dark=True):
    """D · सू monogram: the Devanagari glyph in a tile; the vowel stroke is a needle."""
    tile = "url(#nv)" if dark else NAVY
    return f"""
<rect x="4" y="4" width="112" height="112" rx="28" fill="{tile}"/>
<text x="60" y="74" font-family="{DEVA}" font-weight="700" font-size="74" fill="{PAPER}" text-anchor="middle">सू</text>
<path d="M22,98 L94,98 L102,101 L94,104 L22,104 C19,104 18,101.5 18,101 C18,100.5 19,98 22,98 Z" fill="url(#am)"/>"""


def mark_graph(dark=True):
    """E · Graph needle: knowledge-graph nodes converge into a single precise point."""
    edge = "#3d5590" if dark else "#aebbd6"
    node = "#5b9cf0" if dark else "#2f6fcf"
    fg = "url(#am)" if dark else "url(#amd)"
    pts = [(24, 18), (60, 10), (96, 18), (38, 42), (82, 42), (60, 58)]
    edges = [(0, 3), (1, 3), (1, 4), (2, 4), (3, 5), (4, 5), (0, 1), (1, 2)]
    s = "".join(f'<line x1="{pts[a][0]}" y1="{pts[a][1]}" x2="{pts[b][0]}" y2="{pts[b][1]}" stroke="{edge}" stroke-width="3"/>' for a, b in edges)
    s += f'<path d="M51,58 L69,58 L60,114 Z" fill="{fg}"/>'
    s += "".join(f'<circle cx="{x}" cy="{y}" r="{8 if i == 5 else 6.5}" fill="{AMBER if i == 5 else node}" stroke="{NAVY if dark else PAPER}" stroke-width="2.5"/>' for i, (x, y) in enumerate(pts))
    return s


def mark_dagstack(dark=True):
    """F · Books in a DAG: the simplest DAG, a triangle of three nodes with every edge pointing one way
    (top -> left, top -> right, left -> right), and a stack of books inside it. The sink node, the answer, is amber."""
    import math
    edge = "#5b7bbf" if dark else "#8c9cc0"
    node = "#5b9cf0" if dark else "#2f6fcf"
    ans = AMBER if dark else AMBER_D
    b1, b2 = ("#2f4371", "#3d5590") if dark else ("#c9d3e6", "#aebbd6")
    top = "url(#am)" if dark else "url(#amd)"
    ring = NAVY if dark else PAPER
    T, L, Rn = (60, 12), (12, 104), (108, 104)
    r = 9

    def arrow(a, b):
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        x1, y1 = a[0] + (r + 2) * math.cos(ang), a[1] + (r + 2) * math.sin(ang)
        x2, y2 = b[0] - (r + 3) * math.cos(ang), b[1] - (r + 3) * math.sin(ang)
        hx, hy = x2 - 9 * math.cos(ang), y2 - 9 * math.sin(ang)
        p1 = (hx + 5.5 * math.cos(ang + 1.5708), hy + 5.5 * math.sin(ang + 1.5708))
        p2 = (hx + 5.5 * math.cos(ang - 1.5708), hy + 5.5 * math.sin(ang - 1.5708))
        return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="{edge}" stroke-width="4" stroke-linecap="round"/>'
                f'<path d="M{x2:.1f},{y2:.1f} L{p1[0]:.1f},{p1[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f} Z" fill="{edge}"/>')

    out = [arrow(T, L), arrow(T, Rn), arrow(L, Rn)]
    # the stack of books, inside the triangle
    out.append(f'<rect x="38" y="80" width="44" height="12" rx="3" fill="{b1}"/>')
    out.append(f'<rect x="42" y="67" width="38" height="12" rx="3" fill="{b2}"/>')
    out.append(f'<rect x="44" y="54" width="34" height="12" rx="3" fill="{top}"/>')
    out.append(f'<rect x="47" y="58" width="3" height="4" rx="1" fill="{ring}" opacity=".5"/>')
    for (x, y), c in ((T, node), (L, node), (Rn, ans)):
        out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{ring}" stroke-width="2.5"/>')
    return "".join(out)

PROPOSALS = [
    ("A", "threaded", "Threaded S", mark_threaded,
     "A needle with a thread drawn through its eye in the shape of an S. Sūci means 'needle': precise, and it ties things together (content, permissions, graph, time)."),
    ("B", "stacks", "The Stacks", mark_stacks,
     "Book spines on a shelf; one amber spine leans out: the one exact answer. Most literal link to the Grand Library model."),
    ("C", "pinpoint", "Pinpoint", mark_pinpoint,
     "A needle tip lands on the exact centre of concentric rings, the rings standing for time and scope. Says 'precise, as of a point in time'."),
    ("D", "devanagari", "सू Monogram", mark_deva,
     "The Devanagari syllable सू in a tile; its base stroke becomes a needle. Strong heritage identity, distinctive in a crowded market."),
    ("E", "graph-needle", "Graph Needle", mark_graph,
     "Knowledge-graph nodes converge into one sharp point. Says 'many sources, one provable answer'."),
    ("F", "books-dag", "Books in a DAG", mark_dagstack,
     "A stack of books inside the simplest DAG: a triangle of three nodes, every edge pointing one way, the sink (the answer) in amber. Library and knowledge graph in one picture."),
]


def wordmark(x, y, dark=True, size=64, slogan=True):
    fg = PAPER if dark else NAVY
    mac = AMBER if dark else AMBER_D
    sub = MUTED if dark else "#5d6c8c"
    # "Sūci" drawn as S + u + ci, with the macron as an amber bar over the u
    w = size
    out = [f'<text x="{x}" y="{y}" font-family="{FONT}" font-weight="800" font-size="{w}" fill="{fg}" letter-spacing="-1" aria-label="Sūci">Suci</text>']
    # the macron of ū is the brand's amber bar, set over the plain u
    out.append(f'<rect x="{x + w * 0.665}" y="{y - w * 0.715}" width="{w * 0.47}" height="{w * 0.085}" rx="{w * 0.04}" fill="{mac}"/>')
    if slogan:
        out.append(f'<text x="{x + 2}" y="{y + w * 0.48}" font-family="{FONT}" font-weight="500" font-size="{w * 0.235}" fill="{sub}">Every answer has a Call Number.</text>')
    return "\n".join(out)


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n{DEFS}\n{body}\n</svg>\n'


def place(fn, x, y, s, dark=True):
    return f'<g transform="translate({x},{y}) scale({s / 120})">{fn(dark)}</g>'


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for letter, slug, name, fn, why in PROPOSALS:
        # mark only (dark + light)
        (OUT / f"{letter}-{slug}-mark.svg").write_text(svg(120, 120, fn(True)))
        (OUT / f"{letter}-{slug}-mark-light.svg").write_text(svg(120, 120, fn(False)))
        # lockups
        (OUT / f"{letter}-{slug}-lockup-dark.svg").write_text(svg(640, 180, f'<rect width="640" height="180" rx="16" fill="{NAVY}"/>' + place(fn, 28, 30, 120, True) + wordmark(176, 104, True)))
        (OUT / f"{letter}-{slug}-lockup-light.svg").write_text(svg(640, 180, f'<rect width="640" height="180" rx="16" fill="{PAPER}"/>' + place(fn, 28, 30, 120, False) + wordmark(176, 104, False)))
        # presentation board
        b = [f'<rect width="1280" height="460" rx="18" fill="#0b1222"/>',
             f'<text x="40" y="54" font-family="{FONT}" font-weight="800" font-size="26" fill="{PAPER}">Proposal {letter} · {name}</text>',
             f'<rect x="40" y="66" width="56" height="4" rx="2" fill="{AMBER}"/>',
             f'<rect x="40" y="96" width="640" height="180" rx="16" fill="{NAVY}"/>', place(fn, 68, 126, 120, True), wordmark(216, 200, True),
             f'<rect x="40" y="292" width="640" height="140" rx="16" fill="{PAPER}"/>', place(fn, 72, 312, 100, False), wordmark(200, 380, False, 54, False),
             f'<rect x="700" y="96" width="540" height="336" rx="16" fill="{NAVY2}"/>',
             f'<text x="724" y="130" font-family="{FONT}" font-weight="700" font-size="15" fill="{PAPER}">App icon and small sizes</text>']
        for i, s in enumerate([96, 64, 40, 24, 16]):
            x = 724 + sum([96, 64, 40, 24, 16][:i]) + i * 26
            b.append(f'<rect x="{x}" y="{150 + (96 - s) / 2}" width="{s}" height="{s}" rx="{s * 0.22}" fill="url(#nv)" stroke="#2b3b63"/>')
            b.append(place(fn, x + s * 0.12, 150 + (96 - s) / 2 + s * 0.12, s * 0.76, True))
        # favicon on light
        b.append(f'<rect x="1150" y="150" width="64" height="64" rx="14" fill="{PAPER}"/>' + place(fn, 1158, 158, 48, False))
        # rationale text, wrapped by hand at ~62 chars
        words, line, lines = why.split(), "", []
        for wd in words:
            if len(line) + len(wd) > 60:
                lines.append(line)
                line = wd
            else:
                line = (line + " " + wd).strip()
        lines.append(line)
        for k, ln in enumerate(lines):
            b.append(f'<text x="724" y="{290 + k * 24}" font-family="{FONT}" font-size="15" fill="{MUTED}">{ln}</text>')
        (OUT / f"{letter}-{slug}-board.svg").write_text(svg(1280, 460, "\n".join(b)))
    print("wrote proposals to", OUT)


if __name__ == "__main__":
    build()
