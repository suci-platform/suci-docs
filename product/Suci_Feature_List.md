<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

# Sūci: high-level feature list

**Every answer has a Call Number.**

An asterisk **\*** marks a feature where Sūci is ahead of the products it competes with: IBM Content Cortex (FileNet), OpenText (Content
Aviator), Hyland Content Innovation Cloud, Box AI, M-Files and Microsoft SharePoint/Purview. A feature without one is at parity: needed,
but not a differentiator.

> The asterisks are the author's assessment of what was generally available in December 2026, from public material (Product Document §4).
> **Validate them in proofs of concept before using them in sales material.** The release column says when each feature ships.

## 1. Trust and proof

| Feature | | Release |
|---|---|---|
| **Time Machine:** ask any question *as of* any past date; content, permissions, ontology and graphs are all bitemporal | **\*** | R1–R3 |
| **Answer Receipts:** every AI answer signed (post-quantum ML-DSA + Ed25519) and logged in a Merkle tree; replayable years later | **\*** | R4 |
| **Claim-level grounding:** each sentence of an answer is tied to the exact passage or fact that supports it, or is withheld | **\*** | R4 |
| **Contradiction Radar:** flags sources that disagree before they reach an answer | **\*** | R4 |
| **Stale-Answer Recall:** when a source changes, the answers that relied on it are found and their users told | **\*** | R3 |
| **Immutable, signed Editions:** every version hashed and signed, verified on every read | **\*** | R1 |
| Object Lock (WORM) or audit-trail mode per Wing | | R1 |
| C2PA Content Credentials and RFC 3161 / eIDAS qualified time-stamps on exports and AI content | **\*** | R4 |

## 2. Security and access

| Feature | | Release |
|---|---|---|
| **Call Numbers:** every item at a directory path (LDAP DN) that carries its access rules; inherited, DENY wins | | R1 |
| **Access checked at every graph hop**, not only at the first retrieval step (closes the "retrieval pivot" leak) | **\*** | R2 |
| Access rules pushed into SQL and graph queries **before** ranking, so ranking never sees forbidden content | **\*** | R2 |
| **Adversarial leakage suite in every build:** a release ships only with zero disclosures | **\*** | R2 on |
| **Inference control and probe detection:** blocks reconstruction of restricted graph structure through repeated queries | **\*** | R4 |
| **Agent Library Cards:** an agent acting for a person gets the *intersection* of both scopes; capability tokens for writes | **\*** | R4 |
| Prompt-injection quarantine: untrusted text is tainted and never treated as an instruction | **\*** | R4 |
| Information barriers (ethical walls) with an audited wall-crossing workflow | | R3 |
| Admins cannot read content by default; break-glass with reason, expiry and review | | R3 |
| Classification labels follow content into graphs, vectors and answers; Microsoft Purview sync | | R3 |
| Entra ID / OIDC, MFA; quarterly access recertification | | R1–R3 |

## 2a. RBAC, administration and management

| Feature | | Release |
|---|---|---|
| Roles as bundles of permissions; built-in node roles held at any node (Reader, Writer, Curator, Admin) and platform roles (System Administrator, Auditor, Compliance Officer, Key Custodian, Examiner, Agent); custom roles | | R1 |
| **Scoped, dated, bitemporal role assignments:** a role applies to a Directory subtree, with start and end dates and full history | **\*** | R1 |
| Roles at any node; admins manage without reading content (need-to-know); System Administrator holds every right, its content reads flagged; no one grants themselves a role (four eyes); separation of duties | * | R1–R3 |
| **Maker-checker for every administrative change**, signed into a tamper-evident audit log | **\*** | R2 |
| **Access Explorer:** who can see this, what can this person see, and *why*, as of any date | **\*** | R2 |
| OIDC login (Entra ID, Okta, Ping) and SCIM 2.0 provisioning; leavers revoked at once | | R1–R2 |
| Admin, operations and governance UIs (Rachana + Drishti Elements) | | R1–R4 |
| Management API and `suci-admin` CLI: nothing is UI-only | | R1–R4 |
| **Configuration as code:** roles, assignments, walls and policies as signed YAML in Git, with diff and dry run | **\*** | R3 |
| Several Libraries per installation, each with its own administrators | | R3 |

## 3. Knowledge and AI

| Feature | | Release |
|---|---|---|
| **One substrate:** content, permissions, ontology, graph and AI in one engine, so nothing drifts out of sync | **\*** | R1–R2 |
| **Ontology-driven:** LinkML → OWL / SHACL; content is validated at write time, and failures wait on the Hold Shelf | **\*** | R2 |
| **Facts as data:** numbers, limits and dates extracted as typed facts with their exact source span | **\*** | R2 |
| **Deterministic, replayable extraction:** rules first, then pinned ML models, then optional LLM; re-runs give identical facts | **\*** | R1–R2 |
| Knowledge graphs in three tiers (per Edition, per domain, per Shelf) | | R2 |
| Hybrid search: BM25 + vectors + graph expansion, fused | | R2 |
| **Ontology co-pilot:** proposes schema changes from rejected content, with an Impact Ripple preview | **\*** | R2–R3 |
| Reading Room with Reference Librarian (conversational answers over a Shelf) | | R3 |
| **Semantic Edition Diff:** what changed between versions in text, in facts and in numbers | **\*** | R3 |
| **Library Exam:** a standing evaluation of the AI, with model cards, run on the bank's own content | **\*** | R4 |
| Visual retrieval for table- and chart-heavy pages (ColPali-style) | | R4 |

## 4. Regulation (EU, US, Canada; banking first)

| Feature | | Release |
|---|---|---|
| **Regulation-as-Code:** obligations as a machine-checkable graph, linked to policies, controls and evidence | **\*** | R4 |
| **Exam Room:** a bounded, read-only space for an examiner, with evidence packages and a full log | **\*** | R4 |
| **Regulatory Readiness Packs** for DORA, the EU AI Act, GDPR, BCBS 239, SEC 17a-4, SR 11-7, NYDFS 500, OSFI E-23, B-13, Law 25 and others | **\*** | R4 |
| Retention schedules, legal hold, disposition with a signed certificate of destruction | | R3 |
| **Crypto-shredding:** erasure by destroying keys, including derived graph facts and vectors | **\*** | R1–R3 |
| DSAR search across every Edition and graph | | R3 |
| Attestation campaigns and owner re-certification of policies | | R3 |

## 5. Platform and operations

| Feature | | Release |
|---|---|---|
| **Open at rest:** content in Delta Lake or Iceberg (Parquet), graphs in RDF; no lock-in, simpler exit plans (EBA, OSFI B-10) | **\*** | R1 |
| **Active-active cluster:** any number of servers on one storage; the UI uses any of them; no lost or duplicated work on failure | | R1–R4 |
| **Pluggable graph store:** PostgreSQL built in; Neo4j, Neptune or a SPARQL store as plugins, by configuration | **\*** | R1 (PostgreSQL), R2 (plugins) |
| Native MCP server (Java) for agents: Claude, Copilot, watsonx, ChatGPT | | R1–R4 |
| REST (OpenAPI 3.1), Java and Python SDKs, events (Kafka / RabbitMQ), CMIS 1.1 facade | | R1–R4 |
| **Zero-downtime migration bridge:** shadow mode over FileNet and Documentum, then lazy migration | **\*** | R4–R5 |
| **Inter-Library Loan:** federated answers across Libraries in different jurisdictions, under each one's release policy | **\*** | R5 |
| Connectors: SharePoint/OneDrive, Exchange, file shares, Confluence, S3; OCR and PDF/A | | R2–R4 |
| OpenTelemetry end to end, audit events never sampled, SIEM export (OCSF); multi-region DR | | R1–R4 |
| Fully self-hostable, on-premises or in the bank's cloud; EU and Canadian residency | | R1 |
| Supply chain: SBOM per release (CycloneDX), licence scan, signed artifacts | | R1 |

## Where Sūci does not lead

The incumbents are ahead today on **records-management certification** (DoD 5015.2, MoReq), **connector breadth** and **installed base**.
Sūci plans parity there, not leadership (Product Document §6.3).
