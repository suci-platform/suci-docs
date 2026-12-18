<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

<p align="center"><img src="product/images/01-hero.svg" alt="Sūci: Every answer has a Call Number" width="100%"></p>

# Sūci documents

**Sūci (सूचि)** is an AI-native, ontology-driven content and knowledge platform for regulated banks.

> **Every answer has a Call Number.**

| Document | What it is |
|---|---|
| [**Sūci Product Document**](product/Suci_Product_Document.md) | **The comprehensive document**: vision, features, competitive analysis, requirements (incl. EU / US / Canada banking regulation), design and architecture, delivery roadmap |
| [**Sprint plan**](product/Suci_Sprint_Plan.md) | Sprint 0 and sprints 1–36 (Jan 2027 – Jun 2028), releases R1–R5 |
| [Logo proposals](brand/proposals/README.md) | Five logo proposals with boards, marks and lockups |
| `Suci_Product_Vision_and_Architecture-v2.docx` | The earlier v2.0 charter, kept for history; superseded by the Product Document |

## Layout

```
README.md                         this page
LICENSE                           proprietary licence
product/Suci_Product_Document.md  the product document
product/Suci_Sprint_Plan.md       the sprint plan
product/images/                   its figures (SVG)
brand/proposals/                  logo proposals (SVG)
tools/                            scripts that rebuild the figures and logos
```

## Rebuilding the figures

```bash
python3 tools/build_diagrams.py   # product/images/*.svg
python3 tools/build_logos.py      # brand/proposals/*.svg
tools/outline_text.sh             # text → paths, so files render without the fonts
```

## Licence

**Proprietary. Copyright © 2026 Ashutosh Sinha. All rights reserved.** This repository may be visible to the public, but no licence is granted: you may not copy, use, modify or distribute any of its content without the copyright holder's written permission. See [LICENSE](LICENSE).
