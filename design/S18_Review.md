# S18 review (Fable)

Read-only review of lanes s18 (suci-server d3f82cc..807231d), s18-ui 8beed8b, s18-platform 8ee1df3. Not ready to merge: 4 blocking items.

## BLOCKING

**B1. Built-in administrators sign in without the demo mark; production starts on a demo database.**
`PgIdentities.java:181` (`seedAccountsIfEmpty`) inserts `suci-dev-admin` and `suci-dev-approver` with `demo` false; the kit sets random seed passwords (`PilotKit.java:181-182`) and lists both in `sign-ins.txt`. Without `suci.demo`, or under `suci.profile=production`, they still sign in.
Fix: (a) pass the demo flag into the seed insert so under the mark the pair is seeded `demo = TRUE`; (b) in `IdentitySeed`'s production branch refuse when `identities.demoUsernames()` is not empty: "this database holds demo sign-ins, and production never runs demo data. Fix: use a fresh database". A test for each.

**B2. The one-time demo password can be kept in clear for a day and replayed.**
`WritesFilter.java:72-75` (`shouldNotFilter`) does not exclude `POST /api/v1/admin/people/{id}/demo-password`; with `Idempotency-Key` the body (password included) is stored by `store.complete(...)` and replayed.
Fix: `PilotController.demoPassword` refuses a request carrying `Idempotency-Key` with 400 "a demo password is made once and never kept, so this request takes no Idempotency-Key", checked before the password is made. Test: no idempotency row holds the password.

**B3. s18 does not contain S17; a stop that did not run counts as green.**
Stops 3, 6, 8, 9, 10 were written against S17 doors never run. `PilotKit.java:407` fails `check` only on `FAIL` (exits 0 with `NOT_ON_THIS_SERVER`); `PilotTourServerTest.java:203` turns it into a skip.
Fix: merge main (S17) into s18, schema 0.29.0 + `demo` column at 0.30.0; `check` exits 1 on any outcome but `PASS`; replace the `assumeTrue` with an assertion; run the tour with S17 present. s18-ui: `/tour` links for stops 6–10 point at the S17 console pages, not stand-ins.

**B4. R3Gate can report PASS on stale or mixed evidence** (before the gate runs; does not hold the code merge).
- `R3Gate.java:140`: require `--commit`, and refuse unless it equals `git -C <repo> rev-parse HEAD` on a clean tree.
- `R3Gate.java:162-171`: `item-2.json` lists each verdict file's SHA-256 and the commit of its run; the gate checks both.
- `R3Gate.java:169`: accept `SHARED` only from versions with timing probes (v7–v11); require `attempts: 3` and the LIMITS line for each undecided probe in `item-2.json`, and find those lines in `docs/LIMITS.md`.
- Item 5: require `figures.linux.stops == 12` and `figures.windows.stops == 12`, all `PASS`.
- Item 2 is `NOT_RUN` until v11 and v12 exist.

## Sound
Demo password without the mark (same query, dummy hash, same 401); no door clears the flag; production refusal (`DemoMark` constructor; `demoSignIns` false under production and OIDC; pilot doors 404 without the mark); no password in logs or audit except B2; tryLock/close; the leakage harness changes all tighten the gate; every `.sh` has its `.cmd`.

## Non-blocking (S18 fix round)
1. Windows ACL principal: `PinnedFolder.java:87`, `PilotHome.java:163` use `user.name`; use `ProcessHandle.current().info().user()`, fallback `view.getOwner()`.
2. ACL not protected against re-inheritance: WINDOWS.md line (installations from before S18 delete `run\` and `cache\runtime` once) and an `icacls` check in "not yet verified".
3. `PinnedFolder.ownerOnly` is true wherever POSIX is absent: keep it out of any Windows gate.
4. Orphan child on shutdown: check `closed` just before `Child.start` in `BundledProvider.start`; in `Child.start` catch `IllegalStateException`, end the process, rethrow as `IOException`.
5. `PilotKit.drop`: store the prefix in the manifest and require `prefix + 12 hex`.
6. Tour assertions: stop 6 asserts 404 on the answer or that none of its quotes are present (not `"12,000,000"`); stop 10 asserts three places, two readable, one routed; stop 5 asserts the notice on her seeded answer.
7. Copy `docs/TOUR.md` wording into the `TOUR` list in `s18-ui/app/routes/pages_routes.py` (stops 5, 9, 10, 12).
8. Exports: also prefix download filenames with `demo-data-`; signed bytes untouched.
9. `s18-platform/clone_all.cmd:7`: use `exit /b` with no argument.
10. `pilot.cmd` honours `%JAVA%` and `<home>\tmp` as `pilot.sh` does.
11. Confirm S13 leakage item 10 (one verdict file) is closed before the quiet run.
12. The 403 at the demo-password door writes a DENIED audit line.

## Rulings on the kit builder's findings
1. **Ripple gap:** accept for R3 as LIMITS, fix in S19. LIMITS: "A number quoted in a sentence carries no concept, so a document that restates a limit only in prose gets no `ripple.quote` task; only numbers in tables do." Keep the limit sheets; reword stop 5; add a traceability row.
2. **Ontology:** fix in R3, test data only. suci-testdata LinkML: add slots `call_number`, `edition`, `note` to class `Document`, bump to 0.2.0, recompile `pilot/suci-test-bundle.json`. `PilotSeed.ontology()` binds it at `o=Bank of Example` through maker-checker and drops its "owed" sentence. Assert FX Desk Limits ends `HELD` and no other document does.
3. **Undated Edition:** LIMITS for R3, no behaviour change. LIMITS: "An Edition acquired with no effective date counts as in force at every earlier moment; name the date at the Dock." S19 owner decision: default to receipt instant with `dateAssumed`.
4. **Exam report:** keep the S12 rule; the server makes `o=Library Exam` when a run is queued, via `ExamLibrary`, for every exam kind. Delete `node(null, "o=Library Exam", …)` at `PilotSeed.java:373`. Keep Vera's `reader` grant; say in CONFIGURATION.md who reads reports is the bank's maker-checker decision.
5. **Priya's temporary admin:** accept. Wrap agent creation in `PilotSeed.agent()` in try/finally so the grant always ends; stop 12 asserts Priya holds no `admin` assignment. LIMITS: "A reader cannot sponsor an agent without an administrator's role; the kit grants it for one step and ends it." R4: a grantable `agent.sponsor` permission.
