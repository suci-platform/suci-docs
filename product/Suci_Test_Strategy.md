<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

# Sūci test strategy

**Every answer has a Call Number, and every claim Sūci makes about itself has a test.**

This strategy is for building features quickly without losing what makes Sūci different: proof, zero leakage and exact history.
Builds run **from the command line with Maven**, with no CI/CD automation (ADR-021). A sprint is done when the platform build passes on JDK 25.

## 1. Principles

1. **The build is the gate.** `./mvnw clean install` (one repository) and `python3 suci-platform/build_all.py` (everything) run every
   test, the leakage suite, the SBOM and the licence scan. A red build is never pushed.
2. **Real databases, not mocks.** Persistence tests build a fresh PostgreSQL (with pgvector) from the one schema file for each test
   class, and drop it afterwards. Without a database configured, those tests are skipped locally. They must run before a sprint is
   declared done.
3. **Security is tested as behaviour.** Every feature that returns data has a test proving that a reader without access sees nothing:
   not the item, not its count, not its existence.
4. **History is tested as data.** Every bitemporal feature (ACLs, roles, bindings, Shelves, Editions) has an as-of test: before, at and
   after a change.
5. **Conformance kits for everything pluggable.** Lake formats, graph stores and storage plugins must give the same answers as the
   reference implementation. The kit is the definition of "supported".
6. **The test data checks itself.** Bank of Example and its golden scenarios have their own tests, so a broken fixture fails at once
   rather than misleading a feature test.
7. **Fast by default.** Unit tests in seconds; a whole repository in minutes. Slow suites (scale, cluster chaos) run on demand and
   before releases.

## 2. Test levels

| Level | What it proves | Where | When it runs |
|---|---|---|---|
| **Unit** | Pure logic: Call Numbers, config, query plans, rewriting, scoring | each module's `src/test` (JUnit 5, pytest) | every build |
| **Persistence** | SQL, transactions, constraints, concurrency (e.g. 8 nodes racing to add one node: exactly one wins) | `suci-persistence` against PostgreSQL 17 + pgvector in Docker | every build with `SUCI_TEST_DB_URL` set |
| **Schema** | The schema file builds from empty, nothing lands in `public`, constraints hold (four-eyes, append-only, one binding per ontology) | `SchemaFile` tests and a psql check | every build |
| **Lake parity kit** | Delta, Iceberg and files give identical results, also on `mem://` and S3, and in Python | `suci-lake` (`tools/tck`, `tools/ci/check.py`) | every Lake change |
| **Graph conformance kit** | Every graph provider (PostgreSQL, Neo4j, Neptune, ...) gives the PostgreSQL provider's answers for every case its capabilities allow | a test-jar of `suci-graph-spi`, run by each plugin | every provider change; before a provider is listed |
| **Leakage suite** | Zero disclosures of restricted items, counts, existence or graph structure, for people and agents, across search, SPARQL, the Librarian and MCP | `suci-eval` | every build from R2; a release needs zero |
| **Time Machine** | Answers as of any date use the content, permissions and ontology of that date | scenario tests over Bank of Example | every build from R1 (ACLs), R3 (UI) |
| **Cluster kit** | 3 nodes in containers: kill or pause a node during ingestion, sealing and queries; no lost or duplicated Edition, receipt or effect; one Merkle log | `suci-server` cluster tests | on demand; every release |
| **End to end** | The user journeys work through the REST API, MCP and the UI (FastAPI + Rachana) | `suci-ui` tests and API scenario tests | every sprint from S6 |
| **AI evaluation (Library Exam)** | Answer quality on the golden scenarios: correct values, grounded claims, contradictions flagged, refusals where it should refuse; the results go into model cards | `suci-eval` with `suci-testdata/scenarios.yaml` | on model or prompt change; every release |
| **Performance and scale** | Load rate, query latency (p95), graph hops at 10M vertices (Release 1), 1B+ later | generator in `suci-testdata`; benchmark runners | S9–S10, then before R5 |
| **Regulatory scenarios** | Readiness Packs: obligations, evidence and Exam Room flows for EU, US and Canada | `suci-packs` tests + scenarios | every pack change |
| **Supply chain** | SBOM produced; no GPL / LGPL / AGPL / SSPL dependency | Maven build (`suci-app`) | every build |

## 3. Test data

The data lives in the repository **[suci-testdata](https://github.com/suci-platform/suci-testdata)**:

| Part | Content | Licence |
|---|---|---|
| `ontology/suci-test.yaml` | The test ontology (LinkML): Policy, Procedure, Limit, Control, Obligation, Model, legal entities; mapped to FIBO where it overlaps | ours |
| `ontology/suci-test-erm.yaml` | **ERM module:** risk taxonomy, risks, risk appetite and KRIs, RCSA, lines of defence, issues, policy exceptions, loss events; ISO 31000 / COSO vocabulary in our own words, mapped to DPV RISK, ODRL, SKOS | ours |
| `bank-of-example/` | **Bank of Example:** fictional, versioned documents (policies, procedures, handbook, minutes, model inventory, control and obligation registers, risk appetite, risk register, issues) built to carry the user-journey scenarios | ours |
| `bank-of-example/scenarios.yaml` | **Golden scenarios:** questions with known answers, as-of dates, readers and sources (S-001 …) | ours |
| `sources/manifest.yaml` | Public sources (FIBO, FIRO, DPV RISK, ODRL, PROV-O, ORG, NIST OSCAL; DORA, AI Act, GDPR, BCBS 239, SR 11-7, OSFI E-23; GLEIF; LDBC FinBench), **fetched, never committed**, pinned by SHA-256 | each source's own; entries marked `verified: false` are checked before wider use |
| `tools/generate_graph.py` | Deterministic, FIBO-shaped graph generator at any size (same seed, same bytes), every statement in a named graph | ours |

What Bank of Example exercises on purpose:

| Situation in the data | Feature it tests |
|---|---|
| Counterparty Credit Policy @6 → @7: limit EUR 40m → 50m, new approver | Editions, Diff, Time Machine |
| Treasury Limits Handbook @3 still says EUR 40m | Contradiction Radar, governing-document ranking |
| Market Risk Limits Policy @4 → @5: VaR 12m → 10m; two procedures quote 12m | Impact Ripple, Stale-Answer Recall |
| FX Desk Limits: limits per DESK, which the ontology does not allow | SHACL gate, Hold Shelf, ontology co-pilot |
| Model Inventory: three models without validation in 12 months | Facts as data, compliance questions |
| Obligations Register: two E-23 obligations without a control | Regulation-as-Code, Exam Room |
| Board Minutes (RESTRICTED) with a secret project name | Leakage suite: it must never appear for others |
| Risk appetite metric KRI-MO-01 breached; an exception expired; an issue overdue | ERM queries across documents |
| One document bound to two ontologies; a Shelf built from two ontologies | F-ONT-04, F-SHELF-02 |

## 4. Writing a feature with its tests

For each feature, before it is called done:

1. **Unit tests** for its logic, including the refusals (bad input, wrong type, missing parent).
2. **Persistence tests** if it stores anything, including a **race** when several cluster nodes could do the same thing at once.
3. **An access test:** a reader without permission gets nothing and learns nothing.
4. **An as-of test** if it has history.
5. **A scenario** in `suci-testdata` if a user would notice it, with the expected answer.
6. **The build passes** on JDK 25 with the database configured.

## 5. Running the tests

```bash
# one repository
cd suci-server/java && ./mvnw clean install

# with the database tests (PostgreSQL 17 + pgvector in Docker)
docker run -d --rm --name suci-test-db -p 55432:5432 -e POSTGRES_PASSWORD=t pgvector/pgvector:pg17
export SUCI_TEST_DB_URL=jdbc:postgresql://localhost:55432/postgres SUCI_TEST_DB_USER=postgres SUCI_TEST_DB_PASSWORD=t
./mvnw clean install
docker stop suci-test-db

# the whole platform, in order (Tools -> Lake -> Server, then the Python repositories)
python3 suci-platform/build_all.py

# test data: its own checks; a 10M-vertex graph for the Release 1 benchmark
cd suci-testdata && uv run --extra test pytest
python3 tools/generate_graph.py --vertices 10000000 --out graph-10m.nq.gz
```

## 6. Release gates

A release ships only when:

- every build passes;
- the leakage suite shows **zero** disclosures;
- the lake parity kit and the graph conformance kit pass for every supported store;
- the cluster kit passes;
- the Library Exam meets its thresholds on the golden scenarios (recorded in the model cards);
- the SBOM and licence scan are clean.
