# S11 In-server embedding: the default embedder, out of the box

**Status:** design, 2026-12-28, for build in Sprint 11 (lane `s11-inserver-embed`). Figures marked "measured" were read from the code or the machine; the rest are estimates the lane must confirm.

**Owner decisions already made (fixed).** The embedding model runs inside the Sūci server (ONNX Runtime for Java and a Java tokenizer). Its files live in a `models/` folder beside the server jar, not inside it, and are checked in to git. Any file over the limit is cut into pieces of at most 49,000,000 bytes, and the server itself joins them. This is the default embedder, so Sūci is feature-complete with no Python worker. The gRPC worker (suci-ml) stays as an option, and stays the only home of GLiNER.

## 1. Where the model is checked in, and how
- **Repo and path:** `suci-server/models/multilingual-e5-small/` (repo `suci-platform/suci-server`). Same model, same revision `614241f6…`, same bytes as suci-ml's `models.lock`.
- **Files checked in:**

| File | Size | Note |
|---|---|---|
| `model.onnx.part-01` … `part-10` | 9 × 49,000,000 + 29,268,510 bytes | cut of `model.onnx` (470,268,510 bytes, fp32, the author's export) |
| `tokenizer.json` | 17,082,730 | whole (under the limit) |
| `config.json` | 653 | whole |
| `pieces.json` | small | the manifest, below |
| `card.md`, `LICENSE` | small | the approval card copied from suci-ml; the model's MIT text |

- **Piece naming:** `<file>.part-NN`, two digits from `01`, in join order. Under GitHub's 50 MiB warning and its 100 MiB block.
- **Manifest `pieces.json`:** `{manifestVersion: 1, model, revision, source, licence, pieceBytes: 49000000, files: {<name>: {size, sha256, pieces?: [{name, size, sha256}]}}}`. Every file in the folder is listed, cut or whole. `files["model.onnx"].sha256` must be `ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665`, the value in suci-ml's `models.lock` and in `embed_models`.
- **The tool that cuts:** `bin/suci-model-cut <folder with the whole files> <models/<model>>`, a thin launcher over `ModelPieces.main` in the new module. It refuses to cut unless the whole file's hash is the one given on the command line (`--sha256`), writes the pieces and `pieces.json`, then joins them again in memory-free streaming and checks the result. The same class reads the manifest in the server, so cutter and joiner cannot drift. A model change is: run the tool, commit the folder, add the `embed_models` row (lead).
- **No quantisation.** int8 changes the vectors; it would be a new `embed_models` row and a full re-embed. Not in this lane.
- **`.gitattributes`:** `models/** -text -diff` (no line-ending conversion, no textual diff of binaries).
- **Consequences accepted with the decision:** the repo grows by about 487 MB for ever, and by as much again for each model change; every lane worktree checks the pieces out (use `git sparse-checkout` to leave `models/` out of lanes that do not need it). In exchange: plain git, no LFS quota or tooling, the commit hash covers the model bytes (what an auditor wants), and builds stay offline.

## 2. How the server joins the pieces
On start, in mode `in-server` (§6), on a background thread so that start is not delayed:
1. Read `<models-dir>/<model>/pieces.json`. The model is the one `embed_model_used()` names; the pin is `embed_models.sha256`. The manifest's whole-file hash must equal the pin.
2. **Reuse:** if `<suci.home>/cache/models/<model>/<sha256>/model.onnx` exists, hash it; if it matches the pin, use it (measured cost to hash 470 MB: about 1–2 s). If it does not match, delete it and go on.
3. **Join:** check every piece's size and SHA-256 first, then stream them into `model.onnx.joining-<node id>` in the same folder, hash the stream as it is written, compare with the pin, `fsync`, and move it into place atomically (two nodes sharing a home cannot see a half file). The folder is created `rwx------`, the file `r--------`.
4. `tokenizer.json` and `config.json` are hashed against the manifest and read where they are; they are not copied.
5. **Never `/tmp`**, never the `models/` folder (it may be read-only). The cache needs 471 MB free; too little space is a failure like any other.
- **ONNX Runtime loads from the joined file's path, not from memory.** `createSession(byte[])` would hold 470 MB on the Java heap beside the runtime's own copy, and one array cannot grow past 2 GB for a later model. The file is hashed immediately before it is loaded, in a folder only the server's user can write.
- **Failing closed:** a missing folder, manifest, or piece, a wrong size or hash at any step, no space, or a native library that will not load: the embedder is **unavailable**, nothing is embedded, and the server still starts. One sentence is logged at ERROR and shown in the node's status, e.g. `The embedding model multilingual-e5-small was not loaded: piece model.onnx.part-07 does not have the hash in pieces.json.` Search answers by words and concepts, exactly as it does today when no worker is named. The next start tries again.

## 3. Libraries
| Need | Choice | Licence | Native code |
|---|---|---|---|
| Inference | `com.microsoft.onnxruntime:onnxruntime` **1.32.0**, the worker's version (measured in `uv.lock`) | MIT | Yes: one JNI library per OS and CPU inside the jar (Linux x86-64 and arm64, macOS, Windows). Tens of MB; the lane records the jar's size and SHA-256 |
| Tokenizer | **Pure Java, written in the lane**, reading `tokenizer.json` | ours | None |

- **Why not DJL HuggingFace tokenizers (Apache-2.0):** it wraps the same Rust library the worker uses, so parity would be free, but it adds a second native library, the DJL API jar and its dependencies, and it unpacks natives under the user's home by default. The owner wants fewer dependencies and a bank reviews every native binary. The tokenizer here is small and closed: `Precompiled` normaliser (the SentencePiece character map, a double-array trie in base64), `Replace " {2,}" → " "`, `Metaspace` with a leading `▁`, Unigram over 250,002 pieces by Viterbi with `<unk>` id 3 fused, then `<s> … </s>` and truncation to 512 tokens (measured from the file). About 500 lines.
- **Gate for that choice:** exact token-id equality with the Rust tokenizer on the fixture of §4. If the lane cannot reach it, it stops and reports; the fallback is DJL tokenizers and needs the lead's yes. No approximate tokenizer ships.
- **For the bank's review of ONNX Runtime:** CPU provider only; no network, no telemetry in the Java package; the native library is unpacked to `java.io.tmpdir`, which the launcher already sets to `<suci.home>/tmp`; where that folder is `noexec`, `-Donnxruntime.native.path=<dir>` loads it from an unpacked copy. The launcher and Dockerfile add `--enable-native-access=ALL-UNNAMED` (Java 25 warns on JNI without it). The jar goes into the SBOM and `THIRD-PARTY.txt` like any other.
- **One online fetch**, by the lead, of that one artefact into `~/suci-bench-scratch/lake-m2`; builds stay `-o` afterwards. The lead also adds the dependency and the module to `java/pom.xml`.

## 4. Parity rule and model identity
- **Identity:** a model is its `model.onnx`: `embed_models.sha256` is the SHA-256 of the whole file. The worker reports the hash of the file it loaded; the server reports the hash of the file it joined. Both must be `ca456c06…`, so vectors from either path are stored under the same `model_id`. The tokenizer's hash, the runtime version, graph optimisation, threads, pooling version and CPU instruction set go into the job's detail as they do today, plus `path: in-server | worker`.
- **Same recipe as `embed_engine.py` (measured):** prefix `query: ` or `passage: `; at most 512 tokens, the rest cut and counted in `truncated`; each text run on its own, never padded into a batch; `attention_mask` all ones, `token_type_ids` all zeros; output `last_hidden_state`; mean over tokens in 64-bit; scaled to unit length; rounded to 16-bit floats (`Float.floatToFloat16`). Pooling version stays `e5-mean-fp16/1`.
- **Same session options as the worker:** intra-op 1, inter-op 1, sequential execution, optimisation level EXTENDED, memory pattern off, deterministic compute on (if the Java API has no setter for it, the lane sets the session config entry and says so in its report).
- **The test (fixed set):** 60 texts, 20 each English, French and German, including one of two characters, one over 512 tokens, one with ligatures, full-width forms and combining accents, and one query per language. The worker produces `ids` and `vector` for each, once, on this machine; both go into the fixture with the worker's runtime facts.
  - Token ids: **equal**, all 60, and equal on a second fixture of 5,000 lines from suci-testdata across scripts (ids only).
  - Vectors: cosine **≥ 0.99999** for every text, and the same top-5 neighbours for each of the three queries. Expected on the same CPU kind: the 16-bit values are identical or differ in the last place.
- **If the rule is not met**, the in-server path may not write under `multilingual-e5-small`. It would be a second row (`multilingual-e5-small-java`) with its own vectors and a re-embed, which is the lead's call, not the lane's.
- The claim stays the contract's: embeddings are identical on the certified image and CPU kind, not bit-identical everywhere.

## 5. The seam
`EmbedClient` is used by `EmbedJob` and `QueryVectors` only (measured). New interface in the new module:

```java
public interface Embedder extends AutoCloseable {
    enum Kind { QUERY, PASSAGE }
    record Text(String id, String text) {}
    record Facts(String path, String modelSha256, String tokenizerSha256, String onnxruntime, String graphOptimization,
                 int intraOpThreads, String pooling, String cpuIsa) {}
    record Answer(List<float[]> vectors, int truncated, Facts facts) {}
    /** One unit vector per text, in order, from exactly the pinned model; Unavailable (try later) or Refused (never store). */
    Answer embed(List<Text> texts, Kind kind, String modelSha256, int dimensions);
}
```
- `OnnxEmbedder` (in-server) and `WorkerEmbedder` (wraps `EmbedClient`, which is not changed, and keeps its refusals).
- `EmbedJob` and `QueryVectors` take an `Embedder`. `QueryVectors.of(String, PgVectors.Model)` keeps its signature, its 3 s patience and its 10 s pause, so `LibrarySearch` and `MeaningLane` are not touched. `PgVectors` is not touched (the job adapts `float[]` to what `store` takes).
- Both implementations check the answer the way `EmbedClient` does: right count, right dimension, length one, no NaN.

## 6. CPU sharing and settings
One `OrtSession` (its `run` is thread-safe), about 0.5–0.7 GB of native memory, outside the Java heap. Calls run on platform threads (a JNI call pins a virtual thread's carrier).
- **Two lanes, counted separately.** Queries have their own permits that passages can never take; passages have a fixed pool. Java thread priorities do nothing on Linux, so the reservation by count is the mechanism. A query of a few words costs about 5–15 ms; it waits for a query permit at most the 3 s patience, then words alone answer.
- **Settings** keep the existing prefix `suci.search.embed.*` (measured in `EmbedSettings` and CONFIGURATION.md; a second prefix `suci.embed.*` would split one subject over two). All are launch settings.

| Key | Default | Meaning |
|---|---|---|
| `mode` | `worker` if `endpoint` is set, else `in-server` | `in-server`, `worker` or `off`. An install that names a worker today does not change |
| `models-dir` | `models` beside the jar | Where the checked-in folder is |
| `cache-dir` | `<suci.home>/cache/models` | Where the joined file is kept |
| `passage-threads` | a quarter of the cores, 1 to 16 (6 on this machine) | Passages embedded at once on this node |
| `query-threads` | 2 (1 to 8) | Reserved for readers' queries |
| `endpoint`, `concurrency`, `deadline-seconds`, `attempts`, `backoff-millis`, `batch`, `allow-plaintext-remote` | as today | Mode `worker` only, except `batch` (both) |

- **Expected speed (estimate):** the worker measured 8.5 passages/s in one process under load; six threads in-server should give roughly 40–50. The lane measures it on 2,000 passages and reports the figure with the load at the time.
- **Audit and outcomes.** Loading the model writes one audit record, `embed.model.load`, actor the node: `ALLOWED` when the verified model is loaded, `FAILED` for every reason in §2. `DENIED` is not used: no caller is being refused. A search whose query got no vector is still `ALLOWED` and answers by words and concepts, as today. An `embed` job on a node without an embedder is not queued or taken, as today; a `Refused` answer fails the job permanently with the same sentence it has now.
- **Production profile:** an unavailable in-server embedder does not stop the start (search must stay up); `mode=worker` keeps today's plaintext rule.

## 7. Packaging and tests
- **Layout of an install:** `suci-app.jar`, `models/<model>/…` (pieces as checked in), `bin/`, `LICENSE`, `NOTICE`. Docker: `COPY models /opt/suci/models`; the joined file lands in `/opt/suci/cache` on first start (a volume keeps it across restarts). From a checkout, `bin/suci-server` passes `-Dsuci.search.embed.models-dir=<repo>/models` unless one is set.
- **NOTICE** gains: ONNX Runtime (MIT, Microsoft Corporation, with its third-party notices file named), multilingual-e5-small (MIT, with source and revision), and a line that its vocabulary derives from XLM-RoBERTa. The tokenizer is written from the file format; if any code is ported from HuggingFace tokenizers or SentencePiece (both Apache-2.0), their notices go in too.
- **Tests, fast by default.**
  - `ModelPiecesTest`: cut and join a 1 MB random file with 100 kB pieces in a test folder; every failure of §2 gives its sentence; reuse is detected; a half-written join is never picked up. No model needed.
  - `ManifestTest`: the checked-in `pieces.json` names ten pieces whose sizes sum to 470,268,510 and whose whole hash is the pin. Reads only the manifest and file sizes.
  - `E5TokenizerTest`: loads the checked-in `tokenizer.json` (17 MB, about half a second) and checks the two id fixtures.
  - `EmbedLanesTest`: with a fake session, queries are served while every passage thread is busy.
  - `EmbedJob` and `QueryVectors` tests run against a fake `Embedder`; the existing `FakeEmbedServer` tests keep covering mode `worker`.
  - **`OnnxParityTest`, the only test that loads the model:** it runs when `SUCI_TEST_EMBED_MODEL=1` and is skipped (JUnit assumption) otherwise. It joins the real pieces into `build-tmp`, embeds the 60 texts and applies §4. The lane runs it and reports the result; the lead runs it at each merge that touches the module.
- Under test the default `models-dir` (beside `target/classes`) does not exist, so no other test ever loads the model.

## 8. Builder lane `s11-inserver-embed` (one lane)
**Owns:**
- New module `java/suci-embed` (package `com.ash.suci.embed`): `Embedder`, `OnnxEmbedder`, `E5Tokenizer`, `ModelPieces`, `ModelFolder`, `EmbedLanes`, their tests and fixtures. No Spring, no JDBC.
- In suci-app: `search/EmbedSettings`, `search/EmbedConfiguration`, `search/EmbedJob`, `search/QueryVectors` (constructor and field only), new `search/WorkerEmbedder`, and their tests.
- `models/` (pieces, manifest, card, licence), `.gitattributes`, `bin/suci-model-cut`, `bin/suci-server`, `Dockerfile`, `NOTICE`, the Embeddings section of `docs/CONFIGURATION.md`.
- One file in suci-ml: `tools/make_embed_fixtures.py` (writes the fixtures of §4 from the worker's own engine).

**Needs from the lead:** the online fetch; `java/pom.xml` (module, dependency version); the CHANGELOG entry; nothing in the schema.

**Must not:**
- touch `WordsLane`, `MeaningLane`, `ScopeDocs`, `LibrarySearch`, `PgVectors`, `EmbedClient`, the proto, or the schema (search is being profiled; the seam above is built so that none of them changes);
- quantise, convert or re-export the model, or change the recipe of §4;
- batch texts with padding, or let passages use query permits;
- write to `/tmp`, `~/.m2`, the user's home, or the `models/` folder at run time;
- download anything at run time or in a test;
- store a vector when parity has not been shown, or loosen a tolerance to make a test pass.

**Done means:**
1. A server started from a fresh checkout with no worker and no setting embeds a published Edition and answers a meaning query; the job's detail says `path: in-server` and the pinned hash.
2. A second start reuses the joined file. A corrupted piece, a corrupted joined file and a missing folder each give the one sentence, `FAILED` in audit, and a search that still answers by words and concepts.
3. `OnnxParityTest` passes on this machine and its figures are in the report (worst cosine, count of differing 16-bit values).
4. Mode `worker` behaves as before: the existing embed tests pass unchanged.
5. Throughput measured (passages/s at the default threads) and query latency while passages are being embedded (p95 of 200 queries).
6. Full `verify` passes; the report follows Builder_Rules.

## Owner decisions
None. Everything open above is the lead's to settle from the lane's report (the DJL fallback, a second model row if parity fails).
