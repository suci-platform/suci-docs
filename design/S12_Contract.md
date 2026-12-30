# Sprint 12 contract: change feed, model cards, Library Exam, first external graph store, R2 gate

The lead reconciled this from two independent analyses (Fable and Opus), which read main at the end of S9. **Refreshed at the S11 gate ([S11_Gate.md](S11_Gate.md)) against suci-server main as pushed at the end of S11 (schema 0.23.0 in `SchemaFile`).** S10 and S11 are on main. S12 builds on:
- from S10: `publication_log` with `kind` and `card_id`, `OutboxCursor`, `llm_calls`, `LlmGateway`, `card_no`;
- from S11:
  - search with the R2 routes: the scope cover (`ScopeDocs`), `WordsLane` and `MeaningLane` (index routes only for a reader of every Library, whole, nothing denied; every other scope reads its own documents by key), `PlanGuard`, `LibrarySearch`;
  - in-server embedding (module `suci-embed`: `Embedder`, `OnnxEmbedder`; the worker is optional), `embed_models`;
  - the leakage gate: the order-balanced paired shift, two-sided, within max(0.5 ms, 2%), on copied worlds timed interleaved;
  - the 1M and 10M benches (`bench.sh --search`, `--leakage`), `docs/LIMITS.md` and `docs/SIZING.md`;
  - Windows portability, untested on Windows.

Builders follow [Builder_Rules.md](Builder_Rules.md).

S12 closes Release 2. At the gate (§6) the repositories are tagged `r2`.

**Rule for the whole sprint.** The feed, the exam reports and the plugin are new doors. Each answers only what the caller may read now, and nothing it returns may count, time or name what is hidden from it.

**Cut line.** If S10 or S11 carry over, they finish first. S12 is then cut in this order:
1. the live run of the external store on its real service, if that needs infrastructure the owner has not provided;
2. webhooks (the pull feed stays);
3. console screens beyond read-only.

**S12 is fuller since the S11 gate** (the search lane, §4a). If it does not fit, these go next, in this order, after the three above:

4. inline `lex` without positions (§4a item 2), to R3, with the per-passage word cost kept as a stated limit;
5. GIN-first words for carved scopes (§4a item 1), to R3: carved scopes over about 30,000 passages keep their S11 limits;
6. the AGE benchmark (§4), already below the line.

**Ruling at the owner's proposal (Fable agrees): the search rerun and its leakage gate run at 1M passages, not 10M.** The 10M quiet-host rerun moves to R3 and is no longer on this cut line or the never-cut list. Reasons and conditions are in §4a items 3, 4 and 6.

(The PDF carry-over is done: PDF text shipped in S11. The hosted-model adapter is out of S12 by the owner's decision: see §5.)

These are never cut: the pull feed, model cards, the Library Exam, the conformance kit and leakage suite against the external store, the 1M rerun with its leakage gate (§4a items 3 to 5), the 10M figures named in LIMITS as stated limits, and the R2 gate.

## Owner decisions
**Decided by the owner (after this contract was first written):**
- **Decision 1:** the generic **SPARQL plugin** (`PlanToSparql`), certified on Fuseki. Neo4j (`PlanToCypher`) comes first in R3.
- **Decision 2:** feed retention is **35 days**, configurable.
- **Decision 3:** a new **`model-validator`** role approves model cards.
- **Decision 6:** shredding on an external store is **allowed and documented**. Sūci deletes the graph, requires low log retention on the store, and records the limit in LIMITS.

Decisions 4 and 5 keep the lead's defaults.

The analysis follows.
1. **First external graph store.** The two analyses disagree.

   | | Fable recommends Neptune, as a generic SPARQL plugin | Opus recommends Neo4j |
   |---|---|---|
   | Why | `PlanToSparql` is already owed (S9 deferral), so one compiler serves Neptune and every SPARQL store. SPARQL semantics match the Jena oracle. Tested on Apache Jena Fuseki with no AWS. | It runs on-premises and on any cloud, which matters to EU and Canadian banks. It is testable locally with `neo4j-harness`. |
   | Cost | AWS only. Certifying on real Neptune needs an AWS account. | A second compiler (`PlanToCypher`). A quad-to-property-graph mapping. `neo4j-harness` is GPLv3 (test scope only, never shipped). Banks need Enterprise for HA. |

   Both: the Neo4j Java driver is Apache-2.0 and Neo4j Community is GPLv3 (both verified on the web); Sūci never bundles a GPL server.

   **The lead's default, if the owner does not choose:** a generic `sparql` plugin (`PlanToSparql`), certified on Fuseki in S12, with Neo4j (`PlanToCypher`) first in R3.
2. **Retention of the feed log:** keep everything (Fable) or 35 days (Opus). Default 35 days, configurable.
3. **Who approves model cards:** a new `model-validator` role (both analyses), not the existing `examiner`, which is the external Exam Room role and holds `content.read`.
4. **Webhooks in R2?** Default: built if time allows, below the cut line. Registering one is always maker-checker.
5. **Exam thresholds:** must a threshold miss block the `r2` tag? Default: leakage findings and non-determinism block; quality scores are reported, not blocking, in R2.
6. **Shredding on an external store:** the remote store's own logs and backups may keep plaintext after DROP GRAPH. Should external stores hold only NONE-protected (non-shreddable) tiers, or accept this with a LIMITS entry? Default: a LIMITS entry plus a required log-retention setting.

## 0. Foundation (one Opus builder, first)
- **Schema 0.23.0 → 0.24.0.**
  - `publication_log` gains `tx_id xid8`, `subject TEXT NULL` (an ontology IRI, card id or exam run id) and the new kinds below. Rows are written in the transaction of the change they describe.
  - New tables: `feed_subscriptions`, `feed_deliveries` (only rows in flight or dead), `model_cards`, `extraction_runs`, `exam_runs`.
  - Permissions `model.approve`, `exam.run`, `feed.manage`; role `model-validator`, which has no `content.read`.
  - Maker-checker kinds `model.card.approve`, `model.card.retire`, `feed.webhook.create`.
  - `work_queue` kinds `exam.run` and `feed.sweep`; `cache_epochs` row `models`.
  - `exam_runs.exam_kind` includes `T3_EXTRACT` (Fable, S12 exam ruling), so an LLM card can pass an exam of its own kind.
- **One horizon class.** The relay's snapshot-horizon read (`tx_id < pg_snapshot_xmin`, plus the contiguity barrier) becomes the one shared `OutboxCursor` (S10), used by the relay and the feed.
- **Plugin class loader fix.** Today the plugin loader's parent is the whole server class path (`GraphProviders.java:81`), so a plugin sees Netty, Jackson and the rest, contrary to its javadoc.
  - A filtering parent exposes only `com.ash.suci.graph.*`, the settings package and the JDK.
  - Test: a plugin carrying a conflicting Netty loads.
  - `graph.plugin-sha256` in `suci.yaml`: the server refuses a jar that does not match. The class loader isolates libraries, not trust: Java 25 has no security manager.
- **External-store plumbing.**
  - `OutboxOnlyWriter`: when `sameTransactionAsCatalog` is false, the Dock writes registry and outbox rows only. Today `GraphStores.writer()` throws (`GraphStores.java:44`).
  - One store instance shared by `GraphStores` and the relay (today the relay opens a second one).
  - `ScopedGraphReader` wraps any provider that is not same-transaction: `PgGraphScopes.expand` → `ValuesScopeRewriter` → the store. The plugin never sees a `Subtrees` rule. Today nothing in `src/main` calls either.
- **`suci-graph-kit` module.** The conformance cases and the Jena oracle move out of `suci-graph-pg/src/test` into a module parameterised by a `GraphStore` factory. PostgreSQL runs it unchanged.
- **`models.lock` v2** (Java reader in `suci-ml-client`, the same file the worker checks). Each entry has `role` (tier2, embed, llm), `source`, `revision`, `licence` and its evidence, `files` with SHA-256 (or, for a hosted LLM, `runtime{provider, model}` and no files), and `card{path, sha256}`.

## 1. Change feed (F-EVT-01). Fable owns the scope rule and gates the lane.
**Delivery.**
- `GET /api/v1/feed?cursor=&under=&kinds=&limit≤500&wait≤25s`: pull, long-poll, and the same endpoint as SSE. The MCP resource is `events`.
- No new infrastructure. Kafka and RabbitMQ come later as sinks reading this feed (the product document names them; deferred).

**Kinds, by audience,** so a reader never learns why something disappeared:
- **Reader** (`content.read`):
  - `volume.edition.changed {callNumber, from, to}`, where `to = null` means "you no longer see an Edition". Quarantine, shred, window close and supersession all look the same.
  - `ontology.published`.
- **Curator** (`content.curate` at the node): `edition.published`, `superseded`, `quarantined`, `released`, `held`, `unheld`, `shredded`, `window.opened`, `window.closed`.
- **Governance:**
  - `acl.changed` and `role.changed`, only to `audit.read` or `acl.manage` at the node;
  - `model.card.approved` and `exam.completed`, to `model.approve`.

**Window events.** A window boundary has no writing transaction. A sweeper under a lease writes the event, with the event's time set to the boundary, not the sweep.

**Visibility.**
- An event is delivered only if the subscriber could read its subject **as of the event and also now**:
  - a later grant does not back-fill history;
  - a later revocation hides the past;
  - auditors with `audit.read` follow the as-of rule alone;
  - `shredded` is judged just before the shred.
- For reader kinds, the reader's view must actually have changed: compare `reader_edition` before and after. A held or not-yet-effective Edition produces nothing until it shows.
- Agents are intersected with every active person behind them, at every call.

**Thin events.** The body holds only `eventId, kind, at, callNumber, editionNo`. No title, no text, no content hash: a hash allows confirmation attacks after a shred. Details come through the normal scoped API.

**No gaps, no counts.**
- `eventId = HMAC(subscription key, position)`.
- The cursor is opaque: AES-GCM over `{subscription, position, pending barrier}`, bound to the subscription.
- A page is `{events, cursor}` and nothing else: no `hasMore`, no lag, no total.
- Each call scans a **fixed window of positions** (default 5,000, or up to the horizon), scope-first on `ltree_path`. The work therefore depends on global volume, not on what is hidden from this caller.
- Long-poll replies are padded to the wait boundary.
- **Residual:** the global event rate can be estimated from response time. It is recorded in LIMITS, with an opt-in K-S probe.

**Order and delivery.**
- Total order by position; at-least-once; consumers deduplicate on `eventId`.
- Served only below the shared horizon, so a long transaction delays every subscriber and never makes one skip. Same LIMITS entry and metric as the relay.

**Retention and replay.**
- Replay from any cursor inside retention. A cursor older than that answers `410` with one sentence.
- `GET /feed/snapshot` pages through what the subscriber sees now. Its cursor is taken in the same REPEATABLE READ transaction.
- Pruning runs through one `SECURITY DEFINER` function; the table is otherwise append-only by trigger.

**Webhooks (below the cut line).**
- `Suci-Signature: t=…,v1=HMAC-SHA256(secret, t.body)`.
- Retries for 24 h, then DEAD, with a redeliver call. In order per subscription, under shard leases with fencing.
- An egress guard refuses private and link-local addresses unless allow-listed, follows no redirects and pins DNS.
- Registering one is maker-checker for people and agents alike; an agent's sponsor proposes.

**Load.** 200 Editions/s gives about 400 log rows/s. A pull answers in p95 under 150 ms at 50 subscribers (S12 bench).

## 2. Model cards (F-AI-04 basic)
**Storage.** `model_cards`, append-only, one row per (model, version):
- `kind` EXTRACT_T1 (the rule pack), EXTRACT_T2, EMBED, LLM;
- the lock entry and its SHA-256;
- intended use, out-of-scope use, limits, training-data statement, risk tier, owner, monitoring and human oversight (SR 11-7 / OSFI E-23 / EU AI Act fields);
- linked exam runs;
- state DRAFT → PROPOSED → APPROVED → RETIRED;
- `card_sha256` over canonical JSON.

Cards ship as files in suci-ml and are approved inside the bank's own installation.

**Approval.**
- `model.card.approve` through `admin_changes`: no self-approval, a stale basis is refused, and an agent and its sponsor count as one person.
- Approval needs a passing exam run on that exact hash.

**Links.**
- `extraction_runs(card_id, tier, model_card_id, models_lock_sha256, at)`: one row per Edition and tier, not per mention.
- `embed_models.model_card_id` and `llm_calls.model_card_id`.

**Gate.** In production, Tier 2, embedding and Tier 3 refuse to run on real documents unless the model's hash matches an APPROVED card. For a worker that is its reported lock hash. For in-server embedding (the default) it is the joined model's SHA-256, as pinned in `pieces.json` and `embed_models.sha256`: the checked-in multilingual-e5-small gets a card, and `OnnxEmbedder` embeds nothing in production without it. For the local LLM it is the GGUF's SHA-256. A held run shows on the Dock with one sentence. Old output keeps its old card; re-extract and re-embed are jobs.

**API and console.** `GET/POST /api/v1/models/cards`, `/{id}/versions`, `/{id}/propose`. The console screen `/library-exam` lists cards, their history and linked runs; approval goes through `/admin/approvals`.

## 3. Library Exam harness (suci-eval)
- **An exam** is YAML in `suci-eval/exams/`:
  - `id`, `version`, `kind` (T1_EXTRACT, T2_EXTRACT, SEARCH, LEAKAGE);
  - a corpus manifest (`exam-corpus.lock`, SHA-256 per file, from `suci-testdata/bank-of-example`);
  - items (gold spans and labels, or a query with a reader, an as-of date and expected Call Numbers);
  - thresholds.
- **Its own Library.** The corpus is acquired into a dedicated exam Library. The runner is a SERVICE principal with READ there only, so an exam never reads bank data.
- **Scores:**
  - precision, recall and F1 per label for Tier 1 and Tier 2 (exact span, plus IoU ≥ 0.5);
  - recall@k and nDCG@10 for search;
  - determinism hashes of Tier 1 and Tier 2 output across two runs;
  - **leakage:** every question is also asked by a reader who must see nothing, and any hit fails the exam.
- **Report.**
  - Canonical JSON plus markdown, signed with the Edition signer (ML-DSA-65 + Ed25519).
  - Stored in `exam_runs` with the exam, corpus and model-card hashes, and written to the feed as `exam.completed`.
  - Tier 3 runs from the replay cache or is marked a non-deterministic component.
- **Runs:**
  - CLI `suci-eval exam run` over HTTP, as the leakage suite does;
  - API job `POST /api/v1/exams/{id}/runs` (work kind `exam.run`), permission `exam.run` (`model-validator`, `compliance-officer`).
  - A report is all-or-nothing: a caller without READ on the whole exam Library sees no report.
- **Size:** grow the 12 scenarios to about 60, and add about 200 labelled spans (Haiku writes them, Sonnet checks them).

## 4. External graph store (owner decision 1)
Whichever store is chosen:
- **It reads only through `ScopedGraphReader`.** The plugin refuses a plan with no graph restriction; the kit proves no plan reaches it without one.
  - A hidden constant graph still costs a round trip, against `urn:suci:graph:nothing`.
  - `maxScopeGraphs` starts at 2,000 and is measured. Above it, the existing one-sentence refusal.
- **Remote error text is never passed on,** since it may quote data. Time limits are enforced on the client as well as by hint.
- **As-of.** Edition graphs are immutable, so as-of works through the expansion. As-of reads of DOMAIN graphs on an external store are refused with one sentence.
- **Writes** go through the relay, unchanged. Position and fencing token are updated with a condition on the token.
- **Shred** is confirmed only when the store's position is at or past the DropGraph position. Remote log retention is set low and recorded in LIMITS (owner decision 6).
- **Proof:**
  - `suci-graph-kit` and `GraphLeakageServerTest` both run with `graph.provider` set to the plugin;
  - a K-S timing test records the store's hidden-term and hub fan-out residual. The S9 residual returns on any store whose index is not graph-first.
- **Packaging:** its own module, assembled into `target/plugins/<name>/`, never on the server's class path. AWS SigV4 is signed by hand, to keep the AWS SDK out.

**SPARQL route (default):** `PlanToSparql` + the `sparql` plugin, certified on Fuseki. A Neptune run is one gated test, given an AWS account.

**Neo4j route:**
- `PlanToCypher`; statements become relationships carrying `g`, `cardNo` and `tx`; literals become nodes.
- Kit run with `neo4j-harness` in test scope, after checking that it runs on Java 25.

**AGE:** benchmarked against the chosen store only if the S10 10M bench misses its deep-path target. Below the cut line.

## 4a. Search carried from the S11 gate (s12-search, Opus; Fable gates)
The S11 rule holds: no route may rank, count or spend time on a row the reader cannot see. Each route change ships only after its own leakage run (the paired-shift gate at 1M, answers identical in both worlds, the planted-leak control firing).
1. **GIN-first words for carved scopes.** The Library's `GIN (lang_group, lex)` is read as a bitmap and ANDed with the scope's own rows (the cover's document keys); no per-row `lex` read. Its cost follows the term's matches in the whole Library, so the run must show that it does not follow what is hidden. Measured by hand in S11 on the agent class: 85 ms hot against 16.4 s.
2. **Inline `lex` for matching.** A stripped `tsvector` without positions, stored inline; the full `lex` is read only for the passages being scored. Its own leakage run.
3. **Rerun at 1M passages** (ruling above; it was a 10M rerun on a quiet host).
   - *Reason:* this machine is shared and has never been quiet; a 10M database is about 67 GB a copy; the gate needs two copies; a 10M run on a loaded, cold machine would measure the machine again, as the S11 run did.
   - What the rerun still carries, unchanged: plans recorded (`--profile`), the load noted per cell, 8 concurrent searches, and the query embedding (in-server), Card lookup, concept lane and audit line inside the timed path.
   - It covers every class the gate names: the reader of every Library, carved scopes up to about 30,000 passages, a carved scope over 30,000, and one over 400,000 (meaning only). The refusal over 2,000,000 is shown by a test at the threshold, since 1M cannot reach it.
   - The search set at 1M (about 3 GB) fits in memory here. The report still records the load, and a run that shared the machine with another build is repeated.
   - **10M stays in LIMITS as stated limits, with the S11 figures and the words "not shown at 10M":** 0.7–1.1 s shared and cold for one Stack and for the reader of every Library; 6–10 s for the agent class; as-of past the timeout from about 480 documents; 30 GB of RAM per 10M passages as a sum of sizes, not a run that fitted.
4. **The leakage gate at 1M**, on two copied worlds, for every route a carved reader can reach, GIN-first and inline `lex` included. The gate at 10M is not run in R2; LIMITS says so.
5. **HNSW recall on real embeddings.** A corpus embedded in-server (about 57 passages/s: 1M passages in about 5 hours), recall@10 against exact search at `ef_search` 200, 400 and 800, counted by ties as in `SearchBenchRecallTest`. The `ef_search` the server uses is set from it.
6. **As-of cap.** Set from the 1M rerun: the largest number of documents with p95 under 3 s at 1M. LIMITS states that the cap is measured at 1M, and gives the 10M figures beside it (80 documents 3.9 s; about 480 and more past the 10 s timeout). An as-of search that runs out of time is refused with one sentence, as today.
7. **Windows.** The owner tests on Windows; findings are fixed here. Every new script gets its `.cmd` twin and follows `.gitattributes`. The lake release that carries the Windows fixes is taken in the foundation.

**Rulings at the S12 lanes (Fable).** GIN-first words for carved scopes failed its leakage check at 100k (3.7 ms against 0.5 ms) and goes to R3 (cut line item 5): built, off by default, refused in production; the 1M gate covers the scope, stop and as-of routes. Inline `lex_terms` ships. Tier 3 floor per language as in Bundled_LLM.md; a decimal comma is accepted by the grounding check by passage language. The comparison (`op`) is scored only when given in R2; R3 asks for it and scores it.

**Owner decision (2026-12-29):** the R2 search bench and its leakage gate run at 10k passages, not 1M (embedding 1M real passages takes about 12 h on the owner's laptop). 1M and 10M are stated limits, not measured in R2; a larger run waits for a suitable host (R3).

**Ruling (Fable, 2026-12-29; owner: reach R3 soon, performance later):** a SHARED bench verdict passes gate check 2 at 10k, written into the item as "measured on a shared machine, 10k passages"; a missing or unknown verdict fails. Recall, 8 concurrent searches, the leakage gate, the as-of cap and under 3 s, and fused p95 (or named in LIMITS) still gate; the late-lane share and query-embedding p95 are recorded only under SHARED. No document claims past the measured scale: 1M and 30,000-passage carved scopes are unproven, and a quiet 1M run moves to R3/R4 on a suitable host.

## 5. Carried items
- **Hosted-model adapter for `LlmGateway`: postponed by the owner to a later sprint (not in R2).** Tier 3 runs on the local model only (Phi-4-mini-instruct 3.8B, fallback Granite 3.3 2B; about 4 GB together). The Library Exam gates them per language on recall, relation F1 and grounding rejects; below the floor, Granite 3.3 8B alone. **Speed, measured in S11 on CPU (12 threads, a loaded machine, so floors):** Phi-4-mini writes 18 tokens/s and reads 84; Granite 2B writes 20 and reads 106; a passage takes about 8 s. So Tier 3 and the exam's Tier 3 items run as a background batch, never while a reader waits, and the exam set is sized to that speed. Before pinning: the LICENSE at the pinned revision, our own GGUF conversion with a pinned llama.cpp commit (or the publisher's own), SHA-256 of source and GGUF, the chat template checked. Production keeps refusing `external`. The gateway's provider interface stays as it is, so the adapter can be added later without changing callers.
- **Hosted embedding and the hosted LLM adapter are S15** ([S12_Hosted_Embedding.md](S12_Hosted_Embedding.md)). In S12, `models.lock` v2 keeps `runtime{provider, model}` as a format only; nothing hosted runs.
- NOTICE entries for gRPC (Apache-2.0) and protobuf (BSD-3), if still missing.

## 6. R2 gate (Fable, last). Tag `r2` on one commit, from a fresh database built from the full schema file.
**Amended 2026-12-30: item 2 is restated and every timed figure is "deferred" in [R2 gate without benches](#r2-gate-without-benches), below. Where the two differ, that section rules.**

1. Leakage v6 (feed, cards, exams, the external store): 0 findings, and the planted-leak control fires.
2. Search for now at **1M passages**, 8 concurrent searches, the search tables and indexes in memory, query embedding reported apart:
   - p95 under 200 ms for a reader of every Library, and for carved scopes up to about 30,000 passages;
   - beyond that the stated limits, each with its measured figure: the per-passage costs, meaning only over 400,000 passages, refused over 2,000,000;
   - recall@10 at least 0.9 on real embeddings;
   - fewer than 1 search in 1,000 with a late lane, in the classes held to 200 ms;
   - the leakage gate (§4a item 4) with 0 findings on every route a carved reader can reach;
   - as of: p95 under 3 s up to the cap.

   A class that misses is named in LIMITS with its figure; a leakage finding blocks the tag.

   **10M is named in LIMITS, not gated:** its S11 figures (0.7–1.1 s shared and cold; agent class 6–10 s; as-of past the timeout from about 480 documents; unfiltered HNSW recall under 0.9 at `ef_search` 200 on synthetic vectors) stand as stated limits, with "200 ms p95 is shown at 1M only". The tag is blocked if LIMITS, SIZING or the release notes claim more than that.
3. Tier 1 and Tier 2 bit-identical across two runs and two worker counts.
4. Feed: no lost event over 1M positions with out-of-order commits; kill-and-resume replay shows duplicates only; a long transaction makes the feed wait and never skip.
5. Conformance kit and leakage green on PostgreSQL and the external store; its K-S result recorded.
6. Every model in use has an APPROVED card whose hash matches `models.lock`, with a signed exam report attached. A model swap without a card is refused.
7. Full Maven verify, console pytest, suci-ml and suci-testdata pytest green; LIMITS and CHANGELOG (Release 2) updated; test databases, buckets and volumes removed.

One script runs these checks and writes the gate report as a signed Library Exam report: the first one.

## R2 gate without benches

**Ruling (Fable, 2026-12-30), on the owner's decision of the same day: "defer all benches past r3 and continue".** No bench runs before the R3 tag. This replaces the SHARED ruling of 2026-12-29 for item 2 of §6: no bench verdict is read at all, so there is nothing to call SHARED, MISSING or UNKNOWN. It stands on top of the earlier decision that performance never gates in R2 or R3. The 10k bench never finished (one run, stopped six minutes in), so R2 holds no search figure of its own.

**What a bench is, for this ruling:** a run whose result is a time, a rate or a size (`bench.sh`, `search-bench-1m.sh`, `SearchBenchRun`, the feed load, the store-hops run, the K-S recordings). A test that asserts answers, plans, refusals or hashes is not a bench, however long it runs.

**`r2` closes on the seven items of §6, with item 2 restated and the timed halves of items 4 and 5 recorded as "deferred".** Every item still blocks. Evidence is a file the gate reads; a missing file is NOT_RUN and blocks like a failure.

| Item | Check that remains | Evidence |
|---|---|---|
| 1 | Leakage v6: 0 findings, every family's control fired | `leakage-v6.json` from `leakage-v6.sh` on the tag commit |
| 2a | **Recall, by exam.** The search exam on real in-server embeddings (`search-scenarios`, 56 questions): its thresholds met, and the reader who must see nothing gets no hit | the signed exam report in `exam_runs`, its hash in the gate report |
| 2b | **Recall of the index route, by test.** On the exam corpus embedded in-server, for the 56 questions: the top 10 of the index route (UNFILTERED, the server's default `ef_search` 200) against the top 10 of the exact route, recall@10 ≥ 0.9, counted by ties as `SearchBenchRecallTest` counts | surefire XML of the new `SearchGateServerTest#theIndexRouteFindsWhatTheExactRouteFinds`; a skipped test (no model folder) is NOT_RUN |
| 2c | **8 searches at once, by test.** Eight clients ask the 56 questions together as three readers (every Library, a carved scope, the reader who must see nothing): every answer equals the answer of the same search asked alone, no 5xx, no hit for the third reader, one audit line a search | surefire XML of `SearchGateServerTest#eightSearchesAtOnceAnswerAsOneAlone`. No time is asserted |
| 2d | **The leakage gate on the search routes, by test.** A carved reader never reaches an index route; hidden plants change no answer; every route reads by index under the guard; the planted leak is seen | surefire XML of `SearchRoutesLeakageTest` (its four tests) and `LeakageV6SearchTest`. A timing half that the machine could not judge is written into the item as "not judged: shared machine"; a missing result fails |
| 2e | **As of, by test.** The as-of rule and the refusal: an as-of search past its budget is refused with one sentence; the past is answered from the Editions of then | surefire XML of `SearchLimitsTest` and `AsOfReplayTest` |
| 2f | **The limits, by test.** Meaning only over 400,000 passages; refused one passage past 2,000,000; GIN-first refused in production | surefire XML of `SearchLimitsTest` |
| 2g | **No claim past the evidence.** LIMITS, SIZING and the Release 2 notes carry the five "deferred" lines below and state no search time, rate or recall figure as measured in R2 | `DocsClaims` over the three files |
| 3 | Tier 1 and Tier 2 bit-identical across two runs and two worker counts | `R2GateDeterminismTest`, unchanged |
| 4 | Feed: no lost event with out-of-order commits; kill-and-resume shows duplicates only; a long transaction waits and never skips | `R2GateFeedServerTest`, unchanged. The pull's p95 at 50 subscribers is "deferred" |
| 5 | Conformance kit and leakage green on PostgreSQL and the external store | the suites of `GateChecks.CONFORMANCE`. The store's K-S figure is "deferred" |
| 6 | Every model in use has an APPROVED card matching `models.lock`, with a signed exam report | `R2GateModelsServerTest`, unchanged |
| 7 | One full Maven verify, console pytest, suci-ml and suci-testdata pytest on the tag commit; LIMITS and CHANGELOG updated; test databases, buckets and volumes removed | as today. This one run also yields the surefire files of items 2 to 6 |

**Deferred, each a line in LIMITS** (the words are the gate's; `DocsClaims` looks for them):
1. "Search time (fused p95) is not measured in Release 2: deferred to the performance run after R3. The 200 ms target is a target."
2. "Late lanes and query-embedding time: deferred to the performance run after R3."
3. "As-of search under 3 s and its document cap: deferred. The cap stays at its default of 2,000 documents and is not a measured figure; a search that runs out of time is refused."
4. "Recall of the index route is shown on the exam corpus only (recall@10 ≥ 0.9 at `ef_search` 200); at 10k, 1M and 10M passages it is deferred, and `ef_search` stays at its default."
5. "The timing judgement of the search routes on two copied worlds at 10k passages: deferred to the quiet leakage run before the pilot (S18)."

The S11 figures at 1M and 10M stay in LIMITS as they are, under their own words (shared machine, cold). Nothing in R2 confirms or replaces them.

**What this ruling does not relax.** A leakage finding blocks the tag. Recall under 0.9 in 2b blocks. An answer that differs under concurrency blocks. A document that claims a measured figure blocks.

**What it costs, said plainly.** R2 is tagged with no search speed shown at any size by a finished R2 run, and with recall shown on a corpus of exam size, where an HNSW index is nearly exact. 2b is a guard against a broken index or cast, not a sizing figure. No bank may be given a sizing promise from R2 or R3; SIZING says so in its first paragraph.

**Work, one small lane (`s12-gate-nobench`, Sonnet; Fable reviews), on top of `s12-gate10k`:**
- `SearchGateServerTest` with the two tests of 2b and 2c (the model folder required, as `InServerEmbedServerTest`).
- `GateChecks.search` reads surefire XML and the three documents, and no bench folder; `SEARCH_PASSAGES`, `P95_MS`, `LATE` and `AS_OF_P95_MS` leave the item. `R2Gate.RULES` becomes "r2-gate/3" and names this section. `R2GateTest` gets fixtures for each of 2a to 2g, with NOT_RUN for a missing file.
- `DocsClaims`: requires the five lines; refuses a time, rate or recall figure dated to R2. Review item 5 of s12-gate10k (sizes just past 10k) is folded in.
- `r2-gate.sh` and its `.cmd` twin stop calling `search-bench-1m`. The bench scripts stay in the tree, unrun, for the performance run.
- LIMITS, SIZING and the CHANGELOG (Release 2) get the five lines.
- Review items 3, 4, 7 and 9 of s12-gate10k move to the performance run after R3; item 6 is done by the new rules string; items 1, 2 and 8 stand as written.

**The tag.** `r2` goes on the commit of main where this lane merges, from a fresh database built from the full schema file. That commit also carries S13 code (main is at 0.25.0): the Release 2 notes claim Release 2 only, and the open S13 review items belong to R3, not to this tag.

**After R3, owed by this ruling (the performance run):** the 10k bench with its verdict, then 1M on a suitable host: fused p95 by class, late lanes, the as-of cap, recall@10 at `ef_search` 200, 400 and 800 on real embeddings, the feed pull, the store's K-S figure. Until it runs, every one of them reads "deferred".

## 7. Lanes
| Lane | Model | Owns |
|---|---|---|
| s12-foundation (first) | Opus | §0. Sole editor of schema, `ServerConfiguration` and the sitemap |
| s12-feed | Opus; Fable owns the scope rule and gates | `app/feed/*`, cursor crypto, sweeper, webhooks |
| s12-cards | Sonnet; Haiku writes card and lock entries | `app/models/*`, change handlers, the model gate |
| s12-exam | Opus harness; Haiku items; Sonnet report | `suci-eval/exam/*`, CLI, job |
| s12-store | Opus; Fable gate | `PlanToSparql` or `PlanToCypher`, the plugin module |
| s12-search | Opus; Fable owns the leakage runs and gates | §4a: `app/search/*`, the search parts of the schema (through the foundation), `SearchBenchRun`, `SearchRoutesLeakageTest` |
| s12-console | Sonnet | `/feed`, `/library-exam` (read-only), cards in `/admin/approvals` |
| s12-leakage | Fable designs, Opus builds | v6 |
| s12-bench | Sonnet; Haiku generators | feed load, store hops |
| s12-gate (last) | Fable | §6 |

**Order:** foundation → feed ∥ cards ∥ store ∥ search → exam (needs cards) → leakage v6 → bench (the 1M rerun included) → gate.

**Risks:**
- The S11 carries (§4a): R2 is tagged with search speed and the leakage gate shown at 1M only. A bank sizing for 10M reads stated limits, not a measurement. This machine is shared, so even the 1M rerun records its load and is repeated if it was busy.
- GIN-first words may fail its leakage run; it then does not ship, and the S11 limits stand.
- The S10 carries the lead confirms in the sprint plan (Lens off, leakage v4 on three nodes, `eraseDerived`, Tier 3 network denial, the Tier 1 golden set).
- The feed is a new door with time and count channels.
- `PlanToSparql` must round-trip every plan node the kit uses.
- The size of a scope against a remote store's request limits.
- Feed volume of about 2.5 GB/day at full ingest.

**Deferred:**
- Kafka and RabbitMQ sinks;
- whichever store is not chosen;
- materialised Shelf graphs;
- DOMAIN as-of on external stores;
- Domain KG change events;
- per-event signatures (a per-subscriber hash chain would reveal hidden events, so completeness cannot be proved to a reader: stated in LIMITS);
- the 10M rerun on a quiet host where the search set fits in memory, with the leakage gate at 10M and an as-of cap for 10M (R3, when a suitable host exists: about 30 GB of RAM for the search set and room for two 67 GB copies);
- grounding rate (R3);
- the exam dashboard and release blocking on quality (R4).
