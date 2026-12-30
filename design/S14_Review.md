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
