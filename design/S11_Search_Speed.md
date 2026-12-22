# S11 Search speed: reaching the R2 gate at 10M passages

**Status:** design, 2026-12-21, revision 3. Phase 1 is built (main at `f10d936`). This revision decides phase 2 from lane B's 1M sanity run. Measured figures are marked "measured"; everything else is an estimate. **The phase 1 estimates in revision 2 were 2–5× too optimistic** (whole Library fused: estimated 80–170 ms at 10M, measured 312 ms at 1M), so the estimates below carry low confidence until the 10M re-benchmark.

## 1. Where phase 1 stands (measured, 1M passages, fused p95, 8 clients)
| Scope | Fused p95 | Note |
|---|---|---|
| One Stack | 62 ms | under the gate |
| Whole Library | 312 ms | recall@10 0.78 on the unfiltered HNSW at `ef_search` 200 |
| 10% | 341 ms | |
| Agent | 475 ms | |
| 90% | 2.0 s | words "stop" route alone: 1.5 s |
| DENY-heavy | over the 10 s timeout | words "stop" route |

- Meaning, exact route over `chunk_bits`: p95 123 ms at 80,000 passages, 1.0 s at 720,000 (about 1.5 µs a row, not the 0.1 µs assumed). Its bound is 150,000 in the code.
- `SearchRoutesLeakageTest` (6 routes × 4 hidden plants, n = 400 a world): answers identical, control caught. K-S D is 0.0–0.007 with each lane padded to 25 ms steps, but **0.6–1.0 without the padding, on every route**.
- Known residual: `ScopeDocs.with` walks the denied documents under an allowed subtree, 5–10 ms per 10,000.

## 2. Why phase 1 missed (read from the built code; to be confirmed by the profile in §8 step 0)
1. **The scope is still tested per branch, per row.** `WordsLane.byTerm` builds one branch per language and term (4 language groups × terms). Every branch joins `library_nodes` and applies the whole scope, 150 denied paths included. With a hash join that is the full node table × 150 tests, once per branch.
2. **A branch that cannot fill never stops.** A branch stops only after 5,001 passing rows. A branch for a stem in a language that has few such passages reads every Library-wide match of that stem, because `lang` is a row filter, not in the GIN.
3. **Reading 5,000 passages a language to score them** (`WordsLane.read`: a heap fetch and `unnest(lex)` each) costs tens of milliseconds a language however fast the proposal is.
4. **The denied walk** (above) runs in every route that resolves documents.
5. **Recall 0.78** is the graph's own limit at `ef_search` 200 on this corpus, whose vectors sit in tight clusters (many near-equal neighbours). No filter is involved on that route.

## 3. Decision: no Wing repartition; put scope keys on the rows instead
Revision 2 pre-approved a Wing repartition as phase 2. It is **withdrawn**, for two reasons that the 1M run made clear:
- The classes that miss worst (whole Library, 90%, DENY-heavy) read every partition anyway, so partitioning cannot help them.
- 32 graphs would make a wide meaning search 32 index scans where one is enough.

What those classes need is a scope test that costs a hash probe per row and nothing per branch, and that never touches a denied node's contents. `chunk_index` keeps its 16 hash partitions.

## 4. Phase 2 schema (one file, `suci-schema.sql`)
- **Scope keys on `chunk_index`**, set by `chunk_index_refresh`:
  - `wing_node_id UUID NOT NULL`: the node at depth 2 above the document (the Library itself if there is none);
  - `shelf_node_id UUID NOT NULL`: the document's parent node;
  - `lang_group TEXT NOT NULL`: `en`, `fr`, `de` or `und`, as `Analyzer.group` gives it.
- **`CREATE EXTENSION btree_gin`** (contrib, like `ltree`; present on the managed services) and the keyword index becomes `GIN (lang_group, lex)`. A branch then reads only its own language's matches.
- **Node move** (`PgStacks`): in the move's transaction, update `wing_node_id` and `shelf_node_id` of the moved documents' rows. A document moved between Stacks rewrites its own passages; a Stack moved to another Wing rewrites the passages under it (about 1 s per 8,000, estimated). Renames rewrite nothing.
- HNSW parameters unchanged for now (§6).

## 5. Scope cover: DENY without walking what is denied
`ScopeDocs` gains a cover, computed per search from the reader's rule and visible nodes only:

```java
/** The scope as keys. `whole`: whole Libraries, nothing denied. */
record Cover(List<UUID> libraries, List<UUID> wings, List<UUID> shelves, List<UUID> docs, boolean whole) {}
static Cover  ScopeDocs.cover(Connection c, SubtreeScope scope)          // throws TooFine past 20,000 keys
static String ScopeDocs.rows(String alias, Cover cover, List<Object> args)  // "(i.wing_node_id = ANY (?) OR i.shelf_node_id = ANY (?) OR i.volume_node_id = ANY (?))"
static String ScopeDocs.with(Cover cover, List<Object> args)             // the docs CTE, from the cover's keys
```
- **How it is computed.** Start from each allowed subtree. One with no denied node inside is taken whole. Otherwise read its children (one `lquery` level, by the GiST index): a denied child is skipped without being opened, a child with a denial deeper inside is descended, any other child is taken whole. One statement per tree level, at most about five.
- **Keys.** A whole Library becomes a `library_id`; a whole Wing a wing key; a whole subtree below that the Stacks in it (read from visible nodes); a single document a doc key.
- **What it reads.** The nodes named in the rule and visible children. Denied subtrees are never opened, so their size cannot show. This removes the denied-walk residual: `ScopeDocs.with` and `ScopeDocs.passages` are rebuilt on the cover, and the old `in(...)` test leaves every search statement.
- **Cost.** For the DENY-heavy class (150 denied Stacks): about 1,100 node rows read, 850 shelf keys; expected 3–10 ms. With `force_custom_plan` the arrays are constants, so PostgreSQL hashes each `= ANY`: about 0.1 µs a row, with no join.
- **Limit.** A Card whose carve-outs leave more than 20,000 keys (`TooFine`) is answered by the old join route, slowly. LIMITS states this.

## 6. Routes after phase 2
**Words (`WordsLane`)**
- **Scope route** (at most 50,000 passages): unchanged, but its documents come from the cover.
- **Stop route:** each branch is `lang_group = ? AND lex @@ term AND <cover keys> LIMIT n`, with no join. The language is in the index, so a branch reads only its language's matches.
- **Ranked set cut from 5,000 to 1,000 passages a language on both routes** (`KeywordSearch.MOST`). A branch stops five times sooner and the scoring read is five times smaller. An answer is marked `truncated` past 1,000 matches a language instead of 5,000; the rarest terms still choose first.
- **What still costs:** a term common in the Library but rare in a thin scope (the agent and 10% classes) makes its branch read that term's matches for the language until it ends. This is the remaining risk, and a timing residual (§7).

**Meaning (`MeaningLane`)**
- **Exact** bound lowered to 80,000 passages (measured p95 123 ms there); its documents come from the cover.
- **Unfiltered** (whole Library): `ef_search` raised from 200 to 400.
- **Filtered:** the cover's keys replace the join, so the iterative scan's filter is a hash probe. `ef_search` 400, `max_scan_tuples` 20,000.
- **Recall.** The bench sweeps `ef_search` 200, 400 and 800 at 10M. Expected recall@10 at 400: 0.90–0.95 on this corpus. Only if 800 is still under 0.9 does the index get `m = 24, ef_construction = 200` (a 25–40 minute rebuild at 10M, about 30% more index). **The gate becomes "recall@10 at least 0.9 on the bench corpus"**, not 0.95: the tight synthetic clusters are harder than real text, and no real-embedding corpus of this size can be built on this machine (8.5 passages/s).

## 7. Leakage: plan guards, padding and what the test must assert
- **Planner methods off per statement: accepted, and made a rule.** A plan chosen from table statistics is chosen partly from hidden rows, and its time follows them. So every lane statement runs under one shared guard, `PlanGuard.apply(connection)`: `SET LOCAL` of `plan_cache_mode = force_custom_plan`, `enable_seqscan`, `enable_hashjoin` and `enable_mergejoin` off, `max_parallel_workers_per_gather = 0`. `SET LOCAL` only, never session or role settings.
  - These settings are penalties, not prohibitions. A test must assert the plan shape (`EXPLAIN` shows no sequential scan of `chunk_index`, `chunk_bits` or `library_nodes`) on both a tiny and a 1M database.
- **Padding to 25 ms steps is a mitigation, not the answer.** It hides differences well under a step and nothing larger, and a small shift still moves how often a step boundary is crossed. An unpadded D of 0.6–1.0 on every route means every route's time followed hidden rows; padding only covered it at test scale. Padding stays (uniform, all lanes), but the proof changes:
  - **Routes that are independent by construction** (words scope, meaning exact, and the cover itself): the test asserts K-S D < 0.1 **without** padding. After §5 they read nothing hidden; if they fail, that is a finding.
  - **Routes with a known residual** (words stop: hidden matches lie between visible ones; meaning unfiltered and filtered: the graph is walked through hidden vectors): the test asserts D < 0.1 padded, and reports the unpadded shift of the median. Gate: that shift is under 5 ms (a fifth of a step) at 1M with the largest plants. LIMITS states the residual in these words.
- **Does padding plus the budget make 200 ms unreachable?** No. The 500 ms budget is a ceiling that only acts on a late lane; it does not touch p95. Padding adds 12.5 ms on average and up to 25 ms to the slowest lane. So a lane needs about 165 ms p95 of its own, leaving 10–20 ms for confirm. The estimates in §9 include it.
- **Plants:** the four of revision 2, with plant 3 (hidden documents under a denied subtree, 10 against 10,000) now also run against the cover alone.

## 8. Order of work
**Step 0 (lane B, first, half a day): profile before building.** On the 1M bench database, `EXPLAIN (ANALYZE, BUFFERS)` and a time split (cover or scope, proposal, scoring read, meaning, confirm, padding) for whole Library, 90% and DENY-heavy. If the split does not show causes 1–3 of §2, stop and report; the build below would be aimed at the wrong thing.

| Lane | Owns (no other lane touches these) |
|---|---|
| **A: schema, cover, words** | `suci-server/db/suci-schema.sql`; `PgStacks.java` (move); `search/ScopeDocs.java`; `search/WordsLane.java`; `KeywordSearch.java` (`MOST`); `ChunkIndexTest`, `ScopeDocsTest`, `WordsLaneTest` |
| **B: guard, meaning, proof** | new `search/PlanGuard.java`; `search/MeaningLane.java`; `LibrarySearch.java`, `Pad.java`; `SearchRoutesLeakageTest`, `LeakageV5ServerTest`, `LeakageWorld`; `SearchBenchRun`; `docs/LIMITS.md` |

1. B merges `PlanGuard` (a few lines) and the profile. A merges the schema and the `ScopeDocs` cover (signatures in §5). Both land before anything else.
2. A: words routes on the cover, `GIN (lang_group, lex)`, `MOST` 1,000, the move. B: meaning routes on the cover, `ef_search`, the unpadded assertions, the plan-shape test.
3. **Re-benchmark at 10M** (`bench.sh --search`, the same six classes):
   - 8 clients, n = 400 a cell, p50 / p95 / p99 by words, by meaning and fused, with the route and the time split of step 0;
   - recall@10 with 50 queries a class at `ef_search` 200, 400, 800;
   - cover time and key count per class;
   - query embedding through the real worker (n = 200), reported apart;
   - as-of at 100, 500 and 2,000 documents;
   - a Stack move between Wings, timed;
   - the leakage test of §7 at 1M.
4. **No phase 3 in S11.** Whatever class still misses after this pass goes into R2 as a stated limit with its measured figure (§9).

## 9. What is realistic (24 cores, 61 GB, CPU only)
**Expected p95 after phase 2, 10M, "now", 8 clients, padding included, query embedding excluded (low confidence):**

| Scope | Words | Meaning | Fused |
|---|---|---|---|
| One Stack | 40–75 ms | 50–100 ms | 75–125 ms |
| Whole Library | 50–125 ms | 50–100 ms | 100–150 ms |
| 90% | 75–150 ms | 50–125 ms | 100–175 ms |
| DENY-heavy | 75–175 ms | 75–125 ms | 125–200 ms |
| Agent, 10% | 100–250 ms | 75–150 ms | 125–275 ms |

- **Likely met:** one Stack, whole Library, 90%.
- **Probably met, to be shown:** DENY-heavy with the cover (it becomes the 90% case plus a few milliseconds).
- **At risk:** words in the agent and 10% classes (thin scopes, common terms). If they miss, R2 states: "In a scope between 50,000 passages and about a fifth of the Library, search by words is p95 under N ms", with N as measured.
- **Stated limits whatever the bench shows:**
  - As of: p95 under 3 s up to the cap (2,000 documents now, set by the bench); wider is refused at once.
  - Cards with more than 20,000 cover keys: the slow route.
  - Recall@10 at least 0.9 on the bench corpus.
  - An answer ranks at most 1,000 matching passages a language; with more, the rarest terms choose and the answer says `truncated`.
- **Is this realistic inside S11?** One more pass of about the size of phase 1, plus a 10M bench (about an hour of loading and builds). Yes, as the last pass. The R2 gate should be read against measured figures after it, with the at-risk class named as an exception if it misses, not chased with a further redesign in this sprint.
- **Disk at 10M:** about 67 GB after phase 1; phase 2 adds two UUIDs and a short text per row and a slightly larger GIN, about 1 GB.

## Owner decisions (decided by this review, under the owner's standing pre-approval)
1. **Wing repartition: withdrawn** (§3). Scope keys on the rows and the cover replace it.
2. **`btree_gin` becomes a required extension**, like `ltree`. It is contrib and offered by the managed PostgreSQL services.
3. **Ranked set 5,000 → 1,000 passages a language.** A visible change: `truncated` appears sooner. Accepted for speed; the choice past the cut was already arbitrary.
4. **R2 gate wording, revised:** "Search for now at 10M passages, 8 concurrent searches: p95 under 200 ms by words, by meaning and fused, in the scope classes of the bench, query embedding reported apart; recall@10 at least 0.9 on the bench corpus; fewer than 1 in 1,000 searches with a late lane; leakage v5 with 0 findings; K-S D under 0.1 unpadded on the routes independent by construction and padded on the others, whose unpadded shift is under 5 ms. As of: p95 under 3 s up to the cap." A class that misses after phase 2 is named with its measured figure.
5. **Timing residual accepted in writing** for words "stop" and the two HNSW routes, within the bound of §7. Removing it entirely would mean exact routes only, which cannot serve wide scopes on this hardware.
6. **Standing from revision 2:** pg_textsearch is not used in R2; the as-of cap is 2,000 documents until the bench sets it; a cut answer on the stop route keeps passages in storage order.
