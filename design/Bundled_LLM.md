# Bundled LLM, and the models repository

**Status:** design note, 2026-12-29. Nothing here is built or committed. Figures marked "measured" were read from the code, the disk or `docs/LIMITS.md`; everything else is an estimate the lane must confirm.

It answers two things from the owner:
- "Can we cut an LLM into 49 MB pieces and have that also in Sūci the way we have done for the embedding model? Some small model, and that will become default."
- **Owner direction (2026-12-29, fixed):** the cut embedding model and the cut LLM both live in a **separate repository in the same GitHub organisation**, so suci-server is not built and pushed with them. Pieces stay at 49,000,000 bytes.

**Answer in one paragraph.** Yes. The bundled default is **Granite 3.3 2B Instruct, Q4_K_M** (Apache-2.0, IBM's own GGUF, 1,545,303,328 bytes, 32 pieces), confirmed by the S12 Library Exam before any piece is committed. It is run by **llama.cpp's own `llama-server` as a child process** of the Sūci server (MIT, no Maven artefact), behind a new `LlmProvider` of kind `bundled`. All model pieces and the runtime binaries live in **`suci-platform/suci-models`** (§2), found through one setting, `suci.models.dir`. multilingual-e5-small moves there by an ordinary commit; its bytes stay in suci-server's old history. The provider is built as one lane in **S13**, so the Librarian (S14) has it.

## 1. Should we do it, and which model

**Do it.** Without an LLM, Sūci loses Tier 3 extraction and (from S14) the Librarian, and every install has to stand up a model server before either can be tried. The embedding model showed the pattern works: cut pieces, joined and verified by the server, nothing downloaded at run time.

**What "default" means.** The provider exists out of the box. It does not switch Tier 3 on: `llm_policies` still decide (maker-checker), and production still needs an APPROVED model card (S12). No rule is loosened.

| Candidate | Size (Q4_K_M) | Pieces | Licence | Speed on this machine (measured, LIMITS) | State |
|---|---|---|---|---|---|
| **Granite 3.3 2B Instruct** | 1,545,303,328 bytes (measured) | 32 | Apache-2.0 | reads 106 tokens/s, writes 20 | on disk; hash equals IBM's (`ac71e9e3…`) |
| Phi-4-mini-instruct 3.8B | 2,493,844,416 bytes (measured) | 51 | MIT | reads 84, writes 18 | on disk; converted and quantised here (`79172001…`) |
| A model of 0.5–1B (Apache/MIT) | about 0.4–1.0 GB | 9–21 | varies | not measured | not on disk; needs a download |

**Choice: Granite 3.3 2B.** Reasons:
- It is the smaller of the two models already measured and already approved by the owner (62% of Phi's bytes), and slightly faster.
- The file is the publisher's own GGUF and its hash matches the publisher's. Nothing in its provenance was made by us. Phi-4-mini's GGUF is our conversion, which is one more thing for a bank to trust.
- Apache-2.0 allows redistribution in a proprietary product and carries a patent grant. IBM lists English, French and German among its languages.
- Memory: about 2.2–2.5 GB resident with an 8,192-token context (estimate), against about 3.5 GB for Phi.

**Quality is not measured.** Neither model has sat the Library Exam. The rule:
1. When the S12 exam harness exists, run the Tier 3 set on both models, per language (EN, FR, DE). Both are on disk; no download.
2. **Rule (Fable, S12 exam ruling), applied after the decimal-comma fix to `OutputCheck` and a re-score.** Floor per language, on the full 60 passages: recall ≥ 0.70, relation F1 ≥ 0.50, grounding rejects ≤ 0.20; a score within 0.05 of a floor is rerun once and the worse counts.
   - a) Granite 2B passes EN, FR and DE: bundle Granite.
   - b) Otherwise, Phi-4-mini passes all three: bundle Phi.
   - c) Neither passes all three, but at least one passes EN: bundle the one that passes more languages (Granite on a tie), and only that one. Its card lists the languages passed; Tier 3 on a passage in any other language is held with one sentence (never run and discarded, never silent); LIMITS names the held languages. Granite 3.3 8B stays an operator's own server and sits the same exam before it gets a card; it is not bundled.
   - d) Neither passes EN: nothing is bundled; the existing fallback stands and this note is reopened.
   - The per-language hold (a card field and a check in the Tier 3 runner) is a small item of the S13 bundled lane.
   - **Result (S12 exam, 180 passages, rerun identical at temperature 0):** Granite 3.3 2B fails EN (recall 0.63, grounding rejects 0.31 after the checker fixes). Phi-4-mini passes EN (recall 0.89, relation F1 0.52, grounding rejects 0.12) and fails FR (relation F1 0.20) and DE (recall 0.65, relation F1 0.30, rejects 0.28). **Rule c applies: Phi-4-mini-instruct Q4_K_M is the bundled default, Tier 3 for English only; FR and DE passages are held with one sentence.** Reports: `~/suci-bench-scratch/s12-exam/{granite,phi,phi-rerun}` (signed), to be attached to the card in S13.
5. **Pieces are committed only after step 1**, once, for the winner. `suci-models` history is as permanent as any other (no force-push), so a model committed and then replaced is paid for twice.

**This changes one earlier line.** S12, S14 and S15 say "Phi-4-mini, fallback Granite 2B". With this note: Granite 2B is bundled; Phi-4-mini is the default only under rule 3, and otherwise an optional model an operator may add to the models folder (same pieces format, own card).

**A smaller model (0.5–1B): not now.** Grammar-constrained output makes any model produce valid JSON, but not correct relations. Models under about 1B are weak at relation extraction outside English and at declining unanswerable questions, which are what the Tier 3 floor and the Librarian exam test. The saving would be 0.6–1.1 GB. The cost is a download, a licence review and a real risk of failing the exam. Several small models are also not clean: Gemma and Llama carry their own use terms (not Apache/MIT), and some bank vendor-risk teams refuse models by origin. If the owner wants one tried, it sits the same exam beside Granite 2B before anything is committed (owner question 3).

**What the Librarian will feel like on CPU (estimate from the measured rates).** S14 sends up to 12 passages. At about 250 tokens each that is about 3,000 tokens to read (about 28 s at 106 tokens/s) and about 150 to write (about 8 s): **roughly 35–40 s per answer** with Granite 2B on 12 threads of a loaded machine, more with Phi. The bundled model makes the Librarian work everywhere; it does not make it fast. S14 must send fewer passages by default on the bundled provider or state the figure in LIMITS. A GPU or a larger model behind the same `LlmProvider` is the remedy, by configuration only.

### Licence evidence to file before the first commit
- **Granite 3.3 2B:** the `LICENSE` (Apache-2.0) and the model card from `ibm-granite/granite-3.3-2b-instruct-GGUF` at revision `7cdf86cc…` (the scratch folder has the README and provenance but no LICENSE file: a fetch of a few kB). NOTICE entry naming IBM and Apache-2.0, stating the file is unmodified.
- **Phi-4-mini (only under rule 3):** the MIT `LICENSE` and `PROVENANCE.txt` (both on disk: source revision, safetensors hashes, converted with llama.cpp v1.2.0).
- **llama.cpp:** its MIT `LICENSE` and the third-party licences in its source tree at the pinned commit (cpp-httplib, nlohmann/json and the rest), copied into NOTICE and `THIRD-PARTY.txt`; an SBOM entry with the commit.

## 2. The models repository `suci-models`

**Name and place.** GitHub `suci-platform/suci-models`; local checkout `/home/ashutosh/IdeaProjects/suchi-platform/suci-models`, beside `suci-server`. Proprietary repository; each model folder carries its own licence. No build, no code: files only. Creating it on GitHub is the owner's act.

### Layout: one folder per model
```
suci-models/
  README.md              what this is, the rules below, how suci-server finds it
  .gitattributes         * -text -diff      (every byte as it is, on every system)
  multilingual-e5-small/
    pieces.json          the manifest (manifestVersion 1, pieceBytes 49000000, every file's size and SHA-256)
    model.onnx.part-01 … part-10
    tokenizer.json  config.json
    card.md              the approval card
    LICENSE              the model's own licence text
    PROVENANCE.txt       source URL, revision, publisher's hashes, who converted what with which tool
  granite-3.3-2b-instruct-q4km/
    pieces.json  model.gguf.part-01 … part-32  card.md  LICENSE  PROVENANCE.txt
  runtime/
    llama-server-<version>/
      linux-x64/     pieces.json  llama-runtime.zip  LICENSE  PROVENANCE.txt
      linux-aarch64/ …
      win-x64/       …
```
- The folder layout under a model is exactly what `ModelPieces` and `ModelFolder` read today: `<dir>/<model>/pieces.json`. No code change for the format.
- `runtime` is a reserved name, never a model.
- **A folder never changes once pushed.** Different bytes are a different model: a new folder with a new name (the quantisation or revision in the name), never an edit. `card.md` is the one file that may be corrected.
- `PROVENANCE.txt` is new for the embedder's folder (its facts are in `card.md` and suci-ml's `models.lock` today); `pieces.json` lists it like every other file.
- Cutting stays `bin/suci-model-cut` (and `.cmd`) from suci-server, with the output folder in `suci-models`. `suci-model-cut --verify <folder>` (new, small) checks a folder against its manifest; it is the check before every commit to `suci-models`.
- Pushes go up in batches under 2 GB (GitHub refuses larger ones); every file is under 50 MB.

### What stays in suci-server: the pins, not the bytes
- For each model, the embedder and the LLM alike, suci-server keeps `models/<model>/pieces.json`, `card.md` and `LICENSE` (a few kB), and its entry in `models.lock` v2 (S12: role, source, revision, licence, files with SHA-256). The embedder's `embed_models.sha256` pin is unchanged.
- **The `pieces.json` kept in suci-server is the pin for every piece.** It is packed into `suci-app.jar` as a resource. The `pieces.json` found beside the pieces must be byte-for-byte the same; if not, the model is not loaded and the one sentence says so. So a wrong or tampered models folder is refused before a single piece is read.
- `models.lock` gains two lines: `modelsRepo: suci-platform/suci-models` and `modelsCommit: <40 hex>`, the `suci-models` commit this suci-server commit was tested with. Hashes are the truth; the commit says where to find the bytes.
- So one suci-server commit still names every model byte it runs, which is what an auditor asks.

### How suci-server finds the pieces
**One setting: `suci.models.dir`** (launch setting; environment `SUCI_MODELS_DIR`). It replaces the default of `suci.search.embed.models-dir`, which stays as an override, and serves the bundled LLM and its runtime. The server uses the first that exists:

| Order | Place | Who uses it |
|---|---|---|
| 1 | `suci.models.dir`, if set | an operator with models on a shared or read-only folder |
| 2 | `models` beside `suci-app.jar` | a release distribution, the Docker image |
| 3 | `suci-models` beside the suci-server checkout | a developer; the owner's Windows test |

- Place 3 is worked out by the launchers, not the server: `bin/suci-server` uses `"$here/../../suci-models"`, `bin\suci-server.cmd` and `.ps1` use `%~dp0..\..\suci-models`, and pass `-Dsuci.models.dir=` only if that folder exists and none is set. No symbolic links anywhere (Windows needs elevation for them).
- The folder is only read. Joined files go to `<suci.home>/cache/models/…` as today.
- **None found, or the model's folder missing:** the existing one sentence (embedder unavailable, search answers by words and concepts; bundled LLM unavailable, Tier 3 off), with the path that was looked for. The server starts.

**At build time.** `mvn verify` compiles and runs the fast tests with no `suci-models` at all. Nothing is fetched by Maven.

**At test time.** Tests that read real model files look in `SUCI_MODELS_DIR`, else the sibling checkout:
- `ManifestTest` keeps running everywhere: it reads the `pieces.json` that stays in suci-server.
- `E5TokenizerTest` (reads `tokenizer.json`, 17 MB), `OnnxParityTest` (joins the real pieces, still behind `SUCI_TEST_EMBED_MODEL=1`) and the LLM's real-model test take the folder from there and are **skipped** (JUnit assumption) when it is absent.
- So that a skip never hides a failure, the lead's merge build and the gate run with `SUCI_TEST_REQUIRE_MODELS=1`, which turns "absent" into a failure. The small token-id fixtures stay in suci-server.

**In a release distribution.**
- `bin/suci-dist` (new; `.cmd` too) builds the distribution: `suci-app.jar`, `bin/`, `LICENSE`, `NOTICE`, and `models/` copied from the `suci-models` checkout. Before copying it refuses unless that checkout is at `modelsCommit` with no local change, and every folder passes `--verify`.
- Two flavours: **full** (with `models/`, about 2 GB with Granite) and **no-models** (the operator sets `suci.models.dir`). A bank that runs several nodes can share one read-only models folder.
- **Docker:** the image takes the models from a second build context, `docker build --build-context models=../suci-models …`, and `COPY --from=models` the folders named in the lock into `/opt/suci/models`. The image is otherwise as today.

### Versions and tags
- No force-push and no moved or deleted tags, in `suci-models` as everywhere. Its history only grows; if it ever grows past what GitHub accepts comfortably (about 5 GB), the answer is a second repository, not a rewrite.
- **Release tags match.** Every release tag on suci-server (`r1`, `r2`, …) has an annotated tag of the same name on `suci-models`, on the commit named by `modelsCommit` in the tagged suci-server. `suci-dist` checks it when building a release.
- **`r2`:** the move of multilingual-e5-small is done in S12 (below), so both repositories are tagged `r2` at S12 close in the final layout: suci-server `r2` holds the pins, `suci-models` `r2` holds the pieces, and an `r2` distribution is built from the two by `suci-dist`.
- Between releases, a commit to `suci-models` needs no tag; suci-server's `modelsCommit` points at it.

### Moving multilingual-e5-small out of suci-server
1. **Copy** `suci-server/models/multilingual-e5-small/` into `suci-models/multilingual-e5-small/`, add `PROVENANCE.txt`, regenerate `pieces.json` only to list it (the model's whole hash `ca456c06…` and every piece hash unchanged; the same new `pieces.json` goes into suci-server in step 2), run `--verify`, commit, push. Harmless to suci-server; can be done now.
2. **Switch** (one suci-server commit by the lead): `suci.models.dir` and its resolution; launchers; `suci-dist` and the Dockerfile; the three tests; `models.lock` lines; CONFIGURATION. Run `OnnxParityTest` and a fresh start on Linux and on Windows from the sibling checkout.
3. **Remove** in the same commit: `git rm` the ten `model.onnx.part-NN` files, `tokenizer.json` and `config.json` from `models/multilingual-e5-small/`. `pieces.json`, `card.md` and `LICENSE` stay, with a `models/README.md` that says where the bytes are. `.gitattributes` keeps its `models/**` line.

**When: in S12, and early.** Agreed with the owner's suggestion: it is about a day of the lead's work, it stops suci-server growing, and it lets `r2` be tagged in the layout every later release uses. One condition: **the R2 gate must run on the layout that is tagged.** So the switch lands before the gate's runs begin, and is proven by `OnnxParityTest`, the affected tests and a fresh start from the sibling checkout on Linux and on Windows (the owner's test). If it is not on main by then, step 1 still happens in S12, steps 2 and 3 become S13's first task, and suci-server `r2` keeps its own pieces (identical bytes to `suci-models` `r2`).

**What this does and does not save, plainly.**
- **History is not rewritten.** The pieces stay in suci-server's past commits for ever: about 470 MB of files, part of the 320 MB the `.git` folder holds today (measured). A full clone still downloads them. `git clone --filter=blob:none` or `--depth 1` avoids that for anyone who wants a light clone.
- **What is saved from then on:** every working tree and lane worktree is 465 MB smaller; CI checkouts and Docker build contexts no longer carry models; and no future model (1.5–2.5 GB each) ever enters the code repository.
- Git never re-pushed unchanged pieces; the gain is in checkouts, build contexts and future growth, not in each push.

## 3. The runtime that runs the GGUF

| Option | Licence | Fetch | For | Against |
|---|---|---|---|---|
| JNI binding to llama.cpp in the server's process (`de.kherud:llama`, or our own binding with Java's foreign-function API) | MIT | a Maven jar with natives, or none | no second process | a native fault or failed allocation kills the Sūci server; memory cannot be given back or capped; the third-party binding trails llama.cpp and has one maintainer; our own binding must re-create chat templates and JSON-Schema-to-grammar, which are not in llama.cpp's C API |
| **llama.cpp `llama-server` as a child process** | MIT | build tools for two platforms (below); no jar | a crash or memory blow-up ends the child, not Sūci; stopping it frees the memory; it speaks the OpenAI-compatible protocol that `OpenAiCompatibleProvider` already speaks and tests, including `response_format` with a JSON Schema; it is the exact engine measured in LIMITS | a loopback port (closed off below); an executable for banks to allow-list; an orphan if the JVM is killed (handled below) |
| ONNX Runtime GenAI | MIT | a new native library (Maven availability of the Java binding not verified); models re-exported to ONNX | we already ship ONNX Runtime | no publisher ONNX for Granite; 4-bit ONNX files are larger than GGUF; schema-constrained output is newer and less proven; in-process, so the same crash exposure |
| Pure Java (Jlama and similar) | Apache-2.0 | a Maven jar | no native code at all | needs the incubating Vector API; not GGUF Q4_K_M; expected to be well slower than llama.cpp on CPU (not measured here), and we are already at 18–20 tokens/s; no schema grammar that we know of |

**Choice: `llama-server` as a child process, built from llama.cpp v1.2.0 at commit `7b923e60…`** (the version measured in LIMITS and already built at `~/suci-bench-scratch/llama.cpp`). Isolation decides it: a regulated bank's knowledge server must not die because a model ran out of memory. Reuse settles it: the wire adapter exists. Nothing is fetched from Maven; the provider uses `ProcessBuilder` and the JDK's `HttpClient`.

### How the binaries are shipped
- **Build options, all platforms:** CPU only; no GPU back end; **no curl** (`-DLLAMA_CURL=OFF`), so the code that downloads models is not compiled in; the web UI not built in; run-time CPU dispatch as upstream's CPU release builds do it, so one package serves every x86-64 server. The lane records the exact CMake line in `PROVENANCE.txt`.
- **Package:** `suci-models/runtime/llama-server-<version>/<os>-<arch>/llama-runtime.zip` (expected 10–30 MB, under the piece limit; cut by the same tool if not), with a `pieces.json` listing the zip and the SHA-256 of every file inside. The pin is in suci-server's `models.lock`.
- **At first use** the server checks the zip's hash, unpacks it to `<suci.home>/cache/runtime/<sha256>/` (folder `rwx------`), checks each file's hash, and reuses it afterwards after re-hashing. Never `/tmp`. Where the cache is mounted `noexec`, `suci.llm.bundled.runtime-dir` names a folder the operator unpacked; its files are hashed the same way.

| Platform | Source of the binary | Needs the owner's OK |
|---|---|---|
| linux-x64 | built from the source already on disk | an old-glibc build image (below) |
| linux-aarch64 | built from the same commit | a cross toolchain or an arm64 build image |
| win-x64 | built from the same commit, C runtime linked statically and OpenMP off, so no Visual C++ redistributable is needed | a Windows toolchain: MSVC on the owner's Windows machine, or llvm-mingw here |

- **Linux baseline.** A binary built on this machine links a new glibc and will not start on RHEL 8 or 9. Linux binaries are built in an image with glibc 2.28 (`manylinux_2_28`), libstdc++ linked statically. That image is a download.
- **Stopgap for win-x64 and linux-aarch64:** upstream's own release archives for the same tag, pinned by SHA-256, if upstream published them for this tag (not verified). Quicker; weaker for a bank, since we did not build them. For the owner's first Windows test only.
- **Windows in a bank.** AppLocker or WDAC will often refuse an unsigned `.exe` started from a data folder. Until Sūci has a code-signing certificate, the install guide gives the file's hash for an allow rule and recommends `runtime-dir` under the program folder. Stated in LIMITS.

## 4. How it plugs in

**One abstraction, kept.** `BundledProvider implements LlmProvider`, kind `bundled`, in a new module `java/suci-llm-bundled` (depends on `suci-llm`, and on `suci-embed` for `ModelPieces`; the lead may instead lift `ModelPieces` and `ModelFolder` into a small shared module). It owns the child process and hands the wire work to an `OpenAiCompatibleProvider` pointed at the child. `Gateway`, `Tier3Runner`, `Extract3Job` and the future `LlmGateway.answer` do not change: policy, budgets, redaction, output checks and evidence stay the gateway's. `LlmSettings.Provider` accepts `bundled` beside `openai` and `stub`.

**Identity.** `ProviderInfo.modelDigest` is the SHA-256 of the joined GGUF: the pin in `models.lock`, the hash on the model card, part of the replay key. The runtime zip's hash, llama.cpp commit, threads and context size go into the call's detail. Residency is `local`, fixed in code; no setting can change it.

**Start of the child.**
1. Join the pieces from `<suci.models.dir>/<model>/` into `<suci.home>/cache/models/<model>/<sha256>/model.gguf` exactly as the embedding design does (check pieces, stream, hash, fsync, atomic move; reuse after re-hash). Needs 1.6 GB free.
2. Check memory (below). Start `llama-server` with: the model path; `127.0.0.1`; a free port chosen by the server; a random 256-bit API key in a file under `<suci.home>/run/` readable by the server's user only; one slot; fixed threads; fixed context; memory-mapped model; no web UI; no metrics or slot endpoints; a clean environment (no `LLAMA_ARG_*`, no proxy variables). The lane confirms each flag against the pinned version's `--help` and lists them in CONFIGURATION.
3. Wait for `/health` to say ready (at most `start-seconds`), then send one fixed warm-up completion of a few tokens and check it. Only then is the provider ready.
4. The child's output goes to `<suci.home>/logs/llm-bundled.log`, rotated. Prompt logging stays off; the log must never hold passage text (tested).

**Life cycle.**
- `start: on-demand` (default): the child starts at the first call and stops after `idle-minutes` without one, giving its memory back. `start: at-boot`: started in the background after the server is up (start is never delayed); the Librarian's node uses this from S14.
- One request at a time (`concurrency` fixed at 1 for this kind); the gateway queues the rest, as for any provider.
- If the child dies or stops answering `/health`: the call fails as a provider failure (the gateway's retry and breaker apply), and the child is restarted with a growing pause, at most 3 times in 10 minutes; then the provider is unavailable until the next server start or an administrator's restart.
- **Orphans.** The child's process id and executable path are written to `<suci.home>/run/llm-bundled.pid`. A shutdown hook stops the child. If the JVM was killed, the next start reads the file and ends that process only if it is still running *and* its command is our runtime's path. The same on Linux and Windows, through `ProcessHandle`.
- **Determinism.** Temperature 0, the gateway's seed, one slot, fixed threads, prompt cache off in each request. The lane checks that the same request gives the same bytes 20 times across a restart; if the prompt cache can be shown not to change output, it may be turned on for Tier 3's fixed system text.

**Memory and CPU.**
- **Refusal when RAM is too small.** Before starting, the provider reads the machine's (or the container's) total and available memory. It refuses if total is under `min-ram-gb` (default 8) or available is under the model's size × 1.3 + 1 GB (about 3 GB for Granite 2B). The sentence, at ERROR and in status: `The bundled language model granite-3.3-2b-instruct was not started: it needs about 3.0 GB of free memory and this machine has 1.4 GB.` The server keeps running; the next call tries again.
- **Threads:** half the cores, between 2 and 12 (12 is what LIMITS measured). In-server embedding uses a quarter of the cores for passages and 2 for queries; on a small machine the three add up, so `threads` is a setting and SIZING gains a line.
- **No hard memory cap in v1.** The context is fixed, so the child's size is predictable; Sūci sets no cgroup limit (Linux) or Job Object (Windows). In Docker the container's limit applies. Stated in LIMITS.

**Settings** (launch settings; an Admin override row cannot set them).

| Key | Default | Meaning |
|---|---|---|
| `suci.models.dir` | §2's order | where every model folder and `runtime/` are |
| `suci.llm.providers` | `bundled` (was empty) | `none` or empty turns the gateway off, as empty does today. An install that names providers today does not change |
| `suci.llm.provider.bundled.kind` | `bundled` | |
| `suci.llm.provider.bundled.model` | `granite-3.3-2b-instruct-q4km` | the folder under `suci.models.dir` |
| `suci.llm.bundled.runtime-dir` | empty (unpack from `runtime/`) | an unpacked runtime, for `noexec` or allow-listed folders |
| `suci.llm.bundled.start` | `on-demand` | or `at-boot` |
| `suci.llm.bundled.idle-minutes` | 30 | 0: never stop |
| `suci.llm.bundled.threads` | half the cores, 2–12 | |
| `suci.llm.bundled.context-tokens` | 8192 | fixed for the child's life |
| `suci.llm.bundled.min-ram-gb` | 8 | |
| `suci.llm.bundled.start-seconds` | 120 | patience for load and warm-up |

`suci.llm.request-timeout-seconds` (60 today) is too short for a 12-passage answer on CPU; S14 sets the answer path's own timeout.

**Readiness.** `/api/v1/health/ready` gains `llm`, shaped like `EmbedStatus`: `off` (no provider), `idle`, `starting`, `ready`, or `unavailable` with the one sentence. **Reported, never DOWN**: ingest, Tier 1, Tier 2, embedding and search do not depend on it. Starting, stopping and failing to start each write one audit record (`llm.model.load`, actor the node, `ALLOWED` or `FAILED`).

**When there is no LLM at all** (providers `none`, no models folder, runtime refused, RAM too small):
- **Tier 3 is off cleanly**, as today: `Tier3Runner` finds no provider within the allowed residency, no Tier 3 job is queued, the Tier 3 API answers its existing conflict sentence. Editions publish with Tier 1 and Tier 2 facts. Nothing fails, nothing retries for ever.
- **The Librarian says so:** after authorisation and the Shelf check (so the S13 404 parity holds), it answers the fixed sentence `The Librarian is not available on this installation: no language model is running.` No model call, no budget used, the same answer for every reader, so it reveals nothing.
- Search, the graph, Shelves, the feed and the exam harness are untouched. The Library Exam marks Tier 3 and the Librarian "not run", not failed.
- **Production** still requires the APPROVED card whose hash is the joined GGUF's; without it Tier 3 refuses real documents (the S12 gate), bundled or not.

**Tests, fast by default.** A fake `llama-server` (a small Java HTTP server started as a child) covers start, warm-up, crash and restart, orphan clean-up, the key, the RAM refusal and every failure sentence, on Linux and Windows. One test loads the real model, only with `SUCI_TEST_LLM_MODEL=1` and the models folder present. No test downloads anything.

## 5. Which sprint

| When | What | Who |
|---|---|---|
| S12, now | create `suci-models`; copy multilingual-e5-small in (§2 step 1) | owner creates the repository; lead copies |
| S12, before the R2 gate's runs | the switch and removal in suci-server (§2 steps 2 and 3); both repositories tagged `r2` at close | lead, one commit; fallback S13's first task |
| S13, first week | Tier 3 exam on Granite 2B and Phi-4-mini; pick by §1; cut and commit the winner to `suci-models`, once | lead; Fable rules on the result |
| S13 | lane `s13-bundled-llm`: provider, runtime packages, settings, `/ready`, docs | Opus builds; Fable gates the provider contract, determinism and the licence set |
| S14 | the `ANSWER` card and the Librarian on the bundled model | as S14's contract |

- **Not S12 for the provider:** S12 is full and has a cut line, and the model choice needs S12's exam harness and model cards. Only the move of the embedder happens in S12 (§2), under the condition stated there.
- **Not S14:** the Librarian's exam and card (never cut in S14) need a real local model. Building the runtime in the same sprint as its first consumer puts both at risk.
- **Why S13 can take it:** S13 is Shelves. The lane touches `suci-llm` (one accepted kind), a new module, `bin/`, the Dockerfile, NOTICE and docs. It shares no file with a Shelves lane except `java/pom.xml` and `ServerConfiguration`, which the lead edits.

**What moves.**
- Nothing leaves S13's never-cut list. On S13's cut line, ahead of its existing items, add: (a) the linux-aarch64 runtime (to S14); (b) `start: at-boot` and idle stop (to S14, with the Librarian that needs them). linux-x64 and win-x64 are never cut: the owner tests Windows.
- S14, owner decision 1, is reworded: "build and test on the stub and on the bundled model". S14 takes the Librarian's latency on the bundled model into LIMITS and decides its default passage count.
- S12 §5, S14 decision 1, S15 decision 2 and the sprint plan's S12 row change "Phi-4-mini, fallback Granite 2B" to "bundled Granite 3.3 2B (or Phi-4-mini by the exam rule); Phi-4-mini optional". The sprint plan's S12 row gains "models repository", its S13 row "bundled LLM provider".
- [S11_InServer_Embedding.md](S11_InServer_Embedding.md) §1 and §7 (where the model is checked in, the install layout) gain a pointer to §2 here.
- `docs/LIMITS.md` ("local LLM speed"), `SIZING.md` and `CONFIGURATION.md` gain the bundled figures and `suci.models.dir`.
- R3 gate gains: a fresh install on Linux and on Windows, with no setting, embeds and runs Tier 3 on one Edition once the policy and card allow it.

## 6. Owner questions, each with the recommended answer

The separate repository is decided (owner, 2026-12-29). These remain:

1. **Create `suci-platform/suci-models` on GitHub now, so the embedder can move in S12 and be tagged `r2`?** Recommended: **yes, now**; private, like the others. It is the only step that needs the owner's hand.
2. **Granite 3.3 2B as the bundled default, Phi-4-mini optional, decided finally by the S12 exam?** Recommended: **yes**. It reverses the earlier order (Phi first) because the default now costs repository size and install memory.
3. **Try a model of 0.5–1B in the same exam?** Recommended: **no, not in R3.** It needs a download and a licence review, and is likely to miss the floor in French and German. Revisit in R4 if install size becomes a complaint.
4. **Fetches to approve.** Recommended: **approve all three.**
   - the Granite `LICENSE` and model card at the pinned revision (a few kB);
   - a glibc 2.28 build image, and an arm64 toolchain or image, for the Linux runtimes;
   - a Windows toolchain: MSVC on the owner's Windows machine (preferred, nothing fetched here), or llvm-mingw fetched here. Stopgap: upstream's Windows archive for the same tag, pinned by hash, for the first Windows test only.
5. **Code signing for the Windows runtime.** Recommended: **not now**; document the allow-list hash and `runtime-dir`. A certificate is needed before the first bank pilot on Windows, for `llama-server.exe` and Sūci's own launchers alike.

## Summary
1. **Yes:** a small LLM ships with Sūci as the default provider, cut into 49,000,000-byte pieces and joined by SHA-256 exactly as the embedding model is.
2. **Model:** Granite 3.3 2B Instruct Q4_K_M (Apache-2.0, 1.5 GB, 32 pieces), committed once and only after the S12 exam confirms it; Phi-4-mini if Granite misses the floor; no sub-1B model for now.
3. **Where:** every model, the embedder included, and the runtime binaries live in `suci-platform/suci-models`, one folder per model, found through `suci.models.dir` (setting, then `models` beside the jar, then the sibling checkout); suci-server keeps only `pieces.json`, card, LICENSE and the `models.lock` pin for each. The embedder's 470 MB stays in suci-server's old history; nothing is rewritten.
4. **Runtime:** llama.cpp `llama-server` (MIT) as a supervised child process on loopback with a random key; no Maven artefact; built from the pinned commit for linux-x64, linux-aarch64 and win-x64 (build tools need the owner's OK).
5. **Plug-in:** `BundledProvider implements LlmProvider`, kind `bundled`, default of `suci.llm.providers`; refuses with one sentence when RAM is short; reported in `/ready`, never DOWN; with no LLM, Tier 3 is off cleanly and the Librarian says so.
6. **When:** the embedder moves in S12, before the R2 gate's runs, so `r2` is tagged in the new layout; lane `s13-bundled-llm` in S13, ahead of the Librarian; expect about 35–40 s per Librarian answer on CPU (estimate).
