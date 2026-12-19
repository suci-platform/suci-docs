# Sprint 10 contract: facts, Tier 3 gateway, epoch caches, Graph Lens, WebGL explorer

The lead reconciled this from two independent analyses (Fable and Opus). It builds on the delivered S9 contract. Builders follow [Builder_Rules.md](Builder_Rules.md).

**Size.** Both analyses rate S10 at well over one sprint of work. The cut line is the **Graph Lens and the WebGL explorer**. They are built last, and the Lens ships **off by default** until its differential test is green at scale. Whatever does not finish carries into S11.

## 0. Foundation (one Opus builder, first)
- **Schema 0.18.x → 0.19.0:**
  - `facts` is replaced (it is an unused placeholder; columns in §1).
  - New Dock steps `facts`, `tables` and `extract3`.
  - The `llm_*` tables (§2).
  - New `cache_epochs` rows: `graph-bulk`, `llm-policy`, `kg-routes`.
  - **Statement-level triggers that bump `acl` and `library-card-scope`** on `library_acl_history`, `role_assignments`, `group_members`, `access_keys`, `principals` (on a change to `active`) and `library_nodes` (on a path change). Today `PgAccessControl.grant`, `endGrant` and `assignRole` never bump, so the bumps move into the database.
  - A test proves that changing any access table without an epoch bump in the same transaction is impossible.
  - Notify triggers:
    - `graph_outbox` → `pg_notify('suci_graph', position)`;
    - `edition_events` and `volume_windows` → `pg_notify('suci_visibility', volume)`, plus an append-only `publication_log(position, volume_node_id, tx_id)`.
  - Permissions `llm.use` and `llm.manage`. Maker-checker kinds `llm.policy.set` and `llm.budget.set`.
- **Code:**
  - Extract an `OutboxCursor` (contiguity and gap rules) from `GraphOutboxRelay`, shared by the relay and the Lens.
  - Interfaces `EpochClock`, `LensRouter` and `LlmGateway`.
  - Stub steps in DockService.
  - Poms: RoaringBitmap (keep the lake's version), networknt json-schema-validator.
- **Bulk loader:** it bumps `graph-bulk`. It writes no outbox rows, and the Lens rebuilds when this epoch changes.

## 1. Facts as data, and document tables
- **PostgreSQL `facts`** is the serving copy. It is a projection: re-running the tier rebuilds it.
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
- **Dock step `facts`** runs after `extract2` and before `validate`. It writes the facts rows and the slice `urn:kg:facts/<cardId>`: `suci:Quantity` with `qudt:numericValue`, `suci:unitUcum`, `suci:currency`, `suci:op`, `suci:span` and PROV. A closed `suci:FactShape` checks it. The slice is scoped by `card_id`, like S9's slices.
- **Reads:**
  - `GET /api/v1/facts?concept=&currency=&min=&max=&under=&validAt=&knownAt=`, using the same published-Edition SQL fragment as `ScopeSql`. There is no second publication rule.
  - `GET /api/v1/editions/{id}/tables[/{n}]?format=json|csv`, under the Edition's read rules.
  - Counts never include hidden rows.
- **Lake copies,** for the bank's own engines: `suci_facts` and `suci_tables` per Library (one row per table row).
  - Written by `LakeTables` (shares a helper with `LakeEditions`) in Dock step `tables`, with dedupe key `(card_id, table_ordinal, row_index)`.
  - For ENVELOPE Editions the `doc` payload is AES-GCM ciphertext under the Edition key, so shredding covers it. Only Editions with protection NONE are readable by outside engines. Outside engines bypass Sūci's scope; this is documented as governed by the bank.
- **Shredding** deletes the card's `extractions` and `facts` rows and its Tier 3 evidence payloads in the shred transaction. The `extractions` part ships early, as an S8 gate fix.

## 2. Tier 3 gateway (`suci-llm`)
- **Provider SPI.** `LlmProvider.complete(req)` and `info()`. Adapters:
  - **OpenAI-compatible HTTP**, for vLLM, llama.cpp server, Ollama and Azure OpenAI. This is the air-gapped default.
  - **Anthropic** (Messages API, structured output).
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
- **Evidence:** `llm_calls` records provider, model and its digest or version, `prompt_id`, prompt/schema/request/response SHA-256, parameters, tokens, cost, residency, attempt and status (`OK|POLICY|OVER_BUDGET|INVALID_OUTPUT|TIMEOUT|PROVIDER_ERROR`). Prompt and response text are stored only encrypted, under the Edition key. `llm_prompts` holds the versioned templates.
- **Replay cache** keyed by (model digest, template hash, parameters, input hash). A re-run replays the recorded answer. A cache miss on re-run is recorded as a new generation, never a silent replacement. Calls use temperature 0, and a seed where the provider supports one.
- **Tier 3 is excluded from the bit-identical claim.** The claim for Tier 3 is "replayable from the record".
- **Resilience:** connect timeout 5 s, request timeout 60 s, 3 attempts with backoff and jitter, Retry-After honoured, a circuit breaker and a semaphore per provider.
- **Invocation:**
  - On demand: `POST /api/v1/editions/{id}/extract3`, with `llm.use`.
  - Dock step `extract3`, off by default and enabled per subtree. It runs **after publish and never blocks it**.
  - Output goes to `extractions(tier 3)`, facts rows with tier 3, and the slice `urn:kg:tier3/<cardId>`.

## 3. Epoch caches (`EpochClock`, `EpochCache`)
- **Listener.** One dedicated, non-pooled connection: `LISTEN suci_epoch` first, then read all epochs. It reloads on reconnect, and while disconnected every cache is bypassed (fail closed).
- **Correctness rule.** Each request reads `cache_epochs` once. A cache entry is tagged with the epochs it was computed under, and **any mismatch discards it**. NOTIFY is only a fast path, so a revocation never waits for a notification. Entries also expire at `validUntil`, the principal's next bitemporal boundary.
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
- **Confirm step.** This is the leak boundary, and it does not depend on how fresh the Lens is. Every Lens answer returns the graphs it used. `GraphQueries` checks them in one SQL statement at the statement's `now()`; any failure re-runs the query in SQL.
- **Routing** is decided from the request's shape only, never from the data. The Lens answers only when all of these hold:
  - the request is "now" (no `validAt` or `knownAt`);
  - the Lens is ready, its lag is under 2 s, and the request's read-your-writes position has been applied;
  - the shape is an anchored path on one constant, a neighbourhood of 2–3 hops, a LOD summary or a shortest path.
  Everything else, including every as-of query, SPARQL text, `POST /graph/query` and MCP, goes to SQL.
- **Answers are byte-equal to SQL,** including order and the `truncated` flag.

## 5. WebGL explorer
- **Libraries:** sigma.js v3, graphology, and ForceAtlas2 in a web worker. All are MIT; verify each and record it in NOTICE. They are **vendored** into suci-ui (no CDN; air-gapped) and styled like the Drishti console.
  - Moving a WebGL renderer into `drishti-graph-core` is a later option and needs the owner's OK in Drishti.
- **Server:**
  - `GET /api/v1/graph/neighbourhood?iri&hops≤3&limit≤2000&under` answers `{nodes:[{iri,label,types,degreeInScope}], edges, groups:[{groupId,type,count}], truncated, next}`.
  - `GET /api/v1/graph/expand?iri&group&cursor`.
  - LOD: above 300 nodes, leaves are grouped by `rdf:type`. **All counts are in scope.**
- **Console:** the BFF proxies; the JavaScript only renders.

## 6. Benchmark (`suci-eval bench`, last)
- **Synthetic bank KG:** 10M vertices, about 40M quads, 100k Edition graphs and their slices, 1,000 Wings.
- **Measured:**
  - load rate;
  - 1–3 hop and path p50/p95/p99, SQL against Lens, under random principals;
  - Lens build time, memory and publish-to-Lens lag;
  - epoch propagation across 3 nodes;
  - gateway overhead;
  - facts query latency.
- **The 10M-chunk search p95 is measured in S11.** S10 only generates the chunk corpus.
- **Runs** under `heavy.sh`, under `nice`, with a disk guard (about 13 GB), and its data is cleaned up afterwards.

## Evidence for done
- **Leakage v4:** 0 findings, with listener kills and NOTIFY delays injected, and the control detecting leaks. New probes cover facts, tables, Tier 3 output, neighbourhood degrees and groups.
- **Lens equals SQL:** at least 160 conformance cases plus 10,000 random (scope, path) cases, byte-equal, including during ingest. A K-S timing test on the Lens routes.
- **Facts:** two runs give the same `factsSha256`. A golden set of at least 300 quantities, with precision and recall recorded.
- **Shredding:** no extracted plaintext remains anywhere, and the lake cells are unreadable.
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
| s10-explorer | Sonnet | §5 |
| s10-bench | Sonnet | §6, after the merges |

## Deferred
- Cloud adapters beyond Anthropic and OpenAI-compatible.
- Currency and unit conversion.
- Tier 3 backfill.
- Lens as-of, SPARQL on the Lens, Lens persistence, Lens partitioning.
- LOD by community detection.
- Tables from PDF and Office files.
- The budgets screen.
- Numeric Semantic Diff (S15).
- Iceberg copies (S11).
