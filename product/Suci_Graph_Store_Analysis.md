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

## 6. Consequences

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
- Measurements in §5: run by the Sūci team on PostgreSQL 17 (pgvector image), 18 December 2026.
