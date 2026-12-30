# S12 review

## R2 gate

**Verdict (Fable, 2026-12-30): PASS-WITH-CONDITIONS, on suci-server main `728f9b8`.** Read-only gate: nothing was run for it. The tag `r2` is not yet allowed; it is allowed once conditions 1 to 3 below are met on the same commit. No code change is asked for.

### What was checked and holds

| Check | Result |
|---|---|
| Full split verify (`~/suci-bench-scratch/r2-verify.log`) | 2624 tests, 0 failures, 0 errors, 190 skipped, 216 classes reported, none missing, every part rc=0 |
| `docs/LIMITS.md` deferred lines | All five lines of "R2 gate without benches" are there word for word (lines 379–383), with the owner's "no sizing promise from R2 or R3" line above them. The same five are in `docs/SIZING.md` and under CHANGELOG "## Release 2" |
| CHANGELOG "## Release 2" | Claims the gate by tests and a signed search exam, names the owner decision, states no time, rate or recall figure as measured in R2. The S13 notes sit above it under their own heading, as the ruling asked |
| `R2GateTest` | 11 tests on fixtures for items 1 to 7 and 2a to 2g: a leakage finding, low recall, a differing answer under load, a **skipped** search test (NOT_RUN), a missing deferred line, a claimed figure and a part built from another schema each block. Rules string is `r2-gate/3` |
| `SearchGateServerTest` | The two tests of 2b and 2c exist as ruled (`theIndexRouteFindsWhatTheExactRouteFinds`, `eightSearchesAtOnceAnswerAsOneAlone`); no time is asserted |
| `@Disabled` | None anywhere in `java/` |

### The 190 skips

Not hidden failures. Every skip site in `java/` is a named condition or assumption; there is no `@Disabled`, no surefire exclusion and no skip by catch.

| Skips | Cause | Kind |
|---|---|---|
| 132 | `ScopedReaderConformanceTest`: the kit's 132 "shelf:" cases, on the one store that gives no Shelf scope (`assumeTrue(store.shelf() != null)`). The same 132 run on PostgreSQL and on both plugin stores | by design, S13 |
| 48 | `SuciServerIcebergTest` (39) and `FactsServerIcebergTest` (9): methods not marked `@LakeParity`, which the Delta run of the same class covers | by design |
| about 5 | `SUCI_TEST_ML_ENDPOINT` (3), `PgGraphTimingTest` (opt-in timing, 1), `BundledRealModelTest` (`SUCI_TEST_LLM_MODEL`, 1) | environment |
| about 5 | the rest: leakage v7 timing probes that aborted as SHARED (`MachineShared`), and any model-gated test | environment |

The history agrees: 53 skips at `5735bbc` (S12), 186 at `1be8c3e` (S13), the step being the 132 shelf cases and the bundled-model test.

**Not proven from what is on disk:** the per-class split of the last ten or so. `split-verify.sh` removes its worktrees, so the surefire XML of this run is gone, and the script does not set `SUCI_TEST_EMBED_MODEL`. Whether `SearchGateServerTest` ran or was skipped in this verify is therefore unknown. The earlier counts suggest the variable is set in the shell, but that is an inference. Under the ruling a skipped 2b or 2c is NOT_RUN and blocks. This is condition 1.

### Leakage v7 timing probes 1, 4 and 7b (SHARED, load 28–38)

**They have not passed, and R2 may tag with them pending.** Reasons:

- Item 1 of the R2 gate is leakage v6, not v7. Leakage v7 is S13 work; its timing gate was already ruled due at the quiet run, not at a sprint close (LIMITS lines 483–484).
- SHARED is neither a finding nor a pass. It is the same state as a deferred bench: nothing was measured, and LIMITS says so in words a reader cannot take for a pass.
- R2 goes to no bank, and no bank gets a promise from R2 or R3.

This holds only if the SHARED run itself met the standing rule: no finding, every non-timing probe clean, the controls fired on PostgreSQL and on the external store, and the planted timing shift detected in that same run. A run where the planted shift went undetected is VOID, and a VOID run blocks the tag. This is condition 3.

The debt: probes 1, 4 and 7b (with the held-Edition Volume inside probe 1) must be CLEAN in `leakage-v7.sh --gate` (one-minute load 3 or less, no SHARED). It is owed at the R3 quiet run if a quiet machine exists then, and in any case before the pilot bank (S18). A finding there reopens the release it is found in.

### Conditions

Before the tag, on `728f9b8`:

1. **`r2-gate.sh` writes PASSED with its signed report**, from a fresh database built from the full schema file. That one run must show: `leakage-v6.json` with 0 findings, 0 errors and every family's control fired; the signed search exam on in-server embeddings; the surefire XML of `SearchGateServerTest` with both tests **run, not skipped** (`SUCI_TEST_EMBED_MODEL=1`, the model folder present); items 3 to 6 green. The Maven verify alone is item 7, not the gate.
2. **Item 7 in full:** console pytest, suci-ml pytest and suci-testdata pytest green on the tag commit; test databases, buckets and volumes removed afterwards.
3. **The leakage v7 run that gave SHARED is a valid SHARED run** (the four points above), and its result file is kept beside the gate report.

After the tag, owed:

4. The quiet leakage v7 gate for probes 1, 4 and 7b, as above (R3 quiet run; S18 at the latest).
5. The performance run after R3, as listed at the end of "R2 gate without benches".
6. `split-verify.sh` should keep its surefire XML (or a per-class skip list with reasons) for a gate run, so the next gate can read the skips, not infer them. Not a blocker.

If condition 1, 2 or 3 fails, this verdict is FAIL for that item until it is fixed and the gate is run again on the new commit.

### Gate run of 2026-12-30 on `728f9b8` and rulings (Fable)
`r2-gate.sh` gave FAILED: items 1, 3, 4 PASS; 2b–2g PASS (`SearchGateServerTest` 2/2 run); 2a NOT_RUN; 5, 6, 7 FAIL. Conditions 2 and 3 are met. Rulings:
- **2a is not a bench.** The signed `search-scenarios` report is required; it is never "deferred". The same report serves e5's card; gliner needs a signed PASSED `t2-entities` report.
- **Item 5:** the 132 skips of `ScopedReaderConformanceTest` ("this store gives no Shelf scope") are allowed by name, message and count, given the same cases ran unskipped on PostgreSQL, the plugin and Fuseki in the same run. Any other skip blocks. Rules `r2-gate/4`.
- **Item 6:** covers the models of `models.lock`. `phi-4-mini-instruct-q4km` (S13/S14) is not in Release 2: the gate records it as held and proves the model gate refuses it; its card and `librarian-v1` exam are owed at R3. LIMITS says so, "in production".
- **Item 7:** the full verify of `728f9b8` (2,624 tests, 0 failures) is accepted through `--maven-verify` for a tag commit that differs by gate-only files, with affected tests run on the delta. The leftover database `suci_leakv9h_64d80dfe35d0` and four `suci-worm-*` buckets must be removed first.
- **Tag:** `r2` goes on the tip of `r2-gate-fix` (728f9b8 plus the gate-only fixes) once `r2-gate.sh` writes PASSED there, then the branch merges into main. Not on `6187cdd`.
- **Owed at R3, added:** phi card with a PASSED `librarian-v1`; `card.md` of phi agrees with its JSON card on Tier 3.
- **Fix review (Fable):** `r2-gate-fix` at `22ddea5` PASS. Gate-only delta; the full verify carried over is that of `728f9b8` (`maven-verify-728f9b8.exit`). Exams: `search-scenarios` PASSED (recall@k 0.982, nDCG@10 0.950), `t2-entities` PASSED (f1.iou 0.918), both signed, card hashes matching. The report step runs with the test servers idle.
