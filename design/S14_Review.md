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
