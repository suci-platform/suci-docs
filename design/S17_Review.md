# S17 review

## s17-foundation review

Commit `7be78a9` on `s17-foundation`, read against §0 of `S17_Contract.md` and its rulings. Read only: nothing was compiled or run, so every
"will fail" below is from reading. Paths are under `suci-server/`; `schema` is `db/suci-schema.sql` at the commit.

**Verdict: not ready for the lanes. Five BLOCKING findings, all small and all in files only the foundation edits.**

### Answers to the points asked

| Point | Answer |
|---|---|
| `walls` + bitemporal `wall_states` instead of one table | **Accepted.** A fixed identity row is what the foreign keys need; the state history loses nothing. See B3 for the indexes. |
| Does a wall override curators and admins? | **In `walled_paths` and `CardScope.walledOff`, yes**: neither asks a role, and a system-admin's Library-wide ALLOW is carved like any other. **In the server, not yet**: `Authority.holds`/`require` decide through `permissionsAt`, which never passes through `scope()` (L1). |
| Does break-glass never cross a wall? | **Only by order.** `break_glass_paths` returns grants inside walls too; it is safe only if the lane adds them before `walledOff`. Nothing in the schema enforces it (L1). |
| `card_held` in the destroying transaction | **Sound for matters**: key row `FOR UPDATE`, then the shared hold lock, fresh snapshot, lock kept to commit. **Not sound for custodian scopes** (B1). |
| `three_people` | **Sound as a comparison** (agent and sponsor are one). The seats it compares are whatever the lane writes: nothing ties `approved_by` to the change's `decided_by` (L3). |
| Can `certificate_body_ok` still allow a title or content hash? | **Yes** (B4). It checks key names only. |
| `records_forget` | **Correct**, and called after the key is destroyed, as its triggers need. Two free-text `failure` columns are not emptied (L10). |
| Eight permissions and `privacy-officer` | **Match §0.** `privacy-officer` reads no content. system-admin gets all eight by the owner's rule (L14). |
| Ripple `ON CONFLICT` | **Safe.** `RippleMatcher.java:599` repeats the index predicate of `schema:2655` word for word as a literal, it is the only site, and every ripple row still falls under the index. |
| Note: walls lane wires `scope` and bounds the cache by `liveUntil` | **Right but incomplete** (L1, L2). |
| Note: custodian hold takes no lock on `volume_owners` / `acquisitions` | **Fix `volume_owners` now; `acquisitions` needs nothing** (B1). |
| Note: WalledPathsTest assumes system-admin has a Library-wide READ scope | **True.** `PgAccessControl.bearing` (`:352`) gives a role at a Library, or over the installation, an ALLOW line at each Library. |
| Owner defaults | **As built.** `suci.break-glass.emergency` is false; `dsar_hits` holds references only. The schema itself accepts EMERGENCY rows whatever the setting (L15). |

### BLOCKING

- **B1. `schema:3172-3174` (`card_holds`, CUSTODIAN).** Ownership is read as of now, so a curator who renames a Volume's owner
  (`volume.owner.set`, at once, one person) lifts a custodian hold without `matter.release`. And naming a held custodian as owner takes no
  hold lock, so a destruction already past `card_held` can still destroy an Edition that became held before it committed.
  *Fix:* match any `volume_owners` row of the custodian with `tx_to IS NULL OR tx_to > s.tx_from` (owned at any time since the scope was
  added), and add a `BEFORE INSERT` trigger on `volume_owners` that takes `pg_advisory_xact_lock(hashtextextended('suci-legal-holds', 0))`.
  `acquisitions` needs no lock: an Edition cannot be destroyed before its own acquisition row exists (confirm `acquired_by` is never updated).
- **B2. `schema:2973-2979` (`barrier_grants_check`).** The change is checked for kind and subject, not state. A PROPOSED change opens a
  crossing or an APPROVED break-glass, and with `decided_by` null the "never the person, never the approver" checks are skipped.
  `WalledPathsTest.java:101` and `:126` do exactly this and pass.
  *Fix:* require `c.state IN ('APPROVED','APPLIED') AND c.decided_by IS NOT NULL`; add a unique index on `change_id` in both tables so one
  approval opens one grant; give `RecordsWorld` an approved-change helper.
- **B3. `schema:2859`, `:2879` (and the comments at `:2830`, `:2847`).** The comments say a removal writes a successor row carrying the
  approved `wall.node.remove` change. That successor has `tx_to IS NULL`, so `wall_nodes_current` then refuses adding the node back, which
  is a tightening. Without a successor the removal's change is recorded nowhere, because a closed row cannot change.
  *Fix:* make `wall_nodes_current` and `wall_insiders_current` `WHERE tx_to IS NULL AND valid_to IS NULL`; say at `:2830` that
  `wall_states` is closed in transaction time only (the CLOSED row carries the change), as the test already does.
- **B4. `schema:3262-3275` (`certificate_body_ok`).** Only key names are checked. These all pass: `{"v":1,"limits":"<64 hex>"}`,
  `{"v":1,"callNumber":"<a title>"}`, `{"v":1,"schedule":{"name":"<a title>"}}`. The check also runs on `body::jsonb` while the signed
  body is TEXT, so a duplicate key hides a value from it.
  *Fix:* a closed key set for each nested object (`schedule`: code, version, citation; `erasure`: requestId, basis); a type for each value;
  refuse any string holding `[0-9A-Fa-f]{32,}` or `[A-Za-z0-9+/_-]{43,}`; cap `limits` at 300 characters; refuse duplicate keys (compare
  `json_each` and `jsonb_each` counts). Note for the records lane: `:3269` refuses any `removed` kind whose name contains passage, text,
  content, hash, sha or body, so the kinds must be named like `chunks`, `facts`.
- **B5. `RecordsSchemaTest.java:73`.** Asserts the `agent` role holds only `content.read`. It also holds `shelf.create` (`schema:276`) and
  `edition.compare` (`schema:292`), so the test will fail.
  *Fix:* assert instead that `agent` holds none of the S17 permissions.

### LATER (each names the lane that owns it)

- **L1. Walls lane, gate item: `PgAccessControl.java:449` (`permissionsAt`), `:304-333` (`scope`, `derive`, `fold`).** A wall applied only
  in `scope()` leaves every door that calls `Authority.holds`/`require` open to curators and admins. *Fix:* apply walls in `fold` (so
  `scope` and `derive` agree) and in `permissionsAt` (no CONTENT permission at a walled node); add break-glass to READ lines only, before
  `walledOff`; bound the `NowAccess` caches by `liveUntil`; leakage v11 must include a `holds` door, and `candidates`/`derive` must not
  name insiders.
- **L2. Walls lane: `walls/WallScope.java`, `AsOfScope.java:94`.** Ask the two functions at (k, k) and at (now, now), never at
  (then, now): with transaction-time closes, (then, known = now) forgets a wall that has since closed. *Fix:* say so in the `WallScope`
  javadoc and pin it with a test.
- **L3. Foundation fix pass, cheap: `schema:2875`, `:2840`, `:3078`, `:3327`, `:3495`, `:3403`.** `wall_insiders.change_id` is nullable, so
  an insider can be added with no change at all; and no trigger checks its change's kind, state or approver
  (`RecordsWorld.java:89` releases a matter on a PROPOSED change). *Fix:* one function `change_is(change_id, kind)` (approved, of that
  kind) used by each trigger; `approved_by` must equal the change's `decided_by`; an open `wall_insiders` row needs a change.
- **L4. Walls lane: `walls/Walls.java:17` (`proposeOpen`).** Opening a wall waits for a second person, against ruling 8. *Ruling:* the wall
  and its nodes open at once with no insiders; the `wall.open` change names the first insiders.
- **L5. Records lane: `schema:3384`, `:3556`, `:3276-3287`.** An item or erased Edition can be marked DESTROYED, with a certificate, while
  its Edition is intact (`LegalHoldTest.java:104` does). The certificate's card is not compared with the row's. *Fix:* DESTROYED and a
  certificate insert both require `cards_shredded(card)`; check the certificate's `card_id`.
- **L6. Records lane: `schema:3171`.** A NODE scope follows the live path, so moving a Volume out of a held node lifts the hold with
  `directory.manage` alone. *Fix:* refuse a move out of a held subtree.
- **L7. Records lane: `schema:3172`.** `acquired_by = principal` misses what the custodian's agent acquired. *Fix:* compare through
  `people_behind`. Volumes owned by a group the custodian is in are not held: state it in LIMITS.
- **L8. Records lane: `schema:3105-3120`.** Narrowing a scope "goes with an approved change" (`:3102`), but the table has no column for
  it. *Fix:* a successor row with a `change_id`, as B3.
- **L9. Foundation fix pass: `schema:3515`, `:3424`, `:3653`.** These triggers fire on UPDATE and DELETE only, so a row can be inserted
  already APPROVED, OPEN or finished. *Fix:* add INSERT, starting state only.
- **L10. Foundation fix pass: `schema:3446-3453`, `:3320`, `:3526`.** A NULL passes the `dsar_hits_ref` CHECK (a MENTION with no tier, a
  TRIPLE with no quad). The two `failure` columns are free text in the clear and survive a shred. *Fix:* `COALESCE(..., FALSE)` round the
  CASE; make `failure` a code, or empty it in `records_forget`.
- **L11. First lane that writes a task: `suci-ripple/.../Tasks.java:204-206`.** The ripple reader selects every task with a node and
  parses its kind; an S17 kind will throw. *Fix:* `AND t.kind LIKE 'ripple.%'`. Also `schema:2652` demands a sealed note whenever a person
  closes a task, a `hold.notice` acknowledgement included: decide whether that is wanted.
- **L12. Records lane: `PgEditionKeys.java:226-228`.** The shared hold lock is kept for the whole shred, graph retries included, so
  opening a matter can wait behind it. *Fix:* a `lock_timeout` and one sentence at the door; a line in LIMITS.
- **L13. Records lane: `PgEditionKeys.java:196` (`destroy`).** A bare `key.shred` is still a two-person destruction with no certificate,
  which goes round ruling 5. *Fix:* a `key.shred` of a published Edition must carry an approved item or erasure request.
- **L14. LIMITS: `schema:319`.** system-admin holds `dsar.manage` and `content.read` together, so a system-admin running a DSAR reads the
  words wherever no wall stops them. It is the owner's standing rule; state it.
- **L15. Walls lane: `schema:2980`.** The schema accepts an EMERGENCY grant whatever the setting. *Fix:* a lane test that it is refused
  while `suci.break-glass.emergency` is false.
- **L16. After R3: `schema:3051`.** `wall_inside` runs once per wall node, not once per wall. Deferred with the benches.

### Compile and SQL

No certain compile or SQL error found by reading. Checked: parameter and keyword names (`at`, `trigger`, `action`), `ltree` under
`search_path = suci`, helper functions defined before use, the seeded workflow's permissions exist, `env::getProperty` resolves,
`suci-app` already depends on `suci-records`, the epoch trigger list. Not checked: `RecordsWorld.card` and the `hold_shelf` insert in
`RecordsSchemaTest` against every NOT NULL column and trigger of those older tables.

## s17-walls review

Commit `ae558c1` on `s17-walls`, read against §1, §2 and §9 of `S17_Contract.md` and L1, L2, L4, L15 above. Read only: nothing was compiled
or run. Paths are under `suci-server/java/`; line numbers are the commit's.

**Verdict: the scope rule is right; the lane is not ready to merge. Six BLOCKING findings, all doors or permissions the scope rule does not
reach. None needs a schema change.**

### Answers to the points asked

| Point | Answer |
|---|---|
| Wall applied last in `scope`, `derive`, `permissionsAt` | **Yes for the Library Card.** `PgAccessControl.card` (`:333`) folds, then `walledOff`; `scope` and `derive` both go through it. **Not enough in `permissionsAt`** (`:582`): only the three content permissions go (B1). |
| Break-glass never crosses a wall | **Holds, by order, in both places.** READ lines are added in `bearing` before `card` walls them; in `permissionsAt` the grant is added at `:577`, DENY at `:579`, the wall at `:582`. READ only, a DENY still wins, an agent has no row. An agent does read under its sponsor's grant, unmarked (B5). |
| Same 404 as a missing node on every door | **No.** Three content doors answer 403 for a walled Volume and 404 or 200 for a missing one (B2); the break-glass request door accepts a walled node and refuses a missing one (B3); doors gated on a non-content permission still open (B1, B4). |
| `PgStacks` / `PgOntologies` REACH | **Correct.** Ten parameters at `PgStacks:100`, four per principal at `:146-149`, `:166` and `PgOntologies:316`; the wall clause takes the principal, not the identities, so an agent gets the intersection rule from `wall_inside`. Cost (the function runs once per child row) is deferred with L16. |
| `NowAccess` and `AsOfAccess` bounded by `WallTimes` | **Correct.** The fragment takes no parameters, so both statements keep their bindings. Every wall row's bounds and the principal's own crossings and grants are in; the wall tables bump `acl` and `library-card-scope`, which every `NowAccess` cache depends on. An agent's entry is not cut at its sponsor's bounds, but `Authority.met` and `holds` meet it with the sponsor's own entry, which is. `AsOfScope:94` and `AsOfAccess` ask at (k, k), as L2 wants. |
| `PgAdminChanges.approve` marks APPROVED first (`:359`) | **Safe for every existing handler.** The trigger allows PROPOSED→APPROVED→APPLIED/FAILED and the decision is written once (the second update no longer touches it). The update sits inside the savepoint, so a failed apply returns to PROPOSED and `fail` records FAILED as before. No handler outside this lane reads its own change's state: `RoleAssignChange`, `SettingChange`, `ScimMemberAddChange`, `GroupMemberAddChange`, the domain, model-card, search, shelf and LLM handlers only read `ChangeHandler.applying`. No schema trigger before S17 reads `admin_changes.state`. The three old paths (`approveRole`, `PgConfigOverrides.approve`, `PgScim.decide`) still go PROPOSED→APPLIED on their own. One change in behaviour: a change that expires between `expire()` and the update is now recorded FAILED with the trigger's sentence, where before the whole call failed. Harmless. |

### BLOCKING

- **B1. `suci-persistence/.../PgAccessControl.java:582-584`.** At a walled node only `content.read/write/curate` are removed. Every other
  node permission stays, so an outsider still passes `Authority.holds`/`require`: a curator lists and opens held Editions of a walled Volume
  (`suci-app/.../holdshelf/HoldShelfController.java:84`, `:171`, `:217`; `holdshelf.review` is not in `CONTENT`), and a node administrator
  renames, moves or adds under a walled node (`stacks/StacksController.java:123`, `:158-159`, `:205`). A move out of the wall lifts it with
  one person. This breaks "a wall overrides every role, curators and node administrators included".
  *Fix:* at a walled node keep only a named set (`wall.manage`, `audit.read`, `hold.manage`, `retention.manage`, `keys.manage`,
  `disposition.decide`, `change.approve`, `wall.cross.approve`, `breakglass.approve`, `breakglass.review`) and drop the rest
  (`out.retainAll(OUTSIDE_A_WALL)`). Add a `holdshelf` door and a `stacks` rename to `WallsServerTest`.
- **B2. `suci-app/.../api/CatalogController.java:67-70`, `editions/EditionsController.java:110`, `:84-87`.** The pre-existing 403 doors
  leak, and the wall makes it matter: a reader with a Library-wide grant who is outside a wall gets 403 for the walled Volume and 404
  (`/api/v1/editions?volume`), 200 `[]` (`/api/v1/catalog/editions`) or 404 (publish) for one that does not exist. *Ruling: fix now.*
  *Fix:* all three answer the door's own missing-Volume 404 when the Volume is missing or the caller holds no right at it; keep the DENIED
  audit line. Then `security/Authority.java:366` (`require`): a node the caller cannot reach answers 404 "there is no node …", and 403 is
  left for a node the caller sees but may not change.
- **B3. `suci-records/.../walls/PgBreakGlass.java:67-70`, `WallChanges.java:502-505`.** The request door checks `breakglass.request` from
  the roles alone. An administrator outside a wall gets a change id for a walled node and "There is no such node." for a missing one, so
  the door tells the two apart. `WallsServerTest.java:403-405` relies on it.
  *Fix:* in `request` (both modes) and in `BreakGlassOpen.apply`, a node under `walled_paths(person, now(), now())` is the missing node.
  Prove "never crosses a wall" with a grant at the Stack above the walled Volume instead.
- **B4. `suci-app/.../api/CatalogController.java:46-47` with `suci-persistence/.../PgCatalog.java:47-58`.** `GET /api/v1/admin/directory`
  lists a node's children from `library_nodes` on `directory.manage` alone: an administrator outside the wall sees the walled Volume's
  name, Edition count, latest version and classification.
  *Fix:* filter the rows and the child count through `authority.reachable` / `reachableChildren`, as `StacksController:236`, `:246` do.
- **B5. `suci-persistence/.../PgAudit.java:38`, `:62`, `:74`; `suci-app/.../security/Authority.java:99-103`, `:207-219`.** Two kinds of
  read under a grant carry no mark, so the review never lists them. (a) The MCP door writes its target as `"<dn> via MCP"`
  (`mcp/LibraryCatalog.java:116`); the pattern strips only `tables` and `extracts`. (b) An agent's card is met with its sponsor's, and the
  sponsor's includes the grant, so the agent reads under it; the line is the agent's, and `break_glass_paths(agent)` is empty.
  *Fix:* (a) add `via MCP` to the pattern at `:62`. (b) look the grant up for every one of `people_behind(principal)` and test
  `readsWithoutBreakGlass` for that person; `PgBreakGlass.readUnder` (`:137`) then selects by the mark alone, not by `principal_id`.
- **B6. `suci-app/src/test/.../walls/WallsServerTest.java:345-350`, `:419`.** Whole bodies are compared. Spring puts the request path in
  `instance` of every `ProblemDetail`, and the paths differ by id, so these fail. *Fix:* compare status and `detail()`, as `same()` does.

### LATER (each names its owner)

- **L1w. Walls lane, with B1: `StacksController.java:158-159`.** Even an insider with `directory.manage` moves a Volume out of a wall
  alone; `wall.node.remove` needs two people. *Fix:* refuse a move whose source is under an OPEN wall's node and whose target is not (the
  same shape as L6 for holds).
- **L2w. Foundation fix pass, then walls lane: `PgWalls.java:56`.** See ruling 3. *Fix:* `wall_states.reason_enc`, `key_enc`.
- **L3w. Walls lane, before S17 closes: `PgAudit.java:38`.** See ruling 1. *Fix:* search, graph and Librarian lines written while the
  caller holds a live grant carry the grant id, with no Call Number.
- **L4w. Walls lane: `WallsController.java:183`, `BreakGlassController.java:64`.** A missing body is a `NullPointerException` (500) once
  `CallNumber.parse("")` does not throw. *Fix:* null body is 400, as `open` does at `:96`.
- **L5w. Walls lane: `PgBreakGlass.java:60-62`.** EMERGENCY off answers 409 before the caller's right is checked, so anyone learns the
  setting. *Fix:* check `breakglass.request` first.
- **L6w. Walls lane: `WallChanges.java:416`, `:512`.** The review task is made at approval, so it sits open for up to 30 days before it
  can be closed. *Fix:* set `due_at` to the end; the console hides a review task until then.
- **L7w. Console lane: `access/AccessExplorerController.java:300-306`.** The asker's own walls already cut what the Explorer lists (`seen`).
  An insider holding `access.explain` can still ask who reaches a walled node, which names the other insiders. Every shipped role with
  `access.explain` also holds `wall.manage` or `audit.read`; a custom role may not. *Fix:* at a node inside an OPEN wall, `who` and `why`
  also need `wall.manage` or `audit.read`, else the 404. The Explorer also asks at (validAt, knownAt) as given, which L2 warns about: note it.
- **L8w. Walls lane: `WallCacheBoundTest.java:39`.** A 6-second crossing against a 10-second wait for the epoch. *Fix:* 15 seconds.
- **L9w. Walls lane: `WallsServerTest.java:270`, `:317`, `:371`.** `assertNotEquals` passes on a 500. *Fix:* pin the status (four eyes;
  200; 404 for a change the person cannot see).
- **L10w. Leakage lane: v11** takes each door found here as a case (hold shelf, admin directory, stacks rename and move, the three
  Edition doors, the break-glass request), each for a curator, a node administrator and a system-admin, walled against missing; and
  `ripple.oversee` across a wall shows Call Numbers only.

### Rulings on the builder's choices

1. **Only `content.read` lines carry the break-glass mark: accepted for this merge, not for the sprint.** Opening an Edition, its tables
   and its extracts is what the review must list by Call Number, and that is built (after B5). A search snippet or a Librarian answer is
   also a read, so L3w marks those lines by the grant alone. LIMITS says the review's list is the documents opened.
2. **Only the wall's manager proposes a crossing: accepted; §1 is amended** to "proposed by a manager of the wall for a named person".
   A door where an outsider names a wall would tell them it exists, and the product has no line-manager relation. The person is the
   change's subject, so never its approver.
3. **A reason required and then dropped: not accepted.** It is the one wrong choice of the three. Ruling: the reason for opening a wall is
   kept, sealed, on its OPEN row (L2w). Until the column lands, `open` accepts a reason and does not require one. Adding a node and removing
   an insider take no reason, as built.
4. **`installationPermissions` and `Authority.where`/`rolesWhere` not walled: accepted.** The first has no node to wall. The second has one
   caller (`ripple/RippleReaders.java:53`) and `Tasks` always meets it with the READ card (`Tasks.java:222-224`). The javadoc of `where`
   must say "not walled: always met with a card". `rolesAt` is not walled either and decides nothing.
5. **REACH ignores break-glass: accepted.** A requester holds `breakglass.request` through a role that covers the node, and REACH's role
   clause already admits that. Pin it with one test (a grant, then the node in the Stacks).
6. **Wall changes are approved with `change.approve`, not `wall.manage`: accepted.** The approver must see whom they let in; the shipped
   roles with `change.approve` (compliance-officer, system-admin) hold `audit.read`. A custom role with `change.approve` alone reads insiders
   in `/admin/approvals`: state it in `CONFIGURATION.md`.
7. **The two 403 doors: they leak; fix now** (B2).
8. **Fragile assertions:** B6 must change; L8w and L9w should.

### Compile

No certain compile error found by reading. Checked: the 16-argument `Derivation.Line`, `mode` and `b` as effectively final in
`BreakGlassController:68`, the pattern `switch` over the sealed `Insider`, the static imports of `exec`/`strings`/`id`/`call`, the nested
`Applying` and `Description` names, `OnWall.open(Connection, UUID)` beside `WallChanges.open(String)`, the widened `FlatJson`, every
parameter count of REACH, BOUNDARY, CHANGES and NEXT, and the columns of `tasks`, `audit_log`, `wall_crossings` and `break_glass_grants`.
Not checked: `WallScopeTest`, `PgWallsTest`, `PgBreakGlassTest` and `WallsWorld` line by line; whether `EpochWorld` has the principals
`root`, `u0` and `u1` that `WallCacheBoundTest` names; that the parent pom manages the versions of `postgresql` and `HikariCP` for
`suci-records/pom.xml`.

## s17-records review

Commits `0beca36` and `2eeaa90` on `s17-records`, read against §3 to §5 and §9 of `S17_Contract.md`, its rulings, and L5 to L8, L12 and L13
above. Read only: nothing was compiled or run. Paths are under `suci-server/java/`; `schema` is `db/suci-schema.sql`, which this lane did not
change; line numbers are the branch's.

**Verdict: the destroy path is right; the lane is not ready to merge. Five BLOCKING findings. Three need the foundation's schema (B1, B3,
B5), two are this lane's code (B2, B4).**

### Answers to the points asked

| Point | Answer |
|---|---|
| `PgAdminChanges` copied from the walls lane | **Identical.** The file is blob `36e7940` on both `s17-records` and `s17-walls e0e625f`. `suci-records/pom.xml` differs only by the `suci-trust` line, two lines away from the shared hunk: it merges cleanly. |
| A hold judged inside the destroying transaction | **Yes.** `PgEditionKeys.java:256-268`: key row `FOR UPDATE`, `authorised`, then `card_held` for every card of the key, all before the wipe. Disposition, erasure and a bare `key.shred` share this one path. Two holes beside it: a node moved out of a held subtree (B5) and the Librarian's expiry (B3). |
| Three different people, every pairing | **Yes for decide, approve, destroy.** Refused three times each: `Seats.check` (`PgDisposition.java:149`), `authorised` (`PgEditionKeys.java:397-403`), the schema's `three_people`. Decider as approver is refused in `DispositionChanges.java:94`. Not compared: whoever files the approval (L2r). |
| Nothing automatic: the sweep only proposes | **Yes.** `PgRetentionSweep` writes items, tasks, audit lines and HELD/DUE/APPROVED moves; it calls nothing that destroys. A DESTROY schedule still makes only an item. |
| Certificates: no title, hash or reason; verify offline | **Yes.** The body (`CertificateBody.java:34-83`) holds only what §5 lists; the decision's sentence stays sealed on the item. `PgCertificates.check` (`:92`) needs no store. The hash rule is too wide (B1). The verify command is not built (ruling 8). |
| DESTROYED and the certificate only after the shred | **Yes.** Both are written in `Finish` (`PgDisposition.java:164-175`), after the wipe and the clearing, in the same transaction; the schema refuses either before `cards_shredded`. |
| The single 404 | **No** (B2). Every door answers a missing thing and a forbidden one alike, but six doors validate before they check the right, so a caller without it hears 400. |
| Audit outcomes | **ALLOWED, DENIED or FAILED only.** The `kind` detail is a code (`decide.DESTROY`, `due`, `key.gone`), never a title, a reason or a hash. |
| One-sentence errors | **Yes**, every sentence read. `RecordsStore.refusal` (`:124`) turns a schema refusal into one sentence. |

### BLOCKING

- **B1. `schema:3334-3335`, `suci-records/.../certificates/CertificateBody.java:26`, `:114`.** The "no string of 43 base64 characters or 32
  hex digits" rule also covers the Call Number and the three people. A Volume named `cn=ICAAP_2026_Internal_Capital_Adequacy_Assessment`
  (46 characters with no space) or a principal whose id is a pairwise OIDC subject (43 base64 or 64 hex characters) is refused. The item is
  then decided, approved and FAILED for ever: that Edition can never be destroyed.
  *Fix (foundation, second fix pass):* `certificate_body_ok` skips `callNumber`, `decidedBy`, `approvedBy` and `destroyedBy`;
  `destruction_certificates_check` already pins the Call Number to the card and now also requires each of the three to be a `principals`
  row. `CertificateBody.write` mirrors it. `PgRetention.java:204-207` refuses a hash-like citation when the schedule is proposed, not years
  later at the destruction.
- **B2. `suci-records/.../retention/PgRetention.java:84-87`, `:54-55`; `holds/PgMatters.java:62-66`; `disposition/PgDisposition.java:77-80`;
  `suci-app/.../records/HoldsController.java:73-79`, `:122`.** The value is validated before the right is checked, so a caller without the
  right hears 400 where §9 says the 404 of a missing thing. `RecordsServerTest.java:183` shows it and will fail: `ACCOUNT_CLOSED` is not an
  IRI, so the reader gets 400, not 404.
  *Fix:* check the right first (inside `act`), then validate; in the two controllers call the store before refusing a null body. Make the
  test's concept an IRI and add one malformed body per door for the reader.
- **B3. `schema:2325-2328` (`librarian_expire`).** §3 says a hold stops the expiry of the Librarian's sealed text for answers that used a
  held Edition. The function never asks.
  *Fix (foundation):* skip an answer when any Edition it used has a row in `card_holds`; the records lane adds the test (held, not expired;
  released, expired).
- **B4. `suci-records/.../holds/PgMatters.java:89-90`, `:108-109`.** A matter opened after a destruction must say in its own audit line that
  the Edition was already gone (§3; §10's 50-times race reads that line). The line says only ALLOWED.
  *Fix:* count the covered cards that have a SHREDDED event and write the audit `kind` as `already-destroyed` when there are any (a count,
  no card id).
- **B5 (was L6). `schema:3198`.** A NODE scope follows the live path, so moving a Volume out of a held node lifts the hold with
  `directory.manage` alone, and takes no hold lock, so it can race a destruction. One person undoes what `matter.release` needs two for.
  *Fix (foundation, with the walls lane's L1w, the same shape):* a `BEFORE UPDATE` trigger on `library_nodes` when `ltree_path` changes takes
  the hold lock exclusively and refuses a move whose old path is under an OPEN matter's NODE scope and whose new path is not, with
  "Refused: under legal hold."

### LATER (each names its owner)

- **L1r. Records lane: `PgDisposition.java:122`, `:153`.** The newest-Edition check runs before the destroying transaction. *Fix:* repeat
  `newestOfLive` inside `Finish` (`:165`), after the key lock.
- **L2r. Records lane: `PgDisposition.java:113`.** Any holder of `disposition.decide` may file the approval, and that person may then be
  the destroyer. Three people still decided, approved and destroyed, so nothing is breached. *Fix:* only the decider files it
  (`samePerson(it.decidedBy(), actor)`).
- **L3r. Records lane: `retention/PgRetentionSweep.java:106`, `:148-149`, `:116`.** The sweep calls `card_held`, so it keeps the shared hold
  lock for a batch of 500 and a matter being opened can hear "A destruction is finishing". HELD on an item is a label, not a judgement.
  *Fix:* `EXISTS (SELECT 1 FROM card_holds(…))`. Also re-hold by open items, not by the Editions a schedule still rules.
- **L4r. Records lane and LIMITS: `PgDisposition.java:150`, `:186-188`.** An Edition with protection NONE can never be disposed, and an item
  whose key another change destroyed stays FAILED (`key.gone`) for ever. *Fix:* state the first in LIMITS; the sweep makes no item for a
  keyless Edition.
- **L5r. Records lane: `PgDisposition.java:203`, `:215`, `:224`.** Items are read only with a role over the whole installation, so an
  officer scoped to one Library decides items they cannot list. *Fix:* list the items of the Volumes the role covers.
- **L6r. Records lane: `suci-app/.../records/RetentionController.java:102-103`, `:125-126`; `retention/DueDates.java:54`.** A missing body
  can be a `NullPointerException`; a period with a huge number throws `DateTimeParseException`. Both are 500. *Fix:* 400, one sentence.
- **L7r. Foundation, then records lane: `holds/HoldEvents.java:20-26`.** The rule of `card_holds` is written a second time in Java.
  *Fix:* a schema function `matter_cards(matter)` that both use, added with L7.
- **L8r. Records lane, same merge: LIMITS and CONFIGURATION.** Owed lines: L12 (opening a matter waits at most 10 seconds), the record
  class is the submitter's metadata, the newest Edition goes last, a custodian's group-owned Volumes are not held, and
  `suci.retention.sweep-first-seconds` (`RetentionSweepJob.java:38`).

### Rulings

1. **The newest Edition (the builder's first schema need): accepted as built, no schema change.** Nothing writes `volume_windows`, so a
   Volume cannot be withdrawn in S17. §4 is amended: the newest readable Edition is destroyed only when no older readable Edition remains.
   A Volume is destroyed oldest first, its newest last. This also covers an expired newest Edition, which would otherwise bring the older
   one back.
2. **`recordClass` from the card's metadata: accepted for R3, from `collected_meta` only.** Drop the `extracted_meta` fallback
   (`Schedules.java:28`): nothing writes it today, and a class a model reads out of the text must not choose a schedule. No schema change.
   A wrong class only changes when an item appears; three people still decide.
3. **L8: no column.** S17 has no door that narrows a scope, and none is to be built. A scope is never removed: open the narrower matter,
   then release the wide one, which takes two people. The foundation corrects the comment at `schema:3128`.
4. **The 43-character rule: the schema changes** (B1). The rule stays for every other string.
5. **A bare `key.shred` with three people and no certificate: accepted, as a store path with no door.** No handler of kind `key.shred`
   exists, so the API cannot make one. None is to be added: disposition and erasure are the only doors, each with a certificate.
6. **`disposition.approve` is approved with `retention.manage` at the Volume; a retention event is recorded at once by one person:**
   both accepted. An event can only make an item appear.
7. **An approved item that a hold stopped returns to APPROVED when the matter is released** (`PgRetentionSweep.java:150`): accepted. A
   hold pauses an approval and does not undo it; the destruction judges the hold again.
8. **Undone items.** *`suci-admin certificate verify`:* owed by the records lane before S17 closes. It must take the trusted signing key
   id from the operator and compare it with `keyIdOf` of the public halves, because those halves arrive with the certificate
   (`PgCertificates.java:92-98`). *L6:* now B5. *L7:* foundation, second fix pass: compare `acquired_by` through `people_behind`
   (`schema:3199`). *L8:* ruling 3.

### Compile

No certain compile error found by reading. Checked: both `destroy` overloads and all 23 test call sites (each field is a `PgEditionKeys`
and has a `DataSource`), the effectively-final locals captured by lambdas, the exhaustive pattern switches over `MatterScope`, the 13
arguments of `Certificate`, the `SigningKey`, `Cluster`, `LocalMasterKeys`, `ErrorCode` and `ChangeHandler` signatures, the 17 columns the
sweep reads, and the parameter counts of every statement. Expected to fail when run: `RecordsServerTest.java:183` (B2). Not checked:
`LifecycleWorld`'s inserts against every trigger of `catalog_cards` and the erasure tables.

## s17-privacy review

Commit `60fc8be` on `s17-privacy` (`s17-walls e0e625f` merged with `s17-records 2eeaa90`), read against §6 and §9 of `S17_Contract.md`, owner
decisions 5, 6 and 9, rulings 4, 5 and 7, and B2 of the records review above. Read only: nothing was compiled or run. Paths are under
`suci-server/java/`; `privacy/` is `suci-records/.../records/privacy/`; `schema` is `db/suci-schema.sql`, which this lane did not change;
line numbers are the branch's. The records lane's own fixes (B1 to B5 above) are not in this branch and are not judged again here.

**Verdict: the erasure path is right; the lane is not ready to merge. Six BLOCKING findings, all this lane's code. Two make the DSAR a
content oracle across walls (B1p, B2p); two put a subject's identifiers where they must not be (B4p, B6p).**

### Answers to the points asked

| Point | Answer |
|---|---|
| Places bank-wide, words only in scope | **Places yes, and too much of them** (B2p). Words: yes. No door here returns text; `read` names the ordinary Edition door (`PrivacyController.java:242`), which applies the scope again. Outside the officer's scope the task goes to the owner, else to `content.curate` there (`PgDsarSearch.java:145-150`), and the reviewer must read the Volume now (`PgDsarCases.java:193`, `:247`). |
| Erasure per Edition, three people, a hold refuses | **Yes.** Held at the proposal: REFUSED_HOLD at once, with §3's sentence (`PgErasures.java:114-125`). Held at the approval: refused (`ErasureChanges.java:78`). Held at the destruction: judged by `card_held` in the destroying transaction (`PgEditionKeys.java:264`). Three people: `Seats.check` (`PgErasures.java:176`), `authorised` (`PgEditionKeys.java:400-401`), the schema's `three_people`. |
| No subject identifier in logs, audit or change rows | **No.** The server's own log, the audit lines and the `dsar.open` change are clean: a case id and a fixed sentence (`DsarChanges.java:26`, `:61`), a SQL state and never a message (`PgDsarSearch.java:81`). Two holes: the `erasure.approve` change keeps a sentence the officer types (B4p), and the database's statement log is given every name as a parameter (B6p). |
| Sealed subject and notes | **Yes.** Names and reason are one sealed text under the case's own key, bound to the case id (`Subject.java:33`, `PgDsarCases.java:81`); task notes are sealed fixed sentences (`:164`, `:221`). The sealed subject is never emptied (L8p). |
| A hidden case is a 404 on every door | **Yes for a well-formed request**: list, propose, read, close, hits, review, task, and the five erasure doors. Not for a malformed one (B3p). |
| The right before validation (records B2) | **No** (B3p). Five places validate first; one door gates on the wrong right. |
| Erasure removes text, vectors and derived data by the shred path | **Yes.** `PgErasures.destroy` only calls `PgEditionKeys.destroy` (`:191`); the key, the graphs, `eraseDerivedCounted` and `records_forget` go in one transaction with the certificate and DESTROYED (`PgEditionKeys.java:268-296`). An Edition with no key cannot be erased (L3p). |
| The search as a content oracle across walls | **Open in two ways.** No snippet, no score, no time taken and no count of Editions read are returned; hits come in Call Number order (`PgDsarCases.java:54`); they appear all at once with SEARCHED. But the second person approves without seeing what is searched for (B1p), and each hit gives its passage number or its triple's four term ids, so counts and positions are returned (B2p). |

### BLOCKING

- **B1p. `privacy/DsarChanges.java:59-62`, `privacy/PgDsarCases.java:76`, `:173-205`.** The second person opens a case knowing only its id.
  Nobody but an Edition's reviewer can ever read the names. An officer can therefore name any phrase ("Project Falcon", a client, a ticker)
  as a subject, and the approval that should stop it is blind. This is the oracle: one case per phrase, every walled place that holds it.
  *Fix:* a door `GET /api/v1/dsar/cases/{id}/subject` for a holder of `change.approve` who is not the proposer, while the case is PROPOSED:
  the names and the reason, opened from the case, `no-store`, one audit line (`subject.read`, the case and who). The change row stays as it
  is. `DsarChanges.apply` refuses an approver with no such line for that case.
- **B2p. `privacy/PgDsarCases.java:121`, `:279-292`; `suci-app/.../records/PrivacyController.java:229-238`.** Outside the officer's scope a
  hit still carries its id, tier, passage ordinal and `ref_quad`. Owner decision 5 defines a place as Call Number, Edition and kind. The
  number of hits and their ordinals say how often and where in a walled document a phrase stands, and two cases that hit the same ordinal say
  two phrases stand together. The quad's term ids are worse: `rdf_terms` is one dictionary for every graph, so an officer who meets the same
  ids in a graph they can read learns the walled statement's subject and predicate.
  *Fix:* where `readable` is false, `hits` returns one row per Edition and kind: Call Number, Edition, kind, review state (PENDING until all
  are reviewed), nothing else. The reviewer's page (`task`) keeps the references: it is their own document.
- **B3p (records B2 again). `privacy/PgErasures.java:137`, `:80-91`; `privacy/PgDsarCases.java:68`, `:132-134`;
  `PrivacyController.java:126-133`, `:167`.** A value is validated before the right is checked. Over HTTP: `POST /erasures/{id}/approve`
  with no reason is 400 to a reader (`:137`, reached from `PrivacyController.java:196`); a bad `review` body is 400 to anyone (`:126-133`);
  `POST /erasures` gates on `mayRead` (four rights) where the right is `erasure.propose`, so an auditor hears 400 for a bad body and 404 for
  a good one. `PrivacyServerTest.java:177` passes only because it sends a reason.
  *Fix:* the right first, inside `act`; the controller calls the store before it refuses a body; `:167` asks for `erasure.propose`. The test
  sends one malformed body per door as the reader and expects 404.
- **B4p. `privacy/PgErasures.java:137`, `:156`.** The approval's reason is a sentence the officer types, stored in the clear in
  `admin_changes.reason` and shown on `/admin/approvals`. `PrivacyTest.java:192` shows what an officer writes there: "Erase what names
  Zelda Quorn." The lane sealed the DSAR's reason for this cause and left this one open.
  *Fix:* a fixed sentence, as `DsarChanges.REASON` ("An erasure; see request … and its basis."); `proposeApproval` takes no reason
  (ruling 1).
- **B5p. `privacy/PgDsarSearch.java:117`, `:111-112`.** Only graphs of tier EDITION are searched. An Edition's slices (`urn:kg:tier3/…`,
  `urn:kg:facts/…`, a Domain KG's slice of it) are DOMAIN graphs with a `card_id`, so a name Tier 3 read into a relation is never found. Its
  `extractions` row (tier 3, FACT or RELATION) is not searched either: only tier 2 ENTITY is.
  *Fix:* `g.card_id IS NOT NULL` in place of `g.tier = 'EDITION'`. For the extraction rows see ruling 4 (the schema allows a MENTION of
  tier 3); the search then matches any string in `value` for every tier.
- **B6p. `privacy/PgDsarSearch.java:106-118`.** Every name form is a bind parameter of four statements that scan whole tables by regular
  expression. A database that logs slow statements (`log_min_duration_statement`) or `log_statement = 'mod'` writes the parameters with
  them (`log_parameter_max_length` is -1 by default), so the sealed subject lands in the PostgreSQL log in the clear.
  *Fix:* the search reads `log_parameter_max_length`, `log_statement` and `log_min_duration_statement` first and does not run unless
  parameters cannot be logged (the case stays OPEN; one sentence, also in `doctor`). CONFIGURATION gives the line:
  `ALTER ROLE <suci> SET log_parameter_max_length = 0`. A test fails the search with the setting at -1 and slow logging on.

### LATER (each names its owner)

- **L1p. Privacy lane: `PgErasures.java:180`.** The newest-Edition check runs before the destroying transaction (as L1r). *Fix:* repeat
  `newestOfLive` in the `Finish` (`:192`), for every card of the key.
- **L2p. Privacy lane: `PgErasures.java:139`.** Any holder of `erasure.propose` files the approval and may then destroy (as L2r). *Fix:*
  only the proposer files it.
- **L3p. Privacy lane and LIMITS: `PgErasures.java:177`, `:223-225`.** An Edition with no key is refused only at the destruction, after two
  people approved. A key that covers Editions the request does not name is refused there too, with the three-people sentence, which is
  false. *Fix:* both are checked in `propose` (`:103`), each with its own sentence ("…shares its key with N other Editions; name them
  all."). LIMITS: an Edition stored without a key cannot be erased in R3. The owner should hear this one.
- **L4p. Privacy lane: `PgErasures.java:100`.** Naming a case needs only `erasure.propose`, so its holder can tell a real case id from a
  missing one. *Fix:* `dsar.manage` as well, else the missing case.
- **L5p. Privacy lane: `PgDsarCases.java:117`.** The hits of a CLOSED case are shown for ever, walls included. *Fix:* a closed case shows
  its state only.
- **L6p. Privacy lane: `PgDsarCases.java:203`; `PrivacyController.java:139`.** The reviewer's read of the identifiers is audited with no
  kind, so it reads like any other line; the answer has no `Cache-Control: no-store`. *Fix:* kind `subject.read`; `no-store`.
- **L7p. Privacy lane: `PgDsarSearch.java:139-143`.** Tasks are made once, from the proposer's scope at the search. When that scope
  changes, or another officer works the case, a hit can have neither an officer who reads it nor a task. *Fix:* `hits` makes the missing
  task for an Edition nobody with `dsar.manage` asking can read.
- **L8p. Foundation: `schema:3526-3539`.** `subject_enc` is NOT NULL and immutable, so the names of a person who asked to be erased are kept
  sealed for ever. *Fix:* a CLOSED case may have `subject_enc` and `key_enc` emptied, once; the expiry job empties them
  `suci.dsar.subject-keep-days` after the close. LIMITS until then.
- **L9p. Privacy lane: `suci-app/.../api/WritesFilter.java:45`.** With an `Idempotency-Key`, `idempotency_keys.request_hash` keeps an
  unsalted hash of the body, which here is the names. *Fix:* for `POST /api/v1/dsar/cases` hash the path and the key only.
- **L10p. Privacy lane: `PgDsarCases.java:121`; `Subject.java:23`.** `hits` is not paged, and a form of two characters ("AG") hits
  everywhere. *Fix:* a cursor and a limit of 500; the shortest form is 3 characters unless it holds a digit.
- **L11p. Privacy lane, same merge: LIMITS and CONFIGURATION.** Owed: `suci.dsar.search-seconds` and `-first-seconds`
  (`DsarSearchJob.java:29`); a name split across two passages is missed; rulings 1, 3 and 4; B6p's setting; L3p; a search holds its case's
  row and a share lock on each hit Edition's key until it ends, so a shred of one waits for it.

### Rulings

1. **`erasure_requests` gets no `reason_enc` or `key_enc`: no schema change.** A sentence about an erasure is a sentence about the person.
   The ground is the basis: for DSAR the case and its sealed reason; for RETENTION and ORDER the bank's own file, which cites the request
   id (LIMITS says so). `Erasures.propose` and the door stop taking a reason: accepting one and dropping it (`PgErasures.java:89-91`) is
   the one choice that is wrong. The approval's reason goes with it (B4p).
2. **A task may be closed by the system: the schema changes.** `closed_why` gains `EXPIRED` (state DISMISSED, no `closed_by`, no note),
   for a task whose subject ended without a person. Writing PERSON with the officer's name for a close nobody made would be a false row.
   Foundation, second fix pass; the walls lane may use it for a lapsed crossing or grant. `PgDsarSearch.expire` (`:188-190`) then
   dismisses the case's open tasks in its transaction and writes one audit line per case (`expire`, by `dsar-search`). Not blocking: until
   then the task answers 404 and a review is refused (`PgDsarCases.java:153`, `:193-194`), so nothing leaks.
3. **Answer and audit-line hits: the cut is accepted** (cut line 7, with the export). `ANSWER` and `AUDIT` stay in the schema, unused.
   LIMITS: a DSAR about a user does not find the questions they asked the Librarian or the audit lines about them; INCLUDED and EXCLUDED
   have no export yet and serve the erasure proposal.
4. **Literals in an external graph store: the cut is accepted for R3, on one condition.** What Sūci itself read out of an Edition must be
   found in PostgreSQL whatever the store: the foundation lets a MENTION hit name tier 2 or 3 (`schema:3587`, `dsar_hits_ref`), and the
   search reads every tier's `extractions` (B5p). What is then missed is only the literals of a graph submitted with the Edition, when the
   store is external. LIMITS says so in one sentence. A search through the `GraphStore` interface belongs to no sprint yet.
5. **§6 is amended: a case is opened by a second person who has read the names** (B1p). Sealed means sealed at rest and from the change
   store, not from the person who answers for the search.
6. **A place is Call Number, Edition and kind, as owner decision 5 says** (B2p). How many times and where are content.
7. **A hold that arrives after the approval pauses it:** the Edition is FAILED (`held`), the request stays APPROVED, and the same three
   people's request destroys it after the release, judged again (`PgErasures.java:219-221`). Accepted, as ruling 7 of the records review. A
   hold at the approval leaves the request PROPOSED: accepted.
8. **The reviewer sees every identifier of the subject,** not only the form found in their Edition: kept as §6 says. Telling two people of
   one name apart needs the others. The read is audited (L6p).
9. **Who reads erasures** (`erasure.propose`, `keys.manage`, `audit.read`, `change.approve`; `PgErasures.java:279`): accepted. They see the
   Call Numbers of the Editions to erase, walls included: the custodian and the approver cannot act on less.

### Compile

No certain compile error found by reading. Checked: both `PgEditionKeys.destroy` overloads and the `Finish` lambda (it may throw
`SQLException`); `KeyException` is unchecked, so the catch order at `PgErasures.java:218-235` stands; the 13 arguments of `Certificate` and
of `DsarHit`, the 12 columns of `SELECT_HIT`; `Applying` and `Description` reached by simple name through `ChangeHandler`; `Subject`'s
static `names(List)` and `reason(String)` beside its accessors; the two `one` and two `review` overloads; the locals captured by lambdas
(`basis`, `change`, `issued`); `ArrayList.addFirst` (Java 21); the parameter counts and types of every statement, the ten of the task
insert included; the bean names and types `PrivacyConfiguration` asks for; `Analyzer.LANGUAGES`, `OTHER`, `of` and `terms`. The phrase
query matches how `PgChunks.vector` writes terms and positions. Expected to fail when run: nothing found; `PrivacyServerTest` will pass
and should not (B3p). Not checked: `PrivacyWorld`'s inserts against every trigger; whether `PgAdminChanges` marks a change approved before
`apply`, which `dsar_cases_check` and `records_change_check` need (the records lane relies on the same order).

## s17-workflow review

Commit `3c0bf9c` on `s17-workflow` (based on `s17-privacy 60fc8be`), read against §7 and §9 of `S17_Contract.md`, ruling 9 and the
sections above. Read only: nothing was compiled or run. Paths are under `suci-server/java/`; `schema` is `db/suci-schema.sql`, which this
commit did not change; line numbers are the commit's.

**Verdict: the publish path is right. No BLOCKING finding and no certain compile error. Ready for its first compile and the affected
tests; L1w to L3w and the LIMITS lines (L8w) go in before the merge, the rest can follow.**

### Answers to the points asked

| Point | Answer |
|---|---|
| Where the REVIEW gate sits | **At the graph step, before anything it writes** (`suci-app/.../dock/DockService.java:324-330`). The step order is resolve, extract, extract2, facts, validate, graph, route, index, publish (`:59`), and graph is queued only by a passed validate or by a curator's REVALIDATED or RELEASED (`PgHoldShelf.java:133`), so the gate is after SHACL or its resolution. An unwired gate throws and the step is retried, never passed by. |
| Nothing derived before approval | **Yes for the graph, the routes, the index and the vectors.** Route and index are queued only by a finished graph step; `EmbedJob` and the other jobs only by publish (`DockService.java:394`). **Not for extractions and facts:** extract, extract2 and `FactsStep` run before validate, as they do for a SHACL hold. They stay hidden by the publication rule and are shredded with the Edition. Accepted; the comments that say "anything derived" are wrong (L4w). |
| The hold and the run are one transaction | **Yes.** `PgDock.holdForReview` (`:452-488`) closes the claimed work, writes the hold, HELD, QUARANTINED, and the run, first task and audit line together. A lost claim writes nothing. |
| The release | **Yes.** The last approval resolves the hold RELEASED and queues graph in the approval's transaction (`PgWorkflows.java:254-258`, `PgHoldShelf.java:108-125`); the gate then sees APPROVED and lets it through; publish finds the open quarantine and writes RELEASED, crediting the last approver (`PgDock.java:355-380`). A SHACL hold released by a curator and then reviewed gives two hold rows and two quarantines; `released` ends the newest. Correct. |
| REVIEW never released or revalidated by hand | **Yes, twice.** The controller refuses both with 409 and a DENIED line (`HoldShelfController.java:124`, `:189-191`, `:254-259`); the store refuses any resolution of a REVIEW hold but WITHDRAWN (`PgHoldShelf.java:152-154`). A withdrawal ends the run and dismisses its tasks in the same transaction (`PgWorkflows.java:222-231`). |
| Maker-checker | **Yes.** The binding is an `admin_changes` kind with the definition's steps in its description, so the approver sees what they bind (`WorkflowChanges.java:59-61`). In a run the author decides nothing, an agent and its sponsor are one, nobody approves two steps, only a person approves: in Java (`PgWorkflows.java:239`, `:294`) and again in the schema (`schema:3824-3839`). Hold, then run, is the lock order of both the decision and the withdrawal. |
| A hidden thing gives 404; the right before validation | **Yes in the store**: `define` (`:82`), `proposeBinding` (`:132`), `bound` (`:160`), `decidable` (`:283`), `run`, `note`. An agent gets the missing review. One soft spot in the controller (L3w). |
| Audit outcomes | **ALLOWED, DENIED or FAILED only**, through `RecordsStore.act`; the detail is a code (`define`, `propose`, `start`, `approve`, `release`, `reject`, `withdraw`). The rejection's sentence is sealed and never audited. |
| `/api/v1/tasks` | **Yes.** S17 kinds are read by `PgRecordTasks`: a person only, a document's task only while they read it now (walls included), a review step only for a holder of the step's permission who is neither author nor approver (`:116-123`). Agents get none. A hidden one is the ripple's own 404; closing a visible one is 409 (`RippleController.java:131-137`). The two lists are each cut to the limit, then merged newest first: correct. |

### BLOCKING

None.

### LATER (each names its owner)

- **L1w. Workflow lane, before the merge: `suci-records/.../workflow/WorkflowChanges.java:79-80`.** The old binding is closed at
  `clock_timestamp()` and the new one starts at `now()`, which is earlier, so for an instant both are in force and the as-of read
  (`PgWorkflows.java:198-203`) picks either. *Fix:* close with `tx_to = now()`.
- **L2w. Workflow lane, before the merge: `PgWorkflows.java:188-208`.** What is owed is read in one transaction and the hold written in
  another. The work claim makes this safe today (a second claimant loses its claim). *Fix:* read the run and the binding inside the
  `Results` of `dock.holdForReview`, on its connection, so it does not rest on the claim.
- **L3w. Workflow lane, before the merge: `suci-app/.../workflow/WorkflowsController.java:74-82`.** The right is checked with
  `definitions`, which also admits `audit.read`, so an auditor without `workflow.manage` hears 400 for a malformed step and 404 for a good
  one. *Fix:* pass the raw steps to `define` and build `WorkflowStep` after its `manages` check.
- **L4w. Workflow lane: `PgWorkflows.java:33-34`, `dock/ReviewGate.java:8`, `PgDock.java:447`, `DockService.java:116`.** "Before it writes
  anything derived" is not true of extractions and facts. *Fix:* say "before the graph, the routes, the index and the vectors".
- **L5w. Workflow lane: `PgWorkflows.java:269-272`.** A rejection tells the author nothing: the acquisition stays HELD with no event.
  *Fix:* one Dock progress event `{"step":"review","state":"REJECTED"}` in `reject` (a code, never the sentence); the same on approval of a
  step. `PgHoldShelf.java:99` also names the step `validate` when a REVIEW hold is withdrawn; name it `review`.
- **L6w. Workflow lane, R3 final test: `PgRecordTasks.java:68-72`.** The list reads every S17 task of a state and asks several questions
  per row. *Fix:* narrow in SQL to the reader's assignee, groups and held permissions, and stop at the limit.
- **L7w. s17-console: `HoldShelfController.java:271-281`, `WorkflowsController.java:112`.** A REVIEW hold's view does not name its run and
  there is no list of runs, so the only way to a run is a task's `subjectId`. *Fix:* `runId` in the hold view for those who see the run;
  `GET /api/v1/workflows/runs?state=` filtered by `sees`.
- **L8w. Workflow lane, same merge: LIMITS and CONFIGURATION** (the commit touches neither). Owed lines: review is owed by the binding in
  force when the Edition was committed (ruling 1); extractions and facts exist before approval; a rejected Edition stays held until a
  curator withdraws it; a binding is replaced, never removed (ruling 4); step permissions count through roles only (ruling 2).

### Rulings on the builder's choices

1. **The binding is read as of the Edition's `committed_at`: accepted.** §7 says "acquired under a node with a binding", and the answer
   must not depend on how long the Dock took. So an Edition committed before a binding was approved is not reviewed, even when a curator
   releases it from a SHACL hold afterwards. One narrow gap is accepted and stated: a binding's `tx_from` is its approval's start, so an
   Edition committed and gated while that approval was still committing is not reviewed.
2. **A step's permission is checked through roles, plus READ now, walls included: accepted.** A reviewer must be able to read what they
   approve, and a wall takes that away like every other door. A grant by ACL does not make a reviewer. A crossing does let its holder
   review; it was approved by a second person and ends at read time.
3. **A definition may name any permission of the schema: accepted.** The guard is the binding, not the definition: it takes two people and
   its description shows the steps. A definition is bound by id, so a later version of a code never changes a node already bound. One
   person with `workflow.manage` anywhere may define; that is harmless for the same reason.
4. **No unbind kind: accepted for S17.** Removing a review loosens, so it would need its own maker-checker kind, and cut line 6 keeps this
   lane small. A wrong binding is replaced by another definition. `workflow.unbind` (two people, closes the row) is owed in R4.

### Compile

No certain compile error found by reading. Checked: `PgDock.holdForReview` (`bind`, `exec`, `json`, `event`, `LostClaim`, `Results`, both
`return null`); `PgHoldShelf` (the two `withdrawn` overloads, `approvedByWorkflow` against `SELECT`, `holds` and package-private
`PgDock.exec`, `event`, `enqueue`); `DockService` (`yield true` inside the switch expression, `ReviewGate` against
`PgWorkflows::holdForReview`); `HoldShelfController` (`h` and `who` are effectively final in the withdrawal lambda, `ErrorCode.CONFLICT`
exists); `RippleController` (the caught `SuciException` thrown again from a lambda, `Reader.principal()` and `agent()`, `createdAt` is a
string in both views); `PgWorkflows` against the `Workflows` interface, the six records, `RecordsVocabulary`, `Payload.of`,
`PgAdminChanges.propose(Connection, …)` and `Refusal.status()`; `WorkflowChanges` against `ChangeHandler`; every statement's parameter
count and the 11 and 16 columns the two readers take; module dependencies (`suci-records` on `suci-persistence`, `suci-app` on both); the
beans `WorkflowConfiguration` asks for. `DockService`, `HoldShelfController` and `RippleController` are built only by Spring, so no test
constructor breaks. Not checked: `WorkflowWorld`'s inserts against every trigger, and whether any test starts the Dock without
`WorkflowConfiguration` (its graph step would then retry for ever).
