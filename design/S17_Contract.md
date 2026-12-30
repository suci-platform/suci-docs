# Sprint 17 contract: retention, legal hold, disposition certificates, the erasure workflow, DSAR search, review workflow, information walls, break-glass

This is Fable's analysis, drafted ahead (2026-12-30). The lead reconciles it with Opus's before any coding. It was read against main at `f350107` (schema 0.25.0) and the S13 to S16 contracts; S14, S15 and S16 are not on main yet. Nothing was built or run for it.

It covers the sprint plan's row **"S17"** (F-RM-01..03, F-PRIV-01 workflow, F-PRIV-02, F-WF-01, F-SEC-04, F-SEC-09). Attestation campaigns and access recertification (F-WF-02, F-SEC-10, F-RBAC-07) are already carried to R4 by the plan.

S17 builds on:
- R1: `admin_changes` (maker-checker), `library_acl_history` (ALLOW and DENY, bitemporal), `edition_keys` and `key.shred`, the permissions `wall.manage`, `retention.manage`, `hold.manage`, `keys.manage` and the roles `compliance-officer` and `key-custodian`, all seeded and so far unused or thin;
- S8: the Hold Shelf (`hold_shelf`) and the publication rule (a held Edition is never shown);
- S10 to S12: `edition_events` with `HELD`, `UNHELD` and `SHREDDED`, the shred of every derived copy, `publication_log`, the feed;
- S11: the scope cover (`ScopeDocs`), the stored terms (`lex_terms`) that a search reads;
- S13: Shelves and the matcher that follows `publication_log`;
- S14: `AsOfScope` (then and now), `librarian_answers`;
- S16: `tasks`, `volume_owners`, the ripple and its boundary rule, `ripple.oversee`.

Builders follow [Builder_Rules.md](Builder_Rules.md).

**Rule for the whole sprint: a wall only takes away; a hold only keeps; and the two doors that add (break-glass and a wall crossing) are ordinary grants with a reason, a second person, an end and a review.** No feature of S17 reads content by a path of its own. A wall is part of the reader's scope, so every door built since S9 obeys it without knowing it exists. Break-glass and a crossing change the scope for a time and then stop, at read time. A DSAR finds where a person is named and shows the words only to someone who could have read them anyway. Nothing is destroyed while a hold stands, and whoever decides a destruction is never the one who destroys.

**Cut line.** S13 to S16 finish first. S17 is then cut in this order:
1. due dates and escalation on tasks (S16 deferred them here; they go to R4 with recertification);
2. the periodic review of a policy by its owner (F-WF-03): a `review.due` task per Volume, to R4;
3. ripples from a withdrawal, a quarantine or a shred (S16 deferred them here): the dependents keep their old tasks, LIMITS says so;
4. event-based retention triggers (a period then counts from publication or supersession only);
5. holds by custodian, and the custodian's notice (holds by node, Volume and Edition stay);
6. workflow definitions beyond the built-in one (review, then approve);
7. DSAR hits in answers and the audit log, and the export bundle (passages, mentions, facts and triples stay);
8. the emergency mode of break-glass (approval first stays).

These are never cut:
- a hold beats retention, disposition, erasure and `key.shred`, judged in the transaction that destroys;
- the decider of a destruction is not its executor, and neither is the proposer;
- a wall is applied where scope is worked out, once, for every door;
- a crossing and a break-glass end at read time, with no sweep to wait for;
- break-glass and a crossing are granted by a second person and reviewed afterwards;
- no text, title or content hash in a certificate, a hold row, a DSAR hit or an audit line;
- DSAR text only through the reader's ordinary scope;
- shred removes a card's DSAR hits, disposition details and review notes;
- leakage v11 and its timing judgement;
- every new script with its `.cmd` twin; no `/tmp`.

## Owner decisions (the defaults below hold until answered)
1. **No bench before R3.** Decided by the owner (2026-12-30). S17's gate is correctness, leakage and the affected tests; every figure is recorded as "deferred".
2. **Who is behind a wall.** Default: a wall protects a set of nodes and names its insiders (people and groups). Everyone else is denied what is inside, whatever role or grant they hold, administrators and curators included. A wall between two desks is two walls.
3. **A crossing does not grant.** Default: a crossing lifts one wall for one person for at most 30 days (the ceiling is a setting, never over 90). The person still needs an ordinary grant to read.
4. **Break-glass needs a second person first.** Default: a grant of READ at one node for 4 hours (ceiling 24), approved by a `compliance-officer` before it opens. The emergency mode (opens at once, the review is then owed within one working day) is built and **off**. It does not cross a wall. The owner should say whether a bank's night shift needs the emergency mode on.
5. **A DSAR shows places across the bank, and words only inside the officer's own scope.** Default: in an approved case the privacy officer sees every place the subject is named (Call Number, Edition, kind), walls included; the words are shown only where that officer can read. Elsewhere a task goes to the document's owner. The owner should accept this in words: a privacy officer learns that a walled document exists and names the subject.
6. **Erasure is per Edition.** Default: no per-subject keys in R3. A subject is erased by shredding the Editions that name them, or by publishing a successor without the personal data and shredding the old Editions. Stated in LIMITS.
7. **Retention schedules are rows that name an ontology class.** Default: a schedule is a row (code, period, trigger, action, the citation it rests on), bound to a record class of the ontology or to a node; packs ship them. They are not evaluated as SHACL or SPARQL.
8. **Disposition is never automatic.** Default: a due Edition makes a review task; a person decides DESTROY or KEEP; a second approves; a key custodian destroys.
9. **A new role, `privacy-officer`.** Default: platform role with `dsar.manage` and `erasure.propose`, and no `content.read`.
10. **No migration.** One schema file. An installation built before S17 is rebuilt from it.

## 0. Foundation (Opus, first, alone). Schema: S16's close → next minor
S16 is forecast to close at 0.28.0, so S17 is forecast to be **0.29.0**. The foundation takes whatever S16 really closed at and steps one minor. It is the sole editor of the schema file, the `pom.xml`, `ServerConfiguration` and the sitemap. New module `suci-records` (the product document names it), as signatures.

**Tables**
- Walls: `walls` (`wall_id`, `code`, `state OPEN|CLOSED`, bitemporal, `change_id`); `wall_nodes` (`wall_id`, `node_id`, bitemporal); `wall_insiders` (`wall_id`, `principal_id` or `group_id`, bitemporal); `wall_crossings` (`crossing_id`, `wall_id`, `principal_id`, `reason_enc`, `valid_from`, `expires_at`, `change_id`, `reviewed_by`, `reviewed_at`, `outcome`).
- Break-glass: `break_glass_grants` (`grant_id`, `principal_id`, `node_id`, `reason_enc`, `mode APPROVED|EMERGENCY`, `opened_at`, `expires_at`, `closed_at`, `change_id`, `reviewed_by`, `reviewed_at`, `outcome JUSTIFIED|NOT_JUSTIFIED`, `note_enc`).
- Holds: `legal_matters` (`matter_id`, `code`, `title_enc`, `state OPEN|RELEASED`, `change_id`); `matter_scopes` (`matter_id`, `kind NODE|VOLUME|CARD|CUSTODIAN`, `ref`, bitemporal); `matter_custodians` (`matter_id`, `principal_id`, `notified_at`, `acknowledged_at`).
- Retention: `retention_schedules` (`schedule_id`, `code`, `record_class_iri`, `period` (ISO 8601), `trigger PUBLISHED|SUPERSEDED|EVENT`, `event_concept`, `action REVIEW|DESTROY`, `citation`, bitemporal, `change_id`); `retention_bindings` (`node_id`, `schedule_id`, bitemporal; the nearest binding up the tree rules); `retention_events` (`volume_node_id`, `event_concept`, `occurred_on`, `recorded_by`, `change_id`).
- Disposition: `disposition_items` (`item_id`, `card_id`, `schedule_id`, `due_on`, `state DUE|HELD|APPROVED|KEPT|DESTROYED|FAILED`, `decided_by`, `approved_by`, `destroyed_by`, `certificate_id`, `note_enc`); `erasure_requests` (`request_id`, `basis DSAR|RETENTION|ORDER`, `case_id`, `state PROPOSED|APPROVED|REFUSED_HOLD|DONE`, `change_id`) with `erasure_request_cards`; `destruction_certificates` (`certificate_id`, `body` canonical JSON, `body_sha256`, `signature`, `at`), append-only.
- DSAR: `dsar_cases` (`case_id`, `subject_enc` (the names and identifiers searched), `state PROPOSED|OPEN|SEARCHED|CLOSED`, `opened_by`, `change_id`, `expires_at`); `dsar_hits` (`case_id`, `card_id`, `kind PASSAGE|MENTION|FACT|TRIPLE|ANSWER|AUDIT`, `ref`, `review PENDING|INCLUDED|EXCLUDED`): references only, **no text**.
- Workflow: `workflow_definitions` (`definition_id`, `code`, `version`, `steps` JSONB, `sha256`, append-only); `workflow_bindings` (`node_id`, `definition_id`, bitemporal); `workflow_runs` (`run_id`, `card_id`, `definition_id`, `step`, `state OPEN|APPROVED|REJECTED|WITHDRAWN`). `hold_shelf` gains the reason `REVIEW`.
- `tasks` gains the kinds `review.step`, `disposition.review`, `hold.notice`, `dsar.review`, `breakglass.review`, `crossing.review`, and `due_at` (cut line 1 leaves it null).

**One function for "is it held".** `card_held(card_id)` answers from `matter_scopes` of OPEN matters (the card, its Volume, any node above it, its custodian), not from a list filled by a job. `HELD` and `UNHELD` in `edition_events` stay as the record for curators and the feed: `HELD` at the first matter that covers a card, `UNHELD` when the last one lets go. `PgEditionKeys.shred` calls `card_held` in its own transaction, in place of its read of the latest event. *Reason:* a matcher that lags would let a shred through.

**Access**
- Permissions: `wall.cross.approve` (compliance-officer), `breakglass.request` (admin, system-admin, auditor), `breakglass.approve` and `breakglass.review` (compliance-officer), `dsar.manage` and `erasure.propose` (privacy-officer), `disposition.decide` (holders of `retention.manage`), `workflow.manage` (admin at the node). `wall.manage`, `hold.manage`, `retention.manage` and `keys.manage` exist.
- Maker-checker kinds: `wall.open`, `wall.insider.add`, `wall.node.remove`, `wall.close`, `wall.cross`, `breakglass.open`, `matter.release`, `retention.schedule.set`, `retention.bind`, `disposition.approve`, `erasure.approve`, `dsar.open`, `workflow.bind`. `key.shred` exists.
- **What tightens applies at once; what loosens waits for a second person.** Adding a node to a wall, removing an insider, opening a matter, ending a crossing or a break-glass early: at once, audited. The reverse of each: proposed and approved.
- `work_queue` kinds `retention.sweep` (under the lease `retention-sweep`, already named in the schema), `dsar.search`, `disposition.destroy`. Cache epoch `walls`.

**Shred.** A shred of a card deletes its `dsar_hits`, the `note_enc` of its disposition items and review tasks, and its `workflow_runs` notes. Its `destruction_certificates` row, its `disposition_items` row and the matter rows stay: they are the proof.

## 1. Walls and crossings (s17-walls, Opus; Fable owns the scope rule and gates)
**Where.** One change, in the one place scope is made: the reader's allowed set becomes ALLOW − DENY − every node inside an OPEN wall the reader is not an insider of and holds no live crossing for. `ScopeDocs`, `GraphScope`, `ReaderSql`, `AsOfScope`, the feed's scope and the Shelves' per-reader membership take it from there. No door gets a wall check of its own. *Reason:* a check per door is a door forgotten.

**Rules.**
- A walled node is a missing node: the 404 of a missing Volume, word for word and by the same reads. A reader cannot tell a wall from no grant from nothing there.
- A wall overrides every role, curators and node administrators included. `wall.manage` manages a wall without being inside it.
- **As of.** S14's rule holds: then and now. A reader walled off today sees nothing of the inside at any instant. A crossing that has ended gives nothing afterwards, for the days it was live either.
- **A crossing** counts only while `now < expires_at`, read in the scope query. It is proposed by the person or their manager, approved by `wall.cross.approve` (never the person), carries a sealed reason, and makes a `crossing.review` task when it ends.
- **Who is an insider** is itself a secret. `wall_insiders` is read only with `wall.manage` or `audit.read`. An insider is not told who else is.
- **Agents.** Intersection, as S13: an agent is inside a wall only when every person behind it is. An agent gets no crossing.
- **What already exists when a wall goes up.** Nothing is copied or cleared, because nothing derived is stored per reader: Shelves, Domain KG reads, diffs, tasks, notices and old answers are all checked against scope now. A ripple edge across the new wall falls under S16's boundary rule from that moment.
- **The stated cost.** A wall turns a reader of every Library into a carved reader (the search routes of S11 for carved scopes, with their limits). LIMITS says so.
- Audit: `wall.open`, `wall.change`, `wall.cross`, `wall.cross.end`; ALLOWED, DENIED or FAILED. Never the reason's text.

## 2. Break-glass (s17-walls lane, after walls; Fable gates)
- **What it is.** A row that the scope query reads as an ALLOW of READ at one node while `opened_at ≤ now < expires_at` and it is not closed. Reads then go through the doors that exist. There is no administrator read path.
- **What it is not.** It does not cross a wall, lift a hold, open a shredded Edition, reach the Hold Shelf or give WRITE. An agent cannot ask for it. The local-password accounts for a lost identity provider are another thing and do not change.
- **Opening.** `breakglass.request` with a sealed reason and a node; approved by `breakglass.approve`, who is not the requester. EMERGENCY mode (owner decision 4, off): it opens at once, every `compliance-officer` gets a task in the same transaction, and a second emergency grant is refused while one is unreviewed.
- **Every read under it** is audited with the grant's id beside the ordinary line. A read the person could have made without the grant is not marked.
- **Review.** When it ends, a `breakglass.review` task lists the Call Numbers read under it (to a reviewer who is not the requester or the approver). The outcome is JUSTIFIED or NOT_JUSTIFIED with one sealed sentence. `ripple.oversee`'s screen gains the unreviewed grants and crossings.
- **Afterwards.** S14's rule again: the person cannot re-read, as of the grant's hours, what they read then. Their answers from the Librarian in those hours fail the scope-now check and are shown as S14 shows any answer whose support is gone.

## 3. Legal hold (s17-records, Opus; Fable gates the destroy path)
- **A matter** has scopes: a node (everything under it, Editions published later included), a Volume, one Edition, or a custodian (cut line 5: the Editions that person acquired and the Volumes they own under S16's `volume_owners`).
- **What a hold stops:** `key.shred`, disposition, erasure, and the expiry of the Librarian's sealed text for answers that used a held Edition. What it does not change: anything a reader sees (as today).
- **Judged where the destruction happens.** `card_held` in the destroying transaction, under the card's key row lock. A matter opened one instant before wins; one opened after finds the Edition already gone and says so in its own audit line.
- **Release** is maker-checker (`matter.release`). Opening is at once.
- **Notices.** A custodian gets a `hold.notice` task with the matter's code and the instruction to keep, and acknowledges it. It lists no document.
- **Who may know.** A matter is read with `hold.manage` or `audit.read`. A refused destruction says "refused: under legal hold" to the person who asked and names the matter's code only to a holder of `hold.manage`. Curators hear `held` and `unheld` on the feed, as since S12.

## 4. Retention and disposition (s17-records)
- **Which schedule.** An Edition's schedule is the one bound to its record class if the ontology gives it one, else the nearest binding up the tree, else none. With none, nothing is ever due. The choice is recorded on the item when it is made, with the schedule's version.
- **When due.** `due_on` = the trigger's date + the period: publication, supersession (the Edition stopped being the newest), or a recorded `retention_events` row for that Volume (cut line 4). Dates are days in the bank's stated time zone.
- **The sweep** runs under its lease with a fencing token, and only makes items and tasks: DUE, or HELD when `card_held`. It destroys nothing.
- **Review.** A `disposition.review` task goes to the Volume's owner or its curators. `disposition.decide` proposes DESTROY or KEEP (KEEP takes a new review date); a second person approves (`disposition.approve`).
- **Destruction.** An approved item is carried out by a holder of `keys.manage` who is neither of the two: the existing `key.shred`, which removes every derived copy as S10 to S16 defined it. A failure leaves the item FAILED and the key whole or gone, never half: the key's destruction is the commit point, and the clearing of copies is retried until it ends.
- **The newest Edition of a live Volume** is destroyed only with the Volume withdrawn in the same change. Otherwise readers would fall back to an older Edition by the publication rule.

## 5. The certificate of destruction (s17-records; Fable gates its content)
- One per destruction, written in the transaction that marks the item DESTROYED, signed as Editions are (ML-DSA-65 + Ed25519).
- **It holds:** the card id, the Call Number, the Edition number, the key id and the time its wrapped key was wiped, the schedule's code and citation or the erasure request's basis, the three people (decided, approved, destroyed), the count of derived rows removed by kind, and the instant.
- **It does not hold:** a title, any text, or any hash of the content. *Reason:* a hash of destroyed text lets anyone who has a copy prove what was destroyed, which is what the destruction was for (the feed's thin-event rule, S12).
- Read with `retention.manage` or `audit.read`. `suci-admin certificate verify` checks one offline.
- It certifies the key and Sūci's own copies. Backups, WAL archives and an external graph store's logs keep what they hold until their own retention ends: the certificate says so in one sentence, from LIMITS.

## 6. Erasure and DSAR (s17-privacy, Opus; Fable gates)
**DSAR search.**
- A case is proposed by `dsar.manage` with the subject's names and identifiers (sealed), approved by a second person, and lasts 30 days.
- The `dsar.search` job reads every Edition, whatever the officer may read: the stored terms of passages (exact words and phrases, every name form given), Tier 2 person mentions, facts, graph literals, and (cut line 7) answers asked by or audit lines about a subject who is a user. It writes `dsar_hits`: references.
- **No meaning search.** A vector neighbour is not evidence that a person is named, and a miss proves nothing. LIMITS states what a DSAR cannot find: scanned pages without text, a name spelled in a way not given, anything already shredded.
- **Reading a hit.** The officer sees the place. The words come from the ordinary passage read, so only inside the officer's scope. Outside it, a `dsar.review` task goes to the Volume's owner or curators, who mark the hit INCLUDED or EXCLUDED; they see the hit in their own document and the subject's identifiers, nothing of other hits.
- **Export** (cut line 7): the included passages the officer can read, with their Call Numbers, as a sealed bundle; passages reviewed by others are added by those reviewers.
- A case's page shows its own state and hits. It shows no time taken and no count of Editions read.

**Erasure.**
- `erasure.propose` names Editions (usually a case's included hits). A held Edition makes the request REFUSED_HOLD at once, with the sentence of §3.
- Approval by `compliance-officer`; destruction by `keys.manage`; a certificate each (§5).
- Erasing part of a document: a successor Edition without the personal data is published by its curator through the ordinary door, then the older Editions are shredded (owner decision 6). Time Machine then shows the Volume from the successor on; LIMITS says so.

## 7. Review workflow (s17-workflow, Sonnet; Fable reviews the publish path)
- **It rides the Hold Shelf.** An Edition acquired under a node with a workflow binding is held with reason `REVIEW` and is not published. The publication rule of S8 is untouched: readers see nothing until the release.
- **The built-in definition:** review, then approve; the author is neither; an agent and its sponsor count as one person. A definition is JSON of at most five steps, each a permission at the node and a count of people; no script, no condition language. Versioned and hashed; a run keeps the version it started on.
- Each step makes `review.step` tasks (S16's `tasks`). The last approval releases the Edition (`RELEASED`), so diff, ripple and the feed follow as for any publication.
- A rejection takes one sealed sentence and leaves the Edition held; the author sends a new Edition.
- The SHACL gate runs first. An Edition it held stays its own case and enters review only when a curator resolves it.

## 8. Limits stated, not hidden (LIMITS in the same merge)
- A wall makes whole-Library readers carved readers.
- A DSAR is a word and mention search (§6).
- Erasure is per Edition; backups and logs outlive a certificate (§5, §6).
- An Edition with no schedule is never due.
- Break-glass and crossings end at the read after their time; a page already open stays on the screen.
- Every figure (sweep time, DSAR search time by size, the cost of a wall on search) is "deferred".

## 9. API and console (s17-console, Sonnet)
- `/api/v1/walls` (and `/{id}/insiders`, `/{id}/nodes`, `/{id}/crossings`); `/api/v1/break-glass` (request, close, review); `/api/v1/holds` (matters, scopes, custodians) and `/api/v1/dispositions` (the product document's names); `/api/v1/retention/schedules`, `/bindings`, `/events`; `/api/v1/dsar/cases` (and `/{id}/hits`); `/api/v1/erasures`; `/api/v1/certificates/{id}`; `/api/v1/workflows`.
- A caller without the permission gets the 404 of a missing thing on every one of them, not 403.
- Console: `/governance` gains Walls, Holds, Retention, Disposition, Privacy; `/tasks` shows the new kinds; `/admin/approvals` shows the new changes; a banner while the reader is under break-glass or a crossing, with its end.
- Errors are one sentence. `CONFIGURATION.md`, `LIMITS.md` and `WINDOWS.md` are updated in the same merge.

## 10. Proof (s17-leakage: Fable designs, Opus builds)
**Leakage v11**, with 0 findings and a planted-leak control in every family. S16 took v10. New probes:
- **every door again, with a wall as the cause.** The pairs of v5 to v10 (search, graph, facts, feed, Shelves, the Librarian, as-of, diff, tasks, notices) run with the hidden side hidden by a wall, against a missing node: one 404, one sentence; for a curator and a node administrator of the walled node too;
- a wall put up after the fact: a Shelf member, an old answer, a stored diff, an open ripple task and a feed cursor that reached the inside before; none shows it after;
- a crossing one second before and after its end, and as of an instant inside it after it ended;
- an insider asking who else is inside; a walled reader asking whether a wall exists;
- break-glass: nothing before approval; READ only; not through a wall; not to a shredded or held-for-review Edition; every read carries the grant id; nothing after the end, as of or through the Librarian;
- an administrator with every administrative permission and no grant: no passage, no title, no count, by any door;
- a matter: its existence, code and scopes invisible without `hold.manage`; the refusal sentence the same whichever matter holds;
- certificates, `dsar_hits`, hold rows, disposition rows and every audit line searched for text, titles and content hashes: none;
- a DSAR: no hit's words outside the officer's scope; a `dsar.review` task shows its reviewer one document's hits only; a case read without `dsar.manage` against a missing case;
- shred: no DSAR hit or note left, on PostgreSQL and in the lake;
- an agent: no crossing, no break-glass, no DSAR, a wall by intersection;
- a planted leak on purpose (the wall left out of one door's scope in the test), which the suite must catch.

**Timing**, judged as `V7Timing` judges (two copied worlds, interleaved, the order-balanced paired shift within max(0.5 ms, 2%)). These are leakage probes, not benches; under a shared machine they close as S16 ruling 6 allows.
1. a read of a walled node against a missing one;
2. a search by an outsider with 10,000 walled passages that match, against none;
3. `GET /api/v1/tasks` and the publisher's page with a wall hiding 1,000 dependents, against none;
4. a destruction refused by a hold, by one matter against by three;
5. a DSAR case page with hits outside the officer's scope against none.

**Correctness.**
- A hold placed at a Wing, then: `key.shred`, an approved disposition and an approved erasure of an Edition under it are each refused; released, each succeeds.
- A matter opened and a shred started together, 50 times: either the shred finished first and the matter records it, or the shred is refused. Never a shredded Edition under an open matter that began before it.
- A schedule of 7 years from supersession: the item is due on the day and not the day before; a hold makes it HELD; KEEP moves the date.
- Destruction with one person in two of the three seats: refused, each pairing.
- A destruction killed 20 times at random ends DESTROYED with one certificate, or untouched.
- A certificate verifies offline; a changed byte does not.
- The Test Strategy's bank: a wall around Market Risk with the rates desk inside. The Credit analyst loses the Market Risk Limits Policy from search, Shelves and an old answer; the ripple from @4 → @5 to a Credit procedure makes no task and raises `withheld`.
- A DSAR for a person named in three Editions, one behind a wall: three hits; the officer reads two; a task reaches the third's owner.
- A workflow of two steps: the author cannot approve; the Edition shows only after the second approval; a rejection leaves readers on the old Edition.

**Evidence for done.** The affected test classes green on Linux, and `suci-records` and the wall tests of `suci-core` green on Windows; leakage v11 PASS, or SHARED under S16's ruling 6. No full `verify` is asked of S17: it is part of the R3 final test.

## 11. Lanes (at most two builders at once)
| Lane | Model | Owns |
|---|---|---|
| s17-foundation (first, alone) | Opus | §0. Sole editor of schema, `pom.xml`, `ServerConfiguration`, sitemap; `suci-records` as signatures; `card_held` |
| s17-walls | Opus; Fable gate | `Walls`, the scope change, `Crossings`, `BreakGlass` (§1, §2) |
| s17-records | Opus; Fable gate | `Matters`, `Retention`, `RetentionSweep`, `Disposition`, `Certificates` (§3 to §5) |
| s17-privacy | Opus; Fable gate | `DsarCases`, `DsarSearch`, `Erasures` (§6) |
| s17-workflow | Sonnet; Fable reviews | `Workflows`, the `REVIEW` hold, the new task kinds (§7) |
| s17-console | Sonnet | §9 endpoints and screens; the documents |
| s17-leakage | Fable designs, Opus builds | v11, the timing probes, the correctness cases |
| s17-gate (last) | Fable | — |

**Order:** foundation → walls ∥ records → privacy ∥ workflow → console ∥ leakage → gate. Each lane merges when its affected tests pass and Fable has reviewed it.

**Risks.**
- The scope change touches the query every door depends on. It lands alone, first, with leakage v5 to v10 run again before anything else builds on it.
- A wall makes carved readers of people who were whole-Library readers the day before. Search gets slower for them by S11's stated limits, with no bench to say by how much before R3 closes.
- S17 is two sprints of features. The cut line is expected to be used; items 1 to 3 should be assumed gone when the lanes start.
- Disposition destroys by design. A wrong `due_on` is a destroyed record: so no automatic destruction, three people, and the hold judged last.
- The pilot bank will ask for holds by custodian first (it is how litigation names things). If cut line 5 is used, say so before the pilot.
- S16's `tasks` and `volume_owners` are not on main. If S16 closes without them, §4's review and §6's review task fall back to curators only.

**Deferred.**
- attestation campaigns, access recertification, owner re-certification with escalation (R4);
- per-subject keys; redaction inside an Edition;
- retention rules evaluated from the ontology (SHACL or SPARQL); automatic destruction;
- configuration as code for walls and schedules (R4);
- a wall on a Shelf or a Domain KG as such (a wall is on nodes);
- e-mail for notices; a public form for data subjects;
- records certifications (F-RM-04, after GA);
- every figure, to the performance run after R3.

## Rulings on the open questions (Fable, as design lead)
The owner pre-approved decisions that Fable agrees with. Rulings 2, 4 and 5 are the ones the owner should hear in words.

1. **A wall is part of scope, not a check at each door.** One change where the allowed set is made.
   - *Rejected:* a filter in each controller (a forgotten door is a leak); DENY rows written for every outsider (they go stale as people join).
2. **Break-glass is a grant, not a bypass.** It is a timed ALLOW read by the scope query, approved first by default, and it does not cross walls.
   - *Reason:* a bypass is a second read path with its own bugs and no leakage suite; a grant is covered by every proof since S9.
   - *Rejected:* an administrator "view as" switch; break-glass that opens walls (a wall with a master key is not a wall).
3. **A hold is judged in the destroying transaction,** from the matters themselves, not from a list a job keeps.
4. **A DSAR shows places bank-wide and words only in scope** (owner decision 5). The other choices were a search limited to the officer's scope (not a DSAR: it misses what the law asks for) and an officer who reads everything (a standing break-glass).
5. **Three people for a destruction, and never automatic** (owner decision 8). The proposer, the approver and the key custodian differ.
6. **The certificate carries no content hash and no title.**
7. **Erasure is per Edition in R3** (owner decision 6). Per-subject keys change how every Edition is sealed and belong to no sprint yet.
8. **Tightening applies at once; loosening is maker-checker.** This narrows F-RBAC-04's "wall and retention changes are proposed": a wall that waits for a second signature while a deal leaks protects nobody.
9. **Review rides the Hold Shelf.** One rule for "not yet shown", already proved by every leakage suite.
10. **Sprint gate, no benches.** S17 closes on: leakage v11 (PASS, or SHARED under S16's ruling 6); the correctness cases of §10; the affected tests on Linux and the named modules on Windows. Every figure is "deferred". The full `verify` and the big test are the R3 close's.
11. **Schema number.** 0.29.0 is the forecast; the foundation takes S16's real closing version and steps one minor.
