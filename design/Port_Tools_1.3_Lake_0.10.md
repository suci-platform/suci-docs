<!-- Copyright (c) 2026 Ashutosh Sinha <ajsinha@gmail.com>. All rights reserved. Sūci Platform. Proprietary: see LICENSE. -->
# Port plan: Sūci Tools ← Drishti Tools 1.3.0, Sūci Lake ← Drishti Lake 0.10.0

Status: plan only (2026-12-19). Nothing changed in any repository. Upstream was read with `git -C <clone> diff/show/log` on tags only.
The method below was **tried end to end in a scratch rig** (`~/suci-bench-scratch/port-analysis`, removed after the run): renamed trees,
vendor commits and a cherry-pick onto clones of `suci-tools` and `suci-lake` HEAD. The conflict lists and leftovers in this file are what
that trial produced, not guesses.

| | From | To | Upstream commits | Upstream diff (raw) | Same diff after the Sūci rename |
|---|---|---|---|---|---|
| suci-tools | Drishti Tools v1.1.0 (seed `9474477`) | **v1.3.0** | 27 (via 1.2.0) | 131 files, +2675/−751 (75 pure renames) | **51 files, +2021/−97** |
| suci-lake | Drishti Lake v0.9.4 (seed `6fa9c16`) | **v0.10.0** | ~130 (via 0.9.5, 0.9.6) | 524 files, +19394/−4282 (393 renames) | **141 files, +15265/−153** |

The raw diffs are inflated by one upstream event: the **i10 wave‑0 rename** (Tools 1.2.0, Lake 0.9.5) moved every package and groupId
from `com.ash.tools` / `com.ash.lake` to `com.ash.drishtiplatform.tools` / `com.ash.drishtiplatform.lake`. Once both sides go through
Sūci's rename map, that event cancels out and the real change is the right-hand column.

---

## 1. What changed upstream

### 1.1 Drishti Tools 1.1.0 → 1.3.0

**Features (API only grew; every `api-surface.txt` diff is additions only)**
- `tools-codec` `Zips`: deterministic zips (`write`, `toBytes`, sorted entries, fixed timestamps), a streaming `Writer` that refuses
  duplicate or unsafe names, `read`/`extract` with `safeName` and a byte limit. JDK only.
- `tools-net` `HttpClients`: one builder for `java.net.http.HttpClient` with `ProxySettings` and `TlsHttp` applied, a connect timeout
  (10 s default), `forTarget(settings, url, urlSetting)`.
- `tools-files` `JvmTemp` (checks `java.io.tmpdir`, `sweep` of stale native copies, `copyNative`), `FileReplace.atomically(tmp, file)`
  (atomic replace, Windows retry), moved in from the Drishti framework.
- `tools-concurrent` `RetryPolicy`, `RetryTracker`, `RetryBoard` (moved from the framework). `RetryPolicy.of(prefix, lookup, area)`: the
  host names its settings prefix.
- `tools-guards` kit: `HeaderAndLineCap.withoutHeader(mark, lines)` (the 1‑argument form stays); new guard `LaunchersTest`.
- IDE launchers move from `java/run-configs/` to `run-configs/` at the root, renamed `Tools: <verb> <what>`.

**Fixes**: none to existing behaviour. `NoProductNameTest` was made green upstream (the retry classes had named a product).

**API breaks**: only the i10 package/groupId rename, which the Sūci rename absorbs. **For Sūci consumers, no break.**
`tools-settings` (the only Tools module suci-server uses: `SettingsFile`, `SettingSpec`, `Secrets`, `Placeholders`) is unchanged apart
from the package line.

**Java level**: 1.3.0 needs Java 25 (`maven.compiler.release` 25, enforcer `[25,26)`). Sūci is already on 25; the enforcer range
tightens from `[21,)` to `[25,26)` (it merged cleanly in the trial). Note `[25,26)` refuses a JDK 26 build.

**Third-party moves**
| Artifact | 1.1.0 | 1.3.0 | Scope | Note |
|---|---|---|---|---|
| `org.slf4j:slf4j-api` | – | **2.0.20** | **compile** (`tools-concurrent`) | new runtime dependency of a published module. Lake BOM pins 2.0.18; suci-server gets whichever its BOM order resolves (see 4.3) |
| `junit-jupiter` | 5.12.2 | **6.1.3** | test | the tests use only JUnit 5 API (`@Test`, `@TempDir`, `@ParameterizedTest`, …) |
| `poi-ooxml` | 5.4.1 | **6.0.1** | test (xlsx oracle) | |
| `jackson-databind` | 2.21.4 | **2.23.1** | test (canonical JSON oracle) | |
| `commons-csv` | 1.10.0 | **1.14.1** | test (CSV oracle) | |
| compiler / surefire / jar / resources / install / enforcer plugins | 3.13.0 / 3.5.2 / 3.4.2 / 3.3.1 / 3.1.3 / 3.5.0 | 3.16.0 / 3.7.0 / 3.5.1 / 3.5.0 / 3.2.0 / 3.7.0 | build | |

Nothing touches suci-server's RoaringBitmap 0.9.25, Jena 6.4.0, commons-lang3 or postgresql pins.

**Licence-relevant**: slf4j-api (MIT) becomes a compile dependency of `tools-concurrent`; no other non-test dependency. Upstream added
Drishti brand SVGs (Sūci keeps its own).

### 1.2 Drishti Lake 0.9.4 → 0.10.0

**0.9.5 (2026-12-11)**: the i10 rename only (`com.ash.drishtiplatform.lake`), pins Tools 1.2.0. Python unchanged but its version.

**0.9.6 (2026-12-12)**
- `managed: true|false` lake key (default true): `Lake.managed()`, `Lake.description()`, `Lake.storageRefs()`, `Lakes.managedOf(path)`;
  an unmanaged lake must name its `root:`; **loads refuse to write into an unmanaged lake** (G3 F4).
- **Deliberate behaviour change in the data inbox**: a file that names no lake goes to the lake of its kind's single enabled connector,
  not the inbox default (`Routes.Packs.lakesServing/lakeOf`, `Routes.Route.lakeBy`; the 0.9.5 `Route` constructor is kept).
- `docs/POSTGRES.md`: reading a lake's Delta tables from PostgreSQL with pg_duckdb.

**0.10.0 (2026-12-15): PostgreSQL and Aerospike stores**
- New modules **`lake-rowstore`** (segment log: CAS commits, undo, delete dates, time travel, rewrite, sweep; `FileFormat.ROWS`),
  **`lake-postgres`** (writer via `COPY … BINARY`, reader, checkpoints, `PgPushdown`), **`lake-aerospike`** (writer, reader, log, strong
  consistency check with `database.accept-ap-risk`), and a containers test kit (`DbContainers` in `lake-tck`, `-Pcontainers`).
- `target.format: postgres | aerospike` through the one loader; `Stores.builtIn` serves them (`PgLakes`, `AerospikeLakes`).
- Public surface added: `lake.read.SqlRelation` (+ `TableSnapshot.sqlRelation()`, a default method), `lake.postgres.connect.PostgresDatabase`.
- Python: `contracts.core_schema()` reads via `importlib.resources` (fixes zip/wheel import), refuses `target.format: postgres`
  (Java loader only), `config.py` knows `managed`.
- Parity kit: 3 new cases (`load/database-block-login-only`, `read/null-partition-value`, `read/repeated-id-newest-load-wins`),
  postgres and aerospike rows behind `tck.py --containers`; `compare_results.py` `BEYOND` gains `postgres`, `aerospike`.

**API breaks**: none for Sūci. The lake `api-surface.txt` diff (renamed) is **additions only**. Every class suci-server imports
(`LakeRuntime`, `LakeOptions`, `spi.Expr/ScanRequest/RowScan/Row/TableRef/AsOf`, `load.LakeLoad`) is byte-identical after the rename;
`load.Stores` changed only to add the two formats. `FileFormat.ROWS` is a new enum constant: suci-server has no `switch` over
`FileFormat` (checked), so no exhaustiveness break.

**Java level**: Lake 0.10.0 is still `maven.compiler.release` 21 upstream (the seed rule turns it into 25, as at Sprint 0). Lake's JUnit
(5.12.2) and plugins (3.13.0 …) did **not** move.

**Third-party additions**
| Artifact | Version | Scope | Licence | Present offline? |
|---|---|---|---|---|
| `org.postgresql:postgresql` | 42.7.11 | compile (`lake-postgres`, so `lake-load`) | BSD-2-Clause | yes (= suci-server's pin) |
| `com.aerospike:aerospike-client-jdk21` | 10.5.0 | compile (`lake-aerospike`, so `lake-load`) | Apache-2.0 | yes |
| ├ `org.gnu:gnu-crypto` | 2.0.1 | compile (transitive) | **"The GNU General Public License"** (pom) | yes |
| ├ `org.luaj:luaj-jse` | 3.0.1 | compile (transitive) | MIT | yes |
| ├ `org.mindrot:jbcrypt` | 0.4 | compile (transitive) | ISC | yes |
| └ `org.yaml:snakeyaml` | 2.4 | compile | Apache-2.0 | yes (already pinned) |
| `org.testcontainers:testcontainers` | 2.0.5 | test; **optional compile in `lake-tck`** | MIT | yes, with docker-java 3.7.1, duct-tape 1.0.8, commons-compress 1.28.0, jna 5.17/5.18 |
| Tools | 1.2.0 (upstream pin) | | | Sūci pins its own port (0.2.0 = Tools 1.3.0; 1.3.0 is a superset of 1.2.0) |

No change to delta-kernel (so **RoaringBitmap stays 0.9.25**), Iceberg, Parquet, Jackson 2.21.4, commons-lang3 3.17.0 in the lake BOM,
so the suci-server overrides (commons-lang3 3.22.0, RoaringBitmap 0.9.25, Jena exclusions) stay valid.

**Licence-relevant (the one real issue of this port)**: `lake-load` now depends on `lake-aerospike`, which brings the Aerospike client and
with it **`gnu-crypto` 2.0.1, labelled GPL** (GNU Crypto is distributed as GPL with a library exception, but the pom says only "The GNU
General Public License"). suci-dock → lake-load puts it on **suci-app's runtime class path**. suci-app's licence scan
(`license-maven-plugin`, `failOnBlacklist`, excluded `GPL` / `GNU General Public License`) either fails `verify` or, because excluded names
are matched as strings, lets a GPL-labelled jar through; both are unacceptable for a proprietary product. Decision needed, see 6.1.
Test only, not shipped: the Aerospike server image used by the containers part is Community Edition (AGPL); the PostgreSQL image is
`postgres:17-alpine`. Both images are already in the local Docker cache.

---

## 2. Sūci's own changes since seeding

| Repo | Commits after the seed | Files | Conflict with upstream? |
|---|---|---|---|
| suci-tools | `f8e4135`, `3a12f57`: the Sūci logo | `brand/suci_tools-*.svg` (4) | **yes, add/add**: upstream 1.2.0 added `brand/drishti_tools-*.svg`, which the rename turns into the same four names. Keep Sūci's (`git checkout HEAD -- brand/`). |
| suci-lake | `a1e8a31`: pytest temp in `.pytest_tmp` | `python/.gitignore`, `python/pyproject.toml` | no real conflict: `pyproject.toml` conflicts only on the version line; the `[tool.pytest.ini_options]` block survives. |

The seed commits themselves also carry **hand edits beyond the rename script** (found by replaying `suci-platform/tools/seed_from_drishti.py`
on v1.1.0 / v0.9.4 and diffing with the seed commits: 19 files in tools, 35 in lake): versions 0.1.0, own `outputTimestamp`, README,
CHANGELOG, LICENSE, BUILD_AND_IDE, `ORIGINS.md` banner, the tools POM descriptions ("for the Sūci platform"), the stricter Sūci
`NoProductNameTest`, lake Python/CI scripts moved from JDK 21 to 25 (`java-25-openjdk-amd64`, `JavaSE-25`, `JDK 25 or later`),
`check_launchers.py` `suci-*.code-workspace`, `SPLIT_EXEMPTIONS.md` count (54), and `api-surface.txt` regenerated under JDK 25
(`sealed interface Expr`). Because the port merges **changes** (base = renamed old tag), these edits are kept wherever upstream did not
touch the same lines; where it did, they show up as conflicts (section 3.3).

---

## 3. Port method

### 3.1 Verdict on "apply the upstream diff through the rename map"

It works, with two adjustments:

1. **The rename map must learn the i10 prefix.** `seed_from_drishti.py` maps `com.ash.tools` / `com.ash.lake`; upstream is now
   `com.ash.drishtiplatform.tools` / `.lake`. Note `suci-lake/tools/split/l3_rename_packages.py` is **not** the Drishti→Sūci map: it is
   the historic host→Lake map (`com.ash.drishti.*` → lake packages) the parity kit uses to build the reference. The Drishti→Sūci map is
   `suci-platform/tools/seed_from_drishti.py`.
2. **Rewrite trees, not patch text, and let git do a 3‑way merge.** A rewritten patch applied with `git apply -3` fails (the
   preimage blobs are not in the Sūci repo; `git apply` is all-or-nothing and gave up on the POMs in the trial). What worked: commit the
   renamed old tag and the renamed new tag as two parentless-chain commits inside the Sūci repo (`git commit-tree`, no checkout), then
   `git cherry-pick -n` the second onto Sūci HEAD. Git does a real 3‑way merge (base = renamed old tag, ours = Sūci HEAD,
   theirs = renamed new tag), follows renames, keeps Sūci's commits and hand edits, and leaves only true overlaps as conflicts.

### 3.2 Procedure (per repo; tools first)

```bash
W=$HOME/suci-bench-scratch/port-<repo>          # never /tmp
U=$HOME/IdeaProjects/drishti-platform/drishti-<repo>
mkdir -p $W/base $W/target
git -C $U archive <old-tag> | tar -x -C $W/base      # tools v1.1.0 | lake v0.9.4
git -C $U archive <new-tag> | tar -x -C $W/target    # tools v1.3.0 | lake v0.10.0
python3 -I premap.py $W/target                        # 3.4 below (no-op on base)
python3 -I ~/IdeaProjects/suchi-platform/suci-platform/tools/seed_from_drishti.py <tools|lake> $W/base
python3 -I ~/IdeaProjects/suchi-platform/suci-platform/tools/seed_from_drishti.py <tools|lake> $W/target

cd ~/IdeaProjects/suchi-platform/suci-<repo> && git switch -c port/<upstream-version>
tree() { GIT_INDEX_FILE=$W/idx GIT_WORK_TREE=$1 git add -A && GIT_INDEX_FILE=$W/idx git write-tree; rm -f $W/idx; }
CB=$(echo "vendor: Drishti <X> <old> renamed" | git commit-tree $(tree $W/base))
CT=$(echo "vendor: Drishti <X> <new> renamed" | git commit-tree $(tree $W/target) -p $CB)
git -c merge.renameLimit=5000 cherry-pick -n $CT      # then resolve (3.3), fix (3.5), commit as the owner
rm -rf $W
```

(The two vendor commits stay unreferenced and are pruned by gc; tag `$CT` as `vendor/drishti-<repo>-<new>` if the next port should
start from it: then the next base is already in the repo.)

### 3.3 Conflicts the trial produced, and how to resolve them

**suci-tools (19 files)**
| Files | Resolution |
|---|---|
| `java/pom.xml`, `java/tools-bom/pom.xml`, 10 module POMs | version lines only (1.3.0 vs 0.1.0): take **0.2.0**; keep Sūci's description line and set a new `outputTimestamp` |
| `brand/suci_tools-*.svg` (4) | keep Sūci's |
| `README.md`, `docs/BUILD_AND_IDE.md` | keep Sūci's text, add the new modules' content by hand (Zips, HttpClients, JvmTemp, FileReplace, Retry*, root `run-configs/`) |
| `NoProductNameTest.java` | merge both: Sūci's pattern plus upstream's intent. Use `com\\.ash\\.drishti\\w*\\b` (covers `com.ash.drishti` and `com.ash.drishtiplatform`) instead of either side's single prefix |

Merged "cleanly" but must be **reverted to ours**: `CHANGELOG.md` (it took Drishti's 1.2.0/1.3.0 entries, the i10a compatibility
table and the rewritten historic lines) and `docs/ORIGINS.md` (historical page; keep as is).

**suci-lake (18 files)**
| Files | Resolution |
|---|---|
| `java/pom.xml`, `java/lake-bom/pom.xml`, 12 module POMs | versions: **0.2.0**; `suci.tools.version` **0.2.0** (upstream says 1.2.0) |
| `python/pyproject.toml`, `python/suci_lake/__init__.py` | version **0.2.0**; keep the pytest block |
| `CHANGELOG.md` | keep ours, write the Sūci entry (4.2) |
| `README.md`, `docs/BUILD_AND_IDE.md` | keep Sūci's, add the five-store content by hand |

### 3.4 What does not rename cleanly (the trial's leftovers) and the fixes

1. **The i10 prefix** (both repos). Pre-map before the seed script (or, better, fold into `seed_from_drishti.py` as the first rules):
   `com.ash.drishtiplatform.tools|lake` → `com.ash.tools|lake`, the regex-escaped forms (`com\\.ash\\.drishtiplatform\\.…` and
   `com\\\\.ash\\\\.drishtiplatform\\\\.…`), **the slash form in text** (`com/ash/drishtiplatform/lake/…`, used by `tools/ci/coverage.py`
   and `lake-guards/…/Sources.java`; the trial's first pre-map missed it), and the folders `com/ash/drishtiplatform/{tools,lake}` →
   `com/ash/{tools,lake}`. Do not extend `move_packages()` as is: it moves to `d.parent / new`, which would give
   `com/ash/drishtiplatform/suci/tools`.
2. **References to other Drishti products** stay Drishti, and the guards must ban both old and new spellings:
   `com.ash.drishtiplatform.framework|rachana|api` appears in enforcer `bannedDependencies` (tools and lake POMs), lake
   `ModuleRulesTest`, `NamesNoHostTest.HOST_PACKAGE`. Keep Sūci's `com.ash.drishti*` / `com.ash.lake*` / `com.ash.rachana*` excludes and
   add `com.ash.drishtiplatform*:*`; in the tests use `com\.ash\.drishti\w*\b`.
3. **Parity-kit host map, do not take upstream's hunks.** Upstream's i10 rename also rewrote the *keys* of
   `tools/split/l3_rename_packages.py` (`com.ash.drishti.plugin.delta` → `com.ash.drishtiplatform.framework.plugin.delta`, …) and the
   host side of `tools/bench/bench.py` (`TO_HOST`, `HOST_SIDES`). Those keys name the packages of Drishti at the freeze commit
   `9ce7c3170`, which really are `com.ash.drishti.*`; upstream's new keys would break `make_reference.py` and the bench if anyone reran
   them. Revert both files' key changes to Sūci HEAD; take only `BEYOND` in `compare_results.py` and the `make_reference.py` line
   (which renames to a no-op).
4. **New files carry upstream versions**: `java/lake-rowstore|lake-postgres|lake-aerospike/pom.xml` say 0.10.0 → 0.2.0.
5. **New brand words** in code that came in after the seed: `Lake.java` ("a lake Drishti does not write to"), `Lakes.java` (same, in an
   error message), `LoadConfig.java` (error message "… Drishti is to own it"), `RetryTest.java` (`drishti.retry.*` test keys), and
   `docs/POSTGRES.md` / `docs/GUIDE.md` (Drishti server, Drishti process). User-facing messages should say Sūci or "this product". Lake's
   `NamesNoHostTest` (`Drishti(?! Lake)`) and the "host-word files only shrink" count (54 in `SPLIT_EXEMPTIONS.md`) will flag what the
   rename left; reword rather than raise the count. Older `drishti.py` / `drishti.dataload.*` mentions were already in the seed and are
   not new debt.
6. **Java level and JDK paths**: no action. The seed rule turns `release>21` into 25 for every Lake POM, including the new ones; the
   Python/CI files Sūci edited for JDK 25 were not touched upstream around those lines, so they merged with Sūci's text. Grep the merged
   trees for `JDK 21|java-21|JavaSE-21|release>21` anyway (the trial found none).
7. **`api-surface.txt`**: merged cleanly in both repos, but regenerate with each guard's rewrite mode under JDK 25 and diff against the
   merge; expect no change except ordering/`sealed` lines.
8. **Python**: `drishti_lake` → `suci_lake` folder and text renamed by the seed script; the new docstrings that name
   `com.ash.drishtiplatform.lake.…` become `com.ash.suci.lake.…` through the pre-map.

### 3.5 Parity kit: reference results and known differences

- **No regeneration needed.** Upstream did not change `tck/results/reference-9ce7c3170.jsonl.gz` or `tools/split/known-differences.txt`
  between 0.9.4 and 0.10.0. The 3 new cases and the postgres/aerospike rows have no reference line and are classed "beyond" by
  `compare_results.py` (cases the host's kit never had), then held to their Delta case. Sūci's `known-differences.txt` (3 undo lines) stays.
- `compare_results.py` fails on "listed but now identical" lines. If a known difference disappears after the port, delete that line;
  do not regenerate the reference to make it pass.
- Regenerating the reference (`make_reference.py`) would need the Drishti framework at `9ce7c3170` and its build: not needed and not
  advisable here. It only works with the **old** `l3_rename_packages.py` keys (3.4 item 3).
- `tck/python-differences.txt` stays as is unless the run says otherwise (upstream did not change it); the Python row must still equal its
  Delta case for the new cases. The postgres/aerospike rows are Java-loader only (TCK.md).

---

## 4. Versions, CHANGELOG, suci-server

### 4.1 Versions

Confirmed **suci-tools 0.2.0** and **suci-lake 0.2.0**. Both are additive (no API removed), Sūci is pre-1.0, and each got a real
feature set (Tools: four new helpers; Lake: two stores, a public SQL surface, an inbox behaviour change). A patch number would hide the
inbox change and the new runtime dependencies. One Sūci minor per upstream port keeps the mapping easy to read: 0.1.0 = Tools 1.1.0 /
Lake 0.9.4, 0.2.0 = Tools 1.3.0 / Lake 0.10.0. Tag `v0.2.0` in each repository (the server takes its libraries from release tags).

### 4.2 CHANGELOG wording

suci-tools:
```
## 0.2.0 (<date>)

Ported from Drishti Tools 1.3.0 (was 1.1.0), through the Sūci rename (com.ash.suci.tools).
- New: Zips (tools-codec), HttpClients (tools-net), JvmTemp and FileReplace (tools-files), RetryPolicy, RetryTracker and RetryBoard
  (tools-concurrent, which now depends on slf4j-api); HeaderAndLineCap.withoutHeader(mark, lines) in the guards kit.
- The public API only grew. Java 25 is required (enforcer [25,26)).
- For contributors: JUnit 6.1.3, Apache POI 6.0.1, Jackson 2.23.1 and Commons CSV 1.14.1 (test oracles), build plugins as upstream;
  launchers in run-configs/ at the root.
```
suci-lake:
```
## 0.2.0 (<date>)

Ported from Drishti Lake 0.10.0 (was 0.9.4, so 0.9.5, 0.9.6 and 0.10.0), through the Sūci rename (com.ash.suci.lake, suci_lake);
builds on Sūci Tools 0.2.0.
- PostgreSQL and Aerospike stores (modules lake-rowstore, lake-postgres, lake-aerospike): target.format postgres | aerospike through
  the one loader; SqlRelation and PostgresDatabase are the public face for a host.
- managed: true|false lake key; loads refuse an unmanaged lake.
- Behaviour change: an inbox file that names no lake goes to its kind's single connector's lake.
- Python: contract schema read through importlib.resources; postgres refused by the Python loader.
- Parity kit: three new cases; postgres and aerospike rows with tck.py --containers. Reference results unchanged.
- <the Aerospike decision of 6.1, in one line>
```

### 4.3 suci-server changes

- `suci-server/java/pom.xml`: `suci.tools.version` 0.1.0 → **0.2.0**, `suci.lake.version` 0.1.0 → **0.2.0**. No other pin moves:
  postgresql 42.7.11 already matches the lake's; RoaringBitmap 0.9.25 still comes from delta-kernel; Jena exclusions unchanged.
- **Code: no change required.** suci-server uses `tools-settings` (`SettingsFile`, `SettingSpec`, `Secrets`, `Placeholders`) and
  `lake-api`/`lake-load` (`LakeRuntime`, `LakeOptions.builder`, `spi.Expr/ScanRequest/RowScan/Row/TableRef/AsOf`, `load.Stores`,
  `load.LakeLoad`); all identical after the rename, except `Stores.of` gaining two formats. No `switch` over `FileFormat`; nothing uses
  `lake.inbox` (so the routing change does not reach the server).
- **New runtime class path for suci-dock/suci-app**: lake-rowstore, lake-postgres, lake-aerospike, aerospike-client-jdk21, gnu-crypto,
  luaj-jse, jbcrypt (and postgresql, already there). `Stores` builds `PgLakes` and `AerospikeLakes` in static fields; `AerospikeLakes`
  does not import Aerospike client classes at the top level, so the client is only loaded when an `aerospike://` lake is used.
- **slf4j-api**: suci-tools 0.2.0 asks 2.0.20, the lake BOM 2.0.18; with tools-bom imported first, Maven takes 2.0.20. Check with
  `dependency:tree` that the server ends on one copy.
- **Licence scan**: resolve 6.1 before running suci-app `verify`.
- Enforcer `bannedDependencies` in suci-server (`com.ash.drishti*:*`) already covers `com.ash.drishtiplatform.*`.

---

## 5. Build order and verification

Rules for every step: Maven **offline** (`-o`, heavy.sh sets it) with `-Dmaven.repo.local=$HOME/suci-bench-scratch/lake-m2`; never write
`~/.m2`; never `/tmp`: `export TMPDIR=<repo>/build-tmp` (git-ignored; remove after); heavy builds through `~/.cache/drishti-lanes/heavy.sh`
(30 min cap per job: set `HEAVY_TIMEOUT` with a reason for the lake check).

```bash
R=-Dmaven.repo.local=$HOME/suci-bench-scratch/lake-m2
# 1. tools
cd suci-tools/java && TMPDIR=$PWD/../build-tmp ~/.cache/drishti-lanes/heavy.sh ./mvnw $R clean install      # verify + install 0.2.0 into lake-m2
# 2. lake: build, guards, TCK twice, reference comparison, Python row
cd suci-lake && TMPDIR=$PWD/build-tmp HEAVY_TIMEOUT=90m ~/.cache/drishti-lanes/heavy.sh python3 tools/ci/check.py
cd suci-lake && TMPDIR=$PWD/build-tmp HEAVY_TIMEOUT=60m ~/.cache/drishti-lanes/heavy.sh python3 tools/ci/check.py --skip-build --containers   # PostgreSQL and Aerospike rows (images are cached locally)
cd suci-lake/java && TMPDIR=$PWD/../build-tmp ~/.cache/drishti-lanes/heavy.sh ./mvnw $R install -DskipTests
cd suci-lake/python && python3 -m pytest      # .pytest_tmp, per a1e8a31
# 3. server
cd suci-server/java && TMPDIR=$PWD/../build-tmp ~/.cache/drishti-lanes/heavy.sh ./mvnw $R clean verify     # includes suci-app licence scan
```
(`check.py` passes `MAVEN_ARGS` to `mvnw`; set `MAVEN_ARGS="-o $R"` if it does not already carry the repo option.)

### 5.1 Offline repository check (`~/suci-bench-scratch/lake-m2`)

**Lake 0.10.0: complete.** postgresql 42.7.11, aerospike-client-jdk21 10.5.0 (+ gnu-crypto 2.0.1, luaj-jse 3.0.1, jbcrypt 0.4,
snakeyaml 2.4), testcontainers 2.0.5 (+ bom, docker-java-api/transport/transport-zerodep 3.7.1, duct-tape 1.0.8, commons-compress
1.28.0, jna) are all present. Lake's JUnit and plugins did not move.

**Tools 1.3.0: the build/test toolchain is missing.** Missing from lake-m2:
| Missing | Also in `~/.m2` (read-only)? |
|---|---|
| `org.junit.jupiter:junit-jupiter{,-api,-engine,-params}:6.1.3`, `org.junit.platform:junit-platform-{commons,engine,launcher}:6.1.3` (the junit-bom 6.1.3 pom is present) | no |
| `org.apache.poi:poi`, `poi-ooxml`, `poi-ooxml-lite` 6.0.1 (and whatever of their closure differs from 5.4.1's) | no |
| `com.fasterxml.jackson.core:jackson-databind`, `jackson-core` 2.23.1, `jackson-annotations` 2.23, `jackson-bom` 2.23.1 (+ its parent) | no |
| `maven-compiler-plugin` 3.16.0 | **yes** |
| `maven-jar-plugin` 3.5.1 | **yes** |
| `maven-surefire-plugin` 3.7.0 and `surefire-junit-platform` 3.7.0 (+ surefire-api/booter/common 3.7.0) | no |
| `maven-resources-plugin` 3.5.0, `maven-install-plugin` 3.2.0, `maven-enforcer-plugin` 3.7.0 (+ enforcer-api/rules 3.7.0) | no |
Present: `slf4j-api` 2.0.20, `commons-csv` 1.14.1, `opentest4j` 1.3.0, `apiguardian-api` 1.1.2, `jspecify` 1.0.0.
The plugins' own transitive dependencies cannot be listed exactly without a networked resolution; expect a few more plexus/maven-shared
artifacts.

Two ways forward (owner's call, since Maven never fetches from here):
- **A.** One owner-approved online fill of lake-m2 (e.g. `mvn dependency:go-offline` + `dependency:resolve-plugins` on the ported
  suci-tools tree, with `-Dmaven.repo.local=…/lake-m2`), then everything offline.
- **B.** Port all of Tools 1.3.0's code but keep Sūci's current test-oracle and plugin pins (JUnit 5.12.2, POI 5.4.1, Jackson 2.21.4,
  Commons CSV 1.10.0, plugins 3.13.0/3.5.2/…); move them later. These are test/build-only (upstream itself files them "for contributors"),
  the Tools tests use only JUnit 5 API, and lake/server stay on JUnit 5.12.2 and the same plugins anyway. Recommended if the online
  fill is not wanted now; say so in the CHANGELOG.

---

## 6. Risks and effort

### 6.1 Risks

1. **GPL-labelled `gnu-crypto` reaches suci-app** (via lake-load → lake-aerospike → aerospike client). Options, best first:
   - **(a) Drop Aerospike from Sūci Lake** (do not take `lake-aerospike`, its lines in `Stores`, the BOM, the reactor, the dependency
     allow-list, the TCK row). Sūci's stores are Delta/Iceberg/files plus PostgreSQL (the Card Catalog is already on PostgreSQL); no
     Sūci requirement names Aerospike. Costs a recorded divergence in every future port (a small, stable hunk set). Recommended.
   - (b) Keep the module, exclude `aerospike-client-jdk21` (or only `gnu-crypto`) in suci-server's dependency on lake-load, and refuse
     `aerospike://` lakes in Sūci's config. Works because the client loads lazily, but an `aerospike` format would fail with
     `NoClassDefFoundError`, and the exclusion has to be repeated in every consumer.
   - (c) Keep everything and record a licence review accepting GNU Crypto's library exception. Needs a legal decision; the scan
     configuration would need an explicit allowance.
2. **Offline toolchain gap for Tools** (5.1): blocks step 1 unless A or B is chosen.
3. **Silent wrong merges**: CHANGELOG/ORIGINS (tools) merged without conflict but with Drishti content; `l3_rename_packages.py` and
   `bench.py` merged upstream's wrong host keys. The resolution list (3.3, 3.4) must be followed file by file, not by "no conflicts left".
4. **Guard churn**: Sūci's product-name and host-word guards will flag new Drishti words (3.4 item 5); budget for rewording.
5. **Inbox routing behaviour change** (0.9.6): no suci-server use today, but any later Sūci use of `lake.inbox` inherits the new rule.
6. **Container part needs Docker**; images are cached, but a run pulls nothing only if the tags match (`postgres:17-alpine`,
   `aerospike/aerospike-server:8.1.2.5`). If (a) is chosen, only PostgreSQL is needed.
7. **Enforcer `[25,26)`** in Tools refuses JDK 26; fine today.
8. **Release timing**: `r2` is tagged at S12 close. This port changes library versions under the server; land it either fully before the
   `r2` gate (with green server verify) or right after `r2`, not halfway.

### 6.2 Effort

| Repo | Work | Estimate |
|---|---|---|
| suci-platform | fold the i10 pre-map (incl. slash form, folder move fix) into `seed_from_drishti.py` | 1–2 h |
| suci-tools | rename + cherry-pick, 19 conflicts (mostly version lines), CHANGELOG/README, NoProductNameTest merge, api-surface regenerate, build | 0.5 day (+ the offline fill, or option B) |
| suci-lake | rename + cherry-pick, 18 conflicts, 3 new POM versions, revert l3/bench keys, guard patterns, brand words, (Aerospike removal if 6.1 a: +2–3 h), check.py with TCK and reference compare, containers part, Python tests | 1–1.5 days |
| suci-server | two properties, dependency tree and slf4j check, licence scan, full verify | 2–4 h |
| Total | | about 2–2.5 working days, one lane, sequential (tools → lake → server) |

Model routing per the standing rule: Fable gate on this plan and the 6.1 decision; Opus for the lake merge and guard fixes; Sonnet for
tools and server; Haiku for the version-line conflicts.

---

## Review fixes (Fable)

How each must-fix item of the Fable review (HOLD) and the owner's decisions were applied in the port lanes (`port-drishti` branches in
`suchi-platform-lanes/port-{tools,lake,server,platform}`; not merged, not pushed).

- **Owner decision (b), Aerospike.** `lake-aerospike` ported into suci-lake as upstream has it. suci-server: `suci-dock` excludes
  `com.aerospike:*` from `lake-load` (so gnu-crypto, luaj and jbcrypt go too); the parent POM's enforcer has a second
  `bannedDependencies` rule (`com.aerospike:*`, `org.gnu:gnu-crypto`, `org.luaj:*`) that fails the build of any module, suci-app included,
  if one reaches a class path; `SuciConfig.Lake` and `LakeEditions` refuse `format: aerospike` or an `aerospike:` root with one sentence
  ("Sūci Server does not support aerospike lakes (the Aerospike client is left out of its build for licence reasons): use a delta or
  iceberg lake."), tested in `SuciConfigTest` and `LakeEditionsTest`.
- **Owner decision, the online fill.** One online `clean verify dependency:resolve-plugins maven-install-plugin:3.2.0:help` of the
  ported suci-tools tree with `-Dmaven.repo.local=~/suci-bench-scratch/lake-m2` (369 downloads; Tools' versions taken as upstream has
  them). Everything after it ran offline (`-o`). Lane artifacts were installed only into a full copy (`cp -a`) `port-m2`, deleted at the end.
- **1. SKIP_DIRS / `target`.** Snapshots extracted into `old/` and `new/`. `seed_from_drishti.py` (port-platform) now matches
  `SKIP_DIRS` below the given folder only, and maps the i10 prefix first (dotted, slash, `\\.`-escaped, `\.`-escaped and Windows forms,
  and the package folders `com/ash/drishtiplatform/{tools,lake}` → `com/ash/{tools,lake}`; other Drishti products untouched); it also maps
  the raw-regex and Windows forms of `com.ash.tools|lake` to Sūci. Renamed diff checked before the cherry-pick: tools **51 files**
  (+2021/−97), lake **138 files** (+15259/−147).
- **2. Brand.** `git checkout HEAD -- brand/` in both repos after the cherry-pick (tools: 4 add/add conflicts; lake: the renamed
  old/new lake SVGs turned out identical, so nothing would have changed, but ours were restored anyway). Sūci's art is unchanged.
- **3. Server load path.** `LakeEditions` pins its runtime: `lake.lakes.dir` = `<work>/no-lake-files` (never made; removed at start if
  present) and `lake.lakes.files` = blank, set after the caller's options so they win; the runtime reads nothing from the process
  (`LakeOptions.builder`) and has no settings. `LakeEditionsTest.noLakeFileOutsideTheDockRefusesAnAppend` (delta and iceberg) plants an
  unmanaged lake whose root covers the Dock's lake in the pinned folder, in another folder named by `-D` properties and by the caller's
  options, and proves the append succeeds and the runtime sees no lake file. Per-append cost: see the server line below.
- **4. Licence scan.** suci-app's `license-maven-plugin` is now an allow-list (`includedLicenses`: Apache-2.0, MIT, MIT-0,
  BSD-2/3-Clause, EPL-2.0, EDL 1.0, CC0, and "CDDL + GPLv2 with classpath exception" for jakarta.annotation-api), with more merges for the
  spellings already present, plus a longer deny-list (GPL, AGPL, LGPL, SSPL in the usual spellings, including "The GNU General Public
  License"). LGPL-2.1-only is not on the deny-list because logback is EPL-2.0 or LGPL-2.1 (the allow-list passes it on EPL-2.0). Plus the
  enforcer guard of decision (b).
- **6. Leftover wording.** RetryTest/FileReplaceTest headers → Sūci Tools' header; `drishti.retry` → `app.retry`; both
  `*.code-workspace` and `check_launchers.py` no longer cite LAUNCHER_STANDARD.md in the Drishti repository; README/BUILD_AND_IDE
  conflicts resolved to Sūci's text (no "Drishti family", no `com\ash\drishtiplatform`); tools ORIGINS and CHANGELOG kept ours with a port
  entry; Lake.java, Lakes.java, LoadConfig.java, README and docs/POSTGRES.md reworded ("this library", "this product", "Sūci Lake",
  "the host server"). Guards: tools `NoProductNameTest` uses `com\\.ash\\.drishti\\w*\\b`; lake `NamesNoHostTest.HOST_PACKAGE` the same;
  lake `ModuleRulesTest` keeps Sūci's `contains("com.ash.drishti")`; both enforcer ban lists keep `com.ash.drishti*`, `com.ash.lake*`,
  `com.ash.rachana*` and add `com.ash.drishtiplatform*`. `l3_rename_packages.py` and `bench.py` reverted to Sūci HEAD.
  Exit check: `git grep -i drishtiplatform` hits only the enforcer exclude (both repos) and the guard test's positive case (tools);
  `git grep -i "project drishti"` hits only `OLD_LINE` in lake `tools/split/l3_rename_packages.py`, which is Sūci's file kept as
  instructed (the historic header the parity-kit rewrite replaces).
- **7. Version pins.** suci-platform `platform.yaml` and README tables: Tools 0.2.0 / Lake 0.2.0, "ported from Drishti Tools 1.3.0 /
  Lake 0.10.0".
- **8. Maven repository.** Every lake step (check.py with `--containers`, tck.py, mvnw from pytest helpers) ran with
  `MAVEN_ARGS="-o -Dmaven.repo.local=~/suci-bench-scratch/port-m2"`; `~/.m2` checked afterwards.
- **9. Commits.** One port commit per repo on top of main, author Ashutosh Sinha with the repo-local email, no attribution lines; the
  vendor trees were made with `commit-tree` and taken with `cherry-pick -n`, so they are in no branch; no vendor tag or branch was made.
- **Review notes.** Lake docs/GUIDE.md and Sūci Server docs/LIMITS.md: a postgres lake in a bank deployment sets
  `database.tls.enabled: true`. Tools docs/guides/CODEC.md: Zips limits (lexical containment, no entry-count cap; nothing calls Zips yet).
- **Results (2026-12-19, offline, JDK 25, port-m2).** suci-tools `clean install`: 153 tests, 0 failures, 1 skipped (LibreOffice).
  suci-lake `check.py --containers`: all green (build and guards, containers part, interop 12/12, Python 151 passed, kit 702 results
  stable over two runs, coverage gates, reference: 93 identical, the 3 known differences, 606 beyond); `tck.py --containers`: 845 results,
  compare green (749 beyond, postgres and aerospike rows included); surefire XMLs 650 tests, 0 failures, 1 skipped. suci-server
  `clean verify`: 725 tests (main 720 + 5 new), 0 failures, 4 skipped, after re-running two load-induced failures (run 1: suci-graph-pg
  BulkLoader tests, "too many clients already" on the shared PostgreSQL; run 2: the K-S timing test
  `GraphLeakageServerTest.aHiddenDomainKgAndAMissingOneTakeTheSameTimeToRefuseARouteChange`, 12/12 green on re-run); enforcer and
  licence allow-list green; no Aerospike, gnu-crypto or luaj jar in the suci-app jar; one slf4j-api (2.0.18, not 2.0.20 as 4.3 expected).
  Per-append cost (`LakeEditionsTest.perAppendCost`, Delta, 60 appends after 20 warm-up, machine load about 60): main (Lake 0.1.0)
  median 29.8 ms, p90 39.6 ms; port (Lake 0.2.0, pinned) median 26.9 ms, p90 34.4 ms; the lake-file lookup itself 6 µs before
  (it failed fast: no install folder) and 3 µs after (the empty pinned folder). The check adds nothing measurable.
