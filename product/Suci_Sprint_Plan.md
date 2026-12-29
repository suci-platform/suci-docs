<!--
  Sūci Sprint Plan
  Copyright (c) 2026 Ashutosh Sinha. All rights reserved.
  PROPRIETARY. See the LICENSE file in the root of this repository.
-->

# Sūci: sprint plan

> **Every answer has a Call Number.**

| | |
|---|---|
| **Clustering** | Active-active Sūci Server nodes on one storage from R1 (see the clustering thread) |
| **Covers** | Sprint 0 (setup) and sprints 1–36, releases R1–R5 |
| **Cadence** | 2-week sprints; planning and review every second Monday |
| **Source** | [Sūci Product Document](Suci_Product_Document.md) §9 (roadmap), §6 (features), §7 (requirements) |
| **Date** | 18 December 2026 · draft for review |

<p align="center"><img src="images/14-roadmap.svg" alt="Delivery roadmap" width="100%"></p>

---

## Sprint 0: repositories · **done**

> **Result.** Every item below is delivered and on GitHub. Each was proven on JDK 25:
> - `suci-tools`: 126 tests.
> - `suci-lake`: 464 Java tests and guards, 149 Python tests, the parity kit 682/682, and the reference comparison (93 identical,
>   3 known differences).
> - `suci-server`: the wiring test.
> - `suci-ui`, `suci-ml`, `suci-packs`: their tests.
>
> `suci-platform/build_all.py` builds all of it in order, all green. The logo is F, *Books in a DAG*.

| Item | Outcome |
|---|---|
| `suci-tools` | Seeded from Drishti Tools 1.1.0 code, renamed, Java 25, all tests green |
| `suci-lake` | Seeded from Drishti Lake 0.9.4 code, renamed, built on `suci-tools`, Java 25, all tests and the parity kit green |
| `suci-server`, `suci-ui`, `suci-ml`, `suci-packs` | Skeleton repositories with README, build files and licence |
| `suci-platform` | Index repository: platform README, repository list, compatibility, clone and build scripts |
| GitHub | All repositories pushed to the `suci-platform` organisation |

---

> **Builds.** There is no CI/CD automation (ADR-021). Every build, the tests, the leakage suite, the SBOM and the licence scan run from the
> command line with Maven (`./mvnw clean install`, or `python3 suci-platform/build_all.py` for the whole platform). A sprint is done when
> that build is green on JDK 25.

## R1 Alpha: Foundation (sprints 1–6)

| Sprint | Scope | Features |
|---|---|---|
| S1 | DN parser, ltree schema, `library_nodes`; `suci.yaml`; SBOM and licence scan in the Maven build · **done** | F-DIR-01, F-OPS-01 |
| S2 | Bitemporal `library_acl_history`; Library Card scope (ALLOW − DENY) with `as_of` · **done**; server-side sign-in and sessions, Spring Boot 3.5 server (as Drishti's), thin console shaped like drishti-console, edition keys in PostgreSQL, visibility windows · **done**; Entra ID / OIDC sign-in (PKCE, server-checked ID tokens, MFA, group claims) · **done** | F-DIR-02/03, F-SEC-01 |
| S3 | Editions in `suci-lake` (Delta); SHA-256 + ML-DSA/Ed25519 signing; per-Edition envelope keys (KMS stub) · **done**: Delta and Iceberg, composite signatures per node, checked on every read, crypto-shredding proof | F-LAKE-01/02, F-PRIV-01 (keys) |
| S4 | Receiving Dock saga + outbox; Tier 1 extraction (frontmatter, tables, regex, Aho-Corasick); SSE progress · **done**: steps as shared work any node takes, recorded once; Tier 1 with check-digit identifiers, ~34k pages/s on 24 cores, bit-identical re-runs | F-DOCK-01, F-EXT-01 |
| S5 | Object Lock / audit-trail mode; Java MCP skeleton (`search_catalog`, `get_edition`); REST v1 (stacks: browse, create, move; acquisitions: upload to a node; editions) · **done**: lake files under S3 Object Lock (COMPLIANCE) or a hash-chained audit trail, with a signed-head lake audit; MCP over the official Java SDK with the same visibility and audit as REST; Stacks browse, create, move and rename | F-LAKE-03, F-MCP-01, F-API-01 |
| S6 | UI shell (FastAPI BFF + Rachana): Stacks screen (browse, create nodes, upload documents to a node) and Dock screen; leakage suite v1 · **done**: Stacks, Dock, People and keys, Cluster screens; leakage suite v1 (13 actors over REST and MCP, 2,833 probes, 0 findings, a control that proves it sees leaks); group commit to the lake and Editions read from their own file | F-SEC-12 |

**R1 gate:** 1M Editions ingested; as-of replay of ACLs correct; leakage suite v1 green.
**R1 gate result:** leakage suite v1 **green** (0 disclosures, 0 misses); as-of replay **correct** (about 80,000 answers per random history, 0 wrong over five seeds); ingest **547,226 Editions** on one node, 0 failed (the owner stopped the run at 55%: the million was not needed). See `suci-server/docs/LIMITS.md`.

---

## R2 Beta: Semantics (sprints 7–12)

| Sprint | Scope | Features |
|---|---|---|
| S7 | LinkML → OWL/SHACL pipeline; ontology Editions; **ontology association to nodes** (bindings at O=/OU=/DOC=/VER=, inherited, bitemporal): API and `ontology-bindings` screen, with impact preview · **done**: deterministic LinkML → OWL/SHACL bundles (suci-packs); signed, append-only ontology Editions; bitemporal bindings (nearest wins per ontology), impact preview that never counts hidden nodes; `/ontologies` screen; Fable gate passed with fixes (bounded request bodies across the API) | F-ONT-01, F-ONT-03 |
| S8 | SHACL gate + Hold Shelf; PostgreSQL graph provider (SPARQL → SQL through the Graph SPI; per-hop index plans, inline scope); **bulk graph loader** (binary COPY, hashes in Java, indexes after); Edition graphs (Tier A) with PROV-O · **done**: SHACL Core gate (sh:sparql/sh:js refused) and Hold Shelf with four-eyes release; PostgreSQL provider with scope on every quad, SPARQL conformance against Jena; bulk loader 150k–210k quads/s; Edition graphs with PROV-O; leakage v2 (3,395 probes, 0 findings); Fable gate passed with 10 fixes (schema 0.17.2) | F-ONT-02, F-KG-01 |
| S9 | Multi-graph routing to Domain KGs (Tier B); per-hop ACL SPARQL rewriter; **graph query API** (`POST /graph/query`, SPARQL, scoped), MCP `query_graph` and the `graph-explorer` screen; `suci-ml` Tier 2 (GLiNER via ONNX/gRPC) · **done**: Domain KGs with deterministic slices; scoped SPARQL with property paths (depth flag, 210-case conformance kit); `POST /graph/query`, MCP `query_graph` and the explorer; GLiNER Tier 2 byte-identical across restarts and worker counts; agents limited to their people at every door; leakage v3 (5,259 probes, 0 findings); Fable gate closed after two rounds of fixes (638 tests). Hidden-term timing residual carried into S10 | F-KG-01, F-SEC-03, F-EXT-02 |
| S10 | Facts as data (typed quantities, document tables in the lake); Tier 3 LLM gateway with budgets; **Graph Lens** (in-memory CSR traversal per server, scope as bitset, kept fresh from the outbox); graph-explorer on WebGL with expand-on-click and level of detail · **done**: Tier 1 quantities, facts step and API, document tables in the lake; Tier 3 gateway with policies, redaction, grounding, budgets and replay; scoped neighbourhood and expand endpoints; ACL and scope caches keyed by epoch with DB-clock revocations; Graph Lens (off by default, confirmed in one SQL statement, admin-only counters); Sūci Tools and Lake 0.2.0 from the latest Drishti releases; benchmark at 10.1M IRIs and 39.8M quads (figures in LIMITS); leakage v4 under narrowing access (9 changes, every door, listener killed and NOTIFY dropped: 0 findings); shredding canary absent from every table and lake file; Fable gate closed after one round of fixes (754 tests). **Carried into S11:** ingest 150 Editions/s target kept but not met (59/s on a loaded machine; owner: re-measure, does not block); `PgTransactionalWriter.place` (delete or add outbox row); Lens stays off until 10,000 random cases are green and a K-S test of confirm fallback exists, and the hidden-edges timing is settled (one of the last five runs failed it, D 0.12, p 0.0002; hidden side slower by 0.1–1.3% each time); wide-reader SQL p95 about 80 s and path p95 67 s; bulk load 41k quads/s against 500k/s; leakage v4 on three nodes; card-level purge for unprotected Editions (`eraseDerived` has no caller); S11 search must filter `extractions.recorded_at`; Tier 3 network denial enforced, not only by stub providers; an independent Tier 1 golden set. **Closed at the start of S11:** the BulkLoader hang, an incremental load's quads and epoch in one transaction (a rebuild load still bumps at its end), the OutboxCursor gap, the Lens confirm timeout, NOTICE entries for gRPC and protobuf, the MCP `kg` argument, the sweep of leftover test databases | F-KNW-02, F-EXT-03 |
| S11 | Hybrid search (BM25 extension + pgvector + graph expansion, RRF); Iceberg parity through the `suci-lake` parity kit · **done** (gate: design/S11_Gate.md; also built: in-server embedding, Windows portability; carried to S12: GIN-first carved words, inline lex, in-memory 10M rerun with the leakage gate): passages and readers' search copy; search by words (Snowball EN/FR/DE, frozen word statistics set by two people), by meaning (multilingual-e5-small worker, exact or HNSW route chosen from the reader's own scope) and by concept (Tier 1 dictionary, one hop in readable Domain KGs), fused in whole numbers; search off switch, re-index job and shred vacuum; PDF text layer in a capped process; MCP `search_catalog` on the same search; Access Explorer (why, who, what, as of); console `/search` and `/admin/access`; Iceberg parity cases; PostgreSQL image with pg_textsearch. Fable decided (owner's standing OK): one keyword path (GIN + frozen statistics) unless the 10M benchmark misses 200 ms; one embedding model until `search.model.set`; concept lane waits 150 ms. **To do:** leakage v5, benchmark, Fable gate | F-SRCH-01, F-SEC-02 |
| S12 | Events + change feed; basic model cards and Library Exam harness (for OSFI E-23). Local LLM pinned for Tier 3 (owner asked for small models; Fable chose): Phi-4-mini-instruct 3.8B (MIT, Q4_K_M, about 2.5 GB), fallback Granite 3.3 2B Instruct (Apache-2.0, Q4_K_M, about 1.5 GB); if the Library Exam shows recall or relation accuracy under the Tier 3 floor in EN, FR or DE, Granite 3.3 8B (about 5 GB) alone. Hosted-model adapter postponed by the owner to a later sprint; Tier 3 is local only. **Moved to R3 at the S11 gate:** F-ONT-04 (several ontologies on one document), F-ING-01 (connectors: file shares and S3 in R3, the rest in R4), F-ING-02 (OCR, PDF/A, email) | F-EVT-01, F-AI-04 (basic) |

**R2 gate:** search p95 < 200 ms for a reader of every Library and for carved scopes up to about 30,000 passages, when the search tables and indexes fit in memory (about 30 GB of RAM per 10M passages); shown at 1M in S11 and gated at 10k passages in S12 (owner decision 2026-12-29; the 1M and 10M figures are stated limits in LIMITS; the 10M in-memory rerun moves to R3, when a suitable host exists); Tier 1/2 bit-identical on re-run; leakage 0.

---

## R3 Pilot: Knowledge experience (sprints 13–18)

| Sprint | Scope | Features |
|---|---|---|
| S13 | Shelves (static, dynamic, hybrid, Study Table), with rules backfilled when they change; Shelf subgraphs (Tier C) | F-SHELF-01 |
| S14 | Reading Room screen (shelf list, graph canvas, Librarian chat v1); Time Machine scrubber | F-ROOM-01, F-TRU-01 |
| S15 | Hosted embedding behind the Embedder seam (OpenAI-compatible first), with the hosted LLM adapter (Anthropic Messages API, EXTRACT only); contract: design/S15_Contract.md | owner request 2026-12-28 |
| S16 (side lane) | GIN-first words for carved scopes with the scope in the index key, and the 10M in-memory rerun with its leakage gate if a quiet host exists (S12/S13 rulings) | S12 carry-over |
| S16 | Semantic Diff (text, triples, numbers); Impact Ripple with owner tasks (moved from S15; own contract) | F-DIFF-01, F-TRU-05 |
| S17 | Retention, legal hold, disposition certificates; crypto-shredding workflow; DSAR search; workflow (maker-checker), walls, break-glass (moved from S16–S17) | F-RM-01..03, F-PRIV-01/02, F-WF-01..03, F-SEC-04/09 |
| S18 | Pilot bank onboarding on one Wing (Market Risk or Counterparty Credit) | — |

Attestation campaigns and access recertification (F-SEC-10, part of F-WF) carry into R4 so S18 stays fixed (Fable ruling at the S15 draft).

**R3 gate:** pilot bank live on one Wing; model cards and Library Exam in place for OSFI E-23.

---

## R4 GA: Enterprise AI and regulation (sprints 19–24)

| Sprint | Scope | Features |
|---|---|---|
| S19 | Answer Receipts + Merkle log + replay; claim-level grounding | F-TRU-02/03 |
| S20 | Reference Librarian GA via MCP (agent Library Cards, scope intersection); prompt-injection quarantine | F-MCP-01, F-SEC-07/08 |
| S21 | Contradiction Radar; inference control and probe detection; Library Exam dashboard | F-TRU-04, F-SEC-05/06, F-AI-04 |
| S22 | Regulation-as-Code (deontic graph, coverage heatmap); Exam Room with evidence export | F-REG-01/02 |
| S23 | Readiness Packs (SEC 17a-4, DORA, OSFI E-23, GDPR); migration bridge in shadow mode; multi-region DR | F-MIG-01, F-OPS-02 |
| S24 | External penetration test, performance run, model cards approved by the pilot bank | — |

**R4 gate (GA):** all GA KPIs met (product document §9.4); penetration test passed; model cards approved.

---

## R5: Scale and federation (sprints 25–36)

| Sprints | Scope | Features |
|---|---|---|
| S25–S28 | Inter-Library Loan (federated broker, release policy); lazy migration at scale | F-FED-01, F-MIG-01 |
| S29–S32 | ColPali visual retrieval; CMIS 1.1; C2PA and qualified time-stamps | F-KNW-07, F-INT-01, F-TRU-06 |
| S33–S36 | Records certifications (DoD 5015.2 / MoReq); hardening | F-RM-04 |

**R5 gate:** two jurisdictions federated in production.

---

## Clustering thread (F-OPS-04, product document §8.16)

The cluster is built from the start, not added at the end. Every sprint's work must run on more than one node.

| Sprint | Clustering work |
|---|---|
| S2 | `cluster_members` (heartbeats), `cluster_leases` with fencing tokens · **done**; SWIM gossip, rendezvous auto-balancing, cluster map, UI failover client (ADR-022) · **done**; health endpoints and cluster map API · **done**; the 3-container cluster kit (`suci-platform/cluster-kit`), failover proven, epoch on every answer · **done** |
| S3 | Lake commits under concurrency: Delta commit coordinator on PostgreSQL, Iceberg JDBC/REST catalog; conflict retry · **done**: one writer per Library in the cluster (PostgreSQL advisory lock), tested with 30 concurrent Editions on 3 nodes; Iceberg catalogs later |
| S4 | Dock saga steps on the SKIP LOCKED work queue; SSE progress as stored events (`Last-Event-ID`) · **done**: claim take-over and fencing tested; 30 acquisitions spread over 3 nodes |
| S5 | Idempotency keys on REST and MCP mutations; catalog position (LSN) for read-your-writes · **done**: one key per write, any node; eight racing retries make one Edition; reads wait for a WAL position |
| S6 | UI: stateless BFF (signed cookie session), several nodes with failover and retry · **done**: a node killed mid-run, 60 of 60 uploads made exactly once; claim takeover; master-key fingerprints |
| S8 | PostgreSQL graph provider (graph in the catalog transaction); the graph outbox and its fenced, in-order writer for other providers | · **done**: graph written in the catalog transaction; outbox relay in commit order with gap barriers and fencing
| S10 | ACL and scope caches keyed by epoch with `LISTEN/NOTIFY`; leakage suite run during epoch changes |
| S16 | Answer Receipts from any node; Merkle-log sealing under its lease |
| S21 | Rolling upgrades and drain; a schema change by building a new database from the full schema file and switching to it (ADR-019); chaos tests: kill and pause nodes |
| S9–S10 | Graph benchmark at the Release 1 target, 10M vertices in PostgreSQL (load rate, 1–3 hop latency, property paths, under scope); the graph conformance kit as a test kit every plugin runs |
| S12 | First external plugin (Neo4j or Neptune, owner's choice) passes the conformance kit and the leakage suite; if the 10M benchmark shows deep paths too slow, benchmark an Apache AGE plugin against Neo4j first ([analysis](Suci_Graph_Store_Analysis.md)) |
| S25–S28 | Scale benchmark at 1B and 5B statements before any scale claim |
| S24 | GA proof: the cluster targets of §7.2 at the scale targets, before multi-region |

## RBAC and administration thread (F-RBAC, F-ADM; product document §6.5)

| Sprint | Work |
|---|---|
| S2 | Principals, groups, roles, permissions, scoped bitemporal role assignments; effective access = (ALLOW + role grants) − DENY, as of any date · **done** |
| S3 | Separation-of-duties rules; administrators without content access; audit log of every admin action · **done early (S2)**: node roles (reader < writer < curator, admin) at any node, platform roles, no self-grant (four eyes), admin management view, system-admin reads flagged |
| S5 | Management REST API for people, roles and assignments; `suci-admin` CLI · **done**: people, groups and agents API; agent Library Cards and personal keys (hashed, expiring, revocable); `suci-admin` over the REST API |
| S6 | Admin UI v1: people, roles and assignments, Directory · **done** (roles, Directory and audit log in S2; people, groups, agents and their keys in S6) |
| S8 | SCIM 2.0 provisioning; group-to-role mapping; leaver revocation · **done**: SCIM 2.0 with a four-eyes provisioner, held memberships and a one-transaction leaver |
| S9 | Maker-checker for administrative changes; approvals screen · **done**: every grant, role, Domain KG and role-holding group join through maker-checker; first approver seeded; approvals screen |
| S11 | Access Explorer (who, what, why, as of) · **built**: one derivation for enforcement and explanation, 12,000 random cases equal; console page |
| S14 | Operations UI (cluster, queue, leases, graph store, jobs) |
| S16 | Governance UI (ontology, packs, retention, holds, keys) |
| S17 | Access recertification campaigns; configuration as code (signed YAML, diff, dry run) |
| S20 | Several Libraries per installation with delegated administration |

## Every sprint

- **Definition of done:** tests and guards green; leakage suite at 0; no Library Exam regression; documentation and READMEs updated.
- **Release gates:** architecture and security review; signed artifacts; SBOM; dependency licence scan.
- **Repository rules:** commits authored by the owner only; no force-push.
- **Team:** about 20 people in seven streams (product document §9.2).

---

<p align="center"><sub>Sūci · <i>Every answer has a Call Number.</i> · Copyright © 2026 Ashutosh Sinha. All rights reserved. Proprietary.</sub></p>
