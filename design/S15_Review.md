# Sprint 15 reviews

## s15-foundation review

Commit 2c53cbf (`s14-exam..s15-foundation`), read against S15_Contract §0, §5 and the rulings. Read only: nothing was compiled, no test was run and no database was built, so every "should work" below is from reading. One literal was checked by hand: `md5('multilingual-e5-small')` starts `005d4258`, so the hard-coded index name is right.

**Verdict: one BLOCKING finding (B1). The schema and the seam read as correct; no compile or SQL error found.**

### Answers to the main risks

- **Will the planner use the per-model expression index?** Yes, as written. `embed_model_index` builds `hnsw ((embedding::halfvec(N)) halfvec_ip_ops) WHERE model_id = '<lit>'`, and `MeaningLane` UNFILTERED orders by `i.embedding::halfvec(N) <#> ?::halfvec(N)` with `i.model_id = '<lit>'` as a literal (MeaningLane.java:161). Same explicit cast on the column side, literal predicate, `force_custom_plan`: this is pgvector's documented pattern. The only route that needs the index is UNFILTERED; EXACT and AS_OF keep `+ 0` and no cast, as before.
- **Bit-identical vectors, exact recall.** Not affected. A halfvec is stored the same with or without a size; the cast to `halfvec(N)` checks the size and copies; `varbit` and `bit(N)` are binary-coercible and `binary_quantize` gives the same bits. `OnnxEmbedder`'s arithmetic is untouched.
- **Leakage v7 plan probes.** No test names `chunk_index_e5_small` or a partition's `..._embedding_idx`. `SearchRoutesLeakageTest:499` (no Seq Scan on `chunk_index`) still holds if the index matches. The v7 timing probes are on Shelves, not vectors.
- **`varbit <~> bit`** resolves (one candidate, implicit binary cast). `varbit <> bit(384)` in ChunkVectorsTest:80 resolves to `varbit <> varbit` (varbit is the preferred type).
- **`embed_model_in_use`, epochs.** One row, `embed_model_used()` reads it, `(SELECT embed_model_used())` where it is compared row by row. `embed-model` and `embed-policy` agree between the schema's trigger list, `cache_epochs` and `Epochs.java`.
- **Seam.** `Pin`, `Info`, `Facts`, `Answer.tokens`, `Unavailable.retryAfter` are all there. `OnnxEmbedder` keeps the four-argument `embed` and `Facts.modelSha256()`, and `OnnxParityTest` holds an `OnnxEmbedder`, so it compiles unchanged and parity is kept. `GatedEmbedder` gates on `pin.sha256()` and delegates `info()`. No remaining caller of the old signature found.
- **EmbedPolicy.** Rule 1 is right and fails closed: `allows` is final, any protection but `NONE` (and null) is local only, rule 2 answers `local` until s15-models reads the table. So no document text can leave today. Ruling 7 (queries) is not this class's business and it does not touch it.
- **Other lanes' files.** MeaningLane: minimal and needed. SearchBenchRun: correct but brittle (L4). LibrarianSchemaTest: dropping the `"0.26.0"` literal is right; the line above it still ties the database to `SchemaFile.VERSION`.

### BLOCKING

- **B1. `java/suci-hosted/src/main/java/com/ash/suci/hosted/HostedSettings.java:62`** (the compact constructor). "https only, http to loopback, no user/query/fragment, header name" are enforced only in `from()` (lines 93–117). The record's canonical constructor is public, so `new HostedSettings(URI.create("http://anywhere/"), "local", key, …)` passes, and `HostedHttp.open` takes any `HostedSettings`. §5 is this module's whole purpose. Nothing can be sent today (`open` throws), but s15-llm builds on this type. **Fix:** move the scheme, loopback, user-info and header checks into the compact constructor (`from()` keeps only the parsing), and add one test that builds the record directly.

### LATER

- **L1. `db/suci-schema.sql:1210–1231` (`embed_models`).** The comment says a row is "never changed in what it pins", but nothing enforces it: `UPDATE embed_models SET dimensions/sha256/identity/kind` passes, and would leave the index and `chunk_vectors_size` disagreeing. **Fix:** a `BEFORE UPDATE` trigger refusing a change to `model_id, kind, sha256, identity, dimensions` (as `model_cards_only_move`). The foundation is the one schema editor, so fold it into the B1 fix commit.
- **L2. `db/suci-schema.sql:1237–1242` (`embed_model_in_use`).** `DELETE` or `TRUNCATE` leaves `embed_model_used()` NULL: every Edition becomes due for embedding and `PgVectors.model` throws. **Fix:** `BEFORE DELETE` and `BEFORE TRUNCATE` → `refuse_change()`. Same commit as L1.
- **L3. `java/suci-persistence/src/test/java/com/ash/suci/persistence/ChunkVectorsTest.java:178–185`.** The query orders by `embedding <#> '…'::halfvec` with no size, so it no longer matches the index; the assertion `plan.contains("embedding")` now passes on a Sort's key. The test proves nothing about the index. **Fix:** write `embedding::halfvec(384) <#> '…'::halfvec(384)` and assert `Index Scan using chunk_index_p\d+_expr_idx`. Add the same assertion for UNFILTERED in `SearchRoutesLeakageTest` near line 499: with `enable_seqscan = off` a missed index could show as another index plus a Sort, not a Seq Scan.
- **L4. `java/suci-app/src/test/java/com/ash/suci/app/search/SearchBenchRun.java:450, 897, 915`.** The name `chunk_index_multilingual_e5_small_005d4258` is typed three times. It is correct. **Fix:** read it once with `SELECT embed_model_index_name('multilingual-e5-small')`.
- **L5. `java/suci-app/src/main/java/com/ash/suci/app/search/MeaningLane.java:138, 187–198`.** The cast's size is counted from the query vector's commas. A vector of another size (a query vector cached across a model switch) makes the cast fail on every row: an error, not "no meaning hits". **Fix:** s15-models passes `PgVectors.Model.dimensions()` into `statement` and treats a vector of another size as no vector.
- **L6. `db/suci-schema.sql:1303–1313` (`embed_model_index`).** A plain `CREATE INDEX` on `chunk_index` reads the whole table under a lock that stops writes; at 10M passages that is minutes of held-up refreshes inside the approval. The comment admits it. **Fix:** s15-models runs it outside the approval's transaction (per partition `CONCURRENTLY`, then attach) or states the pause in LIMITS; the bench measures it.
- **L7. `db/suci-schema.sql:1257–1268` (`chunk_vectors_size`).** One `SELECT` per inserted row. Correct; the cost shows on a bulk load. **Fix:** s15-bench reports the embed job's and the loader's rate before and after; no change unless it shows.
- **L8. `java/suci-app/src/main/java/com/ash/suci/app/search/EmbedPolicy.java:36–42`.** Rule 1, a never-cut rule, ships with no test, and `EmbedJob` does not call `allows` yet (expected: signatures only). **Fix:** s15-models lands the test (ENVELOPE, NONE, null and an unknown protection, against all three residencies) in the same merge that wires `EmbedJob`; no hosted embedder bean before that merge.
- **L9. `EmbedPolicy.java:11–12` and `HostedSettings.java:111–114`.** "Personal data is always ENVELOPE" rests on `PgEditionKeys.decide` alone (the card has no personal-data column), and residency is whatever the operator typed: an `https` endpoint on another host declared `residency: local` would be sent sealed passages. This matches S10's rule for LLM providers, so it is a design note, not a defect. **Fix:** Fable's §2 gate decides whether a hosted embedder that `leavesHost()` may claim `local` in production; state the answer in LIMITS.
- **L10. `HostedSettings.java:146–149` (`loopback`).** `localhost` is accepted by name. **Fix:** when s15-llm builds `HostedHttp`, a plain-http endpoint connects only if the resolved address `isLoopbackAddress()`.
- **L11. `HostedSettings.java:119` with `Secret.java:23`.** An `api-key-file` that is empty gives no key and no complaint; the request then goes out unauthenticated. **Fix:** refuse an `api-key-file` whose first line is blank, naming the setting.
- **L12. `java/suci-app/src/main/java/com/ash/suci/app/search/WorkerEmbedder.java:70` and `OnnxEmbedder.java:170`.** `intraOpThreads` is now the string `"1"` in the embed job's `runtime` detail (it was a number). **Fix:** check the console and any test that reads it as a number; say so in the CHANGELOG.
- **L13. `docs/LIMITS.md:225`.** Still says the model is "fixed in `embed_model_used()`". **Fix:** "the one row of `embed_model_in_use`, changed only by `search.model.set`". `docs/LIMITS.md:318` (`halfvec(384)`) is a bench description and may stay until the bench is rerun.

### Must be run before merge (not done here)

Full build on Linux and Windows; `HostedEmbeddingSchemaTest`, `ChunkVectorsTest`, `EpochMapTest`, `OnnxParityTest`, `SearchRoutesLeakageTest`, `LeakageV5ServerTest`; one `EXPLAIN` of the UNFILTERED statement showing the HNSW index (L3).

## s15-embedder + s15-llm review

Commits 1811f9b (s15-embedder) and bc603d1 (s15-llm) as merged on `s15-models` (37d5531), read as `git diff s15-foundation s15-models` against S15_Contract §1, §4, §5, the rulings and the foundation review. Read only: nothing was compiled and no test was run. Main sources were read line by line; the test sources were only checked for the signatures they call. Paths are under `suci-server/java/` unless they start with `db/` or `CHANGELOG`.

**Verdict: four BLOCKING findings (B1–B4). No certain compile error was found.**

### Compile check (by reading)

- s15-llm's calls match the `HostedHttp` body: `open(HostedSettings, Duration)`, `post(String, Map<String,String>, Duration)`, `Response.body()`, `host()`, `close()`, and all five `HostedException.Kind` values are covered in both switches of `HostedRoute.failure` (no default needed).
- `HostedSettings.from(prefix, defaultPath, get)`, the constants `BASE_URL`, `PATH`, `RESIDENCY`, `AUTH_HEADER`, `API_KEY`, `apiKey()`, `leavesHost()` exist as `HostedRoute` and `AnthropicProvider` use them. `ProviderException` has both constructors used. `ProviderInfo` takes six arguments, as passed.
- `OpenAiEmbedder`: `answer` is definitely assigned after the catch (every branch throws or continues); `List.of(float[][])` gives `List<float[]>`; the `Unavailable` overloads resolve.
- `QueryVectors` has two two-argument constructors, `(Embedder, boolean)` and a private `(EmbedderRegistry, boolean)`. They resolve as written, but `new QueryVectors(null, x)` anywhere would be ambiguous; none exists today.
- `PgVectors.Model` already has `hosted()`, `identity()`, `kind()`; `ModelHeld(String, Duration)`, `ModelHeld.PREFIX`, `find`, `ModelGate.require(String, String, String)`, `PgAudit.record(…, boolean)`, `embed_models.added_at`, `work_queue.created_at` and its states exist.
- Not checked: the imports of each file one by one, and the bodies of the new tests. The first build will say.

### BLOCKING

- **B1. `suci-llm/src/main/java/com/ash/suci/llm/provider/AnthropicProvider.java:56–57` (`NOT_ON_THE_WIRE`).** `minLength` and `maxLength` are not stripped. The provider's schema-constrained output does not support them (Anthropic's structured-output limits: no numerical constraints, no `minLength`/`maxLength`), and both shipped schemas use them (`Prompt.java:114–116`, `145–151`). Every real call would be a 400, recorded as REJECTED. `FakeMessagesServer` does not refuse them, so no test sees it. **Fix:** add `minLength` and `maxLength` to the set; add a test that `wireSchema(FACTS_SCHEMA)` and `wireSchema(ANSWER_SCHEMA)` hold only keywords from an allow-list, and make the fake answer 400 to any other.
- **B2. `suci-llm/src/main/java/com/ash/suci/llm/Gateway.java:174` (and `:309`).** `llm_calls.params` records `temperature: 0` for a call where no temperature was sent and the provider sampled at its own default. Evidence that says what did not happen is not acceptable in a bank's record. **Fix:** `LlmProvider` gains `default boolean samples() { return true; }`, `AnthropicProvider` answers false, and the gateway records `temperature: null` when it is false (as it already does for `seed`). See ruling 1.
- **B3. `suci-app/src/main/java/com/ash/suci/app/search/EmbedStatus.java:100–103` with `app/api/HealthController.java:57` and `NodeEmbedders.java:185, 236–238`.** `report()` is the health answer anyone may read, and it now carries the hosted endpoint's host, the model and the last failure sentence with its time. A passage-path failure (`events.failed`, a provider 429 during a publish) appears there only while passages are being embedded, so a reader can see a hidden burst of publishing; the class's own comment says that must not show. Contract §6 gives these fields to administrators. **Fix:** `report()` keeps only `path` and `residency` for the hosted embedder; host, model, `problem` and `problemAt` move to `administrators()`.
- **B4. `suci-app/src/main/java/com/ash/suci/app/search/LibrarySearch.java:317` (ruling 2 of the contract, not done).** The Librarian's search still runs the meaning lane when the embedder in use leaves the host, so a reader's question leaves through the Librarian. This is a never-cut rule (§4). **Fix and owner:** the **s15-llm** lane does it, as ruling 2 says: add `boolean leavesHost(PgVectors.Model model)` to `QueryVectors` (`forQueries(model).info().leavesHost()`; `Unavailable` answers true), set `meaning=false` in `LibrarySearch` for the caller `librarian` when it is true, record it in the answer's `search_request`, and update the S14 probe in the same commit. The embedder lane is closed, so the lead allows s15-llm this one method in `QueryVectors.java`. A remote worker also answers `leavesHost` true: that is the contract's literal rule and it stands.

### LATER

- **L1. `CHANGELOG.md:7`.** There is no s15-llm entry. Ruling 6 below breaks existing settings. **Fix:** s15-llm adds its entry, naming the plain-http refusal, `anthropic`, the `ANSWER` refusal and the new provider keys.
- **L2. `suci-llm/…/provider/AnthropicProvider.java:192–201`.** `stop_reason` `max_tokens` and `schema_enforcement_failed` are not read; the cut answer goes to `OutputCheck` and fails as INVALID_OUTPUT with no reason a person can act on. Current models think by default and thinking counts inside `max_tokens` (default 2048). **Fix:** map both to `ProviderException` REJECTED with one sentence naming `max-tokens`; state in CONFIGURATION that `max-tokens` covers thinking.
- **L3. `AnthropicProvider.java:108–113` (`identity`).** No card code computes this hash yet (`app/models/CardDocument.java:84` reads a file's hash). If the card side writes it differently, no card matches and every call is held. **Fix:** s15-models uses this one method for `runtime{provider, model}` cards and adds a test that a card and the provider agree.
- **L4. `suci-llm/…/Gateway.java:121–131` with `OpenAiCompatibleProvider` (no `hosted()`).** An `openai` provider at an `https` host off this machine, declared `residency: local`, still receives sealed passages and the Librarian's questions. This is foundation L9, still open; it is the §2 gate's decision, not these lanes'.
- **L5. `suci-app/…/search/EmbedJob.java:107`.** Policy is asked once per run. A policy narrowed during a long run does not stop the remaining batches of that Edition. **Fix:** ask `policy.allows` again before each batch.
- **L6. `EmbedJob.java:115, 128`.** Each passage is sent with its Edition's title and headings, or the Volume's name when there is no title. Leakage v9 as written ("no title in any recorded request") would fail. **Ruling:** the title and headings of an Edition that policy lets out are part of its text, and both kinds of embedder must embed the same input. s15-leakage words the probe as "no title of an Edition kept inside"; LIMITS says the title travels.
- **L7. `EmbedJob.java:134–135, 141–142`.** A run stopped before anything was sent (Sūci's own cap, the open circuit, the key pause, the canary not yet checked) writes `embed.hosted.send FAILED` with `unanswered=N`, once per retry. **Fix:** audit FAILED only when a request reached the endpoint (`OpenAiEmbedder.Events.used` saw one), or name these `not-sent`.
- **L8. `EmbedJob.java:94, 109` with `EmbedStatus.keptInside`.** The contract asks for the count of passages kept inside; this counts decisions on Editions since the node started, and counts an Edition again each time `wanted` is asked. **Fix:** s15-models supplies the real count with the token estimate; until then s15-console labels it "Editions kept inside since start".
- **L9. `suci-app/…/search/NodeEmbedders.java:225`.** One virtual thread and one database transaction per request for `embed_usage`. Under a re-embed this competes with the job for connections. **Fix:** add up in memory and write once a minute and at close.
- **L10. `suci-embed/…/hosted/OpenAiEmbedder.java:364`.** `RateGate.take` is called once for a request that may be sent up to `attempts` times, so Sūci's cap undercounts retries. **Fix:** take inside the loop.
- **L11. `OpenAiEmbedder.java:195` (`takeCanary`).** It connects to an `external` endpoint with no allowance check. It sends only the eight public sentences, so nothing private leaves. **Fix:** s15-models calls `EmbedAllowance.refusal` before it in production.
- **L12. `suci-app/…/search/NodeEmbedders.java:14`, `EmbedStatus.java`, `EmbedJob.java:13`.** Search code imports `com.ash.suci.llm.store.Jdbc`. It compiles (suci-app depends on suci-llm) but ties embedding to the LLM module. **Fix:** use the persistence module's helper.
- **L13. Test placement.** `OpenAiEmbedderTest` is in suci-app, so "suci-embed green on Windows" would not run it, and `FakeMessagesServer` is in suci-llm's tests, which suci-app's leakage tests cannot see. **Fix:** the Windows run adds `OpenAiEmbedderTest` and `HostedEmbedServerTest` from suci-app; the lead adds a suci-llm test-jar for s15-leakage.

### Rulings on s15-llm's decisions

1. **No temperature sent: upheld, and verified.** Anthropic's API-version notes (the `claude-api` reference in `~/.claude`, `shared/api-version-migration.md`, change 1) say that on `anthropic-version: 2026-10-21` a Messages request with `temperature`, `top_p` or `top_k` is a 400 on every model, even at the default. No config switch is needed. The part "params still records 0" is **overruled**: see B2. Contract §4's "temperature 0" does not hold for this adapter; the model card and LIMITS say the provider samples at its default.
2. **Bounds dropped from the wire schema, `OutputCheck` on the full schema: upheld, incomplete.** The wire schema may only be looser, and the gateway is the judge. B1 must add `minLength` and `maxLength`.
3. **`modelDigest` = SHA-256 of canonical `{"model": id, "provider": "anthropic"}`: upheld.** It leaves the endpoint out, as the embedder's identity does. Condition: L3.
4. **Aliases refused, and an answer naming another model rejected: upheld.** It fails closed. A gateway that answers under another name than the one configured is always rejected; LIMITS says so.
5. **`anthropic` is never local: upheld** (`LlmSettings.java:79`). It follows owner decision 7.
6. **Plain http to a host that is not loopback fails at start for `openai`: upheld.** Contract §5 says it. It breaks an installation that reaches vLLM or Ollama on another machine over http, and `ExamCli` against such a host: they need https (a `ca-file` is enough). Condition: L1.

### Rulings on s15-embedder's decisions

- **Test fakes in suci-app's test sources: accepted for S15**, with L13.
- **`maxInputChars` at least 128: upheld.** A long prefix can still cut a canary sentence, but the same cut is made when it is stored and when it is checked.
- **While a hosted model is in use the in-server embedder loads the newest file model: upheld.** It costs memory for a model that is not in use; an operator who minds sets `mode: off`. If two file models exist and the switch back is to the older one, the node needs a restart; LIMITS says so.

### The four checks asked for

- **No document text leaves without `EmbedPolicy`: holds for the embed job** (`EmbedJob.java:93, 107`; rule 2 still answers `local`, so nothing leaves today). Open: L5, and the re-embed path that s15-models builds. Queries are sent without a policy by ruling 7; the canary sends only public sentences.
- **The key is never logged: holds.** `Secret.toString` masks it, only `HostedHttp` reveals it into the header, no exception or log line carries a header, and `HostedRoute.failure` drops the cause.
- **One-sentence errors: hold** in every message read.
- **Audit outcomes: only ALLOWED and FAILED are written**, and `db/suci-schema.sql:431` refuses anything but ALLOWED, DENIED, FAILED.

### Must be run before merge (not done here)

A full build; `HostedHttpTest`, `OpenAiEmbedderTest`, `HostedEmbedServerTest`, `AnthropicProviderTest`, `HostedGatewayTest`, `ProvidersTest`, `QueryVectorsTest`; after B1–B4, the S14 Librarian probe and one health read as a reader while a passage call fails.

## s15-models review

Commits 7dcec36 (s15-models) and f6262d2 (fixes for the embedder + llm review) on `s15-models`, read as `git diff 1811f9b..f6262d2` against S15_Contract §2, §3, §6, the rulings and the two reviews above. Read only: nothing was compiled, no test was run, no database was built. Main sources were read line by line with the schema beside them; of the tests only the head of `ModelSwitchTest` was read. Paths are under `suci-server/java/` unless they start with `db/` or `docs/`.

**Verdict: three BLOCKING findings (B1–B3). No certain compile error was found, but B1 stops the server from starting.**

### Compile check (by reading)

- Checked and found to resolve: `HostedIdentity.canonical()` / `sha256()` (record components, beside the static overloads), `Canary.parse/json/SENTENCES`, `OpenAiEmbedder.takeCanary` (throws the checked `HostedException`; the multi-catch in `SearchModels.java:134` is legal, the three types are unrelated), `EmbedSettings.hosted().endpoint().host()/residency()`, `EmbedderRegistry.check/forQueries`, `Residencies.of/rank/within/ALL`, `PgVectors.Model` (five arguments, `FILE`, `HOSTED`), `PgVectors.missing(c, card, model)`, `ChangeHandler.applying`, `Description`, `AdminChangesController.call` (public static), `PgAudit.record` (five arguments), `Authority.holds/reachable`, `Resilient.provider()`, the `SuciAdmin` helpers (`required`, `requiredOption`, `option`, `flag`, `seg`, `query`, `done`, `show`, `join`).
- Lambdas: `inUse`, `detail`, `set`, `reason`, `nodes`, `model` are each assigned once; `byMeaning` is now assigned twice but no lambda captures it (`LibrarySearch.java:320–336`).
- `SearchModels` is built with `settings == null` in `ModelSwitchTest:296`; `reach(null)` handles it, `proposeHosted` would not (no test calls it).
- **Not a compile error, a start failure: B1.**
- Not checked: `SearchCommandsTest`, `LibrarianMeaningTest`, `EmbedStatusTest`, the rest of `ModelSwitchTest`, and unused imports. The first build will say.

### BLOCKING

- **B1. `suci-app/…/search/SearchModelsController.java:104` against `SearchIndexingController.java:118`.** Both map `POST /api/v1/search/reindex`. Spring refuses to start with an ambiguous mapping, so every context test and the server itself fail. The audit action is shared too (`SearchModels.java:35` `search.reindex`, the S11 action). **Fix:** the new door becomes `POST /api/v1/search/models/{id}/reindex` with body `{"under"}`, `SuciAdmin.java:333` calls it, and its audit action is `search.reembed`.
- **B2. `suci-persistence/…/PgReindex.java:74` with `suci-app/…/search/EmbedJob.java:116–121`.** The S11 sweep queues `embed` for every Edition whose `chunk_state.vectors_of` is not the model in use, and does not ask the policy. Once a hosted model is in use, each Edition kept inside (sealed, or not let out by policy) is queued, closed as `keptInside` without `PgVectors.finish`, and queued again a minute later, for ever. The sweep takes the newest 500, so kept-inside Editions fill the room and older Editions that may be embedded wait behind them; `work_queue` grows by up to 500 DONE rows a minute and `keptInside` counts the same Editions again. Contract §2: "An Edition that policy keeps inside is not queued." **Fix:** `ReindexSweeper` passes the residency rank of the embedder in use, and `due(…, EMBED, …)` adds, when it is not 0, the predicate `SearchModels.queue` already uses (`cc.protection = 'NONE' AND <FURTHEST> >= rank`; move the `FURTHEST` text to the persistence module). Add a test: a hosted model in use, one sealed Edition, two sweeps, one job at most.
- **B3. `suci-app/…/search/EmbedStatus.java:120` (`administrators()` has no caller).** `GET /api/v1/search/status` (§6) was not built. After the B3 fix of the last review the hosted host, model and last failure are shown to nobody, and s15-console's status page has nothing to read. **Fix:** add the route in `SearchModelsController`: `report()` for anyone signed in, `administrators()` for `llm.manage` over the whole installation, counts per node only for a node the caller sees.

### LATER

- **L1. `ChunkIndexSweeper.java:104–108` (`due`).** `SELECT DISTINCT … LIMIT 200` reads `chunk_index` until it has 200 documents, once per batch: near the end of a sweep each batch is a full scan, and each node start pays one. Fine at pilot size, hours at 10M. **Fix:** walk `chunk_index_documents` by `volume_node_id > last` (keyset), 200 at a time, and call `one` on each; one pass.
- **L2. `ChunkIndexSweeper.java:47–61`.** `refill()` runs inside `sweep()`, so the 5-second window sweep waits for the whole refill and a document whose window opens is shown that much late. **Fix:** refill on its own thread with a guard, as `ReindexSweeper.vacuum` does.
- **L3. `ChunkIndexSweeper.java:88–92`.** One document whose refresh throws ends the batch, each time; the documents after it are never reached and `partial` never clears. **Fix:** catch per document, log, go on.
- **L4. `LibrarySearch.java:390` with `ChunkIndexSweeper.java:71, 86`.** `partial` is this node's last sweep. For up to `sweep-seconds` plus one `due` scan after an approval a search answers with the new model, finds nothing and does not say `meaningPartial`. **Fix:** `sweeper.partial(inUse.id())` answers true when the id is not `sweptFor`.
- **L5. `SearchModelChange.java:288–292` with `EmbedPolicies.java:166`.** No passage allowed counts as 100%. A hosted model that no policy lets any passage reach can be switched to: every query is then sent and meaning finds nothing. The summary says "100% of the passages that may go to it". **Fix:** refuse the switch when `passages == 0` and the reach is not local; put `passagesKeptInside` in the summary and the diff.
- **L6. `SearchModelChange.java:315–318` (`Use.basis`).** The basis is the model in use only. The host and residency on the approval screen come from the proposer's node; `apply` judges again with the approver's node's settings. Two nodes that name different endpoints approve a sentence that is not true on one of them. **Fix:** the basis hashes the id in use, the reach's host and its residency; LIMITS says every node names the same endpoint.
- **L7. `EmbedPolicyChange.java:70–72` (`describe`).** Lifting a lock is a widening (rightly), but the summary only says "up to `<residency>`": it does not say the lock goes, nor that wider policies below it come into force. **Fix:** say "lock lifted" and how many policies below become effective, with the furthest of them.
- **L8. `EmbedPoliciesController.java:98–114`.** `widens` is judged in one transaction and the narrowing written in another; a `set` that throws leaves no FAILED line. **Fix:** one transaction (`own(c, at, true)`, `effective`, `widens`, `set`), audit FAILED in the catch.
- **L9. `EmbedPoliciesController.java:128`, `SearchModelsController.java:130`.** `!exists || !reachable` stops at the first: a missing node answers sooner than a hidden one. The sentence is the same. S11's `managed` does the same. **Fix:** ask both always; s15-leakage adds one timing probe on `PUT /embed-policies`.
- **L10. `SearchModelsController.java:143`.** The re-embed answers `queued`. S11's reindex withholds the count on purpose (`SearchIndexingController.java:117`: some Editions may be ones the caller cannot see). **Fix:** the count only for `llm.manage` over the whole installation; the audit line keeps it.
- **L11. `SearchModels.java:191–200` and `EmbedPolicies.java:138–142`.** The queue and the coverage count take every Edition with passages; S11's `PgReindex.ELIGIBLE` (published, not shredded, key active) is not applied. A sealed Edition whose key is retired can never be embedded, so enough of them hold a switch between two local models under 99% for ever. **Fix:** both use `ELIGIBLE`.
- **L12. `SearchModels.java:126–137`.** The canary is taken before the payload is judged (`modelId`, licence, a model already there), and with no `EmbedAllowance.refusal` in production for an `external` endpoint (L11 of the last review, still open). Only the eight public sentences leave. **Fix:** `Add.read` and the duplicate check first, then the allowance, then `takeCanary`.
- **L13. `SearchModelsController.java:83–92`, `SearchModels.java:264`.** Any `kind` but `hosted` is taken as a file model; `exists` has no caller, so an unknown model on `/use` and `/drop-vectors` is 400, not 404. **Fix:** refuse an unknown kind; use `exists` for 404.
- **L14. One-sentence errors.** `SearchModels.java:87` and `SearchModelsController.java:200` append the driver's SQL message; `SearchModels.java:135, 172` append the embedder's sentence after a colon. **Fix:** Sūci's own sentence; the cause goes to the log.
- **L15. `SearchModels.java:161`.** A model that does not exist is audited DENIED; nobody was refused a right. **Fix:** FAILED.
- **L16. `EmbedPolicyChange.java:90`.** `set_by` is the approver; `embed_models.added_by` is the proposer. **Fix:** `ChangeHandler.applying(c).proposer()`.
- **L17. `db/suci-schema.sql` (`work_queue_indexing`, `chunk_index_vectors`).** For the schema editor at the next step: add `search.reembed` to the index the queue's `NOT EXISTS` reads, and ruling 3 below.
- **L18. `docs/LIMITS.md`, `docs/CONFIGURATION.md`.** Neither is touched by these commits; §6 asks for both in the same merge. LIMITS needs: the pause at approval (ruling 4); a passage kept inside has no vector; the Librarian searches without meaning when the embedder is a worker on another host or a hosted endpoint; a policy set at a node keeps its width when an ancestor is narrowed without `locked`; the model in use needs the same endpoint on every node; `max-tokens` covers thinking.
- **Still open from the last review:** L3, L4, L7, L9, L10, L12, L13 (and L6, for s15-leakage).

### f6262d2 against the last review

B1 done (both keywords stripped, the allow-list test, the strict fake). B2 done (`samples()`, `temperature: null` at both sites). B3 done for the health answer; its other half is B3 above. B4 done (`QueryVectors.leavesHost`, `LibrarySearch.java:325`, the Librarian's record). L1, L2 (with `model_context_window_exceeded` too), L5 (`EmbedJob.java:132`, `MeaningLane.java:73`) and L8 (`passagesKeptInside` in the model list) done.

### Rulings on the builder's notes

1. **§6 endpoints built in this lane: upheld.** The handlers, the 404 rule and the audit lines belong with the endpoints. s15-console builds screens only, after B1 and B3.
2. **A new `ReembedJob`, not S11's `ReindexJob`: upheld.** Reindex rebuilds passages and readers' copy; the re-embed must touch neither. It runs `EmbedJob.run`, so there is still one place that sends passage text.
3. **`ChunkIndexSweeper` clears other models' vectors in Java: accepted for R3.** Every route filters on the model's id (`MeaningLane.java:167, 170, 176, 183`), so a stale vector or bit is never compared with a query; the clearing is tidiness, not safety. Condition: at the next schema step `chunk_index_vectors` does both statements itself (L17), and the test `aPassageWithNoVectorOfTheModelInUseLosesTheOldOne` stays.
4. **L6, the index build inside the approval: a LIMITS line for R3, and one small change.** `SearchModelChange.java:151` sets `SET LOCAL lock_timeout = '5s'` before `embed_model_index`, so an approval that cannot get the lock (a bulk load is running) fails and is proposed again, and publishing does not queue behind it. The build per partition with `CONCURRENTLY` waits until a bench measures the pause; LIMITS says "approve a model in a quiet hour; the pause is not yet measured".
5. **B4 `leavesHost`: upheld, both parts.** A worker on another host counts as leaving (the contract's literal rule) and no embedder answers true. The second cannot be reached today (`byMeaning` needs `vectors.on()`), and fails closed if it ever is.
6. **B1, lengths stripped anyway: upheld.** Whether the provider refuses the two keywords or ignores them, the wire schema may only be looser and `OutputCheck` is the judge. The provider's current rules were not checked in this review; one real call with each shipped schema before a hosted LLM is approved for a pilot.
7. **A switch refused under 99% coverage: upheld** (§3.3; the arithmetic is exact in integers). Conditions: L5 and L11.
8. **Narrowing at once, widening through maker-checker: upheld.** `EmbedPolicies.widens` was checked case by case (own policy or none, lock above, lock at the node raised, lowered or lifted, policies below): nothing that lets a passage travel further escapes it. One person can set a node's own policy to the width it already inherits; that widens nothing, and LIMITS says an ancestor narrows what is below only with `locked`. Conditions: L7, L8.

### The five checks asked for

- **No document text leaves without `EmbedPolicy`: holds.** `EmbedJob.java:148` is the only place passage text is sent; the policy is asked at `:116` and again before every later batch (`:132`); rule 1 answers before any policy; the re-embed goes through the same method and its queue filter is only a saving. A new row is in force only for transactions that begin after it (`valid_from <= now()`), and the old one is closed first, so a job in flight sees `local`. Queries go by ruling 7; the canary is public sentences.
- **Maker-checker: correct as read.** Four eyes and staleness are the store's; `Add.read` computes a hosted model's hash and size from its identity; `Use.apply` judges coverage again; the policy's basis covers the node's own row and the one in force. Open: L6, L7.
- **404 parity: holds in words.** The node is judged before the payload and before the 403, on GET, PUT and the re-embed; one sentence for hidden and missing. Timing: L9.
- **Audit outcomes: only ALLOWED, DENIED and FAILED are written.** One is the wrong one of the three (L15).
- **One-sentence errors: hold, except L14.**

### Must be run before merge (not done here)

A full build and a server start (B1); `ModelSwitchTest`, `LibrarianMeaningTest`, `EmbedStatusTest`, `EmbedPolicyTest`, `SearchCommandsTest`, `AnthropicProviderTest`, `HostedGatewayTest`, `SearchRoutesLeakageTest`; after B2, two re-index sweeps with a hosted model in use and one sealed Edition.
