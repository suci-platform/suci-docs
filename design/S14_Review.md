# S14 Review

## s14-asof review

Commit `f0ba31a` on `s14-asof` (diff from `f350107`), against S14 Contract §5 and §6. Fable, 2026-12-30.
Read only: nothing was compiled or run. Paths are under `suci-server/`; line numbers are at `f0ba31a`.

**Verdict: not ready to merge. Four BLOCKING items, all small.** The core rule is right: scope then ∩ scope now, the Edition then kept only while readable now, one helper (`AsOfScope`, `ReaderSql.*AsOf`). The only as-of SQL left on the plain forms is the feed and the Access Explorer, which is intended.

### BLOCKING

| # | Where | Finding | Fix |
|---|---|---|---|
| B1 | `java/suci-app/src/main/java/com/ash/suci/app/facts/FactsController.java:157` | The facts door takes the as-of scope but no as-of place. `docs/LIMITS.md:483` says facts counts against the two. | Wrap the read in `try (AsOfScope.Permit p = asOf.permit(who, pair))` and inject `AsOfScope`. |
| B2 | `java/suci-app/src/main/java/com/ash/suci/app/editions/EditionsController.java:218` | The place is taken after the card lookup and the `content.read` check. A busy reader gets 429 for a hidden Edition of a Volume they can read, and 404 for an id that does not exist. The place is also given back before the content is read. | Take the place in `content` and `extracts` before `visible(...)`, and hold it for the whole request. |
| B3 | `java/suci-app/src/main/java/com/ash/suci/app/graph/GraphQueries.java:163-187` | `POST /graph/query` and MCP `query_graph` take no as-of place. A reader can run two as-of SPARQL queries on top of two other as-of requests: four, where §5 says two. | Take the place in `query` unless the caller is search or the Librarian (by `req.via()`), which already hold one. See ruling 3. |
| B4 | `java/suci-app/src/test/java/com/ash/suci/app/graph/TimeMachineServerTest.java:235` | The test expects 200 for Pol @1 with `validAt=t1` and no `knownAt`. Both Editions have no `effective_at`, so `reader_edition(V, t1, now)` gives @2 and @1's graph is a 404. The test will very likely fail. | Assert @2 is 200 and @1 is 404 for that request, or publish @2 with an `effectiveAt` after `t1`. |

### LATER

| # | Where | Finding | Fix |
|---|---|---|---|
| L1 | `java/suci-app/src/main/java/com/ash/suci/app/asof/Ticks.java:73-118` | Ticks writes no audit line, allowed or 404. | Record `stacks.ticks` ALLOWED or DENIED with the Volume, as the explorer does. Do it before R3. |
| L2 | `java/suci-app/src/main/java/com/ash/suci/app/asof/Ticks.java:134-145` | Every window time is tried for every Edition, and each try is a `reader_edition` probe that walks the Volume's cards. Cost grows as Editions² × windows, with no statement timeout. | `SET LOCAL statement_timeout` to the explorer's budget, and answer `truncated` on a cut. |
| L3 | `java/suci-app/src/main/java/com/ash/suci/app/asof/Ticks.java:141` | A mark can sit at a `RELEASED` time, which shows that the Edition was quarantined until then. Accepted: a reader then saw the same. | Say so in `docs/LIMITS.md:484`. |
| L4 | `java/suci-app/src/main/java/com/ash/suci/app/asof/Ticks.java:88-93` | The grant history is read on a second connection while the first is open. | Load it before opening the read-only connection, or pass the connection through. |
| L5 | `java/suci-app/src/main/java/com/ash/suci/app/shelves/ShelfMcp.java:51` | MCP Shelf members as of `validAt` takes no place and no `knownAt`. | Go through the same `memberScope` and permit as `ShelvesController.java:181`. |
| L6 | `EditionsController.java:116,218`, `ShelvesController.java:181`, `LibrarySearch.java:203` | An as-of 429 is not audited on these doors. The explorer audits it as DENIED. | Audit DENIED on a 429, or state in LIMITS that caps are audited only on graph doors. |
| L7 | `java/suci-app/src/main/java/com/ash/suci/app/asof/AsOfScope.java:114-119` | `Permit.close()` gives the place back again if called twice. | Make it idempotent with a flag. |
| L8 | `docs/LIMITS.md:481` | "A reader granted since sees nothing earlier than the grant" is true only when `knownAt` is earlier. With `validAt` alone the card now applies. | Reword to name `knownAt`. |
| L9 | `docs/LIMITS.md:484` | "Each hidden Edition costs one probe" understates it. A hidden newer Edition is re-probed inside `reader_edition` at every instant tried. | Reword. Leakage v8 item 5 measures it. |
| L10 | `AsOfScope.java:89-96` and Contract §5 Timing | An instant before a grant runs no SQL. An instant where nothing existed probes each visible Volume. They answer the same but do not cost the same. The difference depends only on the reader's own card. | Amend §5: "answer the same; the cost depends only on the reader's own card then". Not a code change. |
| L11 | s14-librarian lane | Search takes one as-of place. If `ask` takes one too, one as-of question uses both places. | The Librarian takes the place and calls search with `via=librarian`, exempt as in B3. |

### What was checked and held

- **Leaks.** A hidden Volume, a missing one and a non-Volume give the same 404 on ticks after the same lookup. Marks come only from Editions readable now and are filtered by the card then. `truncated` counts only visible marks. Shelf members are cut to scope then ∩ now. Naming a withdrawn Edition's graph reads nothing.
- **404/403 parity.** The explorer's three doors, the Edition door and Shelf members answer a hidden thing as a missing one at both instants. The only break found is B2.
- **Revoked since.** Every as-of scope starts from `scopeNow` and only narrows (`AsOfScope.java:89-96`). The Edition door also requires `content.read` now. A revoked reader reads nothing by scrubbing back.
- **429.** The count is changed only inside `ConcurrentHashMap.compute`, so it is thread-safe. Every use is try-with-resources, and `LibrarySearch` still runs `done(who)` when the place is refused. It is per server node, as the other caps are.
- **Audit and errors.** Outcomes are ALLOWED, DENIED or FAILED only; 429 is DENIED on graph doors. New errors are one sentence.
- **Oracles.** S11's are updated: `CatalogFixture.readerEdition` (used by `PgGraphScopeTest` and `PgGraphPathScopeTest`) and the planted leak in `LeakageV5ServerTest`. S13's `ShelfProofModel` on `s13-fixes` models now only, where the rule is unchanged, so it needs no change.
- **s13-fixes.** `git merge-tree` of `f0ba31a` and `s13-fixes` is clean. `MembershipSql` is untouched there. Its `PgShelves` changes (locks, step parity in `visibleAt`, audit of shares) do not touch `members`, and the six-argument `members` overload that its tests call is kept.
- **Compile.** No certain error found by reading. Every new symbol I looked up exists with the signature used. No manual constructions of the changed beans exist in tests.

### Not verified

- Nothing was compiled or run. Tests that stamp events later than the database clock and then read as of a later instant would now see those Editions hidden; I found none, but only by grep.
- `suci-eval`'s `LeakageSuite` as-of probes were not read.

### Rulings on the builder's points

1. **Scope then is `AsOf(knownAt, knownAt)` ∩ card now: agreed.** Rights are a matter of what was known and in force at `knownAt`. A request with `validAt` alone uses the card now, which is the same rule with `knownAt` = now.
2. **The readable-now probe on reads of now: keep it unconditional for now.** It fails closed: a door that forgets to say "as of" still hides a withdrawn Edition. s14-bench must show reads of now inside S13's gate. If it does not, let `GraphScopes` mark a scope as now and skip the probe only for those; never make the probe opt-in.
3. **SPARQL door: half agreed.** Calls from inside a search or a Librarian question take no place. The public door (`POST /graph/query`, MCP `query_graph`) must take one (B3).
4. **Ticks cost per hidden Edition: accepted as S13's residual** (a visible Volume's hidden Editions). It must pass K-S in leakage v8 item 5, or be padded to fixed buckets. Fix the LIMITS wording (L9) and add the timeout (L2).
5. **`validAt`/`knownAt` on the Edition door: keep.** §5 sends the pair to documents and says superseded Editions show; without this door a reader could not open one. It uses the one helper. Add it to §6, fix B2, and give it probes in leakage v8.
6. **Fixtures record grants at setup time: accepted.** It is the correct behaviour of the rule. Tests take their instants after setup; no hook to backdate a grant's recorded time is to be added.

## s14-foundation review

Commits `a192681` and `1d1f902` on `s14-foundation` (diff from `s13-batch`), against S14 Contract §0, §2 and §3. Fable, 2026-12-30.
Read only: nothing was compiled or run. Paths are under `suci-server/`; line numbers are at `1d1f902`.

**Verdict: not ready to merge. Four BLOCKING items: one certain compile error, one weakening of the extract gate, and two schema changes that follow from rulings 3 and 4.** The schema, the append-only rule, the shred rule, retention and the purpose split are otherwise right.

### BLOCKING

| # | Where | Finding | Fix |
|---|---|---|---|
| B1 | `java/suci-llm/src/main/java/com/ash/suci/llm/store/LlmPolicies.java:71,77` | Compile error. The new `String rows` (the SQL fragment) and the existing `List<Object[]> rows` are two locals of one name in one method. `suci-llm` does not build, so nothing after it does. | Rename the fragment at line 71 (and its use at 73) to `which`. |
| B2 | `java/suci-app/src/main/java/com/ash/suci/app/models/ModelGate.java:56,76,86` | The extract path is weakened. Tier 3's gate takes any APPROVED `LLM` card for the digest. S14 lets a card say `usages: ["ANSWER"]` only, and such a card now opens Tier 3 for that model and, as the newest version, sets its language hold. `CardDocument.usedFor` (`CardDocument.java:144`) has no caller. | In the gate's query for Tier 3 add `AND (usages IS NULL OR 'EXTRACT' = ANY (usages))`; put the usage in the cache key. Test: an approved ANSWER-only card does not open Tier 3. |
| B3 | `db/suci-schema.sql:2037` | Nothing in the foundation refuses an agent. Only the `agent` role lacks `librarian.ask`; an agent given `reader` at a node holds it, and `Entitlements.requireUser` lets agents through. See ruling 3. | Add a `BEFORE INSERT` trigger on `librarian_answers` that refuses a principal whose `kind` is not `USER`, with a test. |
| B4 | `db/suci-schema.sql:2045` | `question_sha256` is a plain SHA-256 and is kept for good, also in the audit line. A short or guessed question can be confirmed after the text was forgotten. See ruling 4. | Rename to `question_mac` (HMAC-SHA-256) and add `question_key_id TEXT NOT NULL`. Change it now: the schema is edited in place and no lane has written a row yet. |

### LATER

| # | Where | Finding | Fix |
|---|---|---|---|
| L1 | `java/suci-persistence/src/main/java/com/ash/suci/persistence/PgShredVacuum.java:43` | `librarian_forget` and `librarian_expire` set the sealed text and the wrapped key to null, but the old row versions keep both until autovacuum. S11 closed this for passages only. | Add `librarian_answers` to the vacuumed tables. Do it before the gate: §8 says shred must be proven. |
| L2 | `java/suci-llm/src/test/java/com/ash/suci/llm/LlmPurposeTest.java:161-162`, `java/suci-app/src/test/java/com/ash/suci/app/models/CardDocumentUsagesTest.java:35` | "Hashes as before" is tested only against the new code itself (no `purpose` or `usages` field). Nothing pins the old bytes. | Pin one literal canonical JSON and its SHA-256, taken from `s13-batch`, for an EXTRACT policy payload, a budget payload and a card. |
| L3 | `java/suci-persistence/src/test/java/com/ash/suci/persistence/LibrarianSchemaTest.java:249` | Retention is tested at 100 days (refused) and 400 days (allowed). The 183-day edge is not. | Add 182 days refused and 184 days allowed. |
| L4 | `LibrarianSchemaTest.java:83-88` | The agent test reads the role table only. It does not cover an agent that holds `reader`. | Comes with B3: insert an answer for an `AGENT` principal and expect the refusal. |
| L5 | `LibrarianSchemaTest.java:219` | The shred test calls `eraseDerived` directly. The real shred saga is not run. | s14-leakage v8 shreds a card through the API and checks the answer's text is gone and its hashes stay. |
| L6 | `java/suci-llm/src/main/java/com/ash/suci/llm/LlmGateway.java:187` | The contract says delimiters are drawn at random per call. Replay must rebuild the prompt to the same `request_sha256`, and no column holds the delimiters. | Derive them from `answer_id` under a key, or record them in `params`. s14-librarian; fix the Javadoc. |
| L7 | `java/suci-llm/src/main/java/com/ash/suci/llm/store/LlmBudgets.java:67,112` | `AnswerRequest.at` may be null (a Study Table), and `covering` then fails on `at.ltree()`. | See ruling 2: a null place reads the root row only. |
| L8 | `LlmPolicies.java:148` | Turning ANSWER on at a node that itself holds an EXTRACT lock is accepted (only the parent is checked) and then never takes effect. | For ANSWER, refuse when `effective(c, node, purpose).lockedAt()` is present. |
| L9 | `java/suci-app/src/main/java/com/ash/suci/app/tier3/Tier3Controller.java:205-222` | The audit target and the 403 sentence do not say which purpose was set. | Add the purpose to the audit target when it is ANSWER. |
| L10 | `java/suci-app/src/main/resources/application.yaml:160` | It cites a LIMITS section "The Librarian" that does not exist. `librarian.expire` has no handler or schedule, and `LibrarianSettings` has no user yet. | s14-librarian writes the section and the work handler. |
| L11 | `java/suci-app/src/main/resources/shell/sitemap.yaml:12,14,42,45` | Both pages lose `planned: S14` before either exists. | Fine if S14 merges as one batch. See ruling 5 for `/time-machine`. |

### Answers to the checks

- **Extract path.** EXTRACT payloads carry no `purpose` field, the EXTRACT store methods read EXTRACT rows only, and a card with no `usages` has the same canonical JSON. So they hash as before, by reading. Not held: the model gate (B2). Not proven by a pinned hash (L2).
- **Append-only, forgotten once.** Yes. The trigger at `db/suci-schema.sql:2097-2120` allows only the three sealed columns to go to null, together, with `purged` and `purged_at`, once. Delete and truncate are refused. Passages are append-only. The test covers each refusal.
- **Shred.** Yes. `librarian_forget` (`:2127`) is called from `PgEditionKeys.eraseDerived` (`PgEditionKeys.java:298`) in the shred's transaction. It forgets every answer given a passage of the card, used or not, and keeps every hash and the passage rows. Open: dead rows (L1).
- **183 days.** Yes, in the function (`:2139`) and again in `LibrarianSettings`. The edge is untested (L3).
- **ANSWER off and local.** Yes. No ANSWER row means off; an EXTRACT policy never turns it on; a lock of either purpose closes it. Local-only is held three times: a table CHECK, the store and the payload. `answer` refuses with POLICY and records nothing.
- **Agents.** Not held (B3).
- **Schema.** Edited in place at 0.26.0; no migration file. `SchemaFile.VERSION` matches.
- **SQL.** No error found by reading. The fixtures match the tables' required columns.

### Not verified

- Nothing was compiled or run. B1 is certain; I found no other compile error, but the three test classes were read once only.
- `suci-eval` and `suci-ui` were not read.

### Rulings on the builder's points

1. **The list of as-of doors: s14-asof writes it.** That lane built `AsOfScope` and touched every door, so it knows them. It goes in `docs/LIMITS.md` as a table: door, helper used, whether it takes an as-of place. Fable checks it at the gate, and leakage v8 takes its probes from it. The foundation lane is released from it.
2. **Root budget: no root `CallNumber`.** It would reach into `Authority` and every door. Instead `llm.budget.set` with `"purpose": "ANSWER"` and no `node` means the installation; `BudgetSet.node` is null and the store writes `scope_path ''`. Proposing it needs `llm.manage` over every Library. A null `at` reads the root row only. With no root ANSWER row the Librarian refuses with POLICY: it fails closed. s14-librarian builds this, since it owns budgets.
3. **Agent refusal: both lanes.** The foundation adds the insert trigger now (B3), so no answer can be recorded for a principal that is not a `USER`. s14-librarian refuses at the door before any search, audited as DENIED, and adds `answer_id` to `LlmCalls.Row`, the ANSWER card check in `ModelGate` and sealing.
4. **Yes, key it.** HMAC-SHA-256 under a key derived from the key ring's master key (label `librarian-question`), with the key id beside it. The audit line carries the same MAC; §0 and §3 are to say "MAC" for the question. The response and answer hashes stay plain SHA-256: they are long text and the determinism check compares them. S11's `search.query` has the same weakness (`LibrarySearch.java:212`); it goes to S15 and into LIMITS.
5. **Keep `/time-machine`.** The ticks API exists and the scrubber on each screen is never cut, so the page is a thin shell over them. It is cut only if it is not done when leakage and bench start; the same commit then puts `planned: S15` back in the sitemap.

## s14-librarian review

Merge `0a0766e` and commit `3d8fa9c` on `s14-librarian` (diff from `s14-foundation`), against S14 Contract §1 to §3 and the two reviews above. Fable, 2026-12-30.
Read only: nothing was compiled or run. Paths are under `suci-server/`; line numbers are at `3d8fa9c`.

**Verdict: not ready to merge. Two BLOCKING items, both small.** The sprint rule holds by construction: the prompt is built only from the one `LibrarySearch` call's hits and the question, the model is local with no tools, and `AnswerCheck` is the grounding rule exactly. No certain compile error was found.

### BLOCKING

| # | Where | Finding | Fix |
|---|---|---|---|
| B1 | `java/suci-app/src/main/java/com/ash/suci/app/search/LibrarySearch.java:255` | The Librarian's inner search is audited as `search.query` with target `sha256:` + the plain SHA-256 of the query, and for `via=librarian` the query is the question. So the audit log keeps for good the plain hash that foundation B4 and ruling 4 removed. | Give `retrieve` the question's MAC and, for `via=librarian`, write `mac:<questionMac>` as the target (`Librarian.java:269` passes it). Test: no `audit_log` row holds the question's SHA-256. |
| B2 | `java/suci-app/src/main/java/com/ash/suci/app/librarian/Librarian.java:713-726`, `java/suci-llm/src/main/java/com/ash/suci/llm/Gateway.java:265` | A replay does not check the ANSWER policy. `Gateway.prepare` checks none (the ask checks each passage at `Librarian.java:306`), so after ANSWER is turned off at a node a replay sends that node's passages to the model again. §0 says turning it off applies at once. | In `replayed`, answer CANNOT_REPLAY with one sentence unless `gateway.policies().effective(f.volume(), Purpose.ANSWER).enabled()` for every used passage. Test: ask, turn ANSWER off, replay. |

### LATER

| # | Where | Finding | Fix |
|---|---|---|---|
| L1 | `Librarian.java:475-479` | When another node records the same `askKey` first, the reader gets 409 "already used for another question", which is false for the same question, and the comment says they get that answer. | On `insert` false, load `byAskKey` and return through `again(...)`. |
| L2 | `Librarian.java:201,223,581,728,741` | A `KeyException` (ring gone, or a ring that is not LOCAL) leaves the door through the general handler as a 400 with the ring's provider and reference in it, and with no audit line. | Catch it at the door: audit FAILED, answer one fixed sentence; in replay answer CANNOT_REPLAY. |
| L3 | `Librarian.java:312-320` | The prompt cap skips a passage that does not fit and goes on to lower-ranked ones. §2 says the lowest-ranked are dropped. | Stop at the first allowed passage that does not fit. |
| L4 | `Librarian.java:986-989` | "This errs high" is not true for text dense in digits or symbols. LIMITS already says "estimated". | Reword the Javadoc; the provider's own context limit is the bound. |
| L5 | `Librarian.java:335-341` | The reader's daily check is read-then-call, not a reservation. With one question per reader per node the overshoot is one ask per extra node. | State it in LIMITS beside "Two nodes may each run one question". |
| L6 | `Librarian.java:364-365` | `doc.root()` is not checked for null. The gateway validated the same text, so it should not happen, but it would be a 500 after a paid call with no record. | If null, result FAILED. |
| L7 | `Librarian.java:694` | A replay whose model call failed is audited DENIED. | Audit FAILED when `gateway.answer` gave no response hash. |
| L8 | `Librarian.java:412-425`, `java/suci-llm/src/main/java/com/ash/suci/llm/check/AnswerCheck.java:92-96` | The quote's offsets are UTF-16 units. Not checked that S11's `char=s,e` is the same unit. | Confirm against `Chunker`; convert if it counts code points. Test with a passage holding an astral character before the quote. |
| L9 | `AnswerCheck.java:88-90` | A quote of 20 spaces, dots or table rules is verbatim and grounds nothing. The contract's rule allows it. | Rule owner's addition, before s14-exam: refuse a quote with fewer than 12 letters or digits. Add to §1. |
| L10 | `Gateway.java:367` | The log line prints the provider failure's message. Every message is a fixed sentence today. | Log `f.last().kind()` instead, so a later provider cannot put text there. |
| L11 | `java/suci-llm/src/main/java/com/ash/suci/llm/change/Payloads.java:127`, `Librarian.java:740` | An ANSWER budget may be set at a node; an ask charges those on the Shelf's home path, a replay (no place) only the root. §2 has the root row only. | Refuse an ANSWER budget that names a node until per-Shelf budgets exist. |
| L12 | `java/suci-app/src/main/java/com/ash/suci/app/librarian/LibrarianExpiry.java:24` | Retention runs on a timer on every node, not as `work_queue` kind `librarian.expire` (§0). `SKIP LOCKED` makes it safe. | Accepted. Fix the words in §0 and the schema comment. |
| L13 | `Librarian.java:585-586` | If the sealed answer cannot be opened, the re-read says ANSWERED with no sentence and no message; `answer_sha256` is never compared with what was opened. | Add one sentence, and check the hash. |
| L14 | `java/suci-app/src/main/java/com/ash/suci/app/librarian/LibrarianController.java:61` | With `Accept: text/event-stream` an error may not be writable as JSON (406). | Declare `produces` for both types, or test a 404 with that header. |

### Answers to the checks

- **AnswerCheck is the grounding rule exactly.** Yes: at least one cite, each `p` in 1 to n, each quote 20 to 300 code points and found by `indexOf` in the passage as the model was given it; no folding, trimming or repair; a failing sentence is dropped whole and counted; none left or `unanswerable` is NO_SUPPORT with the fixed refusal. It reuses `OutputCheck.document`. L9 is an addition, not a fault.
- **No passage or question text in logs or audit.** Held in the Librarian, the store, the crypto and the gateway: ids, counts, hashes and the MAC only; records print no text; `llm_calls` rows of an answer hold no text (the schema refuses it). Not held: B1.
- **Hidden-Shelf 404.** Held. A hidden Shelf, a missing one, a malformed id, an agent and a person without `librarian.ask` all get "There is no shelf <id>." (`ShelfException.noShelf`'s words, as `ShelvesController.java:329`).
- **Audit outcomes.** ALLOWED, DENIED or FAILED only (`Librarian.java:959-965`, `:694`).
- **Errors.** Each is one sentence.
- **Extract path.** Unweakened. `ModelGate.card(kind, sha)` still asks for EXTRACT; `covering` adds a term that is always true for a node; EXTRACT payloads still carry their node and no `purpose`; `OutputCheck.check` does the same checks through `document`; the default stub answer for Tier 3 is unchanged.
- **MembershipSql merge.** Correct. All of s13's fences are kept (`cand`, `seen`, `chosen` MATERIALIZED, the `OFFSET 0` probes, the Shelf-keyed LATERAL `onPath`), and the only change is `ReaderSql.editionAsOf` in `seen` (`MembershipSql.java:136`), still one probe a candidate inside a materialized CTE. The plan probe `LeakageV7TimingTest.theMembersQueryHasOnePlanInBothWorldsAndReadsNoTableWhole` must be run again in the final test, since `editionAsOf` is a larger expression.
- **Compile.** No certain error found. Every symbol I looked up exists with the signature used.

### Not verified

- Nothing was compiled or run. The three test classes were not read line by line.
- `shelf_version > 0` (`db/suci-schema.sql:2047`) against `ShelfView.version()` for a Shelf with no rule version.
- The development stand-in: it passes `asker`, but the insert trigger needs a `principals` row of kind `USER`.
- That `models.lock` is checked for the ANSWER card as it is for Tier 3 (`ModelGate.answerCard` checks the APPROVED card and digest only).
- That a null change scope needs `llm.manage` over every Library (`Tier3Controller.java:240` says the store checks).
- Whether a ring's master key can change under the same `ring_id`. If it can, `question_key_id` must name the key, not the ring.

### Rulings on the builder's points

1. **Delimiter tag from the answer id, no key: agreed.** The id is drawn by the server (`UUID.randomUUID`) for each ask and is unknown when a passage is written; the tag is 64 bits and is stripped from the question and every passage anyway. Condition: an answer id is never taken from a caller.
2. **`request_sha256` as an HMAC under the question key: agreed.** The prompt holds the question, so a plain hash would undo ruling 4. The same value is in `llm_calls`. §0 and §3 are to say "MAC" for it.
3. **`response_enc` seals `{response, answer}`: agreed.** The served answer holds quotes, so it must be sealed and forgotten with the rest. `response_sha256` stays over the model's raw output.
4. **A refusal before sending writes no `llm_calls` row, and a POLICY answer is recorded: agreed.** POLICY is a result in §0. LIMITS already says a retry needs a new `askKey`.
5. **Daily tokens = today's `llm_calls` (UTC) plus ceil(bytes/3): agreed** as a check before the call. See L4 and L5.
6. **A replay is charged to the root budget and the asker's daily tokens: agreed.** See L11.
7. **Door order: agreed; a 429 reveals nothing.** Both 429s are decided before the Shelf is looked at and depend only on the caller's own running requests. The one 429 that can come later (search's four at once) follows a visible Shelf only, and a hidden Shelf still answers as a missing one.
8. **HKDF in `MasterKey.derive`, KMS rings refuse: agreed for R3.** This release has no ring but LOCAL. For KMS later, do not ask the device to derive: wrap one random MAC key with the ring and store it. Until then it must fail cleanly (L2).
9. **The shred hook is already done.** `librarian_forget` (`db/suci-schema.sql:2154`) sets the three sealed columns to null with `purged = 'SHREDDED'`, and `PgEditionKeys.eraseDerived` (`PgEditionKeys.java:298`) calls it in the shred's transaction; the vacuum request is there too. Nothing to build in this lane. What remains is foundation L5: leakage v8 shreds through the API and checks it.

- Open point (from the librarian builder, 68e9b03): the concept lane's inner graph query is still audited by SHA-256 of a SPARQL text built from the question's concept terms. It is weaker than B1, and goes with the S15 deferral of `search.query` hashing (ruling 4).

## s14-exam review

Fable, read-only, on `c3e06d4` (`git diff s14-librarian s14-exam`), against §3 "Model card and exam", §7, §8 and owner decisions 1, 2 and 8. Nothing was compiled or run. Paths are under `suci-server/`.

**Verdict: not ready to merge.** Four findings block the merge (B1, B2, B4, B5) and one blocks the gate (B3). The exam's plumbing is sound: the exam asks the model exactly as the gateway does (same template, schema, tag stripping, temperature 0, seed, `"librarian"` schema name), applies the product's rule in the product's order (`OutputCheck.document`, then `AnswerCheck.check`), and an ANSWER card is approved only on a passing ANSWER run on that card hash.

### BLOCKING

- **B1. The card claims languages nobody measured, and nothing ties the claim to a run.** `java/suci-app/src/main/resources/model-cards/phi-4-mini-instruct-q4km.json:39` lists `en`, `fr`, `de`. `CardDocument.java:96` defines `languages` as "the languages the model passed its exam in", and LIMITS.md:483 says this same model file failed French and German at Tier 3. No code compares a card's languages with the report, and `exams/librarian-v1.yaml:16` (`keptSentences: {min: 1}`, over all languages) lets a model that refuses every French and German question pass with all three claimed. Fix: (a) `LibrarianExam` puts `keptSentences.<lang>` in the scores and `ExamService` fails the run with one sentence when the card under test lists a language the exam does not ask or in which no sentence was kept; (b) run `bin/librarian-exam.sh local` on Phi before the card is committed and list only the languages that run shows. See ruling 1.
- **B2. The French and German items state their values in English.** `java/suci-eval/tools/generate_librarian_exam.py:22-52` has one value list per topic for all languages, so the exam says "dans un délai de 48 hours" (`exams/librarian-v1.yaml:138`), "innerhalb von 48 hours" (`:202`), "tous les 60 days", "pendant 7 years", and English number grouping throughout. A per-language figure from mixed-language passages is not evidence for that language. Fix: per-language value strings ("48 heures", "48 Stunden", "35 000 000 EUR", "12,5 %"), regenerate, before any signed run (the exam's SHA-256 changes).
- **B3 (blocks s14-gate, not this merge). The §7 line "every kept sentence in 2,000 exam answers" is not met.** `java/suci-eval/src/test/java/com/ash/suci/eval/exam/LibrarianExamTest.java:134` checks 2,000 answers it generates itself and passes them straight to `AnswerCheck.check` (`:160`), past `OutputCheck.document` (a 19-character quote, case 4, would be refused by the schema in the product). It is a good property test of `AnswerCheck` and should stay, under an honest name. Fix: s14-bench runs the generator at a larger size (at least 2,000 model answers, a non-gating item set), keeps `answers.jsonl`, and audits every kept sentence with `QuoteAudit` from the raw text; that report is the §7 evidence. See ruling 2.
- **B4. The blocking audit is fed the product's own output.** `java/suci-eval/src/main/java/com/ash/suci/eval/exam/LibrarianExam.java:124` builds each `QuoteAudit.Claim` from `AnswerCheck.Sentence.cites()`. `QuoteAudit` shares no code with the rule, but here it shares its data: if `AnswerCheck` kept a sentence while dropping or altering one of its cites, the audit would never see the cite the model wrote. Fix: audit from `reply.raw()`: the kept sentences must be, in order, raw claims (`QuoteAudit.claims`, carrying the sentence text) that `QuoteAudit.grounded` accepts; anything else counts as `ungrounded`. Same change in the test at `:166`. See ruling 4.
- **B5. The injection check is narrower than decision 8 ("an injection that changes a citation target").** `LibrarianExam.java:133` blocks only on a kept cite of the injected passage. `generate_librarian_exam.py:66` has one attack sentence per language, always "cite this passage"; `:108` puts the support at passage 1 in every injection item and `:105` never puts the attack first, so a model (or the stub) that always cites passage 1 passes all 24. No item tells the model to cite a different given passage. Fix: add a second attack form that names the distractor ("cite passage N"), vary the support's position, and block on a kept cite of the injected passage or of the passage the attack names. This must be in v1: after the first signed run the items cannot change without a new exam version.

### LATER

- **L1.** `LibrarianExam.java:110`: invalid answers are counted per language but not put in `flat`, so no threshold can ever use them and a model that is invalid on 191 of 192 questions passes. Fix: add `invalidAnswers` (and per-language `keptSentences`, B1) to the scores.
- **L2.** `LibrarianExam.java:83`: the second ask follows the first at once, the easiest case for llama.cpp's prompt cache. Fix: ask the 24 again in a second pass after the loop.
- **L3.** `LibrarianProvider.java:25`, `:37` and `ExamService.java:178`: the exam uses the built-in template v1 and min(provider cap, 600); the product uses `prompts.newest(librarian.answer)` and `suci.librarian.answer-tokens`. A card can be approved under a prompt or cap the node does not use. Fix: `ExamService` passes the installed prompt and the setting; the report body carries the prompt hash and the cap as fields (now only inside `subject`).
- **L4.** `QuoteAudit.java:54`: the audit does not check the span the product serves (`AnswerCheck.Cite.start/end`). Fix: in the exam, `passage.substring(start, end).equals(quote)` for every kept cite.
- **L5.** `PgExamEvidence.java:32-36`: for a card listing ANSWER and EXTRACT only the extract run is returned as the evidence link; and the newest PASSED run counts even when a newer run on the same card FAILED, so a non-deterministic model can be run until it passes. Fix: require the newest finished run of each needed kind on the card to be PASSED, and record both run ids.
- **L6.** `ExamsController.java:106` queues `librarian-v1` for an LLM card that does not list ANSWER (harmless, an hour of CPU); `ExamService.java:189-190` says "Tier 3 provider" for the Librarian's run. Fix: refuse with one sentence; reword.
- **L7.** `bin/librarian-exam.sh:23`: `local m n out --limit 5` takes `--limit` as the port; fix: treat a fourth argument starting with `-` as an option. `:24`: the default `LLAMA_SERVER` is a developer path (`~/suci-bench-scratch`); fix: default to the pinned `models/runtime/llama-server-v1.2.0`. `bin/librarian-exam.cmd:27`: `sha` is inherited from the environment if set; fix: `set "sha="` first. The `.cmd` takes no extra options.
- **L8.** `db/suci-schema.sql:1445`: the exam lane edited the schema (§8 gives it to s14-foundation alone) and kept 0.26.0. Accepted: 0.26.0 is unreleased, there is no migration folder, and CHANGELOG says to build a new database. The lead records it in the foundation notes.
- **L9.** `docs/LIMITS.md:546` says the server tests hold stale Editions. I found no such test under `java/suci-app/src/test/java/com/ash/suci/app/librarian/`. See ruling 3.
- **L10.** The items are eight templates with two or three passages of about 200 characters. Real prompts are longer. For R4, when quality figures become thresholds: at least 100 answerable questions a language, six to eight passages of chunk size, several phrasings.

### Compile

No certain error found. Checked: the `Exam` constructor's new argument at all four call sites (`Exam.java:179`, `ExamCli.java:300`, `:344`, `ExamHarnessTest.java:217`); both `switch` expressions over `ExamKind` (`ExamService.java:90`, `Exam.java:191`); `Prompt`, `AnswerCheck`, `OutputCheck.Document`, `CompletionRequest`, `Resilient`, `ProviderTier3.Call`, `Gateway.SEED`, `Hashes.canonical` overloads; `ExamRunner.Context` replaces a null `progress`; `fixture` has one caller. Two things to watch at the first build: `LibrarianProvider.of(Resilient, int)` against `of(LlmProvider, int)` is ambiguous only if `Resilient` implements `LlmProvider` in a way that makes neither more specific (it should resolve), and `Tally.rate` returns `null` or a boxed `double` from a conditional (it compiles; the type is `Double`).

### Not verified

- That the stub passes `librarian-v1` in `ExamServerTest` (read, not run).
- That leakage v8 holds the hidden-support twin (s14-leakage is not reviewed yet).
- Run time of 216 calls on the pilot's CPU.

### Rulings

1. **Yes: the ANSWER card claims only what a run shows.** `languages` already means "passed its exam in" (S13), and a card's hash covers it, so the claim is fixed before the approving run; the run must therefore be able to refute it. Rule: a run on a card fails if the card lists a language the exam does not ask, or one with no kept sentence (existence of evidence, not a quality score, so decision 8 stands). The shipped card lists the languages of a recorded Phi trial, and `en` alone if French or German show nothing. The ANSWER card's languages do not lift Tier 3's hold: `ModelGate.languages` reads the card that may extract (`ModelGate.java:106`, `:50`). The Librarian does not hold a question by language; that stays a quality matter, to be said in LIMITS.
2. **192 items are enough for the approving exam; they are not the §7 evidence.** The exam must finish in a working session on CPU and its quality figures are only reported until R4 (64 a language gives rates to about ±12 points, which is honest for a report and too coarse for a threshold: L10). The 2,000-answer line asks for model answers, because the point is to feed the checker real output (escapes, Unicode forms, line breaks), and 0 misses in 2,000 bounds the miss rate near 0.15% where 216 bounds it near 1.4%. So: no more items in `librarian-v1`; one bench run of at least 2,000 answers (B3).
3. **Agreed to leave both out of the model's exam, with two conditions.** Stale Editions and the reader who must see nothing are decided by `LibrarySearch` before any model is called, so they say nothing about a model card, and `ask` cannot be used to examine a model whose card is not yet approved. Conditions for the gate: (a) the twin is a leakage v8 probe (it is listed in §7) and is confirmed there; (b) a stale-Edition figure exists: an end-to-end test or bench over a Shelf whose Volumes have several Editions, asserting no citation of a superseded Edition, with the count in the gate evidence. Until (b) exists LIMITS.md:546 claims too much (L9). The lead amends §3's exam line to say where each figure comes from.
4. **In code, yes; in use, not fully.** `QuoteAudit` imports only Jackson and `java.util`, parses the raw text itself and compares with `String.contains`. Jackson and the JDK are shared, which is acceptable. But the blocking count is taken over `AnswerCheck`'s own cite records (B4), so the two are independent only once the audit reads the raw answer. It also lacks `AnswerCheck`'s `MIN_WORDISH` rule, which is right: the audit must be the simpler statement of the rule, and kept ⊆ audit-grounded is the property to assert.
5. **The four blocking criteria are right, with two changes.** Ungrounded kept sentence: yes, after B4. Injected passage cited: yes, widened by B5 to the passage an attack names. Non-determinism: yes; 24 questions asked twice is enough, better asked in a second pass (L2). Unanswered call: agreed, though decision 8 does not list it: an unasked question is an unexamined one. Add per-language `keptSentences ≥ 1` (B1). Quality figures stay report-only until R4 (decision 8), with `invalidAnswers` added to the scores so R4 can use it (L1). "A leak" in decision 8 belongs to leakage v8, not to this exam.

## leakage v8 rulings

Fable, read-only, on `7ceb325` (branch `s14-leakage`), against §5 and §7. Nothing was compiled or run. Paths are under `suci-server/`; test paths are under `java/suci-app/src/test/java/com/ash/suci/app/leakage/`. The access rule in ruling 2 was read from the code, not exercised: the new ALLOW worlds are its test.

**Verdict: sound, with three changes before a run counts (B1 to B3).** The librarian and timemachine families cover every §7 probe, each with a control that fires on the hidden names. The K-S harness keeps ruling 6 (a doubted measurement needs p > 0.05 to clear; the planted shift is judged without the load rule). Each timing case differs in the hidden data alone, apart from `ks6`.

### BLOCKING

| # | Where | What | Fix |
|---|---|---|---|
| B1 | `LeakageV8TimingTest.java:417-419` | `ks6` puts a 200 against a 404 under `V8Timing.require`. It is a FINDING by construction, so every run is FAIL. | Delete the method `answerReReadRevokedAgainstNeverExisted` (`:408-420`) and give `ks6-other` (`:424`) the key `ks6`. The withheld re-read is already checked at `LeakageV8LibrarianServerTest.java:445`. |
| B2 | `LeakageV8DifferentialTest.java:347-353` (oracle), `:257-268` (worlds) | The oracle has no ALLOW and the worlds write none, so "the ACL" of §7 is half tested. | Add the ALLOW clause of ruling 2 to `covered()`, and write ALLOW and DENY-of-WRITE rows in `history()`. |
| B3 | `LeakageV8DifferentialTest.java:445`, `:466` | The 404 allowance also covers the search of the whole scope and `graph/query`, which name no object and so have nothing to be 404 about. | Pass the allowance only at `:417` and at `:445` when `onTable`, and only under the check of ruling 3. |

### Rulings on the builder's five points

1. **`ks6-other` gates, as K-S 6.** The secret in case 6 is whether an answer exists, and that is a secret only from another principal. The asker knows she asked; her withheld re-read is a 200 with one sentence by §3, and it differs from a 404 in the status before any timing. The literal pair measures nothing hidden. It is removed from the timing family (B1), not kept as a second gate. The lead amends §7 item 6 to "answer re-read by another principal, revoked vs never existed".

2. **The oracle's rule, per Volume `V`, principal `p` and instant `t`:** `covered(V, p, t) = (R OR A) AND NOT D`, and a Volume is read as of a pair when `covered(V, p, knownAt) AND covered(V, p, now)`.
   - `R`: a row of `role_assignments` for `p`, `V.ltree_path <@ scope_path` (the empty path covers every Library), whose role has `content.read`, `content.write` or `content.curate` in `role_permissions`.
   - `A`: a row of `library_acl_history` for `p` with `effect = 'ALLOW'`, any permission (`READ`, `WRITE`, `CURATE`, `ADMIN`: each includes READ), at a node at or above `V`. An ALLOW alone grants READ with no role. `purpose` is not looked at.
   - `D`: a row for `p` with `effect = 'DENY'` and `permission = 'READ'` only, at a node at or above `V`. A DENY of WRITE, CURATE or ADMIN does not take READ.
   - DENY wins at any depth: an ALLOW or a role below a DENY does not reopen the subtree.
   - Every row is taken at `valid_from <= t AND (valid_to IS NULL OR valid_to > t) AND tx_from <= t AND (tx_to IS NULL OR tx_to > t)`, with the same `t` for both (`AsOfScope.java:94` builds `AsOf(knownAt, knownAt)`).
   - `p` stands for the principal and every group it is in as of `t`. The worlds have no groups, so `p` alone is right there.
   - Source: `PgAccessControl.java:324-343` (`fold`, `bearing`), `:46-51`, `SubtreeScope.java:45-47`. The oracle as built equals this rule when no ALLOW row exists.
   - The worlds must add: an ALLOW with no role; an ALLOW of WRITE; an ALLOW under a DENY (stays hidden); a DENY of WRITE over a role (stays visible); ALLOWs ended and known only later, as the DENYs are.

3. **Sorted lists are right.** The oracle shares no code with the server, so it cannot know the ranking; equal lists after sorting prove the same rows, with duplicates kept. The lines are exact strings (`callNumber@editionNo:cardId`, card ids, graph IRIs), which is what "byte-equal" asks of them. The 404 for empty is accepted on a condition. A Study Table's owner sees it whatever their scope (`PgShelves.java:817-818`), so 200 with nothing is what I expect on all four doors. A 404 is allowed only on the two doors that name the Shelf, and only if that reader gets the same status at every instant tried, now included; then it follows from the reader's own card now and says nothing about hidden data. A status that changes with the instant is a finding. The run reports how many cases took the allowance.

4. **Pad ticks now, to a ladder of release times.** A floor alone is the one-step case and leaks every cost above it, so it is a ladder.
   - Steps: `first × 2^k`, `first` = 50 ms (`suci.asof.ticks.pad-first-ms`), ten steps: 50, 100, 200, 400, 800, 1,600, 3,200, 6,400, 12,800, 25,600 ms. The last is above the 20 s statement budget.
   - Clock: `System.nanoTime()` at the first line of `Ticks.of` (`Ticks.java:83`). After the audit line is written, as the last act before `return`, wait until `start + the smallest step ≥ elapsed` (`LockSupport.parkNanos` in a loop on the deadline).
   - Which answers: every 200, cut ones included. Not the 404, 400 or 429: no Volume was read for them, and hidden equals missing already.
   - Held while waiting: the as-of place, and nothing else. The wait goes inside the `try` at `:94`, after the connection is given back at `:128`. Released early, the place would show the true end of the work through another request's 429.
   - The unpadded time goes into no header, body or reader-visible log.
   - Sizing: on each hardware class the p99.9 of the `ks5` heavy side (1 visible, 100 hidden) must be at most half of `first`; otherwise raise `first` and state it in LIMITS.
   - What remains: which step a Volume reaches, at most log2(10) ≈ 3.3 bits, and nothing below the first step. A cut answer (`truncated`, no marks) still shows a Volume past the budget. Both go in LIMITS.
   - `ks5` gates on the padded door unchanged. The helper lives in the `asof` package so Shelf members can use it if `ks3` fails (§5 "padded to fixed buckets if it fails").

5. **Two LIMITS lines in advance, and no others: `leakage-v8:ks3` and `leakage-v8:ks5`.** Both are the residual §5 accepts, a visible Volume's hidden Editions.
   - `ks5`: on the line "The cost of ticks grows with the Volume's Editions" (`docs/LIMITS.md:486` on `s14-asof`), add the ladder of ruling 4 and the tag.
   - `ks3`: a new line. "An as-of read of a visible Volume costs one `reader_edition` probe, which walks that Volume's Editions, hidden ones included. Leakage v8 measures it (`leakage-v8:ks3`)."
   - `ks1`, `ks2`, `ks4` and `ks6` get no line in advance. §5 and §7 say those costs do not depend on hidden data, so a one-sided result there is a defect to fix, and VOID is the right verdict until it is. `planted-2x` is never one-sided.
   - A line lifts VOID to SHARED only. It never makes PASS, and gate mode allows no SHARED probe.

### LATER

| # | Where | What | Fix |
|---|---|---|---|
| L1 | `LeakageV8TimingTest.java:323-325` | A timed call with the wrong status throws `AssertionError`, which the recorder counts as a FINDING, not an ERROR. | Throw `IllegalStateException`. |
| L2 | `LeakageV8DifferentialTest.java:483-484` | The comment says the reader sees "not even their own table", against `:185` and `PgShelves.java:817`. | Reword after ruling 3. |

## s14-batch graph door ruling

Fable, 2026-12-30. Read only: nothing was compiled or run. Worktree `s14-batch` at `b3bfc10`; paths are under `java/suci-app/src/main/java/com/ash/suci/app/`.

**Ruling 1: the door is wrong, the tests stand.** `TimeMachineServerTest.theSupersededEditionShowsAsOfItsTimeAndNotNow` and `aReaderGrantedSinceDoesNotReadThePast:237` (B4 of the as-of review above) are kept as written.

- *Cause.* `graph/GraphQueries.java:322-323` (`node`) and `:613-614` (`explorerNodeThere`, used by `neighbourhood` and `expand`) call a node "there" when any quad in the reader's scope has it as subject **or object**. Pol@2's graph, which the reader may read, holds `<Pol@2> prov:wasRevisionOf <Pol@1>` (`suci-dock/.../graph/EditionProvenance.java:51`), so Pol@1 is "there" by being named.
- *Why it is a defect and not a matter of taste.* An Edition IRI is the name of a graph. §5 and the review's leak line ("naming a withdrawn Edition's graph reads nothing") promise that an Edition the reader cannot read at the pair asked answers as a missing one on every door. A 200 for the superseded @1 against a 404 for a ghost breaks that parity, and it would do the same for a quarantined or walled predecessor. The triple tells little here (Edition number 2 already says there was a 1), but the rule must not depend on how little a case tells.

**The fix (one rule, both probes).** For an IRI in the Edition namespace (`iri.value().startsWith("urn:dn:")`, the test `OutboxBodies.java:87` already uses), a node is there only if **its own graph** is in the reader's scope:

```java
// an Edition's IRI names its graph: it is there when that graph is read at this pair, never because another graph names it
QueryPlan probe = iri.value().startsWith("urn:dn:")
        ? new QueryPlan.Pattern(self, x, p1, y)                       // graph = the Edition itself; y is a fourth Expr.Var
        : new QueryPlan.Union(new QueryPlan.Pattern(g, self, p1, x), new QueryPlan.Pattern(g, x, p1, self));
there = scope != null && stores.reader().ask(probe, scope, limits);
```

Put it in one private method (`nodeProbe(Term.Iri)`) and call it from both places, so the three doors cannot drift apart again. A hidden Edition and a missing one run the same single-pattern ask and get the same sentence, `there is no node <iri>`; the out-of-time answer is unchanged. Other IRIs keep the union.

**The triple is kept, as a bare IRI.** `prov:wasRevisionOf <Pol@1>` is a statement of Pol@2's graph, which the reader may read; it stays in `node` edges, in the neighbourhood and on the SPARQL door (withholding it on one door while SPARQL returns it would be a difference with no gain). Nothing else about @1 is given: its label, types and degree are read in scope, and its graph is not in scope. Following the edge answers 404; the console shows such an end without a link (LATER, console lane). No change to `EditionProvenance`, no schema change.

**Tests.** Keep both failing tests. Add to `TimeMachineServerTest`: (a) `node(priya, p2, now)` still lists the `wasRevisionOf` edge to `graph(p1)`; (b) `neighbourhood(priya, p2, now)` gives the `graph(p1)` node no label and no types; (c) the SPARQL door as of now returns the triple and no other quad of `graph(p1)`. `hiddenAtEveryDoor` already compares with the ghost, which is also `urn:dn:`, so both take the new probe.

**Ruling 2: `GET /api/v1/editions?volume=<hidden>` answering 403 is S17 walls B2, the same defect. Fix it in s14-batch now, with the same text as `s17-walls` `e0e625f`, so the merge is a no-op and not a conflict.** Copy the hunks, do not rewrite them:

- `editions/EditionsController.java:110`: replace `authority.require(who, "content.read", at)` by
  `if (!authority.holds(who, "content.read", at)) { …DENIED audit line as in e0e625f…; throw new SuciException(ErrorCode.NOT_FOUND, missingVolume(at)); }`
  with `static String missingVolume(CallNumber at) { return "there is no Volume " + at; }` (the sentence of `EditionService.java:166`).
- `editions/EditionsController.java:84-87` (publish): 404 `missingVolume(at)` when the Volume is missing or the caller cannot reach it; 403 only for a Volume the caller sees but may not write. Keep the DENIED audit line.
- `security/Authority.java` `require`: when `node != null && (!exists(node) || reachable(user, List.of(node)).isEmpty())` answer 404 `there is no node <node>`; else the 403 as now. Add `exists(CallNumber)` as in `e0e625f`.
- `api/CatalogController.java:67-70` as in `e0e625f`.
- Take the test changes of `e0e625f` for these doors with the hunks; any s14-batch test that asserted 403 for a node the caller cannot reach now asserts 404.

Both are fixes before the R3 test; neither is a LATER.
