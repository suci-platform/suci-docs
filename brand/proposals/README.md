<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

# Sūci logo proposals

Six proposals for the Sūci mark; **F was chosen**. All of them use the Drishti palette (navy `#0e1628`, amber `#e8a33a`) and share one wordmark: **Sūci** in Inter ExtraBold, with the macron of *ū* drawn as an amber bar. Under each is the slogan **"Every answer has a Call Number."**

Each proposal comes with:

- a board (`*-board.svg`);
- the mark on dark and light grounds (`*-mark.svg`, `*-mark-light.svg`);
- lockups (`*-lockup-dark.svg`, `*-lockup-light.svg`).

## A · Threaded S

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

## F · Books in a DAG: **chosen** *(the owner's idea)*

![Proposal F](F-books-dag-board.svg)

A stack of books inside the simplest DAG: a triangle of three nodes with every edge pointing one way (top → left, top → right,
left → right). The sink node, the answer, is amber. It puts the library and the knowledge graph into one picture and reads well down
to about 24 px; at 16 px, a favicon can show the triangle alone.

## Decision

**F (Books in a DAG) is the Sūci logo** (owner's decision, 18 December 2026). **D (सू monogram)** remains available as a seal on
signed artifacts (Answer Receipts, destruction certificates, evidence packages) if wanted. Each repository's `brand/` folder is
generated from F by `suci-platform/tools/repo_brand.py`.

## Rebuilding

```bash
python3 tools/build_logos.py     # writes brand/proposals/*.svg
tools/outline_text.sh            # converts text to paths (needs Inkscape, Inter, Noto Sans Devanagari)
```
