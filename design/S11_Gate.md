# Sprint 11 gate (Fable, read-only review)

**Date:** 2026-12-28. **Reviewed:** suci-server main (889 tests green as reported; no build was run here), `docs/LIMITS.md`, `docs/SIZING.md`, `CHANGELOG.md`, the S11 designs, the S11 to S13 contracts and the sprint plan. Code read: `app/search/` (`LibrarySearch`, `KeywordSearch`, `ScopeDocs`, `WordsLane`, `MeaningLane`, `Pad`, `EmbedConfiguration`), `PgReindex`, `PdfText`, and the leakage tests.

## Verdict: CLOSE WITH FIXES

The search that was built is safe by construction for carved scopes, and its tests say so. What blocks the close is one route that escapes that rule and several statements in the documents that are stale or read better than the measurements. Four fixes: one small code change, three document changes.

## Blockers (fix before S11 closes)

**B1. A Card too fine for keys still takes the old join route.** `KeywordSearch.planned` catches `ScopeDocs.TooFine` (more than 20,000 cover keys) and sets the cover to null; `WordsLane`, `MeaningLane`, `ScopeDocs.passages` and the as-of mapping then test each row's place in the tree. LIMITS itself says this route's time "follows the size of what it denies". It breaks the sprint rule and the R2 ruling ("carved scopes take by-construction routes only"), and no leakage probe times it.
- Fix: in `LibrarySearch.answer`, refuse a search (now and as of) whose scope has no cover, with one sentence that tells the reader to narrow it with `under`. Add a case to `SearchLimitsTest`. Replace the LIMITS sentence about the slow route with the refusal.
- The refusal depends only on the reader's own rule and the visible nodes the cover reads, so it reveals nothing hidden.

**B2. `docs/LIMITS.md`, "Search passages (S11)", describes routes that no longer exist and a leak that is closed.** A bank's reviewer reading it would conclude that a reader can sense hidden passages. Rewrite these bullets to the R2 routes:
- "How long a search takes…": the sub-bullets "The other routes have a residual…", "At 1M these residuals are far past the 5 ms bar…" and "So a reader can tell… This is open". Say instead: the index routes run only for a reader of every Library, whole, nothing denied; every other reader takes the routes that read only their own documents; the gate is the paired shift within max(0.5 ms, 2%). Keep the old figures only as history in "Search at scale".
- "Which 1,000, when a common term is cut" and "The words route's 50,000…": the 50,000 threshold and the stop route for "a larger scope" are gone.
- "Search by meaning is approximate past 80,000 passages…" and "Search by meaning always finds something": the filtered HNSW and the 80,000 bound are gone. Exact for every carved scope; HNSW only for the reader of everything.
- "One keyword path": drop "its proposal lane is built (Sprint 11 gate)"; pg_textsearch is not used in R2.
- The two bullets "A document is found by its title and its Volume's name…" contradict each other (renaming does not / does queue a re-index). Keep the second.

**B3. The 10M sentence in LIMITS ("Stated limits") and SIZING reads better than the figures.** "At 10M … shared and cold: 0.7–1.1 s" covers only one Stack and the reader of every Library. Add, in the same place:
- 200 ms p95 at 10M is **not shown**; it is measured at 1M only. The 30 GB per 10M passages figure is the sum of the search tables' and indexes' sizes, not a run in which they fitted.
- A carved scope between about 30,000 and 400,000 passages at 10M, cold: words p95 9.9 s and late in every search; fused p95 6 to 10 s (agent, 360,000 passages).
- As of: 80 documents p95 3.9 s; 480 and more went past the 10 s timeout. The stated cap of 2,000 documents with "p95 under 3 s" does not hold at 10M.
- Unfiltered HNSW recall@10 at 10M reached 0.9 only at `ef_search` 800 on synthetic vectors (0.93, counted by ties); the server uses 200.
- Check the date "2026-12-29" on the profile and the ruling in LIMITS and CHANGELOG: it is a day after this gate.

**B4. The sprint plan and the R2 gate line are stale.** `suchi-docs/product/Suci_Sprint_Plan.md`:
- S11 row: still "in progress … To do: leakage v5, benchmark, Fable gate", and it says "exact or HNSW route chosen from the reader's own scope" and "worker". Write what was built, and the carries below.
- "R2 gate: p95 < 200 ms at 10M chunks": replace with the stated limit (reader of every Library and carved scopes up to about 30,000 passages, on a host sized per SIZING, query embedding reported apart), to be shown at 10M in S12.

## Done (matches the contract or a recorded ruling)

- **Passages and index:** `catalog_chunks`, `chunk_index` (visible-now only, 16 hash partitions, scope keys on the rows), chunker, `index` step, sweeper, search-off switch.
- **Words:** GIN on `(lang_group, lex)` with frozen BM25 statistics, EN/FR/DE; statistics set through maker-checker. pg_textsearch installed, not used (ruling).
- **Meaning:** exact over `chunk_bits` with re-rank by `halfvec` for every carved scope; unfiltered HNSW only for `Scope.everything`. Filtered HNSW deleted. `MeaningLane.route` and `WordsLane.route` refuse an index route for a carved scope, and `aCarvedReaderNeverReachesAnIndexRoute` proves it.
- **Concepts:** Tier 1 terms plus one hop through `GraphQueries`, 150 ms wait. **Fusion:** RRF in whole numbers.
- **Limits in code:** `SMALL_CARVED` 20,000 (3 s budget), `MOST_WORDS` 400,000, `MOST_CARVED` 2,000,000, decided from the planned scope's own count, never from the clock (`SearchLimitsTest`).
- **Leakage:** `SearchRoutesLeakageTest` (copied worlds, interleaved, paired two-sided shift, plan shape incl. as-of, planted-leak control); `LeakageV5ServerTest` (REST and MCP, order, crowding, as-of with `recorded_at`, shred and search-off, agent intersection, Explorer guard, Domain KG, control); 1M `--leakage`: 9 of 9 probes pass.
- **Jobs:** embed, re-index (job and sweep), shred vacuum (fails closed when PostgreSQL kept rows).
- **PDF text** in a capped child JVM; scanned and encrypted files skipped with a reason.
- **Access Explorer:** one derivation for enforcement and explanation, 12,000 random cases equal; console page.
- **Surfaces:** `POST /api/v1/search`, MCP `search_catalog` through `LibrarySearch`, console `/search` and `/admin/access`; audit holds the query's hash, never its text.
- **In-server embedding:** multilingual-e5-small checked in as pieces, joined and SHA-256 verified, vectors bit-identical to the worker's on this machine, about 57 passages/s; the worker is optional; a failed load leaves words and concepts working.
- **Iceberg parity:** server lake tests run on both formats (`SuciServerIcebergTest`, `FactsServerIcebergTest`, `LakeParityTest`).
- **Windows portability** across the ten repositories, **untested on Windows** (stated in `docs/WINDOWS.md`).
- **Documents:** LIMITS, SIZING, WINDOWS, CHANGELOG; designs for search speed, in-server and hosted embedding.

## Carried to S12

| Item | Reason |
|---|---|
| Words for carved scopes through the GIN first (bitmap AND with the scope's own rows) | Measured by hand only; needs its own paired-shift leakage run before it may ship |
| Inline `lex` without positions for matching | The per-passage TOAST read is the main hot cost of words "scope" |
| 10M run on a quiet host where the search set fits in memory, plans recorded | Both 10M runs shared the machine and were cold; 200 ms at 10M is unproven |
| Leakage gate at 10M (or a written reason why 1M stands) | Not run: two 67 GB copies did not fit the time allowed |
| HNSW recall at 10M with real embeddings, and the `ef_search` to use | 0.9 reached only at 800 on synthetic vectors; in-server embedding now makes a real corpus possible |
| As-of cap set from a measured figure | 2,000 documents times out at 10M |
| Query embedding time inside the bench; Card lookup, concept lane and audit in the timed path | Left out of every S11 figure |
| Second embedding model through `search.model.set` | One model only in S11 (ruling) |
| Re-index progress report | Open work is visible only in `work_queue` |
| Windows test by the owner; lake Windows fixes reach suci-server with the next lake release | Not testable here |
| Embedding speed on a quiet machine | 57/s was taken at load 11–14 |
| S10 carries not closed by S11 (ingest rate, Lens off, leakage v4 on three nodes, `eraseDerived` caller, Tier 3 network denial, independent Tier 1 golden set, bulk load rate) | Not re-checked at this gate: the lead confirms each in the plan |

## Security rulings

| Note | Ruling |
|---|---|
| PDF child runs unsandboxed as the server's user; its jars are copied to temp | **Accept for R2.** LIMITS has "not a sandbox"; add that the jars are copied to a folder only the server's user may write, under `<suci.home>/tmp`, and are not checked again. **Carry** an OS-level confinement (separate user, seccomp or container) to the R3 hardening before the penetration test. |
| Vectors stored unsealed | **Accept.** LIMITS line exists. Add half a sentence: a vector can give back the gist of its passage, so for a sealed Edition the database holds something close to its text until shred; `search.index: off` is the answer for MNPI. |
| Plaintext gRPC to a remote worker refused in production | **Accept.** Refused at start unless `allow-plaintext-remote=true` (`EmbedConfiguration`). **Carry** TLS to the worker to R3; the default is in-server, so no passage leaves the server. |
| Re-index ELIGIBLE rule (`PgReindex`) | **Accept.** Published or released, never shredded, search not off, key active or the keyless Edition readers see now. It cannot bring back shredded text. LIMITS line exists (older keyless Editions). |
| K-S figure on the index route close to its bound | **Closed by construction.** Index routes exist only where nothing is hidden. LIMITS line exists: a reader missing one Library can tell that another exists. |
| `wordsSkipped` and the 2M refusal reveal scope size | **Accept.** The count is over `chunk_index_documents` by the reader's own cover keys, visible-now Editions only, against fixed thresholds; the everything reader is never counted. Nothing hidden enters it. B1 removes the one path where the count walked the tree. |
| 10M figures from a shared, loaded machine | **Fix now** in words (B3), **carry** the quiet rerun. |
| ONNX Runtime native code inside the server process | **Accept for R2 with a LIMITS line:** native code runs in the server's process, so a fault in it stops the node; its only input is token ids from our own tokenizer and a model file pinned by SHA-256; the native library is unpacked to `<suci.home>/tmp`. **Carry** to R3: an option to embed in a child process, and a check of the native library's hash. |

## Contract refresh before S12 starts: yes, both

**S12_Contract.md**
1. Header: it was written against main at the end of S9 ("nothing from S10 or S11 exists"). Rebase on S11 main: schema version, `Embedder` seam, `LibrarySearch`, the paired-shift gate.
2. §6 item 2, "Search p95 under 200 ms at 10M chunks": replace with the stated limits of B4, shown on a host sized per SIZING; add recall@10 at least 0.9 on real embeddings and the leakage gate at 10M.
3. New lane `s12-search` (Opus; Fable gate): GIN-first words for carved scopes with its own leakage run, inline `lex`, the as-of cap, the bench with query embedding inside. Put it in the order before the bench and the gate.
4. Model cards and the model gate: "the worker's reported lock hash" must also cover the in-server path (`pieces.json` and `embed_models.sha256`); a card for the checked-in multilingual-e5-small.
5. Local LLM: Phi-4-mini-instruct 3.8B, fallback Granite 3.3 2B, at 18–20 tokens/s written. Tier 3 and the Library Exam run as background batches; size the exam (items × languages) to that speed.
6. Hosted models: hosted LLM adapter and hosted embedding are both S15. `models.lock` v2 keeps `runtime{provider, model}` as a format only.
7. Library Exam `SEARCH` kind: uses the in-server embedder; recall counted by ties as in `SearchBenchRecallTest`.
8. Windows: every new script gets its `.cmd` twin, UTF-8 and the `.gitattributes` rules; the lake release that carries the Windows fixes is taken in the foundation.
9. Risks: replace "S10 and S11 carry-over" with the named carries above.

**S13_Contract.md**
1. Header: written against S10 ("S11 and S12, where present"). S11 search is on main, so `shelf=` on search and on `search_catalog` are no longer conditional.
2. `shelf=` on search: a Shelf narrows the scope, so the search is carved. It must go through the cover (members as document keys, inside the 20,000-key bound, refused beyond it) and takes the by-construction routes and the 400,000 and 2,000,000 thresholds on the intersected count.
3. "If K-S fails, the answer is padded to fixed buckets, as in S11": S11 ended on the paired two-sided shift within max(0.5 ms, 2%) on copied, interleaved worlds. Use that gate.
4. Cut line and dependencies: hosted embedding (S15) is not a dependency; the Shelf rules that exclude search results stay.
5. S14_Contract.md, in passing: Librarian chat v1 must assume the small local models and their measured speed.
