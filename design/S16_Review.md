# Sprint 16 review

## s16-foundation review

Commit `196dae5` on `s16-foundation`, read against §0 and §7 of `S16_Contract.md` and its rulings. Read only: nothing was compiled or run, so every "likely" below is from reading. Schema line numbers are `db/suci-schema.sql` at `196dae5`.

**Verdict: not ready to merge. Four BLOCKING items, all small and all in the schema file, which only this lane may edit.**

### Rulings

1. **GIN-first keys are cut from R3.** `chunk_index.scope_terms`, `chunk_scope_terms` and `chunk_index_scope_terms` leave the foundation and return with the s16-ginfirst lane after R3.
   - *Reason:* ruling 7 keeps the route off without CLEAN timing, and the owner has deferred every bench past R3, so the route cannot turn on in R3. The column stores about four entries of roughly 45 bytes plus the term for every term of every passage, and the index (fastupdate off) is updated on every write and every move. That is a cost on every ingest for a route nobody can use, and it would also sit inside the R3 big test's ingest figures unmeasured.
   - *Reason:* deferring costs nothing. Owner decision 7 (one schema file, no migration) means the column can be added later exactly as it would be added now.
   - *Also:* the shape differs from §7 (`GIN (lang_group, scope_key, lex_terms)`); the builder's `text[]` of `group/key/term` may be the better shape, but that is for the ginfirst lane to show with the plan-shape test, not for the foundation to assume.
2. **`tasks.shelf_id` for pins: accepted.** Several Shelves can pin one Volume, so the one-open rule needs the Shelf. The contract's "(node_id, source Volume, kind)" is read as "and Shelf, for a pin".
3. **A pin task has no assignee.** §6 says a pin task is for the Shelf's *editors*. Who sees it is worked out at read time from `shelf_id` (ruling 5, no fan-out), not from the Shelf's owner. This also covers a Study Table owned by an agent, which the trigger would refuse as an assignee.
4. **A shred of the previous Edition empties the run's tasks: accepted, and widened.** The task's references point into a diff that the shred deletes. The rule is: a task is emptied when the shredded card is its source card, either card of its run, or the dependent Edition its references are in (B2).
5. **`volume_owners.change_id` without an FK: accepted.** There is no `admin_changes` row because there is no maker-checker; lines 319, 498 and 509 are the precedent. The comment should say it is the audit line's id.
6. **Permissions match §0.** `edition.compare` goes to reader, writer, curator, examiner and agent, which are exactly the roles holding `content.read` (lines 231–239). `task.work` goes to writer and curator. `ripple.oversee` goes to compliance-officer, and to system-admin through the catch-all insert that follows it. Area `AUDIT` is a permitted area.
7. **The diff tables are text-free.** `edition_diff_items` has only `smallint`, `int`, 64-hex and `bigint[]` columns, shape-checked by `diff_side`; `counts` is held to closed keys and whole numbers. `tasks.detail` is not yet tight enough (B3).

### BLOCKING

- **B1. `db/suci-schema.sql:963`, `:993`, `:1001`; `DiffRippleSchemaTest.java:336`; `CHANGELOG.md` Sprint 16 entry.** GIN-first keys ship unmeasured (ruling 1). *Fix:* delete the function, the column, the index, the test `theGinFirstKeysAreTermsKeyedByScope` and the CHANGELOG sentence; the commit message's last schema claim goes with them.
- **B2. `db/suci-schema.sql:2552`, `:2682`.** A shred of the *dependent's* Edition leaves its references in `tasks.detail`. `TaskDetail` stores the dependent's fact keys and quads, and a term id is the first 63 bits of SHA-256 of the term (line 1677), so a quad's object id is a fingerprint of a literal. `tasks` has no column naming that Edition, so `ripple_forget` cannot find the row. *Fix:* add `dependent_card UUID REFERENCES catalog_cards(card_id)` (from `Edge.card`), index it, and match `t.dependent_card = ANY (cards)` in `ripple_forget`; in the same clause match the run's `card_id` as well as `previous_card_id`.
- **B3. `db/suci-schema.sql:2346`.** `refs_only` lets through any number, a fraction included (a fact's value), and any upper-case word up to 32 characters (a ticker, a currency, a label such as `BASEL_III`). *Fix:* a number must be whole (`v::numeric = trunc(v::numeric)`; negative stays allowed, collision term ids are negative), and an upper-case string must be one of the section, kind and cause names.
- **B4. `db/suci-schema.sql:2573`.** `tasks_assignee` forces exactly one assignee, so a pin task cannot be for the Shelf's editors (ruling 3), and a pin on an agent's Study Table fails in `tasks_check`. *Fix:* `(kind = 'ripple.pin' AND num_nonnulls(...) = 0) OR (kind <> 'ripple.pin' AND num_nonnulls(...) = 1)`, and say in the table comment that a pin is read through the Shelf's editors.

### LATER

- **L1. `db/suci-schema.sql:2396`, `:2594`.** A `diff.compute` or `ripple.run` job that read an Edition before a shred can write its hashes after it; `ripple_forget` has already run. *Fix:* `edition_diffs_check` (insert, and the change to DONE) and `tasks_check` (insert and replace) refuse when a card's key is DESTROYED, holding the key row `FOR SHARE`. Owed before s16-leakage; I did not check how S14 guards the same race for answers, so mirror that guard if one exists.
- **L2. `db/suci-schema.sql:2386`.** `UNIQUE (card_a, card_b, algo)` allows both (a, b) and (b, a): two copies of the same fingerprints, though `DiffItem.mirror()` gives one from the other. *Fix:* the insert trigger requires `card_a` to be the earlier version; the diff lane mirrors at read time.
- **L3. `db/suci-schema.sql:2594`.** A ripple task's `source_card` is not held to its run. *Fix:* `tasks_check` requires `source_card` to be the run's `card_id` on insert and replace.
- **L4. `db/suci-schema.sql:2471`.** Say in the comment that `change_id` is the `volume.owner.set` audit line's id (ruling 5).
- **L5. `CHANGELOG.md` Sprint 16 entry.** It lists `ripple.oversee` for compliance-officer only. *Fix:* add system-admin, as §0 does.
- **L6. `java/suci-ripple/pom.xml`.** `jackson-databind` is declared and nothing in the module uses it yet. Harmless; the ripple lane uses it or drops it.
- **L7. `TaskDetail.java` (facts sort).** `UUID.compareTo` is signed and is not PostgreSQL's `uuid` order. The JSON is still deterministic; do not compare its order with an `ORDER BY` in SQL.

### Checked and found sound (by reading)

- **Compile:** no error found in the 29 new Java files or the two edited ones. The casts in `DiffItem` are guarded by the section check before them; the sealed interfaces, the record constructors and the comparator chains are well formed.
- **SQL:** no error found. `NULLS NOT DISTINCT` with a `WHERE` (line 2584), `jsonb - text[]`, row-wise `IS DISTINCT FROM`, `strict $.**` and the three-valued `diff_side` under `IS TRUE` / `IS FALSE` are all valid on PostgreSQL 17.
- **Shred path:** `ripple_forget` runs inside `eraseDerived` in the shred's transaction. Notices are deleted for runs from or to the card, tasks are emptied and open ones dismissed without tripping `tasks_check` or the table's constraints, and diffs are deleted with their items by cascade. The `ON DELETE SET NULL` on `ripple_runs.diff_id` passes `ripple_runs_check` for a DONE run. A vacuum is asked for all four tables, and `PgShredVacuum` takes table names only from its own constant list.
- **Foreign keys against never-deleted rows:** no code deletes `catalog_cards`, `shelves`, `librarian_answers` or `ripple_runs`, so the new plain FKs cannot block a shred or an expiry.
- **Merge with `s15-models`:** `git merge-tree` of `s15-models` (with `f6262d2`, `f3dfbff` and the s15-docs merge) and `196dae5` gives a clean tree with no conflict. Those commits touch no schema, pom or `SchemaFile`; `CHANGELOG.md` and `sitemap.yaml` merge by themselves. No test on `s15-models` asserts `0.27.0` other than the line this commit already removed.
