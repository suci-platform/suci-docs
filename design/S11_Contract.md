# Sprint 11 contract: hybrid search, chunks and embeddings, Iceberg parity, Access Explorer

The lead reconciled this from two independent analyses (Fable and Opus), each of which read the code at the S8 gate (0.17.2) and the S9 foundation (0.18.0). It builds on S10 (schema 0.19.0, `VisibleNow`, epoch caches, `ReaderSql.published`, `publication_log` with `kind` and `card_id`, `catalog_cards.card_no`). Builders follow [Builder_Rules.md](Builder_Rules.md).

**Rule for the whole sprint.** No search lane may rank, count, or spend time that depends on a row the reader cannot see. Answers carry ranks only: no totals, no scores, no elapsed time.

**Cut line.** If S10 carries over, the graph lane shrinks to one hop and the bench runs at 3M before 10M. Search, Access Explorer and leakage v5 are not cut.

## Owner decisions (approved by the owner, after this contract was first written)
1. **Embedding model:** `intfloat/multilingual-e5-small` (MIT, 384 dimensions, ONNX published upstream) is **approved**. Its approval is written into its model card in suci-ml, as GLiNER's was.
2. **BM25 engine:** `pg_textsearch` (Tiger Data) is **approved**. Its LICENSE file was read: it is the PostgreSQL License. It supports PostgreSQL 17–19, the README lists v1.6.1 as the newest version, and its setup puts it in `shared_preload_libraries`. So Sūci ships its own PostgreSQL image, `suci-platform/postgres:17` (`pgvector/pgvector:pg17` + pg_textsearch, version pinned). Where a bank's managed PostgreSQL lacks the extension, the built-in fallback runs (§3).
3. **PDF text is in S11** (§1a). Office formats stay deferred.

Rejected on licence: ParadeDB pg_search (AGPL-3.0) and VectorChord-bm25 (listed as AGPL-3.0). The product document's "e.g. ParadeDB pg_search" (`Suci_Product_Document.md:647`) is corrected.

## 0. Foundation (one Opus builder, first)
- **Schema 0.19.0 → 0.20.0.** The placeholder `catalog_chunks` and `chunk_vectors` are replaced:
  - **`catalog_chunks`** is the authoritative copy of every Edition's chunks, every state.
    - Columns: `chunk_id BIGINT IDENTITY`, `card_id`, `card_no`, `ordinal`, `kind` (TEXT, TABLE), `lang`, `heading`, `span_ref` (`char=s,e`, the same unit as `extractions`), `words`, `chunk_sha256`, `chunker_version`, `content` or `content_enc`.
    - Constraint: `UNIQUE (card_id, ordinal)`.
    - No `ltree_path` copy. A node move no longer rewrites chunk rows (`PgStacks.java:253` today).
  - **`chunk_index`** is the serving copy: **only the Editions a reader can see now**.
    - Partitioned `HASH (library_id)` into 16 partitions: fixed, so no runtime DDL. Partitioning per Library is a later option that needs the owner's OK.
    - Columns: `chunk_id`, `card_no`, `library_id`, `volume_node_id`, `lang`, `lex` (Java-analysed stems), `model_id`, `embedding halfvec(384)`, `window_to`.
    - It is maintained in the transactions of publish, supersede, quarantine, release and shred, and by a window sweeper. Hidden Editions are not in it at all.
  - **Model and statistics tables:** `embed_models`, plus `lex_stats_versions` and `lex_stats` (`stats_version, lang, stem, idf`, plus `avgdl`).
  - **Dock:** step `index`, between `route` and `publish`, already allowed by `saga_steps`. `work_queue` kinds `embed` and `shred-vacuum`.
  - **Epochs:** a new `cache_epochs` row, `search-config`.
  - **Permissions:** `access.explain` (admin, auditor and compliance-officer roles) and `search.manage`.
  - **Maker-checker kinds:** `search.stats.set` and `search.model.set`.
  - **Extension:** `CREATE EXTENSION pg_textsearch`, inside a guarded `DO` block, so the schema still builds where the extension is absent.
- **SPIs in `suci-query`:** `LexicalIndex`, `VectorIndex`, `GraphExpander` and `Fuser`.
- **`ml.proto` (append only):**
  - `EmbedRequest` adds `model_sha256`, `passages` and `kind` (QUERY|PASSAGE).
  - `EmbedResponse` adds `runtime` and `ids`.
- **PostgreSQL image:** `suci-platform/postgres:17`. The test database on 55432 moves to it.
- **Sitemap:** `/search` and `/admin/access` become S11; Access Explorer was planned for S17.

## 1. Chunking (Dock step `index`)
- **What it reads.** The exact decoded string Tier 1 read: strict UTF-8, no normalisation, Java char offsets. Spans from Tier 1 and Tier 2 map to chunks by overlap.
- **How it splits.** Pure Java with its own rules: no `BreakIterator`, because it varies between JDKs.
  - It follows Markdown structure: the heading path becomes `heading` ("A › B").
  - Each table is its own chunk, or row groups that repeat the header.
  - Paragraphs and lists are packed greedily to a target of **200 words** (a fixed regex word count), with a hard maximum of 320.
  - **No overlap,** so every character belongs to exactly one chunk.
  - Front matter is not chunked. The title and heading path are prepended to the embedding input only.
- **Language.** Front matter `lang`, else the Library setting, else `und`. No ML detection.
- **Determinism.** The step detail carries `chunksSha256` and `chunker_version`. Two runs, with any number of workers, give the same hash. Chunking is inside the bit-identical claim.
- **Off per subtree.** `search.index: off` (for MNPI Wings) makes no chunks at all; the Edition is then not searchable.
- **Storage and shred:**
  - **ENVELOPE Editions:** `content_enc` is AES-GCM under the Edition key, so crypto-shredding covers the text. Snippets decrypt only the hits returned.
  - **Protection NONE:** `content` is plaintext, as the Edition is.
  - **Derived plaintext:** stems (`lex`) and vectors must be searchable, so they are plaintext. The shred transaction deletes them, and the `shred-vacuum` job then runs `VACUUM (INDEX_CLEANUP ON)` on the partition.
  - WAL archives and backups keep plaintext until their own retention ends (LIMITS).
  - `eraseDerived` selects by `card_id`.
- **Receipts** cite `(edition_dn, ordinal, chunk_sha256)`, which is stable on re-run.

## 1a. PDF text (lane s11-pdf)
- **Library:** Apache PDFBox 3.0.8 (Apache-2.0, recorded in NOTICE), pinned in the parent pom.
- **What it does:** Tier 1 gains a deterministic PDF text reader. It reads the text layer page by page, in reading order (`setSortByPosition`), with fixed settings. Output: one decoded string, plus page boundaries kept as `page=n` alongside the `char=s,e` spans.
  - The text and spans are inside the bit-identical claim: the same PDF and PDFBox version give the same text.
  - The PDFBox version is part of the extractor version.
- **What it refuses:**
  - **Scanned PDFs** with no text layer are reported as skipped (`no text layer`). OCR is deferred.
  - **Encrypted PDFs** are reported as skipped (`encrypted`) and never decrypted.
  - **Attachments and JavaScript** are never run or extracted.
- **Limits:** page count and decoded size are capped (settings, with defaults in LIMITS). A PDF over a cap is skipped with that reason; it does not fail the saga.
- **Runs in:** the `extract` step, before chunking, so PDFs flow through Tier 1, Tier 2, facts and `index` like Markdown.
- **Tests:**
  - a small corpus of permissively licensed or generated PDFs in suci-testdata: multi-column, tables, non-Latin text, a scanned page, an encrypted file;
  - golden text hashes;
  - twice-run identity.

## 2. Embeddings (`work_queue` kind `embed`, after publish)
- **Model:** `multilingual-e5-small` (owner-approved), pinned by hash in `models.lock`.
  - Prefixes "query:" and "passage:", 512 tokens.
  - Fallback: `snowflake-arctic-embed-m-v2.0` (Apache-2.0, 768 dimensions, about 2.5× the CPU cost).
  - Not considered: bge-m3 (too slow on CPU), Jina v3 and EmbeddingGemma (licences).
- **Worker:** `embed_engine.py` in suci-ml under the GLiNER rules:
  - ONNX FP32;
  - `intra_op=1` per process for deterministic reductions;
  - parallelism by processes;
  - batches of 32.
  - Throughput is measured on a quiet machine and recorded.
- **Determinism:** vectors are L2-normalised, rounded to fp16, and stored once, never recomputed on read.
  - `vectorsSha256` and the CPU ISA flags are recorded (in `RuntimeFacts`).
  - **Embeddings are outside the Tier 1/2 bit-identical claim.** Their claim is "identical on the certified worker image".
- **Never blocks publish.** Until `embed` finishes, the Edition is searchable by words only.
- **Index:** HNSW on `halfvec(384)` with inner product (vectors are normalised).
  - Parameters: `m 16`, `ef_construction 64`, `hnsw.ef_search 100` (set with `SET LOCAL`).
  - One partial index per `model_id`. IVFFlat is rejected (it needs training, and its recall drifts).
- **Changing model:** rows for the new model are written alongside the old ones (`suci-admin search reindex --under`). The default switches through `search.model.set` (maker-checker).

## 3. Lexical (BM25 by proposal, then re-scored with frozen statistics)
- **Analysis in Java:** Lucene `analysis-common` used as a library (Apache-2.0, to verify) for EN, FR and DE stemming and folding; `und` gets folding only.
  - `lex` stores the stems under PostgreSQL's `simple` configuration, so every engine sees the same tokens.
  - A query is analysed in each configured language; each language is its own ranked list into fusion.
- **Proposal:** `PgTextsearchLexical` takes the top **C = 1000** candidates per list from the in-scope partitions.
- **Re-score:** Java re-scores the candidates with **BM25 over frozen, versioned statistics** (`k1 1.2`, `b 0.75`).
  - IDF comes from `lex_stats` and `avgdl` is a constant. An unknown stem gets the maximum IDF.
  - The final order therefore depends only on the query and the rows in scope, and it replays per `statsVersion`.
- **Where the statistics come from:**
  - a signed default pack per language in suci-packs;
  - or the installation builds its own from a subtree the owner chooses, readable by the whole installation (`suci-admin search stats build`, approved through `search.stats.set`).
- **Residual.** Once in-scope matches exceed C, which candidates are proposed still depends on hidden document frequency: pg_textsearch's statistics include hidden rows, as its README warns.
  - **The Fable gate decides whether this is acceptable.**
  - Either way, Wings marked `search.strict-stats` use the fallback, which ranks with frozen statistics only.
- **Fallback:** `TsvectorLexical`, a GIN index on `lex` plus the same Java scoring. It needs no extension, runs on any managed PostgreSQL, and has a lower scale limit (LIMITS).
- **Rejected:** a postings table in SQL (about 1.2–1.5 billion rows at 10M chunks). Embedded Lucene is deferred: a second per-node index of plaintext needs its own shred and its own confirm step.

## 4. Scoped retrieval
- **Pre-filter:** the reader's `CardScope` subtrees (allowed and not denied, as in `ScopeSql.under`) and partition pruning, over `chunk_index`, which holds visible-now Editions only.
- **Choosing the vector route:** decided only from the reader's own scope (in-scope chunk counts from per-card counts), never from hidden data.
  - **Exact:** at most 200k chunks in scope. An exact distance scan over the in-scope rows.
  - **Unfiltered HNSW:** the scope covers whole partitions, so there are no hidden rows to leak.
  - **Filtered HNSW:** everything else, with pgvector's iterative scan (`relaxed_order`, `max_scan_tuples 20000`), flagged and counted. This is a **timing residual**: the K-S test measures it, and if it fails, this route's latency is padded into fixed buckets.
  - Candidates from HNSW are re-ranked by exact distance, with ties broken on `chunk_id` (HNSW builds are not deterministic).
- **Confirm step (the leak boundary):** the final top-k are checked in one SQL statement with `ReaderSql.published` at the statement's `now()`, together with the head of `publication_log`. Any failure, or a log head past the index's applied position, re-runs the query on the exact path.
- **As-of** (`validAt` or `knownAt`): exact SQL over `catalog_chunks` with `reader_edition` for each in-scope Volume.
  - Capped at 50k Volumes in scope; beyond that, 400 "narrow with under".
  - Outside the 200 ms gate.
- **Agents:** the S9 `forReader` intersection.
- **Never returned:** totals, counts, scores, elapsed time. Only `truncated`, with `truncatedBy: BUDGET`.

## 5. Graph lane and fusion
- **Graph lane:**
  1. Entities in the query (Tier 1 dictionary, Tier 2 labels) map to concept IRIs.
  2. **One hop** in Domain KGs through `GraphQueries` (the single door, scoped). `hops=2` may be asked for.
  3. That gives the Editions whose slices or TERM extractions mention those concepts, and then their chunks by span overlap.
  4. Ranked by (hops, concept hits, `card_no`, ordinal).
  - It runs on SQL and does not need the Lens.
- **Fusion (RRF) in `suci-query`:**
  - k = 60, weights: lexical 1, vector 1, graph 0.5.
  - 100 candidates per list.
  - Computed in fixed list order with integer arithmetic.
  - Tie-break: fused score, then best single rank, then `chunk_id`.
  - At most 3 chunks per Edition by default (`perEdition ≤ 5`).
  - The lists run in parallel.

## 6. Surfaces
- **`POST /api/v1/search`** (the product document's `/catalog/search` is renamed to match).
  - The body is read through `Bodies.read`, at most 16 KiB: `{query ≤1000 chars, under?, validAt?, knownAt?, modes?, lang?, kg?, hops?, limit ≤50 (default 10), perEdition?, explain?}`.
  - Answer: `{hits:[{edition, cardId, volume, title, chunk:{ordinal, heading, span, snippet, highlights}, ranks?:{lexical, vector, graph}, via?:[iri]}], truncated, validAt, knownAt, statsVersion, embedModel, queryId}`.
  - Error envelope as in S9.
  - At most 4 concurrent searches per principal.
- **Audit:** `search.query` with the SHA-256 of the query, never its text. The audit in today's `LibraryCatalog.java:81` writes the text; that is fixed.
- **MCP `search_catalog` v2:** same name and old fields, plus `mode`, `validAt`, snippet and span. It replaces `PgCatalogSearch` and the Java post-filter.
- **Console `/search`** (Jinja, Drishti style):
  - results grouped by Edition;
  - an as-of picker;
  - lane ranks;
  - a "why" drawer.
  - The server decides everything.

## 7. Iceberg parity
- **Today:** the suci-lake kit already compares every case on every format and storage with its Delta answer: 73 cases, no declared gaps.
- **S11 adds kit cases** for the shapes suci-server writes:
  - `suci_editions` promoted columns;
  - `suci_facts` and `suci_tables`: ciphertext `doc`, dedupe key, decimals, nulls, an added promoted column, group commit of 200;
  - read at the recorded snapshot: what `LakeEditions.REF` `@<n>` means for Iceberg;
  - a foreign read with pyiceberg.
- **Server:** the lake tests run for both `delta` and `iceberg`:
  - `LakeEditionsTest`, `LakeObjectLockTest`, the lake audit, shred-unreadable and `LakeTables`.
  - The same 200 Editions give equal read-back and equal shred outcomes in both formats.
- **Deferred:** a JDBC or REST Iceberg catalog.

## 8. Access Explorer
- **Endpoints**, each with `validAt` and `knownAt`:
  - `GET /api/v1/access/why?principal&node|edition&permission` → `{decision, chains:[{via: DIRECT|GROUP|ROLE, groupPath, aclEventId|assignmentId, atNode, effect, permission, purpose, validFrom/To, txFrom/To, grantedBy, changeId}], deniedBy, agent:{sponsor, intersection}, principalActive, edition?:{state: HELD|QUARANTINED|SUPERSEDED|WINDOW|SHREDDED}}`.
  - `GET /api/v1/access/who?node&permission`: principals and groups, expandable, paged, capped at 1000.
  - `GET /api/v1/access/what?principal&permission&under`: the `CardScope` allowed and denied subtrees, each with its why.
- **One derivation.** `PgAccessControl` gains `derive()`, which returns the lines with their provenance. `scope()` and `covers` fold it, so the explanation cannot drift from enforcement. The access lane is the only editor of `PgAccessControl`.
  - Group walk: recursive over `group_members` with the same time predicate as enforcement, depth < 16, a cycle guard, shortest path.
- **Guard:**
  - `access.explain` is needed, covering the node asked about.
  - Outside the asker's scope the answer is the same 404 as for a node that does not exist.
  - Anyone may ask `/what` about themselves.
  - Every call is audited as privileged.
- **Caching:** "now" answers are cached by the `acl` and `library-card-scope` epochs; as-of answers are never cached.
- **Known limit:** as-of uses today's paths, because node moves are not replayed. Enforcement does the same.
- **Console:** `/admin/access`.

## 9. Benchmark on this machine (`suci-eval bench`, last)
- **Machine today:** 24 cores; 61 GB RAM with about 29 GB free; swap full (7 of 7 GB); 162 GB disk free (82% used).
- **Size:** about 40 GB at 10M chunks: about 10 GB text, 4 GB BM25, 8 GB halfvec, 10 GB HNSW, plus WAL.
- **Disk guard:** refuses to start below 80 GB free and aborts below 40 GB.
- **Database:** a dedicated bench container from the Sūci image (`shared_buffers` 12 GB), database `suci_bench`.
- **How it runs:** under `heavy.sh` and `nice`, staged 1M → 3M → 10M.
- **Corpus:**
  - 100k Editions through the real API, 20% superseded.
  - Then 100 chunks each by binary COPY: seeded Zipfian EN/FR/DE text.
  - 200k chunks really embedded (which also measures throughput). They are expanded to 10M by perturbing and mixing them, in about 2,000 clusters **correlated with Wing**: the hard case for filtered ANN.
- **Measured:**
  - p50/p95/p99 per scope class (0.1%, 10%, 90%, DENY-heavy, agent) with 8 clients, including the time to embed the query; "now" and as-of reported separately.
  - Recall@10 against exact search within scope.
  - The time to decrypt snippets for ENVELOPE hits.
  - K-S timing with planted hidden near-duplicates.
- **Cleanup:** the database, container volume and lake folder are removed. The figures go into LIMITS.

## Evidence for done
- **Leakage v5:** 0 findings, with the control detecting a planted leak. Its probes cover search over REST and MCP, IDF order (two planted visible documents), crowding, counts, as-of, shred, the agent intersection, the Explorer guard, and K-S on the vector routes.
- **Search speed:** p95 under 200 ms at 10M chunks for "now" searches, recorded in LIMITS.
- **Determinism:** `chunksSha256` is identical across two runs and different worker counts; `vectorsSha256` is identical on the certified image.
- **Explorer equals enforcement:** on 10k random (principal, node, as-of) cases over the R1 replay harness.
- **Lake parity:** the kit is green in both formats; the server lake tests are green on `delta` and `iceberg`.
- **Build:** full verify, console pytest and suci-ml pytest are green.

## Lanes
| Lane | Model | Owns |
|---|---|---|
| s11-foundation (first) | Opus | §0: schema, SPIs, proto append, image, step dispatch |
| s11-chunk | Opus | §1: `Chunker`, `IndexStep`, `PgChunks`, chunk_index maintenance and sweeper |
| s11-pdf | Opus | §1a: PDF text in Tier 1, test corpus |
| s11-embed | Opus (Haiku for the model pack and lock) | §2: suci-ml embed engine, `EmbedClient`, `embed` job, re-embed |
| s11-search | Opus; **Fable owns the scope rule and gates** | §3–§6: lexical, vector routes, confirm step, fusion, REST, MCP v2; retires `PgCatalogSearch` |
| s11-expand | Sonnet | §5 graph lane over `GraphQueries` |
| s11-access | Opus; Fable gate | §8; sole editor of `PgAccessControl` |
| s11-lake | Sonnet (Haiku writes the kit YAML) | §7 |
| s11-console | Sonnet | `/search`, `/admin/access` (the lead edits the sitemap) |
| s11-leakage | Fable designs, Opus builds | leakage v5 |
| s11-bench (last) | Sonnet (Haiku for generators) | §9 |

## Risks
- **pg_textsearch:** how mature it is, and whether it is offered on banks' managed PostgreSQL. The fallback engine covers its absence.
- **Memory:** HNSW indexes with 29 GB free, and swap already full.
- **S10 carry-over:** S11 needs `VisibleNow`, the epoch caches and `ReaderSql`.
- **Large moves:** moving a large Wing no longer rewrites chunk rows (paths are joined, not copied), but `rdf_graphs` still rewrites its paths in one transaction, which holds back the graph relay (`pg_snapshot_xmin`). Stated in LIMITS.
- **The IDF and HNSW-timing residuals** go to Fable's gate.

## Deferred
- Re-ranker (the `Rerank` RPC exists).
- Learned sparse retrieval.
- Language detection for queries.
- Facets and counts.
- Ontology query expansion.
- The Lucene provider.
- Partitions per Library or per ACL cell.
- Search receipts.
- ONNX in Java.
- A JDBC or REST Iceberg catalog.
- An access diff timeline.
- Office text (DOCX, XLSX, PPTX) and OCR of scanned PDFs.
- ColPali (R5).
