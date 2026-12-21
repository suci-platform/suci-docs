# S11 Search speed: reaching the R2 gate at 10M passages

**Status:** design, 2026-12-21, revision 2 (reconciled with an independent code-level analysis by Opus). Nothing here is built or measured; every figure under "Expected" is an estimate to be proved by the re-benchmark in §9. The measured starting point is `docs/LIMITS.md`, "Search at scale (S11)".

**What changed in revision 2.** The Wing repartition is no longer the first step: cheaper fixes in the queries go first, and the repartition is built only if the re-benchmark still misses (§8). pg_textsearch is dropped from the plan (§5). Meaning in scopes up to about 1M passages moves to an exact scan of small binary vectors (§6). The owner questions are decided at the end.

## 1. Why it is slow today (K = `KeywordSearch.java`, L = `LibrarySearch.java`, S = `suci-schema.sql`)
- **Words, K96–104.** GIN matches the OR of all terms across the Library; every match is read from the heap, joined to `library_nodes`, tested against the scope, and all are sorted by `chunk_id` to take 5,001. Cost follows the Library's matches (52 ms at 1M, 808 ms at 10M for the same Stack). This is also a timing channel today: hidden matches cost time.
- **Per language, K67.** The statement runs once per language, and `lang` is not in the GIN, so each language rescans.
- **Cut path, K84–91.** The first result is thrown away (K86), then one Library-wide scan runs per term, up to 32 per language, each excluding a 5,000-id array (K103).
- **DENY, K271–276.** 150 denied subtrees are 150 `<@` tests on every candidate row.
- **Route count, K147.** Up to 200,001 heap rows are read per wide search just to choose the vector route.
- **Model predicate, S1009 and K143.** The HNSW index is partial on a literal model id, but the query binds `model_id = ?`. Once PostgreSQL switches to a generic plan it cannot use the index.
- **Confirm, K229–236.** Up to 200 rows, each with `reader_edition`, `search_is_off`, a title subquery and the full text, to show 10.
- **Lanes, L170–179.** Words, meaning and concepts run one after another. `LexStats.of` runs 2 + languages queries per search for data that never changes within a version.
- **Partitions, S881–895.** `HASH (library_id)` into 16: a bank with one Library has one partition holding everything, and pays planning for 16.
- **As of.** Each in-scope document is asked for its Edition, then its rows are read from `catalog_chunks` with no index: about 3 ms a document at 10M.

## 2. The plan in one paragraph
Make cost follow the reader's scope and remove work that is simply wasted, without changing the partitioning. Resolve the scope's documents once and drive small scopes from them. Stop wide keyword scans early. Replace the route count with a stored count. Search meaning exactly over 48-byte binary vectors in scopes up to about 1M passages, and use the unfiltered HNSW for a whole-Library reader. Run the lanes side by side. Keep the confirm statement as the only leak boundary. Re-benchmark; repartition by Wing only if a class still misses.

## 3. Schema (one file, `suci-schema.sql`), phase 1
- **`chunk_index_documents.passages INT`**, kept by `chunk_index_refresh`. It replaces the 200,001-row count.
- **`chunk_bits (volume_node_id, chunk_id, model_id, bits bit(384))`**, primary key `(volume_node_id, chunk_id)`, so a document's rows sit together. Filled by `chunk_index_vectors` with `binary_quantize(embedding)`; `ON DELETE CASCADE` from `catalog_chunks`, so a shred removes it. Only Editions readers see now, like `chunk_index`. About 1 GB at 10M.
- **HNSW `ef_construction` 64 → 128** (better recall; the 607 s build at 10M roughly doubles).
- **No pg_textsearch index.** The guarded `CREATE EXTENSION` stays as it is, unused.
- `chunk_index` keeps its 16 hash partitions. Every search statement adds `i.library_id = ANY(?)` from the reader's own rule, so only the reader's partitions are planned and read.

## 4. Scope filtering and DENY
A new `ScopeDocs` helper gives every lane the same two things, read from the reader's own rule and documents only:

```java
/** Passages in scope, counted from chunk_index_documents.passages; stops counting at `most + 1`. */
static long ScopeDocs.passages(Connection c, SubtreeScope scope, long most)
/** A "WITH docs AS MATERIALIZED (SELECT n.node_id FROM library_nodes n WHERE n.node_type = 'VOLUME' AND <scope>)" prefix, and its arguments. */
static String ScopeDocs.with(SubtreeScope scope, List<Object> args)
```
- **Small and medium scopes** resolve their documents once (`docs`), then hash-join or drive from `chunk_index_volume`. The 150 DENY tests run once per document, not once per candidate passage.
- **Wide scopes** keep the per-row join, but the early stop of §5 bounds how many rows are tested.
- **Whole Library with no DENY** (decided from the shape of the rule alone): the filter is `library_id` only, no join.
- **No cache of the scope.** A cache keyed on a tree epoch would miss whenever anyone creates a node, and a hidden change would then show in the reader's timing.

## 5. Words (GIN and frozen BM25 only)
- **One statement for all languages**; `lang` becomes a row filter. `LexStats` is cached in the JVM per statistics version and stem (immutable, so the cache says nothing about hidden data).
- **Route "scope"** (at most 50,000 passages in scope; threshold set by the bench). Driven from `docs` through `chunk_index_volume`, with `lex @@` as the filter. If more than 5,000 match: rarest term first by `ORDER BY CASE WHEN lex @@ t1 THEN 1 … END, chunk_id LIMIT 5001`, the same passages as today. Cost, result and timing depend on in-scope rows only. Expected 20–60 ms for one Stack.
- **Route "stop"** (larger scopes). One statement, a `UNION ALL` of one branch per term, each `lex @@ term AND <scope> LIMIT 5001` with no `ORDER BY`, parallel workers off. Java takes terms rarest first until 5,000, then scores with the frozen statistics.
  - A term with at most 5,000 in-scope matches returns all of them, so an answer that is not cut is exactly today's.
  - **Behaviour change, decided here:** for a term with more than 5,000 in-scope matches, the passages kept are the first 5,000 in storage order, not the 5,000 lowest `chunk_id`s. Hidden rows are skipped by the filter and never displace a visible row, so the result does not depend on them. The answer is already marked `truncated`. A cut answer may differ after the table is rewritten; LIMITS must say so.
  - Cost per term: the term's GIN bitmap for the Library (about 10 ns a match) plus about 5,001 ÷ (the scope's share of the Library) heap rows. Cheap when the share is high, costly when it is a few percent.
- **The weak spot is the middle** (the agent and 10% classes: 360,000–800,000 passages, 4–10% of the Library). Too big to drive from documents, too thin for the early stop. The builder tries a `BitmapAnd` of the GIN with `chunk_index_volume` there; the bench decides. This is the class the Wing repartition would fix (§8).
- **pg_textsearch is not used.** Its scores use live statistics that include rows the reader cannot see, and its top-k pruning does too, so hidden documents would change which passages are proposed. Per-Wing indexes would still see hidden Stacks inside a Wing. Rescoring in Java does not repair a proposal that was chosen with hidden data. It can return only with indexes that lie wholly inside every reader's scope, which is a later design.

## 6. Meaning
- **Route "exact"** (at most about 1M passages in scope, from `ScopeDocs.passages`; threshold set by the bench). Scan `chunk_bits` for the scope's documents by Hamming distance (`<~>`), keep the nearest 1,000, re-rank those by the `halfvec` in `chunk_index`, ties on `chunk_id`.
  - Cost and timing depend on in-scope rows only: no hidden-dependent timing on this route.
  - **Recall is not 1.0**: binary vectors are lossy and the re-rank repairs most of it. Expected 0.95–0.99; the bench sets how many to re-rank.
  - Expected 30–70 ms for one Stack, 60–120 ms at 360,000, 100–200 ms at 800,000.
- **Route "unfiltered"** (whole Library, no DENY, decided from the rule's shape). HNSW with `library_id` as the only filter. Expected 30–80 ms.
- **Route "filtered"** (everything else: wide scopes with carve-outs). As today, with `hnsw.ef_search` 200, `relaxed_order`, `max_scan_tuples` 20,000. Expected 150–300 ms and recall 0.7–0.9: **the class most likely to miss.**
- **All index routes:** the model id is written into the SQL as a literal (validated against `embed_models`) and `plan_cache_mode = force_custom_plan`, so the partial index is always usable.
- **Query embedding** starts before the words lane and runs beside it. The bench measures it with the real worker.

## 7. Fusion, confirm, as-of and the leakage suites
- **Lanes run side by side** on virtual threads, each on its own connection. Fused time becomes the slowest lane plus confirm. Up to 3 connections a search; size the pool for it.
- **A budget per lane is a safety net, not the way to pass the gate**, because whether a lane finishes can depend slightly on hidden rows, and a tight budget would turn that into a difference in results. Budget 500 ms per lane for "now"; a late lane is left out and named (`"late": ["vector"]`). Gate: fewer than 1 search in 1,000 has a late lane.
- **Confirm** stays one statement applying scope and the publication rule. First page `max(30, 3 × limit)`, then 200 as today.
- **As of.** Map the scope's documents to their Editions once per search (one statement, shared by the lanes), then read passages for those Editions. 200 ms is still not reachable: no index holds the past. Cap lowered from 50,000 to 2,000 documents; the bench then fixes it at the largest size with p95 under 3 s. "Search what changed since, exactly; the rest from `chunk_index`" is a later design.
- **Leakage v5 and K-S must grow.** Each probe compares two worlds identical in the reader's scope, differing only in hidden plants:
  1. hidden near-duplicates of the query's vector in a denied Stack;
  2. 10,000 hidden passages repeating one query term (words routes; the GIN bitmap grows);
  3. hidden documents under a denied subtree, 10 against 10,000;
  4. a second, hidden Library in the reader's hash partition.
  - **Results:** hit ids and ranks identical in both worlds on every route. The scope, stop and exact routes must be identical by construction; a difference on an HNSW route is a finding.
  - **Timing:** K-S per route (words scope, words stop, meaning exact, unfiltered, filtered), n ≥ 400 a world, D < 0.1. A route that fails is padded to fixed 25 ms steps, as the contract already says. Words "stop" and meaning "filtered" are the two expected to carry a residual.
  - **Control:** a planted leak (the scope left out of one branch) must be detected.

## 8. Phase 2, only if the re-benchmark misses: partition `chunk_index` by Wing
- **Trigger:** after phase 1, any "now" class over 200 ms p95 where the profile shows index cost growing with the Library (expected candidates: words in the middle classes, meaning "filtered").
- **What:** `PARTITION BY LIST (part)`, 32 fixed partitions, `part` a fixed hash of the document's Wing; per-partition GIN and HNSW. A scope reads only its Wings' partitions, where its share is about a third or more, so the early stop and the filtered HNSW both get cheap and recall rises.
- **Cost:** moving a Stack to another Wing rewrites its passages in the move's transaction (about 1 s per 8,000, estimated). A Wing over about 1M passages gains little. A hidden Wing sharing a partition is one more K-S plant.
- It needs a second full 10M re-benchmark. It does not bring pg_textsearch back.

## 9. Order of work and proof
| Lane | Owns (no other lane touches these) |
|---|---|
| **A: schema, scope, words** | `suci-server/db/suci-schema.sql`; new `search/ScopeDocs.java`, `search/WordsLane.java` (takes over `rank` and `propose`); `LexStats.java`; `ChunkIndexTest.java`; new `ScopeDocsTest`, `WordsLaneTest` |
| **B: meaning, fusion, as-of, proof** | new `search/MeaningLane.java` (takes over `nearest`); `KeywordSearch.java` (keeps `confirm`, `about`, `tooWideAsOf`; loses the rest at the end); `LibrarySearch.java`; `LeakageV5ServerTest.java`, `LeakageWorld.java`; `SearchBenchRun`; `docs/LIMITS.md` |

1. Lane A merges the schema and `ScopeDocs` (signatures in §4) first; lane B builds against them.
2. A: words routes and the `LexStats` cache. B: meaning routes, side-by-side lanes, confirm page, as-of mapping and cap.
3. B switches `LibrarySearch` to `WordsLane.rank` (same signature as `KeywordSearch.rank`), then extends leakage v5 and the bench.
4. **Re-benchmark** (`bench.sh --search`, same corpus and six classes, 10M):
   - 8 and 24 clients, n = 400 a cell, p50 / p95 / p99 by words, by meaning and fused, with the route taken and late-lane count;
   - recall@10 with 50 queries a class, at re-rank depths 400 and 1,000;
   - the thresholds (50,000 for words "scope", 1M for meaning "exact") swept to find where each route crosses 200 ms;
   - query embedding through the real worker (n = 200), reported apart and in a fused "end to end" row;
   - as-of at 100, 500 and 2,000 documents;
   - the K-S and differential probes of §7 at 1M;
   - sizes and build times of `chunk_bits` and the HNSW.
5. Phase 2 only on the trigger of §8.

## 10. What is realistic on this machine (24 cores, 61 GB, CPU only)
**Expected p95 after phase 1, 10M, "now", 8 clients, without the query embedding (estimates):**

| Scope | Words | Meaning | Fused |
|---|---|---|---|
| One Stack (8,000) | 30–60 ms | 30–70 ms | 60–120 ms |
| Agent (360,000) | 100–300 ms | 60–120 ms | 120–320 ms |
| 10% (800,000) | 100–300 ms | 100–200 ms | 150–320 ms |
| Whole Library | 60–150 ms | 30–80 ms | 80–170 ms |
| 90% and DENY-heavy | 80–200 ms | 150–300 ms, recall 0.7–0.9 | 170–320 ms |

- **Likely met in phase 1:** one Stack and whole Library, all three modes; no class should time out any more.
- **At risk until phase 2:** words in the agent and 10% classes; meaning, and so fused, in wide scopes with carve-outs.
- **Not reachable, and the gate should say so:** as-of (its own line, below). Without pg_textsearch a cut answer still ranks an arbitrary 5,000 of a common term's matches; that is a quality limit of the current design, not a speed one, and LIMITS should say it.
- **Disk at 10M:** about 66 GB today, about 67 GB after phase 1.

## Owner decisions (decided by this review, under the owner's standing pre-approval)
1. **Wing repartition: not now.** Phase 1 first. It is approved in advance as phase 2 on the trigger of §8, with its costs (a Stack move rewrites its passages; large Wings gain little).
2. **R2 gate wording: accepted.** "Search for now at 10M passages, 8 concurrent searches: p95 under 200 ms by words, by meaning and fused, in every scope class, query embedding reported apart; recall@10 at least 0.95 against exact search; fewer than 1 in 1,000 searches with a late lane; leakage v5 with 0 findings and K-S D under 0.1 on every route. As of: p95 under 3 s up to the cap; wider is refused at once." If a class still misses after phase 2, LIMITS states its measured figure and the gate names it as an exception; the figure is not hidden.
3. **As-of cap: 50,000 → 2,000 documents now**, then set by the bench to the largest size with p95 under 3 s.
4. **pg_textsearch residual: not accepted.** pg_textsearch is not used for proposals in R2. Hidden documents must not choose which passages a reader is shown.
5. **New, from §5:** in a cut answer on the "stop" route, the 5,000 passages kept for a common term are the first in storage order, not the lowest `chunk_id`s. Accepted: the choice was already arbitrary, it does not depend on hidden rows, and the answer is marked `truncated`.
