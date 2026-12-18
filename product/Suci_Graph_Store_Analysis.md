<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

# Sūci: where the knowledge graph and the Directory are stored

**Decision record and analysis** · supports ADR-020 (graph store) and ADR-022 (cluster) · status: **accepted by the owner**

## 1. Summary

| Question | Decision |
|---|---|
| Where is the **Directory** (Library > Wing > Stack > Volume) kept? | PostgreSQL **ltree** in `suci.library_nodes`. Measured: lookups under 1 ms at 2 million nodes (§5) |
| Where is the **knowledge graph** kept in R1–R2? | **Our own PostgreSQL tables**: dictionary-encoded RDF quads (`suci.rdf_terms`, `suci.rdf_quads`), with no graph extension |
| Can it be switched? | Yes, by configuration (`graph.provider`): plugins in their own jars and class loaders, each passing the conformance kit and the leakage suite (ADR-020) |
| **Apache AGE?** | **Not chosen as the core store.** Kept as a **candidate plugin**, to be benchmarked if deep path queries prove slow (§4) |
| Target | 10 million vertices (roughly 50–100 million quads) on PostgreSQL. Proven by the R2 benchmark before it is claimed |

## 2. What the graph must do

These requirements come from the product, not from any technology. They decide the choice:

1. **One named graph per Edition** (`urn:dn:<Call Number>@N`), plus domain graphs (`urn:kg:…`) and Shelf graphs (`urn:focus:…`). Every
   fact knows which Edition said it.
2. **Access control at every hop.** Every pattern and every path step is limited to the graphs that the reader's Library Card allows
   *as of* the date asked. Nothing outside the scope may change a result, a count or the existence of a path (leakage suite: zero).
3. **Time Machine:** queries as of any date see the Editions, permissions and ontology of that date.
4. **Standards:** RDF 1.2, SPARQL 1.1, SHACL, OWL/LinkML, PROV-O; export and import without loss.
5. **Several ontologies on one document** and focus groups across nodes and ontologies (F-ONT-04, F-SHELF-02).
6. **Runs on any PostgreSQL a bank already has**, including managed services, with every object in the `suci` schema (ADR-019).
7. **Clustered:** N servers writing at once, idempotent and fenced writes (ADR-018).
8. **Pluggable:** the same query, the same answers, on another store (ADR-020).

## 3. Options considered

| Option | What it is | Fit |
|---|---|---|
| **A. Our PostgreSQL tables (RDF quads)** | Terms stored once and referred to by a 16-byte hash; quads `(g, s, p, o)` hash-partitioned by graph; indexes for each access direction; SPARQL algebra compiled to SQL, with the scope added to every pattern and path step | **Chosen.** Meets all eight requirements; no extra component; works on every managed PostgreSQL |
| **B. Apache AGE** (PostgreSQL extension) | Property graph with openCypher inside PostgreSQL | **Not chosen as core**; candidate plugin (§4) |
| **C. Neo4j** | Property-graph database, Cypher | **Plugin** (R2 S12 option): strong for deep traversal; a second system to run; no native named graphs |
| **D. Amazon Neptune** | Managed graph service (RDF/SPARQL and property graph) | **Plugin** (R2 S12 option): native SPARQL and named graphs; AWS only |
| **E. SPARQL stores** (e.g. GraphDB, Jena TDB2/Fuseki, Oxigraph) | Native RDF stores | **Plugins** through the same SPI: native named graphs; a second system to run |
| **F. ltree for the graph** | Trees in PostgreSQL | **Rejected for the graph**: ltree models one hierarchy, not a graph. Kept for the Directory, which is a tree |

## 4. Why not Apache AGE as the core store

Apache AGE is an active Apache project. Version 1.7.0 for PostgreSQL 17 was voted on in February 2026, and builds for PostgreSQL 18
followed. It adds openCypher to PostgreSQL. We studied it carefully; it falls short on five of the eight requirements:

| # | Requirement | Apache AGE | Our tables |
|---|---|---|---|
| 1 | One named graph per Edition | Property-graph model with no named graphs. Each AGE "graph" is its own PostgreSQL schema, so thousands of Editions would mean thousands of schemas. Storing the Edition as an edge property instead loses the guarantee that a fact belongs to exactly one Edition | The graph `g` is part of every quad and the partition key |
| 2 | Scope at every hop | Cypher runs inside a `cypher()` function in SQL; adding "only these graphs, as of this date" to every hop of a variable-length path means rewriting Cypher or post-filtering, and post-filtering can leak (counts, path existence). 1.7.0 adds row-level security support, which helps but does not give per-hop bitemporal scope | The scope rewriter adds the scope to every pattern and path step in the SQL itself; the leakage suite proves it |
| 4 | RDF, SPARQL, SHACL | openCypher only; RDF and SHACL would need a mapping layer | Native RDF model; SPARQL algebra compiled to SQL |
| 6 | Any managed PostgreSQL, everything in `suci` | Must be installed and loaded into each session (`LOAD 'age'`) and uses its own `ag_catalog` schema. As of March 2026, Azure Database for PostgreSQL supported AGE only up to PostgreSQL 16. We know of no support on AWS RDS or Aurora *(verify)* | Plain tables: any PostgreSQL 17+, every object in `suci` |
| — | Upgrades in a regulated bank | A separate release line for each PostgreSQL major version, trailing upstream (the PostgreSQL 17 build is tagged as a release candidate). Upgrade scripts can take a long time on large graphs | Only the schema file and our code; nothing to wait for |

**What AGE does well**, and where it might still help:

- **Cypher** for people who know Neo4j. Sūci will compile its query plans to Cypher for the Neo4j plugin anyway, so an AGE plugin could
  reuse that compiler.
- **Deep traversal** written as graph operations rather than recursive SQL.

**Revisit trigger:** if the R2 benchmark at 10 million vertices shows our recursive SQL too slow for many-hop paths (the p95 target in the
test strategy), benchmark an **AGE plugin** against the **Neo4j** plugin on the same data and queries before choosing. Either must pass the
conformance kit and the leakage suite.

## 5. The Directory on ltree: measured

PostgreSQL 17, default settings, one laptop in Docker. 2,001,021 nodes: 1 Library, 20 Wings, 1,000 Stacks, 2,000,000 Volumes.

| Operation | Time |
|---|---|
| Find one Volume by its path | 0.2 ms |
| Ancestors of a Volume (inherited access) | 0.4 ms |
| Subtree of a Stack (2,000 nodes) | 6 ms |
| Count the subtree of a Wing (100,000 nodes) | 53 ms |
| A page of 50 in a Wing, sorted, with the cursor on the B-tree index | 0.7 ms (526 ms if the subtree is fetched and sorted: avoid) |
| Next page after a cursor | 0.25 ms |
| Add 10,000 Volumes | 63 ms |
| Move a Stack (2,000 nodes rewritten) | 53 ms |
| Move a Wing (100,000 nodes rewritten) | 0.9 s |
| Load 2 million nodes; build both indexes | 3 s; 8 s |
| Storage: table, B-tree, GiST | 178 MB, 148 MB, 318 MB |

**Rules that follow:**

1. Page with a cursor on the B-tree index. Use the GiST index for subtree and ancestor tests.
2. Run large moves in the background, in batches, under a lease.
3. Never count a large subtree to draw a screen.
4. Keep path labels short: index size grows with them.

The 10 million-vertex graph benchmark and the R1 gate (1 million Editions) will measure the real tables under load.

## 6. Speed: construction, traversal, visualisation and query

The owner's key requirement: **very fast** graph construction, traversal, visualisation and query. Measured on the real Sūci schema
(`suci.rdf_quads`, 16 hash partitions, 4 indexes), PostgreSQL 17 on one laptop in Docker (`shared_buffers` 1 GB). The graph: 1 million vertices
(700,000 counterparties in ownership trees, 300,000 exposures), **3.1 million quads** in 100 named graphs. Every query is limited to the
80 graphs the reader may see.

| Operation | Measured | What it tells us |
|---|---|---|
| Dictionary: 1 million IRIs (hash computed in SQL) | 3.6 s | ~280,000 terms/s; computing the hash in Java instead saves most of it |
| **Construction, incremental** (insert into the live, indexed table) | 3.1M quads in 22.8 s | ~136,000 quads/s: right for steady ingestion |
| **Construction, bulk** (load unindexed, then build the 4 indexes) | 3.1M quads in 3.7 s (load 1.1 s + indexes 2.6 s) | **~830,000 quads/s, 6× faster**: right for initial and large loads |
| Storage | 786 MB for 3.1M quads with 4 indexes | ~250 bytes per quad including indexes |
| One hop out: everything about a vertex | 0.8 ms | |
| One hop in: direct subsidiaries | 0.9 ms | |
| Ownership chain to the ultimate parent (recursive, scoped every hop) | 1.6 ms | |
| Everything a top entity owns, 3 levels down | 30 ms (66 entities) | |
| **Visualisation:** 2-hop neighbourhood with labels, capped at 500 edges | 2.3 ms | |
| One group's exposures (3-level ownership, then exposures) | **954 ms → 10 ms → 6 ms** | See rule 2 below: how the scope is passed decides the plan |
| Whole-graph analytic pattern (4-way join over all exposures) | 1.4 s | Fine for analytics; too slow for interactive screens → Graph Lens (below) |

**Estimates for the 10 million-vertex target** (about 30–50 million quads; scaled from the figures above, **to be confirmed** by the R2
benchmark):
- bulk construction about 1 minute;
- incremental ingestion at about 130,000 quads/s;
- 8–13 GB on disk;
- anchored traversals still in milliseconds, because they are index lookups whose cost depends on the result size, not the graph size.

### Rules for the PostgreSQL graph provider

1. **Two construction paths.**
   - *Steady:* Editions are added in the catalogue transaction.
   - *Bulk* (initial loads, rebuilds, large packs): binary `COPY` into an unindexed staging table; terms resolved by their 16-byte hash in
     one set operation; then indexes built and the data switched in.

   Hashes are computed in Java, in parallel, before the data reaches the database.
2. **The compiler emits plans PostgreSQL cannot get wrong.**
   - The reader's scope is passed as an inline array of graph ids, never through a table the planner cannot see into.
   - Traversals compile to one index lookup per hop (`LATERAL`), with a bound depth.
   - Plans are custom per query (`plan_cache_mode = force_custom_plan`).

   This is what turned 954 ms into 6 ms.
3. **Visualisation streams and expands.**
   - The server returns a capped neighbourhood (for example 500 edges) in milliseconds; the user expands a node on click.
   - Above a threshold, nodes are grouped by type or community (level of detail).
   - Layout and drawing run on the GPU in the browser (WebGL), so tens of thousands of nodes stay smooth.
   - The library is chosen in S9, after a licence check.
4. **Graph Lens: an in-memory traversal engine** (innovation, R2), for whole-graph and many-hop questions:
   - **Structure:** each server keeps a compressed adjacency (CSR) of the current graph. Each edge carries its graph id, so the reader's
     scope is a bitset check per hop.
   - **Loading:** it is built from PostgreSQL by one bulk scan.
   - **Freshness:** it is kept current from the graph outbox positions and cache epochs (ADR-018).
   - **Balancing:** it is split across the cluster by rendezvous hashing (ADR-022).
   - **Size:** at 50 million edges, roughly 300–400 MB per full copy *(estimate)*.
   - **Speed:** breadth-first traversal over millions of edges per second *(to be measured)*.
   - **Correctness:** PostgreSQL stays the source of truth, and the Lens answers only what the conformance kit and the leakage suite prove
     equal.

## 7. Consequences

- **One technology to run in R1 and R2:** PostgreSQL holds the Directory, the catalogue, access control, cluster coordination and the
  graph. Fewer moving parts suits banks' change processes.
- **The SPI keeps us free:** Neo4j, Neptune, SPARQL stores and AGE can be added as plugins without changing callers.
- **We own the hard part:** compiling SPARQL with per-hop scope is our code to build and test (the conformance kit and the leakage
  suite are release gates).
- **Scale beyond 10 million vertices** (1 to 5 billion, R5) is not claimed. It needs benchmarks, and possibly an external plugin.

## Sources

- Apache AGE releases: https://github.com/apache/age/releases
- Apache AGE 1.7.0 for PostgreSQL 17, release discussion and vote: http://www.mail-archive.com/dev@age.apache.org/msg08082.html ·
  http://www.mail-archive.com/dev@age.apache.org/msg08098.html
- Azure Database for PostgreSQL 17 and AGE (Microsoft Q&A, March 2026):
  https://learn.microsoft.com/en-ca/answers/questions/5817689/unable-to-enable-apache-age-extension-on-azure-pos
- Measurements in §5 and §6: run by the Sūci team on PostgreSQL 17 (pgvector image), 18 December 2026.
