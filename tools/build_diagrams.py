#!/usr/bin/env python3
# Copyright (c) 2026 Ashutosh Sinha. All rights reserved.
"""Builds the SVG figures of the Suci product document.

Run:  python3 tools/build_diagrams.py   (writes product/images/*.svg)
Palette follows the Drishti dark theme tokens (drishti_tokens.css).
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "product" / "images"

BG, SURF, SURF2, BORDER = "#0e1628", "#16213a", "#1c2a49", "#2b3b63"
TEXT, MUTED, FAINT = "#e8edf7", "#9fb0d0", "#6c7ea3"
AMBER, AMBER2 = "#e8a33a", "#f2b453"
TEAL, BLUE, VIOLET, ROSE, GREEN, SKY = "#3cc6b4", "#5b9cf0", "#a78bfa", "#f07a8a", "#6fcf7f", "#56c2e6"
FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'DejaVu Sans Mono', Consolas, monospace"


def e(s):
    return escape(str(s))


def svg(name, w, h, body, title):
    doc = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{e(title)}">
<title>{e(title)}</title>
<defs>
  <linearGradient id="am" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f6c76a"/><stop offset="1" stop-color="#e8a33a"/></linearGradient>
  <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{MUTED}"/></marker>
  <marker id="ahA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{AMBER}"/></marker>
  <marker id="ahT" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{TEAL}"/></marker>
  <marker id="ahR" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{ROSE}"/></marker>
  <filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#000" flood-opacity=".35"/></filter>
  <linearGradient id="bgG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#101a30"/><stop offset="1" stop-color="#0b1222"/></linearGradient>
  <linearGradient id="amG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{AMBER}"/><stop offset="1" stop-color="#f6c76a"/></linearGradient>
  <pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#ffffff" stroke-opacity=".025"/></pattern>
</defs>
<rect width="{w}" height="{h}" rx="14" fill="url(#bgG)"/>
<rect width="{w}" height="{h}" rx="14" fill="url(#grid)"/>
<g font-family="{FONT}">
{body}
</g>
</svg>
"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.svg").write_text(doc, encoding="utf-8")


def T(x, y, s, size=14, fill=TEXT, weight=400, anchor="start", family=None, italic=False, op=1):
    fam = f' font-family="{family}"' if family else ""
    it = ' font-style="italic"' if italic else ""
    o = f' opacity="{op}"' if op != 1 else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}"{fam}{it}{o}>{e(s)}</text>'


def R(x, y, w, h, fill=SURF, stroke=BORDER, rx=10, sw=1.2, dash=None, shadow=False, op=1):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    o = f' opacity="{op}"' if op != 1 else ""
    sh = (f'<rect x="{x + 2}" y="{y + 4}" width="{w}" height="{h}" rx="{rx}" fill="#000" fill-opacity=".28"/>' if shadow else "")
    return sh + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}{o}/>'


def header(w, title, sub=None):
    out = [T(32, 46, title, 24, TEXT, 700)]
    out.append(f'<rect x="32" y="58" width="56" height="4" rx="2" fill="url(#amG)"/>')
    if sub:
        out.append(T(100, 63, sub, 13, MUTED))
    return "\n".join(out)


def card(x, y, w, h, title, lines=(), color=AMBER, size=13, tsize=15, fill=SURF):
    out = [R(x, y, w, h, fill, BORDER, 12, shadow=True),
           f'<rect x="{x}" y="{y}" width="5" height="{h}" rx="2.5" fill="{color}"/>',
           T(x + 18, y + 27, title, tsize, TEXT, 650)]
    yy = y + 50
    for ln in lines:
        if ln.startswith("•"):
            out.append(f'<circle cx="{x + 22}" cy="{yy - 4.5}" r="2.6" fill="{color}"/>')
            out.append(T(x + 32, yy, ln[1:].strip(), size, MUTED))
        else:
            out.append(T(x + 18, yy, ln, size, MUTED))
        yy += size + 7
    return "\n".join(out)


def A(x1, y1, x2, y2, color=MUTED, dash=None, w=1.6, marker="ah", curve=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    if curve:
        cx, cy = curve
        return f'<path d="M{x1},{y1} Q{cx},{cy} {x2},{y2}" fill="none" stroke="{color}" stroke-width="{w}"{d} marker-end="url(#{marker})"/>'
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}"{d} marker-end="url(#{marker})"/>'


def pill(x, y, s, color=AMBER, size=12, pad=10, fg=None, w=None):
    w = w or int(len(s) * size * 0.58 + pad * 2)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{size + 12}" rx="{(size + 12) / 2}" fill="{color}" fill-opacity=".16" stroke="{color}" stroke-opacity=".7"/>'
            + T(x + w / 2, y + size + 3, s, size, fg or color, 600, "middle")), w


def num(cx, cy, n, color=AMBER, r=14):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>' + T(cx, cy + 5, n, 13, BG, 800, "middle"))


# ---------------------------------------------------------------- 01 hero
def hero():
    w, h = 1280, 420
    b = []
    b.append(f'<circle cx="1110" cy="70" r="260" fill="{AMBER}" fill-opacity=".05"/>')
    b.append(f'<circle cx="1180" cy="380" r="200" fill="{TEAL}" fill-opacity=".05"/>')
    # the Sūci mark (logo F, Books in a DAG)
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent))
    import build_logos as _L
    b.append(f'<g transform="translate(40,58) scale({100 / 120})">{_L.mark_dagstack(True)}</g>')
    b.append(T(150, 128, "Sūci", 76, TEXT, 800))
    b.append(T(345, 128, "सूचि", 54, AMBER, 600, family="'Noto Sans Devanagari', 'Noto Sans', sans-serif"))
    b.append(T(152, 168, "index · structured directory · a precision needle pointing to knowledge", 17, MUTED, 400, italic=True))
    b.append(T(64, 236, "Every answer has a Call Number.", 34, TEXT, 800))
    b.append(T(64, 272, "Provable knowledge for regulated banks: every answer correct as of a date, authorised for its reader,", 17, MUTED))
    b.append(T(64, 296, "traceable to a signed Edition, and replayable for a regulator years later.", 17, MUTED))
    x = 64
    for s, c in [("Directory governance", AMBER), ("Immutable open lakehouse", TEAL), ("Ontology knowledge graphs", VIOLET),
                 ("ACL-safe GraphRAG", BLUE), ("Native MCP agents", GREEN), ("EU · US · Canada ready", ROSE)]:
        p, pw = pill(x, 336, s, c, 13)
        b.append(p)
        x += pw + 12
    b.append(T(w - 40, h - 22, "Product Document v3.0 · December 2026", 12, FAINT, 400, "end"))
    svg("01-hero", w, h, "\n".join(b), "Sūci product banner")


# ---------------------------------------------------------------- 02 library model
def library_model():
    w, h = 1280, 640
    b = [header(w, "The Grand Library model", "permanent filing (Call Numbers) is separate from discovery (Shelves)")]
    # tree on left
    levels = [("Library", "O=BMO", "root tenant namespace", AMBER, 0),
              ("Wing", "OU=Finance", "security boundary + base ontology", AMBER, 1),
              ("Stack", "OU=Policy", "inherits ACLs and ontologies", AMBER, 2),
              ("Volume", "DOC=POL-CCR-2026-04", "logical document, the Call Number", TEAL, 3),
              ("Edition", "VER=@1 · @2 · @3", "immutable, SHA-256, supersedes", TEAL, 4)]
    y0 = 100
    for i, (n, dn, d, c, lvl) in enumerate(levels):
        x = 50 + lvl * 34
        y = y0 + i * 92
        b.append(R(x, y, 470 - lvl * 34, 70, SURF, BORDER, 12, shadow=True))
        b.append(f'<rect x="{x}" y="{y}" width="5" height="70" rx="2.5" fill="{c}"/>')
        b.append(T(x + 20, y + 29, n, 18, TEXT, 700))
        b.append(T(x + 20, y + 53, d, 13, MUTED))
        b.append(T(x + 455 - lvl * 34, y + 29, dn, 12.5, c, 600, "end", MONO))
        if i:
            b.append(f'<path d="M{x - 18},{y - 22} V{y + 35} H{x - 2}" fill="none" stroke="{BORDER}" stroke-width="2"/>')
    b.append(T(50, 580, "Call Number = canonical LDAP DN, stored as a PostgreSQL ltree path", 13, FAINT, italic=True))
    b.append(T(50, 600, "o_bmo.ou_finance.ou_policy.doc_pol_ccr_2026_04", 13, AMBER, 500, family=MONO))
    # shelves right
    sx = 640
    b.append(T(sx, 112, "Shelves (suci-focus): the same Volume on many Shelves, never copied", 15, TEXT, 650))
    shelves = [("FRTB Market Risk", "Dynamic · SPARQL rule", BLUE), ("Counterparty Netting", "Hybrid · rule + Staff Picks", VIOLET),
               ("Q4 Board Audit", "Study Table · expires 30d", ROSE)]
    for i, (n, m, c) in enumerate(shelves):
        y = 140 + i * 120
        b.append(R(sx + 300, y, 300, 96, SURF, BORDER, 12, shadow=True))
        b.append(f'<rect x="{sx + 300}" y="{y}" width="300" height="6" rx="3" fill="{c}"/>')
        b.append(T(sx + 318, y + 38, n, 16, TEXT, 650))
        b.append(T(sx + 318, y + 62, m, 13, MUTED))
        for k in range(5):
            hh = 14 + (k * 7) % 12
            b.append(f'<rect x="{sx + 318 + k * 14}" y="{y + 84 - hh}" width="10" height="{hh}" rx="2" fill="{c}" fill-opacity="{0.35 + k * 0.12}"/>')
    # volume token
    b.append(R(sx, 250, 220, 80, SURF2, TEAL, 12, 1.6, shadow=True))
    b.append(T(sx + 110, 282, "POL-CCR-2026-04", 15, TEAL, 700, "middle", MONO))
    b.append(T(sx + 110, 306, "one Volume, one copy in the lake", 12, MUTED, 400, "middle"))
    for i in range(3):
        y = 188 + i * 120
        b.append(A(sx + 222, 290, sx + 296, y, TEAL, "5 4", marker="ahT", curve=(sx + 260, (290 + y) / 2)))
    b.append(A(520, 474, sx - 6, 300, FAINT, "4 4", curve=(590, 400)))
    b.append(R(sx, 520, 600, 84, SURF, BORDER, 12))
    b.append(T(sx + 20, 550, "Reading Room = Shelf + its knowledge subgraph + scoped Reference Librarian", 14, TEXT, 600))
    b.append(T(sx + 20, 576, "Hold Shelf = quarantine for SHACL failures · Library Card = Entra ID identity + DN grants", 13, MUTED))
    svg("02-library-model", w, h, "\n".join(b), "Grand Library model")


# ---------------------------------------------------------------- 03 positioning
def positioning():
    w, h = 1280, 700
    b = [header(w, "Market positioning (author's assessment, Dec 2026)", "qualitative, based on public product material")]
    ox, oy, pw, ph = 140, 110, 760, 520
    b.append(R(ox, oy, pw, ph, SURF, BORDER, 12))
    b.append(f'<line x1="{ox + pw / 2}" y1="{oy}" x2="{ox + pw / 2}" y2="{oy + ph}" stroke="{BORDER}" stroke-dasharray="4 5"/>')
    b.append(f'<line x1="{ox}" y1="{oy + ph / 2}" x2="{ox + pw}" y2="{oy + ph / 2}" stroke="{BORDER}" stroke-dasharray="4 5"/>')
    b.append(f'<rect x="{ox + pw / 2}" y="{oy}" width="{pw / 2}" height="{ph / 2}" fill="{AMBER}" fill-opacity=".05"/>')
    b.append(T(ox + pw - 14, oy + 26, "target quadrant: provable AI knowledge", 13, AMBER, 600, "end"))
    b.append(T(ox + pw / 2, oy + ph + 40, "Governance you can prove  →  (immutability, as-of replay, in-query ACLs, signed lineage)", 14, MUTED, 500, "middle"))
    b.append(f'<g transform="translate({ox - 46},{oy + ph / 2}) rotate(-90)">' + T(0, 0, "AI-native knowledge  →  (graph, ontology, agents)", 14, MUTED, 500, "middle") + "</g>")
    pts = [("IBM Content Cortex", 0.58, 0.48, BLUE), ("OpenText Content Aviator", 0.55, 0.55, BLUE),
           ("Hyland Content Innovation Cloud", 0.47, 0.66, VIOLET), ("Box AI / Box Agent", 0.30, 0.58, SKY),
           ("M-Files", 0.38, 0.40, GREEN), ("Doxis", 0.42, 0.30, GREEN), ("Structr", 0.16, 0.42, FAINT),
           ("Vector-DB RAG stacks", 0.10, 0.70, ROSE)]
    for n, x, y, c in pts:
        cx, cy = ox + x * pw, oy + (1 - y) * ph
        b.append(f'<circle cx="{cx}" cy="{cy}" r="9" fill="{c}" fill-opacity=".85" stroke="{BG}" stroke-width="2"/>')
        b.append(T(cx + 15, cy + 5, n, 13, TEXT))
    cx, cy = ox + 0.88 * pw, oy + (1 - 0.88) * ph
    b.append(f'<circle cx="{cx}" cy="{cy}" r="26" fill="{AMBER}" fill-opacity=".18"/>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="13" fill="{AMBER}" stroke="{BG}" stroke-width="2"/>')
    b.append(T(cx - 22, cy + 6, "Sūci", 18, AMBER, 800, "end"))
    # legend / notes
    nx = 940
    b.append(card(nx, 110, 310, 520, "Reading the chart", [
        "Everyone is moving up:",
        "• agents over content via MCP",
        "• knowledge graphs + ontologies",
        "• permission-aware retrieval",
        "",
        "Few move right. Missing today:",
        "• as-of answers (who knew what, when)",
        "• signed, replayable AI answers",
        "• ACL checks on every graph hop",
        "• write-time ontology validation",
        "• open-format storage at rest",
        "",
        "Sūci competes on the x-axis,",
        "while matching the y-axis.",
    ], AMBER, 13))
    svg("03-positioning", w, h, "\n".join(b), "Market positioning map")


# ---------------------------------------------------------------- 04 capability heatmap
def heatmap():
    caps = ["Hierarchical DN + cascading ACLs", "Immutable editions as named graphs", "Write-time ontology validation (SHACL)",
            "Multi-graph auto-routing", "Open lakehouse storage (Delta/Iceberg)", "Virtual shelves + subgraphs",
            "Deterministic, replayable extraction", "ACL check on every graph hop", "Bitemporal as-of queries + ACLs",
            "Signed, replayable AI answers", "Regulation-as-code + exam room", "Agents via MCP", "Records mgmt / legal hold"]
    vend = ["OpenText", "IBM", "Hyland", "Box", "M-Files", "Structr", "Sūci"]
    # 0 none,1 partial,2 good,3 leading
    m = [[1, 1, 1, 0, 1, 1, 3], [0, 0, 0, 0, 0, 0, 3], [0, 0, 1, 0, 1, 0, 3], [0, 0, 1, 0, 0, 1, 3], [0, 0, 0, 0, 0, 0, 3],
         [1, 1, 1, 1, 2, 0, 3], [1, 1, 1, 1, 1, 0, 3], [0, 0, 0, 0, 0, 0, 3], [0, 0, 0, 0, 0, 0, 3], [0, 0, 0, 0, 0, 0, 3],
         [1, 1, 1, 0, 1, 0, 3], [2, 2, 2, 2, 1, 0, 3], [3, 3, 3, 2, 2, 0, 2]]
    cw, rh, lx, ty = 112, 38, 380, 150
    w, h = lx + cw * len(vend) + 40, ty + rh * len(caps) + 110
    b = [header(w, "Capability comparison (author's assessment)", "from public material; confirm in a proof of concept")]
    cols = {0: ("#1a2440", FAINT, "–"), 1: ("#3a3520", "#d9b45a", "partial"), 2: ("#1f3b3a", TEAL, "good"), 3: ("#4a3313", AMBER2, "leading")}
    for j, v in enumerate(vend):
        b.append(T(lx + j * cw + cw / 2, ty - 16, v, 14, AMBER if v == "Sūci" else TEXT, 700, "middle"))
    for i, c in enumerate(caps):
        y = ty + i * rh
        b.append(T(lx - 16, y + 24, c, 13.5, TEXT, 450, "end"))
        for j in range(len(vend)):
            f, fg, s = cols[m[i][j]]
            b.append(R(lx + j * cw + 4, y + 4, cw - 8, rh - 8, f, f, 6, 0))
            b.append(T(lx + j * cw + cw / 2, y + 24, s, 12, fg, 600, "middle"))
    j = len(vend) - 1
    b.append(R(lx + j * cw, ty - 40, cw, rh * len(caps) + 46, "none", AMBER, 10, 2))
    b.append(T(lx, h - 40, "Assessment of shipped, generally available capability as of Dec 2026; vendors' roadmaps may differ.", 12, FAINT, 400, "start", italic=True))
    svg("04-capability-heatmap", w, h, "\n".join(b), "Capability comparison heatmap")


# ---------------------------------------------------------------- 05 architecture
def architecture():
    w, h = 1400, 960
    b = [header(w, "Reference architecture", "Java 25 core · Python only for UI (FastAPI) and stateless ML workers")]

    def layer(y, hh, label, color):
        b.append(R(30, y, w - 60, hh, SURF, BORDER, 14, 1.2, op=0.55))
        b.append(f'<g transform="translate(56,{y + hh / 2}) rotate(-90)">' + T(0, 5, label, 12, color, 700, "middle") + "</g>")

    layer(90, 170, "EXPERIENCE", AMBER)
    layer(280, 300, "SUCI CORE · JAVA 25", TEAL)
    layer(600, 150, "INTELLIGENCE", VIOLET)
    layer(770, 170, "DATA & TRUST", BLUE)
    # experience
    b.append(card(90, 108, 400, 136, "suci-ui (Python FastAPI BFF)", ["• Rachana Sutras → ViewModels", "• Drishti Elements: grid, tree, graph, charts",
                                                                       "• Entra ID / OIDC sessions · no business logic"], AMBER))
    b.append(card(510, 108, 380, 136, "External agents (MCP clients)", ["• Claude, Copilot, watsonx, in-house", "• own Library Card per agent",
                                                                         "• on-behalf-of = intersection of scopes"], GREEN))
    b.append(card(910, 108, 450, 136, "Enterprise integration", ["• OpenAPI 3.1 REST · Java / Python SDK", "• Kafka / RabbitMQ events · change feed",
                                                                  "• CMIS 1.1 facade · SIEM (OCSF) export"], SKY))
    # core
    mods = [("Directory & Library Card", ["DN parser / ltree", "bitemporal ACLs, walls", "agent scopes"], AMBER),
            ("Receiving Dock", ["saga + outbox ingest", "Tier 1 regex / Aho-Corasick", "SHACL gate, Hold Shelf"], TEAL),
            ("Classification Engine", ["ontology inheritance", "multi-graph router", "ontology Editions"], VIOLET),
            ("Hybrid Query Router", ["per-hop ACL SPARQL", "BM25 + vector + visual", "RRF, claim grounding"], BLUE),
            ("Shelves & Reading Rooms", ["static / dynamic / hybrid", "Study Tables (TTL)", "Exam Room"], ROSE),
            ("Trust Services", ["Answer Receipts", "Merkle log, ML-DSA", "Time Machine (as-of)"], AMBER),
            ("Records & Workflow", ["retention, legal hold", "attestation, maker-checker", "disposition certificates"], GREEN),
            ("MCP Server (Java SDK)", ["search_catalog", "ask_reading_room", "governed write tools"], GREEN)]
    for i, (n, ls, c) in enumerate(mods):
        col, row = i % 4, i // 4
        x, y = 90 + col * 322, 298 + row * 140
        b.append(card(x, y, 306, 126, n, ["• " + s for s in ls], c, 12.5, 14.5))
    # intelligence
    b.append(card(90, 618, 420, 116, "suci-ml workers (Python, stateless, gRPC)", ["• GLiNER / spaCy Tier 2 · embeddings · re-ranker",
                                                                                    "• ColPali visual pages · no storage / ACL access"], VIOLET))
    b.append(card(530, 618, 400, 116, "Tier 3 LLM gateway (optional)", ["• schema-constrained extraction + answers", "• self-hosted or approved cloud · budgets"], VIOLET))
    b.append(card(950, 618, 410, 116, "Library Exam & model inventory", ["• golden sets per Shelf · regression gate", "• model cards (OSFI E-23 / SR 11-7 / AI Act)"], VIOLET))
    # data
    b.append(card(90, 788, 300, 136, "PostgreSQL · Card Catalog", ["• ltree · pgvector · BM25", "• bitemporal ACL history", "• rebuildable from lake"], BLUE))
    b.append(card(410, 788, 300, 136, "RDF store (Graph SPI)", ["• Oxigraph default", "• Edition / Domain / Shelf graphs", "• rebuildable from lake"], BLUE))
    b.append(card(730, 788, 320, 136, "Open lakehouse (suci-lake)", ["• Delta Lake ⇄ Apache Iceberg", "• S3 / MinIO, Object Lock (WORM)", "• SOURCE OF TRUTH"], TEAL))
    b.append(card(1070, 788, 290, 136, "Keys & trust", ["• KMS / HSM envelope keys", "• crypto-shredding", "• RFC 3161 / eIDAS stamps"], ROSE))
    # arrows
    for x in (290, 700, 1135):
        b.append(A(x, 246, x, 294, AMBER, marker="ahA"))
    b.append(A(700, 578, 700, 614, VIOLET))
    for x in (240, 560, 890, 1215):
        b.append(A(x, 740, x, 784, BLUE))
    svg("05-architecture", w, h, "\n".join(b), "Sūci reference architecture")


# ---------------------------------------------------------------- 06 ingestion
def ingestion():
    w, h = 1400, 560
    b = [header(w, "Receiving Dock: the acquisition saga", "each step idempotent · lake commit is the point of truth · failures resume, never diverge")]
    steps = [("Authorize", "WRITE grant via ltree\n+ wall check", AMBER), ("Resolve", "inherited ontologies\n+ retention class", AMBER),
             ("Commit", "Edition @N, SHA-256,\nML-DSA sign, lake", TEAL), ("Extract", "Tier 1 → Tier 2 →\nTier 3 (optional)", VIOLET),
             ("Validate", "SHACL gate\nfail → Hold Shelf", ROSE), ("Graph", "Edition graph,\nDomain KGs, supersedes", BLUE),
             ("Index", "chunks, BM25,\nvectors, facts tables", BLUE), ("Publish", "Shelves, Impact\nRipple, events", GREEN)]
    bw, gap, y = 158, 12, 150
    for i, (n, d, c) in enumerate(steps):
        x = 40 + i * (bw + gap)
        b.append(R(x, y, bw, 150, SURF, BORDER, 14, shadow=True))
        b.append(f'<rect x="{x}" y="{y}" width="{bw}" height="6" rx="3" fill="{c}"/>')
        b.append(num(x + 26, y + 36, str(i + 1), c))
        b.append(T(x + 48, y + 41, n, 16, TEXT, 700))
        for k, ln in enumerate(d.split("\n")):
            b.append(T(x + 14, y + 82 + k * 20, ln, 12.5, MUTED))
        if i < len(steps) - 1:
            b.append(A(x + bw + 1, y + 75, x + bw + gap - 1, y + 75, MUTED, w=2))
    # hold shelf branch
    hx = 40 + 4 * (bw + gap)
    b.append(A(hx + bw / 2, y + 152, hx + bw / 2, 360, ROSE, "5 4", marker="ahR"))
    b.append(R(hx - 60, 364, bw + 120, 70, SURF2, ROSE, 12, 1.4))
    b.append(T(hx + bw / 2, 392, "Hold Shelf (QUARANTINED)", 14, ROSE, 700, "middle"))
    b.append(T(hx + bw / 2, 414, "invisible to patrons, shelves, agents", 12, MUTED, 400, "middle"))
    b.append(A(hx - 64, 400, 560, 400, ROSE, "5 4", marker="ahR"))
    b.append(T(548, 392, "Curator fixes, or the ontology co-pilot", 12.5, MUTED, 400, "end"))
    b.append(T(548, 412, "proposes a schema change → re-run from step 4", 12.5, MUTED, 400, "end"))
    # outbox
    b.append(R(40, 470, w - 80, 56, SURF, BORDER, 12))
    b.append(T(60, 504, "Outbox + saga log:", 14, AMBER, 700))
    b.append(T(205, 504, "every step writes its result keyed by (Edition DN, step). PostgreSQL and the RDF store are projections of the lake, rebuildable by replay.", 13.5, MUTED))
    b.append(T(w - 40, 120, "live progress streamed to the Dock screen over SSE", 12.5, FAINT, 400, "end", italic=True))
    svg("06-ingestion-saga", w, h, "\n".join(b), "Ingestion saga")


# ---------------------------------------------------------------- 07 query pipeline
def query():
    w, h = 1400, 640
    b = [header(w, "ACL-enforced hybrid GraphRAG with proof", "authorization lives inside every query plan: never filtered after ranking")]
    b.append(R(40, 100, 220, 90, SURF2, AMBER, 12, 1.5, shadow=True))
    b.append(T(150, 136, "Question", 16, TEXT, 700, "middle"))
    b.append(T(150, 160, "+ Library Card + AS OF t", 12.5, AMBER, 500, "middle"))
    st = [("1 · Scope", "ALLOW − DENY prefixes,\nwalls, purpose, as of t", AMBER),
          ("2 · Expand", "subClassOf*, altLabel,\nmulti-hop: ACL per hop", VIOLET),
          ("3 · Retrieve", "BM25 · vector · visual\ninside scope + edition set", BLUE),
          ("4 · Fuse", "RRF 1/(60+rank)\n+ supersession filter", BLUE),
          ("5 · Ground", "atomic claims ⇢ spans\nnumbers ⇢ facts tables", TEAL),
          ("6 · Receipt", "sign + Merkle log\nreplayable answer", GREEN)]
    for i, (n, d, c) in enumerate(st):
        x = 300 + i * 178
        b.append(R(x, 100, 160, 150, SURF, BORDER, 12, shadow=True))
        b.append(f'<rect x="{x}" y="100" width="160" height="6" rx="3" fill="{c}"/>')
        b.append(T(x + 14, 134, n, 15, TEXT, 700))
        for k, ln in enumerate(d.split("\n")):
            b.append(T(x + 14, 170 + k * 20, ln, 12.2, MUTED))
        b.append(A(x - 18 if i else 262, 145, x - 2, 145, MUTED, w=2))
    # stores below
    stores = [("RDF named graphs", "Edition · Domain · Shelf graphs", 500, VIOLET), ("PostgreSQL", "ltree scope · BM25 · pgvector", 780, BLUE),
              ("Facts & tables", "typed quantities in the lake", 1060, TEAL)]
    for n, d, x, c in stores:
        b.append(R(x - 130, 330, 260, 74, SURF, c, 12, 1.4))
        b.append(T(x, 362, n, 15, TEXT, 700, "middle"))
        b.append(T(x, 385, d, 12.5, MUTED, 400, "middle"))
    b.append(A(560, 252, 520, 326, VIOLET, "4 4"))
    b.append(A(746, 252, 770, 326, BLUE, "4 4"))
    b.append(A(1110, 252, 1070, 326, TEAL, "4 4"))
    # output
    b.append(R(40, 450, w - 80, 160, SURF, BORDER, 14, shadow=True))
    b.append(T(64, 484, "Answer returned to the patron or agent", 16, TEXT, 700))
    rows = [("Claim", "“Unsecured limit for BBB hedge funds is CAD 35M”", TEXT),
            ("Evidence", "POL-CCR-2026-04 @3 §4.2 (sha256 9f3c…e1) · active since 2026-11-02", TEAL),
            ("Reasoning path", "HedgeFund ⊑ Counterparty → governedBy → POL-CCR-2026-04@3 (supersedes @2: 50M)", VIOLET),
            ("Receipt", "rcpt-7Q2… · scope hash 41ab… · model card emb-v4 / llm-g2 · Merkle leaf 88,213", GREEN)]
    for k, (a, v, c) in enumerate(rows):
        b.append(T(64, 518 + k * 24, a, 13, MUTED, 600))
        b.append(T(210, 518 + k * 24, v, 13, c, 500, family=MONO if k else None))
    svg("07-query-pipeline", w, h, "\n".join(b), "Hybrid GraphRAG query pipeline")


# ---------------------------------------------------------------- 08 graph tiers
def graph_tiers():
    w, h = 1280, 600
    b = [header(w, "Three tiers of named graphs", "one Edition feeds many graphs; every graph is scoped and versioned")]
    tiers = [("Tier A · Edition graphs", "urn:dn:<edition-dn>", "exact triples + PROV-O per Edition; semantic diffs, audits", TEAL, 110),
             ("Tier B · Domain knowledge graphs", "urn:kg:<domain>", "fibo-counterparty · regulatory-controls · obligations · policy-lineage", VIOLET, 270),
             ("Tier C · Shelf subgraphs", "urn:focus:<slug>", "virtual union (VALUES ?g) or materialised; powers Reading Rooms", BLUE, 430)]
    for n, u, d, c, y in tiers:
        b.append(R(40, y, 470, 130, SURF, BORDER, 14, shadow=True))
        b.append(f'<rect x="40" y="{y}" width="6" height="130" rx="3" fill="{c}"/>')
        b.append(T(64, y + 36, n, 17, TEXT, 700))
        b.append(T(64, y + 64, u, 13.5, c, 600, family=MONO))
        b.append(T(64, y + 94, d, 12.5, MUTED))
    # node-link drawing right
    import math
    cx, cy = 900, 340
    nodes = {"E1": (650, 160, TEAL, "@1"), "E2": (650, 260, TEAL, "@2"), "E3": (650, 360, TEAL, "@3"),
             "CP": (880, 170, VIOLET, "Counterparty"), "HF": (1050, 150, VIOLET, "HedgeFund"), "LEI": (1120, 280, VIOLET, "LEI 5493…"),
             "CTL": (900, 300, VIOLET, "Control C-114"), "LIM": (1010, 400, VIOLET, "Limit 35M CAD"), "OB": (830, 440, VIOLET, "Obligation O-77")}
    edges = [("E2", "E1", "supersedes", TEAL), ("E3", "E2", "supersedes", TEAL), ("E3", "CP", "", MUTED), ("E3", "CTL", "", MUTED),
             ("E3", "LIM", "", MUTED), ("HF", "CP", "subClassOf", VIOLET), ("LEI", "HF", "isA", VIOLET), ("CTL", "OB", "implements", VIOLET),
             ("LIM", "CTL", "enforcedBy", VIOLET)]
    b.append(f'<ellipse cx="925" cy="330" rx="300" ry="205" fill="{BLUE}" fill-opacity=".05" stroke="{BLUE}" stroke-dasharray="6 6" stroke-opacity=".6"/>')
    b.append(T(1215, 520, "urn:focus:counterparty-netting", 12.5, BLUE, 600, "end", MONO))
    for a, z, lab, c in edges:
        x1, y1 = nodes[a][:2]
        x2, y2 = nodes[z][:2]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        x1b, y1b = x1 + dx / L * 22, y1 + dy / L * 22
        x2b, y2b = x2 - dx / L * 24, y2 - dy / L * 24
        b.append(A(x1b, y1b, x2b, y2b, c, None if c != MUTED else "3 4", 1.4))
        if lab == "supersedes":
            b.append(T(x1 - 30, (y1 + y2) / 2 + 4, lab, 11, c, 500, "end"))
        elif lab:
            b.append(T((x1 + x2) / 2 + 8, (y1 + y2) / 2 - 8, lab, 11, c, 500, "start"))
    for k, (x, y, c, lab) in nodes.items():
        b.append(f'<circle cx="{x}" cy="{y}" r="20" fill="{SURF2}" stroke="{c}" stroke-width="2.2"/>')
        if k.startswith("E"):
            b.append(T(x + 30, y + 5, lab, 13, TEAL, 700, "start"))
        elif k == "CTL":
            b.append(T(x, y - 30, lab, 12.5, TEXT, 600, "middle"))
        else:
            b.append(T(x, y + 40, lab, 12.5, TEXT, 600, "middle"))
    b.append(T(560, 120, "Edition graphs", 12.5, TEAL, 700, "start"))
    svg("08-graph-tiers", w, h, "\n".join(b), "Three tiers of named graphs")


# ---------------------------------------------------------------- 09 time machine
def time_machine():
    w, h = 1280, 600
    b = [header(w, "Time Machine: bitemporal, as-of everything", "valid time (in force) × transaction time (known to Sūci), applied to content, permissions and schema")]
    ox, oy, pw, ph = 120, 110, 760, 400
    b.append(f'<line x1="{ox}" y1="{oy + ph}" x2="{ox + pw}" y2="{oy + ph}" stroke="{MUTED}" stroke-width="1.6" marker-end="url(#ah)"/>')
    b.append(f'<line x1="{ox}" y1="{oy + ph}" x2="{ox}" y2="{oy}" stroke="{MUTED}" stroke-width="1.6" marker-end="url(#ah)"/>')
    b.append(T(ox + pw, oy + ph + 30, "valid time: when the policy is in force", 13, MUTED, 500, "end"))
    b.append(f'<g transform="translate({ox - 26},{oy + ph}) rotate(-90)">' + T(0, 0, "transaction time: when Sūci knew it", 13, MUTED, 500, "start") + "</g>")
    eds = [("@1  limit CAD 50M", 0.02, 0.38, 0.05, 1.0, FAINT), ("@2  limit CAD 50M (restated)", 0.38, 0.72, 0.38, 1.0, VIOLET),
           ("@3  limit CAD 35M", 0.72, 1.0, 0.70, 1.0, TEAL)]
    for lab, v0, v1, t0, t1, c in eds:
        x, y = ox + v0 * pw, oy + (1 - t1) * ph
        ww, hh = (v1 - v0) * pw, (t1 - t0) * ph
        b.append(R(x + 2, y + 2, ww - 4, hh - 4, c, c, 8, 1, op=0.22))
        b.append(T(x + 14, y + hh - 16, lab, 13, TEXT, 600))
    # as-of crosshair
    ax, at = 0.55, 0.50
    X, Y = ox + ax * pw, oy + (1 - at) * ph
    b.append(f'<line x1="{X}" y1="{oy}" x2="{X}" y2="{oy + ph}" stroke="{AMBER}" stroke-dasharray="6 5" stroke-width="1.6"/>')
    b.append(f'<line x1="{ox}" y1="{Y}" x2="{ox + pw}" y2="{Y}" stroke="{AMBER}" stroke-dasharray="6 5" stroke-width="1.6"/>')
    b.append(f'<circle cx="{X}" cy="{Y}" r="9" fill="{AMBER}" stroke="{BG}" stroke-width="2"/>')
    b.append(R(X + 16, Y - 70, 236, 54, SURF2, AMBER, 10, 1.4))
    b.append(T(X + 28, Y - 47, "AS OF valid 2025-03-31", 12.5, AMBER, 700, family=MONO))
    b.append(T(X + 28, Y - 27, "     known 2025-06-30", 12.5, AMBER, 700, family=MONO))
    b.append(card(920, 110, 330, 400, "One question, rebuilt exactly", [
        "“What was the BBB hedge-fund limit",
        "on 31 Mar 2025, which policy said",
        "so, and who could see it then?”",
        "",
        "• content: Edition in force (@2)",
        "• permissions: ACL history as of t",
        "• schema: ontology Edition as of t",
        "• graph: Edition graphs, not today’s",
        "• answer: signed receipt, replayable",
        "",
        "Built on immutable Editions, lake",
        "time travel and append-only ACLs.",
    ], AMBER, 13))
    svg("09-time-machine", w, h, "\n".join(b), "Bitemporal Time Machine")


# ---------------------------------------------------------------- 10 answer receipt + impact ripple
def receipt():
    w, h = 1280, 630
    b = [header(w, "Answer Receipts and Stale-Answer Recall", "every AI answer is evidence; when its facts change, it is recalled")]
    b.append(R(40, 100, 430, 470, "#f6f1e6", "#d8cdb5", 10, shadow=True))
    b.append(T(64, 136, "ANSWER RECEIPT", 16, "#6b4a12", 800))
    b.append(T(446, 136, "rcpt-7Q2M", 13, "#6b4a12", 700, "end", MONO))
    b.append(f'<line x1="64" y1="150" x2="446" y2="150" stroke="#cbbd9e" stroke-dasharray="4 4"/>')
    fields = [("asked by", "u:jdoe via agent:risk-copilot"), ("scope hash", "41ab…9c (ALLOW−DENY, walls)"), ("as of", "2026-12-18T14:02Z"),
              ("question", "BBB hedge fund unsecured limit?"), ("evidence", "POL-CCR-2026-04@3 sha256 9f3c…"), ("graph path", "HedgeFund⊑Counterparty→governedBy"),
              ("models", "emb-v4 · gliner-fin-2 · llm-g2"), ("prompt hash", "pt-ask-room-v7 c01d…"), ("claims", "3 claims · 3 grounded · 0 refused"),
              ("signature", "ML-DSA-65 + Ed25519 (hybrid)"), ("log", "Merkle leaf 88,213 · root 5e7a…")]
    for k, (a, v) in enumerate(fields):
        y = 180 + k * 34
        b.append(T(64, y, a, 12.5, "#8a7350", 600))
        b.append(T(176, y, v, 12.5, "#2b2414", 500, family=MONO))
    b.append(f'<path d="M40,570 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12 l15,-12 l15,12" fill="{BG}" stroke="none"/>')
    # merkle tree
    mx = 600
    b.append(T(mx, 120, "Transparency log (append-only Merkle tree)", 15, TEXT, 650))
    lv = [[(800, 160)], [(700, 220), (900, 220)], [(650, 280), (750, 280), (850, 280), (950, 280)]]
    for i in range(len(lv) - 1):
        for k, (x, y) in enumerate(lv[i]):
            for (x2, y2) in lv[i + 1][k * 2:k * 2 + 2]:
                b.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{BORDER}" stroke-width="2"/>')
    for i, row in enumerate(lv):
        for (x, y) in row:
            c = AMBER if (i == 2 and x == 950) else (GREEN if i == 0 else BLUE)
            b.append(f'<rect x="{x - 22}" y="{y - 14}" width="44" height="28" rx="6" fill="{SURF2}" stroke="{c}" stroke-width="2"/>')
    b.append(T(800, 165, "root", 11, GREEN, 700, "middle"))
    b.append(A(516, 300, 925, 298, AMBER, "5 4", marker="ahA", curve=(720, 340)))
    b.append(T(1000, 285, "leaf", 12, AMBER, 600))
    # ripple
    b.append(T(mx, 380, "Impact Ripple: Edition @4 changes the limit", 15, TEXT, 650))
    rip = [("POL-CCR-2026-04 @4", AMBER), ("2 procedures cite §4.2", ROSE), ("1 control C-114", ROSE), ("3 Shelves", BLUE), ("41 receipts recalled", GREEN)]
    p, pw = pill(mx, 440 , rip[0][0], rip[0][1], 12.5)
    b.append(p)
    for i, (s, c) in enumerate(rip[1:]):
        x, y = mx + pw + 90, 396 + i * 38
        q, _ = pill(x, y, s, c, 12.5, w=210)
        b.append(q)
        b.append(A(mx + pw + 2, 452, x - 4, y + 12, MUTED, w=1.3, curve=(mx + pw + 50, y + 12)))
    b.append(T(mx, 572, "Owners get tasks; people and agents that received an affected answer get a", 13, MUTED))
    b.append(T(mx, 592, "notice with the corrected, re-grounded answer: a product recall for knowledge.", 13, MUTED))
    svg("10-receipts-ripple", w, h, "\n".join(b), "Answer receipts and impact ripple")


# ---------------------------------------------------------------- 11 security layers
def security():
    w, h = 1280, 640
    b = [header(w, "Zero-leakage security model", "defence in depth: each ring is enforced in the engine, not in the UI")]
    cx, cy = 360, 360
    rings = [(250, "Identity · Entra ID / OIDC · MFA", BLUE), (205, "Library Card · DN ALLOW − DENY", AMBER),
             (160, "Walls · purpose · as-of", VIOLET), (115, "Per-hop graph ACL", TEAL), (72, "Inference control", ROSE)]
    for r, lab, c in rings:
        b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{c}" fill-opacity=".07" stroke="{c}" stroke-opacity=".75" stroke-width="1.6"/>')
        b.append(T(cx, cy - r + 24, lab, 13, c, 700, "middle"))
    b.append(f'<circle cx="{cx}" cy="{cy}" r="34" fill="{SURF2}" stroke="{TEXT}" stroke-width="1.5"/>')
    b.append(T(cx, cy + 5, "Content", 13, TEXT, 700, "middle"))
    items = [("Encryption", "envelope keys per Edition (KMS/HSM); crypto-shredding for erasure", ROSE),
             ("Agents", "own Library Card; on-behalf-of = intersection; capability tokens per write", GREEN),
             ("Prompt injection", "ingest-time scan; untrusted text is tainted, never an instruction", ROSE),
             ("Probe detection", "rate limits + alerts on graph-reconstruction query patterns", VIOLET),
             ("Privileged access", "admins cannot read content; break-glass with reason and review", AMBER),
             ("Recertification", "quarterly owner attestations; unanswered grants expire", AMBER),
             ("Proof", "adversarial leakage suite in CI: 0 disclosures to ship", TEAL)]
    for k, (a, d, c) in enumerate(items):
        y = 110 + k * 72
        b.append(R(680, y, 560, 60, SURF, BORDER, 10))
        b.append(f'<rect x="680" y="{y}" width="5" height="60" rx="2.5" fill="{c}"/>')
        b.append(T(700, y + 25, a, 14.5, TEXT, 700))
        b.append(T(700, y + 46, d, 12.5, MUTED))
    svg("11-security", w, h, "\n".join(b), "Security model")


# ---------------------------------------------------------------- 12 regulatory map
def regulatory():
    w, h = 1400, 760
    b = [header(w, "Regulatory readiness: EU · US · Canada (banking)", "each obligation maps to a built-in Sūci capability; confirm with compliance before quoting")]
    cols = [("European Union", BLUE, ["DORA: ICT risk, incidents, register", "EU AI Act: Art. 12/19 logs, Art. 50", "GDPR: erasure, DSAR, transfers",
                                       "BCBS 239 + ECB RDARR lineage", "EBA/GL/2026/09 third-party risk", "eIDAS 2 seals and time-stamps", "MAR information barriers"]),
            ("United States", ROSE, ["SEC 17a-4: WORM or audit trail", "FINRA 4511 books and records", "SR 11-7 / OCC model risk", "NYDFS Part 500 cybersecurity",
                                     "GLBA, Reg S-P privacy", "SOX §802 retention", "BSA/AML record retention"]),
            ("Canada", AMBER, ["OSFI E-23 model risk (1 May 2027)", "OSFI B-13 technology & cyber", "OSFI E-21 operational resilience", "OSFI B-10 third-party risk",
                               "PIPEDA → Bill C-36; Quebec Law 25", "FINTRAC record keeping", "Bill C-8 critical cyber systems"])]
    for i, (n, c, regs) in enumerate(cols):
        x = 40 + i * 300
        b.append(R(x, 100, 280, 620, SURF, BORDER, 14, shadow=True))
        b.append(f'<rect x="{x}" y="100" width="280" height="44" rx="14" fill="{c}" fill-opacity=".2"/>')
        b.append(T(x + 140, 129, n, 16, c, 800, "middle"))
        for k, r in enumerate(regs):
            y = 168 + k * 78
            b.append(R(x + 14, y, 252, 62, SURF2, BORDER, 8))
            words = r.split(": ") if ": " in r else [r]
            b.append(T(x + 26, y + 26, words[0], 13, TEXT, 650))
            if len(words) > 1:
                b.append(T(x + 26, y + 46, words[1], 12, MUTED))
    caps = [("Immutable Editions + Object Lock", "EU US CA"), ("Retention, legal hold, disposition", "EU US CA"), ("Time Machine (as-of)", "EU US CA"),
            ("Answer Receipts + Merkle log", "EU US CA"), ("Library Exam + model cards", "EU US CA"), ("Lineage: PROV-O + facts", "EU US CA"),
            ("Crypto-shredding + residency", "EU CA"), ("Walls + recertification", "EU US CA"), ("Exam Room + evidence packs", "EU US CA"),
            ("Resilience: rebuild from lake", "EU US CA"), ("Open formats, exit by design", "EU CA")]
    jc = {"EU": BLUE, "US": ROSE, "CA": AMBER}
    b.append(T(970, 122, "Sūci capability", 16, TEXT, 800))
    b.append(T(1360, 122, "addresses", 12, MUTED, 600, "end"))
    for k, (s_, js) in enumerate(caps):
        y = 140 + k * 52
        b.append(R(970, y, 390, 42, SURF, BORDER, 10, 1.2))
        b.append(T(988, y + 27, s_, 13.5, TEXT, 600))
        for m_, j in enumerate(reversed(js.split())):
            q, _ = pill(1312 - m_ * 42, y + 10, j, jc[j], 11, w=36)
            b.append(q)
    b.append(T(970, 728, "detailed mapping per regulation in section 7.3", 12, FAINT, 400, italic=True))
    svg("12-regulatory-map", w, h, "\n".join(b), "Regulatory readiness map")


# ---------------------------------------------------------------- 13 federation
def federation():
    w, h = 1280, 560
    b = [header(w, "Inter-Library Loan: federated, sovereign deployment", "content stays in its jurisdiction; only permitted answers and citations travel")]
    libs = [("Library EU", "Frankfurt / Dublin", "GDPR · DORA · AI Act", BLUE, 140), ("Library Canada", "Toronto / Montréal", "OSFI · PIPEDA · Law 25", AMBER, 640),
            ("Library US", "New York / Virginia", "SEC · FINRA · NYDFS", ROSE, 1140)]
    for n, loc, reg, c, cx in libs:
        b.append(R(cx - 120, 300, 240, 200, SURF, c, 16, 1.6, shadow=True))
        b.append(T(cx, 336, n, 17, TEXT, 800, "middle"))
        b.append(T(cx, 360, loc, 13, MUTED, 400, "middle"))
        for k, s in enumerate(["own lake · own keys (HSM)", "own catalog + graphs", "local ACL evaluation", reg]):
            b.append(T(cx, 392 + k * 24, s, 12.5, c if k == 3 else MUTED, 600 if k == 3 else 400, "middle"))
    b.append(R(470, 110, 340, 104, SURF2, AMBER, 14, 1.5, shadow=True))
    b.append(T(640, 146, "Federated query broker", 16, TEXT, 800, "middle"))
    b.append(T(640, 170, "fans out · merges · applies", 12.5, MUTED, 400, "middle"))
    b.append(T(640, 190, "cross-border release policy", 12.5, MUTED, 400, "middle"))
    for _, _, _, c, cx in libs:
        b.append(A(640, 216, cx, 296, c, "6 4", 1.8, curve=((640 + cx) / 2, 230)))
    b.append(T(640, 535, "A global bank queries once; each Library answers under its own law. No central index, no copied content.", 13.5, FAINT, 400, "middle", italic=True))
    svg("13-federation", w, h, "\n".join(b), "Federated sovereign deployment")


# ---------------------------------------------------------------- 14 roadmap
def roadmap():
    w, h = 1400, 700
    b = [header(w, "Delivery roadmap", "releases R1 to R4 lead to GA; R5 adds scale and federation; gates at each release")]
    qs = ["R1 · Alpha", "R2 · Beta", "R3 · Pilot", "R4 · GA", "R5 · Scale"]
    lx, top, qw = 300, 110, 210

    def at(v):                       # positions were drawn on six columns; R5 now takes the last two
        return v if v <= 4 else 4 + (v - 4) / 2
    for i, q in enumerate(qs):
        x = lx + i * qw
        b.append(R(x + 2, top, qw - 4, 36, SURF2, BORDER, 8))
        b.append(T(x + qw / 2, top + 24, q, 13.5, TEXT, 700, "middle"))
        b.append(f'<line x1="{x}" y1="{top + 40}" x2="{x}" y2="{h - 70}" stroke="{BORDER}" stroke-dasharray="3 6"/>')
    tracks = [("Foundation", AMBER, [(0, 1, "directory, lake, Dock")]),
              ("Semantics", VIOLET, [(0.6, 2.0, "ontologies, SHACL, graphs")]),
              ("Trust & security", ROSE, [(0.3, 1.4, "keys, ML-DSA, Object Lock"), (1.5, 3.4, "per-hop ACL, walls, receipts, leakage suite")]),
              ("Experience (Rachana UI)", BLUE, [(0.4, 1.2, "Stacks, Dock"), (1.4, 3.0, "Reading Rooms, Time Machine")]),
              ("Records & workflow", TEAL, [(1.2, 2.8, "retention, legal hold, attestation")]),
              ("AI & agents", GREEN, [(0.5, 1.5, "Java MCP"), (2.0, 3.9, "Librarian, grounding, Library Exam")]),
              ("Regulation", AMBER2, [(2.3, 4.0, "Reg-as-Code, Exam Room, packs"), (4.0, 5.2, "certifications")]),
              ("Scale & federation", SKY, [(3.0, 4.0, "migration bridge"), (4.0, 6.0, "Inter-Library Loan, multi-region")])]
    for k, (n, c, bars) in enumerate(tracks):
        y = top + 60 + k * 58
        b.append(T(lx - 20, y + 24, n, 14, TEXT, 650, "end"))
        for s, e_, lab in bars:
            x0, x1 = lx + at(s) * qw, lx + at(e_) * qw
            b.append(R(x0 + 3, y + 4, x1 - x0 - 6, 32, c, c, 8, 0, op=0.85))
            b.append(T(x0 + 14, y + 25, lab, 12.5, BG, 700))
    for xq, lab, c in [(1, "R1 gate", AMBER), (2, "R2 gate", VIOLET), (3, "R3 gate · pilot bank", BLUE), (4, "R4 gate · GA", GREEN), (5, "R5 gate", SKY)]:
        x = lx + xq * qw
        b.append(f'<polygon points="{x},{h - 66} {x + 9},{h - 56} {x},{h - 46} {x - 9},{h - 56}" fill="{c}"/>')
        b.append(T(min(x, w - 70), h - 24, lab, 12.5, c, 700, "middle"))
    svg("14-roadmap", w, h, "\n".join(b), "Delivery roadmap")


# ---------------------------------------------------------------- 15 reading room mock
def reading_room():
    w, h = 1400, 800
    b = [header(w, "Reading Room screen (Rachana Sutra on Drishti Elements)", "concept mock-up · three panes · everything scoped to the patron's Library Card")]
    X, Y, W, H = 40, 96, w - 80, h - 130
    b.append(R(X, Y, W, H, "#0b1222", BORDER, 12, shadow=True))
    b.append(R(X, Y, W, 44, SURF, BORDER, 12))
    b.append(T(X + 20, Y + 28, "Sūci", 16, AMBER, 800))
    b.append(T(X + 78, Y + 28, "Reading Rooms ›  FRTB Market Risk", 14, TEXT, 500))
    p, _ = pill(X + 420, Y + 10, "AS OF  2026-12-18", AMBER, 12)
    b.append(p)
    p, _ = pill(X + 580, Y + 10, "Library Card: Market Risk · Internal", TEAL, 12)
    b.append(p)
    b.append(R(X + W - 360, Y + 9, 340, 26, SURF2, BORDER, 13))
    b.append(T(X + W - 344, Y + 27, "Search catalog…  ⌘K", 12.5, FAINT))
    # left pane
    lx, ly, lw = X + 14, Y + 58, 360
    b.append(R(lx, ly, lw, H - 72, SURF, BORDER, 10))
    b.append(T(lx + 16, ly + 28, "Shelf · 37 Volumes", 14, TEXT, 700))
    b.append(T(lx + 16, ly + 52, "★ STAFF PICKS", 11.5, AMBER, 800))
    docs = [("FRTB Standardised Approach Policy", "@4 · active · 2026-10-02", True), ("IMA Desk Approval Procedure", "@2 · active · 2026-07-15", True),
            ("Market Risk Limit Framework", "@7 · active · 2026-11-20", False), ("P&L Attribution Test Standard", "@3 · active · 2026-05-09", False),
            ("Risk Factor Eligibility Test Guide", "@2 · active · 2026-03-30", False), ("NMRF Capital Methodology", "@5 · on Hold Shelf", False),
            ("Back-testing Exceptions Memo", "@1 · active · 2026-09-01", False)]
    for k, (n, m, star) in enumerate(docs):
        y = ly + 66 + k * 70
        sel = k == 2
        b.append(R(lx + 10, y, lw - 20, 60, "#22325a" if sel else SURF2, AMBER if sel else BORDER, 8, 1.2))
        b.append(T(lx + 24, y + 25, ("★ " if star else "") + n, 13, TEXT, 650))
        c = ROSE if "Hold" in m else MUTED
        b.append(T(lx + 24, y + 46, m, 12, c))
    # center graph
    gx, gy, gw = lx + lw + 12, ly, 520
    b.append(R(gx, gy, gw, H - 72, SURF, BORDER, 10))
    b.append(T(gx + 16, gy + 28, "Knowledge subgraph · urn:focus:frtb-market-risk", 13.5, TEXT, 700))
    import random
    random.seed(7)
    pts = [(gx + 260, gy + 300, AMBER, 16, "Limit Framework @7")]
    cols = [VIOLET, BLUE, TEAL, GREEN, ROSE]
    for i in range(16):
        ang = i / 16 * 6.283
        r = 120 + (i % 3) * 55
        import math
        pts.append((gx + 260 + r * math.cos(ang), gy + 300 + r * 0.82 * math.sin(ang), cols[i % 5], 8 + (i % 3) * 2, ""))
    for (x, y, c, r, l) in pts[1:]:
        b.append(f'<line x1="{pts[0][0]}" y1="{pts[0][1]}" x2="{x}" y2="{y}" stroke="{c}" stroke-opacity=".35" stroke-width="1.3"/>')
    for i in range(1, len(pts) - 1, 2):
        b.append(f'<line x1="{pts[i][0]}" y1="{pts[i][1]}" x2="{pts[i + 1][0]}" y2="{pts[i + 1][1]}" stroke="{FAINT}" stroke-opacity=".4"/>')
    for (x, y, c, r, l) in pts:
        b.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" fill-opacity=".9" stroke="{BG}" stroke-width="2"/>')
    b.append(T(pts[0][0], pts[0][1] + 36, pts[0][4], 12.5, AMBER, 700, "middle"))
    for k, (s, c) in enumerate([("Policy", AMBER), ("Control", VIOLET), ("Desk", BLUE), ("Risk factor", TEAL), ("Obligation", GREEN)]):
        b.append(f'<circle cx="{gx + 24 + k * 96}" cy="{gy + H - 104}" r="6" fill="{c}"/>')
        b.append(T(gx + 36 + k * 96, gy + H - 99, s, 12, MUTED))
    # timeline scrubber
    b.append(f'<line x1="{gx + 20}" y1="{gy + H - 130}" x2="{gx + gw - 20}" y2="{gy + H - 130}" stroke="{BORDER}" stroke-width="4" stroke-linecap="round"/>')
    b.append(f'<line x1="{gx + 20}" y1="{gy + H - 130}" x2="{gx + gw - 60}" y2="{gy + H - 130}" stroke="{AMBER}" stroke-width="4" stroke-linecap="round"/>')
    b.append(f'<circle cx="{gx + gw - 60}" cy="{gy + H - 130}" r="8" fill="{AMBER}"/>')
    b.append(T(gx + 20, gy + H - 142, "Time Machine", 11.5, AMBER, 700))
    # right chat
    cx_, cw_ = gx + gw + 12, W - lw - gw - 52
    b.append(R(cx_, gy, cw_, H - 72, SURF, BORDER, 10))
    b.append(T(cx_ + 16, gy + 28, "Reference Librarian", 14, TEXT, 700))
    b.append(R(cx_ + 60, gy + 46, cw_ - 76, 52, "#22325a", BORDER, 10))
    b.append(T(cx_ + 74, gy + 68, "Which desks breach the new NMRF", 12.5, TEXT))
    b.append(T(cx_ + 74, gy + 86, "capital threshold after @7?", 12.5, TEXT))
    b.append(R(cx_ + 14, gy + 112, cw_ - 76, 236, SURF2, BORDER, 10))
    ans = ["Two desks exceed the revised 12%", "NMRF share in the Limit Framework @7", "§3.4 (was 15% in @6):", "",
           "• Credit Flow: 13.8%  [1]", "• EM Rates: 12.4%  [2]", "", "3 claims · 3 grounded · 0 refused"]
    for k, s in enumerate(ans):
        c = GREEN if k == len(ans) - 1 else (TEXT if k < 4 else MUTED)
        b.append(T(cx_ + 28, gy + 138 + k * 24, s, 12.5, c, 600 if k == len(ans) - 1 else 400))
    for k, (s, c) in enumerate([("[1] MRL-FW @7 §3.4", TEAL), ("[2] Desk Q4 pack @1", TEAL), ("receipt rcpt-K81P ✓", GREEN)]):
        p, _ = pill(cx_ + 14, gy + 364 + k * 34, s, c, 12)
        b.append(p)
    b.append(R(cx_ + 14, gy + H - 130, cw_ - 28, 44, SURF2, BORDER, 10))
    b.append(T(cx_ + 28, gy + H - 103, "Ask within this Reading Room…", 12.5, FAINT))
    svg("15-reading-room", w, h, "\n".join(b), "Reading Room screen concept")


# ---------------------------------------------------------------- 16 extraction waterfall
def waterfall():
    w, h = 1280, 460
    b = [header(w, "Zero-LLM-first extraction waterfall", "deterministic first; each tier only handles what the tier above could not")]
    tiers = [("Tier 1 · deterministic (Java 25)", "frontmatter · tables · regex (LEI, ISIN, control ids) · Aho-Corasick gazetteers", "bit-identical · ~10k pages/s/node", 0.70, AMBER),
             ("Tier 2 · classical NLP (ONNX / Python)", "GLiNER · spaCy EntityRuler · layout + visual page models", "bit-identical with pinned models", 0.24, VIOLET),
             ("Tier 3 · schema-constrained LLM (optional)", "ambiguous prose only · JSON-schema output · budgeted", "logged in receipts · reviewable", 0.06, ROSE)]
    for k, (n, d, p, share, c) in enumerate(tiers):
        y = 100 + k * 112
        width = 1180 - k * 170
        x = 50 + k * 85
        b.append(R(x, y, width, 92, SURF, c, 14, 1.5, shadow=True))
        b.append(T(x + 22, y + 34, n, 16, TEXT, 750))
        b.append(T(x + 22, y + 60, d, 13, MUTED))
        b.append(T(x + 22, y + 80, p, 12, c, 600))
        b.append(T(x + width - 22, y + 56, f"~{int(share * 100)}%", 30, c, 800, "end"))
    b.append(T(w - 40, h - 18, "illustrative share of extracted facts, target for a policy corpus", 12, FAINT, 400, "end", italic=True))
    svg("16-extraction-waterfall", w, h, "\n".join(b), "Extraction waterfall")


# ---------------------------------------------------------------- 17 Entra ID sign-in sequence
def entra_sequence():
    w, h = 1280, 820
    b = [header(w, "Sign-in with Microsoft Entra ID", "authorization code flow with PKCE · the server checks everything")]
    lanes = [("Browser", "the person", SKY), ("Sūci console", "thin: carries, never decides", BLUE),
             ("Sūci Server", "any node of the cluster", AMBER), ("Card Catalog", "PostgreSQL · schema suci", TEAL),
             ("Entra ID", "the bank's tenant", VIOLET)]
    xs = [120, 360, 620, 880, 1140]
    for (name, sub, c), x in zip(lanes, xs):
        b.append(R(x - 95, 92, 190, 56, SURF, c, 12, 1.5, shadow=True))
        b.append(T(x, 116, name, 15, TEXT, 700, "middle"))
        b.append(T(x, 136, sub, 11, MUTED, 400, "middle"))
        b.append(f'<line x1="{x}" y1="150" x2="{x}" y2="{h - 40}" stroke="{c}" stroke-opacity=".35" stroke-width="2" stroke-dasharray="4 6"/>')
    steps = [
        (0, 1, "GET /login/oidc", SKY, ""),
        (1, 2, "POST /api/v1/auth/oidc/start (service token)", BLUE, ""),
        (2, 3, "keep state · nonce · verifier", AMBER, ""),
        (2, 1, "authorize URL + state", AMBER, ""),
        (1, 0, "303 to Entra · cookie = signed state", BLUE, ""),
        (0, 4, "sign in · MFA · Conditional Access", SKY, ""),
        (4, 0, "303 /login/oidc/callback?code&state", VIOLET, ""),
        (0, 1, "callback: cookie must match state", SKY, "login CSRF stops here"),
        (1, 2, "POST /api/v1/auth/oidc/finish {state, code}", BLUE, ""),
        (2, 3, "take(state): deleted at once", AMBER, "replay stops here"),
        (2, 4, "code + verifier (+ secret) → ID token", AMBER, ""),
        (2, 2, "verify: keys · iss · aud · exp · nonce · amr=mfa", AMBER, "forgery stops here"),
        (2, 3, "person by oid · group claim → memberships", AMBER, ""),
        (2, 1, "the person, as the server knows them", AMBER, ""),
        (1, 2, "POST /api/v1/auth/sessions → session", BLUE, ""),
        (1, 0, "303 + session cookie", BLUE, ""),
    ]
    y = 182
    for k, (a, z, label, c, note) in enumerate(steps, 1):
        x1, x2 = xs[a], xs[z]
        b.append(num(min(x1, x2) - 22 if a != z else x1 - 22, y - 4, str(k), c, 11))
        if a == z:
            b.append(f'<path d="M{x1},{y - 6} h60 v16 h-58" fill="none" stroke="{c}" stroke-width="1.8" marker-end="url(#ahA)"/>')
            b.append(T(x1 + 70, y + 4, label, 12.5, TEXT))
        else:
            b.append(A(x1 + (6 if x2 > x1 else -6), y, x2 + (-6 if x2 > x1 else 6), y, c, None, 1.8, "ahA" if c == AMBER else "ah"))
            b.append(T((x1 + x2) / 2, y - 8, label, 12.5, TEXT, 500, "middle"))
        if note:
            b.append(pill(1010 if a != 2 or z != 2 else 1010, y - 16, note, ROSE, 11)[0])
        y += 38
    svg("17-entra-sequence", w, h, "\n".join(b), "Sign-in with Microsoft Entra ID")


# ---------------------------------------------------------------- 18 Entra identities to Library Cards
def entra_mapping():
    w, h = 1280, 560
    b = [header(w, "From an Entra identity to a Library Card", "Entra says who; Sūci decides what")]
    b.append(card(40, 100, 330, 200, "Entra ID token", ["• oid  7f3c…  (the person, forever)", "• preferred_username  priya@bank",
                                                        "• groups  [g-risk, g-credit, …]", "• amr  [pwd, mfa]", "• signed by the tenant's key"], VIOLET))
    b.append(card(475, 100, 330, 200, "Sūci principals", ["• priya  external_id = 7f3c…", "• risk-analysts  GROUP  ext = g-risk",
                                                         "• credit-team  GROUP  ext = g-credit", "• unknown group ids: ignored",
                                                         "• unknown person: refused"], TEAL))
    b.append(card(910, 100, 330, 200, "Roles at nodes", ["• risk-analysts: reader @ ou=Risk", "• credit-team: writer @ ou=Credit",
                                                        "• priya: curator @ Credit Policy", "• granted in Sūci, four eyes", "• dated, bitemporal"], AMBER))
    b.append(A(372, 200, 470, 200, VIOLET, None, 2.2))
    b.append(T(421, 190, "match", 12, MUTED, 500, "middle"))
    b.append(A(807, 200, 905, 200, TEAL, None, 2.2))
    b.append(T(856, 190, "hold", 12, MUTED, 500, "middle"))
    b.append(R(40, 340, 1200, 180, SURF2, BORDER, 14))
    b.append(T(64, 374, "At every sign-in", 16, TEXT, 700))
    rows = [("Joiner", "added to a known Entra group → member at next sign-in → the group's roles apply", GREEN),
            ("Mover", "group claim changes → old memberships end, new ones begin, both kept in history (Time Machine)", SKY),
            ("Leaver", "account disabled in Entra → cannot sign in; SCIM (Release 2) ends memberships at once, not at next sign-in", ROSE),
            ("Hand-made", "memberships made in Sūci or by SCIM are never touched by the claim", MUTED)]
    for k, (t, d, c) in enumerate(rows):
        yy = 406 + k * 28
        b.append(pill(64, yy - 15, t, c, 11, w=96)[0])
        b.append(T(176, yy, d, 13, MUTED))
    svg("18-entra-mapping", w, h, "\n".join(b), "From an Entra identity to a Library Card")


# ---------------------------------------------------------------- 19 what the server checks
def entra_checks():
    w, h = 1280, 600
    b = [header(w, "Every check, and the attack it stops", "ID tokens are verified by Sūci Server with the JDK alone")]
    checks = [("Signature", "RS256/384/512 with a key Entra publishes", "a forged or altered token", AMBER),
              ("alg", "never none, never HS256", "algorithm-confusion attacks", AMBER),
              ("Issuer", "exactly the configured tenant", "a token from another tenant", AMBER),
              ("Audience", "this application's client id (azp if several)", "a token minted for another app", AMBER),
              ("Expiry", "exp and iat, 60 s skew", "an old or pre-dated token", AMBER),
              ("Nonce", "the one made for this sign-in", "token injection and replay", AMBER),
              ("PKCE", "S256 verifier only the server holds", "a stolen authorization code", TEAL),
              ("State", "single use, 10 minutes, in the catalogue", "replaying a callback", TEAL),
              ("Browser", "signed cookie must match the state", "login CSRF (signing you in as someone else)", BLUE),
              ("MFA", "amr includes mfa (production insists)", "a password-only sign-in", ROSE),
              ("Who", "oid must be a known, active person", "a stranger in the tenant", ROSE),
              ("Return", "a path on the console only", "an open redirect to a phishing site", BLUE)]
    for k, (n, how, stops, c) in enumerate(checks):
        col, row = k % 2, k // 2
        x, y = 40 + col * 610, 96 + row * 80
        b.append(R(x, y, 590, 66, SURF, BORDER, 12, shadow=True))
        b.append(f'<rect x="{x}" y="{y}" width="5" height="66" rx="2.5" fill="{c}"/>')
        b.append(T(x + 20, y + 27, n, 15, TEXT, 700))
        b.append(T(x + 20, y + 49, how, 12.5, MUTED))
        b.append(T(x + 575, y + 27, "stops", 11, FAINT, 400, "end"))
        b.append(T(x + 575, y + 49, stops, 12.5, c, 600, "end"))
    svg("19-entra-checks", w, h, "\n".join(b), "Every check, and the attack it stops")


if __name__ == "__main__":
    for f in (hero, library_model, positioning, heatmap, architecture, ingestion, query, graph_tiers, time_machine,
              receipt, security, regulatory, federation, roadmap, reading_room, waterfall, entra_sequence, entra_mapping, entra_checks):
        f()
    print("wrote", len(list(OUT.glob("*.svg"))), "figures to", OUT)
