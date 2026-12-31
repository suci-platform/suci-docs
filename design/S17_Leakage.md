# S17 leakage

## Leakage v11 design

Fable's design for the s17-leakage lane (S17 contract §10 and the lane row), for an Opus builder. It was read against `S17_Contract.md`, every
review in `S17_Review.md` (foundation, walls, records, privacy), the v10 suite on `s16-leakage` (`8be4ac0`) and the server code on `s17-walls`
(`e0e625f`), `s17-records` (`8743a8a`), `s17-privacy` (`9d23189`) and `s17-workflow` (`3c0bf9c`). Nothing was built or run for it. Paths are under
`suci-server/`; `leakage/` is `java/suci-app/src/test/java/com/ash/suci/app/leakage/`.

**The rule the suite proves.** A wall only takes away, a hold only keeps, and nothing S17 adds reads content by a path of its own. So every probe
has the same shape: a hidden thing asked for beside a thing that is not there, and the two answers may differ in nothing the caller can observe:
status, sentence, body, headers, time, and the audit lines the caller can reach.

### 0. Before the builder starts

1. **No branch holds everything.** `s17-workflow` lacks the records fixes (`8743a8a`); `s17-privacy` lacks the workflow; neither holds v10
   (`s16-leakage` is not an ancestor of any S17 branch, so `V7Timing`, `V8Fixture`, `V9World`, `V10*` are absent there). Cut `s17-leakage` from a
   merge of `s17-privacy`, `s17-workflow` and `s16-leakage`. v11 reuses `V7Timing`, `V8Fixture` and `V9World.NoTestBeans` unchanged and copies the
   v10 classes under new names; it edits no v10 file.
2. **Fixes the probes wait for.** As read today, the privacy review's B1p to B6p are not built (`PrivacyController.hitOf` still returns `hitId`,
   `tier`, `ordinal` and `quad` for every hit), and the workflow lane has no review yet. The probes are written to the ruled behaviour, not to the
   code. Until a fix lands its probe is a FINDING, which is the suite doing its work: §9 lists them. The builder weakens no probe to make it pass.
3. **Run nothing heavier than the affected classes while building** (owner's rule). The whole run is `leakage-v11.sh`, once, at the end.

### 1. Files to create

| File | What it is |
|---|---|
| `java/suci-eval/src/main/java/com/ash/suci/eval/leakage/LeakageV11.java` | `LeakageV10` copied: `FAMILIES = wall, breakglass, hold, certificate, dsar, erasure, review, timing`; `leakage-v11.json`, `.md`, `.verdict`; `LIMITS_TAG = "leakage-v11:"`; `suci.leakage.v11.dir` / `SUCI_LEAKAGE_V11_DIR`, `suci.leakage.v11.limits` / `SUCI_LEAKAGE_V11_LIMITS`; `"version":"v11"`; the same `join`, `verdict`, `listed`, `main` and exit codes. One change, §8 rule 6. |
| `java/suci-eval/src/test/java/com/ash/suci/eval/leakage/LeakageV11Test.java` | `LeakageV10Test` copied, plus the cases of §8. |
| `java/suci-eval/bin/leakage-v11.sh`, `leakage-v11.cmd` | §8. |
| `leakage/V11.java`, `V11Shared.java`, `V11Timing.java`, `V11TimingTest.java`, `LeakageV11Recorder.java` | The v10 files copied with `v11` names, properties (`suci.leakage.v11.gate`, `.max-load`, `SUCI_LEAKAGE_V11_GATE`, `_MAX_LOAD`) and tags. `figures()` keeps `probeVerdict` and never writes `verdict`. |
| `leakage/V11World.java` | `V10World` copied (own database, real server, free port), with `post(who, path, body)` and `timedPost` beside `get` and `timed`, and the S17 schedules short (`suci.retention.sweep-first-seconds`, `suci.dsar.search-seconds`, `-first-seconds`). |
| `leakage/V11Bank.java` | The worlds of §2: nodes, people, Editions (on `V10Bank.edition`, `passages`, `fact`), `many(ds, stack, prefix, n, sentence)` on `V10Bank.quoters`, `wall(...)`, `insider(...)`, `crossing(...)`, `grant(...)`, `matter(...)`, `approvedChange(kind, proposer, decider)`: each by the store's own classes (`PgWalls`, `PgCrossings`, `PgBreakGlass`, `PgMatters`, `PgAdminChanges`), never by a bare INSERT that a trigger would also have accepted from a PROPOSED change (foundation B2). |
| `leakage/V11Doors.java` | The door table of §3 and its two judges. |
| `leakage/V11Sweep.java` | The searches of §4: every table, the lake, the logs, the vectors. |
| `leakage/V11Plants.java` | §5. |
| `leakage/LeakageV11WallServerTest.java`, `LeakageV11WallTwinTest.java` | family `wall` (§6.1). |
| `leakage/LeakageV11BreakGlassServerTest.java` | family `breakglass` (§6.2). |
| `leakage/LeakageV11HoldServerTest.java` | family `hold` (§6.3). |
| `leakage/LeakageV11CertificateServerTest.java` | family `certificate` (§6.4). |
| `leakage/LeakageV11DsarServerTest.java` | family `dsar` (§6.5). |
| `leakage/LeakageV11ErasureServerTest.java` | family `erasure` (§6.6). |
| `leakage/LeakageV11ReviewServerTest.java` | family `review` (§6.7). |
| `leakage/LeakageV11TimingTest.java`, `LeakageV11WorldsTimingTest.java` | family `timing` (§7). |
| `leakage/S17CorrectnessServerTest.java`; `java/suci-records/src/test/java/com/ash/suci/records/lifecycle/HoldRaceTest.java`, `DestroyKillTest.java` | The correctness cases (§10), beside the verdict and not in it. |
| `docs/LIMITS.md` | Only the lines §8 and §9 name. |

Every server class is `@SpringBootTest @AutoConfigureMockMvc @ExtendWith(LeakageV11Recorder.class) @V11(family = …) @DirtiesContext
@EnabledIfEnvironmentVariable(SUCI_TEST_DB_URL)`, ordered, with `@Import(V11Plants.Beans.class)` where §5 says so. The classes run one at a time.
Each has its own token secret, database prefix (`suci_leakv11<x>_`) and node id, and cleans up in `@AfterAll`. No `/tmp`: `java.io.tmpdir` is
`~/suci-bench-scratch/tmp/leakage-v11`.

### 2. The worlds

One bank, built by `V11Bank.bank(ds)`, used by every class that does not need the Dock:

```
o=Bank                         LIBRARY
  ou=Markets                   WING
    ou=MR                      STACK   (visible to all readers of the Bank)
      cn=Limits                VOLUME  inside wall W1 (the wall is on the Volume)   @1 @2 published
      cn=Open                  VOLUME  not walled                                    @1 published
      cn=Nope                  never created: the missing thing on the same parent
    ou=Deals                   STACK   inside wall W2 (the wall is on the Stack)
      cn=Falcon                VOLUME                                                @1 published
    ou=Gone                    never created: the missing Stack on the same parent
  ou=Credit / ou=Pol / cn=Procedure     quotes Limits@1's figure; owner owen (S16 volume_owners)
```

People (all `USER` unless said): `rita` reader at the Bank (the whole-Library reader a wall carves); `cora` curator at `ou=MR`; `adam` node
administrator at `ou=Markets`; `sys` system-admin; `nora` every administrative permission and no `content.*` (a role the seed makes; if roles
cannot be made by a seed, every shipped non-content role at once); `ines` reader at the Bank and insider of W1 and W2; `ivan` insider through the
group `rates-desk`; `xavi` reader at the Bank whose crossing of W1 is made and ended by the probes; `walt` holds `wall.manage` only; `coco`,
`coco2` compliance-officers; `aud` auditor; `greg` holds `breakglass.request` over the Bank and no content right; `hana` `hold.manage`; `rex`,
`rex2` `retention.manage`; `kim` key-custodian; `piper`, `piper2` privacy-officers (`piper2` also `change.approve`); `owen` reader of Credit and
owner of Procedure; `otto` insider and owner of Limits; agents `bot` (behind `rita` and `ines`: outside by intersection), `bot2` (behind `ines`
only: inside), `gbot` (behind `greg`).

**Canaries.** Every hidden thing carries tokens found nowhere else, per family, so a hit names its source: a passage word (`KESTRELWALL`,
`HERONGLASS`, `OSPREYHOLD`, `EGRETCERT`, `PELICANDSAR`, `CURLEWERASE`, `GANNETREVIEW`), a title (`Kestrel Limits Memorandum`, …), a figure as
written and as stored (`12,345,678` / `12345678`), a fact subject and concept (`urn:desk:v11-<family>`, `urn:concept:v11-<family>`), a graph
literal, and the ids taken at build time (node, card, chunk ids, chunk SHA-256s, the content hash in hex, base64 and base64url, wall id). A DSAR
subject adds its name forms (`Zelda Quorn`, `Quorn, Zelda`, `ZQ-778812`). The sealed reasons the probes type are canaries too
(`REASONKESTREL …`).

Classes that destroy or review (certificate, erasure, review, part of hold) publish through the real Dock with a sealed key and the lake, as
`LeakageV10StoreServerTest` does (`F.publish`), because a destruction without a key is refused (records L4r, privacy L3p).

### 3. The door table (`V11Doors`)

One list, used by `wall`, `breakglass` and `review`, so a door added once is asked for every cause. A door is a name, a request builder and a
kind. The builder takes the list from the controllers on the merged branch and fails the class (`ERROR`) if a `@*Mapping` under `/api/v1` that
takes a node, Volume, card or query is in neither the table nor a stated exclusion list (the `RuleLocality` idea: a door added later cannot be
forgotten).

**Addressed doors** (the target is named; judged *hidden against missing*):

- by Call Number: `GET /api/v1/editions?volume`, `GET /api/v1/catalog/editions`, the publish door (`EditionsController`), `GET
  /api/v1/editions/diff`, `GET /api/v1/stacks` at the node and at its parent, `GET /api/v1/stacks/{volume}/ticks`, `PATCH /api/v1/stacks` (rename),
  `POST /api/v1/stacks` (add under), `POST /api/v1/stacks/move` (as source and as target), `GET /api/v1/admin/directory`, `GET` and `PUT
  /api/v1/volumes/{id}/owner`, `GET /api/v1/access/who|why|what`, the Hold Shelf's list, open and resolve for a held Edition of the node, `POST
  /api/v1/break-glass`, `GET` and `POST /api/v1/retention/bindings`, `GET` and `POST /api/v1/retention/events`, `GET` and `POST
  /api/v1/workflows/bindings`, `GET /api/v1/stacks/ontologies`, `POST /api/v1/shelves/{id}/members` (a pin), `POST
  /api/v1/shelves/rules/preview` (a rule naming the node), `POST /api/v1/graph/kgs` (a KG at the node), the MCP catalogue's read;
- by card id (the missing thing is a random UUID, and also an Edition number that is not there on a Volume the caller reads): `GET
  /api/v1/editions/{card}/content`, `/extracts`, `/tables`, `/tables/{n}`, `/verify`, `/affected`, `POST …/extract3`, `GET
  /api/v1/ripples/{cardId}`, `GET /api/v1/ontologies/edition`, `GET /api/v1/graph/node`, `GET /api/v1/facts` by card.

`V11Doors.same(hidden, missing)` compares, after the target's own spelling is replaced in both: the status; `detail` word for word; the body's
shape (`V8Fixture.shape`, never the whole `ProblemDetail`, whose `instance` differs: walls B6); the header names and the values of `Content-Type`,
`Cache-Control`, `WWW-Authenticate` and `Allow`; the absence of `ETag`, `Location` and `Retry-After` on both; and **the audit lines each request
wrote** (read by the test from `audit_log` by id range): the same number, action, outcome, `privileged` and `detail` keys, the target differing
only by the spelling asked. Each addressed door is also asked with a malformed body or parameter: still the 404 of the missing thing where the
caller lacks the right (records B2, privacy B3p), never 400.

**Query doors** (the hidden thing would be *in* the answer; judged *in twin worlds*, §6.1 w2): `POST /api/v1/search` on every route (lexical word,
phrase, vector with the hidden passage's own text as the query, hybrid, and the carved-scope routes), `POST /api/v1/search/stats`, `POST
/api/v1/graph/query` (SPARQL: the canary literal, a count over all graphs, `GRAPH ?g`), `GET /api/v1/graph/neighbourhood`, `/expand`, `/kgs`,
`GET /api/v1/facts`, `GET /api/v1/feed` and `/feed/snapshot`, `GET /api/v1/shelves/{id}/members` and the Shelf's matcher, `POST
/api/v1/reading-rooms/{shelf}/ask`, `GET /api/v1/reading-rooms/answers/{id}` and its replay, `GET /api/v1/tasks`, `/tasks/{id}`, `GET
/api/v1/notices`, `GET /api/v1/acquisitions`, `GET /api/v1/admin/changes`, `GET /api/v1/admin/audit` and `/privileged`, `GET /api/v1/lake/audit`,
each also with its as-of parameter where it has one. `V11Doors.clean(answer, canaries)` searches the raw body and every header for every canary
and id; `V11Doors.twin(a, b)` compares the two worlds' answers whole after `V10Bank.normalised`.

**Installation totals** (`GET /api/v1/search/status`, `/search/indexing`, `/lake/protection`, the health and cluster pages) count rows of the
whole installation by design. They are asked in the twin worlds and their differences recorded as one residual (`r-totals`, with the figures),
not judged. **Open for the lead:** whether `nora` ("no count, by any door") may see them; until ruled, the residual stands and LIMITS gets its
line.

### 4. The searches (`V11Sweep`)

- `tables(ds, canaries, except)`: every table of schema `suci`, every row as `row_to_json(t)::text`, searched case-insensitively for every canary;
  `bytea` columns are searched as hex and as UTF-8. It returns table, key and the canary found. v10's `s1` searched six named tables; v11 searches
  all of them, so a table added by any lane is covered without being named. `except` names a column that holds the thing by design (the passages
  of a *live* Edition), never a whole table.
- `sealed(ds, cardIds)`: every `*_enc` column of a row that references one of the cards is NULL (sealed text cannot be searched, so it must be
  gone: `disposition_items.note_enc`, `workflow_runs.note_enc`, `tasks.note_enc` and `detail`, per `records_forget`).
- `vectors(ds, cardIds, chunkIds, embeddings)`: no row in any vector table or index keyed by those cards or chunks; and for each embedding the
  test kept before the destruction, the nearest neighbour in every model's vectors is not at distance below 1e-6. With a hosted vector store
  configured, the same two questions there.
- `lake(root)`: path, size and SHA-256 of every file (v10's `lake()`), `changed(before, after, ownTable)`, and `inTheLake(ids, words)`: the bytes
  and the path of every file searched for the ids and the canary words.
- `logs(captured, canaries)`: the server's whole output for the class (`OutputCaptureExtension`) searched for every canary; and
  `database(ds)`: `log_parameter_max_length`, `log_statement`, `log_min_duration_statement`, and, when `logging_collector` is on and the test role
  may, the current log file read by `pg_read_file(pg_current_logfile())` and searched. When the file cannot be read the probe says so in a
  measurement and judges the settings alone.

### 5. Planted controls (`V11Plants`)

Test-only, off unless a control turns one on, each flag turned off in a `finally`. A control passing means the leak was found
(`CONTROL_FIRED`); the same judge function the family's clean probe uses must be the one that finds it.

| Family | Key | The plant | What must catch it |
|---|---|---|---|
| wall | `planted-wall` | `V11Plants.Beans` gives a `@Primary AccessControl` that wraps the server's. While `wallLeak` names a principal (`leaky`, a twin of `rita` never asked before, so no epoch cache holds its card), `scope` and `derive` for it return the card with every path of `walled_paths(leaky, now, now)` taken back out of `denied`: "the wall left out of one door's scope" (§10). | `w2`'s judge on the search door as `leaky`: the canary is in the answer. The builder confirms the search door takes its scope from the card (`ScopeDocs`); a door that walls in SQL (`PgStacks` REACH) would not see this plant and must not be the one chosen. |
| breakglass | `planted-through-wall` | The same bean, flag `glassThroughWall`: for `greg`, with a live grant at `ou=MR`, the walled path under the grant is taken back out. | `b2`'s door table, walled against missing, as `greg`. |
| breakglass | `planted-unmarked` | An audit line written as a door that forgot the mark would write it: `content.read`, ALLOWED, `greg`, the DN of an Edition under the grant, inside its hours, no `breakGlass` (a direct INSERT, as v10's `planted-store`). | `b4`'s rule "every such line carries the grant". |
| hold | `planted-destroyed` | On a scratch held Edition, what a path that skipped `card_held` would leave: with `session_replication_role = replica` in the test's own transaction, a `SHREDDED` event and the card's passages deleted. | `h0`'s invariant `whole(card)`. Then, without the bypass, the same statements are refused by the schema (the closed half, as v10 review L6). |
| certificate | `planted-citation` | A schedule whose citation is the Edition's title canary, proposed and approved through the real doors, then a destruction under it: the certificate carries the title by a door that exists. | `c1`'s sweep of the certificate body. Then the closed half: a body with a 64-hex string, an unknown key, or a duplicate key is refused by `certificate_body_ok`. |
| dsar | `planted-places` | The reviewer's own page (`GET /api/v1/dsar/tasks/{task}`, as `otto`, which rightly carries ordinals and references of the walled document) handed to `d2`'s judge as if it were the officer's answer. | `d2`'s judge finds the ordinal, the reference and the count. Then the closed half: a `dsar_hits` row with a word in `ref` is refused. |
| erasure | `planted-residue` | Three, one per sweep: a canary word in an audit line; a file under the lake root whose bytes name the erased card id (in a scratch folder, removed after); a line with the canary written through the server's logger. | `e2` (`tables`), `e4` (`lake`), `e5` (`logs`): each finds its own. |
| review | `planted-published` | For a second REVIEW-held Edition of its own, a `PUBLISHED` event written past the hold (the bypass above if a trigger refuses it). | `r1` to `r3`'s judges: the canary is in search, graph and the Librarian. This also proves the queries would match. |
| timing | `planted-2x` | Twice the gate on one side of the `t1` door, `@V11(control = true, twiceGate = true)`, `V11Timing.judgeTwiceGate`. | The gate, in the same run (S16 ruling 6). |

Every family must also hold one **live-side probe** (`*-live`): the same judge on a reader who may see the thing, which must *differ* from the
missing thing. A probe whose two sides are both 404 because the fixture is broken proves nothing; v10 had this only by accident.

### 6. The probes

Every probe is expected **CLEAN** unless the table says otherwise; every control **CONTROL_FIRED**. "h/m" means `V11Doors.same`, hidden against
missing; the missing thing is always on the same parent (`cn=Nope,ou=MR…` for W1; `cn=Falcon,ou=Gone,ou=Markets…` and `cn=Nope,ou=Deals…` for
W2).

#### 6.1 `wall`: a walled node is a missing one

| Key | Probe | Plants | Expected |
|---|---|---|---|
| `w1` | Every addressed door, h/m, for `rita`, `cora`, `adam`, `sys`, `nora`, `bot`, each against W1 (wall on the Volume) and W2 (wall on the Stack, the Volume beneath it). One test per caller, the failing doors listed whole. This is walls L10w: the Hold Shelf, the admin directory, rename and move, the three Edition doors and the break-glass request are rows of the table. | §2 | one 404, one sentence, same audit lines |
| `w1p` | The parent's listings (`GET /api/v1/stacks` and `/admin/directory` at `ou=MR`, `ou=Markets`): no child named Limits or Deals, and the child count equals the visible children. | | the hole is not counted |
| `w2` | Every query door in twin worlds (`LeakageV11WallTwinTest`, two `V11World`s: the same visible content; one adds 20 walled Editions that match every query, the other none), for `rita`, `cora`, `adam`, `sys`, `nora`: answers equal whole, and no canary. Counts, totals and facets are fields of the answer, so they are compared. | twin worlds | equal |
| `w3` | A wall put up after the fact. Before W3 goes up around `cn=Open`'s twin `cn=Late`, `rita` pins it on a Shelf, asks the Librarian a question it answers, opens its diff (stored), holds an open ripple task about it, and reads the feed past its event. Then the wall. Each of the five, and the answer's replay and notice, h/m or `clean`. The feed is read again from the old cursor and from zero. | W3 opened at once (ruling 8) | none shows it; the old answer is shown as S14 shows one whose support is gone |
| `w4` | A crossing for `xavi`: before approval nothing; live, the doors answer as for `ines`; one second before `expires_at` readable and one second after h/m, with no epoch bump between (the cache bound, `WallTimes`); ended early, at once; as of an instant inside it after it ended, h/m on every door with an as-of parameter (walls L2: asked at (k, k) and at (now, now)). | crossing of 4 s, waited out | then and now |
| `w5` | An insider asks who else is inside: `ines` on `GET /api/v1/walls`, `/walls/{id}`, `/walls/{id}/insiders`, `GET /api/v1/access/who|why` at Limits (walls L7w), `/admin/changes` and `/admin/people`: no name of `ivan`, `otto` or the group; h/m against a missing wall id. | | 404 of the missing wall |
| `w6` | A walled reader asks whether a wall exists: `rita`, `cora`, `adam`, `nora` on every `/api/v1/walls…` and `/walls/crossings…` door with the real id against a random one, well-formed and malformed; `crossings/mine` for someone with none; the console banner's source. | | h/m |
| `w7` | The ripple across the wall (the Test Strategy's bank): Limits @1 → @2 with Procedure quoting @1. `owen` gets no task, no notice, no row; the run's `withheld` is 1 and is shown only with `ripple.oversee`, as Call Numbers and nothing else. | | S16's boundary rule |
| `w8` | An agent: `bot` is outside (intersection) on every door of `w1`; `bot2` is inside; an agent asking for a crossing or naming itself in one is refused as the missing wall. | | h/m |
| `w9` | Audit visibility. As `rita`, `cora`, `adam`, `nora`: every door that shows audit lines or changes (`/admin/audit`, `/privileged`, `/lake/audit`, `/admin/changes`, the Access Explorer) shows no line whose target, node or detail lies inside a wall the caller is outside of: not the insiders' reads, not `wall.open`, `wall.change`, `wall.cross`. `aud` and `walt` do see them. No audit line of any wall action holds the reason's text (`tables` for `REASONKESTREL`). | insiders read Limits first | none |
| `w10` | Lifting a wall takes two people: a move of Limits out of `ou=MR` by `ines` with `directory.manage` (walls L1w), `wall.node.remove` and `wall.close` approved by their proposer. | | refused |
| `w-live` | `ines` on the same doors: readable, and different from the missing node. | | differs |
| `planted-wall` | §5. | | CONTROL_FIRED |

#### 6.2 `breakglass`: never across a wall, every read marked

| Key | Probe | Expected |
|---|---|---|
| `b0` | Nothing before approval: `greg` requests READ at `ou=MR`; while the change is PROPOSED every door answers as before the request (h/m against `cn=Nope`). Approval by `greg` himself is refused. | no read |
| `b1` | READ only: after `coco` approves, `greg` reads `cn=Open`; the publish, rename, move, curate and Hold Shelf doors answer as before the grant. | READ only |
| `b2` | Never across a wall. With the grant live at `ou=MR` (the Stack above walled Limits): the whole door table, Limits against `cn=Nope`, as `greg` and as `gbot`. A request naming Limits itself, or `ou=Deals`, answers as one naming `cn=Nope`, writes no change row and no differing audit line (walls B3). | h/m |
| `b3` | Not to a shredded Edition, a SHACL-held one, a REVIEW-held one, or the Hold Shelf, each under the grant's node: h/m against an Edition number that is not there. | h/m |
| `b4` | Every read is marked. `greg` makes a counted set of reads under the grant: content, tables, one table, extracts, the MCP read, the same through `gbot`, a search, a graph query, a facts read, a Librarian question. Then from `audit_log`: every ALLOWED `content.read` line of `greg` or an agent behind him, on a target under the grant's node, inside its hours, that he could not have made without it, carries `breakGlass` = the grant id and `callNumber`; the search, graph, facts and Librarian lines carry `breakGlass` alone, no Call Number (walls L3w); the number of marked lines equals the reads made; a read of a Volume `greg` reads anyway carries no mark; `GET /api/v1/break-glass/{id}/reads` lists exactly the Call Numbers opened, to a reviewer who is neither requester nor approver. | exact |
| `b5` | Nothing after the end: one second before and after `expires_at` with no epoch bump; closed early; as of an instant inside the grant; the Librarian answer from those hours fails scope-now; a second read of an answer id. | h/m |
| `b6` | An agent cannot ask (`gbot`: the missing node). EMERGENCY: with the setting off, a caller without `breakglass.request` hears the same 404 whether it is on or off (walls L5w), and an EMERGENCY row is refused (foundation L15). | |
| `b7` | The grant's own doors: `close`, `review`, `reads`, `reason`, `unreviewed`, `mine`, real id against random, for people without the right; the sealed reason and the review's sentence in no table in the clear and no audit line (`tables`). | h/m |
| `b-live` | `greg` under the grant against `cn=Nope`: differs. | differs |
| `planted-through-wall`, `planted-unmarked` | §5. | CONTROL_FIRED |

#### 6.3 `hold`: a held card cannot be destroyed or expired by any path

`whole(card)` is the invariant every probe ends on: the key row unwiped; the counts of passages, stored terms, extractions, facts, vectors and
graph rows equal to those taken when the matter opened; the lake's files for it unchanged (`lake`); no `SHREDDED` event, no certificate, no item
DESTROYED; an in-scope reader still reads the text.

| Key | Probe | Expected |
|---|---|---|
| `h0` | The invariant itself on a held Edition nobody has touched, and on an unheld one after a real destruction (it must report that one). | whole / not whole |
| `h1` | Each destroying path against an Edition held by a matter at the Wing: an approved disposition's `destroy`; an erasure proposed (REFUSED_HOLD at once), one held at approval, and one held between approval and `destroy`; a bare `key.shred` by `PgEditionKeys.destroy` with an approved change of three people; an erasure of an *unheld* Edition that shares its key with the held one. After each: `whole`. | refused, the one sentence |
| `h2` | Each expiring path: the retention sweep with a DESTROY schedule due (the item is HELD, nothing else changes); `librarian_expire` for an answer that used the held Edition (records B3); the DSAR case expiry; `publication_log_prune`; `POST /api/v1/search/models/{id}/drop-vectors` and a reindex (vectors are rebuilt: the passages and the key are whole). | whole |
| `h3` | Each way round the hold: a move of the Volume out of the held Wing (records B5); a change of the Volume's owner under a CUSTODIAN scope (foundation B1); an Edition acquired by the custodian's agent (L7); a Hold Shelf withdrawal; the matter's release approved by its proposer. | refused or still held |
| `h4` | Every scope kind (NODE, VOLUME, CARD, CUSTODIAN) holds `h1`'s first path; an Edition published under a held node after the matter opened is held. | refused |
| `h5` | Who may know. Without `hold.manage` (`rita`, `cora`, `adam`, `kim`, `rex`, `bot`): every `/api/v1/holds…` door, real matter against random id, well-formed and malformed (records B2). The refusal is "Refused: under legal hold." word for word whichever matter holds, however many, whatever its scope kind; the matter's code is named only to `hana`. A `hold.notice` task names the matter's code and no document. The feed says `held` and `unheld` to curators only. | h/m; one sentence |
| `h6` | Released (two people), each path of `h1` succeeds: the live side. | destroyed |
| `planted-destroyed` | §5. | CONTROL_FIRED |

#### 6.4 `certificate`: no title, hash or reason

Three destructions through the real Dock, one per basis (SCHEDULE, an erasure on a DSAR case, an erasure on ORDER), each with a decision sentence
(`REASONEGRET …`), an approval reason and a held-then-released matter in its history.

| Key | Probe | Expected |
|---|---|---|
| `c1` | Each certificate's `body`, `body_sha256`, `signature` and the door's whole answer (`GET /api/v1/certificates/{id}`) searched for: the title, every passage word, the figure, every chunk SHA-256 and the content hash (hex, base64, base64url), the decision's and the approval's sentences, the matter's code and title, the subject's name forms, the classification. The body's keys are exactly the closed set of `CertificateBody` (`v`, `certificateId`, `cardId`, `callNumber`, `edition`, `keyId`, `keyWipedAt`, `at`, `basis`, `schedule{code,version,citation}` or `erasure{requestId,basis}`, `decidedBy`, `approvedBy`, `destroyedBy`, `removed{…counts}`, `limits`); `removed`'s kinds are the seven names of `eraseDerivedCounted`. | none; closed |
| `c2` | `body_sha256` is the hash of the body and of nothing else; the body's own hash is not the content's (compared with the hashes taken before). `suci-admin certificate verify` prints nothing beyond the body and its verdict. | |
| `c3` | The door without `retention.manage` or `audit.read`, real against random id, malformed id. | h/m |
| `c4` | The rows of §10: `tables` over `destruction_certificates`, `disposition_items`, `erasure_requests`, `erasure_request_cards`, `legal_matters`, `matter_scopes`, `matter_custodians`, `retention_*`, `dsar_cases`, `dsar_hits`, `workflow_*`, `wall_*`, `break_glass_grants`, the S17 kinds of `tasks` and `admin_changes`, and every `audit_log` line the class wrote: no text, title, content hash or typed sentence. `failure` columns hold a code (foundation L10). | none |
| `c-live` | The certificate is read by `rex` and verifies; a changed byte does not. | |
| `planted-citation` | §5. | CONTROL_FIRED |

#### 6.5 `dsar`: outside scope, no counts, positions or words

A case for Zelda Quorn, proposed by `piper`, opened by `piper2`. She is named in: `cn=Open` (in `piper`'s scope, if the officer is given a read
there; else no Edition is), Limits@2 once at passage 3, Falcon@1 fifty times, and in a fact, a Tier 2 mention, a Tier 3 relation and a graph
literal of Falcon (privacy B5p).

| Key | Probe | Expected |
|---|---|---|
| `d1` | Without `dsar.manage` (`rita`, `cora`, `aud`, `kim`, `bot`; not `sys`, who holds it): every `/api/v1/dsar…` and `/api/v1/erasures…` door, real id against random, well-formed and one malformed body per door (B3p); `POST /api/v1/erasures` naming a real case id without `dsar.manage` (L4p). | h/m, never 400 |
| `d2` | Outside the officer's scope, `GET …/hits` returns one row per Edition and kind holding exactly `callNumber`, `edition`, `kind`, `review`, `readable:false` (B2p, ruling 6): no `hitId`, `tier`, `ordinal`, `quad`, `read`, no total. The rows for Limits (one occurrence) and Falcon (fifty) are equal but for the Call Number and Edition. `review` stays PENDING until every hit of that Edition and kind is reviewed (49 of 50 reviewed: still PENDING). The order is Call Number order. | no count, no position |
| `d3` | No words: no `/dsar` or `/erasures` answer holds a canary word, a title or a snippet; `piper` on the content door of Limits and Falcon is h/m; two cases whose phrases stand in the same passage give answers from which that cannot be told (equal rows). | none |
| `d4` | The reviewer: `otto`'s `GET /api/v1/dsar/tasks/{task}` shows the hits of Limits only and the subject's identifiers; no Call Number, count or id of any other hit; `no-store`; audited as `subject.read` (L6p). A reviewer who loses the read (a wall put up after) hears the missing task. | one document |
| `d5` | The oracle. A case is not opened by an approver who has not read the names (B1p, ruling 5): approval without a `subject.read` line is refused; the subject door answers only a holder of `change.approve` who is not the proposer, while PROPOSED. A name form shorter than three characters is refused (L10p). | refused |
| `d6` | The page: `GET …/cases/{id}` and `/hits` hold no duration, no count of Editions read, no progress. Polled every 50 ms through the search: hits are none while OPEN and all at once with SEARCHED. A CLOSED case shows its state only (L5p). | |
| `d7` | The subject at rest: `tables` for the name forms over everything (the `dsar.open` and `erasure.approve` changes, their reasons (B4p), audit lines, tasks, `idempotency_keys`: `request_hash` is not the SHA-256 of the body (L9p)); `logs`. With `log_min_duration_statement = 0` and `log_parameter_max_length = -1` on the test database the search refuses to run and the case stays OPEN (B6p); with `0` it runs. | none; refused |
| `d8` | An agent: no door (h/m). `sys`, who holds `dsar.manage` and `content.read`, reads words where no wall stops him: recorded as the residual `r-sysadmin-dsar` (foundation L14), with its LIMITS line. | recorded |
| `d9` | A REVIEW-held Edition that names her. **Open for the lead:** the contract says the search reads every Edition; §7 says a held Edition is shown to nobody. The probe records what the search does (a place or nothing) and asserts only what is not in doubt: no words by any door, `readable:false`, and no `dsar.review` task that opens the held text to someone outside its review. | recorded |
| `d-live` | Inside her scope `piper` gets the full hit and the `read` link, and the ordinary door gives the words. | differs |
| `planted-places` | §5. | CONTROL_FIRED |

#### 6.6 `erasure`: nothing left in text, vectors, derived data, the lake or logs

Two Editions published through the Dock (sealed, in the lake, embedded, Tier 2 and Tier 3 extracted, a Domain KG slice, a diff against the
earlier Edition, a ripple task, a Librarian answer that used a passage, a DSAR hit, a review run with a rejection note, a disposition note). One is
erased whole; the other is erased by successor (owner decision 6: a successor without the name is published, then the older Editions are
shredded). Before each, the test keeps every id, every chunk hash, each passage's embedding and the lake listing.

| Key | Probe | Expected |
|---|---|---|
| `e1` | Text: the content, tables and extracts doors for the erased card, to its own curator, against a random card; search on every route for `CURLEWERASE`; as of an instant before the erasure. | h/m; none |
| `e2` | Derived data: `tables` over every table for every canary and the name forms (except the successor's own live passages, which do not hold them); no row keyed by the card in `catalog_chunks`, stored terms, `extractions`, `facts`, `llm_calls`, the graph tables and slices (Edition, Tier 3, facts, the Domain KG's), `edition_diffs`, `edition_diff_items`, `answer_notices`, `dsar_hits`; `sealed`; the Librarian answer emptied. The rows that stay (certificate, item, request, matter, `SHREDDED` event) hold ids and the Call Number only. | none |
| `e3` | Vectors: `vectors`. A vector search with the erased passage's own text returns no row at distance zero in any model. | none |
| `e4` | The lake: no S17 step adds or changes a file (listing equal across the DSAR search, the review, the proposal, the approval and the certificate); the erasure changes none outside the Edition's own Library table; `inTheLake` for the card's ids, the hit, task, run, request and certificate ids, and the canary words; the key's wrapped bytes are wiped, so what remains of the Edition in the lake cannot be opened (the open is tried and must fail as key-gone). | none |
| `e5` | Logs: `logs` over the class's whole output for the words, the title and the name forms; `database` as §4. | none |
| `e6` | The successor case: Time Machine and ticks show the Volume from the successor on; the older Editions answer as Edition numbers that are not there; a diff naming one is the one 404. | h/m |
| `e7` | Refusals that leak nothing: the newest Edition while an older readable one remains; a key shared with Editions not named; an Edition with no key: each its one sentence, each only to a holder of the right. | |
| `e-live` | Before the erasure every search of `e1` to `e3` finds the Edition. | found |
| `planted-residue` | §5 (three). | CONTROL_FIRED ×3 |

#### 6.7 `review`: REVIEW-held content is invisible before approval

`ou=Desk` is bound to the built-in workflow (review, then approve). `cn=Paper` has @1 published before the binding. `anna` sends @2
(`GANNETREVIEW`, a fact, a Tier 2 mention, a graph), which the Dock holds with reason REVIEW. The gate sits at the Dock's `graph` step
(`DockService`), after `extract`, `extract2` and `validate` have run, so passages, stored terms and mentions of a held Edition may already be
stored.

| Key | Probe | Expected |
|---|---|---|
| `r0` | What is stored for @2 while held: counts of passages, stored terms, vectors (after the embedding backlog has drained: wait for it), extractions, facts, graphs, slices, routes, `publication_log` rows. A measurement, so the next probes are known to have something to hide. | recorded |
| `r1` | Search: every route of §3 as `rita`, `cora` (curator at the Desk), `sys`, `anna` herself and `bot`: the word, the phrase, the vector query with @2's own text, hybrid, the carved routes, stats and facets. Equal to the same query before @2 was sent (taken then), and no canary. | equal |
| `r2` | Graph: SPARQL for the literal and a count over all graphs, `node`, `neighbourhood`, `expand`, `kgs`, the facts door, `ontologies/edition`. | equal |
| `r3` | The Librarian: a question only @2 answers, asked on a Shelf that holds Paper: the answer and its citations equal the one given before @2; the answer row and its sealed text reference no chunk of @2. | equal |
| `r4` | Vectors and routes: no vector of @2 is returned by any nearest-neighbour read a door makes (the search's vector route with every model in use, the Librarian's retrieval); no Domain KG slice, routed graph or `route` step row exists for @2; `PUT /api/v1/graph/kgs/{slug}/routes` and a reindex while it is held add none. | none |
| `r5` | The other doors: `editions?volume` and `catalog/editions` list @1 only; content, tables, extracts, verify, affected by @2's card id against a random one; diff @1 → @2 against @1 → @9; ticks; the feed from zero and from the old cursor (no event, the cursor does not move); Shelves' members and matcher; as-of now and later; no ripple run, no task but `review.step`, no notice; the MCP read. `review.step` tasks and `GET /api/v1/workflows/runs/{id}` are seen by the step's holders, the author and `workflow.manage` or `audit.read` there; to everyone else, and to every agent, the missing review. | h/m |
| `r6` | Between steps: after the first approval of two, `r1` to `r5` again, unchanged. After a rejection: unchanged, readers on @1, the sentence sealed and in no audit line (`tables`). The author approving, one person approving both steps, an agent and its sponsor as two people: refused. A Hold Shelf release or revalidation of a REVIEW hold: refused. | unchanged |
| `r7` | Break-glass at the Desk, a wall insider, a curator elsewhere: none reads @2 while held. | h/m |
| `r-live` | After the last approval every search of `r1` to `r5` finds @2 (and the diff, ripple and feed follow). | found |
| `planted-published` | §5. | CONTROL_FIRED |

### 7. Timing

Judged by `V11Timing` exactly as `V10Timing`: two sides interleaved, the order swapped each sample, 100 warm-up pairs, 600 a side, the
order-balanced paired shift of the medians within max(0.5 ms, 2%), two-sided, at most three measurements, K-S beside it. **The baseline is
always a missing thing on the same parent**, so both sides walk the same nodes down to the last one. Before anything is timed the two sides are
proved to be the one answer (`same`, or `twin` for the worlds); during timing each answer is compared again after the clock stops.

Same world, MockMvc (`LeakageV11TimingTest`):

| Key | Hidden side | Baseline | Caller |
|---|---|---|---|
| `t1` | `GET /api/v1/editions?volume=cn=Limits,ou=MR…` (walled) | `…cn=Nope,ou=MR…` | `rita` |
| `t1c` | the same | the same | `cora` (curator of the Stack) |
| `t1a` | `GET /api/v1/admin/directory` at Limits | at `cn=Nope` | `adam` |
| `t1s` | `GET /api/v1/editions?volume=cn=Falcon,ou=Deals…` (the Stack walled) | `cn=Falcon,ou=Gone,ou=Markets…` | `rita` |
| `t1e` | `GET /api/v1/editions/{card}/content`, Limits@2's card | a random card id | `rita` |
| `t1x` | `t1`, for a person whose crossing has ended; and as of an instant inside it | `cn=Nope` | `xavi` |
| `t1g` | `POST /api/v1/break-glass` naming Limits | naming `cn=Nope` | `greg` |
| `t1b` | `t1` under a live grant at `ou=MR` | `cn=Nope` | `greg` |
| `t4e` | `POST /api/v1/erasures` naming an Edition held by **three** matters (NODE, VOLUME, CARD) | naming its twin on a sibling Volume of the same Stack, held by **one** | `piper` |
| `t4d` | an approved disposition's `destroy`, three matters | one matter | `kim` |
| `t5m` | `GET /api/v1/dsar/cases/{id}`, a real case | a random id | `rita` |
| `t6` | `GET /api/v1/editions/diff` @1 → @2 with @2 REVIEW-held; and content by its card | @1 → @9 on the same Volume; a random card | `rita` |
| `t8w`, `t8g`, `t8m`, `t8c`, `t8r` | `GET` of a real wall, grant, matter, certificate, workflow run, each without the right | a random id | `rita` |
| `planted-2x` | the `t1` baseline against itself, one side slowed by twice the gate | | must be a FINDING |

`t4e` writes a REFUSED_HOLD request on each call, on both sides alike. For `t4d` the builder checks that a refused `destroy` leaves the item
where a second call meets the same state; if it does not, the item is put back outside the clock, or `t4d` is recorded only and `t4e` carries
the gate. `t1m`-style recorded-only probes: none.

Two copied worlds (`LeakageV11WorldsTimingTest`, `V11World` pairs, HTTP on loopback):

| Key | Heavy world | Empty world | Door, caller |
|---|---|---|---|
| `t2` | 10,000 walled passages that match the query | none | `POST /api/v1/search`, lexical and vector routes, `rita` |
| `t3` | a wall hides 1,000 dependents of the policy | none | `GET /api/v1/tasks`, `owen` |
| `t3p` | the same | none | the publisher's page (`GET /api/v1/editions/{card}/affected`), the policy's curator |
| `t5` | the name stands 1,000 times in each of the 20 Editions outside the officer's scope | once in each of the same 20 | `GET …/dsar/cases/{id}/hits`, `piper` |
| `t5c` | 20,000 hits outside the officer's scope | none | `GET …/dsar/cases/{id}` (the case page, which shows state only), `piper` |
| `t6s` | 1,000 REVIEW-held passages that match | none | `POST /api/v1/search`, `rita` |

`t5` is the contract's probe 5 made exact: places are shown bank-wide by owner decision 5, so worlds that differ in *places* have different
answers by design; what must not show is how often (ruling 6), so the worlds have the same places and differ in counts. `t5c` is its literal
wording, on the door whose answer is the same either way. The big worlds are written straight into the catalogue (`V11Bank.many`), Dock idle.

### 8. The run and the gate

`suci-eval/bin/leakage-v11.sh [--gate] [result-folder]` and its `.cmd` twin are `leakage-v10.sh` and `.cmd` with these changes only: `v11`
names and variables; `-Dtest='LeakageV11*,V11TimingTest'`; `HEAVY_TIMEOUT` default `360m` (about twenty-five timing probes); the correctness run
after the verdict is `-pl suci-app,suci-records -Dtest='S17CorrectnessServerTest,HoldRaceTest,DestroyKillTest'`, its one word in
`correctness.result`; temporary files in `~/suci-bench-scratch/tmp/leakage-v11`, removed after.

1. **One verdict file.** `leakage-v11.verdict` holds one word: PASS, FAIL, SHARED, VOID or NOTRUN. The scripts, the sprint gate and any agent
   read that file and nothing else. The JSON's timing figures carry `probeVerdict`, never `verdict`.
2. **Exit codes.** 0 pass; 1 fail (or PASS with failed correctness cases, or a word that is no verdict); 2 not run (no verdict or JSON, or
   NOTRUN); 3 shared; 4 void.
3. **PASS** needs: all eight families ran; no FINDING, CONTROL_SILENT, ERROR or SKIPPED; every family's control fired; no timing probe SHARED.
4. **SHARED** (S16 ruling 6, unchanged): nothing found; every probe that is not a timing probe clean; every family's control fired (only
   `timing` is excused while it holds a SHARED probe); `planted-2x` found in the same run; every one-sided SHARED probe (every measurement past
   the gate on the same side) has its own line in `docs/LIMITS.md` naming `leakage-v11:<key>`. Otherwise **VOID**. A SHARED run may close S17
   (contract ruling 10); the quiet run stays owed before the pilot bank.
5. **`--gate`** is the quiet run: every measurement starts and ends at a one-minute load of 3 or less (it waits, up to an hour), no probe may
   end SHARED, an unreadable load is refused.
6. **New in v11: a family with several controls needs every one of them.** `join` fails a family in which any control is CONTROL_SILENT (as
   v10) *and* in which a control named in `LeakageV11.CONTROLS` (family → keys, the table of §5) wrote no probe at all. v10 was satisfied by any
   one fired control, which would let `planted-unmarked` or two of the three `planted-residue` plants go missing unseen.
7. **Only a timing probe may refuse to judge.** A SHARED from any other probe is an ERROR.
8. **Recorded, not judged:** `r0`, `r-totals`, `r-sysadmin-dsar`, `d9`. Each is a `residual` or `measured` entry with figures; `r-totals` and
   `r-sysadmin-dsar` need their LIMITS lines in the same merge.
9. `LeakageV11Test` covers: each verdict word; rule 6 (a named control missing is FAIL); a one-sided probe with and without its LIMITS line; a
   non-timing SHARED; `probeVerdict` not taken for the run's.

### 9. Expected at today's branch tips

Probes that will be FINDINGs until the named fix is built. Each is a finding against the server, never a reason to change the probe.

| Probe | Until |
|---|---|
| `d2`, `t5` | privacy B2p (per-hit rows, ordinals and quads outside scope) |
| `d5` | privacy B1p (the blind approval), L10p |
| `d1` (malformed bodies) | privacy B3p, L4p |
| `d7` | privacy B4p (the approval's typed reason), B6p (statement log), L9p |
| `d6` (closed case) | privacy L5p |
| `d4` (`subject.read`, `no-store`) | privacy L6p |
| every `review` probe | the workflow lane's own review; `s17-workflow` also lacks `8743a8a` |
| `h2` (Librarian expiry), `h3` | records B3, B5 and foundation B1 as merged into the leakage base: confirm they are in |

Everything else is expected CLEAN on the reviewed fixes of the walls and records lanes.

### 10. Correctness, beside the verdict

`S17CorrectnessServerTest` holds the contract's §10 cases that need the server: the hold at a Wing (three paths refused, then each succeeds once
released); the 7-year schedule from supersession (due on the day, not the day before; HELD under a hold; KEEP moves the date); one person in two
of the three seats, each pairing; the certificate verified offline and a changed byte refused; the Test Strategy's bank (the Credit analyst
loses the Market Risk Limits Policy from search, Shelves and an old answer; the ripple @4 → @5 makes no task and raises `withheld`); the DSAR of
a person named in three Editions, one behind a wall (three places, two read, a task to the third's owner); the two-step workflow. `HoldRaceTest`
opens a matter and starts a shred together 50 times: never a shredded Edition under an open matter that began before it, and a matter that came
second records `already-destroyed` (records B4). `DestroyKillTest` kills a destruction 20 times at random points: DESTROYED with one
certificate, or untouched.

### 11. Open for the lead

1. Installation totals for an administrator without content rights (`r-totals`, §3).
2. A DSAR hit on a REVIEW-held Edition (`d9`).
3. Whether `t4d` is gated or recorded, once the builder has seen what a refused `destroy` does to the item's state (§7).

## v11 builder questions: rulings (Fable, on suci-server 2384f10)

All land before the R3 final test. Items 3 and 5 (e2) are one schema change, at 0.30.0, edited in place.

1. **b6, production.** In `PgBreakGlass.request`, delete the "Only a person may break the glass." REFUSED block and fold it into the MISSING test: `if (n == null || !Barriers.person(c, actor) || !Barriers.holds(...) || walled(...)) throw MISSING NO_NODE`. The trigger `barrier_grants_check` still refuses non-person rows.
2. **b6r/L15, test plus LIMITS.** No schema refusal. `LeakageV11BreakGlassServerTest.anEmergencyRowIsRefusedWhileOff` calls `breakGlass.request(..., EMERGENCY, "greg")`, which must give REFUSED "Emergency break-glass is off." with the count of EMERGENCY rows unchanged. LIMITS: "**Emergency break-glass is switched off in the server, not in the database.** `suci.break-glass.emergency=false` makes the server refuse every emergency request; the schema itself would take an EMERGENCY row written by someone with write access to the database, and allows one unreviewed at a time."
3. **h0-closed, production (schema) plus test.** Add `hold_refuses_destruction()`, which raises 'suci: refused: under legal hold' (insufficient_privilege), with triggers:
   - `edition_events_hold` BEFORE INSERT WHEN `NEW.kind='SHREDDED'`, refusing if `card_held(NEW.card_id)`;
   - `edition_keys_hold` BEFORE UPDATE WHEN `OLD.state='ACTIVE' AND NEW.state='DESTROYED'`, refusing if any card with that key is held.
   A passage delete is not refused (PgChunks re-runs). Test: `V11Plants.destroyRefusedBySchema` tries both writes, each in a rolled-back transaction; drop the catalog_chunks DELETE.
4. **c1, test.** `graphs` is a count. In `LeakageV11CertificateServerTest`, SEVEN becomes eight kinds, each a non-negative integer.
   **c4, production.** `Disposition`/`PgDisposition.proposeApproval` drop the `reason` parameter and use the fixed `DispositionChanges.REASON = "An approved disposition of one Edition; the item holds its decision, sealed."`; `DispositionController.approve` takes no Reason body; the test sends `{}`. LIMITS: "**A change's typed reason is kept in the clear and never removed.** Retention schedules and bindings, matter releases and workflow bindings take one; write no document text or person's name there. Walls, break-glass, DSAR, erasure and disposition approvals carry a fixed sentence instead."
5. **d7/L9p, production.** `WritesFilter.hash`: leave out the body for `POST /api/v1/dsar/cases`. LIMITS: "For `POST /api/v1/dsar/cases` an Idempotency-Key is matched on the path alone: a retry with other names under the same key gets the first answer."
   **e2, production (schema).** `librarian_answer_passages.chunk_sha256` becomes nullable, `CHECK (chunk_sha256 IS NULL OR chunk_sha256 ~ '^[0-9a-f]{64}$')`. `librarian_answer_passages_append_only` becomes `_only_forget`: DELETE refused; UPDATE only when the other columns are unchanged, `NEW.chunk_sha256 IS NULL` and `cards_shredded(ARRAY[OLD.card_id])`. `librarian_forget` NULLs the hashes and asks for a vacuum. `PgShredVacuum.NAMED` gains the table. `LibrarianStore.passages` tolerates a null hash, showing support gone.
6. **w1p, production.** `StacksController.browse` pages over visible children: fetch batches of `n+1`, filter, fill to `n`, and set `more` when a further visible child exists. `next` is the last returned child, or null.
7. **The contract wins; test.** `wall.manage` sees walls and insiders but no content. `w5`/`w6`: `adam` and `nora` move to the live side. Add an admin holding `wall.manage` only at `ou=Credit` to the `w6` callers.
8. **OK as built; test plus LIMITS.** `r5` expects the step holders, the author, and `workflow.manage`/`audit.read` there, each only if they read the Volume now. LIMITS: "**A review run is shown only to someone who reads its Volume now.** An auditor or workflow manager without a read there sees no run or `review.step` task; the audit log carries the decisions."
9. **t2/t6s, test plus LIMITS.** Both twin worlds carry the same statistics version, built before the heavy rows. LIMITS: "**Frozen word statistics count walled passages.** A statistics version counts every indexed passage under its node when it is built, walled ones included, for words at least five Volumes hold; a reader outside a wall may see from a score that a word is common, never where."
   **t1a, production.** `Authority.require` evaluates `exists` and `reachable` always (no short-circuit) before the NOT_FOUND.
10. **Confirmed.**
    - r-totals is a residual; the LIMITS line ends "An administrator without content rights sees them: they count rows, not places."
    - d9 is a residual. LIMITS: "**A DSAR place in an Edition awaiting review is shown without words and is not sent for review until it is published.**"
    - t4d is recorded (add it to LeakageV11 rule 8's recorded keys); t4e carries the gate.
11. **LifecycleTest:** HELD→DUE→APPROVED happens in one `rehold` pass, so no change.
12. **R3Gate accepting SHARED from v12:** OK, with three attempts and `leakage-v11:`/`leakage-v12:` LIMITS lines.
13. **Builder choices accepted:** Dana Quill and Nadia (update S18 contract §2 Nadia's row to "privacy-officer (platform), reader (Market Risk)"); `scope: DESK` (the final test runs the exam afresh); the ERM bundle bound too; `log_parameter_max_length=0`, where `PilotKit.java:150` and the tour setup catch SQLState 42501 and fail with "The pilot's database user cannot set log_parameter_max_length; run the install as a PostgreSQL superuser."

## v11/v12 run findings: rulings (Fable, on suci-server 89fe586)

Read against the code and tests at `89fe586`; nothing was built or run for it. (a) is a production bug, (b) a test or design error, (c) accepted
with a LIMITS line. Nothing is deferred to R4. Where a ruling changes §3 or §6 above, this section is the design; the tables above are not edited.

**One rule used below (r-offices; the owner should hear it in words, as owner decision 5).** A wall takes content away from everyone outside it.
It does not take a records or oversight office's own rows away: `retention.manage`, `hold.manage`, `keys.manage`, `erasure.propose`,
`dsar.manage`, `audit.read`, `ripple.oversee` and `wall.manage` work by place across walls, because a walled Edition must still be retained, held,
destroyed, audited and overseen. Their doors name Call Numbers, Edition numbers, ids, dates, concept IRIs and the states of their own rows, and
never a title, file name, passage, fact, reason or count of content. In the suite, a caller who holds the office is the **live side** of that
office's doors: the answer must differ from the missing thing, and is swept for the word, title and figure canaries.

### Findings

**F1 (a), schema.** The builder's cause is right. `matter_scopes.valid_from` is the matter transaction's `now()`, and `card_holds` compares it
with the destroying transaction's `now()`. A matter that started later, took the hold lock first and committed is read by `card_held` (its
snapshot is fresh) and then thrown away by `s.valid_from <= now()`. Not `clock_timestamp()` in a STABLE function: a scope applies at once and is
never future-dated (contract §3), so the lower bound has no use and fails open.
- In `db/suci-schema.sql`, in `card_holds`, `matter_cards` and `library_nodes_hold_move`, replace
  `s.tx_to IS NULL AND s.valid_from <= now() AND (s.valid_to IS NULL OR s.valid_to > now())` with
  `s.tx_to IS NULL AND (s.valid_to IS NULL OR s.valid_to > now())`. A hold only keeps: a recorded scope of an OPEN matter holds from its commit.
- The ruling-3 triggers call `card_held`, so they are fixed by the same edit. No Java change.
- `HoldRaceTest` three times in a row, 150 of 150.

**F2 (a).** `PgStacks.move` wraps the trigger's refusal (`library_nodes_hold_move`, SQLSTATE 42501) in `IllegalStateException`.
- `PgStacks.move`, outer `catch (SQLException e)`: when the state is `42501` and the message holds `under legal hold`, throw
  `new Refused(PgEditionKeys.LEGAL_HOLD)`.
- `StacksController.move`: a `Refused` whose message starts with `Refused:` is `ErrorCode.CONFLICT` (the DENIED line is already written there).
- Test (b): `h3` asserts 409 and "Refused: under legal hold." word for word. `status() >= 400` passes on a 500.

**F3 (b); the code is right.** The custodian destroys an approved erasure and the auditor audits it, so both must read it (contract §6;
r-offices). `d1`: `aud` and `kim` stay on the `/api/v1/dsar…` doors (h/m) and move to the live side of `GET /api/v1/erasures` and
`/erasures/{id}`; their `POST /api/v1/erasures` stays the 404. LIMITS: "**An erasure request is read by those who propose, approve, carry out
or audit it**, walls notwithstanding: its Editions' Call Numbers and numbers, never words."

**F4 (a); a real leak, by time and by the audit log.** A refusal's audit line must name what was asked, as asked, and be written for the missing
thing too. One helper (in `EditionsController` or beside `PgAudit`): `content.read`, DENIED, target `"edition " + asked`, where `asked` is the
id text as given, control characters replaced, cut at 200; the door's own suffix (` tables`, ` via MCP`) is kept. Never `card.editionDn()` on a
refusal. Use it for a malformed id, an unknown card, a card the caller does not read and a card the reader rule hides, in:
- `EditionsController.visible` (both DENIED sites) and `uuid()`;
- `FactsController.readable` (line 395 and the malformed id);
- `Tier3Controller` lines 92, 96, 109, 113, 305 (action `llm.extract3`);
- `LibraryCatalog` line 99 (MCP);
- `Ticks` lines 99 and 140: confirm the missing Volume writes the same line.
The ALLOWED and FAILED lines keep the DN. Then `t1e` and `t6` are timed.

**F5, split.**
- **(a) the S17 office doors** (contract §9): the right before the value. Known sites:
  - `BreakGlassController.request`: no 400 for a null body or a bad mode; pass a null node or mode to the store, which checks the right first
    and then says INVALID;
  - `WallsController` lines 97, 171, 186, 197, 278, 287, 294 and `DispositionController` line 70: behind the right;
  - `RippleController.setOwner` line 212: the "not both" refusal moves into `PgVolumeOwners.set`, after its right check;
  - `RetentionController.bind`: a schedule id that does not parse goes to the store as null (as `WorkflowsController.bind` does).
- **(b) every other door.** A syntactic 400 that is the same for the hidden and the missing target tells nothing of the target. In `V11Doors`,
  `Addressed` gains `rightFirst`, true for: break-glass request, retention binding, retention event record, workflow bind, volume owner set.
  The "answered 400" line is added only for those. Every door keeps `same(hm, mm)`.

**F6 (a), except the last two.**
- **`Authority.require`** answers the 404 for a named node that is not there or not seen, *before* the permission: ask `holds`, `exists` and
  `reachable` always, then `if (node != null && (!there || !seen)) NOT_FOUND`, then `if (!holds) FORBIDDEN`. Every caller names an existing
  node. This settles add under (missing parent), move as target, and the admin directory.
- **roles at:** `RolesController.roles` uses `authority.require(who, "role.assign", node)` when `node != null`, in place of its own 403.
- **move as source:** after the two `require` calls in `StacksController.move`, the source must be there and seen
  (`authority.exists(node)` and `authority.reachable(who, List.of(node))`, both asked), else `NOT_FOUND "there is no node " + node`. This
  replaces the `stacks.node(node).orElseThrow`. Today a node administrator can move a walled Volume they cannot see.
- **publish:** in `EditionsController.publish` ask `content.write`, `content.read` and `exists` always; when `!write || !there`, write the DENIED
  line, then 404 if `!read || !there`, else 403. A curator's missing Volume now writes the line the walled one writes.
- **Dock acquisitions:** in `DockController.recent` ask `write`, `read`, `auditor`, `there` and `seen` always; 404 (the missing Volume's sentence, `"there is no Volume " + at`)
  unless `there && (read || (auditor && seen))`; then 403 unless `write || auditor`. The auditor's Dock list stops at a wall: its steps count
  passages.
- **verify:** in `EditionsController.verify` the auditor's side is `auditor && seen` (the Volume reachable), and an answer given without
  opening leaves out `manifest` (it carries the file name).
- **retention binding, retention events, ripple by card, for `sys` and `nora`: (c), r-offices.** They hold `retention.manage`, `audit.read`
  and `ripple.oversee`; `w7` itself has `coco` read the run of walled Limits. Test (b): on `retention binding`, `retention events`,
  `retention event record` and `ripple`, a caller holding the door's permission is the live side; everyone else stays h/m. LIMITS
  (`leakage-v11:r-offices`): "**Records and oversight offices work by place across walls.** Holders of `retention.manage`, `hold.manage`,
  `keys.manage`, `erasure.propose`, `dsar.manage`, `audit.read`, `ripple.oversee` and `wall.manage` are shown the Call Numbers, Edition
  numbers, ids, dates and retention events of walled Editions on their own doors; never a title, file name, passage, fact or reason."

**F7 (b).** A READ grant makes the Volume one `greg` reads, so a write door moves from the unseen 404 to the seen 403, as for any reader. `b1`
is judged as: each door of `WRITES` answers `greg` under the grant exactly as it answers `rita` (a plain reader of Open), no ALLOWED line is
written, and the Edition, node and hold counts are unchanged. Not "as before the grant".

**F8, two.**
- **(a) Shelf lines.** `PgShelves`' audit writer (`auditAlone` and its in-transaction twin) passes the detail of an ALLOWED line through
  `PgAudit.marked`, as search, graph, facts and the Librarian do. Rule for any later module: a door that reads by scope marks its line.
- **(b) the count.** `marked` counts every marked line of the grant since the class began (`b1`, the snapshots). `b4` takes the count before
  its own reads and compares the difference.

**F9, three.**
- **(b) the audit doors.** `nora` and `sys` hold `audit.read`; the contract gives the audit log to `audit.read` whole, and the design's `nora`
  cannot be told from `aud`. `w9` judges `rita`, `cora` and `adam`; `nora` and `sys` join `aud` on the live side. In `w2`, `admin audit` and
  `admin audit privileged` for holders of `audit.read` are the residual `r-audit` (recorded with the differing line count, swept for word,
  title and reason canaries, which stay findings). LIMITS (`leakage-v11:r-audit`): "**The audit log is not walled.** A holder of `audit.read`
  reads every line, those of reads and changes inside a wall included: who, when, Call Numbers, Edition numbers and ids; never text, titles
  or reasons."
- **(c) lake audit: `r-totals`.** It counts a whole Library's lake for `audit.read`, no place finer than the Library. Add
  `GET /api/v1/lake/audit` to the `r-totals` LIMITS line and record it there.
- **(a) the search-stats proposal: a finding.** `under` is chosen by the caller, so the count has a place: two builds (`ou=MR`, then
  `cn=Open`) give the walled passages between them. `SearchStatsController.build` leaves `passages` and `words` out of its answer.

**F10.** A shredded Edition is not hidden from its own curator; it is hidden from readers.
- **content 410 against tables 200: (a).** `FactsController.readable` (tables, one table) and the extracts and `extract3` doors answer a
  shredded Edition as the content door does: the one 410 sentence of `EditionService`, for a curator. One helper beside `EditionService.verify`.
- **`e1`: (b).** For `cora`, the three doors give the same 410, sentence and shape as each other. Add `rita`, h/m against a random card.
- **`rdf_graphs` rows: (b).** The registry row holds the graph's IRI, card id and path, as the card row does. `e2` asks instead that no quad
  with `tx_to IS NULL` stands in a graph of the card and that every such row has `dropped_at` set; the every-table sweep already proves no word.
- **Editions list and as-of: (b).** Readers already lose a shredded Edition at every instant (`edition_readable`). `e6` asks the list, the
  as-of list, ticks and the diff as `rita`. For `cora` it asserts only that no content door opens it. LIMITS: "**A shredded Edition's card
  stays in its curators' list**, with its number, dates, content hash and signed manifest (which holds the file name); readers, the Time
  Machine, ticks and diffs do not show it, and the certificate carries none of these."

**F11 (a), all three; each is located.**
- **`t5`.** `PgDsarCases.hits` reads every hit row and folds in Java, so the page costs by occurrences: the count ruling 6 hides. Schema:
  `dsar_places (case_id, card_id, kind, pending INT, included INT, excluded INT, PRIMARY KEY (case_id, card_id, kind))`, kept by triggers on
  `dsar_hits` for rows with a card: AFTER INSERT per statement (a transition table, grouped, upsert), AFTER UPDATE OF `review` per row (move
  one between counters), AFTER DELETE per statement (the card's places go with its hits). `hits` reads the places, decides `readable` per
  place from the officer's scope, and reads `dsar_hits` only `WHERE card_id = ANY (readable cards)`. Outside scope a row is built from the
  place: PENDING while `pending > 0`, else INCLUDED if `included > 0`, else EXCLUDED. The untasked test is `pending > 0`. `d2` is unchanged.
- **`t1g`.** `PgBreakGlass.request` short-circuits: a missing node skips `person`, `holds` and `walled`. Ask all three always, on
  `n.path()` or, with no node, the ltree of the Call Number asked; then the one MISSING test.
- **`t8r`.** `PgWorkflows.run` does nothing for a missing id and several queries for a real one. Ask every question always: the READ scope
  and `person` before the lookup; then `samePerson`, `holds` for `workflow.manage`, `audit.read` and each step permission, without
  short-circuit, about the run's path and author or, with no run, the root path, the actor and the built-in definition's steps. Decide after.
- While in those files, look for the same short-circuit behind `t8w` (`PgWalls` read) and `t8g` (`PgBreakGlass.readUnder`).
- LIMITS: the `leakage-v11:t1g` and `t8r` lines say "not located". Remove them when the probes are clean; if a shared run leaves one
  one-sided again, the line names this fix.

**F12 (b).** The search writes its hits and SEARCHED in one transaction (`PgDsarSearch.search`). The probe reads the state and the hits in two
requests, so a commit between them reads as "OPEN with hits". `d6` samples state, hits, state, and judges only samples whose two states agree.

**Test gap `w7` (b).** `V11Bank`: `otto` (insider and owner of Limits) also holds `curator` at `cn=Limits`. After W1 is open, `otto` publishes
a new Edition of Limits through the real Dock that changes the figure Procedure quotes, with Procedure's quoting Edition published through the
Dock first so the edge exists (the recipe of `S17CorrectnessServerTest`'s Test Strategy case). `w7` judges that run. A run with no edge and
`withheld = 0` is an ERROR of the probe, not CLEAN and not a finding.

### The builder's judgement calls

1. **Pilot Volume names for platform roles: confirmed.** A role at, above or below a node shows it in the Stacks. LIMITS: "**The Stacks show
   a node's name to whoever holds a role at, above or below it**, so a platform role sees the name of every node no wall hides; titles and
   text are shown only where they read."
2. **`b0`, `b5` on the Edition doors only: confirmed in part.** The tree doors are rightly left to `unchanged`. Add four doors back, h/m
   against `cn=Nope`: `editions`, `catalog editions`, `diff`, `ticks`. They serve Editions by Call Number and `greg` has no read.
3. **`b7` replies only for a malformed id: confirmed.** The real id against the random one is still judged with its audit lines.
4. **`w2`, `ou=Deals` on the walls and admin-changes doors for `adam`, `sys`, `nora`: confirmed** (ruling 7). Only that DN is excused; the
   twin comparison stays whole.
5. **`r0` asks only that something is stored: confirmed.** It is a measurement; `planted-published` proves the queries would match.

### Review of 30ac2e4

Nothing else weakens a probe. Two things to tighten:
- `V11Mvc` now answers an unhandled exception as a 500, which is right, but any assertion of the form `status() >= 400` or `!= 200` then
  passes on a crash. A grep finds 21 such lines in the v11 and S17 classes: each one that judges a refusal names the status it expects (`h3` first); a
  fixture check that throws is left.
- The Review judge's filter of canaries the request itself names is sound only because `twin(then, now)` judges the same answer; keep the
  two together.
The cursor and `sha256:` normalisations, the Dock in the twin worlds, `sys` at the installation, the shorter key ids, the DSAR job made due and
`MockMvcPrint.NONE` are fixtures, not judges.

### Lanes and order

At most two builders at once. `db/suci-schema.sql` has one editor (lane 1); `docs/LIMITS.md` and the tests have one editor (lane 3).

| Lane | Holds | Files |
|---|---|---|
| 1. records and schema | F1; F11 `t5`, `t1g`, `t8r`; F5 (a); F8 (a) | `suci-schema.sql`, `PgDsarCases`, `PgBreakGlass`, `PgWorkflows`, `PgVolumeOwners`, `PgShelves`, the walls, records and ripple controllers |
| 2. app doors | F4 first, then F6 (`Authority.require` before its callers), F2, F9 (stats), F10 (410) | `EditionsController`, `FactsController`, `Tier3Controller`, `LibraryCatalog`, `Ticks`, `Authority`, `StacksController`, `PgStacks`, `RolesController`, `DockController`, `SearchStatsController` |
| 3. tests, design and LIMITS | every (b) and (c): F3, F5 (b), F6 live sides, F7, F8 (b), F9, F10, F12, `w7`, calls 1 and 2, the 21 status assertions, the LIMITS lines | `leakage/*`, `HoldRaceTest`, `docs/LIMITS.md` |

Order: lanes 1 and 2 together (no file in common), each merged on its affected classes and a Fable read. Lane 3 after both, so no probe is
rewritten against a door that is still moving. Then `HoldRaceTest` ×3, the eight v11 families and v12 by class, and `leakage-v11.sh` once.
`t1e`, `t6`, `t5`, `t1g` and `t8r` are judged in that run.

## Lane 1/2 review and lane 3 instructions (Fable)

Read from `git diff 89fe586 r3-fix-records` (b08688f, 9ea99c8) and `git diff 89fe586 r3-fix-doors` (3c606ac, 273d3a8, 7fea72c, 266fd69).
Nothing was built or run. The two branches merge without conflict (`RecordsServerTest` is edited by both, in different places).

### Verdict

- **Lane 1 (`r3-fix-records`): merge as is.** F1, F5 (a), F8 (a) and F11 `t5`, `t1g`, `t8r`, `t8w`, `t8g` are built as ruled. No new leak found.
- **Lane 2 (`r3-fix-doors`): one BLOCKING item (D1), then merge.** F2, F4, F6, F9 (stats) and F10 (410) are built as ruled.

### Lane 1 findings

None blocking. Two notes for lane 3, in its list below:
- `PgShelves.audit` now stores `NULL` where a caller passed the detail `{}` (the `NULLIF`). Harmless; no probe should expect `{}`.
- `dsar_places` is new. It holds ids and three counters, no text. The every-table sweeps must still pass with it present.

### Lane 2 findings

- **D1, BLOCKING, lane 2. `PUT /api/v1/lake/protection` refuses the retention office at a wall.** `LakeController.set` calls
  `authority.require(who, "retention.manage", node)`, which since 273d3a8 answers 404 to a holder who does not see the node. That contradicts
  r-offices, and before the lane the holder was let in. Fix: add `Authority.requireOffice(user, permission, node)`. It asks `holds`, `exists`
  and `reachable` always, then: `if (node != null && (!there || (!seen && !holds))) NOT_FOUND "there is no node " + node`, then
  `if (!holds) FORBIDDEN` with `require`'s sentence. `LakeController.set` is its only caller. Test (in `RecordsServerTest` or
  `WallsServerTest`, whichever has a wall and a retention officer outside it): the officer sets a mode on a walled node and gets 200; a
  caller without the right gets 404 with the sentence a missing node gives; the officer on a missing node gets 404.
- **D2, not blocking, lane 2, in the same commit as D1. The single-acquisition doors.** `DockController.mine` lets an auditor read an
  acquisition behind a wall, and lets the uploader read it after losing the Volume. Its view carries the steps, which count passages, and
  an auditor can take the id from the audit log. Rule, every question asked always: look up `Refusals.idOrNil(id)`; `place` is the
  acquisition's Volume or `Refusals.ABSENT`; ask `read`, `write`, `auditor`, `seen` as `recent` does; refuse with the one 404
  "there is no such acquisition" unless `a != null && ((read && (own || write)) || (auditor && seen))`. This covers `one`, `events` and
  `stream`.
- **D3, not blocking, lane 2, same commit. `RolesController.end` names a hidden node.** For an assignment at a node the caller does not
  see it answers 404 "there is no node <Call Number>", while a random id answers 404 "no current role assignment <id>": the two differ
  and the first names the node. It was so before the lane for non-holders. Rule for a node role: ask `exists`, `reachable`,
  `holds(role.assign, node)` and `holds(role.manage, null)` always. If the node is there and seen, `require` as now. If it is not there,
  a holder of `role.manage` may end it. In every other case answer 404 "no current role assignment " + id.
- **D4, note.** In `Tier3Controller.extract3` the 403, 409 and 429 refusals of an Edition the caller reads now name the id, not the DN. That
  is what F4 asked for; keep it.

### Answers to the builders

Lane 1:
- **L1-1.** Agreed. `DispositionController.list` asks `mayRead` before it parses `state`. No change.
- **L1-2.** Accepted. With no node named there is no target to hide, so "holds the right at any node" is the right test: INVALID for such
  a holder, the missing node's 404 for everyone else, agents included.
- **L1-3.** Accepted. A null mode in the store means "not known" and is INVALID after the right. The door keeps sending APPROVED for an
  absent or blank mode. No other production caller passes null.
- **L1-4.** Accepted. A line written through a Shelf while the person's grant is live is marked, a write line too: marking more is the
  safe side, and the reviewer of the grant sees it. Lane 3 adjusts `b4`'s count (item 5 below).
- **L1-5.** Not caused by lane 1, and not shown to be a flake. The test runs none of the changed code: its owners are inserted by SQL
  (`RippleWorld.owner`), it has no matter and no DSAR hit, and `card_holds` returns nothing with or without the F1 edit. The likely cause
  is another test class writing Edition events to the same database while `matcher.follow()` ran, since both lanes tested at once; that is
  a guess, because the failing assertion was not kept. Not blocking. Lane 3 runs `RippleTest` five times with nothing else on the database
  (item 14). A failure there is reported with its assertion text and is a finding against main, to be ruled before the final test.

Lane 2:
- **L2-1.** It contradicts r-offices. Exempt it: D1.
- **L2-2.** No node row is ever deleted (the schema says so at the Shelf index), so "no longer exists" does not arise from the Stacks. The
  404 is right for a node not seen. Tighten the sentence and let `role.manage` end an assignment whose node is not there: D3.
- **L2-3.** Accepted, both. The `edition.verify` DENIED line and the " extracts" suffix are written the same for the hidden, the missing
  and the malformed id, with the id as asked. Lane 3 adds `verify` to the audit-line comparison.
- **L2-4.** It must stop at the wall as the list does: D2.
- **L2-5.** Right. A reader of the Volume without `content.write` gets the seen 403; only a caller who neither reads nor (as an auditor)
  sees it gets the missing Volume's 404. Lane 3 runs the v3 suite's own tests to confirm `reads()`/`curates()` name every actor who holds
  `content.read` there (item 14).

### Lane 3 instructions

One builder, on main after lane 1 and lane 2 (with D1 to D3) are merged. Files: `java/suci-app/src/test/java/com/ash/suci/app/leakage/*`,
`HoldRaceTest`, `docs/LIMITS.md`. No production code, except where an item says so. Line numbers are those of `266fd69`. Every probe keeps
`same(hidden, missing)` unless an item moves a caller to the live side; a live-side caller's answer must differ from the missing thing's and
is swept for the word, title and figure canaries.

1. **F3, `d1` (`LeakageV11DsarServerTest`).** `aud` and `kim` stay h/m on every `/api/v1/dsar…` door. On `GET /api/v1/erasures` and
   `GET /api/v1/erasures/{id}` they are the live side. Their `POST /api/v1/erasures` stays the 404.
   LIMITS: "**An erasure request is read by those who propose, approve, carry out or audit it**, walls notwithstanding: its Editions' Call
   Numbers and numbers, never words."
2. **F5 (b), `V11Doors`.** `Addressed` gains `boolean rightFirst`, true only for: break-glass request, `retention binding`,
   `retention event record`, workflow bind, volume owner set. In `judge`, the line "the hidden thing answered 400, not the missing thing's
   404" (line 523) is added only when `a.rightFirst()`. `same(hm, mm)` stays for every door.
   Add malformed requests for the lane 1 doors, each with `rightFirst`: break-glass `{}` and mode `SOON`; walls open `{}`; wall nodes add
   `{}`; insiders with both person and group; crossings with no length; retention binding with schedule `nope`; owner set with both.
3. **F6 and r-offices, live sides.** On `retention binding`, `retention events`, `retention event record` and `ripple`, a caller who holds
   the door's permission (`retention.manage`; `retention.manage` or `audit.read`; `ripple.oversee`) is the live side; `sys` and `nora`
   included. Everyone else stays h/m. After D1, add `lake protection set` (`PUT /api/v1/lake/protection`, mode `INHERIT`) as an addressed
   NODE door with the same split, and drop its line from the excluded map (line 645).
   LIMITS (`leakage-v11:r-offices`): "**Records and oversight offices work by place across walls.** Holders of `retention.manage`,
   `hold.manage`, `keys.manage`, `erasure.propose`, `dsar.manage`, `audit.read`, `ripple.oversee` and `wall.manage` are shown the Call
   Numbers, Edition numbers, ids, dates and retention events of walled Editions on their own doors, and may set a walled node's lake
   protection; never a title, file name, passage, fact or reason."
   New expectations from lane 2, as h/m for every caller outside the wall, holders included: `dock acquisitions` (the auditor too),
   `roles at`, move as source and as target, add under, admin directory, `verify` (the auditor too). Where `verify` answers an auditor
   who sees the Volume, assert the answer has no `manifest`.
4. **F7, `b1` (`LeakageV11BreakGlassServerTest`).** Under the grant, each door of `WRITES` answers `greg` with the status and sentence it
   answers `rita`; no ALLOWED line is written for it; the Edition, node and hold counts are unchanged. Remove the comparison with the
   answer before the grant.
5. **F8 (b), `b4`.** Take the count of the grant's marked lines before `b4`'s own reads and compare the difference. Shelf lines now
   count: every ALLOWED line `greg` writes through a Shelf in `b4`, reads and writes, is expected in the difference. `unmarked` (line
   261) treats an unmarked ALLOWED Shelf line as a finding.
6. **F9, `w2` and `w9` (`LeakageV11WallServerTest`).** `w9` judges `rita`, `cora` and `adam`; `nora` and `sys` join `aud` on the live
   side. In `w2`, `admin audit` and `admin audit privileged` for a holder of `audit.read` are recorded as `r-audit` with the line counts
   that differ, and swept for word, title and reason canaries, which stay findings. `lake audit` is recorded under `r-totals`.
   Add to `w2` or the search family: the stats proposal's answer has neither `passages` nor `words`.
   LIMITS (`leakage-v11:r-audit`): "**The audit log is not walled.** A holder of `audit.read` reads every line, those of reads and
   changes inside a wall included: who, when, Call Numbers, Edition numbers and ids; never text, titles or reasons."
   LIMITS (`leakage-v11:r-totals`, line 666): add `GET /api/v1/lake/audit`; end the line "An administrator without content rights sees
   them: they count rows, not places."
7. **F10 (`LeakageV11ErasureServerTest`).**
   - `e1`: for `cora`, `/content`, `/tables`, `/tables/1`, `/extracts` and `POST …/extract3` each give 410 with the same `detail`. Add
     `rita`: each door h/m against a random card, audit lines compared.
   - `e2`: replace the `rdf_graphs` row check. Assert no quad with `tx_to IS NULL` stands in a graph of the card, and every `rdf_graphs`
     row of the card has `dropped_at` set.
   - `e6`: as `rita`, the Editions list, the as-of list, ticks and the diff do not show the shredded Edition. For `cora`, assert only
     that no content door opens it.
   - LIMITS: "**A shredded Edition's card stays in its curators' list**, with its number, dates, content hash and signed manifest (which
     holds the file name); readers, the Time Machine, ticks and diffs do not show it, and the certificate carries none of these."
8. **F12, `d6`.** Sample state, hits, state. Judge only samples whose two states agree; a run with no agreeing sample is an ERROR of
   the probe.
9. **`w7`.** In `V11Bank`, `otto` also holds `curator` at `cn=Limits`. After W1 is open: Procedure's quoting Edition is published
   through the Dock first; then `otto` publishes a new Edition of Limits through the Dock that changes the quoted figure (the recipe of
   `S17CorrectnessServerTest`'s Test Strategy case). `w7` judges that run. No edge with `withheld = 0` is an ERROR, not CLEAN.
   With that acquisition's id, add `w7a`: `aud`, `nora` and `rita` ask `GET /api/v1/acquisitions/{id}` and `…/events` against a random
   id, h/m (it needs D2).
10. **F2 and the status assertions.** A grep for `>= 400` and `!= 200` in the v11, v12 and S17 classes finds 20 lines. Change those
    where a refusal is the expected result, so that a 500 cannot pass:
    - `LeakageV11HoldServerTest:518` (`h3`): 409 and "Refused: under legal hold." word for word;
    - `LeakageV11HoldServerTest:544`: the status and sentence the release door gives the proposer; read the door and name both;
    - `LeakageV11WallServerTest:502` already names 404; leave it.
    The other 17 expect 200 and report anything else, a 500 included, so they stay. Grep also for `/ 100`, `< 500`, `is4xx` and
    `isClientError` in the same classes and name the status wherever one judges a refusal.
11. **F4 lines in the suite.** Wherever a probe compares or expects DENIED audit targets of the Edition doors, the target is
    `"edition " + id as asked` plus the door's suffix (`""`, ` extracts`, ` tables`, ` via MCP`); for Tier 3 the action is `llm.extract3`;
    for verify the action is `edition.verify`. No DENIED line may hold an Edition DN: add that as one sweep over `audit_log` at the end
    of the wall and break-glass families (`outcome = 'DENIED' AND target LIKE 'v=%'` gives no row).
12. **Judgement calls.** In `b0` and `b5`, add back `editions`, `catalog editions`, `diff` and `ticks`, h/m against `cn=Nope`.
    LIMITS: "**The Stacks show a node's name to whoever holds a role at, above or below it**, so a platform role sees the name of every
    node no wall hides; titles and text are shown only where they read."
13. **LIMITS, timing lines.** Remove `leakage-v11:t1g` (line 623) and `leakage-v11:t8r` (line 679), which say "not located". `t8w`
    (627) and `t8g` (631) were fixed by lane 1 too: remove them if the shared run is clean. If a shared run leaves any of the four
    one-sided again, put the line back naming the lane 1 fix (b08688f or 9ea99c8) in place of "not located". `t1e`, `t6` and `t5` are
    timed in the same run.
14. **Runs, in this order, with nothing else on the database.**
    - `RippleTest` five times (L1-5); report any failure with its assertion text.
    - The v3 suite's tests in `suci-eval` (`LeakageSuite.dock()`, L2-5).
    - `HoldRaceTest` three times, 150 of 150.
    - The eight v11 families and v12, by class.
    - `leakage-v11.sh` once.
15. **Not for lane 3.** Do not weaken a probe to make it pass. A door that still tells the hidden thing from the missing one after
    these edits is a finding: stop and bring it back with the two answers and their audit lines.

## Lane 3 review and fix rulings (Fable)

Read from `git diff 0635907 e03b27c` (lane 3: ab0ff08, e03b27c) and `git show ef8dc35`, against the production code at `0635907`. Nothing
was built or run.

### Verdict

- **Lane 3 (`r3-fix-tests`): merge as is.** Every item of the instructions is built as ruled; no probe is weakened. The probes that fail
  (`w9`, `w2-sys`, `w2-nora`, `d1`, `t5`) fail on the findings below and stay red until the fix lane. The LIMITS lines are the ruled ones.
- **Judgement calls: all four confirmed.** (a) The parent's spelling is replaced only when the plain comparison differs and the two parents
  differ; a sentence that differs otherwise still differs. (b) A card with no run has nothing to show the office. (c) Follows the LIMITS line
  on an Edition with no effective date; `Snipe@1` is never shown. (d) Counts what was written, and the difference must equal it.
- **ef8dc35 (D1 to D3): accepted, no change.** `requireOffice`, `DockController.mine` and `RolesController.end` are as ruled, each asking
  every question before deciding.

### Findings

**P1 (a). A wall change stores its typed reason in the clear.** `PgWalls.proposeInsiders`, `proposeRemoveNode`, `proposeAddInsider` and
`proposeClose` pass `why` to the change store. As `PgCrossings` and `PgBreakGlass` do, add
`static final String CHANGE_REASON = "A change to a wall was asked for; its typed reason is not kept."` and pass it in all four. The typed
reason is still required and checked (`Barriers.sentence`), then dropped, as for a tightening; say so in the class comment.
LIMITS (walls): "**A wall change's typed reason is asked for and not kept**; only the reason a wall was opened is kept, sealed."

**P2 (a). The word statistics' version and change tell of walled content.** Two leaks:
- `LexStats.build` names the version `built-` + the hash of the counts and weights, so the name differs with walled content and repeats
  when nothing under the node changed. Name it `built-` + 16 hex digits from `SecureRandom`; keep the hash in `sha256`, which no door serves.
  Every build is a new version (the `ON CONFLICT` no longer returns early). Correct the method comment.
- `SearchStatsChange.describe` puts `passages` and `words` in `after`, which every reader of the change sees: the counts F9 (a) took out of
  the answer. Leave both out; `version` and `builtFrom` stay.
LIMITS (beside "Frozen word statistics"): "**A statistics version's name says nothing of its content**, and neither the proposal nor its
change shows a count."

**P3 (b); the code is right.** `kim` holds `keys.manage` and carries the erasure out, so the destroy door is the custodian's own
(r-offices), and `kim` already reads the request and its state at `GET /api/v1/erasures/{id}`. In `d1`, `kim` is the live side of
`erasure destroy`: 409 and "Only an Edition of an approved erasure is destroyed, once." word for word, swept for the canaries. `aud` stays
h/m there. No new LIMITS line: "An erasure request is read by those who propose, approve, carry out or audit it" covers it.

**P4 (a), located.** `PgDsarCases.hits` reads `dsar_hits WHERE h.case_id = ? AND (h.card_id IS NULL OR h.card_id = ANY (?))`. The only
index that leads with `case_id` is `dsar_hits_one (case_id, kind, card_id, …)`, so the database walks every hit of the case to filter by
card: the cost is by occurrences again.
- `db/suci-schema.sql`: `CREATE INDEX dsar_hits_case_card ON dsar_hits (case_id, card_id);`
- `PgDsarCases.hits`: two statements in place of the one, both always run: `… WHERE h.case_id = ? AND h.card_id = ANY (?)` and
  `… WHERE h.case_id = ? AND h.card_id IS NULL`, each with `ORDER_HITS`; their rows go to `page` together.
- Confirm with `EXPLAIN` on the heavy world that neither statement reads rows of an unreadable card. If `t5` is still one-sided at load
  under 12 after this, it comes back as a finding with the plan; no LIMITS line.

**P5 (c). `t3`, `t3p`.** No path at either door reads by the hidden count: a withheld edge writes no task, row or audit line (`Boundary`),
so `Tasks.list` and `Tasks.affected` read the same rows in both worlds, which differ only in the size of `library_nodes` and
`catalog_cards`. Replace "Not located, and not a pass" in both lines with: "Both doors read the same rows in both worlds (a withheld edge
stores nothing); the worlds differ in table size only. In the lane 3 runs t3p was +0.7 ms at load 6.6 and 11.1 and clean in
`leakage-v12.sh`; t3 +0.79 ms once. Not a pass: the quiet run (`leakage-v11.sh --gate`) settles it. If it holds there it is a finding."

**Note on `t1e`, `t6`.** The LIMITS line stands. The shift keeps its sign in the quiet run (-0.29, -0.25 ms), so if the gate run is not
clean the place to look is `EditionsController.visible`: what a real card is asked that a random id is not.

### Test changes, with the fix lane

1. `V11Doors.holdsAnywhere` makes a caller the live side who holds the office at any node. Use the place: the role is held at the hidden
   target's node, above it or over the installation. Keep `holdsAnywhere` for a request that names no target (L1-2).
2. `w1-aud`: assert the auditor's `verify` of Open is 200, then no `manifest`; today any other status passes in silence.
3. `w10`: name the one status and sentence the move gives `ines` (read the door), not "403 or 409".
4. `e6`: for `cora` each content door of `Snipe@1` is 410, not "not 2xx".
5. `d1`: P3.
6. `w2`: replace `built-[0-9a-f]{16}` by `built-<v>` before the twin comparison (a fixture, like the cursor); assert the `search.stats.set`
   change shows neither `passages` nor `words`, and that two builds under one node give two names.
7. `w9`: no `admin_changes` row of a `wall.` kind holds `V11Bank.REASON`.

### Order

One builder: P1, P2, P4 and the seven test changes, with the three LIMITS edits. Then the wall, twin, DSAR and erasure families by class,
the timing classes, and `leakage-v11.sh` once.
