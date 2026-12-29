# Hosted or local embedding: one abstraction, chosen by configuration

**Status:** design, 2026-12-28. Nothing here is built. "Measured" means read from the code or schema on main (`4796b0b`); every figure not so marked is an estimate.

**The owner's request.** The embedding model is abstracted: it can be local or hosted, and Sūci handles either depending on configuration.

**Short answer.** The seam already exists (`Embedder`, with `OnnxEmbedder` and `WorkerEmbedder` behind it), so a hosted model is a third implementation, not a redesign. What is missing is around the seam: a model identity that is not a file hash, vectors of a size other than 384, a rule for what may leave the installation, and the model switch (`search.model.set` is named in the S11 contract and LIMITS but not built: `embed_model_used()` is a constant in the schema, measured). Build it in Release 3, not in S12 (§7).

## 1. Architecture
**Two things are configured, in two places, and that split stays.**
- **Which model is in use: the database** (`embed_models` and the model in use), changed by maker-checker. This is today's rule ("which model runs is not a setting") and it is right: the model decides what every stored vector means.
- **How each model is reached: launch settings** (`suci.search.embed.*`). A file model runs `in-server` or on the `worker`; a hosted model is reached at an HTTP endpoint.

A node builds one embedder per model it needs through a new `EmbedderRegistry.forModel(model)`: the model in use, and during a switch the model being moved to (§5). `EmbedJob` and `QueryVectors` ask the registry; neither knows which kind answers.

**Provider types**
| Path | Class | Leaves the host | Model identity |
|---|---|---|---|
| `in-server` (default) | `OnnxEmbedder` | no | SHA-256 of `model.onnx` |
| `worker` | `WorkerEmbedder` (gRPC) | to the worker | the same file hash |
| `hosted` | new `OpenAiEmbedder` (HTTP) | yes | identity hash (§2) |

**Is the interface right?** Nearly. Five small changes, all in `suci-embed/Embedder.java`:
```java
record Pin(String modelId, String sha256, int dimensions) {}                 // sha256: the file's, or the identity's (§2)
record Info(String path, String residency, int maxBatch, boolean leavesHost) {}
record Facts(String path, String sha256, Map<String, String> runtime) {}      // runtime: onnxruntime, cpuIsa… or protocol, endpointHost, revision
record Answer(List<float[]> vectors, int truncated, long tokens, Facts facts) {}  // tokens: the provider's count, 0 when it gives none
Answer embed(List<Text> texts, Kind kind, Pin pin);                           // Unavailable gains retryAfter (may be null)
Info info();
```
- `Kind` (QUERY, PASSAGE), `Unavailable` (try later), `Refused` (never store), `usable()` and the shared `check` (count, size, length one, no NaN) stay as they are.
- **Batching:** the caller sends at most `batch` texts; an implementation may split further (`OnnxEmbedder` runs one text at a time; hosted sends one request per batch).
- **Health:** `usable()` plus `EmbedStatus`, which gains the path, residency, the last failure sentence and the backlog.

**First hosted protocol: OpenAI-compatible `POST /v1/embeddings`.** One adapter covers OpenAI, Azure OpenAI, most bank API gateways, and local servers (vLLM, llama.cpp, Ollama, TEI). `suci-llm` already has `OpenAiCompatibleProvider` for chat (measured), so the bank's reviewers see one protocol. Request: `{model, input: [...], encoding_format: "float", dimensions?}`; nothing else, and never the `user` field. Text ids sent are positions in the batch, never chunk ids or paths.
- **Later, each as one class behind the same interface, only when a bank asks:** Cohere and Voyage (they take `input_type` instead of a prefix), Bedrock (SigV4), Vertex (Google auth). None changes the schema or the callers.
- **Linux and Windows:** the hosted path is the JDK's `HttpClient` and Jackson, no native code, so it is the same on both. The in-server path already carries ONNX Runtime's Windows library.

## 2. Model identity and dimensions
**Identity of a hosted model.** There is no file, so the identity is a canonical JSON document (sorted keys, UTF-8) and `embed_models.sha256` is its SHA-256. The column keeps its name and its check; its meaning becomes "the file's hash or the identity's".
```json
{"kind":"hosted","protocol":"openai-embeddings/1","family":"azure-openai","model":"text-embedding-3-small","revision":"1",
 "dimensions":512,"sendDimensions":true,"normalise":"client","queryPrefix":"","passagePrefix":"","maxInputChars":8000,"rounding":"fp16"}
```
- **The endpoint is not part of the identity.** A bank that moves its gateway to another host must not have to re-embed. The host is a setting and is written to every audit record.
- **`revision`** is what the operator declares (an Azure deployment's model version, a gateway's release). **Prefixes** matter for E5-style models served locally (`query: `, `passage: `). **`normalise: client`** means Sūci scales to length one itself, then rounds to 16-bit floats as today; a zero vector is `Refused`.
- **`maxInputChars`:** Sūci cannot run a provider's tokenizer, so it cuts by characters and counts `truncated`. A provider's "input too long" answer is `Refused` with one sentence, never a silent retry with less text.
- **A name can hide a changed model.** So the row also stores a **canary**: the vectors of eight fixed public sentences, taken when the model is proposed and shown to the checker. The embedder repeats them at start, every 24 hours and before each re-embed. Any cosine under 0.999 makes it unavailable, stores nothing and writes `embed.model.drift` `FAILED`. (Hosted vectors are not bit-stable, hence a tolerance. The contract's "identical on the certified image" claim applies to the in-server path only; LIMITS says so.)
- **Model card (S12):** `models.lock` v2 already allows `runtime{provider, model}` with no files for a hosted LLM (measured in S12 §2); the same form is allowed for role `embed`. Production embeds only with an APPROVED card, as for any model.

**Schema (the one file; no migration)**
| Object | Change |
|---|---|
| `embed_models` | add `kind` (`file`, `hosted`), `identity JSONB`, `canary JSONB`; `dimensions` limited to 128–2000 |
| `embed_model_in_use` | new, one row (`model_id`, `since`, `change_id`); `embed_model_used()` reads it instead of returning a constant |
| `chunk_vectors.embedding`, `chunk_index.embedding` | `halfvec(384)` becomes `halfvec` with no size; a trigger on `chunk_vectors` refuses a vector whose size is not its model's |
| `chunk_bits.bits` | `bit(384)` becomes `varbit`; `chunk_index_vectors` drops its `::bit(384)` cast |
| HNSW index | one per model, on an expression: `((embedding::halfvec(N))) halfvec_ip_ops WHERE model_id = '…'`, made by a new function `embed_model_index(model_id)` when a model is approved; the seeded one becomes the `N = 384` case |
| `embed_policies` | new, the shape of `llm_policies`: `scope_path`, `max_residency`, `locked`, bitemporal, `change_id` (§3) |
| `embed_usage` | new, a daily count per model and kind: requests, texts, tokens, failures |

- **Why not a table per model:** every search statement, the refresh, the shred cascade and the leakage tests name `chunk_index` and `chunk_bits`; a table per model would fork all of them. One column and a partial expression index per model is what pgvector documents for mixed sizes.
- **Search routes.** `MeaningLane` already writes the model id as a literal (measured); it also writes `::halfvec(N)` on both sides so the planner matches the expression index. Route shapes do not change. The exact route's cost grows with the number of bits, so its bound becomes 80,000 × 384 / N passages.
- **Storage (estimate, 10M passages):** two 16-bit copies of each vector, so about 7.7 GB at 384, 20 GB at 1024 and 31 GB at 1536, before the graph. Recommend 384–1024; ask the provider for fewer dimensions where it can (`sendDimensions`).
- **Leakage proofs.** The proofs are about which rows a statement reads, and that does not change with N. But they were measured at 384: `PlanGuard`'s plan-shape test must cover the expression index, and `SearchRoutesLeakageTest` and the bench run again at a second size (1024) before a larger model may be approved. The lane must confirm that `varbit <~> bit` resolves without a cast and uses the same plan.

## 3. Data rules
**Residency.** Each hosted endpoint declares one of the classes `LlmGateway` uses: `local` (this installation's own model server), `bank-cloud` (the bank's tenancy), `external`.
- **Production refuses `external`** unless the owner's signed allowance is present: the same mechanism as `suci.llm.allow-external` (`ExternalAllowance`, measured), under its own key. `bank-cloud` needs no allowance but still needs everything below.
- **Sealed content never leaves.** A passage of an ENVELOPE Edition goes only to an embedder of residency `local`. No setting or policy overrides this.
- **Per node: `embed_policies`.** The furthest a subtree's passages may travel to be embedded; the nearest policy wins; `locked` stops a wider one below. With no policy the answer is `local`, so approving a hosted model sends nothing until a policy is widened. Widening is maker-checker (`embed.policy.set`); narrowing applies at once. Narrowing does not delete vectors already made (the text has already left; deleting them only loses search). A policy request on a node the caller cannot see gives 404.
- **Turning it on takes three separate acts:** the operator names the endpoint in launch settings; two administrators approve the model (`search.model.add`, then `search.model.set`); two administrators widen a policy. The approval screen for `search.model.set` states: "Every reader's query text will be sent to `<host>` (`<residency>`)."
- **Queries leave too.** A query must be embedded by the model the passages were embedded with, so when the model in use is hosted, every meaning query goes to the provider, whatever is being searched. A caller keeps a query inside with `meaning=false`. **The Librarian (S14) is local-only:** its retrieval asks with `meaning=false` unless the embedder in use is `local`.
- **A passage that may not leave gets no vector** and is found by words and concepts. This is the cost of using a hosted model in an installation with sealed or restricted content (§4).

**The connection**
- `https` only, TLS 1.2 or later, the JDK's trust store plus an optional `ca-file`; an optional client certificate (bank gateways often want mutual TLS). Plain `http` is accepted only to a loopback address. Redirects are never followed. No proxy unless one is named.
- **The API key** is `suci.search.embed.hosted.api-key`, a secret: only in `secrets.ini`, a `-file` twin or the environment (`OverrideRows` already refuses secrets in database settings, measured). It is never in logs, job detail, audit, status or an error text. The header name is a setting (`Authorization: Bearer` by default, `api-key` for Azure).
- **A provider's error body is never stored or shown** (it can echo the input). Sūci keeps the HTTP status and its own one sentence.

**Audit** (ALLOWED, DENIED, FAILED only; hashes and counts, never text)
- `embed.hosted.send`, one per passage job: Edition, passage count, characters, tokens, a SHA-256 over the passages' own hashes, model, endpoint host, residency. `FAILED` after the last attempt.
- An Edition that policy keeps inside is not queued, as an Edition with no embedder is not queued today; it is counted in status, not audited one by one.
- A search's existing audit record gains the embedder path and residency. `embed.model.drift`, `search.model.add`, `search.model.set` and `embed.policy.set` are records of their own.

**What the reader sees.** Nothing new in a result. The answer already says when meaning search did not take part; that covers a provider that is down. Administrators see the model, host, residency, backlog and the count of passages kept inside on the status page.

## 4. Failure and cost
| Matter | Rule |
|---|---|
| Query | one attempt, 2 s connect and 2.5 s total, inside today's 3 s patience; on failure words and concepts answer and the 10 s pause applies (or the provider's `Retry-After`, at most 60 s) |
| Passages | 60 s deadline; 3 attempts; back-off 200 ms doubling with jitter to 30 s; `Retry-After` honoured to 60 s |
| 429 and 503 | `Unavailable(retryAfter)`; the job returns to the queue with that delay |
| 401 and 403 | `Unavailable`, one `FAILED` audit record, tried again every 5 minutes; never retried in a loop |
| Other 4xx, wrong count or size | `Refused`: the job fails for good with one sentence |
| Circuit | 5 failures in a row stop passage calls for 30 s, doubling to 10 minutes |
| Batch | 32 texts by default (1–256) and at most `batch-chars` characters |
| Caps | `requests-per-minute`, `tokens-per-minute`, `tokens-per-day`, enforced by Sūci before the provider does; a fifth of each is reserved for queries and passages can never take it |
| Backlog | the work queue, as today; the Dock shows the count and the age of the oldest job |
| Metrics | requests, texts, tokens, latency, 429s, failures, circuit state, backlog, passages kept inside, by model and kind |

**Mixing local and hosted: decided, no.** One model in use for the whole installation.
- Distances from two models cannot be compared, so mixing means two meaning lanes, two graphs and a fusion rule for every search: twice the cost, a second set of leakage proofs, and an answer whose shape would tell which documents are sealed.
- The honest consequence: **an installation with much sealed or restricted content should stay on the local model**, where everything has a vector. Hosted suits an installation whose content may travel to the bank's own gateway. The default stays `in-server`.
- **Cost of embedding 10M passages (estimate):** about 3 billion tokens. At a typical small-model price that is tens to a few hundred US dollars, and 10 to 50 hours at 1–5 million tokens a minute. The proposal screen shows the token estimate before anyone approves.

## 5. Switching models (either direction)
1. **Propose and approve the model** (`search.model.add`): the row, its identity or file hash, its canary, its card; the approval creates its index, which is empty and so instant.
2. **Re-embed alongside:** `suci-admin search reindex --model <id> [--under <node>]` writes the new model's rows into `chunk_vectors` beside the old ones (its key is already `(chunk_id, model_id)`, measured). Readers keep searching the old model's vectors in `chunk_index`; nothing they see changes. The node holds both embedders through the registry.
3. **Switch** (`search.model.set`): refused unless at least 99% of the passages that policy allows have the new vector. On approval `embed_model_in_use` changes and the refresh sweeper copies the new vectors into `chunk_index` and rebuilds `chunk_bits`, one document at a time under its lock.
4. **During the sweep** (estimate at 10M: one to two hours, mostly graph inserts) a query is embedded with the new model and the meaning lane finds only documents already swept; words and concepts cover everything. The answer says meaning search is partial; that flag is one fact for the whole installation, not for a scope. Do it off-hours.
5. **Going back** is another `search.model.set` and another sweep: the old vectors stay in `chunk_vectors` until an administrator drops them, so no text is sent again and nothing is paid twice.

**Not two models side by side in `chunk_index`.** A second vector column and graph would double the index memory at 10M for a window of an hour or two.

## 6. Leakage
What a hosted embedder adds, and the answer to each:
- **The provider sees content.** Every passage policy allows and every query. It gets no reader identity, no node path, no chunk id. This is disclosure by decision, recorded in the approvals of §3; LIMITS states it.
- **Shared rate limits could show hidden volume.** If a burst of publishing under a hidden node used up the provider's quota, a reader's meaning lane would fail and the reader could infer the burst. The reserved fifth for queries (§4) and Sūci's own cap below the provider's keep queries independent of the passage backlog. This is the same idea as today's separate query permits.
- **Provider time.** It depends on the query text alone, not on hidden rows; the 25 ms padding and the 500 ms budget stay as they are.
- **No query-vector cache shared between readers** (a faster repeat would tell that someone else asked the same thing). If cost ever calls for a cache, it is per principal.
- **Counts.** Backlog and "kept inside" counts are installation-wide and for administrators; per-node counts only for those who can see the node.
- **Redirects and error bodies** are closed in §3.

**Tests (leakage suite, next version; 0 findings and a planted-leak control)**
1. The fake provider records every request. No ENVELOPE passage and no passage under a narrower policy appears in it. Control: with the policy check switched off in the test, the suite catches it.
2. Hidden publishing of 10 against 10,000 passages while a reader searches: identical answers, K-S D < 0.1 on the meaning lane's time unpadded, and no difference in how often it falls back.
3. The API key appears nowhere: logs, audit, job detail, settings API, status, error texts.
4. A 307 from the provider is refused and nothing is sent to the new address; `http` to a host that is not loopback stops the embedder at start with one sentence.
5. `SearchRoutesLeakageTest` and the plan-shape test at 384 and at 1024.

## 7. Implementation plan
**Settings** (launch settings, prefix kept)
| Key | Default | Meaning |
|---|---|---|
| `suci.search.embed.mode` | as today | how a **file** model runs: `in-server`, `worker`, `off` |
| `…hosted.base-url`, `…hosted.path` | none, `/v1/embeddings` | the endpoint; none means no hosted model can be approved or used on this node |
| `…hosted.residency` | none (required) | `local`, `bank-cloud`, `external` |
| `…hosted.api-key`, `…hosted.auth-header` | none, `Authorization` | the secret and where it goes |
| `…hosted.ca-file`, `…hosted.client-cert-file`, `…hosted.client-key-file`, `…hosted.proxy` | none | TLS and route |
| `…hosted.requests-per-minute`, `tokens-per-minute`, `tokens-per-day`, `batch-chars` | 300, 1,000,000, none, 100,000 | caps (§4) |
| `suci.search.embed.allow-external`, `…allow-external-signature` | false, none | the owner's allowance for production |

The model's own facts (name, revision, dimensions, prefixes, normalisation) are **not** settings: they are the identity in `embed_models`, given in the `search.model.add` proposal.

**Foundation (the lead, first, alone):** the `Embedder` changes of §1 with both existing implementations adapted; the schema of §2; the signatures `EmbedderRegistry.forModel` and `EmbedPolicy.allows(edition, residency)`.

| Lane | Owns (disjoint) |
|---|---|
| **A: the hosted embedder** (Opus) | `suci-embed`: new `hosted/OpenAiEmbedder`, `HostedIdentity`, `RateGate`, `Canary` and tests; `suci-app/search`: `EmbedSettings`, `EmbedConfiguration`, new `EmbedderRegistry`, `EmbedStatus`, `EmbedJob`, `QueryVectors`; new `FakeEmbeddingsServer` (test); `docs/CONFIGURATION.md` |
| **B: models, policy, switch, proof** (Opus) | `PgVectors`, `MeaningLane` (the size cast and the exact bound), new `SearchModelChange` (`add`, `set`), new `EmbedPolicy` and `EmbedPolicyChange`, `ReindexJob` (`--model`), `ChunkIndexSweeper`, the `suci-admin` commands, the leakage tests of §6, `SearchBenchRun` at 1024, `docs/LIMITS.md` |

**Tests.** No real provider and no network: `FakeEmbeddingsServer` is the JDK's `HttpServer` on a loopback port, giving deterministic vectors from a hash of the text, and scripted to answer 429 with `Retry-After`, 401, 500, a 307, a slow answer, a wrong count, a wrong size, a vector not of length one and a changed model (canary). TLS rules are tested with a certificate made in the test. Existing `FakeEmbedServer` and `OnnxParityTest` keep covering the other two paths unchanged.

**Size (estimate).** Foundation 2 days. Lane A about 1,400 lines and 900 of tests, 4–5 days. Lane B about 1,200 and 1,000, 5–6 days, plus the bench and leakage runs at a second size. About two weeks of calendar time with the gate.

**Sprint: Release 3, not S12.** S12 closes R2 and its never-cut list is full. This design changes the vector columns and indexes that the 10M bench and the leakage proofs were measured on, days before the gate that depends on them. The hosted language-model adapter was postponed out of R2 for the same reason and shares the residency, allowance, secret and TLS pieces. Build both in one sprint after S14 (S15). R2 ships with the abstraction that exists today: in-server by default, the worker by setting.

## Owner decisions
1. **Sprint:** S15 (R3), with the hosted language-model adapter. Recommended. The alternative is to delay the `r2` tag by about two weeks.
2. **Queries leave when a hosted model is in use** (§3), with `meaning=false` as the caller's way out. There is no technical alternative short of staying local; the owner should accept this in words.
3. **`bank-cloud` in production without the owner's signed allowance; `external` only with it.** Recommended, as for Tier 3.
4. **Schema before the `r2` tag?** Changing only the column types of §2 now (no hosted code) would spare R2 installations a rebuild when R3 arrives, at the price of re-running the bench and leakage proofs before the gate. Recommended: no; R2 stays as measured.
