# Sprint 15 contract: hosted embedding behind the Embedder seam, and the hosted LLM adapter

This is Fable's analysis, drafted two sprints ahead. The lead reconciles it with Opus's before any coding. It was read against the schema file at 0.23.0 and the S12, S13 and S14 contracts, none of which is on main yet. Every figure here is the design's estimate until the bench measures it.

It covers the sprint plan's row **"S15 (added)"**. The other S15 row (Semantic Diff, Impact Ripple) is not in this contract: see "Rulings on the open questions", ruling 1.

S15 builds on:
- S10: `LlmGateway`, `LlmProvider`, `llm_policies`, budgets, `Redaction`, `ExternalAllowance`, `OpenAiCompatibleProvider`;
- S11: `Embedder` with `OnnxEmbedder` and `WorkerEmbedder`, `EmbedJob`, `QueryVectors`, `MeaningLane`, the search routes and their leakage gate;
- S12: model cards, the Library Exam, `models.lock` v2 (which already allows `runtime{provider, model}` with no files);
- S14: the Librarian, which stays local.

The design is [S12_Hosted_Embedding.md](S12_Hosted_Embedding.md); this contract fixes its scope and proof and does not repeat it. Builders follow [Builder_Rules.md](Builder_Rules.md).

**Rule for the whole sprint: nothing leaves the installation unless three separate acts say so, and sealed content never leaves at all.** The operator names an endpoint in launch settings; two administrators approve the model; two administrators widen a policy. Take away any one and nothing is sent. An installation that does none of this behaves exactly as it does at the end of S14: multilingual-e5-small in-server, Phi-4-mini and Granite 2B for Tier 3, no connection off the host.

**Cut line.** S13 and S14 finish first. S15 is then cut in this order:
1. hosted protocols beyond the two named here (Cohere, Voyage, Bedrock, Vertex stay "when a bank asks");
2. the proposal screen's token estimate (the `suci-admin` command prints it instead);
3. `embed_usage` charts in the console (the metrics and the table stay);
4. the 10M bench at 1024 (the 1M bench and the plan-shape tests at 1024 stay; a larger model is then approved only up to the measured size);
5. the client certificate (mutual TLS) on the LLM adapter (it stays on the embedder, where bank gateways ask for it first).

These are never cut:
- the local default, unchanged and still proven bit-identical on the certified image;
- sealed and personal-data content to `local` only, in code, with no setting;
- production refusing `external` without the owner's signed allowance, for embedding and for the LLM;
- `embed_policies` with `local` as the answer when there is none;
- one model in use for the whole installation;
- the identity hash and the canary;
- the model switch that readers never see half-done (§3);
- the Librarian local-only (§4);
- the API key and provider error bodies nowhere (§5);
- leakage v9 and its timing gate;
- Linux and Windows both green.

## Owner decisions (the defaults below hold until answered)
1. **Postponed to S15.** Decided by the owner: hosted embedding and the hosted LLM adapter are built here, together, because they share residency, the allowance, secrets and TLS.
2. **Local stays the default.** Decided by the owner: multilingual-e5-small in-server; Phi-4-mini / Granite 2B for Tier 3. S15 ships no hosted model, no endpoint and no key.
3. **`external` in production only with the signed allowance.** Decided by the owner. `bank-cloud` needs no allowance but needs the card, the approval and the policy.
4. **Queries leave when a hosted embedding model is in use.** A query must be embedded by the model the passages were embedded with. The caller's way out is `meaning=false`. Owner accepted (2026-12-29), and the `search.model.set` approval screen says so in one sentence. The owner should accept this in words (design decision 2, still open).
5. **Personal-data Editions.** Default: they follow Tier 3's rule and are embedded by `local` only, as ENVELOPE Editions are. The design named ENVELOPE alone; this tightens it so one rule covers both doors.
6. **The hosted LLM protocol.** Default: the Anthropic Messages API as a new adapter (S10 deferred it by name), and the existing OpenAI-compatible adapter hardened to the same connection rules, so Azure OpenAI and bank gateways are covered by one and the native cloud API by the other.
7. **What the hosted LLM may do.** Default: Tier 3 extraction (`EXTRACT`) only. Answers (`ANSWER`) stay local, as S14 decided.
8. **Text sent to a hosted embedder is not redacted.** Redaction changes what a vector means. Default: accepted and stated in LIMITS; the policy is the control. Tier 3 keeps `Redaction` for every provider that is not local.
9. **No migration.** One schema file. An installation built before S15 is rebuilt from it; its vectors are embedded again or reloaded.

## 0. Foundation (Opus, first, alone). Schema: S14's close → next minor
S14 is expected to close at 0.26.0 (main 0.23.0, S12 0.24.0, S13 0.25.0, S14 the next minor), so S15 is expected to be **0.27.0**. The foundation lane takes whatever S14 really closed at and renumbers.

**Tables** (design §2, in the one file)
- `embed_models` gains `kind file|hosted`, `identity JSONB`, `canary JSONB`; `dimensions` is limited to 128–2000. `sha256` keeps its name and now means "the file's hash or the identity's".
- `embed_model_in_use` (one row: `model_id`, `since`, `change_id`). `embed_model_used()` reads it; it is no longer a constant.
- `chunk_vectors.embedding` and `chunk_index.embedding` become `halfvec` with no size; a trigger on `chunk_vectors` refuses a vector whose size is not its model's. `chunk_bits.bits` becomes `varbit`.
- One HNSW index per model on `(embedding::halfvec(N)) WHERE model_id = …`, made by `embed_model_index(model_id)` at approval. The seeded index is the `N = 384` case.
- `embed_policies` (`scope_path`, `max_residency`, `locked`, bitemporal, `change_id`): the shape of `llm_policies`.
- `embed_usage` (per day, model and kind: requests, texts, tokens, failures).
- `model_cards` accepts role `embed` with `runtime{provider, model}` and no files.

**Access**
- Maker-checker kinds `search.model.add`, `search.model.set`, `embed.policy.set`. Narrowing a policy applies at once. They are held by whoever holds `llm.policy.set` today.
- `work_queue` kind `search.reembed` (the alongside re-embed of §3).

**Code the foundation owns**
- The five `Embedder` changes of design §1 (`Pin`, `Info`, `Facts`, `Answer`, `Unavailable.retryAfter`), with `OnnxEmbedder` and `WorkerEmbedder` adapted and `OnnxParityTest` unchanged and green.
- Signatures only: `EmbedderRegistry.forModel(model)`, `EmbedPolicy.allows(edition, residency)`.
- A new module `suci-hosted` with `HostedHttp`: the one place that opens a connection off the host (§5). The lead adds it to the `pom.xml`.
- `ProviderInfo.kind` gains `anthropic`.

**Shred** is unchanged: it deletes a card's rows in `chunk_vectors`, `chunk_index` and `chunk_bits` for every model. Text already sent to a provider cannot be recalled; stated in LIMITS and on the approval screen.

## 1. The hosted embedder (s15-embedder, Opus)
- **`OpenAiEmbedder`:** OpenAI-compatible `POST /v1/embeddings`. The request is `{model, input, encoding_format: "float", dimensions?}` and nothing else: never the `user` field, never a chunk id, a path or a principal. Ids are positions in the batch.
- **`HostedIdentity`:** the canonical JSON of design §2 and its SHA-256. The endpoint host is not part of it, so moving a gateway does not force a re-embed; the host is written to every audit record.
- **`Canary`:** the vectors of eight fixed public sentences, stored when the model is proposed and shown to the checker. Repeated at start, every 24 hours and before each re-embed. Any cosine under 0.999 makes the embedder unavailable, stores nothing and audits `embed.model.drift` `FAILED`.
- **Normalising:** Sūci scales to length one and rounds to 16-bit floats, as today. A zero vector, a wrong count, a wrong size or a NaN is `Refused`.
- **Length:** cut by `maxInputChars`, counted in `truncated`. A provider's "too long" is `Refused` with one sentence, never a silent retry with less text.
- **`RateGate` and failure:** the table of design §4, as written. A fifth of every cap is kept for queries; passages can never take it.
- **One abstraction (owner, 2026-12-29):** every embedding model, embedded in the server or hosted, implements the same `Embedder` interface (`OnnxEmbedder`, `WorkerEmbedder`, `OpenAiEmbedder`), and every language model, local or hosted, the same `LlmProvider`. Which one runs is configuration only; no caller branches on the kind, and a new kind is a new implementation, never a change to callers.
- **`EmbedderRegistry`:** one embedder per model a node needs (the one in use, and the one being moved to). `EmbedJob` and `QueryVectors` ask it and do not know which kind answers.
- **`EmbedStatus`** gains path, residency, host, the last failure sentence, backlog and the count of passages kept inside.
- **Bit-identical claim.** It holds for the in-server path only. Hosted vectors are checked by tolerance. LIMITS says so.

## 2. Data rules (s15-models, Opus; Fable gates)
- **Sealed content never leaves.** A passage of an ENVELOPE or personal-data Edition goes only to an embedder whose residency is `local`. `EmbedPolicy.allows` answers this before any policy is read, and no setting reaches it.
- **Per node.** The nearest `embed_policies` row wins; `locked` stops a wider one below; no row means `local`. So approving a hosted model sends nothing until a policy is widened.
- **A passage that may not leave gets no vector.** It is found by words and concepts. This is the price of a hosted model in an installation with sealed content, and the reason the default stays local.
- **Narrowing** stops new sends at once. It does not delete vectors already made.
- **A policy request on a node the caller cannot see is 404**, word for word as a missing node.
- **Production** refuses to start with an `external` endpoint unless `suci.search.embed.allow-external` carries the owner's Ed25519 signature over the exact (host, residency, identity hash). This is `ExternalAllowance`, under its own key.
- **Audit** (ALLOWED, DENIED, FAILED; hashes and counts, never text):
  - `embed.hosted.send`, one per passage job: Edition, passage count, characters, tokens, a SHA-256 over the passages' hashes, model, host, residency;
  - `embed.model.drift`, `search.model.add`, `search.model.set`, `embed.policy.set`;
  - `search.query` gains the embedder path and residency.
- An Edition that policy keeps inside is not queued and not audited one by one; it is counted in status.

## 3. Models and the switch (s15-models)
1. **Propose and approve** (`search.model.add`): identity or file hash, canary, card, and the token estimate for the passages policy allows. Approval creates the model's index, empty.
2. **Re-embed alongside** (`suci-admin search reindex --model <id> [--under <node>]`): new rows in `chunk_vectors` beside the old. Readers keep the old model; nothing they see changes.
3. **Switch** (`search.model.set`): refused under 99% coverage of the passages policy allows. On approval `embed_model_in_use` changes and the sweeper refills `chunk_index` and `chunk_bits`, one document at a time under its lock.
4. **During the sweep** meaning search is partial and says so. That flag is one fact for the whole installation, never for a scope.
5. **Going back** is another `search.model.set`. Old vectors stay until an administrator drops them, so no text is sent twice.

**Search.**
- `MeaningLane` writes `::halfvec(N)` on both sides, so the planner uses the model's expression index. Route shapes do not change.
- The exact route's bound becomes 80,000 × 384 / N passages. The S11 and S13 limits that follow from it scale the same way and are restated in LIMITS per size.
- **One model in use.** No second vector column, no second graph, no fusion of two models. *Reason:* distances from two models cannot be compared, and an answer shaped by which lane found a document would tell which documents are sealed.
- **No query-vector cache shared between readers.**
- Production embeds only with an APPROVED card whose `models.lock` entry matches the identity hash.

## 4. The hosted LLM adapter (s15-llm, Opus; Fable gates)
- **`AnthropicProvider implements LlmProvider`** (kind `anthropic`). An adapter speaks its wire protocol and nothing more: policy, budgets, redaction, output checks, retries and the evidence stay the gateway's. No caller changes.
  - One request, no streaming, no tools, temperature 0. The answer is held to the JSON Schema by the provider's schema-constrained output; `OutputCheck` and span grounding run on it as on any other.
  - No seed (`seeds = false`). The claim stays S10's: "replayable from the record", never bit-identical.
  - `modelDigest` is a pinned model version, never an alias that moves. Configuration with an alias is refused at start with one sentence.
  - A refusal by the model becomes `Completion.refused()`, recorded as `POLICY`.
  - No user or session identifier is ever sent.
- **`OpenAiCompatibleProvider`** moves onto `HostedHttp` and gains the same TLS, header and secret rules. Its wire format does not change.
- **Residency** is what the provider's configuration says. Production refuses `external` without the signed allowance over the exact provider list (`suci.llm.allow-external`, as built). ENVELOPE and personal-data Editions use `local` only.
- **Purpose.** A provider that is not `local` serves `EXTRACT` only. `LlmGateway.answer` refuses it in code, whatever a policy says (owner decision 7).
- **The Librarian's retrieval.** When the embedder in use leaves the host, the Librarian's search runs with `meaning=false`, and the answer record's `search_request` shows it. The reader's question never leaves through the Librarian.
- **Model card and exam.** A hosted LLM runs in production only with an APPROVED card (usage `EXTRACT`, `runtime{provider, model}`) and a Library Exam run on that pinned version. The exam's tokens are charged to a budget like any other call.
- **Budgets and evidence** are unchanged: reserve, call, settle; `llm_calls` records provider, pinned version, residency, hashes, tokens and cost.

## 5. The connection (`suci-hosted`, used by §1 and §4)
- `https` only, TLS 1.2 or later; the JDK's trust store plus an optional `ca-file`; an optional client certificate. Plain `http` only to a loopback address.
- Redirects are never followed. No proxy unless one is named.
- **Secrets:** the API key lives only in `secrets.ini`, a `-file` twin or the environment. Never in a database setting, a log, job detail, audit, status or an error text. The header name is a setting.
- **A provider's error body is never stored or shown** (it can echo the input). Sūci keeps the HTTP status and its own one sentence.
- **Linux and Windows.** `HostedHttp` is the JDK's `HttpClient` and Jackson, with no native code. File settings take Windows paths; nothing assumes POSIX permissions; every new script has its `.cmd` twin. `WINDOWS.md` gains the hosted settings.
- **Settings** are launch settings (the table of design §7; `suci.llm.provider.<name>.*` gains the TLS and header keys). No Admin override row can set them. A model's own facts are never settings: they are its identity.

## 6. API and console (s15-console, Sonnet)
- `GET /api/v1/search/models`; `POST /api/v1/search/models` (propose; 202 with a changeId); `POST /api/v1/search/models/{id}/use` (202).
- `GET` and `PUT /api/v1/embed-policies?under=` (widening 202, narrowing 200; unseen node 404).
- `GET /api/v1/search/status` gains the `EmbedStatus` fields, for administrators. Counts per node only for those who can see the node.
- Console: `/admin/search/models` (propose, canary, estimate, coverage, switch), `/admin/embed-policies`, the status page. The `search.model.set` approval states: "Every reader's query text will be sent to `<host>` (`<residency>`)."
- `suci-admin search reindex --model`, `search model list|drop-vectors`.
- A reader's results show nothing new. The existing "meaning search did not take part" covers a provider that is down.
- Errors are one sentence. `CONFIGURATION.md` and `LIMITS.md` are updated in the same merge.

## 7. Proof (s15-leakage: Fable designs, Opus builds; s15-bench: Sonnet, Haiku generators)
**No real provider and no network in any test.** `FakeEmbeddingsServer` and `FakeMessagesServer` are the JDK's `HttpServer` on a loopback port. They record every request and can be scripted: 429 with `Retry-After`, 401, 500, a 307, a slow answer, a wrong count, a wrong size, a vector not of length one, a changed model, a refusal. TLS is tested with a certificate made in the test.

**Leakage v9**, with 0 findings and a planted-leak control. S14 took v8. New probes:
- no ENVELOPE or personal-data passage, and no passage under a narrower policy, in any recorded request (embedding and LLM);
- no principal, node path, chunk id, Call Number or title in any recorded request;
- the API key in logs, audit, job detail, the settings API, status and error texts;
- a provider error body that echoes the input, searched for in the same places;
- a 307: refused, and nothing sent to the new address; `http` to a host that is not loopback stops the embedder at start;
- a policy read and write on a hidden node against a missing one: one 404;
- status counts as seen by a reader, and by an administrator who cannot see a node;
- an `ask` while a hosted embedder is in use: the question in no recorded request;
- `ANSWER` on a provider that is not local: refused;
- `SearchRoutesLeakageTest` and `PlanGuard`'s plan-shape test at 384 and at 1024, including `varbit <~> bit` with no cast;
- the "meaning partial" flag during a sweep, for readers of different scopes: identical;
- a planted leak on purpose (the policy check switched off in the test), which the suite must catch.

**Timing gate**, as S11 ended and S13 uses: two copied worlds, timed interleaved, the order-balanced paired shift two-sided within max(0.5 ms, 2%), K-S (pooled, 600 per side) reported beside it. Probes:
1. a reader's search while 10,000 hidden passages are being published and embedded, against 10: same answers, same shift, the same rate of falling back to words;
2. a search by a reader whose scope holds many passages kept inside, against none;
3. the meaning lane at 1024 on a carved scope, hidden-heavy against empty;
4. a policy read on a hidden node against a missing one.

**Evidence for done.**
- With no hosted setting, a packet capture of the test run shows no connection off the host, and the S11 parity and search tests pass unchanged.
- Start-up refusals, each with one sentence: `external` without the allowance; an allowance signed over another host or identity; a model alias; `http` off loopback.
- The canary: a changed model behind the same name stores nothing and audits `FAILED`.
- A switch at 1M passages, 384 → 1024 and back: readers' answers during the re-embed are byte-equal to before it; after the sweep every allowed passage has the new vector; going back sends nothing.
- A re-embed killed 20 times at random gives the same vectors as a clean run and charges each passage once.
- The reserved fifth: with the passage backlog saturating every cap, query p95 stays inside the 3 s patience.
- Search at 1024: recall@10 and p95 at 1M beside the 384 figures; storage per 10M stated, measured at 1M.
- The Tier 3 exam set through `FakeMessagesServer`: `llm_calls`, budgets and replay behave as for the local provider.
- The whole suite green on Linux, and the `suci-hosted`, `suci-embed` and `suci-llm` modules green on Windows.
- One full `verify` green, at the count the lead gives.

## 8. Lanes (at most two builders at once)
| Lane | Model | Owns |
|---|---|---|
| s15-foundation (first, alone) | Opus | §0. Sole editor of schema, `pom.xml`, `ServerConfiguration`, sitemap; the `Embedder` changes; `suci-hosted` signatures |
| s15-embedder | Opus | `suci-embed/hosted/*`, `EmbedSettings`, `EmbedConfiguration`, `EmbedderRegistry`, `EmbedStatus`, `EmbedJob`, `QueryVectors`, `FakeEmbeddingsServer` |
| s15-models | Opus; Fable gate | `PgVectors`, `MeaningLane`, `SearchModelChange`, `EmbedPolicy`, `EmbedPolicyChange`, `ReindexJob`, `ChunkIndexSweeper`, `suci-admin` commands |
| s15-llm | Opus; Fable gate | `HostedHttp`, `AnthropicProvider`, the `OpenAiCompatibleProvider` move, the `ANSWER` refusal, `FakeMessagesServer` |
| s15-console | Sonnet | §6 endpoints and screens; `CONFIGURATION.md`, `WINDOWS.md` |
| s15-leakage | Fable designs, Opus builds | v9, the timing gate |
| s15-bench | Sonnet; Haiku generators | the 1024 bench, the switch run, the kill runs, LIMITS figures |
| s15-gate (last) | Fable | — |

**Order:** foundation → embedder ∥ models → llm ∥ console → leakage ∥ bench → gate.
`s15-llm` needs only S10 and the foundation's `HostedHttp`, so it can start first if S14 is still open.

**Risks.**
- The vector columns and indexes change under proofs measured at 384. The plan-shape and route tests at two sizes are the guard; if `varbit <~> bit` needs a cast or changes the plan, the exact route is redesigned before anything else merges.
- A hosted model in an installation with much sealed content leaves many passages with no vector. The status page must make that plain before the switch, not after.
- Queries leaving is a disclosure by decision. If the owner does not accept decision 4, hosted embedding cannot ship at all.
- No seed on the hosted LLM: a replay miss gives a different answer. The exam must run on the pinned version, and the card must say so.
- The provider's wire format and its schema-constrained output move between versions. The lane reads the provider's current documentation before coding and pins the API version header.
- Two re-embeds of 10M passages cost real tokens. No test may run against a real endpoint; the owner runs any live check by hand.
- Windows has only been tested by the owner. Trust stores, file paths and secrets files are where it will differ.

**Deferred.**
- Cohere, Voyage, Bedrock and Vertex adapters (one class each, when a bank asks);
- hosted models for answers; a hosted Librarian;
- two models in use at once; a per-principal query-vector cache;
- redaction before embedding;
- running a provider's tokenizer (length stays in characters);
- a canary for hosted LLMs (the pinned version and the exam stand in);
- checking where an endpoint really is (residency is what configuration says);
- the Lens shelf bitmap (see below).

## Rulings on the open questions (Fable, as design lead)
The owner pre-approved decisions that Fable agrees with. Only ruling 7 still needs the owner. None of these edits S13, S14 or the sprint plan; where the lead must change another file, the ruling says so.

1. **Two S15 rows: this contract is S15. Semantic Diff and Impact Ripple move one sprint.**
   - *Reason:* both rows are full sprints under "two builders at once". The hosted work changes the vector columns under the search proofs, so it should land early in R3, before the pilot is sized. Diff and Ripple touch none of it.
   - Diff and Ripple need retention and hold (S16) less than S16 needs them, so they go first: they become S16, and S16–S17 each move one place. S18 (pilot onboarding) must not move, so S17's lighter half (access recertification, attestation campaigns) is the candidate to merge or carry into R4.
   - **For the lead, in `Suci_Sprint_Plan.md`:** make the "S15 (added)" row the S15 row; move "Semantic Diff; Impact Ripple" to S16; renumber or merge S16–S17 and say which S17 items carry. Diff and Ripple get their own contract, drafted two sprints ahead like this one.
   - *Rejected:* both in S15 as two tracks (four builders, two schema editors); hosted after Diff (the vector change lands closer to the pilot).
2. **The Librarian's search: `meaning=false` when the embedder in use leaves the host.** §4 stands. S14's `modes: all` means "all the modes the Librarian may use". The S15 `s15-llm` lane makes the one-line change in `LibrarySearch` for the caller `librarian` and updates the S14 probe in the same merge. S14 is built as written.
3. **Timing gate: the paired shift**, as the S11 gate ruled and S13 uses, with K-S reported beside it. This supersedes the hosted design's test 2. **For the lead:** S14 §7 should be refreshed to the same gate before S14 starts; that is S14's refresh, not this contract's.
4. **Limits measured at 384 are restated in LIMITS per size, and the S13 and S14 contracts stay as written.** The exact bound is 80,000 × 384 / N. A model over 384 is approved only up to the size the bench measured.
5. **The Lens shelf bitmap is not in S15.** It is deferred with no sprint until the S14 canvas bench misses its target on SQL. If it does, it goes into the Diff and Ripple sprint's contract. **For the lead:** when S14 is refreshed, "moves to S15" becomes "deferred until the bench asks".
6. **Schema number.** 0.27.0 is the forecast. The foundation lane takes S14's real closing version and steps one minor from it.
7. **Queries leave when a hosted embedding model is in use: decided by the owner (2026-12-29), accepted.** In the owner's words: "If hosted model is configured then there is no restriction." Once a hosted embedding model is configured and in use, every query's text is sent to it, with no further restriction on queries; `meaning=false` stays as the caller's opt-out and the `search.model.set` approval screen says it in one sentence. The production refusal of non-local models in `search.model.set` is dropped; the rules on passages (sealed content and personal-data Editions embedded `local` only, `external` only with a signed allowance) are unchanged.

**The four defaults, confirmed.**
- **Personal-data Editions are embedded by `local` only** (owner decision 5 above). One rule for Tier 3 and for embedding; it only narrows.
- **The hosted LLM protocol is the Anthropic Messages API**, with the OpenAI-compatible adapter hardened beside it (decision 6). Hosted LLMs serve `EXTRACT` only (decision 7).
- **Text sent to a hosted embedder is not redacted** (decision 8). Stated in LIMITS and on the approval screen; the policy and the sealed-content rule are the controls.
- **`suci-hosted` is a new module.** The lead adds it to `pom.xml` in the foundation. *Reason:* one place opens a connection off the host, so one place is reviewed and tested for TLS, redirects, secrets and error bodies.
