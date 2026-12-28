# Windows portability: work list (from the Opus sweep, 2026-12-28)

Owner decision: Sūci runs on Linux and Windows. We build as if Windows is available; the owner tests on Windows later. Until then the docs say "not yet tested on Windows by us". This list came from a grep sweep; nothing was run on Windows.

Already Windows-aware (no change): path keys use `replace('\\','/')`; LoaderProcess picks `java.exe`; tools `FileReplace` retries refused replaces; LakeFiles, LocalMasterKeys and SigningKeyFile fall back to `setReadOnly()` when POSIX permissions are unsupported.

## suci-server
- No Windows start: `bin/suci-server`, `bin/suci-admin` are sh only; `suci-eval/bin/bench.sh` is bash with a hard-coded `JAVA_HOME`. Add `.cmd`/`.ps1` versions (setting `-Djava.io.tmpdir`); bench honours `SUCI_JAVA_HOME`, with a `bench.ps1` or a note that bench is Linux-only.
- `suci-dock/.../extract/PdfText.java:166` `-XX:ErrorFile=/dev/null`: use `NUL` on Windows.
- `PdfText.java:174` `environment().clear()`: on Windows keep `SystemRoot`, `WINDIR`, `TEMP`, `TMP` (the child JVM needs them).
- `suci-app/.../SuciApplication.java:45`: the system-temp check knows only `/tmp`, `/var/tmp`; add `%TEMP%` and `%LOCALAPPDATA%\Temp`.
- `suci-eval/.../bench/Bench.java:849-864` reads `/proc`: fall back to `OperatingSystemMXBean`.
- Tests only: `SigningKeyTest.java:49` (POSIX), `LakeEditionsTest.java:175` (`/tmp` literal): `@DisabledOnOs(WINDOWS)` or `@TempDir`.

## suci-lake
- `lake-api/.../read/IdMaps.java:70,81`: replaces a memory-mapped file with ATOMIC_MOVE, which Windows refuses. Write a new versioned file and switch to it; delete the old one after unmapping.
- Direct `Files.move(...ATOMIC_MOVE)` bypassing FileReplace: `LocalStorage.java:173,237`, `LocalWriteFileIO.java:113`, `Cycle.java:906`, `Loader.java:607`, `LakeState.java:140`, `config/LakeFiles.java:112`. Route through `FileReplace.atomically`.
- `lake-memory/.../HostChecks.java:117` reads `/proc/meminfo` (returns -1): fall back to the MXBean.
- Tests only: `InboxTest.java:133` symlink: assume or `@DisabledOnOs`.

## suci-ml (optional worker)
- `worker.py:133` `grpc.so_reuseport`: no SO_REUSEPORT on Windows; force one process or one port per child.
- `embed_engine.py:26` `/proc/cpuinfo`: cosmetic; use `platform`.
- `read_text()`/`write_text()` without encoding (`embed_engine.py:38`, `gliner_engine.py:75`, `tools/*.py`): add `encoding="utf-8"`.

## suci-ui, suci-packs, suci-testdata, suci-platform
- Missing `encoding="utf-8"`: `suci-ui/tools/seed_themes.py:19-30`, `check_packs.py:15,18`, `fetch_sources.py:27,33,60`, `repo_brand.py:36-40`.
- `clone_all.sh`, `cluster-kit/kit.sh` bash only; `build_all.py:41` tells users to run `clone_all.sh`: add `clone_all.ps1` or let `build_all.py` clone.

## PostgreSQL on Windows
ltree and btree_gin ship with the EDB installer. pgvector has no stock Windows binary: build with nmake (its README) or use Docker Desktop. pg_textsearch has no Windows build; the schema already skips it.

## Line endings
No repo has `.gitattributes`. With `core.autocrlf=true`, sh scripts copied into Docker images break and checked-in data, golden files and SQL change bytes (hashes and tests break). Add to all ten repos: `* text=auto eol=lf` plus `*.onnx *.pdf *.zip *.part *.gguf *.xlsx binary` (and `*.cmd *.ps1 text eol=crlf`).

## To write new
1. `bin\suci-server.cmd`/`.ps1`, `bin\suci-admin.cmd`.
2. `bench.ps1`, or document bench as Linux-only.
3. `clone_all.ps1`, or `build_all.py` clones.
4. `.gitattributes` in all ten repos.
5. A Windows install section: JDK 25, EDB PostgreSQL 17, pgvector (build or Docker Desktop), Python and uv for suci-ui, Defender exclusions for the lake folders.
6. `@DisabledOnOs(WINDOWS)` on the Linux-only tests, so they are declared (no CI by owner's rule).
