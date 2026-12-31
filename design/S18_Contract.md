# Sprint 18 contract: the pilot bank on the owner's laptop (Linux and Windows): demo data, role sign-ins, the tour; what is owed before the pilot; the R3 close

This is Fable's analysis, drafted ahead (2026-12-30). The lead reconciles it with Opus's before any coding. It was read against main at `f350107` (schema 0.25.0), the S13 to S17 contracts and the S13, S14 and S15 reviews. Nothing was built or run for it.

It covers the sprint plan's row **"S18"** (pilot bank onboarding on one Wing) and the **R3 gate**, as the owner now frames them: **the pilot bank is Bank of Example, installed on the owner's own laptop, on Linux and on Windows, with demo data, a sign-in for each role and a tour.** No bank's people, documents or network are in S18.

S18 builds on everything through S17 and adds no feature a reader can use. Its work is: an installation anyone can stand up with one command, the proof that it runs on Windows as on Linux, the debts earlier sprints dated "before the pilot", and the one big test that closes R3.

Builders follow [Builder_Rules.md](Builder_Rules.md).

**Rule for the whole sprint: the pilot is the product, not a show of it.** The demo bank is made through the same doors a bank would use: documents through the Dock, roles and walls through maker-checker with two seeded people, model cards through their exams. No row is inserted behind the server, no check is switched off for the demo, and each stop of the tour is a test that fails when the product does not do what the stop says.

**Cut line.** S13 to S17 finish first. S18 is then cut in this order:
1. the tour as a guided console page (it stays as a printed walk-through, `docs/TOUR.md`, with the same stops and the same tests);
2. the tour's stops for whatever S17 cut (each stop names the sprint it rests on);
3. the French and German halves of the demo bank (English stays; the language holds are then shown by one document each);
4. our own win-x64 build of the bundled runtime (the pinned upstream archive stands in, on the owner's laptop only: §3);
5. Windows for the optional parts: the `suci-ml` worker and the external graph store (the server, the console, in-server embedding and the bundled LLM stay).

These are never cut:
- the demo bank made through the product's doors;
- no demo sign-in on an installation that is not marked demo; no published password;
- a fresh install on Linux and on Windows, with no setting, that publishes, embeds, searches and answers;
- S13 review items 16, 19 and 20;
- every fix dated "before the R3 final test";
- the quiet leakage run attempted, with its verdict file kept whatever it says;
- the R3 final test, once, on one commit;
- no figure claimed: every bench line reads "deferred";
- every script with its `.cmd` twin; nothing in `/tmp`; the kit removes what it made.

## Owner decisions (the defaults below hold until answered)
1. **No bench before R3.** Decided by the owner (2026-12-30). The R3 gate is correctness, leakage and tests; every figure is "deferred" to the performance run after R3.
2. **The pilot is on the owner's laptop, with demo data.** Decided by the owner. So the plan's R3 gate line "pilot bank live on one Wing" is read as: Bank of Example live, its Market Risk Wing walked end to end by the tour, on Linux and on Windows. **For the lead:** reword the plan's S18 row and R3 gate so no reader takes it for a bank's site.
3. **The Wing.** Default: Market Risk (the diff and ripple case, VaR EUR 12m → 10m, lives there), with Counterparty Credit as the second Shelf for the Reading Room.
4. **Sign-in.** Default: local passwords, made at seeding, different on every install, written once to an owner-only file. Entra ID is not part of the pilot; an installation that signs in through it refuses the demo accounts.
5. **Code signing.** Default: not for the owner's laptop. A certificate for `llama-server.exe` and the launchers is owed before Sūci is installed on any bank's Windows machine. It needs the owner to buy one; nothing in S18 waits for it.
6. **PostgreSQL on Windows.** Default: the EDB installer with pgvector built by nmake, as `WINDOWS.md` describes; Docker Desktop is the documented second way.
7. **A quiet night.** The quiet leakage run needs the laptop with nothing else running for some hours, three times at most. Only the owner can give that.
8. **No migration.** One schema file.

## 0. Foundation (Opus, first, alone). Schema: S17's close; no minor is planned
S17 is forecast to close at **0.29.0** and S18 is forecast to **stay there**. S18 adds no table. If a fix of §4 needs a schema change, the foundation lane makes it as the next minor (0.30.0) and is its sole editor; `r3` is tagged on whatever version that leaves, from a fresh database.

- **The demo mark.** A setting `suci.demo` (off by default). On, the console shows "Demo data" on every page and in every export, and `/health` says so. The production profile refuses to start with it on, with one sentence. The seeded accounts sign in only while it is on.
- `suci-dev-admin` and its published password: the kit replaces the password at seeding and the R3 gate checks that no account answers to a published one.
- Sitemap: `/tour`.
- `R3Gate` beside `R2Gate` in `suci-eval`, as signatures (§7).
- Sole editor of the schema file, `pom.xml`, `ServerConfiguration` and the sitemap, as always.

## 1. The pilot kit (s18-kit, Sonnet; Haiku writes data; Fable reviews what it seeds)
One command, `pilot.sh` and `pilot.cmd`, with `install`, `seed`, `check` and `remove`.
- **`install`:** a fresh database from the full schema file, a lake folder, keys and the models folder under one home the owner names. It asks for no setting.
- **`seed`,** over HTTP as two seeded administrators, so every grant has its second person:
  - the tree: Bank of Example's seven Wings from `suci-testdata/bank-of-example`, with their Stacks;
  - the documents through the Dock, Edition by Edition in their dated order, so Time Machine has a past (Market Risk Limits Policy @1 to @5, Counterparty Credit Policy to @7, the FX Desk Limits that the SHACL gate holds, the RESTRICTED Board Minutes);
  - the ontology and packs; the model cards, each approved after its own exam run on this machine (`--replay` takes Tier 3 and answer items from the shipped replay cache, and the report says so);
  - Shelves, a Reading Room, owners for the Volumes (S16), one wall and one retention schedule (S17).
- **Idempotent and resumable:** a second `seed` changes nothing; a killed one continues.
- **`check`** runs the tour's tests against the running installation and prints one line a stop.
- **`remove`** deletes what `install` made and nothing else: it reads a manifest written at install and refuses a home it did not make.
- The embed and Tier 3 jobs run in the server as they would for a bank. The kit waits for them and shows progress; it states no expected time (deferred).

## 2. Role sign-ins (s18-kit)
| Person | Role | Where | Shows |
|---|---|---|---|
| Priya | reader | Credit Risk; outside the Market Risk wall | search, the Reading Room, an answer with quotes, Time Machine |
| Marc | curator, owner of the Market Risk policies | Market Risk | publish @5, the diff, his ripple tasks |
| Aisha | curator | the Library | the Hold Shelf, Shelves, the review step |
| Daniel | compliance-officer | platform | holds, approvals, the break-glass review, `ripple.oversee` |
| Elena | admin | `o=Bank` | people, roles, walls; no content |
| Nadia | privacy-officer (platform), reader (Market Risk) | platform; Market Risk | a DSAR case: the subject Dana Quill in the kit's three limit sheets, two she reads, one sent to its owner |
| Karl | key-custodian | platform | a destruction and its certificate |
| Vera | model-validator | platform | cards and exam reports |
| Omar | auditor | platform | the audit log, certificates |
| a second approver for each seat that needs one | | | maker-checker |
| one agent, sponsored by Priya | agent | Priya's scope | the intersection |

- Passwords are random, made at `seed`, written once to `<home>/pilot/sign-ins.txt` (owner-only; an ACL for the installing user on Windows) and never logged or printed.
- The console's sign-in page lists the people and their roles while `suci.demo` is on. It never lists a password.
- The names are the User Journeys' own where one exists.

## 3. Windows (s18-windows, Opus; Fable gates the runtime's files)
- **The server and console** install and run by `WINDOWS.md` alone, on a Windows machine that has never held Sūci. Every finding of the owner's Windows test is fixed here or written into `WINDOWS.md` as a difference.
- **The "to write new" list of [Windows_Portability.md](Windows_Portability.md)** is closed: launchers, `.gitattributes` in every repository, the clone script, `@DisabledOnOs` on the Linux-only tests, and a ruling written down for `bench.cmd` (the bench stays a Linux wrapper until the performance run; `WINDOWS.md` says so).
- **The bundled runtime, win-x64** ([Bundled_LLM.md](Bundled_LLM.md)): built from the pinned llama.cpp commit with MSVC on the owner's machine, C runtime static, OpenMP off, its SHA-256 in `models.lock`. If the build is not ready (cut line 4), upstream's archive for the same tag, pinned by hash, runs **on the owner's laptop only**, and LIMITS says which one ran.
- **S13 review items, all three before the tag:**
  - **16.** `run/` and `cache/runtime` are owner-only (POSIX modes on Linux, an ACL for the service user on Windows); the provider refuses to start a runtime folder holding a file that `models.lock` does not list.
  - **19.** Close and restart take the provider's lock with `tryLock` and a time limit; a stuck child cannot hang shutdown.
  - **20.** The child's log is `rw-------` (owner-only ACL on Windows), and `BundledRealModelTest` asserts that no passage text is in it.
- **Not verified from here, to be found out in the lane:** pgvector's HNSW through the EDB build; the orphan clean-up by process handle; file replace under Defender (the exclusions of `WINDOWS.md`); long paths under the lake folder.
- **Unsigned binaries** (owner decision 5): `WINDOWS.md` gives the hash for an allow rule and LIMITS says a bank with AppLocker or WDAC needs the signed build.

## 4. Owed before the pilot (s18-owed, Opus; Fable gates each)
Collected from the reviews and contracts. Each is closed, or has its own LIMITS line, before §7 runs.

| Source | Item | Ruling |
|---|---|---|
| S13 review, "Before the Windows pilot" | 16, 19, 20 | §3, never cut |
| S13 review, s12-gate10k item 1 and s13-fixes items 8, 9 | the embedder's close: a model still loading at close; SIGTERM during an embed job on the real model, 50 times, no `hs_err_pid*.log` | fix 8; 9 is a test of §7 |
| S13 review, s13-fixes item 1 (BLOCKING) | the shared roots lock taken first in `create` and `applyMove` (deadlock with a move) | fix, with its test |
| S13 review, s13-fixes item 2 | a retired Shelf's 404 takes fewer reads than a missing id | fix; the pair joins v7's timing probes |
| S13 review, s13-leakage items 3 to 7, 10 | the second planted control at twice the gate; gate mode refuses when the load cannot be read; one-sided probes named; only `timing` excused; one verdict file | fix all before the quiet run: the run is judged by them |
| S13 contract ruling, S16 ruling 6 | **the quiet leakage timing run** | §5 |
| R2 gate without benches, line 5 | the search routes' timing judgement on two copied worlds at 10k | in the quiet run (§5) |
| S14 review, s14-exam "not verified" | the run time of the Librarian's exam on the pilot's CPU | the exam runs at `seed`; its time is written down, gates nothing |
| S15 review, L9 | may a hosted embedder that leaves the host call itself `local` | no hosted model in the pilot: `seed` sets the embed and LLM policy to local only, and `check` asserts no outbound address is configured |
| S16 contract, risks | the boundary rule will read as missing tasks | a tour stop shows it (§6, stop 7) |
| S16 ruling 7 | GIN-first turns on only with every probe CLEAN | judged in §5; otherwise it stays built and off |
| S17 contract, risks | holds by custodian, if cut | said in the tour's stop for holds |
| Bundled_LLM, R3 gate | a fresh install on Linux and Windows, no setting, embeds and runs Tier 3 on one Edition | §7 item 5 |
| S13 contract §7, S16 §7 | the 10M rerun, GIN-first figures, every bench | **deferred past R3** (owner decision 1); not owed here |

Open LATER findings of the S14 and S15 reviews that name no date stay with their lanes; any still open at the final test is listed in the gate report by number, not hidden.

## 5. The quiet leakage run (s18-quiet: Fable judges; nothing else runs meanwhile)
This is a leakage run, not a bench: it produces verdicts, and its figures go nowhere but the verdict's own file.
- **What runs:** the timing probes of leakage v7 (seven), v8, v9, v10 and v11, the GIN-first route's probes, and the search routes on two copied worlds at 10k passages, in gate mode, on Linux, on the owner's laptop.
- **Quiet means** load ≤ 3 read from the machine at the start of every probe, and no other build, test or agent on it. Gate mode refuses when it cannot read the load.
- **Verdict,** from the one verdict file:
  - CLEAN on every probe closes the debt.
  - A finding blocks `r3` and is fixed, whatever else is true.
  - SHARED after three attempts on three nights: every undecided probe gets its own line in LIMITS, the debt moves to "before any bank's own documents or people", and `r3` may be tagged. This keeps the S13 ruling: the quiet run is owed before the pilot and GA, not before the tag.
  - VOID (the planted shift of twice the gate not found) is not a verdict: the run is repeated.
- GIN-first is turned on only by CLEAN on all of its probes.
- The runs of the builders stop for it. The lead schedules it; it is the one thing in S18 that needs the machine alone.

## 6. The tour (s18-tour, Sonnet; Haiku writes the words; Fable reviews each stop's test)
Each stop: who signs in, what they do, what they should see, and the test that asserts it. A stop shows nothing its person could not reach alone.
1. **Priya** searches and opens the Reading Room: an answer with quotes, each one opening its passage.
2. **Priya** moves Time Machine back: the answer of then, from the Editions of then that she may still read.
3. **Marc** publishes Market Risk Limits Policy @5 through the review step; **Aisha** approves.
4. **Marc** opens the diff @4 → @5: numbers first, VaR EUR 12m → 10m.
5. **Two owners** find a `ripple.quote` task each; **Priya** finds the notice on her earlier answer.
6. **Elena** opens a wall around Market Risk; **Priya** loses the policy from search, her Shelf and her old answer, and cannot tell why.
7. **Daniel** sees the withheld count that the publisher never sees: the boundary rule, said in words.
8. **Elena**, who administers everything, reads nothing; she asks for break-glass, **Daniel's second** approves, she reads for an hour, **Daniel** reviews what she read.
9. **Daniel** places a hold; **Karl's** destruction is refused; released, it goes through and **Omar** verifies the certificate.
10. **Nadia** opens a DSAR: three places, two she can read, one sent to its owner.
11. **Vera** opens the model cards and the signed exam reports.
12. **The agent** asks as Priya and gets Priya's answer, less whatever it may not read.

`PilotTourServerTest` runs the twelve against a seeded installation on Linux and on Windows; `pilot check` runs them against the live one. The console page `/tour` (cut line 1) links each stop to its screen and holds no data of its own.

## 7. Proof and the R3 close (s18-gate, Fable, last). Tag `r3` on one commit, from a fresh database built from the full schema file
**Leakage v12** is v11 with one family, `pilot`, and its planted control:
- a demo account against an installation where `suci.demo` is off; the production profile with it on;
- no published password answers; `sign-ins.txt` is owner-only and its content is in no log, audit line or page;
- every tour page, as each of the people, shows no title, count or name outside that person's scope;
- the kit's manifest and logs hold no passage text;
- `pilot remove` leaves no database, bucket, folder or child process;
- the planted leak: a tour stop that fetches as the wrong person, which the suite must catch.

**The R3 final test: once, on the tag commit, on a machine doing nothing else.** It is the only full run R3 asks for (S13 to S17 each closed on their affected tests).
1. Full Maven `verify` on Linux and on Windows; console pytest; suci-ml and suci-testdata pytest.
2. Leakage v5 to v12 in one run: 0 findings, every family's control fired; the timing verdict as §5 left it, written into the item.
3. The Library Exam for every model card in use, each report signed; Tier 1 and Tier 2 bit-identical across two runs, on Linux and on Windows against each other.
4. Every correctness case of the S13 to S17 contracts, by its test class, listed by name in the report; the kill-and-resume cases at their full counts.
5. A fresh install on Linux and on Windows with no setting: `pilot install`, `seed`, `check`: twelve stops pass on both.
6. The SIGTERM-during-embedding case on the real model, 50 times, no crash file.
7. `DocsClaims` over LIMITS, SIZING, WINDOWS and the Release 3 notes: every bench line reads "deferred", no time, rate or recall figure is claimed for R3, and the limits of S13 to S17 are present.
8. CHANGELOG (Release 3) and the traceability workbook updated; test databases, buckets, folders and children removed.

`R3Gate` reads what the steps left and writes the gate report as a signed Library Exam report, as `R2Gate` does (rules string "r3-gate/1"). A file that is not there is NOT_RUN and blocks. **No item reads a bench folder.**

**Evidence for done.** The signed R3 gate report with eight items PASS, and the `r3` tag on that commit in every repository.

## 8. Lanes (at most two builders at once)
| Lane | Model | Owns |
|---|---|---|
| s18-foundation (first, alone) | Opus | §0: `suci.demo`, the production refusal, the sitemap, `R3Gate` as signatures; any schema change |
| s18-windows | Opus; Fable gate | §3: items 16, 19, 20, the runtime, the portability list, the Windows findings |
| s18-owed | Opus; Fable gate | §4: the dated fixes and the leakage harness fixes |
| s18-kit | Sonnet; Haiku data | §1, §2: `pilot.sh`, `pilot.cmd`, seeding, sign-ins, the manifest |
| s18-tour | Sonnet; Haiku words | §6: `PilotTourServerTest`, `/tour`, `docs/TOUR.md` |
| s18-leakage | Fable designs, Opus builds | v12's `pilot` family |
| s18-quiet | Fable judges | §5; the machine alone |
| s18-gate (last) | Fable | §7: the final test, the report, the tag |

**Order:** foundation → windows ∥ owed → kit ∥ tour → leakage → quiet run → final test → gate. The quiet run and the final test each take the machine alone.

**Risks.**
- Windows has never been run by us. The first real install will find things no reading found; the lane is sized for that and cut line 5 is the relief.
- pgvector on Windows is a build the owner makes. If it fails, Docker Desktop is the way, and the "fresh install with no setting" claim is then about Sūci, not about PostgreSQL.
- The laptop may never be quiet for hours. Then R3 is tagged with SHARED timing verdicts and LIMITS lines, and the debt stands before any bank.
- The final test is the first full `verify` since S12. Five sprints of affected-only tests will meet each other there; allow for a fix round, and re-run the whole test after it, not the failed part.
- The exams at `seed` run a small model on a laptop CPU. If a card misses its floor on the day, that stop of the tour fails honestly; `--replay` is the documented way round, not a lowered floor.
- The pilot proves the product works; it proves nothing about size or speed. A bank that watches the tour must be told that sizing waits for the performance run.

**Deferred.**
- a bank's own site, people, documents, Entra ID tenant and network;
- code signing; an installer (MSI); a Windows service wrapper beyond the launchers;
- the performance run: every bench of R2 and R3, the 10k, 1M and 10M searches, the feed load, diff and ripple times, the cost of a wall;
- the quiet run, if three attempts end SHARED;
- attestation and recertification (R4); the Exam Room (S22).

## Rulings on the open questions (Fable, as design lead)
The owner pre-approved decisions that Fable agrees with. Rulings 1, 4 and 6 are the ones the owner should hear in words.

1. **The demo bank is made through the doors.** Seeding by SQL would be quicker and would prove nothing; it would also be the one installation where maker-checker had never run.
2. **Demo sign-ins exist only under the demo mark,** and the production profile refuses the mark. No published password survives seeding.
3. **The tour is a test.** A stop without an assertion is a slide.
4. **The quiet run does not hold the `r3` tag; a finding does.** SHARED after three nights moves the debt to "before any bank's documents or people", with a LIMITS line a probe. This is the S13 ruling applied to the owner's new meaning of "pilot": the reason for the debt was a bank's real secrets, and the laptop holds none.
5. **Items 16, 19 and 20 are never cut,** although the laptop is the owner's own: they are about files other users of a machine can read, and the Windows install is the first place that differs from Linux.
6. **R3 claims no figure.** The gate checks that the documents say "deferred", and blocks on a number.
7. **One final test, repeated whole after any fix.** A partial re-run would make the tag's evidence a patchwork of commits.
8. **No schema minor in S18** unless a fix needs one; then 0.30.0, through the foundation lane.
9. **Leakage v12 is v11 plus the `pilot` family.** S18 opens no new door to content, so the old families stand unchanged.
10. **R3 gate.** `r3` is tagged on: the final test's eight items PASS; no leakage finding; the timing verdict CLEAN, or SHARED under ruling 4; the tour's twelve stops on Linux and on Windows. Performance gates nothing and is recorded nowhere as measured.
