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
