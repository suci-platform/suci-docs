<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

<p align="center"><img src="product/images/01-hero.svg" alt="Sūci: Every answer has a Call Number" width="100%"></p>

# Sūci documents

**Sūci (सूचि)** is an AI-native, ontology-driven content and knowledge platform for regulated banks.

> **Every answer has a Call Number.**

| Document | What it is |
|---|---|
| [**Sūci Product Document**](product/Suci_Product_Document.md) | **The comprehensive document**: vision, features, competitive analysis, requirements (incl. EU / US / Canada banking regulation), design and architecture, delivery roadmap |
| [**User journeys**](product/Suci_User_Journeys.md) | How analysts, policy owners, curators, compliance, agents, administrators and examiners use Sūci, with the AI |
| [**Graph store analysis**](product/Suci_Graph_Store_Analysis.md) | Where the knowledge graph and the Directory are stored; why not Apache AGE; ltree measurements |
| [**Test strategy**](product/Suci_Test_Strategy.md) | Test levels, test data, conformance kits, leakage suite, release gates (command-line Maven builds) |
| [**Feature list**](product/Suci_Feature_List.md) | High-level features; an asterisk marks where Sūci is ahead of IBM, OpenText, Hyland, Box, M-Files |
| [**Sprint plan**](product/Suci_Sprint_Plan.md) | Sprint 0 and sprints 1–36, releases R1–R5 |
| [**Entra ID integration**](product/Suci_Entra_ID_Integration.md) | Sign-in with Microsoft Entra ID (or any OIDC provider): the flow, every check, identities to Library Cards, setup, operations, limits |
| [Logo proposals](brand/proposals/README.md) | Six logo proposals; **F (Books in a DAG) chosen** |
| `Suci_Product_Vision_and_Architecture-v2.docx` | The earlier v2.0 charter, kept for history; superseded by the Product Document |

## The platform's repositories

| Repository | What | State |
|---|---|---|
| [suci-platform](https://github.com/suci-platform/suci-platform) | Index: repository list, compatibility, clone and build scripts | Sprint 0 |
| [suci-tools](https://github.com/suci-platform/suci-tools) | Shared Java 25 utilities | 0.1.0, seeded from Drishti Tools 1.1.0 |
| [suci-lake](https://github.com/suci-platform/suci-lake) | Immutable open lakehouse library (Delta, Iceberg, files) | 0.1.0, seeded from Drishti Lake 0.9.4 |
| [suci-server](https://github.com/suci-platform/suci-server) | The Java 25 back end (directory, ingestion, query, graph, trust, records, MCP) | skeleton |
| [suci-ui](https://github.com/suci-platform/suci-ui) | FastAPI back-end-for-frontend, Rachana Sutras, Drishti Elements | skeleton |
| [suci-ml](https://github.com/suci-platform/suci-ml) | Stateless model workers over gRPC | skeleton |
| [suci-packs](https://github.com/suci-platform/suci-packs) | Regulatory Readiness Packs (EU, US, Canada) | skeleton |
| [suci-testdata](https://github.com/suci-platform/suci-testdata) | Test ontology (with ERM), Bank of Example, golden scenarios, public-source manifest, scale generator | 0.1.0.dev0 |

## Layout

```
README.md                         this page
LICENSE                           proprietary licence
product/Suci_Product_Document.md  the product document
product/Suci_Entra_ID_Integration.md  sign-in with Microsoft Entra ID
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
