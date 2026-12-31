# Sprint 16 contract: Semantic Diff (text, triples, numbers) and Impact Ripple with owner tasks; side lane GIN-first words

This is Fable's analysis, drafted two sprints ahead (2026-12-30). The lead reconciles it with Opus's before any coding. It was read against main at `f350107` (schema 0.25.0) and the S13, S14 and S15 contracts; S14 and S15 are not on main yet. Every figure here is the design's estimate until a run measures it.

It covers the sprint plan's rows **"S16"** (F-DIFF-01, F-TRU-05) and **"S16 (side lane)"** (GIN-first words for carved scopes; the 10M rerun, which gates nothing).

S16 builds on:
- S9/S10: Edition graphs, Domain KGs and their routing, `facts`, `ReaderSql`, `reader_edition`, the tiers and their extractor fingerprints;
- S11: passages (`catalog_chunks`, `chunk_sha256`), the search routes and their leakage gate;
- S12: `publication_log` and the change feed, model cards;
- S13: Shelves, pins, the matcher that follows `publication_log`, leakage v7's timing judgement (`V7Timing`);
- S14: `AsOfScope`, the rule for re-reading an old answer, `librarian_answers` and `librarian_answer_passages`;
- S15: nothing. S16 does not touch the vector columns or `suci-hosted`.

Builders follow [Builder_Rules.md](Builder_Rules.md).

**Rule for the whole sprint: a diff is two reads, and a ripple tells nobody about a document they cannot read.** A diff shows a reader only what they could have read by opening both Editions. A ripple gives a task to an owner about their own document, names the changed source only to someone who can read it, and never tells the publisher how many documents they cannot see depend on theirs. Neither feature is a new door: both go through `reader_edition` and the reader's scope now.

**Cut line.** S13, S14 and S15 finish first. S16 is then cut in this order:
1. the Hold Shelf preview (a ripple worked out for a held Edition, shown to its curator, making no task);
2. the MCP tool `compare_editions` (the REST door stays; the plan gives MCP to S20);
3. the feed events `edition.rippled` and `answer.recalled` (the tasks and notices stay);
4. word-level marks inside a changed passage (the passage pair is shown whole, old beside new);
5. moved passages (a move is then shown as one removal and one addition);
6. the whole GIN-first side lane (§7): the route stays built, off and refused in production, as today.

These are never cut:
- both Editions readable, or one 404;
- no text in any stored diff or task row;
- the diff's determinism (no model, the same hash on every run);
- numbers first;
- a ripple that runs after the publish, never inside it;
- no dependent shown, counted or hinted to anyone who cannot read it;
- no task across a read boundary (§3);
- the stale-answer notice checked against the asker's scope now;
- shred removes a card's diffs, tasks' details and notices;
- leakage v10 and its timing judgement;
- every new script with its `.cmd` twin; no `/tmp`.

## Owner decisions (the defaults below hold until answered)
1. **Performance is recorded, not gating, in R2 and R3.** Decided by the owner. S16's gate is correctness, leakage and the affected tests; the one big test is at R3 close.
2. **Who owns a document.** Default: a Volume may name an owner (a person or a group), set by a curator there; with no owner named, its tasks belong to whoever holds `content.curate` at the Volume. No owner registry is imported in S16.
3. **A ripple does not cross a read boundary.** Default: when a dependent's owner cannot read the changed Edition, no task is made and the publisher is told nothing (§3). The price: a procedure that quotes a policy its owner cannot read stays stale until someone who reads both acts. Stated in LIMITS. The owner should accept this in words, because the user journey shows counts ("4 procedures", "17 earlier answers") that this rule shows only in part.
4. **Stale-answer recall is a notice, not a new answer.** Default: the asker is told, in one sentence, that an answer relied on a passage that has changed, with a link to the answer and to the diff. No answer is written again by the model in S16 (Answer Receipts are S19; S14 gave the Librarian no memory).
5. **No e-mail.** Default: tasks and notices live in the console (`/tasks`). Outbound mail is a later decision.
6. **One hop.** Default: a ripple reaches direct dependents only. Dependents of dependents are R4, with Contradiction Radar.
7. **No migration.** One schema file. An installation built before S16 is rebuilt from it.

## 0. Foundation (Opus, first, alone). Schema: S15's close → next minor
S15 is forecast to close at 0.27.0, so S16 is forecast to be **0.28.0**. The foundation lane takes whatever S15 really closed at and steps one minor. It is the sole editor of the schema file, the `pom.xml`, `ServerConfiguration` and the sitemap; the side lane's index change (§7) goes through it.

**Tables**
- `edition_diffs` (`diff_id`, `volume_node_id`, `card_a`, `card_b`, `algo` (`semantic-diff-1`), `state PENDING|DONE|FAILED|TOO_LARGE`, `diff_sha256`, `counts` JSONB, `coarse`, `computed_at`); unique on (`card_a`, `card_b`, `algo`).
- `edition_diff_items` (`diff_id`, `section NUMBERS|TRIPLES|TEXT`, `ordinal`, `kind ADDED|REMOVED|CHANGED|MOVED`, `cause CONTENT|EXTRACTOR`, `a_ref`, `b_ref`): references only. A reference is a fact key (`card_id, tier, ordinal`), a quad's term ids, or a passage ordinal with its `chunk_sha256`. **No text, no value, no label.**
- `volume_owners` (`node_id`, `principal_id` or `group_id`, bitemporal, `change_id`).
- `ripple_runs` (`run_id`, `card_id`, `previous_card_id`, `diff_id`, `log_position`, `state PENDING|RUNNING|DONE|FAILED`, `truncated`, `withheld` (a count), `started_at`, `finished_at`); unique on `card_id`.
- `tasks` (`task_id`, `kind`, `node_id` (the document the task is about), `assignee_principal`, `assignee_group`, `by_permission`, `state OPEN|DONE|DISMISSED`, `source_run`, `source_card`, `detail` JSONB of references, `created_at`, `closed_by`, `closed_at`, `note_enc`). One open task per (`node_id`, source Volume, `kind`): a later ripple replaces its references. S17's workflow reuses this table; S16 owns only the `ripple.*` kinds.
- `answer_notices` (`answer_id`, `run_id`, `state NEW|SEEN`, `created_at`).

**Access**
- Permissions: `edition.compare` (every role that reads; the `agent` role too, cut by its intersection scope), `task.work` (writer, curator), `ripple.oversee` (compliance-officer, system-admin: sees `ripple_runs` whole, counts included).
- `volume.owner.set`: applied at once by a curator at the Volume; audited. No maker-checker (it grants nothing: an owner still needs `content.curate` or a read to see a task).
- `work_queue` kinds `diff.compute` and `ripple.run`.

**Shred.** A shred of a card deletes every `edition_diffs` row it is in with its items, the `detail` and `note_enc` of every task whose `source_card` it is (the task closes as DISMISSED with one sentence), and its `answer_notices`. *Reason:* `chunk_sha256` of shredded text is a fingerprint of it.

## 1. The diff (s16-diff, Opus; Fable owns the pairing rules and gates)
**What is compared.** Two Editions of one Volume. Not two Volumes, not a Shelf at two instants (deferred).

**Determinism.** `semantic-diff-1` is pure Java with no model and no setting that changes its result. The same pair gives the same `diff_sha256` on every run and every node (the R2 rule for Tier 1 and Tier 2, kept). A change to the algorithm is a new `algo` name, and old rows are worked out again on demand.

**Numbers** (shown first, F-KNW-02). From `facts` of both cards.
- Pairing, in this order, each fact used once:
  1. the same (`subject_iri`, `concept_iri`, `kind`) when that key is whole and names one fact in each Edition;
  2. the same table cell (`table_ref`) when the text diff aligned the table's passage;
  3. spans that lie in an aligned passage pair at the same word offset after the word diff;
  4. what is left is ADDED or REMOVED.
- CHANGED when any of `op`, `value`, `value_hi`, `value_date`, `unit_ucum`, `currency`, `as_of` differs. A difference and a percentage are given only when unit and currency are equal: **no conversion, ever**.
- When several tiers state one fact, the tier S10's precedence prefers stands for it; the others are listed under it.
- `cause EXTRACTOR` when the passage's `chunk_sha256` is the same in both Editions and only the extractor's fingerprint moved: the document did not change, the reading of it did. Such items are shown apart and start no ripple.

**Triples.** The Edition graph of each card.
- Set difference over (subject, predicate, object) after the terms are compared by value. A predicate the ontology limits to one value (`maxCount 1`) with a new object is CHANGED; otherwise ADDED and REMOVED.
- Blank nodes are compared after canonical labelling (RDFC-1.0), with a work bound of 100,000 steps a graph. Past it, the blank-node parts are reported as replaced and the diff is `coarse`. *Reason:* the labelling can blow up on adversarial graphs, and a diff must end.
- Grouped by subject, with each triple's span into the text.
- A Domain KG's gain or loss from routing is shown only for Domain KGs the reader can read, through `GraphScope` as today.
- When the two Editions were validated against different ontology versions, the diff says so in one line and compares the triples as stored.

**Text.** Passages, by `chunk_sha256`.
- Equal hashes align first (longest common subsequence over the two hash sequences). An equal hash outside it is MOVED.
- An unmatched run is paired old to new when the word overlap (Jaccard over word 3-shingles) is at least 0.5: CHANGED, with word-level marks (Myers). The rest is ADDED or REMOVED.
- Caps: 20,000 passages an Edition and 2,000 changed pairs with word marks. Past them the diff is passage-level only and says `coarse`. Past 100,000 passages it is `TOO_LARGE`, with one sentence.

**When it is worked out.** At publish, a `diff.compute` job makes the pair (previous, new). Any other pair is worked out when first asked for: inside 10 s it answers, otherwise 202 and a job. Stored rows hold references; the text, values and labels are read from the two Editions at read time through the doors that already exist, so a stored diff can show nothing a read of the Editions would not.

## 2. Who may read a diff (s16-diff; Fable gates)
- **Both Editions, by the as-of rule of S14.** The reader must be able to read each Edition now (`reader_edition`, the scope now, visibility windows, withdrawals). If either fails, the answer is the 404 of a missing Volume, word for word and by the same reads (`visibleNow`-style parity, as S13 review item 2).
- **Instants.** `from` and `to` are Edition numbers or instants; an instant resolves through `reader_edition` to the Edition that reader would have been given.
- **A held Edition** (on the Hold Shelf, not published) may be one side only for a caller who holds `content.curate` at the Volume. For anyone else it does not exist.
- **Sealed and personal-data Editions** are compared in the server like any read of them; nothing more is stored than for any other pair.
- **Counts inside a diff** (12 numbers changed, 40 passages added) are shown: they describe two documents the reader has open.
- **Agents.** An agent sees a diff only when every person behind it could (S13's intersection). It owns no task and gets no notice.
- **Audit:** `edition.diff` with both card ids, the algorithm and `diff_sha256`; ALLOWED, DENIED or FAILED. Never text.

## 3. Impact Ripple (s16-ripple, Opus; Fable owns the boundary rule and gates)
**When.** A ripple follows `publication_log`, as the S13 matcher does: by position, idempotent, one run for each published Edition that has a previous one. The publish transaction does nothing new, so the time to publish cannot follow who depends on the document. A first Edition makes no ripple. Withdrawals, quarantines and shreds ripple in S17, with retention.

**What counts as changed.** The diff's NUMBERS and TRIPLES items that are CHANGED or REMOVED with `cause CONTENT`. Additions and extractor-only changes start nothing.

**Dependents, one hop** (owner decision 6), current Editions only:
1. **Quoting facts.** Another Volume's fact with the same `concept_iri` (and `subject_iri` when both have one), kind, unit and currency, whose value equals the **old** value. A changed fact with no concept ripples nothing; LIMITS says so.
2. **Citations.** Another Volume's Edition graph with a triple whose object is the changed Volume, or an entity the new Edition no longer states.
3. **Pins.** A Shelf member pinned to the previous Edition. Members that follow the newest Edition need nothing.
4. **Answers.** A `librarian_answers` row with a `used` passage of the previous card whose `chunk_sha256` is not in the new Edition.

Controls of the obligations graph and Answer Receipts are R4 and S19.

**The boundary rule.** An edge from a dependent to the source counts only when the dependent's owner, or failing an owner at least one holder of `content.curate` there, can read the new Edition of the source now. A holder of `system-admin` does not count as such a curator: its reach is privileged, not a duty to curate.
- Counted edges become tasks (kinds `ripple.quote`, `ripple.citation`, `ripple.pin`), each about the dependent document, each with references to the diff items behind it.
- Edges that do not count are **not stored**. `ripple_runs.withheld` keeps their number, and only `ripple.oversee` reads it.
- **The publisher** sees, on the Edition's page, the dependents they can read themselves, by the ordinary read of `tasks` cut to their scope. No total, no "and N more", no finished time.
- *Reason:* a wall between two desks is broken as surely by "something you quote has changed" as by the new figure itself.

**Tasks.**
- A task is read through the reader's scope now: it is shown only to someone who can read its document and is its owner, a member of its owning group, or a holder of `task.work` with `content.curate` there. Otherwise it is the 404 of a missing task.
- Its text is made at read time from the references: the document's own passage, and the source's old and new value **only if** this reader can read both Editions of the source; if they can read the new one only, the new value alone.
- `DONE` and `DISMISSED` take one sentence of note, sealed. Closing is audited as `task.close`.
- All tasks of a run are written in one transaction at its end. *Reason:* a half-written run would show its order, and the order is by node id, hidden ones included.
- Cap: 5,000 counted edges a run. Past it the run is `truncated`; `ripple.oversee` sees that, and LIMITS states it.

**Stale-answer notices** (owner decision 4). One `answer_notices` row per affected answer. When the asker opens `/tasks`, each notice is checked as S14 checks an old answer: every `used` passage against the asker's scope now. If the check fails, the notice is not shown and nothing says it exists. The sentence: "An answer you received on <date> relied on a passage that has since changed."

**Audit:** `ripple.run` (the run's id, the card, counts of tasks by kind; never the withheld count, which lives only in the row), `task.close`, `volume.owner.set`; ALLOWED, DENIED or FAILED.

## 4. Limits stated, not hidden (LIMITS in the same merge)
- **When a run's tasks appear** follows the queue and the number of dependents, hidden ones included. It is a lag of seconds on a shared queue, like the S13 matcher's; it is measured (§6 timing probe 4) and stated, not gated.
- **No task across a read boundary** (owner decision 3).
- **Facts without a concept** ripple nothing; facts in different units or currencies are never called equal.
- **`coarse` and `TOO_LARGE` diffs**, with their caps.
- **One hop.**
- **A diff after a re-extraction** shows extractor-only changes apart; they are not the document's changes.

## 5. API and console (s16-console, Sonnet)
- `GET /api/v1/editions/diff?volume=<call number>&from=&to=` (Edition numbers or instants; `section=`, a cursor; 202 with a job id when it is still being worked out).
- `GET /api/v1/tasks?state=` (the caller's own, by the rule of §3), `POST /api/v1/tasks/{id}/close`, `GET /api/v1/notices`, `POST /api/v1/notices/{answerId}/seen`.
- `PUT /api/v1/volumes/{id}/owner`.
- `GET /api/v1/ripples/{cardId}` for `ripple.oversee` only; anyone else gets the 404 of a missing run.
- Console: "Compare" on a document and on the Time Machine scrubber (numbers, then triples, then text, old beside new); `/tasks`; the Edition page's "Affected documents you can read".
- Errors are one sentence. `CONFIGURATION.md`, `LIMITS.md` and `WINDOWS.md` are updated in the same merge.

## 6. Proof (s16-leakage: Fable designs, Opus builds)
**Leakage v10**, with 0 findings and a planted-leak control in every family. S13 took v7, S14 v8, S15 v9. New probes:
- a diff with one side hidden, withdrawn, shredded, not yet effective, or held, against a missing Volume: one 404, one sentence, for a reader, a curator elsewhere and an agent;
- `edition_diffs`, `edition_diff_items`, `tasks.detail` and every audit line searched for passage text, values and labels: none;
- a diff asked by instants that resolve to an Edition the reader could not read then, or may not read now;
- a Domain KG the reader cannot read: its routing changes in no diff;
- the publisher's page with 1,000 hidden dependents against none: byte-equal;
- a task and a notice read by a principal who lost the read of the document since: the 404 of a missing task, and no notice;
- a task's text for an owner who reads the new Edition but not the old: no old value;
- an edge across a boundary: no task, no row, no audit line with the dependent's id; `withheld` invisible without `ripple.oversee`;
- `GET /api/v1/ripples/{cardId}` without the permission, on a real run against a missing one;
- shred of either card: no diff item, task detail or notice left, on PostgreSQL and in the lake;
- an agent: no task, no notice, a diff only inside its intersection;
- a planted leak on purpose (the boundary rule switched off in the test), which the suite must catch.

**Timing**, judged as S13's v7 does (`V7Timing`: two copied worlds, interleaved, the order-balanced paired shift two-sided within max(0.5 ms, 2%), its bootstrap interval, K-S beside it). Probes:
1. a diff request with one side hidden against a missing Volume;
2. reading a diff of a document that 10,000 hidden documents quote, against none;
3. `GET /api/v1/tasks` for an owner with 10,000 withheld edges around their documents, against none;
4. recorded only: the time from publish to the first visible task with 10,000 hidden dependents against none (§4);
5. the publish call itself with 10,000 hidden dependents against none.

**Correctness.**
- The Test Strategy's case: Market Risk Limits Policy @4 → @5, VaR EUR 12m → 10m, two procedures quoting 12m: the diff shows the number first; two `ripple.quote` tasks reach the two owners; a third procedure behind a wall gets none and raises `withheld` by one.
- `diff_sha256` equal over 20 runs and two nodes; the diff of (a, b) is the mirror of (b, a).
- A ripple job killed 20 times at random leaves the same tasks as a clean run, each once.
- A re-extraction with a new Tier 2 fingerprint and unchanged text: extractor-only items, no ripple.
- A pin to @4 when @5 is published: one `ripple.pin` task for the Shelf's editors.
- A notice for an answer that used a changed passage; none for one that used an unchanged passage of the same Edition.

**Evidence for done.** The affected test classes green on Linux, and the `suci-diff` and `suci-ripple` modules green on Windows; leakage v10 PASS, or SHARED under ruling 6. Figures (diff time by size, ripple lag) are recorded in LIMITS and gate nothing. No full `verify` is asked of S16: it is part of the R3 final test.

## 7. Side lane: GIN-first words for carved scopes (s16-ginfirst, Opus; Fable gates); the 10M rerun
- **The change.** Term postings keyed by scope: `GIN (lang_group, scope_key, lex_terms)` read with the reader's cover keys in the index condition, so a carved reader's scan touches the postings of its own Stacks only. Its cost then follows what the reader may read, not the term's matches in the whole Library.
- **Proof.** The plan-shape test (no posting of another scope read), and v10 timing probes on that route alone: hidden-heavy against empty at 100,000 passages, the size at which S12 measured 3.7 ms against the 0.5 ms gate.
- **Turning it on.** `suci.search.words-gin-first` stops being refused in production only with every one of its timing probes CLEAN. SHARED does not count for this route (ruling 7). Without that it merges built and off, exactly as today.
- **The 10M in-memory rerun** is run only if a quiet host with the memory for it exists. It gates nothing. If it runs, its figures replace the stated limits in LIMITS; if not, LIMITS keeps "not shown at 10M".

## 8. Lanes (at most two builders at once)
| Lane | Model | Owns |
|---|---|---|
| s16-foundation (first, alone) | Opus | §0. Sole editor of schema, `pom.xml`, `ServerConfiguration`, sitemap; modules `suci-diff`, `suci-ripple` as signatures |
| s16-diff | Opus; Fable gate | `SemanticDiff`, `NumberPairs`, `TripleDiff`, `TextDiff`, `DiffJob`, `DiffReader` (§1, §2) |
| s16-ripple | Opus; Fable gate | `RippleMatcher`, `Dependents`, `Boundary`, `Tasks`, `AnswerNotices`, `VolumeOwners` (§3) |
| s16-console | Sonnet | §5 endpoints and screens; the documents |
| s16-ginfirst (side) | Opus; Fable gate | §7; its index through the foundation |
| s16-leakage | Fable designs, Opus builds | v10, the timing probes, the correctness cases |
| s16-gate (last) | Fable | — |

**Order:** foundation → diff → ripple ∥ console → leakage → gate. `s16-ginfirst` runs beside any of them once the foundation has merged. Each lane merges when its affected tests pass and Fable has reviewed it.

**Risks.**
- Pairing numbers is the heart of it. A wrong pair shows a change that did not happen, and a ripple then sends owners after nothing. The exam set for pairing (200 Edition pairs with known changes, Haiku-generated, Fable-checked) is built before the pairing code.
- The boundary rule will be felt as tasks that "should" exist and do not. The oversight count is the only sign; the pilot bank must be told before it finds out.
- Quoting facts match on equality of value. Two unrelated limits of EUR 10m with the same concept will both be flagged. The concept and subject keys limit it; the rate of false tasks is measured on the exam set and recorded.
- Canonical labelling of blank nodes is bounded, so some diffs will be `coarse`. If Edition graphs hold many blank nodes, the extractors should mint IRIs instead; that is an S10 change, not an S16 one.
- S14's answer tables are not on main. If S14 closes without `librarian_answer_passages.chunk_sha256`, notices cannot be exact and move to S19.
- The machine is shared. Under ruling 6 a sprint can close on SHARED; the quiet run is still owed before the pilot bank.

**Deferred.**
- two Volumes compared; a Shelf at two instants; ontology Editions compared with a migration plan;
- ripples from withdrawal, quarantine and shred (S17); dependents of dependents, Contradiction Radar (R4);
- controls and obligations in a ripple (R4); receipts (S19); a corrected answer written again (S19 or later);
- e-mail and chat notifications; due dates and escalation (S17's workflow);
- unit and currency conversion in a diff;
- the Lens shelf bitmap (ruling 8).

## Rulings on the open questions (Fable, as design lead)
The owner pre-approved decisions that Fable agrees with. Rulings 2 and 3 are the ones the owner should hear in words.

1. **The stored diff holds references, never text.** Text, values and labels are read from the two Editions at read time.
   - *Reason:* a table of differences is a second copy of sealed content with its own access rule to get wrong. With references only, the worst a bug in the diff's access check can show is ordinals and hashes, and shred has one more table to clear, not one more copy to find.
   - *Rejected:* a sealed diff blob per pair (a second key path, a second shred path).
2. **No task across a read boundary, and the publisher is told nothing of it** (owner decision 3). The withheld count is for `ripple.oversee` alone.
   - *Rejected:* a task with the values left out (it still signals across a wall); a count for the publisher (it tells them hidden documents quote theirs).
3. **Stale-answer recall is a notice in S16.** A corrected answer needs the Librarian to answer again as the asker, at a time the asker did not ask; that belongs with receipts (S19).
4. **The diff uses no model.** Tier 3 facts and triples are compared like any others, but nothing in the comparison calls an LLM. *Reason:* determinism, and no question of what a model saw.
5. **Owners are optional, and a task falls back to `content.curate`.** No fan-out rows: who sees a task is worked out at read time from scope, so a revoke takes effect at once.
6. **Closing a sprint on SHARED, tightened from S13.** A SHARED leakage run may close S16 only if: no finding; every probe that is not a timing probe clean; every family's control fired; the planted shift of **twice the gate** found in the same run (S13 review, s13-leakage item 3); and every one-sided SHARED probe has its own line in LIMITS or a fix. The verdict is read from the one verdict file (s13-leakage item 1). Otherwise the run is VOID. The quiet run stays owed before the pilot bank (S18).
7. **GIN-first needs CLEAN.** A route that has already failed the timing gate once is not turned on by a run that could not judge it.
8. **The Lens shelf bitmap stays deferred** (S15 ruling 5 sent it here if the S14 canvas bench missed its target). Performance gates nothing in R3 by the owner's decision, so a missed target is a LIMITS line, and the bitmap is R4.
9. **Sprint gate.** S16 closes on: leakage v10 (PASS, or SHARED under ruling 6); the correctness cases of §6; the affected tests on Linux and the two new modules on Windows. Diff time, ripple lag, GIN-first and 10M figures are recorded. The full `verify` and the big test are the R3 close's.
10. **Schema number.** 0.28.0 is the forecast; the foundation takes S15's real closing version and steps one minor. `tasks` is made general here so S17's workflow adds kinds, not a table.
