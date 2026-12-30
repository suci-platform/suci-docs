# S13 code review (Fable) and fix order

Read-only review of suci-server main f350107. No leak of hidden content found. 5 BLOCKING, 17 LATER.

## Fix lane now (before S13 close)
1. ShelfVersions.java:62 / PgShelves.java:378 — a rename racing the last backfill batch strands the version PENDING for ever. Lock all open rows of the Shelf, then re-read PENDING (or `update` locks `shelf_backfills` first).
2. PgShelves.java:802 `visibleAt` — 404 timing parity for members, resolve, facts?shelf=, graph, search: run the same reads for a missing id (as `visibleNow`); point timing probe 2 at members and resolve.
3. Ruling: `shelf_versions.valid_from` and `shelf_members.valid_from` DEFAULT '-infinity' (transaction time only unless an editor gives a valid time), in place at 0.25.0. Test: past validAt answers on a Shelf made now; past knownAt still 404.
4. ShelfMoveChange.java:262/:298 — publish/re-home approver must hold content.curate and shelf.create at the new home; re-check the proposer (owner, or curate at the old home). shelf.share stays the approver for shares.
5. BundledProvider.java:278–288 — memory check before ModelFile.prepare using the pinned size (modelBytes); set notBefore (~60 s) after any refusal.
6. ShelfBackfill.java:218 vs PgShelves.java:344 / ShelfRecompiler.java:63 — one lock order (version rows first); re-queue a failed recompile.
11. PgShelves.java:506–531 — a maker-checker share is audited `shelf.share.propose`, not ALLOWED.
14. PgShelves.java:1357 — guard empty trigger message; no audit after commit.
15. Child.java:60 / BundledProvider.java:320–324 — refuse if `!started.alive()` after warm-up.
18. Child.java:33 / BundledSettings.java:73 — node id in the pid and key file names.
22. Chunker.java:285 — map ISO 639-2 (`eng`) to two letters.
LIMITS lines: 9 (only the first top-level `under` is re-checked at read time; moves re-match pending) and 22 (no APPROVED card → no language hold).

## S14
7 (FAILED backfill: abandon with one sentence or admin retry), 8 (matcher: superseded versions for late cards, or LIMITS), 10 (`shelf=` search cap pushed into SQL), 12 (principal enumeration; group members cannot approve their group's share), 13 (caps: open Study Tables per owner, member rows per Shelf), 17 (runtime.json with runtime-dir checked against the jar's pin), 21 (gateway returns the route it will use).

## Before the Windows pilot (S18)
16 (owner-only ACLs on run/ and cache/runtime; refuse unlisted runtime files), 19 (close/restart tryLock with timeout), 20 (log rw-------; assert no passage text in BundledRealModelTest).

Also from the proof lane (WIP s13-proof f52aa2e, needs Fable's locality look): a Volume moved into a rule's `under` is re-matched via `shelf.rematch`; backfill attempts reset per progressing batch. From leakage v7: index `shelf_members_shelf_closed` (lane s13-leakage aa817dc).

## Lane reviews (s12-gate10k, s13-leakage)

Read-only review (Fable, 2026-12-30) of the two unmerged lanes against main f350107: s12-gate10k at f048b7d, s13-leakage at aa817dc. Nothing was built or run (another release rehearsal holds the machine), so every finding is from reading; the two schema and plan findings need one affected-test run each to confirm. No leak of hidden content found in either diff. Product rules: hidden node 404 held (the 403s in the v7 tests are an agent's capability refusals on its own visible table); no audit outcome outside ALLOWED, DENIED, FAILED; one schema file, no migration; no `/tmp` (both scripts point `java.io.tmpdir` under the build folder); `leakage-v7.sh` has its `.cmd` twin.

### s12-gate10k: 1 BLOCKING (in main, found through the lane), 8 LATER. The lane's own diff follows the SHARED ruling and may merge.
The gate code is as ruled: SHARED passes item 2 and is written into the item; MISSING or UNKNOWN fails; recall@10 ≥ 0.9, the 8-client cell, the leakage gate, the as-of cap and under 3 s, and fused p95 (or named in LIMITS) still fail the item; the late-lane share is recorded only under SHARED; query-embedding p95 is recorded only. The corpus shrink (10,000 Editions, 8,000 documents, 8 a Stack) is consistent through the scope classes, the as-of cells and the vector cache name.

**State, not code: there is no 10k result yet.** `~/suci-bench-scratch/s12-bench` holds `run.log` only. The one run was stopped six minutes in (SIGTERM during the in-server embedding of the load), so gate item 2 is NOT RUN until `search-bench-1m.sh` is run again.

1. **BLOCKING (main; fix lane before the R3 final test; does not hold this lane).** `suci-embed/.../OnnxEmbedder.java:301–311` with `EmbedLanes.java:128–131`. `close()` interrupts the pools (`shutdownNow`) and closes the ONNX session at once, while a passage worker is still inside `OrtSession.run`: the JVM dies with SIGSEGV in `libonnxruntime.so` (the lane's `java/suci-app/hs_err_pid2873263.log`: thread `suci-embed-passage-3`, `SIGTERM handler` and `SpringApplicationShutdownHook` both live). In production every stop or rolling restart during an embed job is a crash with a core dump, and a core dump holds passage text in the clear. Fix: `EmbedLanes.close()` waits for both pools to end (bounded, 30 s) and `OnnxEmbedder.close()` closes the session only when they have; otherwise it leaves the session to process exit. Test: close while 16 passage calls are in flight, 50 times, no crash.
2. LATER. `java/suci-app/hs_err_pid2873263.log` is untracked in the lane: delete it, never commit it, add `hs_err_pid*.log` to `.gitignore`.
3. LATER. `search-bench-1m.sh:51–54` (and `.cmd:28`). On SHARED the script sleeps 30 minutes, repeats the whole run, then says "repeat it when the machine is quiet"; it also reports UNKNOWN and MISSING as "shared". Fix: at 10k one attempt by default; SHARED ends with status 3 and the sentence "measured on a shared machine: the gate accepts it at 10k"; UNKNOWN or MISSING ends with status 1 and its own sentence.
4. LATER. `SearchBenchRun.java:1791` and `:1872`. `settingsFromThisRun` writes `suci.search.as-of-most-documents` (at 10k most likely 8,000, the whole corpus) and `suci.search.ef-search` as if for the server. Fix: under 1M passages write them under `measuredAtThisScaleOnly` and say in `bench.sh` that the 2,000 and 200 defaults stand.
5. LATER. `DocsClaims.java:37`. `BEYOND` misses sizes just past 10k ("at 10,500 passages", "at 10500") and decimals under one million ("at 0.5M"). Fix: add `10,(?!000)\d{3}`, `10(?!000)\d{3}\b` and `0\.\d+\s?m\b` to the alternation, with three test sentences.
6. LATER. `R2Gate.java:43`. `RULES` still reads "r2-gate/1" and "late lanes < 0.001" with no word on SHARED. Fix: "r2-gate/2", and add "a SHARED verdict passes at 10k with late lanes recorded only; MISSING or UNKNOWN fails".
7. LATER (as on main). `GateChecks.java:224–236`. With a cap above 0 and no `fusedP95ByDocuments` cells the as-of check passes on no evidence. Fix: fail when the cap's own document count is not among the cells.
8. LATER (as on main). `suci-eval/bin/bench.sh` has no `.cmd` twin (`search-bench-1m.cmd` goes round it). Fix: add `bench.cmd`, or state in `Windows_Portability.md` that `bench.sh` is a Linux-only wrapper and name the `.cmd` that stands in.
9. LATER. The names `search-bench-1m.*` now measure 10k (the script says so). Rename with the R3 gate, when the gate's file names change anyway.

### s13-leakage: 2 BLOCKING, 9 LATER.
`LeakageV7.join` is as ruled: FAIL on any finding, error, skipped probe, missing family or family with no fired control; SHARED only when the sole thing missing is a timing judgement and a planted timing shift was found in the same run; otherwise VOID. `MembershipSql`'s fences keep the old meaning (the open and closed branches together are exactly the old `at(...)`; instants and ids are literals, so no bind order changed).

1. **BLOCKING.** `leakage-v7.sh:53–64`, `leakage-v7.cmd:29–34`, with `V7Timing.java:115`. The scripts look for `"verdict" : "SHARED"` anywhere in `leakage-v7.json`, and every timing probe's figures (under `measurements`) carry their own `"verdict"`. So a VOID run, which always holds a SHARED probe, ends with status 3, never 4; a FAIL with a finding beside a SHARED probe ends with 3, not 1; and in gate mode an undecided probe ends with 3, not 1. Status 3 is the one that may close a sprint. Fix: `LeakageV7.join` writes a one-word `leakage-v7.verdict` and both scripts read that file; rename the figure key to `judgement`. Test: a part with a SHARED measurement beside a FINDING joins to FAIL and the verdict file says FAIL.
2. **BLOCKING.** `LeakageV7TimingTest.java:546` (the allowance, described at `:533–535`), `MembershipSql.java:148–149`, `docs/LIMITS.md:473`. All three were written before aa817dc added `shelf_members_shelf_closed`. The plan probe still allows a Seq Scan of `shelf_members` when the filter says `tx_to IS NOT NULL`, which is the read of every Shelf's closed rows that the index is there to end; the javadoc and LIMITS still state the residual. No run has shown the index is used. Fix: delete the allowance, run the plan probe (`theMembersQueryHasOnePlanInBothWorldsAndReadsNoTableWhole`) with closed rows planted in the second world, then delete the LIMITS bullet and correct the javadoc. If the planner does not take the index, the LIMITS bullet stays and the index goes.
3. LATER (before the R3 final test). `LeakageV7TimingTest.java:694–702`. The planted timing leak drops the reader's scope over 50,000 hidden matches: a shift far past the gate. Finding it shows the gate works; it does not show a 1 ms leak could be seen under load, so VOID is nearly unreachable. Fix: a second control that plants twice the gate (1 ms on one side), judged without the load rule; VOID when it is not found.
4. LATER. `V7Timing.java:230–239` and `:315–326`. Off Linux the load is unknown (-1), so gate mode's wait for a quiet machine passes at once and the run is recorded as quiet. Fix: gate mode refuses with one sentence when the load cannot be read.
5. LATER. `LeakageV7.java:172–175`. A one-sided SHARED probe (every measurement past the gate on the same side) is visible only in that probe's figures. Fix: `oneSidedCount` and the probes' names in the result and the markdown, so whoever closes on SHARED sees them (S16 contract, ruling 6).
6. LATER. `LeakageV7.java:166` and `LeakageV7Recorder.java:78`. Any family with a SHARED probe is excused from having a fired control, and any probe may abort as SHARED. Fix: excuse only `timing`; a `MachineShared` from a probe that is not of kind TIMING is an ERROR.
7. LATER. `LeakageV7Recorder.java:29–41`. `current` is one static field: figures recorded while no class is current go under `Object.class` and are never written, and under parallel classes they would go to the wrong part. Fix: refuse (throw) when `current` is null; state that the v7 classes run one at a time.
8. LATER. `leakage-v7.sh:38`. `build-tmp-leakage-v7` is not in `.gitignore` (only `build-tmp/` is), so a killed run leaves an untracked folder. Fix: add `build-tmp-*/`.
9. LATER. `LeakageV7ShelvesServerTest.java:537–542`. An agent's refusals are probed on its own visible Study Table only. Fix: add the pair "hidden Shelf against a missing id" for an agent's `POST …/shares` and `POST …/proposals` (the code is consistent today: `PgShelves.share` refuses the agent before any lookup, `checkMove` looks up first and answers 404 for both).
10. LATER. `LeakageV7.java:144` and the scripts. The markdown and the exit status come from two places (`main` and the scripts' own reading). Fix with item 1: one verdict file, read by both scripts and by the sprint gate.
11. LATER. `db/suci-schema.sql:1912`. The index arrives inside 0.25.0, which main already carries; right while S13 is unreleased (one schema file, no migration), but every test database made from main's 0.25.0 must be rebuilt before the v7 run.

**Order.** s13-leakage: fix 1 and 2, run `LeakageV7Test`, `V7TimingTest` and `LeakageV7TimingTest`, then merge. s12-gate10k: merge after `R2GateTest`; the embedder close fix goes in its own small lane on main and its test is part of the R3 final test.
