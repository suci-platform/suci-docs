<!--
  Sūci Product Document
  Copyright (c) 2026 Ashutosh Sinha. All rights reserved.
  PROPRIETARY. See the LICENSE file in the root of this repository.
-->

<p align="center"><img src="images/01-hero.svg" alt="Sūci: Every answer has a Call Number" width="100%"></p>

# Sūci (सूचि): Product Document

> **Every answer has a Call Number.**

| | |
|---|---|
| **Edition** | 3.0: vision, features, competitive analysis, requirements, design and architecture, delivery roadmap |
| **Supersedes** | *Master Product Vision, Requirements & Strategic Architecture Charter* v2.0 (`Suci_Product_Vision_and_Architecture-v2.docx`) and *Enhancements & Innovations* v1 |
| **Date** | 18 December 2026 |
| **Owner** | Ashutosh Sinha |
| **Status** | Draft for review |
| **Licence** | Proprietary. All rights reserved (see [LICENSE](../LICENSE)) |

---

## Contents

1. [Executive summary](#1-executive-summary)
2. [Vision, mission and principles](#2-vision-mission-and-principles)
3. [The problem and the people who have it](#3-the-problem-and-the-people-who-have-it)
4. [Market and competitive analysis](#4-market-and-competitive-analysis)
5. [Product concept: the Grand Library](#5-product-concept-the-grand-library)
6. [Features](#6-features)
7. [Requirements](#7-requirements)
8. [Design and architecture](#8-design-and-architecture)
9. [Delivery roadmap](#9-delivery-roadmap)
10. [Risks, assumptions and open decisions](#10-risks-assumptions-and-open-decisions)
11. [Glossary](#11-glossary)
12. [Sources](#12-sources)

---

## 1. Executive summary

Banks run on tens of millions of authoritative documents: credit policies, FRTB standards, ISDA/CSA agreements, model manuals, control matrices, board packs and regulator correspondence. The content platforms that govern this material (IBM FileNet, now Content Cortex; OpenText Documentum; Hyland; M-Files; Box) were designed for filing and retrieval. In 2025–26 every one of them added AI agents and, increasingly, knowledge graphs on top.

None of them can **prove** an AI answer. A bank cannot yet ask its content platform:

> *"What did our policy say on 31 March 2025, who was allowed to see it that day, which answer did the AI give the trader, and would it give the same answer now?"*

**Sūci** is built from first principles to answer that question. It brings together:

- an **LDAP-style directory** with cascading permissions;
- **immutable, signed Editions** stored in an **open lakehouse** (Delta Lake or Apache Iceberg);
- **formal ontologies** that validate content when it is written and feed several **knowledge graphs**;
- **ACL-enforced hybrid GraphRAG**, with a signed, replayable **Answer Receipt** for every AI answer.

All of this is presented through a library that anyone understands: Wings, Stacks, Call Numbers, Editions, Shelves, Reading Rooms and a Reference Librarian.

**Positioning:** incumbents compete on *"agents over content"*. Sūci matches that and competes on **governance you can prove**:

- **Time Machine**: any answer rebuilt as of any date, with the permissions of that date.
- **Answer Receipts**: signed, replayable evidence for every AI answer.
- **Regulation-as-Code**: obligations traced from regulation to policy, control and evidence.

All three are built for the bank regulators of the **EU, the US and Canada**.

**Technology:** Java 25 backend; Python FastAPI front end built entirely from **Drishti Elements** and **Drishti Rachana**; PostgreSQL, an RDF store and an open lakehouse underneath.

**Delivery:** releases R1 to R4 lead to general availability (GA) at R4; R5 adds scale, federation and certifications.

---

## 2. Vision, mission and principles

### 2.1 Name and slogan

*Sūci* (Sanskrit, सूचि) means **index**, **structured directory** and **a precision needle**: the needle that points straight at the knowledge you need.

**Slogan: "Every answer has a Call Number."**

In a library, a Call Number is the permanent, exact address of a book. Sūci's promise is that every AI answer is just as addressable: it points to a specific signed Edition, as of a specific date, for a specific reader.

Shorter alternatives, in the style of *"One lake. Every store."*:

| Candidate | Best used for |
|---|---|
| **Every answer has a Call Number.** *(recommended)* | product tagline; ties the brand to the library model |
| **Find it. Prove it.** | short form: banners, the login screen, conference booths |
| **Knowledge, on the record.** | regulator and compliance audiences |
| **The needle that knows.** | plays on the Sanskrit meaning |
| **Ask anything. Prove everything.** | AI-led marketing |

### 2.2 Vision

> Every enterprise document becomes an immutable, self-describing, ontology-governed node in a living library. It is secure by construction, open-format at rest and provable in every answer, and both people and AI agents can use it directly.

### 2.3 Mission (first three years)

Become the system of record for **policy, regulatory and contractual knowledge** in regulated financial institutions in the EU, the US and Canada. Replace or federate legacy ECM in that domain, and make the bank's AI answers defensible in front of a regulator.

### 2.4 Principles

| # | Principle | What it means in practice |
|---|---|---|
| P1 | **Library first, infrastructure invisible** | APIs, screens and agent tools all use library words. Business users never see SPARQL, SHACL, ltree or Parquet. |
| P2 | **Security inside the query plan** | Permissions are predicates inside SQL and SPARQL, checked at every graph hop. Results are never filtered after ranking. |
| P3 | **Provable by default** | Every Edition is hashed and signed. Every AI answer has a receipt. Every answer can be replayed as of its date. |
| P4 | **Deterministic first** | Extraction runs a waterfall: rules, then classical NLP, then an LLM only if needed. The same input gives bit-identical facts. |
| P5 | **Open format, proprietary product** | Content lives in open Parquet (Delta/Iceberg) and open RDF, so customers keep their data and an exit path. The Sūci software is proprietary. |
| P6 | **Write-time integrity** | Ontologies are contracts. Content that fails validation goes to the Hold Shelf, not into the knowledge graphs. |
| P7 | **Lake is the source of truth** | PostgreSQL and the RDF store are projections that can always be rebuilt from the lake. |
| P8 | **Right tool per layer** | Java 25 for the engine. Python FastAPI + Drishti for the UI. Python only for stateless ML workers. |

---

## 3. The problem and the people who have it

### 3.1 Seven structural failures of today's platforms

The first five come from the v2.0 charter; the last two were added after the 2026 market review.

1. **Permission leakage across decoupled stores.** ACLs live in the ECM; text chunks go to a separate vector store. Revocations and DENY rules arrive late, or never.
2. **Stale-version answers.** Vector search treats an expired Edition and its replacement as near-twins, so AI cites retired limits.
3. **Flat, unvalidated metadata.** Key-value templates have no class hierarchy, no inheritance, no write-time validation and no multi-hop reasoning.
4. **Folders vs. cross-cutting work.** A document filed in one department is invisible to the next. Copying it breaks lineage.
5. **Proprietary lock-in.** Binary stores, heavy JVM stacks and per-seat licences with poor lakehouse integration.
6. **Graph expansion leaks.** Hybrid RAG checks permissions at vector retrieval but not during graph expansion. Graph structure itself can be reconstructed by probing (arXiv 2602.08668, 2605.28645).
7. **AI answers cannot be defended.** No platform can show, years later, what an AI told a user, from which evidence, under which permissions. Regulators now expect exactly that: EU AI Act logging, OSFI E-23, US model-risk guidance.

### 3.2 Personas

| Persona | Need | Sūci journey |
|---|---|---|
| **Risk & Compliance Officer** | Accurate active policy, audit lineage, zero leakage | Reviews the Hold Shelf; compares @1 and @2 with the Semantic Diff; answers examiner questions with the Time Machine and Exam Room |
| **Business Analyst / Trader / PM** | Fast thematic answers without 8-level folders | Works in the *FRTB Market Risk* Reading Room; drags 10 Volumes onto a Study Table; asks the Reference Librarian |
| **Policy Owner** | Keep the policy current, attested and consistent | Gets Impact Ripple tasks, Contradiction Radar findings, re-certification reminders and attestation coverage |
| **Data / Ontology Curator** | Govern FIBO slices, hierarchies, obligations | Writes LinkML schemas, accepts ontology co-pilot proposals, watches graph health |
| **Enterprise Architect** | Sovereignty, open formats, scale, integration | Deploys on Delta or Iceberg, integrates Entra ID, Kafka and SIEM, federates Libraries by region |
| **CISO / Security** | Provable zero leakage, privileged-access control | Reviews leakage-suite reports, break-glass logs, recertification, probe alerts |
| **Model Risk Validator** | Validate Sūci's own AI | Reads model cards and Library Exam results; approves model changes |
| **Regulator / Auditor** (external) | Scoped, time-boxed evidence | Uses an Exam Room pinned to the exam reference date; receives signed evidence packages |
| **Autonomous AI agent** | Typed, cited, ACL-safe answers | Calls `search_catalog` and `ask_reading_room` over MCP with its own Library Card |

---

## 4. Market and competitive analysis

### 4.1 The market in late 2026

| Vendor | Direction | Implication for Sūci |
|---|---|---|
| **IBM Content Cortex** (successor to FileNet, CMOD, CM8) | Cloud-native rebuild. AI exposed through **MCP** to watsonx Orchestrate, Claude, Copilot and ChatGPT: classify, extract, redact, legal hold, search. | MCP access is **table stakes**. Sūci must win on what an agent can *prove*, not on having MCP. |
| **OpenText Content Aviator / Aviator Studio** | Agentic assistant that understands content structure and governance; customer-built agents from mid-2026. | Agents are bolted onto existing repositories. Versions and ACLs stay outside retrieval. |
| **Hyland Content Innovation Cloud** (Knowledge Discovery, Enterprise Agent Mesh) | Layers of content → **knowledge graphs + industry ontologies** → agents, with central guardrails. | Graph + ontology is mainstream. Sūci's edge: **write-time validation, immutable Edition graphs, in-query ACLs, as-of replay**. |
| **Box AI / Box Agent** | Permission-aware agents, admin-configured, remote MCP server. | Everyone says "permission-aware"; nobody publishes proof. |
| **M-Files, Doxis, Structr** | Metadata-driven filing (M-Files), process-centric ECM (Doxis), graph-based app platform (Structr). | Good ideas in metadata and graphs, but no formal W3C ontology validation, immutable graphs or lakehouse storage. |
| **IDP leaders** (UiPath, ABBYY, Tungsten; Gartner's first IDP Magic Quadrant, Sept 2025) | Hybrid "Document AI + GenAI" extraction for agentic automation. | Sūci's tiered extraction matches the market. Its difference is **bit-identical, replayable** extraction. |

### 4.2 Positioning

<p align="center"><img src="images/03-positioning.svg" alt="Market positioning map" width="100%"></p>

Everyone is moving **up** (more AI-native). Almost nobody is moving **right** (governance that can be proven). Sūci's strategy is to own the top-right quadrant: match the AI, beat everyone on proof.

### 4.3 Capability comparison

<p align="center"><img src="images/04-capability-heatmap.svg" alt="Capability heatmap" width="100%"></p>

This is the author's assessment of capability generally available in December 2026, from public material. **Validate it in proofs of concept before using it in sales material.** Incumbents lead today on records management and connector breadth; Sūci plans parity there (§6.3) rather than leadership.

### 4.4 What research says and where the gaps are

- **Hybrid RAG leaks at the graph pivot.** Authorization is enforced at vector retrieval but not during graph expansion (*Retrieval Pivot Attacks in Hybrid RAG*, arXiv 2602.08668). → Sūci checks ACLs at **every hop** (F-SEC-03).
- **Graph structure can be stolen.** >90% of a knowledge graph can be reconstructed by querying (GraphSteal, arXiv 2605.28645); entities and relations leak more than text (arXiv 2508.17222). → **Inference control and probe detection** (F-SEC-05, F-SEC-06).
- **Temporal GraphRAG exists, but without access control.** TG-RAG (arXiv 2510.13590) models facts at different times as distinct edges; no published work combines this with per-user ACLs. → **Time Machine** (F-TRU-01) fills that gap.
- **Visual retrieval** (ColPali, ICLR 2025) beats parse-and-chunk pipelines on tables and charts; late interaction is costly. → Used only for table- and chart-heavy pages (F-KNW-07).
- **Content provenance (C2PA)** reached document suites in 2026, and Gartner advises adoption. EU AI Act Art. 50 transparency applies from August 2026. → **Content Credentials** on exports and AI content (F-TRU-06).
- **Compliance as code** is emerging: regulations as machine-readable, executable objects (ISACA 2026; ICML 2026). → **Regulation-as-Code** (F-REG-01).

### 4.5 Why Sūci wins

1. **Proof, not promises.** Time Machine, Answer Receipts, leakage tests in every build.
2. **One substrate.** Content, permissions, ontology, graph and AI in one engine, so nothing drifts out of sync.
3. **Open at rest.** Customers keep Parquet and RDF, which shortens procurement, third-party-risk and exit-plan reviews (EBA, OSFI B-10).
4. **Built for bank examinations.** Exam Room, evidence packages and Regulatory Readiness Packs for the EU, the US and Canada.
5. **No big-bang migration.** Shadow mode over FileNet and Documentum, then lazy migration.

---

## 5. Product concept: the Grand Library

<p align="center"><img src="images/02-library-model.svg" alt="Grand Library model" width="100%"></p>

The Grand Library separates **where a document lives** (its Call Number, which also decides security inheritance) from **where people find it** (Shelves and Reading Rooms, which cut across departments without copying).

| Library concept | Technical meaning | Role |
|---|---|---|
| **Library** | Root tenant (`O=BMO`) | Owns everything below it |
| **Wing / Floor** | Top organisational unit (`OU=Finance`) | Main security boundary and base ontology |
| **Stack / Aisle** | Nested OU (`OU=Policy`) | Inherits ACLs and ontologies |
| **Call Number** | Canonical LDAP DN | Permanent address of a Volume. **A document is exactly one Volume at exactly one Call Number**: it belongs to one node only. Shelves *refer* to documents and never own them, so a document can be on many Shelves while living in one place |
| **Volume** | Logical document (`DOC=…`) | Identity across all Editions |
| **Edition** | Immutable version (`VER=@N`) | Signed, hashed, linked by `supersedes` |
| **Card Catalog / Catalog Card** | PostgreSQL index / per-Edition record | Metadata, chunks, vectors, provenance |
| **Classification System** | Ontology + SHACL shapes (LinkML) | Write-time contract; versioned as Editions |
| **Shelf (suci-focus)** | Virtual collection | Static, dynamic, hybrid or Study Table |
| **Reading Room** | Shelf + subgraph + Librarian | Three-pane workspace |
| **Staff Picks** | Pinned Editions | Curator highlights |
| **Study Table** | Expiring Shelf | Ad-hoc research or deal room |
| **Receiving Dock** | Ingestion saga | Store → extract → validate → graph → index |
| **Hold Shelf** | Quarantine | Failed validation; hidden until fixed |
| **Reference Librarian** | Scoped AI agent | Answers only within the Shelf and the reader's Library Card |
| **Library Card** | Identity + grants | Entra ID principal with DN ALLOW/DENY, walls, purpose |
| **Exam Room** *(new)* | Regulator Reading Room | Time-boxed, watermarked, pinned as of the exam date |
| **Inter-Library Loan** *(new)* | Federation | Query across sovereign Libraries without moving content |
| **Time Machine** *(new)* | Bitemporal as-of | Content, permissions and schema as of any date |
| **Answer Receipt** *(new)* | Signed answer record | Replayable evidence of an AI answer |

---

## 6. Features

Feature ids: `F-<area>-<nn>`. Tags: **[Signature]** new to the market · **[Parity+]** expected, done better · **[Reg]** regulatory driver. Release (R1–R4) refers to §9.

### 6.1 Signature features

#### F-TRU-01 Time Machine: bitemporal as-of everything **[Signature] [Reg]** · R1 groundwork, R3 UI

<p align="center"><img src="images/09-time-machine.svg" alt="Time Machine" width="100%"></p>

- Every query, answer, Shelf, permission and ontology can be evaluated **as of** any instant, on two axes: **valid time** (when a policy is in force) and **transaction time** (when Sūci knew it).
- ACLs, ontology bindings and Shelf membership are **append-only histories**, not mutable rows.
- Every REST endpoint and MCP tool accepts `as_of` (default: now).
- UI: a timeline scrubber in the Stacks browser and in every Reading Room.

#### F-TRU-02 Answer Receipts **[Signature] [Reg]** · R4

<p align="center"><img src="images/10-receipts-ripple.svg" alt="Answer receipts and impact ripple" width="100%"></p>

Each AI answer produces a receipt containing:

- caller and agent;
- scope hash;
- `as_of`;
- question;
- evidence Edition hashes and chunk ids;
- graph path;
- model ids;
- prompt-template hash;
- per-claim grounding;
- a hybrid **ML-DSA + Ed25519** signature.

Receipts are appended to a **Merkle transparency log**. **Replay** rebuilds the evidence set as of the original instant.

#### F-TRU-03 Claim-level grounding **[Signature]** · R4

Answers are split into atomic claims. Each claim needs a cited, entailing span and must agree with the graph. Numbers are checked against extracted facts (F-KNW-02). Unsupported claims are marked or removed.

#### F-TRU-04 Contradiction Radar **[Signature]** · R4

A background job finds conflicting **active** Editions (for example, two limits for the same counterparty class) and procedures citing retired controls. Each finding becomes a task for the owners.

#### F-TRU-05 Impact Ripple and Stale-Answer Recall **[Signature]** · R3

When a new Edition is published, Sūci:

1. compares its triples with the previous Edition;
2. follows the graph to dependent documents, controls, Shelves and receipts;
3. creates tasks for owners;
4. sends a corrected answer to anyone who received an answer based on retired facts.

#### F-REG-01 Regulation-as-Code **[Signature] [Reg]** · R4

- Obligations, permissions and prohibitions are extracted from regulations, policies and contracts into a **deontic graph** (based on LegalRuleML / ODRL, written in LinkML).
- Traceability runs **regulation article → policy clause → control → evidence Edition → owner**, with a gap heatmap.
- **Horizon scanning:** a newly received regulation gets a draft impact map automatically.

#### F-REG-02 Exam Room **[Signature] [Reg]** · R4

A Reading Room for examiners and auditors:

- time-boxed, read-only and watermarked with the viewer's name;
- fully logged;
- scoped to the request list and **pinned as of the exam reference date**;
- signed evidence-package export.

#### F-KNW-02 Facts as data **[Signature]** · R2

- Thresholds, limits, ratios, dates and amounts become **typed quantities**: unit, currency, operator and scope.
- They are stored in the graph and in lakehouse tables.
- Tables inside documents become queryable Iceberg/Delta tables.
- The Semantic Diff shows **numeric changes first**.

#### F-FED-01 Inter-Library Loan **[Signature] [Reg]** · post-GA

<p align="center"><img src="images/13-federation.svg" alt="Federation" width="100%"></p>

Separate Libraries per jurisdiction or legal entity, each with its own lake, keys, catalog and graphs. A federated broker fans out each query, evaluates ACLs **locally**, and returns only permitted results under a cross-border release policy.

#### F-AI-04 Library Exam **[Signature] [Reg]** · R4

- Golden question sets per Shelf, with expected citations.
- Automatic re-runs on every change of model, ontology, prompt or embedding.
- Release gate on grounding rate, citation precision, stale-edition rate and leakage.
- Results go into **model cards** for every AI component Sūci uses, as evidence for OSFI E-23, US model-risk guidance and EU AI Act documentation.

#### F-ONT-03 Ontology co-pilot and living schemas **[Signature]** · R2/R3

- Hold Shelf failures are clustered into proposed schema changes, which Curators approve.
- Ontologies are Volumes with Editions, each change with a migration plan and an Impact Ripple preview.
- **Desire-path reports** list frequent searches that found nothing.

#### F-MIG-01 Zero-downtime migration bridge **[Signature]** · R4/post-GA

1. **Shadow mode:** index FileNet, Documentum, OnBase or SharePoint in place, through their APIs or CMIS, with their ACLs.
2. **Lazy migration:** copy a document into the lake when it is opened or changed, recording the legacy id in PROV-O.
3. **Reconciliation:** compare hashes and ACL equivalence before the legacy system is decommissioned.

### 6.2 Core platform features

| Id | Feature | Release |
|---|---|---|
| F-DIR-01 | DN addressing `O= → OU= → DOC= → VER=@N`, any depth, stored as ltree | R1 |
| F-DIR-02 | Library Card grants READ / WRITE / CURATE / ADMIN, ALLOW / DENY, inherited; DENY wins | R1 |
| F-DIR-03 | Bitemporal ACL history (feeds F-TRU-01) | R1 |
| F-LAKE-01 | Immutable Editions in Delta Lake or Iceberg, chosen in `suci.yaml`; inline < 64 KB, larger in S3/MinIO by content address | R1 |
| F-LAKE-02 | SHA-256 + ML-DSA signature per Edition; verified on read | R1 |
| F-LAKE-03 | Object Lock (WORM) or audit-trail mode per Wing | R1 |
| F-DOCK-01 | Receiving Dock saga with outbox, idempotent steps, SSE progress | R1 |
| F-EXT-01 | Tier 1 deterministic extraction (frontmatter, tables, regex for LEI/ISIN/control ids, Aho-Corasick) | R1 |
| F-EXT-02 | Tier 2 classical NLP (GLiNER, spaCy EntityRuler) through ONNX or Python workers | R2 |
| F-EXT-03 | Tier 3 schema-constrained LLM, optional and budgeted | R2 |
| F-ONT-01 | LinkML → OWL / SHACL / Pydantic; bound at O=, OU=, DOC= or VER= level | R2 |
| F-ONT-04 | **Several ontologies on one document at once:** bindings add up down the tree (a Volume can carry the bank ontology, the ERM ontology and FIBO together). An Edition is validated against the shapes of **every** ontology that applies, and its facts are typed in all of them. A conflict between ontologies (e.g. two incompatible cardinalities) is reported when the binding is made, not discovered at ingestion | R3 (moved from R2 at the Sprint 11 gate) |
| F-ONT-02 | SHACL gate; failures go to the Hold Shelf | R2 |
| F-KG-01 | Three tiers of named graphs, multi-graph routing (§8.6) | R2 |
| F-SRCH-01 | Hybrid retrieval: BM25 + vector + graph expansion, RRF fusion, supersession filter | R2 |
| F-SHELF-01 | Static, dynamic (SPARQL rule), hybrid and Study Table Shelves; rules re-evaluated on change | R3 |
| F-SHELF-02 | **Focus groups across many nodes and many ontologies:** a Shelf gathers any nodes (Volumes, Stacks, Wings, from anywhere in the Directory) into one knowledge subgraph that can be viewed and queried together (SPARQL, search, the Reference Librarian). Its members can be chosen by node, by rule, or **by ontology** (e.g. "everything bound to the ERM ontology and to FIBO under `ou=Risk`"). An **ontology lens** (one or several ontologies) shows the subgraph through those vocabularies only. Always within the reader's Library Card and `as_of` | R3 |
| F-ROOM-01 | Reading Room: Shelf list, subgraph canvas, Reference Librarian | R3 |
| F-DIFF-01 | Semantic Edition Diff: text, triples, numbers | R3 |
| F-REC-01 | Cross-Shelf recommendations by shared LEIs, ISINs, controls (ACL-filtered) | R3 |
| F-API-01 | OpenAPI 3.1 REST, Java and Python SDKs | R1→R4 |
| F-EVT-01 | Kafka / RabbitMQ events (`edition.published`, `edition.quarantined`, `shelf.updated`, `answer.recalled`) + lake change feed | R2 |
| F-MCP-01 | MCP server (Java): `search_catalog`, `ask_reading_room`, `get_edition`, `compare_editions`, governed write tools, MCP resources for Shelves | R1 skeleton, R4 GA |

### 6.3 Enterprise must-haves (parity+)

| Id | Feature | Release |
|---|---|---|
| F-RM-01 | Retention schedules as ontology rules; event-based triggers | R3 |
| F-RM-02 | Legal hold by matter, with custodians and notices; overrides retention and erasure | R3 |
| F-RM-03 | Disposition review and a signed **certificate of destruction** | R3 |
| F-RM-04 | Alignment with ISO 15489, ISO 16175, MoReq2010, DoD 5015.2 | post-GA certification |
| F-PRIV-01 | **Crypto-shredding**: per-Edition / per-subject envelope keys; erasure = key destruction; derived triples and vectors removed by a tombstone Edition | R1 keys, R3 workflow |
| F-PRIV-02 | DSAR search across all Editions and graphs | R3 |
| F-WF-01 | Review workflow draft → review → approve → publish, maker-checker, declarative and versioned | R3 |
| F-WF-02 | **Attestation campaigns** ("all traders confirm Policy X @4 by 31 Jan") with coverage by team | R3 |
| F-WF-03 | Owner re-certification of policies with escalation | R3 |
| F-COL-01 | Comments anchored to spans and triples, carried across Editions | R3 |
| F-ING-01 | Connectors: SharePoint/OneDrive, Exchange/Outlook, file shares, Confluence, S3 | R3 (file shares, S3) → R4 (SharePoint/OneDrive, Exchange/Outlook, Confluence); moved from R2 at the Sprint 11 gate |
| F-ING-02 | OCR, PDF/A renditions, email with attachments (PDF text layer done in R2, Sprint 11) | R3 (moved from R2 at the Sprint 11 gate) |
| F-KNW-07 | Visual page retrieval (ColPali-style) for table- and chart-heavy pages | R4 |
| F-RED-01 | Redaction as a derived Edition; original kept under restricted ACL | R3 |
| F-TRU-06 | C2PA Content Credentials on exports and AI-generated content; RFC 3161 and eIDAS qualified time-stamps | R4 |
| F-INT-01 | CMIS 1.1 facade | R4 |
| F-OPS-01 | OpenTelemetry end to end; **no sampling for audit events**; SIEM export (OCSF) | R1→R4 |
| F-OPS-02 | Active/passive multi-region, documented RPO/RTO, DR drills, rebuild of catalog and graphs from the lake | R4 |
| F-OPS-03 | LLM cost budgets per Shelf and per Wing | R4 |
| F-OPS-04 | **Active-active cluster:** any number of Sūci Server nodes serve the same storage in parallel; the UI connects to any node; a node can fail or be upgraded with no lost or duplicated work (§8.16) | R1→R4 |

### 6.4 Security features

<p align="center"><img src="images/11-security.svg" alt="Security model" width="100%"></p>

| Id | Feature | Release |
|---|---|---|
| F-SEC-01 | Entra ID / OIDC, MFA; group claims → Library Card principals | R1 |
| F-SEC-02 | ACL predicates pushed into SQL and SPARQL **before** ranking | R2 |
| F-SEC-03 | **ACL check at every graph hop** | R2 |
| F-SEC-04 | **Information barriers** (walls) + wall-crossing workflow with approval, expiry and log | R3 |
| F-SEC-05 | Inference control: suppress or fuzz counts and existence for restricted entities | R4 |
| F-SEC-06 | Probe detection: rate limits and alerts on graph-reconstruction patterns | R4 |
| F-SEC-07 | Agent Library Cards; on-behalf-of = **intersection** of scopes; capability tokens for writes; human approval where policy requires | R4 |
| F-SEC-08 | Prompt-injection quarantine; untrusted text is *tainted* and never treated as an instruction | R4 |
| F-SEC-09 | Admins cannot read content by default; **break-glass** with reason, expiry and review | R3 |
| F-SEC-10 | Quarterly **access recertification**; unanswered grants expire | R3 |
| F-SEC-11 | Classification labels (Public / Internal / Confidential / Restricted) follow content into graphs, vectors and answers; Microsoft Purview sync | R3 |
| F-SEC-12 | **Adversarial leakage suite in every build** (`mvnw verify`): 0 disclosures to release | R2 onward |

---

### 6.5 RBAC, administration and management

Content access stays with the **Library Card** (Call-Number ACLs, ALLOW/DENY, inherited). **RBAC** governs everything else: who
administers what, who curates, who audits, who approves. It also grants content access in bulk, by role. A principal's effective access
is: (direct ALLOW + role grants) minus DENY. It is evaluated for any date (Time Machine) and is always explainable.

| ID | Feature | Release |
|---|---|---|
| F-RBAC-01 | **Roles** as named bundles of permissions (content: READ / WRITE / CURATE; administration: `directory.manage`, `role.assign`, `acl.manage`, `ontology.publish`, `retention.manage`, `hold.manage`, `keys.manage`, `cluster.operate`, `audit.read`, `exam.host`, ...). Built-in **node roles**, held at any node: Reader, Writer, Curator, Admin. Built-in **platform roles**: System Administrator, Auditor, Compliance Officer, Key Custodian, Examiner (external, time-boxed), Agent. Custom roles by composition | R1 |
| F-RBAC-02 | **Scoped assignment:** a role is granted to a user, group or agent **at a Call Number** and applies to its subtree (an Admin of `ou=Risk` only); assignments have start and end dates and keep full bitemporal history **\*** | R1 |
| F-RBAC-03 | **Roles at any node:** a person may hold Reader, Writer, Curator or Admin at any node of the hierarchy (Library, Wing, Stack or Volume), each covering that node's subtree; each content role includes the one before (Reader < Writer < Curator). Whoever holds `role.assign` over a node grants node roles there; only a holder of `role.manage` grants platform roles. **Need-to-know:** an Admin manages its subtree (nodes, Library Cards, roles, walls, ontologies) through a management view that shows what a node holds, never what a document says, and reads content only if also given a content role. **The System Administrator holds every right at every node**, content included (owner's decision); **every content read through it is flagged in the audit log** for compliance officers and auditors, and the production profile warns when fewer than two people hold it. **Four eyes:** no one grants a role to themselves; the request waits for a second person holding `change.approve`, who is neither the proposer nor the receiver (enforced in the database as well). **Separation of duties:** conflicting role pairs are refused (Auditor with Admin or System Administrator; Key Custodian with System Administrator) | R1→R3 |
| F-RBAC-04 | **Maker-checker for administration:** role, ACL, wall, retention and key changes are proposed, approved by a second person, and then applied; everything is signed into the audit log **\*** | R2 |
| F-RBAC-05 | **Access Explorer:** *who can see this?*, *what can this person see?* and **why** (the role, assignment and ACL path), for any date **\*** | R2 |
| F-RBAC-06 | **Identity sync:** OIDC (Entra ID, Okta, Ping) login; **SCIM 2.0** provisioning of users and groups; joiner-mover-leaver events revoke at once; group claims mapped to roles | R1→R2 |
| F-RBAC-07 | **Access recertification** campaigns per role and per Wing; unanswered grants expire (with F-SEC-10) | R3 |
| F-ADM-01 | **Admin UI** (Rachana Sutras, Drishti Elements): Directory, users / groups / agents, roles and assignments, ACLs and walls, Access Explorer, approval queue, audit log search | R1→R3 |
| F-ADM-02 | **Operations UI:** cluster members, leases, work queue, graph store and plugins, lake health, schema version, jobs, alerts; drain and resume a node | R2→R4 |
| F-ADM-03 | **Governance UI:** ontology Editions, Readiness Packs, retention schedules, legal holds, disposition, key custody (KMS / HSM status), LLM budgets and model registry | R2→R4 |
| F-ADM-04 | **Management API and CLI** (`suci-admin`): every admin action is an API call, scriptable and audited; nothing is UI-only | R1→R4 |
| F-ADM-05 | **Configuration as code:** export and import roles, assignments, Directory skeleton, walls and policies as signed YAML, reviewed in Git, applied through maker-checker, with diff and dry run **\*** | R3 |
| F-ADM-06 | **Tenancy and delegation:** several Libraries per installation (e.g. legal entities or jurisdictions), each with its own administrators; a System Administrator manages the platform, not the content | R3 |
| F-ADM-07 | **Audit log:** every admin and access decision, unsampled, tamper-evident (Merkle-sealed like receipts), searchable and exportable (OCSF / SIEM) | R1→R3 |

## 7. Requirements

### 7.1 Functional requirements

Requirements FR-01 to FR-10 come from v2.0 and are kept, some tightened. FR-11 to FR-30 are new.

| Id | Requirement | Features |
|---|---|---|
| FR-01 | Arbitrary-depth DN hierarchy; every Edition append-only, SHA-256-hashed, signed, linked by `supersedes` | F-DIR-01, F-LAKE-02 |
| FR-02 | Cascading Library Card ACLs (READ/WRITE/CURATE/ADMIN, ALLOW/DENY, DENY wins), enforced inside PostgreSQL and SPARQL before ranking **and at every graph hop** | F-DIR-02, F-SEC-02/03 |
| FR-03 | Delta or Iceberg selected by configuration with no upstream code change; inline < 64 KB, larger in object storage | F-LAKE-01 |
| FR-04 | Collected and extracted metadata both stored per Catalog Card | F-DOCK-01 |
| FR-05 | Tier 1 → 2 → 3 extraction waterfall; Tier 1 and 2 bit-identical on re-run | F-EXT-01..03 |
| FR-06 | Ontology binding at any level; validated slices routed to several Domain KGs; failures to the Hold Shelf | F-ONT-01/02, F-KG-01 |
| FR-07 | Static, dynamic, hybrid and Study Table Shelves with derived subgraphs; dynamic rules re-evaluated when the rule or the ontology changes | F-SHELF-01 |
| FR-08 | Hybrid GraphRAG (BM25 + vector + graph, RRF) and Semantic Diff (text, triples, numbers) | F-SRCH-01, F-DIFF-01 |
| FR-09 | REST (OpenAPI 3.1), MCP tools and resources, events and change feed | F-API-01, F-MCP-01, F-EVT-01 |
| FR-10 | Cross-Shelf recommendations by shared identifiers, ACL-filtered | F-REC-01 |
| FR-11 | Every API and MCP call accepts `as_of`; results match the state at that instant on both time axes | F-TRU-01 |
| FR-12 | Every AI answer produces a signed Answer Receipt in a Merkle log; any receipt can be replayed | F-TRU-02 |
| FR-13 | Answers are split into claims; each claim is grounded or flagged | F-TRU-03 |
| FR-14 | Publishing an Edition triggers impact analysis, owner tasks and stale-answer recall | F-TRU-05 |
| FR-15 | Conflicting active Editions are detected and assigned | F-TRU-04 |
| FR-16 | Quantities and tables are extracted as typed, queryable data | F-KNW-02 |
| FR-17 | Obligations extracted into a deontic graph and traced to policies, controls and evidence | F-REG-01 |
| FR-18 | Exam Room with time box, watermark, as-of pin and signed evidence export | F-REG-02 |
| FR-19 | Retention, legal hold and disposition with certificates | F-RM-01..03 |
| FR-20 | Erasure by crypto-shredding, blocked by legal hold | F-PRIV-01 |
| FR-21 | Workflows, attestation campaigns, re-certification | F-WF-01..03 |
| FR-22 | Information barriers with wall-crossing workflow | F-SEC-04 |
| FR-23 | Agents have their own Library Cards; on-behalf-of uses scope intersection | F-SEC-07 |
| FR-24 | Ontologies are versioned; changes carry a migration plan | F-ONT-03 |
| FR-25 | Library Exam golden sets per Shelf; release blocked on regression | F-AI-04 |
| FR-26 | Model card per AI component, with validation evidence | F-AI-04 |
| FR-27 | Shadow-mode indexing and lazy migration from legacy ECM with reconciliation | F-MIG-01 |
| FR-28 | Federated query across Libraries with local ACL evaluation and a release policy | F-FED-01 |
| FR-29 | Catalog and graphs fully rebuildable from the lake | F-OPS-02 |
| FR-30 | Access recertification, break-glass and privileged-activity logging | F-SEC-09/10 |

### 7.2 Non-functional requirements

| Quality | Target |
|---|---|
| Ingestion throughput | ≥ 10,000 Markdown pages/s per node for Tier 1 (Java 25 virtual threads) |
| Query latency | < 200 ms p95 for ACL-scoped hybrid search over 10M+ chunks; < 3 s p95 to first token for Reading Room answers |
| Determinism | Tier 1 and Tier 2 produce bit-identical facts on re-run (pinned models) |
| Leakage | **0** unauthorized chunk, triple, count or existence disclosures under the adversarial suite |
| Replay fidelity | 100% of receipts reproduce the same evidence set |
| Availability | 99.9% per region (GA); RPO ≤ 15 min, RTO ≤ 4 h (configurable stricter) |
| Scale | 100M Editions, 1B+ triples per Library through the Graph SPI; horizontal read **and write** scaling: N active-active Sūci Server nodes on one storage (§8.16) |
| Cluster failover | A node lost mid-request: the UI retries on another node within 2 s; its in-flight work is taken over within one lease period (default 15 s); 0 lost, 0 duplicated effects |
| Integrity | 100% of Editions signed, hashed, and verified on read |
| Sovereignty | Fully self-hostable; no mandatory external SaaS; open formats at rest |
| Accessibility | WCAG 2.2 AA for the UI (Drishti Elements) |
| Supply chain | SBOM per release (CycloneDX), signed artifacts, reproducible builds |
| Internationalisation | English and French (Canada) at GA; Unicode throughout (e.g. Sūci, सूचि) |

### 7.3 Regulatory requirements: EU, US and Canada (banking)

<p align="center"><img src="images/12-regulatory-map.svg" alt="Regulatory readiness map" width="100%"></p>

> **Note:** this mapping is a product-design aid, not legal advice. Dates and status come from public sources as of December 2026. Items marked *(verify)* were not confirmed against the primary text and must be checked by compliance before they are quoted to customers.

#### European Union

| Regulation | Obligation (summary) | Sūci response |
|---|---|---|
| **DORA** (applies since Jan 2025) | ICT risk management, incident reporting, resilience testing, register of information for ICT third parties | F-OPS-01/02 resilience and audit; rebuild from lake; vendor evidence pack; exit by design (open formats) |
| **EU AI Act** | Art. 12/19 record-keeping and log retention (high-risk dates deferred by the Digital Omnibus, obligation unchanged); Art. 50 transparency from Aug 2026 | Answer Receipts (F-TRU-02); Library Exam and model cards (F-AI-04); C2PA marking (F-TRU-06) |
| **GDPR** | Erasure, data subject access (DSAR), storage limitation, transfer rules | Crypto-shredding (F-PRIV-01); DSAR search (F-PRIV-02); Inter-Library Loan residency (F-FED-01) |
| **BCBS 239 + ECB RDARR Guide** (May 2024) | Attribute-level data lineage from capture to report | PROV-O lineage per Edition; facts as data (F-KNW-02); Time Machine |
| **EBA/GL/2026/09** (Sept 2026) | Non-ICT third-party risk; replaces the 2019 outsourcing guidelines; registers; subcontractor visibility | Self-hosted option; SBOM; documented sub-processors; exit plan |
| **eIDAS 2** | Qualified electronic seals and time-stamps | F-TRU-06 qualified time-stamps; ML-DSA + classical signatures |
| **MAR** | Inside-information controls | Information barriers (F-SEC-04) |
| **MiFID II** record-keeping *(verify)* | Record retention for investment services | Retention schedules (F-RM-01); WORM mode |

#### United States

| Regulation | Obligation (summary) | Sūci response |
|---|---|---|
| **SEC Rule 17a-4** (2022 amendments) | Records kept in WORM **or** in a system with an audit trail that can recreate any modified or deleted original | Immutable Editions + Object Lock (F-LAKE-03); supersession chain recreates every original |
| **FINRA Rule 4511** *(verify)* | Books and records retention | Retention schedules, WORM |
| **SR 11-7 / OCC 2011-12** model risk (any 2026 update *(verify)*) | Model inventory, validation, monitoring | Library Exam + model cards (F-AI-04) |
| **NYDFS 23 NYCRR 500** *(verify details)* | Access privilege reviews, MFA, asset inventory, audit trail | Recertification (F-SEC-10); MFA via Entra ID; immutable logs |
| **GLBA; Reg S-P** *(verify amendments)* | Customer information safeguards, incident response | Encryption, labels, incident events |
| **SOX §802** | Retention of audit records | Retention + WORM |
| **BSA/AML** *(verify periods)* | Record retention | Retention schedules |
| **FRCP e-discovery** | Legal hold and production | F-RM-02 legal hold; export with manifests |
| Interagency third-party risk guidance (2023) | Due diligence, monitoring | Vendor evidence pack |

#### Canada

| Regulation | Obligation (summary) | Sūci response |
|---|---|---|
| **OSFI Guideline E-23**, Model Risk Management, **effective 1 May 2027** | Principles-based model risk management for all models including AI/ML and third-party models, proportional to risk | Library Exam + model cards (F-AI-04) **ready before the pilot bank goes live**; receipts for traceability |
| **OSFI B-13** Technology and Cyber Risk | Technology and cyber governance, security, resilience | Security model (§8.9); SIEM; recertification |
| **OSFI E-21** Operational Risk and Resilience *(verify phase dates)* | Operational resilience, critical operations, testing | Multi-region, DR drills, rebuild from lake |
| **OSFI B-10** Third-Party Risk | Third-party risk across the lifecycle, exit plans | Self-hosting, open formats, vendor evidence pack |
| **PIPEDA**; **Bill C-36** (tabled June 2026, would replace PIPEDA); **Quebec Law 25** | Privacy, consent, transfers, erasure, privacy impact assessments | Crypto-shredding; residency via Inter-Library Loan; DSAR search |
| **FINTRAC** record keeping *(verify)* | AML record retention (generally 5 years) | Retention schedules |
| **Bill C-8** (Critical Cyber Systems Protection; Royal Assent June 2026) | Cyber programme, incident reporting, record-keeping for designated operators | Immutable audit, incident events, evidence export |

#### Regulatory Readiness Packs

For each regulation above, Sūci ships a **pack**: a versioned bundle of ontology terms, SHACL shapes, retention rules, Rachana dashboards and evidence queries. Packs are stored as Volumes with Editions, so the *pack* itself has an as-of history. Examples: `pack-sec-17a4`, `pack-dora`, `pack-osfi-e23`, `pack-gdpr`, `pack-quebec-law25`.

---

## 8. Design and architecture

### 8.1 Reference architecture

<p align="center"><img src="images/05-architecture.svg" alt="Reference architecture" width="100%"></p>

| Layer | Components | Technology |
|---|---|---|
| Experience | `suci-ui` (BFF), external MCP clients, enterprise integration | Python FastAPI + Drishti Rachana + Drishti Elements; OpenAPI; Kafka; CMIS |
| Core | Directory & Library Card, Receiving Dock, Classification Engine, Hybrid Query Router, Shelves & Reading Rooms, Trust Services, Records & Workflow, MCP Server | **Java 25** (virtual threads, structured concurrency, scoped values) |
| Intelligence | `suci-ml` workers, Tier 3 LLM gateway, Library Exam | Python (stateless, gRPC) or ONNX Runtime in Java; LLM self-hosted or approved cloud |
| Data & trust | Card Catalog, RDF store, lakehouse, keys | PostgreSQL 17+ (ltree, pgvector, BM25 extension), which also holds the knowledge graphs by default; other graph stores (Neptune, SPARQL stores) by configuration through the Graph SPI; **suci-lake** (Sūci's own lake library: Delta/Iceberg); KMS/HSM |

### 8.2 Technology decisions

**Backend: Java 25.** Agreed. Directory, ACLs, lakehouse, ingestion, query routing, Tier 1 extraction, workflow, records, trust services and the REST API all fit Java 25 well: virtual threads, structured concurrency and strong typing. JDK 24+ also ships **ML-DSA (FIPS 204, JEP 497)** and **ML-KEM (JEP 496)**, which we use for post-quantum signatures.

Three positions differ from v2.0:

1. **MCP server in Java, not Python.** The MCP surface is a security boundary. Running it in the same process as the ACL engine avoids a second implementation of scope checks. It uses the official MCP Java SDK.
2. **Python only as stateless ML workers.** GLiNER, ColPali, embeddings and re-rankers run as gRPC workers with **no storage or ACL access**. Where possible, Tier 2 runs in **ONNX Runtime for Java**, so the deterministic path has no Python.
3. **Sūci has its own lake library, `suci-lake`, seeded from Drishti Lake's code.** To save time, the code of `drishti-lake` is copied into Sūci once and renamed (packages, coordinates, configuration keys). It provides one Java API over Delta, Iceberg and plain files, with retention, undo, data contracts and a parity test kit (TCK). From then on `suci-lake` is owned and evolved by Sūci, with **no runtime or build dependency on Drishti Lake**. Sūci-specific features (per-Edition encryption keys, signing, Object Lock, receipt log) are added in `suci-lake` itself. *(Decision D1, decided.)*

**UI: Python FastAPI + Drishti Rachana + Drishti Elements.** This replaces v2.0's Bootstrap/jQuery/Cytoscape/D3:

- FastAPI is a **back-end-for-frontend only**. It handles OIDC sessions, serves Rachana screens, and proxies the Rachana Data Protocol to the Java API. **No business logic or ACL decisions live in Python.**
- Every screen is a **Rachana Sutra** (YAML), compiled to a ViewModel and painted by **Drishti Elements**. Look and feel come from the Drishti tokens (`drishti_tokens.css`); Sūci adds its logo and amber accent.

**Graph: PostgreSQL by default, any store by configuration (ADR-020).** The graph is RDF quads in the `suci` schema, so there is one database, one transaction and one backup, and clustering comes free. `suci.yaml` can switch to Neptune or another SPARQL store through the Graph SPI (§8.6).

### 8.3 Module layout

```
suci/
├── suci-core/            Java 25 · DN parser, ltree, Library Card, bitemporal ACLs, walls
├── suci-lake/            Java 25 · Sūci's own lake library, seeded from Drishti Lake code (Delta ⇄ Iceberg), keys, Object Lock, signing
├── suci-graph-spi/       Java 25 · Graph SPI: RDF model, query algebra, provider contract, scope rewriter
├── suci-persistence/     Java 25 · all PostgreSQL code: pool (schema suci), the schema file, stores, PostgreSQL graph provider
├── suci-graph-neptune/   Java 25 · Neptune provider (R2); other SPARQL-store providers alike
├── suci-ontology/        Java 25 · ontology inheritance, SHACL gate, ontology Editions
├── suci-dock/            Java 25 · ingestion saga, outbox, Tier 1 extraction
├── suci-query/           Java 25 · hybrid router, RRF, claim grounding
├── suci-trust/           Java 25 · receipts, Merkle log, time-stamps, C2PA, Time Machine
├── suci-records/         Java 25 · retention, legal hold, disposition, workflow, attestation
├── suci-shelves/         Java 25 · Shelves, Reading Rooms, Study Tables, Exam Room
├── suci-mcp/             Java 25 · MCP server (official Java SDK)
├── suci-server/          Java 25 · REST (OpenAPI 3.1), events, wiring
├── suci-ml/              Python 3.13 (uv) · GLiNER, embeddings, ColPali, re-ranker (gRPC, stateless)
├── suci-ui/              Python FastAPI BFF · Rachana Sutras · Drishti Elements
│   ├── sutras/           stacks, shelves, reading-room, dock, diff, hold-shelf, exam-room, ...
│   └── app/              OIDC, Rachana Data Protocol proxy
├── suci-packs/           Regulatory Readiness Packs (LinkML, SHACL, rules, Sutras)
├── suci-eval/            Library Exam harness, leakage suite
├── config/suci.yaml
└── deploy/               docker-compose, Helm charts
```

### 8.4 Data model (PostgreSQL Card Catalog)

The schema is **one full file**, `suci-server/db/suci-schema.sql`, which builds the database from empty. **There are no migrations** (ADR-019). Every object, the `ltree` and `vector` extensions included, lives in the PostgreSQL schema **`suci`**. **Sūci never uses the `public` schema**, and connections set `search_path=suci`. Below is its core. The changes below correct v2.0's mutable `is_current` and ACL rows, the fixed embedding size, and its use of the name "BM25" for PostgreSQL's built-in text ranking.

```sql
-- Directory (unchanged in spirit)
CREATE TABLE library_nodes (
  node_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  call_number  TEXT UNIQUE NOT NULL,
  ltree_path   ltree NOT NULL,
  node_type    TEXT NOT NULL CHECK (node_type IN ('LIBRARY','WING','STACK','VOLUME')),
  display_name TEXT NOT NULL,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now());

-- ACLs become an append-only bitemporal history (Time Machine)
CREATE TABLE library_acl_history (
  acl_event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  node_id      UUID NOT NULL REFERENCES library_nodes(node_id),
  principal_id TEXT NOT NULL,                   -- user, group or agent
  permission   TEXT NOT NULL CHECK (permission IN ('READ','WRITE','CURATE','ADMIN')),
  effect       TEXT NOT NULL CHECK (effect IN ('ALLOW','DENY')),
  purpose      TEXT,                            -- optional purpose binding
  valid_from   TIMESTAMPTZ NOT NULL, valid_to TIMESTAMPTZ,      -- when the grant applies
  tx_from      TIMESTAMPTZ NOT NULL DEFAULT now(), tx_to TIMESTAMPTZ,  -- when Sūci recorded it
  granted_by   TEXT NOT NULL, reason TEXT);

-- Editions: immutable rows; "current" is derived, never updated in place
CREATE TABLE catalog_cards (
  card_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  volume_node_id     UUID NOT NULL REFERENCES library_nodes(node_id),
  version_num        INT  NOT NULL,
  edition_dn         TEXT UNIQUE NOT NULL,
  valid_from         TIMESTAMPTZ, valid_to TIMESTAMPTZ,   -- effective dates from the document
  committed_at       TIMESTAMPTZ NOT NULL DEFAULT now(),  -- transaction time
  sha256             TEXT NOT NULL,
  signature          BYTEA NOT NULL,                      -- ML-DSA + classical
  key_id             TEXT NOT NULL,                       -- envelope key (crypto-shredding)
  lake_format        TEXT NOT NULL CHECK (lake_format IN ('delta','iceberg')),
  lake_snapshot_ref  TEXT NOT NULL,
  classification     TEXT NOT NULL DEFAULT 'INTERNAL',
  collected_meta     JSONB NOT NULL DEFAULT '{}',
  extracted_meta     JSONB NOT NULL DEFAULT '{}',
  edition_graph_uri  TEXT NOT NULL,
  domain_kg_uris     TEXT[] NOT NULL DEFAULT '{}',
  UNIQUE (volume_node_id, version_num));

-- Lifecycle as events: supersession, quarantine, release, shred
CREATE TABLE edition_events (
  event_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  card_id    UUID NOT NULL REFERENCES catalog_cards(card_id),
  kind       TEXT NOT NULL CHECK (kind IN ('PUBLISHED','SUPERSEDED','QUARANTINED','RELEASED','HELD','UNHELD','SHREDDED')),
  at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  actor      TEXT NOT NULL, detail JSONB);
-- current_editions: a materialised view, rebuilt from edition_events (no in-place updates)

-- Chunks: several embedding models side by side
CREATE TABLE catalog_chunks (
  chunk_id      TEXT PRIMARY KEY,
  card_id       UUID NOT NULL REFERENCES catalog_cards(card_id),
  ltree_path    ltree NOT NULL,            -- denormalised for ACL pushdown
  edition_graph TEXT NOT NULL,
  heading       TEXT, content TEXT NOT NULL);
CREATE TABLE chunk_vectors (
  chunk_id  TEXT REFERENCES catalog_chunks(chunk_id),
  model_id  TEXT NOT NULL,                 -- e.g. emb-v4; per model card
  embedding vector NOT NULL,               -- dimension fixed per model via partial index
  PRIMARY KEY (chunk_id, model_id));
-- Lexical: a real BM25 index (e.g. ParadeDB pg_search) over catalog_chunks(heading, content)

-- Facts as data
CREATE TABLE facts (
  fact_id UUID PRIMARY KEY, card_id UUID NOT NULL REFERENCES catalog_cards(card_id),
  subject_uri TEXT, predicate TEXT NOT NULL, op TEXT, value NUMERIC, unit TEXT, currency TEXT,
  scope JSONB, span_ref TEXT NOT NULL);

-- Answer receipts (the log itself is append-only; Merkle leaves anchored in the lake)
CREATE TABLE answer_receipts (
  receipt_id TEXT PRIMARY KEY, asked_at TIMESTAMPTZ NOT NULL, as_of TIMESTAMPTZ NOT NULL,
  principal TEXT NOT NULL, agent TEXT, scope_hash TEXT NOT NULL,
  evidence JSONB NOT NULL, claims JSONB NOT NULL, models JSONB NOT NULL,
  prompt_hash TEXT NOT NULL, signature BYTEA NOT NULL, merkle_leaf BIGINT NOT NULL);
```

Shelves, shelf members and ontology bindings stay as in v2.0. Each also gains `valid_from/to` and `tx_from/to` columns, so they work with the Time Machine.

### 8.5 Lakehouse layer

- One Edition table per Library (`suci_editions`): `edition_dn`, `ltree_path`, `doc_id`, `version_num`, `content_md`, `payload_inline` / `blob_uri`, `sha256`, `signature`, `key_id`, `effective_ontologies`, `metadata_json`, `edition_graph_uri`, `committed_at`. *`is_current` is removed.*
- **Encrypted at rest with per-Edition envelope keys.** Destroying a key makes that Edition unreadable for good (crypto-shredding).
- **Edition keys are managed in PostgreSQL** (`key_rings`, `edition_keys`, `encryption_policies`). Each data key is stored only wrapped by its ring's master key, which stays in the bank's KMS or HSM, so a copy of the database alone opens nothing. A node's policy is REQUIRED, OPTIONAL or NONE, inherited down the tree (default REQUIRED); loosening needs approval, and personal data is always encrypted. Each Edition records `protection` (ENVELOPE or NONE) when published. Shredding wipes the wrapped key, is refused under legal hold, and is recorded on every Edition it affects.
- **Visibility windows.** An Edition, and a document, may carry an optional effective time and expiry. Readers see the newest Edition already in effect; an expired one is hidden, never deleted, and does not bring back the one it replaced. Curators, auditors, the Time Machine and Exam Rooms still see everything.
- Additional tables: `suci_facts`, `suci_doc_tables` (extracted tables), `suci_receipt_log` (Merkle leaves), `suci_edition_graphs` (N-Quads per Edition, used for graph rebuild).
- **Object Lock** (compliance mode) per Wing where WORM is required. Otherwise the audit-trail mode (SEC 17a-4 alternative).
- Format choice (Delta / Iceberg), partitioning and clustering are configured in `suci.yaml`, as in v2.0 Listing 2, through `suci-lake`.

### 8.6 Knowledge graphs

<p align="center"><img src="images/08-graph-tiers.svg" alt="Graph tiers" width="100%"></p>

- **Tier A, Edition graphs** (`urn:dn:…`): exact triples + PROV-O per Edition. Never changed.
- **Tier B, Domain KGs** (`urn:kg:…`): `fibo-counterparty`, `regulatory-controls`, `obligations`, `policy-lineage`, `facts`. They receive validated slices from many Editions.
- **Tier C, Shelf subgraphs** (`urn:focus:…`): the union of the member nodes' graphs (any number of nodes, from anywhere in the Directory), virtual, or materialised for large Shelves. A Shelf may also carry an **ontology lens** (F-SHELF-02), and every query on it is scoped by the reader's Library Card and `as_of`.
- **Graph IRIs:** an Edition graph is `urn:dn:` + the Call Number, percent-encoded (a space is `%20`, as RFC 3987 requires) + `@N`, e.g. `urn:dn:cn=Basel%20III,ou=Credit%20Risk,o=Bank@3`.
- **Per-hop ACL rewriting:** the SPARQL rewriter adds the caller's permitted named graphs to *every* triple pattern and property path step, not only to the first one.
- **Ontology Editions:** `owl:versionIRI` per ontology Edition. Bindings point to an Edition, so the as-of schema is exact.

#### Where the graph is stored, and how to switch (ADR-020)

**Release 1 uses PostgreSQL**, sized for up to **10 million vertices** per Library. That is well inside PostgreSQL's comfortable range.
Every other store is a **plugin**:

- A plugin is a folder of jars (the provider and its driver libraries) in `graph.plugins-dir`. It is chosen by `graph.provider` in
  `suci.yaml`, and the server is not rebuilt to add one.
- Each plugin runs in its own class loader, so a Neo4j or Neptune driver never meets Sūci's libraries or another plugin's.
- A plugin receives Sūci's query plan, not SPARQL text, so it is not limited to RDF stores:
  - PostgreSQL compiles the plan to SQL;
  - Neptune and other SPARQL stores receive SPARQL;
  - a **Neo4j** plugin compiles it to **Cypher**. RDF resources become nodes and statements become relationships, with the named graph
    as a relationship property, and every relationship step is restricted to the scope.


The graph is **RDF** wherever it is stored, so OWL ontologies, SHACL shapes and PROV-O provenance mean the same in every store. By
default it lives in **PostgreSQL**, in the `suci` schema. It needs no extension; `ltree` holds Call Numbers, not edges.

| Table | Holds | Scale design |
|---|---|---|
| `rdf_terms` | every IRI, literal, blank node and quoted triple, once | looked up by a 128-bit hash, whatever the length |
| `rdf_graphs` | every named graph (Edition, domain, Shelf) with its Directory path | access and the Time Machine are decided per graph |
| `rdf_quads` | statements as four 64-bit ids, with transaction time for domain graphs | about 70 bytes a row; SPO, POS and OSP covering indexes; 16 hash partitions by graph |
| `graph_outbox`, `graph_positions` | every change in order; how far each store has applied them | feeds a non-PostgreSQL store; read-your-writes by position |

The abstraction lives in `suci-graph-spi`:

- **`Term`, `Quad`:** the RDF model. Every statement is in a named graph.
- **`QueryPlan`:** Sūci's SPARQL 1.1 algebra. SPARQL text is parsed once, centrally (Apache Jena ARQ), into this form.
- **The scope rewriter:** restricts every pattern and every property-path step to the caller's `GraphScope`. The scope is the graphs the
  Library Card permits **and** that are visible at `asOf`, both decided in the catalog. Only then does a provider see the plan:
  - PostgreSQL compiles it to SQL;
  - Neptune and other SPARQL stores receive it serialised back to SPARQL.
  
  So **access control and the Time Machine never depend on the store**. As a second check, providers also enforce the scope themselves
  and refuse an unscoped pattern.
- **`GraphProvider`, `GraphStore`, `GraphReader`, `GraphWriter`:** chosen by `graph.provider` in `suci.yaml`, with the provider's own
  `options` checked against its declared settings.
  - Writes are idempotent (`changeId`) and fenced (the graph-writer lease token).
  - `GraphCapabilities` says what a store can do: same transaction as the catalog, history, property paths, RDF-star, maximum scope size,
    functions. Sūci refuses a plan a store cannot run before it is sent.
- **Switching store:** build the new store, then rebuild it from Sūci Lake (every Edition graph is kept there) and the domain-graph history.
  Check it with the conformance kit, set `graph.provider`, and restart the nodes one by one.
- **Graph conformance kit:** the same cases must give the same answers on every provider, as with Sūci Lake's parity kit. The leakage
  suite runs on every provider too. A provider is supported only when both pass.

**Billions of statements.** PostgreSQL holds and indexes billions of rows well, and every Sūci query is cut down by its scope. It is weaker
than a dedicated engine at unbounded property paths and very large analytic joins. Sūci's answers, in order:
1. The scope and covering indexes keep most queries to a few index ranges.
2. Read replicas serve reads.
3. Citus, a PostgreSQL extension, shards `rdf_quads`.
4. Materialised Shelf graphs serve the heaviest workloads.
5. A Library that outgrows all of these switches to Neptune or QLever by configuration.

Benchmarks: 10 million vertices (the Release 1 target) in S9–S10, then 1 billion and 5 billion statements (FIBO-shaped data) before the
scale release (R5). **No scale claim is made before they pass.**

### 8.7 Ingestion: the Receiving Dock saga

<p align="center"><img src="images/06-ingestion-saga.svg" alt="Ingestion saga" width="100%"></p>

<p align="center"><img src="images/16-extraction-waterfall.svg" alt="Extraction waterfall" width="100%"></p>

- Each step is **idempotent**, keyed by `(edition_dn, step)` and recorded in an outbox.
- After a crash, the saga resumes from the last completed step.
- The **lake commit (step 3) is the point of truth**. Steps 6–7 write projections that can always be rebuilt.

### 8.8 Query: ACL-enforced hybrid GraphRAG

<p align="center"><img src="images/07-query-pipeline.svg" alt="Query pipeline" width="100%"></p>

1. **Scope:** compute the ltree prefixes and named graphs the caller may read: ALLOW − DENY, walls, purpose, `as_of`. For an agent acting on behalf of a person: the intersection of the two scopes.
2. **Expand:** ontology expansion and multi-hop traversal, with the ACL check at every hop. Superseded Editions are excluded unless `as_of` says otherwise.
3. **Retrieve:** BM25, vector and (for visual pages) late-interaction retrieval, all inside the scope.
4. **Fuse:** Reciprocal Rank Fusion, `1/(60 + rank)`.
5. **Ground:** split the answer into claims, check entailment against spans, check numbers against facts.
6. **Receipt:** sign the answer, append it to the Merkle log, and return the answer with its citations, reasoning path and receipt id.

### 8.9 Security architecture

See §6.4 for the rings. Key mechanisms:

- **Identity:** Entra ID / OIDC, MFA; service principals and agents get their own Library Cards.
- **Keys:** KMS/HSM; envelope encryption per Edition; signing keys for ML-DSA + classical; key rotation that keeps old signatures verifiable.
- **Separation of duties:** platform admins administer, Curators curate, and nobody reads restricted content without a grant. Break-glass is logged and reviewed.
- **Logs:** all audit events are kept unsampled, signed and exported in OCSF format to the SIEM.
- **Testing:** an adversarial leakage suite (pivot attacks, graph probing, injection, cross-wall queries) runs on every build. Penetration testing runs before each release.

### 8.10 Trust services

- **Signing:** each Edition, receipt and destruction certificate is signed with **ML-DSA-65 + Ed25519** (hybrid), and time-stamped (RFC 3161; eIDAS qualified in the EU).
- **Merkle log:** append-only, with a signed tree head every N minutes. It can be published to a customer-chosen witness.
- **C2PA:** Content Credentials on exported Editions and AI-generated text and images.

### 8.11 AI governance

- **Model registry:** every model (embedding, NER, ColPali, re-ranker, LLM) has a card with purpose, data, limits, owner, validation results and monitoring.
- **Library Exam:** release gate (§6.1).
- **Prompts** are versioned artifacts with hashes recorded in receipts.
- **Tier 3 LLM:** optional, budgeted, schema-constrained. It can be disabled per Wing (e.g. for MNPI areas).

### 8.12 User experience (Rachana + Drishti Elements)

<p align="center"><img src="images/15-reading-room.svg" alt="Reading Room screen" width="100%"></p>

| Screen (Sutra) | Purpose | Main Elements libraries |
|---|---|---|
| `stacks` | DN tree with Edition timelines, ACL badges, ontology pills, Time Machine scrubber; **create nodes, upload documents to a node** | `drishti-tree-*`, `drishti-tree-grid`, `drishti-inputs-dates` |
| `ontology-bindings` | **Associate ontologies with a node**: pick an ontology Edition, see what is inherited, preview the impact, submit for approval | `drishti-tree-grid`, `drishti-inputs-forms`, `drishti-inputs-approval` |
| `graph-explorer` | **Query the graph**: SPARQL editor with examples, results grid, resource view and neighbourhood canvas, as of any date | `drishti-graph-core`, `drishti-grid-view`, `drishti-inputs-*` |
| `shelves` | Bookshop gallery of Shelves with counts and Staff Picks | `drishti-views-board`, `drishti-views-kinds` |
| `reading-room` | Shelf list, subgraph canvas, Reference Librarian | `drishti-graph-core`, `drishti-views-threads`, `drishti-grid-view` |
| `dock` | Live ingestion progress | `drishti-grid-live`, `drishti-events-*` |
| `diff` | Text, triple and numeric diff of two Editions | `drishti-views-dense`, `drishti-grid-view` |
| `hold-shelf` | Quarantine review and approvals | `drishti-inputs-approval`, `drishti-inputs-forms` |
| `obligations` | Regulation → policy → control coverage heatmap | `drishti-chart-*`, `drishti-grid-*` pivot |
| `exam-room` | Examiner workspace with evidence export | `drishti-views-shell`, `drishti-grid-view` |
| `library-exam` | AI quality dashboard and model cards | `drishti-chart-*` |
| `admin-people` | Users, groups, agents; SCIM status; joiners, movers and leavers | `drishti-grid-*`, `drishti-inputs-forms` |
| `admin-roles` | Roles, permissions, scoped assignments, separation-of-duties rules | `drishti-tree-grid`, `drishti-inputs-*` |
| `access-explorer` | Who can see what, and why, as of any date | `drishti-tree-*`, `drishti-graph-core`, `drishti-inputs-dates` |
| `approvals` | Maker-checker queue for administrative changes, with diffs | `drishti-inputs-approval`, `drishti-views-dense` |
| `audit` | Audit log search and export | `drishti-grid-live`, `drishti-inputs-*` |
| `operations` | Cluster nodes, leases, work queue, graph store, lake, jobs, alerts | `drishti-grid-live`, `drishti-chart-*` |
| `governance` | Ontology Editions, packs, retention, holds, keys, LLM budgets | `drishti-tree-grid`, `drishti-grid-*` |

### 8.13 APIs and agent surface

| Endpoint | Purpose |
|---|---|
| `GET /api/v1/stacks/{call_number}?as_of=` | Browse nodes, inherited ACLs, ontologies |
| `POST /api/v1/stacks` · `PATCH /api/v1/stacks/{call_number}` | Create a Library, Wing, Stack or Volume; rename or move (maker-checker where policy says) |
| `POST /api/v1/ontologies` · `GET /api/v1/ontologies/{iri}/editions` | Publish an ontology (LinkML, OWL or SHACL) as a new ontology Edition; list its Editions |
| `GET/PUT/DELETE /api/v1/stacks/{call_number}/ontologies` | **Associate ontologies with a node** (pinned to an ontology Edition, inherited by the subtree); bitemporal, so the as-of schema is exact |
| `POST /api/v1/stacks/{call_number}/ontologies:preview` | Impact of a binding change before it is applied: which Editions would fail validation, which Shelves change |
| `POST /api/v1/acquisitions` | Upload + collected metadata; SSE job stream |
| `GET /api/v1/volumes/{doc_id}/editions/@{v}` | Edition payload + Catalog Card (signature verified) |
| `GET /api/v1/volumes/{doc_id}/compare?from=&to=` | Text, triple and numeric diff |
| `GET /api/v1/quarantine` | Hold Shelf |
| `POST /api/v1/catalog/search` | ACL-scoped hybrid search (`as_of`) |
| `POST /api/v1/graph/query` | **SPARQL 1.1 query** over the graphs the caller may see (`as_of`, row and time limits); the scope is added to every pattern and path step, on every graph store |
| `GET /api/v1/graph/resources/{iri}` | One resource with its statements and neighbours (ACL-scoped), for graph browsing |
| `GET/POST /api/v1/shelves` | Shelves and Study Tables |
| `GET /api/v1/reading-rooms/{slug}` | Members, Staff Picks, subgraph |
| `POST /api/v1/reading-rooms/{slug}/ask` | Reference Librarian answer + receipt |
| `GET /api/v1/receipts/{id}` · `POST /api/v1/receipts/{id}/replay` | Receipt and replay |
| `GET /api/v1/facts?query=` | Facts as data |
| `GET /api/v1/obligations/coverage` | Regulation-as-Code coverage |
| `POST /api/v1/exam-rooms` | Create an Exam Room |
| `POST /api/v1/holds` · `POST /api/v1/dispositions` | Legal hold, disposition |

**MCP tools:** `search_catalog`, `query_graph` (SPARQL, scoped), `ask_reading_room`, `get_edition`, `compare_editions`, `find_facts`, `trace_obligation`, `submit_acquisition` (governed), `attest` (governed).
**MCP resources:** `suci://shelves/{slug}`, `suci://editions/{dn}`.

### 8.14 Deployment

- **Topologies:** an active-active cluster of Sūci Server nodes in every region (§8.16), single region (pilot) → active/passive multi-region (GA) → federated Libraries per jurisdiction (post-GA, F-FED-01).
- **Packaging:** containers and Helm charts; `docker-compose` for development (PostgreSQL + pgvector, MinIO, Iceberg REST catalog, Kafka).
- **Environments:** self-hosted on-premises, customer cloud (AWS, Azure, GCP), with Canadian and EU regions supported for residency.

### 8.16 Clustering: active-active Sūci Server nodes

Any number of Sūci Server nodes run in parallel on **one shared storage**: PostgreSQL (the Card Catalog), the object store (Sūci Lake) and the
graph store. The nodes are **symmetric and stateless**: none is the leader by configuration and none keeps a user session. A UI instance
(itself stateless) sends any request to any node, through a load balancer or its own list of nodes. Every Edition is immutable, so most of the
data never needs coordinating. What does need it is coordinated **through PostgreSQL alone**, with no ZooKeeper, etcd or Redis to run.

```mermaid
flowchart LR
  U1[Sūci UI] & U2[Sūci UI] --> LB{{load balancer or node list}}
  A[MCP agents] --> LB
  LB --> N1[Sūci Server 1] & N2[Sūci Server 2] & N3[Sūci Server N]
  N1 & N2 & N3 --> PG[(PostgreSQL primary<br/>catalog · queue · leases · events)]
  N1 & N2 & N3 -.reads.-> RR[(read replicas)]
  N1 & N2 & N3 --> OS[(object store<br/>Sūci Lake Editions)]
  N1 & N2 & N3 --> G[(graph store<br/>via Graph SPI)]
  N1 & N2 & N3 --> ML[suci-ml workers]
```

| Concern | Mechanism |
|---|---|
| **Membership** | Each node registers in `cluster_members` (id, version, address, heartbeat every 5 s). A node with no heartbeat for 3 periods is declared dead and its leases expire. |
| **Shared work** | Ingestion saga steps, graph writes, re-indexing and Stale-Answer Recall are rows in a work queue, claimed with `SELECT … FOR UPDATE SKIP LOCKED`. Any node takes any step, and a dead node's steps return to the queue. Work is spread evenly and never done twice. |
| **Singleton jobs** | Retention and disposition sweeps, Merkle-log sealing, time-stamping and outbox relay partitions run under **leases** (`cluster_leases`) with a **fencing token**. A write carrying an older token is refused, so a paused node that wakes up cannot cause split-brain. |
| **Answer Receipts** | Any node signs a receipt and appends it with a sequence number from PostgreSQL. The Merkle-log lease holder seals batches (default every second) into the signed tree head and time-stamps it. There is one order and one log, whichever node answered. |
| **Lake commits** | Editions are new files, so writers do not collide. Table commits go through Sūci Lake's optimistic commit: Iceberg through its catalog (REST or JDBC on the same PostgreSQL), Delta through a PostgreSQL-backed commit coordinator. A conflict is retried, never lost. Writes are partitioned by Stack to keep conflicts rare. |
| **Graph store** | With the default PostgreSQL provider, the graph is in the catalog database: every node reads and writes it like any table, in the same transaction as the catalog. With another provider (Neptune, a SPARQL store), changes go to `graph_outbox` in the catalog transaction and the graph-writer lease holder applies them in order, with its fencing token; any node reads over HTTP. Libraries that need a writable cluster use a clustered RDF store through the same SPI (ADR-010; candidates to verify in R2). |
| **Caches** | Library Card scopes, ACLs and ontology Editions are cached per node and keyed by **epoch**. A change bumps the epoch in PostgreSQL and notifies every node (`LISTEN/NOTIFY`). A node that misses a notification still checks the epoch on read, so **a cache never grants access that was revoked**. |
| **Sessions** | No server-side session. OIDC access tokens are verified by every node. The UI's session is a signed, encrypted cookie, so any UI instance serves any user. |
| **Retries** | Every mutating REST and MCP call takes an **idempotency key**, stored with its result. When the UI retries on another node after a failure, the call takes effect once. |
| **Read your writes** | A write returns a **catalog position** (the PostgreSQL commit LSN). A node reading from a replica waits until the replica has reached that position, else it reads from the primary. |
| **Progress streams** | Dock progress (SSE) is stored as events in PostgreSQL. A client that reconnects to another node resumes from `Last-Event-ID`. |
| **Upgrades** | Rolling upgrades, one node at a time, while the schema is unchanged; two adjacent minor versions may serve together (`cluster_members.version`). **A schema change never alters a database in place** (ADR-019). A new database is built from the full schema file, filled by a rebuild from Sūci Lake (FR-29) or a copy, and the cluster is switched to it. A node drains before stopping: it is marked not ready, finishes its claimed steps, then releases its leases. |
| **Health** | `/health/live` and `/health/ready` (ready only when PostgreSQL, the lake and the graph store are reachable and `schema_info.version` is the one the node expects). The cluster view is in the operations UI and in OpenTelemetry. |

The **cluster test kit** runs from R1. Three nodes, a PostgreSQL instance and an object store are started in containers. The kit kills or
pauses a node during ingestion, sealing and queries, then checks for no lost or duplicated Edition, receipt or effect, no leak during an
epoch change, and one Merkle log. This is how the cluster targets in §7.2 are proven.


#### Gossip, auto-balancing and cluster-aware clients (ADR-022)

The cluster **heals and balances itself**. Members come and go at any time, and failures are expected, not exceptional.

| Mechanism | How it works | Why |
|---|---|---|
| **Gossip (SWIM)** | Each protocol period (about 500 ms), a member pings one peer, chosen round-robin from a shuffled list. Its view travels with the ping. With no answer, it asks 3 other peers to ping on its behalf; still no answer: **SUSPECT**; after the suspicion timeout: **DEAD**. A member that hears itself suspected **refutes** it by raising its incarnation number. A member that leaves says so (**LEFT**) and is never suspected | Failures are detected in seconds, on every member, without the database. One bad network link does not condemn a healthy server. Load per member stays constant however large the cluster |
| **Auto-balancing (weighted rendezvous hashing)** | Background work is split into partitions: ingestion, embedding, outbox relays, Shelf rule evaluation. Each partition is owned by the member with the highest weighted hash score; weight = capacity. Every member computes the same owners from its view, with no coordinator | A join moves only about 1/N of the partitions, all to the new member. A leave moves only the leaver's. A bigger server takes proportionally more. Suspect members keep their work until declared dead, so a slow link does not cause churn |
| **The database still decides** | Ownership from gossip is a *hint*. The owner then takes the partition's lease in PostgreSQL with a **fencing token**; a write with an old token is refused | A network partition can never produce two writers. Gossip makes the cluster fast; the database keeps it correct |
| **Cluster map for clients** | Every member serves `GET /api/v1/cluster`: epoch, members, address, zone, load, suspect, draining. It is pushed on the event stream, and every response carries `Suci-Cluster-Epoch` | The UI, MCP agents and SDKs discover new members and drop departed ones **automatically**, with no load balancer configuration |
| **Client failover** | The UI's back end (`suci-ui/app/cluster.py`) chooses by the **power of two choices** on reported load, preferring its own zone. A server that refuses connections, times out or answers 502/503/504 gets a growing back-off, and the request goes elsewhere. **Writes are retried with the same `Idempotency-Key`**, so a retry is never applied twice. Event streams resume with `Last-Event-ID` | Users do not notice a server dying. Load spreads without herding everyone onto the one idle server |
| **Affinity** | Optional: a key (e.g. a Reading Room session) is routed to its rendezvous owner, so the owner's caches stay warm. If that owner fails, the key moves to the next owner | Warm caches without sticky sessions |
| **Draining** | An operator or a rolling upgrade marks a member *draining*. It finishes its work, takes no new requests, hands its partitions over, then leaves | Zero-downtime upgrades and scale-in |

Both the server and the client compute the same rendezvous hash: 64-bit FNV-1a with a SplitMix64 finaliser. A Java test and a Python test pin
the same value, so the two can never disagree. The gossip is tested on a simulated network with message loss, crashes, partitions,
restarts, joins and leaves.

### 8.15 Architecture Decision Records

| ADR | Decision | Status |
|---|---|---|
| ADR-001 | Java 25 core; Python only for UI BFF and stateless ML | Accepted (v2.0, amended) |
| ADR-002 | RDF/SPARQL/SHACL as the graph model, not a property graph (Apache AGE) | Accepted; the store is chosen by ADR-020 |
| ADR-003 | Pluggable Delta / Iceberg | Accepted; implemented in `suci-lake` (ADR-008) |
| ADR-004 | Zero-LLM-first extraction waterfall | Accepted |
| ADR-005 | Virtual Shelves, no duplication | Accepted |
| ADR-006 | ACL pushdown before ranking | Accepted; extended to every graph hop (ADR-011) |
| ADR-007 | MCP server in Java (official SDK) | **Accepted** (owner decision, Dec 2026) |
| ADR-008 | Sūci's own lake library `suci-lake`, seeded by copying Drishti Lake code; no dependency on Drishti Lake | **Accepted** (owner decision, Dec 2026) |
| ADR-009 | UI = FastAPI BFF + Rachana Sutras + Drishti Elements | Accepted (owner directive) |
| ADR-010 | Graph SPI | Accepted; the default and the switch are ADR-020 |
| ADR-011 | Per-hop ACL SPARQL rewriting | Proposed |
| ADR-012 | Bitemporal model for ACLs, bindings and Shelves | Proposed |
| ADR-013 | Crypto-shredding for erasure on immutable storage; edition keys managed in PostgreSQL (wrapped data keys, key rings referencing the KMS/HSM master key, encryption policy per node) | Accepted |
| ADR-014 | Hybrid post-quantum signatures (ML-DSA + Ed25519) | Proposed |
| ADR-015 | Lake as the single source of truth; catalog and graphs are rebuildable projections | Proposed |
| ADR-016 | Real BM25 (extension) instead of `tsvector` ranking | Proposed |
| ADR-018 | Active-active symmetric cluster; coordination only through PostgreSQL (queue with SKIP LOCKED, leases with fencing tokens, epochs with LISTEN/NOTIFY); the graph in PostgreSQL, or another store fed in order from the graph outbox (§8.16) | Accepted (owner directive) |
| ADR-019 | **One full schema file, no migrations, everything in the schema `suci` (never `public`):** `db/suci-schema.sql` builds the whole database from empty; a schema change is a new database built from the file, then filled from the lake or by copy | Accepted (owner directive) |
| ADR-020 | **The graph in PostgreSQL by default (Release 1, up to 10M vertices)** (dictionary-encoded RDF quads in schema `suci`, no extra extension); **switchable by configuration** (`graph.provider` in `suci.yaml`) to **plugins** (their own jars and class loaders, in `graph.plugins-dir`): Neo4j, Neptune, SPARQL stores; access and as-of are decided by Sūci, never by the store (§8.6) Analysis, and why not Apache AGE: [graph store analysis](Suci_Graph_Store_Analysis.md). | Accepted (owner directive) |
| ADR-021 | **No CI/CD automation:** builds, tests, the leakage suite, the SBOM and the licence scan run from the command line with Maven (`mvnw clean install`, `suci-platform/build_all.py`); effort goes to features | Accepted (owner directive) |
| ADR-022 | **Gossip and auto-balancing:** SWIM-style gossip among servers for failure detection and load; weighted rendezvous hashing for partition ownership; a cluster map with epochs for clients, which fail over on their own. The database (leases with fencing tokens) stays the arbiter of anything that must be unique | **Accepted** |
| ADR-017 | Every Java project builds with **Maven** (through the Maven wrapper `mvnw`, pinned Maven 3.9.12); no Gradle, Ant or Bazel | Accepted (owner directive) |

---

## 9. Delivery roadmap

<p align="center"><img src="images/14-roadmap.svg" alt="Roadmap" width="100%"></p>

### 9.1 Releases

The sprint-by-sprint breakdown is in the [Sūci sprint plan](Suci_Sprint_Plan.md).

| Release | Scope | Exit criteria |
|---|---|---|
| **R1 Alpha: Foundation** | Directory, bitemporal ACLs, Editions with signatures and keys, `suci-lake` (seeded from Drishti Lake code; Delta), Object Lock, Receiving Dock saga + Tier 1, Java MCP skeleton, Rachana Stacks and Dock screens | 1M Editions ingested; replay of ACL as-of; leakage suite v1 green |
| **R2 Beta: Semantics** | LinkML/SHACL, Hold Shelf, ontology Editions, Tier 2/3, multi-graph routing, per-hop ACLs, facts as data, hybrid search with BM25, Iceberg parity, events | Bit-identical re-run; p95 < 200 ms at 10M chunks; leakage 0 |
| **R3 Pilot: Knowledge experience** | Shelves, Reading Rooms, Time Machine UI, Semantic Diff, Impact Ripple, retention, legal hold, disposition, workflow, attestation, walls, recertification, crypto-shredding workflow | Pilot bank live on one Wing (e.g. Market Risk policies) |
| **R4 GA: Enterprise AI and regulation** | Reference Librarian GA, Answer Receipts, claim grounding, Contradiction Radar, Library Exam + model cards, Regulation-as-Code, Exam Room, Readiness Packs (SEC 17a-4, DORA, OSFI E-23, GDPR), migration bridge (shadow mode), multi-region | All GA KPIs met; external penetration test passed; model cards approved by the pilot bank's model-risk function |
| **R5: Scale and federation** | Inter-Library Loan, lazy migration at scale, ColPali visual retrieval, CMIS, C2PA, records certifications (e.g. DoD 5015.2 / MoReq) | Two jurisdictions federated in production |

> **OSFI E-23 note:** E-23 is in force from 1 May 2027. A Canadian pilot in R3 will be subject to it. Model cards and the Library Exam harness must therefore exist **from R3**, in basic form, even though the dashboard ships in R4.

### 9.2 Team (indicative)

| Stream | People |
|---|---|
| Core engine (Java 25) | 5–6 |
| Knowledge and AI (ontology, extraction, retrieval, evaluation) | 4 |
| Trust and security | 2–3 |
| UI (Rachana Sutras, FastAPI BFF) | 2–3 |
| Records, workflow and regulatory packs | 2 |
| Platform / SRE | 2 |
| Product, design, compliance SME | 2–3 |

### 9.3 Quality gates per release

- Unit, integration and parity tests (the `suci-lake` TCK, inherited from Drishti Lake, for Delta and Iceberg).
- **Leakage suite:** 0 disclosures.
- **Library Exam:** no regression in grounding rate, citation precision or stale-edition rate.
- Performance benchmark against the NFR targets.
- SBOM, dependency licence scan and signed artifacts.
- Architecture review of new ADRs; security review.

### 9.4 Success KPIs

| Category | Target |
|---|---|
| Security | 0 unauthorized disclosures in adversarial testing |
| Grounding | ≥ 98% of claims grounded on the Library Exam |
| Freshness | 0% stale-Edition citations |
| Replay | 100% of receipts reproduce their evidence set |
| Retrieval quality | > 30% better than vector-only RAG on multi-hop policy questions |
| Throughput | ≥ 10k pages/s/node for Tier 1 |
| Governance | 100% of Editions signed and validated; 100% quarterly recertification coverage |
| Contradictions | median time to resolution < 10 business days |
| Migration | 100% hash + ACL reconciliation before legacy decommission |
| Adoption (pilot) | ≥ 70% of policy questions in the pilot Wing answered in a Reading Room by week 12 |

---

## 10. Risks, assumptions and open decisions

### 10.1 Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Graph scale at billions of statements in PostgreSQL | Deep property paths and large analytic joins are slower than in a dedicated engine | Dictionary encoding, covering indexes, hash partitions; the scope cuts every query to the permitted graphs; read replicas; Citus to shard PostgreSQL; Shelf graphs; and the switch to Neptune or QLever by configuration. **Release 1 targets 10M vertices; 1B and 5B statements are benchmarked before R5 and before any claim** |
| Bitemporal model complexity | Slower delivery, subtle bugs | Build in R1 when cheap; property-based tests for as-of queries |
| LLM non-determinism weakens replay | Receipts replay evidence but not identical wording | Pinned models, greedy decoding where possible; replay guarantees **evidence**, records the original text |
| Regulatory interpretation errors | Mis-selling, compliance risk | Compliance review of every pack; *(verify)* items resolved before GA |
| Incumbents add similar features | Weaker differentiation | Speed on the three lead features; patents where suitable; deep bank references |
| ColPali cost | Infrastructure spend | Only for pages classified as visual-heavy |
| Python/Java boundary | Duplicate logic, security gaps | BFF holds no logic; ML workers have no storage or ACL access |
| Proprietary licence vs. open-source dependencies | Compliance of the distribution | Licence scan in every Maven build; keep dependencies to permissive licences (Apache-2.0, MIT, BSD, PostgreSQL) |

### 10.2 Assumptions

- First customers are banks in Canada, the EU or the US with Entra ID.
- Customers accept self-hosting or their own cloud tenancy.
- Drishti Elements and Drishti Rachana continue as the UI platform.
- The Drishti Lake code copied into `suci-lake` targets Java 21; it is built and run on Java 25 in Sūci.

### 10.3 Decisions

| # | Decision | Recommendation |
|---|---|---|
| D1 | Lakehouse library | **Decided:** Sūci's own `suci-lake`, seeded by copying Drishti Lake code (ADR-008) |
| D2 | MCP server language | **Decided:** Java (ADR-007) |
| D3 | Bitemporal + crypto-shredding groundwork in R1? | **Yes**: much cheaper now than later |
| D4 | Lead story: which three signature features? | **Time Machine, Answer Receipts, Regulation-as-Code / Exam Room** |
| D5 | Slogan | **"Every answer has a Call Number."** (short form: *"Find it. Prove it."*) |
| D6 | Logo | **Decided:** proposal F, *Books in a DAG* (see [`brand/proposals`](../brand/proposals/README.md)) |
| D7 | First pilot Wing | Market Risk policies (FRTB) or Counterparty Credit policies |

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **ACL** | Access control list: who may do what to which node |
| **As of** | Evaluate content, permissions and schema at a past instant |
| **Bitemporal** | Two time axes: valid time (in force) and transaction time (recorded) |
| **BM25** | Standard lexical relevance ranking |
| **C2PA** | Coalition for Content Provenance and Authenticity; Content Credentials standard |
| **Crypto-shredding** | Erasing data by destroying its encryption key |
| **DN** | Distinguished Name (LDAP address) |
| **Deontic** | About obligations, permissions and prohibitions |
| **GraphRAG** | Retrieval-augmented generation that also uses a knowledge graph |
| **LinkML** | Schema language that generates OWL, SHACL, JSON Schema and Pydantic |
| **ltree** | PostgreSQL extension for hierarchical paths |
| **MCP** | Model Context Protocol: the standard interface for AI agents and tools |
| **ML-DSA** | Module-Lattice Digital Signature Algorithm (FIPS 204), post-quantum |
| **Named graph** | An RDF graph with its own URI, used for scoping and versioning |
| **PROV-O** | W3C provenance ontology |
| **RRF** | Reciprocal Rank Fusion: merges ranked lists |
| **SHACL** | W3C Shapes Constraint Language, used to validate RDF |
| **Sutra** | A Drishti Rachana screen definition (YAML) |
| **WORM** | Write once, read many |

---

## 12. Sources

**Market**
- IBM Content Cortex: https://www.ibm.com/products/content-cortex · IBM FileNet Content Manager: https://ibm.com/products/filenet-content-manager
- OpenText Content Aviator: https://www.opentext.com/uk/solutions/content-aviator · Forrester on OpenText: https://www.forrester.com/blogs/opentext-redefines-enterprise-automation-and-ai
- Hyland agentic innovations (Apr 2026): https://www.hyland.com/en/company/newsroom/hyland-introduces-new-agentic-ai-driven-innovations · Forrester on Hyland CommunityLIVE 2026: https://www.forrester.com/blogs/hyland-communitylive-2026-a-call-to-action-for-enterprise-content-management-leaders/ · Help Net Security: https://www.helpnetsecurity.com/2026/06/01/hyland-platform-innovations/
- Box Agent (Apr 2026): https://www.nasdaq.com/press-release/box-unveils-box-agent-transform-how-enterprises-work-content-2026-04-02 · Box AI Agents: https://blog.box.com/content-ai-virtual-summit-may-2025
- Gartner Magic Quadrant for IDP (2025): https://www.gartner.com/en/documents/6912666 · UiPath on the MQ: https://www.uipath.com/blog/ai/gartner-magic-quadrant-idp-report

**Research**
- Retrieval Pivot Attacks in Hybrid RAG: https://arxiv.org/pdf/2602.08668v3
- GraphSteal: https://arxiv.org/html/2605.28645 · Structured leakage in GraphRAG: https://arxiv.org/pdf/2508.17222v1 · GRASP: https://www.arxiv.org/pdf/2602.06495 · Black-box GraphRAG attacks: https://arxiv.org/pdf/2601.14662
- TG-RAG temporal GraphRAG: https://arxiv.org/pdf/2510.13590v1
- ColPali: https://arxiv.org/abs/2407.01449 · Enterprise late interaction: https://web3.arxiv.org/pdf/2507.12378
- State of Content Authenticity 2026: https://contentauthenticity.org/blog/the-state-of-content-authenticity-in-2026 · Adobe Content Authenticity for Enterprise: https://business.adobe.com/blog/content-authenticity-for-enterprise · Gartner on C2PA: https://www.gartner.com/en/documents/8320953
- ISACA, Executable compliance (2026): https://www.isaca.org/resources/news-and-trends/isaca-now-blog/2026/executable-compliance-why-regulation-is-becoming-infrastructure · ICML 2026 Governance-as-Code: https://icml.cc/media/icml-2026/Slides/80605.pdf

**Regulation**
- IAPP, EU AI Act record-keeping: https://iapp.org/news/a/the-eu-ai-act-deadline-moved-the-record-keeping-obligation-did-not · Deloitte on Art. 50: https://www.deloittedigital.com/ch/en/insights/perspective/content-provenance-and-authenticity.html
- Capco, ECB RDARR / BCBS 239: https://www.capco.com/intelligence/capco-intelligence/ecb-final-guidelines · MoFo, EBA third-party guidelines: https://www.mofo.com/resources/insights/261001-eba-publishes-updated-guidelines · DLA Piper, EBA guidelines: https://www.dlapiper.com/insights/publications/law-in-tech/from-outsourcing-to-third-party-arrangements-new-eba-guidelines-for-third-party
- SEC 17a-4 amendments: https://sec.gov/investment/amendments-electronic-recordkeeping-requirements-broker-dealers · Davis Polk on 17a-4: https://www.davispolk.com/insights/client-update/crawling-modernity-sec-amends-worm-recordkeeping-requirements-broker-dealers
- OSFI E-23 (2027): https://www.osfi-bsif.gc.ca/en/guidance/guidance-library/guideline-e-23-model-risk-management-2027-letter · Deloitte on OSFI guidelines: https://www.deloitte.com/ca/en/Industries/financial-services/perspectives/osfi-expanded-guidelines.html
- Bill C-8: https://www.parl.ca/legisinfo/en/bill/45-1/C-8 · DLA Piper on Bill C-36: https://www.dlapiper.com/en/insights/publications/2026/06/canada-tables-bill-c36-the-protecting-privacy-and-consumer-data-act · IAPP on Canadian privacy reform: https://iapp.org/news/a/what-2026-may-bring-for-canadas-privacy-reform-efforts

---

<p align="center"><sub>Sūci · <i>Every answer has a Call Number.</i> · Copyright © 2026 Ashutosh Sinha. All rights reserved. Proprietary.</sub></p>
