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

## s16-diff review

Commits `c483bc4` (suci-diff) and `9f88963` (suci-app wiring) on `s16-diff`, read as `git diff s16-foundation s16-diff` against §1, §2, §4 and §5 of `S16_Contract.md` and the foundation review above. Read only: nothing was compiled or run, so every "likely" below is from reading. Paths are under `java/suci-diff/src/main/java/com/ash/suci/diff/` unless they start with `suci-app/` (`java/suci-app/src/main/java/com/ash/suci/app/diff/`); line numbers are the files at `9f88963`.

**Verdict: not ready to merge. Six BLOCKING items. No compile error found; one SQL statement fails at run time (B1).**

### Rulings

1. **Tier precedence 1, then 2, then 3: accepted.** The deterministic reading stands for the fact and the others are listed under it. S10's contract has no sentence that says this, so this ruling is where it is written.
2. **Blank-node labelling by colour refinement and individualisation: accepted, with B2 fixed.** Only equality of labels matters to a diff, and RDFC-1.0's own `c14nN` counters would be worse here (one new blank node renumbers the rest). The method is isomorphism-invariant as written (smallest tied cell, every member tried, smallest graph kept). It must label each connected blank-node component alone (B2). The 64-bit mix is not collision-resistant (L9).
3. **Triples are EXTRACTOR only when the whole text is unchanged: accepted for S16.** It errs towards CONTENT, which ripples more, never less. Condition: with the text unchanged, EXTRACTOR is claimed only when the two sides' extractors differ, as the contract says and as `NumberPairs` already does (L1).
4. **A pair needs the same kind at the same word offset, and kind is a CHANGED field: accepted.** A date that replaces an amount at the same place is a removal and an addition. Kind can then differ only in a table-cell pair. Condition: no difference or percentage across kinds (B6).
5. **Two held sides give the 404: accepted.** One answer, and LIMITS says it. A 400 for a curator would leak nothing, but it is not needed.
6. **Unreadable Domain KG statements dropped, counts and hash recomputed: accepted, and it leaks nothing today.** The ordinals are renumbered and the counts and hash are over the shown items only. The stored hash goes only to the audit. Today the filter never fires: `DiffViewers` shows every KG to every reader who is not blocked (ruling 8). If a per-KG rule ever arrives, `coarse` becomes a hint, because a hidden class's labelling overflow sets it for everyone (L3).
7. **Budgets fixed in code (50M LCS steps, 4M overlaps, 2M word steps a pair): accepted.** They count steps, not time, so the same input takes the same path on every node, and LIMITS states them. Changing one is a new `algo` name. The two caps of the contract (20,000 and 2,000) and `TOO_LARGE` at 100,000 are intact.
8. **Domain KGs shown unless blocked: accepted.** The schema says a slice is "admitted to a reader exactly as that Edition's own graph is", and both Editions are already required. The built-in slices are readable the same way, but see L2.
9. **A side given as an instant takes an as-of place: accepted.** It is the Time Machine's rule, and the 429 does not depend on the target.
10. **The 202 `{state, jobId, sentence}` cannot reveal a hidden Edition.** Both sides are resolved for this caller before `edition_diffs` is read at all (`DiffReader.java:160-183`), so a caller who cannot read a side gets the 404 whether or not a job exists. `jobId` is the diff's random id and opens nothing.
11. **The follower's previous Edition skips shredded ones: accepted.** The other choice is no diff at all. It should also skip an Edition that is not readable now (L4).
12. **The job's FAILED audit line is `diff.compute` with the diff id only: accepted.** `edition.diff` is the read's line.

### BLOCKING

- **B1. `SideReader.java:99`.** `SELECT DISTINCT b.version_iri ... ORDER BY 1 COLLATE "C"` fails on PostgreSQL: `1 COLLATE "C"` is an expression, not a column position ("collations are not supported by type integer"). Every `SideReader.read` fails, so every diff does. *Fix:* `SELECT DISTINCT b.version_iri COLLATE "C" AS v ... ORDER BY v`, or sort in Java.
- **B2. `TripleDiff.java:246-273` (`refine`), `:218`.** A blank node's label depends on how many refinement rounds the whole graph class took, because every round re-mixes every colour. A new blank node anywhere changes the round count, so every unchanged blank-node statement in that class shows as REMOVED and ADDED, is not `coarse`, and ripples (`DiffItem.ripples`). Example: side a has `_:b1 p X`; side b adds `_:b2 q Y`; `_:b1` gets one round on a and two on b. A handful of identical leaf blank nodes also costs k! and spends the 100,000 steps. *Fix:* label each connected blank-node component alone, with the step count still per graph, so an untouched component keeps its labels; add the example as a test.
- **B3. `DiffReader.java:626-631`, `:639-648`.** An Edition by number is tested only at the instants it began to be shown (commit, effective, publish, release, window change) against the caller's card then. A reader granted after the current Edition was published gets the 404 for the current Edition, which they can read now. A reader granted while Edition N was current can never name N, though `from=<instant>` gives it. *Fix:* the card `reader_edition` gives now needs only the scope now; for an earlier one, also test the end of each shown stretch (just before the next Edition took over).
- **B4. `DiffReader.java:186-190`, `:464`, `:495`; `DiffFollower.java:142`.** A stored diff is never worked out again when a tier is run on the same card. Tier 3 runs after publish (S10 contract line 43), the follower asks within a second of PUBLISHED, and a finished diff never changes, so the publish pair never holds Tier 3's facts or triples. `PgFacts.write` deletes and rewrites (card, tier), so a stored `(tier, ordinal)` can name another fact, shown without a check. A quad is labelled straight from `rdf_terms` without a check that it is still a statement of the Edition, so it is not read through the Edition. This also breaks "the same `diff_sha256` on every run". *Fix:* store a fingerprint of each side's readings on `edition_diffs` (foundation lane: facts' (tier, ordinal, extractor) and the graphs' ids and current counts); `DiffReader` and `DiffJob` treat a mismatch as not stored, delete the row and work it out again; `DiffReader.side` answers `found: false` for a quad not among the side's current quads.
- **B5. `SideReader.java:121-128`, `DiffJob.java:92-95`.** Any `RuntimeException` from the unsealer is read as a shred. In the job it ends the work as DONE and leaves the diff PENDING, so the pair answers 202 for ever and its ripple never runs. In the read door it gives a 404 and a DENIED line for a passing key failure. *Fix:* `Gone` only when `DiffJob.shredded` says so; anything else is thrown, so the job retries and then FAILS and the door answers FAILED.
- **B6. `DiffReader.java:531-535`.** `difference` and `percent` are given when unit and currency are equal even if the kinds differ (an AMOUNT against a PERCENT in one table cell) (ruling 4). *Fix:* return when `!a.kind().equals(b.kind())`.

### LATER

- **L1. `SemanticDiff1.java:59`.** Triples are EXTRACTOR whenever the text is unchanged, with no test that an extractor moved (ruling 3). *Fix:* EXTRACTOR only when the sides' extractor sets differ; otherwise CONTENT. Owed before s16-ripple merges.
- **L2. `SideReader.java:87`.** The built-in slice `urn:kg:facts/<card>` is compared as triples, so every changed number appears again in the triples section and can ripple twice. *Fix:* leave `urn:kg:facts/%` out of the side's quads; `mentions` and `tier3` stay. Owed before s16-ripple merges.
- **L3. `DiffReader.java:280`, `suci-app/DiffViewers.java:70`.** `coarse` is one flag for the whole diff (ruling 6). *Fix:* if a per-KG read rule is ever built, record which graph classes went coarse and show a KG's only to its readers.
- **L4. `DiffFollower.java:142-144`.** The previous Edition may be one quarantined since, which no reader can name. The publish pair is then against an Edition nobody reads, and on a RELEASED row of an older Edition the pair (released, next) is not asked for. *Fix:* `AND edition_readable(p.card_id, now())`; on RELEASED also ask for the next readable Edition against this one. Owed before s16-ripple merges.
- **L5. `DiffReader.java:132`.** "There is no volume X." is a new sentence; every other door says "There is no node X.". Inside this door all cases are byte-identical (one `deny`). *Fix:* use the shared sentence, or state in the API notes that this door has its own. LIMITS' "by the same reads" holds for a hidden and a missing Volume only; a hidden side takes other reads than a missing one, so say so.
- **L6. `NumberPairs.java:150-172`.** When the two sides' preferred tiers differ (Tier 1 on a, only Tier 2 on b), a's Tier 2 fact is listed REMOVED under the pair although b's Tier 2 fact is the pair's other side. *Fix:* line the tiers up across lead and under before comparing.
- **L7. `DiffReader.java:264-275`, `:342`.** Every page reads and unseals both Editions whole, and may run Myers on up to 1,000 pairs. *Fix:* read only the passages, facts and terms the page names. Recorded, not gating.
- **L8. `DiffReader.java:199-216`, `suci-app/DiffConfiguration.java:45`.** Any reader can have any pair of a Volume stored for good (N² pairs) and each first ask may hold an inline thread for 10 s; the pool's queue has no bound. *Fix:* a per-reader bound like the as-of places, and an expiry for pairs nobody asked for again.
- **L9. `TripleDiff.java:345`.** The labels come from a 64-bit mix without a key; a crafted graph could make two different blank nodes equal and hide a change from the diff. *Fix:* SHA-256 cut to 64 bits, or a LIMITS line.
- **L10. `suci-app/ShaclSingleValued.java:80`.** It takes a second connection while `SideReader.terms` holds one. *Fix:* pass the caller's connection.

### Checked and found sound (by reading)

- **Compile:** no error found in the 20 main files. The record patterns, the sealed switches with `case null`, the lambdas' names and captures, and the calls into `ReaderSql`, `OutboxCursor`, `PgCluster`, `AsOfScope`, `AsOfAccess`, `Authority`, `GraphScopes`, `Envelope`, `IndexStep.aad` and Jena all match their signatures. The tests were only skimmed.
- **References only:** `DiffStore` writes sections, ordinals, kinds, causes, tiers, hashes and four ids. The audit detail is two card ids, the algorithm and the stored hash. The job's line is the diff id, `work_queue.error` is a fixed sentence, and no `toString` or log line carries text.
- **One 404:** hidden, missing, not a Volume, no `edition.compare`, a missing or hidden side, a held side for a non-curator, two held sides, shredded before or during the read all go through `deny` with one sentence. A hidden and a missing Volume take the same one read.
- **Determinism:** no clock, model, setting or unordered iteration reaches the items or the hash. The 10 s bound only decides who works a pair out. `(b, a)` is the mirror of `(a, b)`.
- **Audit:** `edition.diff` is ALLOWED, DENIED or FAILED only, and a read that cannot be audited is not answered.
- **Errors:** every sentence is one sentence.
- **Follower:** after the publish, under its lease and fence, idempotent, as the Shelves matcher.
- **Agents:** `compare` and `curate` go through `Authority.holds`, which meets every person behind an agent; `then` is the S14 card.
