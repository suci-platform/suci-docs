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
