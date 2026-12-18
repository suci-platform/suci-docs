<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

# Sūci logo proposals

Five proposals for the Sūci mark. All of them use the Drishti palette (navy `#0e1628`, amber `#e8a33a`) and share one wordmark: **Sūci** in Inter ExtraBold, with the macron of *ū* drawn as an amber bar. Under each is the slogan **"Every answer has a Call Number."**

Each proposal comes with:

- a board (`*-board.svg`);
- the mark on dark and light grounds (`*-mark.svg`, `*-mark-light.svg`);
- lockups (`*-lockup-dark.svg`, `*-lockup-light.svg`).

## A · Threaded S *(recommended)*

![Proposal A](A-threaded-board.svg)

A needle with a thread drawn through its eye as an **S**. *Sūci* means "needle": precise, and it ties everything together (content, permissions, graph, time). It is distinctive, it reads at 16 px, and it owns a shape no ECM vendor uses.

## B · The Stacks

![Proposal B](B-stacks-board.svg)

Book spines on a shelf, with one amber spine leaning out: the one exact answer. The most literal link to the Grand Library model; slightly more generic.

## C · Pinpoint

![Proposal C](C-pinpoint-board.svg)

A needle tip lands on the centre of rings that stand for time and scope. Says "precise, as of a point in time". Weaker at very small sizes.

## D · सू Monogram

![Proposal D](D-devanagari-board.svg)

The Devanagari syllable **सू** in a tile, with a needle as its base stroke. The strongest heritage identity, and a good choice for a **seal or secondary mark** (receipts, certificates, the Exam Room watermark).

## E · Graph Needle

![Proposal E](E-graph-needle-board.svg)

Knowledge-graph nodes converge into one sharp point: "many sources, one provable answer". Technical in tone; it speaks most directly to architects.

## Recommendation

Use **A (Threaded S)** as the primary logo and **D (सू monogram)** as the seal on signed artifacts: Answer Receipts, destruction certificates and evidence packages.

## Rebuilding

```bash
python3 tools/build_logos.py     # writes brand/proposals/*.svg
tools/outline_text.sh            # converts text to paths (needs Inkscape, Inter, Noto Sans Devanagari)
```
