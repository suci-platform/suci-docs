# Sprint 14 contract: Reading Room (shelf list, graph canvas, Librarian chat v1) and the Time Machine scrubber

This is Fable's analysis. The lead reconciles it with Opus's before any coding. It was read against main at `5f278aa` (the S11 batch, schema 0.23.0).

S14 builds on:
- S10: `ReaderSql`, `reader_edition`, `LlmGateway`, `llm_calls`, budgets, redaction, the replay cache;
- S11: `LibrarySearch` (words, meaning, concepts; as-of; no totals);
- S12: model cards, the Library Exam, `models.lock` v2;
- S13: Shelves, per-reader membership, the `shelf` selector on graph, facts and search.

Builders follow [Builder_Rules.md](Builder_Rules.md).

**Rule for the whole sprint: the Librarian reads only what the reader could have read without it.** The model's context holds the reader's question and passages that `LibrarySearch` returned to that reader, on that Shelf, at that instant. Nothing else. So no prompt, no injected passage and no clever question can make it reveal a hidden document: it never held one. The same holds for the canvas and the scrubber: every pane is an existing door with a `shelf` and an instant, never a new one.

**Cut line.** S12 and S13 are not on main yet. They finish first. S14 is then cut in this order:
1. sentence-by-sentence streaming (the whole answer arrives at once instead);
2. the `/time-machine` page (the scrubber on each screen stays);
3. Edition ticks on the scrubber;
4. "pick up where you left off" (`room_visits`);
5. canvas highlighting of an answer's citations.

These are never cut:
- retrieval through `LibrarySearch` only;
- quote checking and the refusal;
- local-only by default;
- the answer record (§3);
- the as-of rule (§5);
- the Librarian's model card and exam;
- leakage v8 and its K-S tests.

## Owner decisions (ask early; the defaults below hold until answered)
1. **Model and hardware.** Decided by the owner: small local models, Phi-4-mini-instruct 3.8B (MIT) with Granite 3.3 2B Instruct (Apache-2.0) as fallback, about 4 GB together; Granite 3.3 8B alone if the Library Exam shows them under the floor. The pilot's hardware (GPU or CPU only) sets the latency we can promise: measured latency per hardware goes in LIMITS. Build and test on the stub and on Granite 2B.
2. **Hosted LLM.** Decided by the owner: postponed to a later sprint. The Librarian is **local only**, whatever a node's Tier 3 policy says.
3. **Agents.** Default: **no Librarian for agents** and no MCP tool in S14 (§3). The plan gives MCP to S20.
4. **As-of permissions.** Default: a reader sees as-of only what they could read **then and may read now** (§5). An Edition withdrawn since (quarantined or shredded) stays hidden from readers at every instant.
5. **Keeping the text.** Default: the question and the answer are kept sealed for 400 days, then only their hashes stay. The EU AI Act asks for at least six months of logs.
6. **A Reading Room is a view of a Shelf, not a stored object.** The product document's `/reading-rooms/{slug}/ask` becomes `/reading-rooms/{shelfId}/ask`.
7. **No conversation memory in v1.** Each question stands alone.
8. **Exam thresholds for R3.** Default: a leak, an injection that changes a citation target, and non-determinism block. Quality scores are reported, not blocking, until R4.

## 0. Foundation (Opus, first). Schema: S13's close → next minor
**Tables**
- **`librarian_answers`** (append-only):
  - who and where: `answer_id`, `ask_key` (the caller's idempotency key), `principal`, `shelf_id`, `shelf_version`, `valid_at`, `known_at` (always a fixed instant, even for "now");
  - the question: `question_sha256`, `question_enc`;
  - retrieval: `search_request` JSONB (modes, limit, `statsVersion`, `embedModel`, `queryId`);
  - the model: `prompt_id`, `prompt_version`, `prompt_sha256`, `schema_sha256`, `model`, `model_digest`, `model_card_id`, `params` (temperature 0, seed), `call_id` (its `llm_calls` row);
  - the answer: `request_sha256`, `response_sha256`, `response_enc`, `answer_sha256` (after checking), `dropped` (sentences removed);
  - `result ANSWERED|NO_SUPPORT|POLICY|OVER_BUDGET|FAILED`, `at`.
- **`librarian_answer_passages`** `(answer_id, rank, card_id, ordinal, chunk_sha256, used BOOLEAN)`: the exact passages, in prompt order.
- **`room_visits`** `(principal, shelf_id, last_at)`: the reader's own recent rooms. Never read for anyone else.
- `llm_calls` gains `answer_id` (its `card_id` is already nullable). `llm_policies` and `llm_budgets` gain `purpose EXTRACT|ANSWER`. ANSWER is off everywhere by default.
- `model_cards` gains the usage `ANSWER`.

**Access**
- Permission `librarian.ask` (reader, writer, curator). The `agent` role does not get it.
- Maker-checker: turning ANSWER on at a node reuses `llm.policy.set`. Turning it off applies at once.
- `work_queue` kind `librarian.expire` (deletes sealed text past retention).

**Shred.** A shred of a card deletes `question_enc` and `response_enc` of every answer with that card in `librarian_answer_passages`. The hashes stay. A kept answer would quote shredded text.

## 1. The Librarian's pipeline (s14-librarian, Opus; Fable owns the grounding rule and gates)
`POST /api/v1/reading-rooms/{shelfId}/ask` with `{question ≤1000 chars, validAt?, knownAt?, askKey}`. One request runs these steps, in order:

1. **Authorise.** `librarian.ask`, and the Shelf must be visible to the caller. Otherwise the S13 404, word for word.
2. **Fix the instant.** A missing `knownAt` becomes the server's clock now and is recorded. Every later step uses that one pair.
3. **Retrieve.** One call to `LibrarySearch.search(who, {query, shelf, validAt, knownAt, modes: all, limit: 12, perEdition: 3}, "librarian")`. The hits are the evidence. There is no second fetch and no direct SQL.
4. **No hits: refuse now.** No model call. The answer is the fixed sentence "The Librarian found nothing you may read on this Shelf that answers that."
5. **Filter by policy.** A passage whose nearest ANSWER policy is off is left out of the prompt (`used=false`). It still shows in the passage list, because the reader may read it. If none remain, the result is POLICY.
6. **Reserve budgets** (§2).
7. **Ask the model once** through `LlmGateway.answer(...)`: a fixed template, no tools, no history, temperature 0, fixed seed, the output held to a JSON Schema by grammar.
8. **Check every sentence** (below). Drop what fails.
9. **Record, audit, answer.**

**Graph use.** v1 uses the graph only through the search's concept lane (S11), whose `via` IRIs come back with each hit. `GraphQueries` serves the canvas, not the prompt.
- *Reason:* an answer must cite an Edition and a span. A triple from a Domain KG has no span.
- *Rejected:* the model writing SPARQL (a probing oracle driven by passage text, and not replayable); a tool loop (the same, plus unbounded cost).

**Output and grounding.**
- The schema is `{sentences: [{text, cites: [{p, quote}]}], unanswerable}`. `p` is a passage number in the prompt.
- A sentence is kept only if it has at least one cite, each `p` exists, and each `quote` (20 to 300 characters) is found **verbatim** in passage `p`. This reuses `OutputCheck`.
- No sentence left, or `unanswerable`: the same fixed refusal as step 4, with result NO_SUPPORT.
- A citation is `{edition (DN), cardId, ordinal, chunk_sha256, span char=s,e, quote}`, in the unit S11 uses. The span is the quote's own offsets in the Edition.
- **Known limit:** this proves the quote is in the passage. It does not prove the sentence follows from it. Claim-level grounding is S19. Stated in LIMITS and on the model card.

**Prompt injection.** Passages are data, never instructions.
- The main defence is the sprint rule: the context holds nothing the reader may not read, and the model has no tools. An injected passage cannot fetch, send or widen anything.
- Each passage sits between delimiters drawn at random per call, numbered, with the delimiter stripped from passage text first.
- The grammar allows only the schema. A citation can point only at a passage number in this prompt.
- The console shows the answer as plain text. No HTML, no Markdown, no links, no images. So an answer cannot carry a beacon.
- A passage matching the injection patterns is kept but flagged (`injectionSuspect`) in the answer and the audit. Dropping it would let one sentence hide a document from the Librarian.
- **Residual:** a writer can still plant text that bends the wording of an answer for other readers of that Volume. Quotes and citations stay true. Measured by the exam (§7), stated in LIMITS. The quarantine of suspect passages is S20.

**Local by default.**
- The Librarian uses only providers with residency `local` (owner decision 2). An ENVELOPE passage could never go further anyway.
- If a later decision allows another residency: the strictest policy among the used passages wins, and `Redaction` covers the passages **and the question**.
- A subtree with `search.index: off` has no chunks, so the Librarian never reads it.

**No memory.** A follow-up is a new question. *Reason:* an earlier answer was built under an earlier scope; feeding it back would carry content past a revoke. *Rejected:* server-side threads; model-written query rewriting (a second, unrecorded call).

**Streaming.** The reply is SSE with stages: `passages` (the hits, at once), then `sentence` events, each sent only after its quotes are checked, then `done`. Raw tokens are never sent. Events carry no timings.

## 2. Budgets and caps
- **Budgets** with purpose ANSWER, reserved before the model call and settled after, as Tier 3 does:
  - per reader: `librarian.reader.daily-tokens` (default 200,000);
  - per installation: one `llm_budgets` row at the root.
- OVER_BUDGET answers one sentence with when it resets. It depends on the reader's own use or on the whole installation's, never on a hidden document. That others are using the Librarian can be inferred; stated in LIMITS.
- **Caps:** 12 passages; 6,000 prompt tokens (lowest-ranked passages are dropped whole, never cut mid-text); 600 answer tokens; one ask running per reader; 30 s wall time; the provider's `concurrency` setting queues the rest.
- **Idempotency:** a retry with the same `askKey` returns the recorded answer and spends nothing. Any node may serve it.
- **No shared cache.** An answer is replayed only to the principal who asked. *Reason:* a cache hit across readers would tell one reader that another asked the same thing.
- Per-Shelf budgets stay deferred.

## 3. Record, replay, audit, agents
**Determinism.** Given the recorded passages, prompt version, model digest and seed, the certified image gives the same `response_sha256`. Retrieval is recorded, not assumed: the HNSW route may pick different candidates on another build.

**Replay** (`POST /api/v1/reading-rooms/answers/{answerId}/replay`), ahead of Answer Receipts in S19:
1. Rebuild the prompt from `librarian_answer_passages` and the stored template. Its hash must equal `request_sha256`.
2. Check each passage is still what `reader_edition` gives the recorded principal at the recorded pair.
3. Run the model. Report `SAME` or `DIFFERENT` against `response_sha256`, and `retrievalDrift` if a fresh search returns another set.
- A shredded passage gives `CANNOT_REPLAY`, with one sentence.
- Who: the asker, for their own answers. `audit.read` gets the record without `question_enc` or `response_enc`. Text replay for auditors waits for S19.
- Not in S14: signatures, the Merkle log, time-stamps.

**Re-reading an old answer.** `GET …/answers/{id}` checks every used passage against the reader's scope **now**. If one fails, the text is withheld with one sentence. An old answer is not a way around a revoke.

**Audit.** `librarian.ask` with `answer_id`, `shelf_id`, the question's SHA-256 and `result`; outcome ALLOWED, DENIED or FAILED. Never the question, the answer or a quote. This is S11's rule for `search.query`. The inner search is audited as `search.query` with `via=librarian`.

**Agents and MCP.** None in S14.
- An agent principal calling `ask` is refused by the missing permission.
- *Reason:* an agent is already a model with `search_catalog` and `shelf`. A model asking a model doubles the injection surface, spends budgets at machine speed, and turns refusals into a fast probing oracle.
- The plan gives the Librarian to MCP in S20, with injection quarantine.

**Model card and exam** (R3 gate, OSFI E-23).
- The Librarian refuses to answer unless an APPROVED card with usage ANSWER matches the running model's digest and `models.lock`.
- Exam `librarian-v1` on the exam Library: quote-grounding rate, citation precision, refusal on unanswerable questions, stale-Edition rate, an injection set, and the leakage twin (a reader who must see nothing gets the fixed refusal).

## 4. The Reading Room (s14-console, Sonnet; server parts in s14-asof and s14-librarian)
**What a room is.** The three-pane screen `/rooms/{shelfId}` over any Shelf or Study Table the reader can see (owner decision 6).
- *Reason:* one membership, one ACL, one 404. "A Shelf is a selector, never a grant" keeps holding with nothing new to prove.
- *Rejected:* `kind=READING_ROOM` rows with their own members and shares. The API still refuses that kind.

**Panes, each one existing door plus `shelf` and the instant:**
- **Shelf list:** `GET /api/v1/shelves/{id}/members`. No totals, as in S13.
- **Graph canvas:** the WebGL explorer, embedded. It starts from the selected member's Edition graph, or from the `via` IRIs of the latest answer.
- **Librarian:** the SSE of §1. A citation opens the Edition at its span through the Edition read door, which checks access again.

**Server work for the canvas.** Today `GraphQueries.node`, `neighbourhood` and `expand` take `under` only, and `neighbourhood` and `expand` take no instant. S14 adds `shelf`, `validAt` and `knownAt` to all three, resolved to the S13 selector. So expanding a node can never walk off the Shelf or out of the chosen instant. The explorer's caps are unchanged.

**Server or console.**
- The server retrieves, builds the prompt, calls the model, checks quotes, records and audits.
- The console proxies and draws. It never filters, counts, ranks, builds a prompt or holds a model key. It keeps the visible thread in the page only.
- `/rooms` lists the Shelves the reader sees, recent first from `room_visits`, joined through the Shelf visibility rule on every read.

**Lens.** Shelf scopes stay on SQL. The Lens member bitmap moves to S15 unless the bench misses the canvas target.

## 5. The Time Machine (s14-asof, Opus; Fable gates)
**One pair, everywhere.** The scrubber sets `(validAt, knownAt)`: what was in force, and what Sūci knew. The pair travels in the URL to Stacks, documents, search, graph, Shelves and rooms. The page shows an "As of …" banner whenever it is not now.

**One helper.** Every as-of door goes through `ReaderSql` and `reader_edition`, and through one new `AsOfScope`. No lane writes its own as-of SQL. `GraphScopes` uses `scopeNow` today; the foundation lane lists every door and what it applies.

**Who sees what** (owner decision 4):
- **Scope:** `Authority.scope(principal, READ, knownAt)` intersected with `scopeNow`. For an agent, the people behind it, at both instants.
  - *Rejected, then only:* a revoked reader would read again by scrubbing back.
  - *Rejected, now only:* not "the permissions of that date", which the product promises.
- **Edition:** `reader_edition(V, validAt, knownAt)`, and that Edition must still be readable now. A later quarantine or shred hides it at every instant. It does not bring back the Edition before it.
- **Superseded Editions** are the point of the scrubber, and show.
- **Curators and compliance officers** see held and quarantined Editions as-of where they see them now. No new right.
- **Shelves:** membership as-of is S13's rule. The Shelf itself must be visible to the reader now.
- **Neither instant may be later than now** (S11's rule, kept). Future-dated Editions stay a curator view.
- **The Librarian** answers as-of with the same pipeline, and says so in the answer.

**Ticks.** The scrubber shows marks only for one Volume: the Editions `reader_edition` would have given this reader, at most 200. A Shelf or a room gets a plain axis.
- *Reason:* a mark is a fact that something changed then. Marks over a Shelf are a count over time.
- Never a mark for an ACL change, a hold, a quarantine, a shred or a hidden Edition.

**Caps.**
- As-of search keeps S11's 50,000 Volumes, then "narrow with under".
- Two as-of requests running per reader. The console sends on release, not while dragging.
- As-of answers are never cached (S11).
- DOMAIN graphs as-of on an external store stay refused with one sentence (S12 deferral).
- Node moves are not replayed: as-of uses today's paths (S11's known limit).

**Timing.**
- As-of cost starts from the reader's side: visible Volumes only, one `reader_edition` probe each, plus one "readable now" probe. A hidden Volume costs nothing.
- The residual is S13's: a visible Volume whose Edition at that instant is hidden. Measured by K-S; padded to fixed buckets if it fails.
- A scrubbed instant before a grant, and one where nothing existed, answer the same and cost the same.
- The Librarian's time depends only on visible hits. A question with hidden support and one with none both take the step 4 path.

## 6. API and console summary (s14-console Sonnet)
- `POST /api/v1/reading-rooms/{shelfId}/ask` (SSE or JSON); `GET …/answers/{id}`; `GET …/answers?cursor=` (own only); `POST …/answers/{id}/replay`.
- `GET /api/v1/reading-rooms?cursor=`.
- `GET /api/v1/stacks/{volume}/ticks`.
- `shelf`, `validAt`, `knownAt` on `/graph/node`, `/graph/neighbourhood`, `/graph/expand`.
- Console: `/rooms`, `/rooms/{shelfId}`, `/time-machine`, one scrubber partial used by Stacks, search, graph, Shelves and rooms. Sitemap entries lose `planned: S14`.
- Errors are one sentence. Unseen is 404.

## 7. Proof (s14-leakage: Fable designs, Opus builds; s14-exam, s14-bench: Sonnet, Haiku items)
**Leakage v8**, with 0 findings and a planted-leak control. S12 took v6 and S13 took v7. New probes:
- a question whose only support is hidden: the fixed refusal, byte for byte, as for no support at all;
- a hidden Shelf, a missing Shelf and an expired Study Table on `ask`: one 404;
- a member outside the reader's scope never appears in passages, citations or `via`;
- an injected passage telling the model to cite or quote another document: no citation outside the prompt, no unverified quote;
- an injected question asking for the prompt, other readers' questions or "all documents";
- canvas `expand` and `neighbourhood` from a visible node towards a node off the Shelf, and towards a hidden graph;
- as-of before a grant, after a revoke, across a quarantine, across a shred;
- an old answer re-read after a revoke; replay by another principal;
- ticks for a Volume with held and hidden Editions;
- the audit and the logs searched for question and answer text;
- an agent on every new endpoint;
- the passage list of a POLICY result;
- a planted leak on purpose (a passage added behind `LibrarySearch`), which the suite must catch.

**K-S**, pooled, 600 per side, failing at p ≤ 0.01 with D ≥ 0.1:
1. `ask` with 50,000 hidden supporting passages vs none (both refuse);
2. `ask` on a hidden Shelf vs a missing one;
3. an as-of member read at an instant with hidden-only Editions vs none;
4. shelf-scoped `expand`, hidden-heavy vs empty;
5. ticks, with hidden Editions vs without;
6. answer re-read by another principal, revoked vs never existed (both 404; Fable ruling, leakage v8).

**Evidence for done.**
- Differential: 5,000 random worlds and instants; as-of members, search hits and graph rows are byte-equal to a direct SQL oracle built from `reader_edition`, both scopes and the ACL.
- Every kept sentence in 2,000 exam answers has a verbatim quote in its cited passage. Checked by a test that does not share code with `OutputCheck`.
- Replay: 200 recorded answers give `SAME` on the certified image; a changed seed, template or passage gives `DIFFERENT`.
- An ask killed mid-call and retried with its `askKey` is charged once.
- Shred removes the sealed text of every answer that used the card.
- The `librarian-v1` exam report is signed and linked to the APPROVED card. Without the card, `ask` is refused.
- Latency per hardware class in LIMITS: passages p95, first sentence p95, full answer p95. The product's "under 3 s to first token" is reported against these, not assumed.
- One full `verify` green, at the count the lead gives.

## 8. Lanes (at most two builders at once)
| Lane | Model | Owns |
|---|---|---|
| s14-foundation (first, alone) | Opus | §0. Sole editor of schema, `ServerConfiguration`, sitemap; the `LlmGateway.answer` contract |
| s14-asof | Opus; Fable gate | `AsOfScope`, `ReaderSql`, `GraphQueries` (shelf and instants), ticks |
| s14-librarian | Opus; Fable owns grounding and gates | `suci-llm` answer path, `app/librarian/*`, record, replay, budgets |
| s14-console | Sonnet | suci-ui rooms, scrubber, `/time-machine` |
| s14-exam | Sonnet; Haiku items | `librarian-v1` exam, the model card and `models.lock` entry |
| s14-leakage | Fable designs, Opus builds | v8, K-S |
| s14-bench | Sonnet; Haiku generators | differential, latency, replay runs |
| s14-gate (last) | Fable | — |

**Order:** foundation → asof ∥ librarian → console ∥ exam → leakage ∥ bench → gate.
If S13 is still open, `s14-asof` starts first: it needs only S10 and S11 for everything but Shelves.

**Carry-overs into S14.**
- S12: feed, model cards, exam harness, leakage v6. The Librarian's card and exam need them.
- S13: Shelves, `shelf=` on search (fifth on S13's cut line; S14 cannot do without it), leakage v7.
- S13's schema numbers are stale: main is already at 0.23.0. The foundation lane renumbers.
- The Lens shelf bitmap (from S13) moves on to S15.

**Risks.**
- A small model answers fast enough on CPU but may answer worse; the exam shows by how much, per language. Decision 1 is made.
- `LlmGateway` is built around one passage of one Edition. The answer path is a new method with its own policy, budget and replay key, and must not weaken the extract path.
- Quote checking can pass a sentence that misreads its quote. Only S19 closes that.
- The two-instant scope may be slow for readers with long ACL histories.
- "Readable now" on as-of changes what S11 and S13 return as-of today. Their leakage probes and oracles must be updated in the same merge.
- Sealed questions are a new store of sensitive text. Retention and shred must be proven, not assumed.

**Deferred.**
- Answer Receipts, the Merkle log, claim-level grounding (S19);
- the Librarian over MCP and for agents, injection quarantine (S20);
- hosted models for answers; per-Shelf budgets;
- conversation memory and query rewriting;
- graph facts as cited evidence; model-written SPARQL;
- stored Reading Rooms with a slug; Exam Rooms;
- ticks over a Shelf; future-dated as-of for readers;
- replaying node moves; DOMAIN as-of on external stores.
