# Sprint 10 contract: facts, Tier 3 gateway, epoch caches, Graph Lens, WebGL explorer

The lead reconciled this from two independent analyses (Fable and Opus). It builds on the delivered S9 contract. Builders follow [Builder_Rules.md](Builder_Rules.md).

**Revision 1.** Fable and Opus reviewed this contract against the code (S8 gate at 0.17.2, S9 foundation at 0.18.0). Their findings are folded into the sections below; the list of changes is at the end, under "Revision 1 changes".

**Size.** Both analyses rate S10 at well over one sprint of work. The cut line is the **Graph Lens and the WebGL explorer**. They are built last, and the Lens ships **off by default** until its differential test is green at scale. Whatever does not finish carries into S11.

## 0. Foundation (one Opus builder, first)
- **Schema 0.18.x → 0.19.0:**
  - `facts` is replaced (it is an unused placeholder; columns in §1).
  - New Dock steps `facts`, `tables` and `extract3`.
  - The `llm_*` tables (§2).
  - New `cache_epochs` rows: `graph-bulk`, `llm-policy`, `kg-routes`.
  - **Statement-level triggers that bump `acl` and `library-card-scope`** on `library_acl_history`, `role_assignments`, `role_permissions`, `roles`, `group_members`, `access_keys`, `principals` (on a change to `active` or `sponsor`), `domain_kgs`, `domain_routes` and `llm_policies` (the last three bump their own epochs too). On `library_nodes` the trigger is **`AFTER UPDATE OF ltree_path` only, never on INSERT**: a new node inherits by path and changes nobody's scope, and a bump per upload would serialise ingest on the `cache_epochs` row. Today `PgAccessControl.grant`, `endGrant` and `assignRole` never bump, so the bumps move into the database.
  - A node move also bumps `graph-bulk`, because it rewrites `rdf_graphs.ltree_path` and with it the Lens's path cover.
  - Epochs are bumped in name order, so two transactions never deadlock on them. `bump_epoch` takes a row lock: a long SCIM transaction holds up other access changes until it commits (LIMITS).
  - One map in code lists every epoch and the tables it depends on. A test reads the map and proves that changing any listed table without an epoch bump in the same transaction is impossible.
  - **Ingest regression check:** 20k Editions ingest at ≥ 150/s with the triggers on.
  - `catalog_cards.card_no BIGINT GENERATED ALWAYS AS IDENTITY UNIQUE`: a dense number for bitmaps (`VisibleNow`, §3).
  - `publication_log` carries `kind` (PUBLISHED, RELEASED, QUARANTINED, SUPERSEDED, SHREDDED, WINDOW) and `card_id`, append-only, so S11 search and the S12 change feed read the same log.
  - Notify triggers:
    - `graph_outbox` → `pg_notify('suci_graph', position)`;
    - `edition_events` and `volume_windows` → `pg_notify('suci_visibility', volume)`, plus an append-only `publication_log(position, volume_node_id, tx_id)`.
  - Permissions `llm.use` and `llm.manage`. Maker-checker kinds `llm.policy.set` and `llm.budget.set`.
- **Code:**
  - **`ReaderSql.published(alias, validAt, knownAt)`** moves into `suci-persistence`. `ScopeSql` (where the rule is package-private today, `ScopeSql.java:54`), facts, tables and S11 search all use it. A test checks it is the only place in Java that writes `reader_edition(`. `PgCatalogSearch` holds a second copy today; S11 retires it.
  - **`DockStep` interface and dispatch.** Lanes add `FactsStep`, `TablesJob` and `Extract3Job` as their own files. Only the lead edits `DockService`, `ServerConfiguration`, `sitemap.yaml` and the schema.
  - Extract an `OutboxCursor` (contiguity and gap rules) from `GraphOutboxRelay`, shared by the relay and the Lens.
  - Interfaces `EpochClock`, `LensRouter` and `LlmGateway`.
  - Stub step `facts` in the saga; stub `work_queue` kinds `lake-tables` and `extract3` (they run after publish, and `publish` ends the saga, `DockService.java:40`).
  - Poms: RoaringBitmap (keep the lake's version), networknt json-schema-validator.
- **Bulk loader:** it bumps `graph-bulk`. It writes no outbox rows, and the Lens rebuilds when this epoch changes.

- **Carried from the S9 lane B gate: scope-first graph scans.**
  - **The residual.** A term used only in hidden graphs still costs index work before the scope filter discards it: 50,000 hidden uses measured K-S p = 6.8e-147 (`PgGraphTimingTest`, LIMITS).
  - **The fix.** The compiler drives every statement read from the reader's graphs: `scope ⋈ rdf_quads` on `g`. Indexes lead on `g`, e.g. `(g, p, s, o)` and `(g, p, o, s)` beside the existing ones; their size cost is measured and recorded.
  - **Done when:** the opt-in timing test passes at p > 0.01 and conformance is unchanged.
  - **Owner:** the foundation builder, who adds the indexes to the schema; the compiler change sits in the s10-epochs lane's area only if the foundation cannot finish it.

## 1. Facts as data, and document tables
- **PostgreSQL `facts`** is the serving copy. It is a projection: re-running Tier 1 or Tier 2 rebuilds it.
  - `recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()`, also on Tier 3 `extractions`. Tier 3 runs after publish, so its rows are filtered `recorded_at <= knownAt`; otherwise an as-of read before the Tier 3 run would show them. A Tier 3 re-run appends a new generation and never replaces rows.
  - Key: `card_id, tier, ordinal`.
  - `kind`: AMOUNT, RATIO, PERCENT, THRESHOLD, LIMIT, DATE, DURATION, COUNT, QUANTITY.
  - `subject_iri` and `concept_iri`.
  - `op`: `= < <= > >= between approx`.
  - `value NUMERIC`, `value_hi`, `value_text` (exactly as written), `value_date`.
  - `unit_ucum` and `currency` (`^[A-Z]{3}$`). Never both.
  - `as_of` and `as_of_basis` (DOCUMENT or EDITION_EFFECTIVE).
  - `span_ref`, `table_ref` (`t=,r=,c=`), `extractor` (tier 1 version, tier 2 fingerprint or llm `call_id`) and `confidence`.
  - Indexes `(concept_iri, currency)`, `(kind, currency, value)` and `card_id`.
- **No unit or currency conversion at write.** Normalising within one dimension happens at read time, from a versioned table.
- **Tier 1 `Quantities`** stays deterministic and covered by the bit-identical claim. It adds:
  - percentages and basis points;
  - operators ("at least", "not exceed", "≥");
  - durations, as-of phrases, ISO and long dates;
  - typed Markdown table cells with predicates derived from the headers.
  - The new quantities are **facts rows only**. `extractions.kind` keeps `AMOUNT` for Tier 1 and gains `FACT` and `RELATION` for Tier 3.
- **Dock step `facts`** runs after `extract2` and before `validate`. It writes the facts rows and the slice `urn:kg:facts/<cardId>`: `suci:Quantity` with `qudt:numericValue`, `suci:unitUcum`, `suci:currency`, `suci:op`, `suci:span` and PROV. A closed `suci:FactShape` checks it. The slice is scoped by `card_id`, like S9's slices. `urn:kg:facts/<cardId>` and `urn:kg:tier3/<cardId>` are DOMAIN graphs with no KG and a required card, exactly like S9's `urn:kg:mentions/<cardId>`; the slugs `facts` and `tier3` are reserved with `mentions`, and S9's derivation trigger learns the two prefixes.
- **Reads:**
  - `GET /api/v1/facts?concept=&currency=&min=&max=&under=&validAt=&knownAt=`, using `ReaderSql.published`. There is no second publication rule.
  - `GET /api/v1/editions/{id}/tables[/{n}]?format=json|csv`, under the Edition's read rules.
  - Counts never include hidden rows.
- **Lake copies,** for the bank's own engines: `suci_facts` and `suci_tables` per Library (one row per table row).
  - Written by `LakeTables` (shares a helper with `LakeEditions`) in the `work_queue` kind `lake-tables`, **after publish, never blocking it**, so a held Edition never reaches a lake that outside engines read. It appends through `LakeEditions`' group commit (≤ 200 per commit), with dedupe key `(card_id, table_ordinal, row_index)`.
  - It writes in `lake.format`, Delta or Iceberg, as `LakeEditions` already does. S11 adds the kit cases.
  - For ENVELOPE Editions the `doc` payload is AES-GCM ciphertext under the Edition key, so shredding covers it, and **no value column is promoted, only keys**. Only Editions with protection NONE are readable by outside engines. Outside engines bypass Sūci's scope; this is documented as governed by the bank.
- **Shredding.** `PgEditionKeys.eraseDerived` already deletes extractions, facts, chunks and vectors (S8 gate). S10 extends it to the new `facts` columns and `llm_calls` payloads; the lake copies are ciphertext. It must select by `card_id`, not only by `key_id`: Editions with protection NONE have no key and must be purged too. `rdf_terms` GC follows the S9 addendum.

## 2. Tier 3 gateway (`suci-llm`)
- **Provider SPI.** `LlmProvider.complete(req)` and `info()`. Adapters:
  - **OpenAI-compatible HTTP**, for vLLM, llama.cpp server, Ollama and Azure OpenAI. This is the air-gapped default.
  - **Stub**, for tests.
  - Providers are defined in configuration, each with a residency class: `local`, `bank-cloud` or `external`.
  - **No model weights are shipped.** One local open-weight model with a permissive licence is certified and recorded in `models.lock`; the owner confirms it.
- **Policy.** `llm_policies` is bitemporal by `scope_path`, and the nearest policy wins.
  - **Off by default.** The policy sets the maximum residency class, which defaults to `local`.
  - An MNPI Wing set to off cannot be overridden lower in the tree. ENVELOPE and personal-data Editions may use `local` only.
  - Widening a policy goes through maker-checker; narrowing applies at once.
  - The production profile refuses `external` unless a signed setting allows it.
- **Redaction** for any provider that is not local: Tier 1 identifiers and Tier 2 PERSON mentions become placeholders `⟦E1⟧`. The redaction map is kept in memory only.
- **Output checks:**
  - The model must answer in a JSON Schema derived from the bound shapes.
  - **Span grounding:** every item must quote a span found verbatim in the passage, and its value must appear in that span; anything else is dropped.
  - Prompts use a fixed template with delimiters. The model gets no tools.
- **Budgets:**
  - Tables `llm_budgets`, `llm_budget_usage` and the append-only `llm_ledger`.
  - Budget is reserved before any network call (conditional UPDATE on every budget that covers the request, in `budget_id` order), then settled with actual usage or released. A sweeper releases expired reservations.
  - The tightest budget wins. An exhausted budget answers 429 with the reset time.
  - Dock usage is charged to the subtree.
- **Evidence:** `llm_calls` records provider, model and its digest or version, `prompt_id`, prompt/schema/request/response SHA-256, parameters, tokens, cost, residency, attempt and status (`OK|POLICY|OVER_BUDGET|INVALID_OUTPUT|TIMEOUT|PROVIDER_ERROR`). Prompt and response text are stored encrypted under the Edition key for ENVELOPE Editions. For protection NONE (no key, schema `:416`) they are stored in plaintext, as the Edition itself is, and `eraseDerived` deletes them. `llm_prompts` holds the versioned templates.
- **Replay cache** keyed by (`card_id`, model digest, template hash, parameters, input hash). Nothing is replayed across Editions: a hit from another Edition would reveal that the passage exists there. For ENVELOPE Editions `request_sha256` is an HMAC under the Edition key. A re-run replays the recorded answer. A cache miss on re-run is recorded as a new generation, never a silent replacement. Calls use temperature 0, and a seed where the provider supports one.
- **Tier 3 is excluded from the bit-identical claim.** The claim for Tier 3 is "replayable from the record".
- **Resilience:** connect timeout 5 s, request timeout 60 s, 3 attempts with backoff and jitter, Retry-After honoured, a circuit breaker and a semaphore per provider.
- **Invocation:**
  - On demand: `POST /api/v1/editions/{id}/extract3`, with `llm.use`.
  - `work_queue` kind `extract3`, off by default and enabled per subtree. It runs **after publish and never blocks it**.
  - Output goes to `extractions(tier 3)`, facts rows with tier 3, and the slice `urn:kg:tier3/<cardId>`.

## 3. Epoch caches (`EpochClock`, `EpochCache`)
- **Listener.** One dedicated, non-pooled connection: `LISTEN suci_epoch` first, then read all epochs. It reloads on reconnect, and while disconnected every cache is bypassed (fail closed).
- **Correctness rule.** Each request runs `SELECT cache_name, epoch, now() FROM cache_epochs` **before** any cached value is computed or used. A new entry is tagged with that earlier read, never with a later one: otherwise a scope computed before a revocation could carry the new epoch. **Any mismatch discards the entry.** NOTIFY is only a fast path, so a revocation never waits for a notification. Entries also expire at `validUntil`, the next bitemporal boundary of the principal and of every group and role it reaches, compared with that database `now()`, never the JVM clock.
- **`VisibleNow`** is its own component in this lane, not part of the Lens: a Roaring bitmap over `card_no` of the Editions a reader sees now (published, not held, not quarantined, not superseded, inside their windows). `publication_log` feeds it, the next window boundary waits in a priority queue, and it recomputes fully every 10 minutes. The Lens and S11 search both use it. `EpochCache` also serves `CardScope` to callers outside the graph (search, Access Explorer).
- **Caches:**
  - CardScope at now;
  - `GraphScopes.forReader`, including the agent intersection;
  - entitlements and roles;
  - ontology bindings;
  - the LLM policy;
  - the Lens path cover.
  As-of requests are never cached.
- **Leakage suite v4, run while epochs change:**
  - Three nodes on one PostgreSQL. Mutators narrow access: end a grant, add a DENY, remove a group member, move a node out of the subtree, revoke a key, quarantine, shred, let a window expire, remove a KG route.
  - Probers on the other nodes hit REST, MCP, SQL and Lens continuously.
  - Rule: a probe sent after a mutation's response must not see the data. Widening changes must appear within 2 s.
  - Faults injected: the listener connection terminated, and NOTIFY delayed.
  - Control: with the per-request check disabled, the suite must find leaks.
  - A probe pins today's catalog search (`LibraryCatalog.java:62`, a 10× over-fetch filtered in Java, which can return fewer than `limit` when hidden hits rank above visible ones). S11 replaces that search, and the probe then expects the new behaviour.
  - Runs after facts, llm and explorer merge, and before the benchmark.

## 4. Graph Lens (`suci-graph-lens`; ships off by default)
- **Snapshot.**
  - Dense vertex ordinals over `term_id`.
  - Forward and reverse CSR: `off`, `dst`, `pred` (a dictionary of predicates) and `graph`.
  - Object edges only. Literals and labels stay in SQL.
  - Graph ordinals are ordered by `(ltree_path, graph_id)`.
  - Off-heap memory, with a ceiling (`max-memory-mb`, default 2048). Above it the Lens disables itself and reports this in `/health`.
- **Build** in the background at start: a parallel binary COPY inside one REPEATABLE READ transaction, which also records the outbox replay start.
- **Updates.**
  - The `OutboxCursor` feeds per-graph reloads into an overlay. A DROP only clears a bit. The overlay is compacted once it passes 5%.
  - `publication_log` recomputes `visibleNow` for the affected volumes.
  - The next window boundary is kept in a priority queue, with a full recompute every 10 minutes.
  - A change to `graph-bulk` triggers a full rebuild.
- **Scope.** `pathCover` (each allowed or denied subtree is one contiguous range of graph ordinals) ∧ `visibleNow` ∧ the tier/KG mask. The path cover is cached per epoch.
- **Confirm step.** This is the leak boundary, and it does not depend on how fresh the Lens is. Every Lens answer returns the graphs it used. `GraphQueries` checks them in one SQL statement at the statement's `now()`; that statement also reads the heads of `graph_outbox` and `publication_log`. If either is past the position the Lens has applied, or any check fails, the query re-runs in SQL. This catches in-scope graphs the Lens missed as well as graphs it should not have used.
- **Routing** is decided from the request's shape only, never from the data. The Lens answers only when all of these hold:
  - the request is "now" (no `validAt` or `knownAt`);
  - the Lens is ready, its lag is under 2 s, and the request's read-your-writes position has been applied;
  - the shape is an anchored path on one constant or a neighbourhood of 2–3 hops. (Shortest path and LOD summaries on the Lens are deferred; SQL serves them.)
  Everything else, including every as-of query, SPARQL text, `POST /graph/query` and MCP, goes to SQL.
- **Answers are byte-equal to SQL,** including order and the `truncated` flag, whenever the Lens answers. During ingest the confirm step sends the query to SQL instead, so the claim holds without needing the Lens to be current.

## 5. WebGL explorer
- **Libraries:** sigma.js v3, graphology, and ForceAtlas2 in a web worker. All are MIT; verify each and record it in NOTICE. They are **vendored** into suci-ui (no CDN; air-gapped) and styled like the Drishti console.
  - Moving a WebGL renderer into `drishti-graph-core` is a later option and needs the owner's OK in Drishti.
- **Server:**
  - `GET /api/v1/graph/neighbourhood?iri&hops≤3&limit≤2000&under` answers `{nodes:[{iri,label,types,degreeInScope}], edges, groups:[{groupId,type,count}], truncated, next}`.
  - `GET /api/v1/graph/expand?iri&group&cursor`.
  - LOD: above 300 nodes, leaves are grouped by `rdf:type`. **All counts are in scope.**
- **Console:** the BFF proxies; the JavaScript only renders.
- **The explorer does not wait for the Lens.** Its endpoints run on SQL through `GraphQueries`; only the Lens sits behind the cut line.

## 6. Benchmark (`suci-eval bench`, last)
- **Synthetic bank KG:** 10M vertices, about 40M quads, 100k Edition graphs and their slices, 1,000 Wings.
- **Measured:**
  - load rate;
  - 1–3 hop and path p50/p95/p99, SQL against Lens, under random principals;
  - Lens build time, memory and publish-to-Lens lag;
  - epoch propagation across 3 nodes;
  - gateway overhead;
  - facts query latency.
- **The chunk corpus and the 10M-chunk search p95 are both S11.** The chunk shape is decided there.
- **Runs** under `heavy.sh`, under `nice`, with a disk guard (about 13 GB), and its data is cleaned up afterwards.

## Evidence for done
- **Leakage v4:** 0 findings, with listener kills and NOTIFY delays injected, and the control detecting leaks. New probes cover facts, tables, Tier 3 output, neighbourhood degrees and groups.
- **Lens equals SQL:** at least 160 conformance cases plus 10,000 random (scope, path) cases, byte-equal, including during ingest. **K-S timing:** a hidden anchor against a nonexistent one, and a confirm-fallback answer against none.
- **Facts:** two runs give the same `factsSha256`. A golden set of at least 300 quantities, with Tier 1 precision ≥ 0.98 and recall recorded.
- **Shredding:** canary strings planted in a shredded Edition are absent from a `pg_dump` of every table and from the lake files, and the lake cells are unreadable. WAL archives and backups are a residual stated in LIMITS.
- **Epochs:** the 20k-Edition ingest check at ≥ 150/s with the triggers on; the latency cost of failing closed while the listener is down, measured; the epoch bump inside the same transaction, proven for a SCIM bulk change.
- **Tier 3:**
  - fully offline against a local stub, with the network denied;
  - zero bytes leave a subtree set to `local` only;
  - 50 concurrent calls on 3 nodes never overspend;
  - a re-run replays from the cache;
  - an injection corpus produces no output outside the schema.
- **Benchmark figures** recorded in `LIMITS.md`.
- **Build:** full verify and pytest green.

## Lanes
| Lane | Model | Owns |
|---|---|---|
| s10-foundation (first) | Opus | §0 |
| s10-facts | Opus | §1 |
| s10-llm | Opus | §2 |
| s10-epochs | Opus; Fable gate | §3 |
| s10-lens | Opus; Fable review | §4, after s10-epochs |
| s10-explorer | Sonnet | §5; does not wait for the Lens |
| s10-bench | Sonnet | §6, after the merges |

## Deferred
- The Anthropic adapter (S12). OpenAI-compatible plus Stub prove the SPI, and production refuses `external` anyway. Other cloud adapters later.
- Shortest path and LOD shapes on the Lens.
- Currency and unit conversion.
- Tier 3 backfill.
- Lens as-of, SPARQL on the Lens, Lens persistence, Lens partitioning.
- LOD by community detection.
- Tables from PDF and Office files.
- The budgets screen.
- Numeric Semantic Diff (S15).
- Iceberg kit cases for `suci_facts` and `suci_tables` (S11). The writer itself follows `lake.format` from S10.

## Revision 1 changes
Blockers:
- **Epoch tagging.** Epochs and the database `now()` are read before anything is computed, and entries are tagged with that read (§3). Fable.
- **Tier 3 and as-of.** `recorded_at` on `facts` and Tier 3 `extractions`, so as-of reads do not show later Tier 3 output (§1). Fable.
- **Trigger on new nodes.** The `library_nodes` trigger fires on path updates only, never on INSERT (§0). Opus.

Should-fix:
- **Epoch triggers.** More tables bump the epochs, the map test covers them all, epochs are bumped in name order, and a node move bumps `graph-bulk`.
- **One rule for published Editions.** `ReaderSql.published` replaces the separate copies.
- **Lanes do not collide.** `DockStep` dispatch, with the lead owning the shared files.
- **After-publish work.** `lake-tables` and `extract3` are `work_queue` kinds, not saga steps.
- **Lake copies.** ENVELOPE Editions promote keys only. `lake.format` is respected.
- **Built-in slices.** The `facts` and `tier3` slices follow the mentions pattern.
- **Tier 3 records.** Plaintext storage for protection NONE. The replay cache is per Edition.
- **Shred.** It selects by `card_id`.
- **Lens confirm.** The confirm step also checks the log heads.
- **For S11.** `VisibleNow` becomes a separate component; `publication_log` gets `kind` and `card_id`; `card_no` added.
- **Cut.** The chunk corpus moves to S11.

Cuts:
- The Anthropic adapter, to S12.
- Shortest path and LOD on the Lens.

Evidence:
- K-S definitions.
- The canary test for shredding.
- The precision floor for Tier 1.
- The ingest regression check.

## Carried from the S9 gate (Fable)
These go to the foundation builder unless a lane is named.
- **Mention slices in the leakage world (gate 8).**
  - Add Tier 2 mention slices of held, superseded and shredded Editions to the leakage world, probed over REST, MCP and paths.
  - Add a `mentions` graph selector, and exclude mentions from the default selection so they stop mixing with Tier A.
  - Mentions are written before `validate`. Either move the write after it, or prove that a held or rejected Edition's mentions are never read.
  - Lane: s10-facts.
- **Shred during a bulk load (gate 9).** Today a shred waits behind the bulk loader's shared term lock while holding the key row, so Dock graph writes queue behind it. The fix: a `lock_timeout` on the shred's exclusive term lock, with a retry, and a line in LIMITS.
- **First approver (gate 11).**
  - Record the seeded user names and check those names for the published passwords. Today only the two built-in names are checked.
  - Document the bootstrap order, including the case of a database first started under production, where nobody is seeded.
- **Internal ids, decided (gate 14).** Slice graph IRIs carry card UUIDs (`urn:kg:<slug>/<cardId>`) in REST, MCP and the node page. This is decided and acceptable: it appears only for Editions in the reader's scope. Recorded here.
