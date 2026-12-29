# Sprint 13 contract: Shelves (static, dynamic, hybrid, Study Table) and Shelf subgraphs (Tier C)

The lead reconciled this from two independent analyses, Fable's and Opus's. Both read main at `cf39d7a` (S10 mostly merged). **Refreshed at the S11 gate ([S11_Gate.md](S11_Gate.md)):** S11 is on main (schema 0.23.0); S12 takes it to 0.24.0.

S13 opens Release 3. It builds on:
- S10: `ReaderSql`, `NowAccess`, `EpochCache`, `VisibleNow`, `OutboxCursor`, `publication_log`;
- S11 (on main): search with the scope cover (`ScopeDocs`), the by-key routes for carved scopes and the paired-shift leakage gate;
- S12, where present: the change feed, the SPARQL plugin.

The core of S13 depends only on S10; `shelf=` on search depends on S11. Builders follow [Builder_Rules.md](Builder_Rules.md).

**Rule for the whole sprint: a Shelf is a selector, never a grant.** What a reader gets from a Shelf is always the reader's scope intersected with the Shelf's membership. A reader never gets:
- a count of members they cannot see;
- a match total, a backfill percentage, or a "this rule matched N";
- a wider audience through a rule written by someone with wider access.

**Cut line.** If S11 or S12 carry over, they finish first. S13 is then cut in this order:
1. `type` atoms with ontology recompiles (keep `under`, `meta`, `fact` and `classification`);
2. console editing beyond list and members;
3. the MCP tools;
4. rule preview;
5. `shelf=` on search.

These are never cut:
- per-reader membership;
- the 404 parity;
- maker-checker on shares that widen;
- the fenced, resumable backfill;
- SHELF tier hardening;
- leakage v7, the timing gate and the differential test.

## Owner decisions
The owner **approved decisions 1, 4 and 5** after this contract was written: structured rules, a 30-day Study Table with a 90-day maximum, and agents limited to their own Study Tables. The other decisions keep the lead's defaults.
1. **Rule language: a closed JSON rule tree,** not SPARQL. The product document says "dynamic (SPARQL rule)". A SPARQL `ASK` leaf, limited to the Edition's own graph, is deferred.
2. **Pins to superseded Editions.** A pinned Edition shows only to readers who may already read it: it is their current Edition, or they may read history. Nothing widens.
3. **Sharing.**
   - Direct and audited: a person-to-person VIEW share of a Study Table inside its home Wing, by the owner.
   - Maker-checker (`shelf.share`): a share to a group, any EDIT grant, or a share to someone without `content.read` at the home node.
   - Revoking is always direct.
4. **Study Table lifetime:** 30 days by default, 90 at most. At expiry, shares end and the version closes. Nothing is deleted, and the owner and auditors keep as-of access.
5. **Agents** may own and fill private Study Tables for their sponsor. They may not author dynamic rules (a rule plus a preview is a probing oracle at machine speed), share, re-home or publish.
6. **Tier C is virtual in S13.** It is the union of member Edition graphs, worked out per reader. Materialised Shelf graphs stay deferred.
7. **Freshness.** A new Edition may be readable before the matcher has matched it. That is a lag, never a leak, and goes in LIMITS. Ingest never waits on rules.

## 0. Foundation (Opus, first). Schema 0.24.x → 0.25.0
The `shelves` and `shelf_members` tables (`db/suci-schema.sql:925-941`) are unused. Nothing reads or writes them, so they are rewritten in place.

**Tables**
- **`shelves`** (identity, never updated): `shelf_id`, `kind` (`SHELF`, `STUDY_TABLE`; READING_ROOM and EXAM_ROOM stay in the CHECK, but the API refuses them), `home_node_id` (a Library or Wing; null for a personal Study Table), `owner`, `created_by`, `created_at`.
- **`shelf_versions`** (close-only):
  - columns: `shelf_id, version, name, description, mode STATIC|DYNAMIC|HYBRID, rule JSONB, rule_sha256, compiled_for` (the pinned ontology Edition IRIs), `expires_at`, `state PENDING|ACTIVE|SUPERSEDED|ABANDONED`, `active_from`, `valid_from/to`, `tx_from/to`;
  - at most one ACTIVE and one PENDING version per Shelf (partial unique indexes).
- **`shelf_members`** (close-only):
  - columns: `member_id`, `node_id` (a Volume; a Stack or Wing stands for its subtree), `effect INCLUDE|EXCLUDE`, `pinned_card` (Volumes only), `added_by`, `valid_from/to`, `tx_from/to`.
- **`shelf_matches(shelf_id, version, card_id, volume_node_id, matched_at)`**, primary key `(shelf_id, version, card_id)`. Positive matches only, ids only.
- **`shelf_volume_index(shelf_id, version, path_ord)`**: the Volumes with at least one matching card, for scope-first reads.
- **`shelf_backfills(shelf_id, version, cursor_card_no, upper_card_no, state, fencing, started_at, finished_at)`**.
- **`shelf_shares(shelf_id, principal_id or group_id, role VIEW|EDIT, valid_from/to, tx_from/to, change_id)`** (close-only).

**Access, epochs and jobs**
- Permissions: `shelf.create` (reader, writer, curator) and `shelf.share` (curator).
- Maker-checker kinds: `shelf.share`, `shelf.rehome`, `shelf.publish` (a Study Table becomes a homed Shelf).
- A new epoch `shelves`, watching `shelves`, `shelf_versions`, `shelf_members` and `shelf_shares`. `Epochs.java` and `EpochMapTest` are updated with it.
- `work_queue` kinds `shelf.backfill` and `shelf.expire`.

**SHELF tier hardening.** Today `PgTransactionalWriter.place` (`:135`) and `LoadOptions` (`:23`) can place a SHELF graph at any node. Such a graph would then be governed by that node's ACL: a grant by placement. No door reaches it today, but S13 closes it:
- `rdf_graphs_shelf` becomes `tier <> 'SHELF' OR (card_id IS NOT NULL AND iri ~ '^urn:focus:<uuid>/<uuid>$')`, with an `rdf_graphs_shelf_place` trigger that derives the card and path;
- the writer and the bulk loader refuse SHELF;
- S13 writes no SHELF graphs.

## 1. Shelves and membership (s13-model, Opus)
**Kinds.**
- **Static:** INCLUDE rows.
- **Dynamic:** one rule.
- **Hybrid:** `(rule ∪ INCLUDE) − EXCLUDE`. EXCLUDE beats both.
- **Study Table:** personal, static only, with `expires_at` required.

**The rule language** is a closed JSON tree, at most 32 nodes and depth 6, compiled by `RuleSql` into SQL over one card at a time.
- Combinators: `and`, `or`, `not`.
- **`under: [callNumber…]`**:
  - at least one is required at the top level;
  - it is evaluated at read time on `ltree_path`, so moving a node needs no backfill;
  - the GiST-indexed `shelf_rule_roots` uses it to route the matcher.
- `meta {source: collected|extracted, key, op: eq|in|exists|prefix|lt|gt, value}` on the card's JSONB. ENVELOPE Editions expose plain keys only.
- `classification in […]`.
- `fact {concept?, kind?, currency?, op, value}` on the card's Tier 1 and Tier 2 facts. Tier 3 facts are deferred, because they append after publish.
- `type classIri`: an `rdf:type` in the card's own Edition graph, with subclasses expanded **at compile time** from the pinned ontology Edition.
- `validatedAgainst ontologyIri`, `effectiveBetween`.

**Locality, the key invariant.** Whether an Edition matches depends only on that Edition's own immutable content and the pinned ontology:
- no atom names another document, a Domain KG or a saved search;
- search results are excluded, because their scores depend on the whole corpus;
- the matcher never calls `reader_edition`.

**Membership.** A reader sees Volume V on Shelf S at (validAt, knownAt) only when all of these hold:
- `e := reader_edition(V, validAt, knownAt)` is not null;
- V is in the reader's scope (`Authority.scopeNow` with the agent intersection);
- no EXCLUDE covers V;
- and one of:
  - (a) a static INCLUDE node covers V, with no pin;
  - (b) the pin equals `e`, or the reader may read history (owner decision 2);
  - (c) `(S, the version ACTIVE at knownAt, e)` is in `shelf_matches`.

Dynamic membership is therefore decided **only by the Edition the reader sees**. A held @3 that matches, while the reader sees an @2 that does not, changes nothing.

**Bitemporality.** Versions and members carry valid time and transaction time. Matches need neither, because a `(version, card)` match never changes. A shred deletes the card's matches: a kept match would answer "was it on this shelf?" about shredded content.

## 2. Backfill and the matcher (s13-backfill, Opus; Fable owns locality and gates)
**Backfill when a rule changes.**
- A rule change writes a PENDING version and its `shelf.backfill` queue row in one transaction.
- Each batch is one transaction:
  1. Check that the claim and the fencing token are still this worker's.
  2. Abandon if the version is no longer the PENDING one.
  3. Evaluate the compiled rule over `card_no` in (cursor, cursor+5,000], up to `upper_card_no`. This covers every committed card, readable or not, so as-of reads and later releases are right.
  4. `INSERT … ON CONFLICT DO NOTHING`, then advance the cursor.
- When it finishes, one transaction closes the old version, makes the new one ACTIVE and bumps `shelves`.
- Readers see the old rule until that switch, never a half-built one. A rule changed during its own backfill ABANDONs the PENDING version.

**The matcher.**
- `ShelfMatcher` runs on a lease (`shelf-matcher`). It follows `publication_log` through `OutboxCursor`, below the shared horizon, so it can lag but never skip.
- PUBLISHED and RELEASED: evaluate the card against every ACTIVE and PENDING version whose `under` roots cover it. Pruning is by `shelf_rule_roots`, plus an `EpochCache` atom index.
- SHREDDED: delete the card's matches.
- SUPERSEDED, QUARANTINED, WINDOW and holds need nothing, because `reader_edition` decides at read time.
- It is not a Dock step: ingest never waits on it.

**Ordering.** A card committed before the backfill snapshot is covered by the backfill. A later card's log row comes after the version exists, so the matcher evaluates it against PENDING too. Both paths are idempotent.

**Ontology.** When a new ontology Edition changes subsumption for a rule's `compiled_for`, the server proposes a new PENDING version and queues it (FR-07).

**Load targets.** Rules × Editions is never scanned.
- At 200 Editions/s with 2,000 live rules (k ≤ 20 relevant per card): ingest drops by at most 5%, and the matcher lag p95 is at most 5 s.
- A backfill over 1M cards takes at most 10 minutes.
- Caps: 2,000 dynamic rules per installation; 2 concurrent backfills; backfill claims run below Dock priority.

## 3. Security (all lanes; Fable gates)
**Per reader only.**
- Every member, facts, graph or search answer is computed from the reader's scope, `reader_edition` and membership, all together. No count that ignores the reader is ever stored or served.
- Pages are `{members, cursor}`, with no totals.
- Backfill status shows only `PENDING` or `ACTIVE`.

**Existence.**
- A homed SHELF is visible to `content.read` at its home node; editing needs `content.curate` there.
- A Study Table is visible to its owner and its current shares.
- An agent sees a Shelf only if every person behind it does.
- An unseen, nonexistent, expired or retired Shelf answers one identical 404: "There is no shelf X."
- Adding a node the caller cannot read answers the same 404 as a missing node.

**Rule text.**
- Only editors see `rule` and the static node list. Viewers see name, description, kind and their filtered members.
- At compile time, every Call Number in a rule or member list must be visible to the author.
- Granting EDIT requires the grantee to see every node referenced. This is checked at approval.

**Preview** (`POST /shelves/rules/preview`) runs under the author's own scope, with scope-first cost, and returns the first page only.

**Timing.**
- Member reads start from the reader's side: the reader's allowed-minus-denied ordinal ranges go into `shelf_volume_index`, with one `reader_edition` probe per visible Volume. Hidden Volumes cost nothing.
- The residual is a visible Volume whose only matches are hidden Editions. It costs one probe and is recorded in LIMITS. It is gated as S11 ended: two copied worlds that differ only in hidden plants, timed interleaved, the order-balanced paired shift two-sided within max(0.5 ms, 2%), with the K-S figure reported beside it. If it fails, the route is rebuilt to read nothing hidden; padding is not the remedy (S11 showed it covers only shifts well under a step).

**Free text.** A curator can type a secret into a Shelf title, as into any document. This goes in LIMITS.

## 4. Tier C (s13-tierc, Opus; Fable gates)
- `GraphScope.Rule.Subtrees` gains a narrowing selector, `shelf (shelfId, version)`.
- `ScopeSql.selectors` adds: the graph's card is a member card at (validAt, knownAt), using the same membership SQL as §1.
  - DOMAIN slices of member cards are included. Built-in slices are included only when named. DOMAIN reference data (no card) is excluded.
- `urn:focus:<shelfId>` is accepted in `graphs`, in FROM and in the `shelf` field of `/graph/query`, and resolves to the selector. It is never stored.
- `GET /api/v1/facts?shelf=` is added.
- **`shelf=` on search** (`POST /api/v1/search`):
  - A Shelf narrows, so the search is always carved, also for a reader of every Library: words "scope" and meaning "exact" only, never an index route.
  - The reader's visible members, as of the search's time, enter the cover as document keys (`ScopeDocs.Cover.docs`), intersected with the reader's scope and `under`. Members the reader cannot see are never read.
  - More keys than the cover allows (20,000) is refused with one sentence, as the S11 gate ruled for any Card too fine for keys.
  - The S11 limits apply to the intersected count: the 3 s budget over 20,000 passages, meaning only over 400,000, refused over 2,000,000. The count is of the reader's own visible members, so the answers reveal nothing about hidden ones.
  - `SearchRoutesLeakageTest` gains a Shelf with hidden members among its plants.
- **External store (S12):** the scope expands to the visible member graphs only, so the `maxScopeGraphs` refusal reflects only what the reader can see.
- **Lens:** shelf scopes fall back to SQL in S13. A Lens member bitmap is deferred to S14.

## 5. API, MCP and console (s13-api Sonnet, s13-console Sonnet)
**REST**
- `POST /api/v1/shelves`, answering 201 with an ETag.
- `GET /api/v1/shelves?kind=&under=&cursor=`.
- `GET`, `PATCH` (If-Match) and `DELETE` (retire) on `/api/v1/shelves/{id}`.
- `POST` and `DELETE` on `…/members`.
- `GET …/members?validAt&knownAt&cursor&limit≤200`, answering callNumber, title, editionNo and `via` STATIC|RULE|PIN.
- `POST …/shares` (direct, or 202 with a changeId) and `DELETE …/shares/{p}`.
- `POST /api/v1/shelves/rules/validate` and `/rules/preview`.
- `POST …/proposals` for re-home and publish.
- Audit `shelf.*`, with ALLOWED, DENIED or FAILED.

**MCP:** `list_shelves`, `get_shelf` (members paged), a `shelf` argument on `query_graph` (and on `search_catalog`, through `LibrarySearch`), and `study_table_add`. Agents get no create-rule or share tools.

**Console**, thin (the server decides):
- `/shelves`: a grid;
- `/shelves/{id}`: Members, Rule (editors only) and Graph tabs; the Graph tab is the existing explorer with the selector;
- `/shelves/new`;
- "Add to Study Table" on Stacks rows;
- shares, re-home and publish in `/admin/approvals`;
- a sitemap entry under Library.

## 6. Proof (s13-leakage: Fable designs, Opus builds; s13-diff and s13-bench: Sonnet, with Haiku generators)
**Leakage v7**, with 0 findings and a planted-leak control. It adds a `TIMING` kind and probes:
- hidden members in static, dynamic and hybrid Shelves;
- a pin to a superseded Edition;
- 404 twins for get, add and share;
- rule text;
- preview;
- an expired Study Table;
- the agent intersection;
- as-of before a grant;
- a shred, then a match probe;
- `shelf=` on graph and facts;
- a non-local rule atom planted on purpose, which the suite must catch.

**Timing gate**, as S11 ended: copied worlds timed interleaved, the order-balanced paired shift, two-sided, within max(0.5 ms, 2%); K-S (pooled, 600 per side) is reported beside it and is no longer the gate. Probes:
1. members with 50,000 hidden matches vs none;
2. a hidden Shelf id vs a nonexistent one;
3. adding a hidden node vs a missing one;
4. a shelf-scoped graph query, hidden-heavy vs empty;
5. `facts?shelf=`;
6. preview of a rule matching only hidden content vs one matching nothing.
7. search with `shelf=`, a Shelf with 10,000 hidden member passages vs none (words "scope" and meaning "exact").

**Differential test.**
- Random worlds (2k cards, 50 rules, 20 readers) under random publish, supersede, quarantine and release, shred, window, move, rule change and ontology Editions.
- The API members must be byte-equal to a direct SQL oracle: the compiled rule over `reader_edition`, plus the ACL, with no `shelf_matches`.
- 10,000 cases, including during ingest and across a rule change. The answer is the old rule or the new one, never a mix.

**Backfill tests:**
- 50 random kill -9s mid-batch give the same result as a clean run;
- a stale worker is rejected by fencing;
- a rule change mid-backfill ABANDONs;
- a publish racing the backfill start is matched;
- a matcher restart resumes with no gap.

## 7. Lanes
| Lane | Model | Owns |
|---|---|---|
| s13-foundation (first) | Opus | §0. Sole editor of schema, `ServerConfiguration` and sitemap |
| s13-model | Opus | `suci-shelves`: `ShelfRule`, `RuleSql`, `PgShelves` membership |
| s13-backfill | Opus; Fable gate | `ShelfBackfillJob`, `ShelfMatcher`, ontology recompile |
| s13-tierc | Opus; Fable gate | `GraphScope`, `ScopeSql`, `GraphQueries`, `facts?shelf`, tier hardening |
| s13-api | Sonnet | `ShelvesController`, `ShelfShareHandler`, MCP tools |
| s13-console | Sonnet | suci-ui shelves screens |
| s13-leakage | Fable designs, Opus builds | v7, the timing gate |
| s13-diff, s13-bench | Sonnet; Haiku | differential test, load |
| s13-gate (last) | Fable | — |

**Order:** foundation → model → backfill ∥ tierc ∥ api → console → leakage, diff → bench → gate.

**Risks:**
- matcher load on ingest;
- the residual of hidden Editions inside visible Volumes;
- the cost of JSONB predicates;
- `GraphScope` is an SPI change that touches the S12 plugin;
- locality eroding as atoms are added. Every new atom needs Fable's sign-off.

**Deferred:**
- materialised Shelf graphs and the ontology lens;
- Lens shelf scopes;
- saved-search rules;
- Tier 3 facts in rules;
- SPARQL `ASK` rules;
- Reading Room (S14);
- reader-facing `shelf.updated` feed events, which need per-reader delivery;
- per-Shelf LLM budgets.
