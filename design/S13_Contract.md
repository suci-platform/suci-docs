# Sprint 13 contract: Shelves (static, dynamic, hybrid, Study Table), Shelf subgraphs (Tier C), and the bundled language model

The lead reconciled this from two independent analyses, Fable's and Opus's. **Refreshed against S12 as built** (suci-server main `5735bbc`, schema 0.24.0): the change feed (`app/feed`), the SPARQL store plugin (`java/suci-graph-sparql`), model cards (`app/models`), the Library Exam (`suci-eval exam`, `app/exam`), search with `lex_terms` and `scope_keys`, leakage v6 and the R2 gate are on main. Earlier refresh: the S11 gate ([S11_Gate.md](S11_Gate.md)).

S13 opens Release 3. It has two tracks that share almost no file:
- **Shelves** (§0–§5), the sprint's subject;
- **the bundled language model** (§6, lane `s13-bundled-llm`, from [Bundled_LLM.md](Bundled_LLM.md)), so that the Librarian (S14) has a local model on every install.

It builds on:
- S10: `ReaderSql`, `NowAccess`, `EpochCache`, `VisibleNow`, `OutboxCursor`, `publication_log`;
- S11: search with the scope cover (`ScopeDocs`), the by-key routes for carved scopes and the paired-shift leakage gate;
- S12: the SPARQL plugin (§4), model cards and the exam harness (§6), the models repository `suci-models` (the embedder already lives there; suci-server keeps the pins).

The core of Shelves depends only on S10; `shelf=` on search depends on S11. Builders follow [Builder_Rules.md](Builder_Rules.md). **At most two builders work at a time** (§10).

**Rule for the whole sprint: a Shelf is a selector, never a grant.** What a reader gets from a Shelf is always the reader's scope intersected with the Shelf's membership. A reader never gets:
- a count of members they cannot see;
- a match total, a backfill percentage, or a "this rule matched N";
- a wider audience through a rule written by someone with wider access.

**Cut line.** S12 is closed, so nothing carries in ahead of S13. S13 is cut in this order:
1. the linux-aarch64 runtime of the bundled model (to S14);
2. `start: at-boot` and the idle stop of the bundled model (to S14, with the Librarian that needs them; S13 then starts on demand and never stops);
3. the per-binding scope check in the SPARQL plugin (§7; stays optional);
4. the comparison (`op`) asked and scored in Tier 3 (§7; to S15, with the hosted LLM adapter);
5. the Tier 3 re-extract job (§7; to S14);
6. `type` atoms with ontology recompiles (keep `under`, `meta`, `fact` and `classification`);
7. console editing beyond list and members;
8. the MCP tools;
9. rule preview;
10. `shelf=` on search (last: S14 cannot do without it, so if it is cut it is S14's first task).

These are never cut:
- per-reader membership;
- the 404 parity;
- maker-checker on shares that widen;
- the fenced, resumable backfill;
- SHELF tier hardening;
- leakage v7, the timing gate and the differential test;
- the bundled provider with the child process apart from the server, the pins checked before a piece is read, the refusal when memory is short, and Tier 3 off cleanly when there is no model (§6);
- the linux-x64 and win-x64 runtimes (the owner tests Windows);
- the language hold: Tier 3 in English only on the bundled model, French and German held with one sentence;
- the bundled model's card with the signed S12 exam reports attached, and its licence set.

## Owner decisions
The owner **approved decisions 1, 4 and 5** after this contract was written: structured rules, a 30-day Study Table with a 90-day maximum, and agents limited to their own Study Tables. The other decisions keep the lead's defaults.
1. **Rule language: a closed JSON rule tree,** not SPARQL. The product document says "dynamic (SPARQL rule)". A SPARQL `ASK` leaf, limited to the Edition's own graph, is deferred.
2. **Pins to superseded Editions.** A pinned Edition shows only to readers who may already read it: it is their current Edition, or they may read history. Nothing widens.
3. **Sharing.**
   - Direct and audited: a person-to-person VIEW share of a Study Table inside its home Wing, by the owner.
   - Maker-checker (`shelf.share`): a share to a group, any EDIT grant, or a share to someone without `content.read` at the home node.
   - Revoking is always direct.
4. **Study Table lifetime:** 30 days by default, 90 at most. At expiry, shares end and the version closes. Nothing is deleted, and the owner and auditors keep as-of access.
5. **Agents** may own and fill private Study Tables for their sponsor. They may not author dynamic rules (a rule plus a preview is a probing oracle at machine speed), share, re-home or publish.
6. **Tier C is virtual in S13.** It is the union of member Edition graphs, worked out per reader. Materialised Shelf graphs stay deferred.
7. **Freshness.** A new Edition may be readable before the matcher has matched it. That is a lag, never a leak, and goes in LIMITS. Ingest never waits on rules.
8. **The bundled model (decided by the S12 exam, rule c of [Bundled_LLM.md](Bundled_LLM.md) §1).** Phi-4-mini-instruct Q4_K_M (MIT, 2,493,844,416 bytes, SHA-256 `79172001…`, our own conversion) is the bundled default. Granite 3.3 2B failed English and is not bundled. Phi passed English (recall 0.89, relation F1 0.52, grounding rejects 0.12) and failed French and German, so **Tier 3 on the bundled model is English only**. "Default" means the provider exists out of the box: `llm_policies` and an APPROVED card still decide whether Tier 3 runs.
9. **Fetches (owner approved, 2026-12-29):** a glibc 2.28 build image for the Linux runtimes; an arm64 toolchain; a Windows toolchain, or the owner builds `llama-server.exe` on Windows with MSVC. Nothing else is fetched; no test downloads anything.
10. **Model pieces go into `suci-models`,** 51 pieces of 49,000,000 bytes, committed once. That repository is never force-pushed, so a model committed there is permanent.

**S15 rulings that touch S13** ([S15_Contract.md](S15_Contract.md), "Rulings"):
- *Ruling 3:* the timing gate is the paired shift with K-S beside it. S13 already uses it (§3, §8); nothing changes.
- *Ruling 4:* limits measured at 384 dimensions stay in this contract as written (§4: 20,000 passages, 400,000, 2,000,000). LIMITS restates them per vector size in S15 (the exact bound is 80,000 × 384 / N).
- *Ruling 5:* the Lens shelf bitmap has no sprint. It is deferred until the S14 canvas bench misses its target on SQL (§4, Deferred).
- *Ruling 6:* S13 closes at 0.25.0; S14 steps one minor from whatever S13 really closed at.
- *Rulings 2 and 7, and the confirmed defaults:* hosted models serve `EXTRACT` only and the Librarian stays local, and personal-data and sealed content go to `local` only. So the bundled provider is the Librarian's only model and the one every local-only rule rests on: its residency is `local`, fixed in code, with no setting (§6).
- *Ruling 1* (Semantic Diff and Impact Ripple move to S16) changes nothing in S13.

## 0. Foundation (Opus, first, alone). Schema 0.24.0 → 0.25.0
One step, one editor. The foundation lane is the sole editor of `db/suci-schema.sql`, `ServerConfiguration`, the sitemap and `java/pom.xml`. It adds what both tracks need, then the tracks run without touching those files.

The `shelves` and `shelf_members` tables (`db/suci-schema.sql:1441-1456` at 0.24.0) are unused. Nothing reads or writes them, so they are rewritten in place. The module `java/suci-shelves` exists as an empty shell (`ShelvesModule`) and is filled by `s13-model`.

**Tables**
- **`shelves`** (identity, never updated): `shelf_id`, `kind` (`SHELF`, `STUDY_TABLE`; READING_ROOM and EXAM_ROOM stay in the CHECK, but the API refuses them), `home_node_id` (a Library or Wing; null for a personal Study Table), `owner`, `created_by`, `created_at`.
- **`shelf_versions`** (close-only):
  - columns: `shelf_id, version, name, description, mode STATIC|DYNAMIC|HYBRID, rule JSONB, rule_sha256, compiled_for` (the pinned ontology Edition IRIs), `expires_at`, `state PENDING|ACTIVE|SUPERSEDED|ABANDONED`, `active_from`, `valid_from/to`, `tx_from/to`;
  - at most one ACTIVE and one PENDING version per Shelf (partial unique indexes).
- **`shelf_members`** (close-only):
  - columns: `member_id`, `node_id` (a Volume; a Stack or Wing stands for its subtree), `effect INCLUDE|EXCLUDE`, `pinned_card` (Volumes only), `added_by`, `valid_from/to`, `tx_from/to`.
- **`shelf_matches(shelf_id, version, card_id, volume_node_id, matched_at)`**, primary key `(shelf_id, version, card_id)`. Positive matches only, ids only.
- **`shelf_volume_index(shelf_id, version, path_ord)`**: the Volumes with at least one matching card, for scope-first reads.
- **`shelf_backfills(shelf_id, version, cursor_card_no, upper_card_no, state, fencing, started_at, finished_at)`**.
- **`shelf_shares(shelf_id, principal_id or group_id, role VIEW|EDIT, valid_from/to, tx_from/to, change_id)`** (close-only).

**Access, epochs and jobs**
- Permissions: `shelf.create` (reader, writer, curator) and `shelf.share` (curator).
- Maker-checker kinds: `shelf.share`, `shelf.rehome`, `shelf.publish` (a Study Table becomes a homed Shelf).
- A new epoch `shelves`, watching `shelves`, `shelf_versions`, `shelf_members` and `shelf_shares`. `Epochs.java` and `EpochMapTest` are updated with it.
- `work_queue` kinds `shelf.backfill` and `shelf.expire`.

**SHELF tier hardening.** Today `PgTransactionalWriter.place` (`:139`) and `LoadOptions` (`:23`) can place a SHELF graph at any node. Such a graph would then be governed by that node's ACL: a grant by placement. No door reaches it today, but S13 closes it:
- `rdf_graphs_shelf` (`:1579`, today `tier <> 'SHELF' OR (card_id IS NULL AND kg_id IS NULL)`) becomes `tier <> 'SHELF' OR (card_id IS NOT NULL AND iri ~ '^urn:focus:<uuid>/<uuid>$')`, with an `rdf_graphs_shelf_place` trigger that derives the card and path;
- the writer and the bulk loader refuse SHELF;
- the bench is the one caller today: `suci-eval` `Bench.java:290` bulk-loads its graphs as SHELF. It moves to DOMAIN in the same merge, and the lead checks that the bench's figures do not move;
- S13 writes no SHELF graphs.

**For the bundled model (§6)**
- `model_cards.languages TEXT[]`: the languages the model passed its exam in (lower-case two-letter codes). Null means "not limited" and is allowed only for kinds other than `LLM`; an `LLM` card cannot be proposed without it. It is part of the card's hashed document, so changing it is a new card version through maker-checker.
- Audit action `llm.model.load`; `work_queue` kind `tier3.reextract` (§7).
- `LlmSettings.Provider` accepts the kind `bundled`; the new module `java/suci-llm-bundled` is added to `java/pom.xml`; the `llm` entry is added to `/api/v1/health/ready`.

**Test hygiene, carried from S12 (done here so that every later merge build is trustworthy)**
- `spring.test.context.cache.maxSize=6` for the suci-app tests (in `src/test/resources/spring.properties`), so a full verify does not hold every Spring context and its connection pool open at once.
- The FeedGate test's database teardown flake is found and fixed at its cause (the sweeper or a stream still holding a connection when the database is dropped). No retry annotation and no longer timeout: the merge note names the cause.
- The lead's merge build and the gate run with `SUCI_TEST_REQUIRE_MODELS=1`, so a missing `suci-models` checkout fails instead of skipping.

## 1. Shelves and membership (s13-model, Opus)
**Kinds.**
- **Static:** INCLUDE rows.
- **Dynamic:** one rule.
- **Hybrid:** `(rule ∪ INCLUDE) − EXCLUDE`. EXCLUDE beats both.
- **Study Table:** personal, static only, with `expires_at` required.

**The rule language** is a closed JSON tree, at most 32 nodes and depth 6, compiled by `RuleSql` into SQL over one card at a time.
- Combinators: `and`, `or`, `not`.
- **`under: [callNumber…]`**:
  - at least one is required at the top level;
  - it is evaluated at read time on `ltree_path`, so moving a node needs no backfill;
  - the GiST-indexed `shelf_rule_roots` uses it to route the matcher.
- `meta {source: collected|extracted, key, op: eq|in|exists|prefix|lt|gt, value}` on the card's JSONB. ENVELOPE Editions expose plain keys only.
- `classification in […]`.
- `fact {concept?, kind?, currency?, op, value}` on the card's Tier 1 and Tier 2 facts. Tier 3 facts are deferred, because they append after publish.
- `type classIri`: an `rdf:type` in the card's own Edition graph, with subclasses expanded **at compile time** from the pinned ontology Edition.
- `validatedAgainst ontologyIri`, `effectiveBetween`.

**Locality, the key invariant.** Whether an Edition matches depends only on that Edition's own immutable content and the pinned ontology:
- no atom names another document, a Domain KG or a saved search;
- search results are excluded, because their scores depend on the whole corpus;
- the matcher never calls `reader_edition`.

**Membership.** A reader sees Volume V on Shelf S at (validAt, knownAt) only when all of these hold:
- `e := reader_edition(V, validAt, knownAt)` is not null;
- V is in the reader's scope (`Authority.scopeNow` with the agent intersection);
- no EXCLUDE covers V;
- and one of:
  - (a) a static INCLUDE node covers V, with no pin;
  - (b) the pin equals `e`, or the reader may read history (owner decision 2);
  - (c) `(S, the version ACTIVE at knownAt, e)` is in `shelf_matches`.

Dynamic membership is therefore decided **only by the Edition the reader sees**. A held @3 that matches, while the reader sees an @2 that does not, changes nothing.

**Bitemporality.** Versions and members carry valid time and transaction time. Matches need neither, because a `(version, card)` match never changes. A shred deletes the card's matches: a kept match would answer "was it on this shelf?" about shredded content.

## 2. Backfill and the matcher (s13-backfill, Opus; Fable owns locality and gates)
**Backfill when a rule changes.**
- A rule change writes a PENDING version and its `shelf.backfill` queue row in one transaction.
- Each batch is one transaction:
  1. Check that the claim and the fencing token are still this worker's.
  2. Abandon if the version is no longer the PENDING one.
  3. Evaluate the compiled rule over `card_no` in (cursor, cursor+5,000], up to `upper_card_no`. This covers every committed card, readable or not, so as-of reads and later releases are right.
  4. `INSERT … ON CONFLICT DO NOTHING`, then advance the cursor.
- When it finishes, one transaction closes the old version, makes the new one ACTIVE and bumps `shelves`.
- Readers see the old rule until that switch, never a half-built one. A rule changed during its own backfill ABANDONs the PENDING version.

**The matcher.**
- `ShelfMatcher` runs on a lease (`shelf-matcher`). It follows `publication_log` through `OutboxCursor`, below the shared horizon, so it can lag but never skip.
- PUBLISHED and RELEASED: evaluate the card against every ACTIVE and PENDING version whose `under` roots cover it. Pruning is by `shelf_rule_roots`, plus an `EpochCache` atom index.
- SHREDDED: delete the card's matches.
- SUPERSEDED, QUARANTINED, WINDOW and holds need nothing, because `reader_edition` decides at read time.
- It is not a Dock step: ingest never waits on it.

**Ordering.** A card committed before the backfill snapshot is covered by the backfill. A later card's log row comes after the version exists, so the matcher evaluates it against PENDING too. Both paths are idempotent.

**Ontology.** When a new ontology Edition changes subsumption for a rule's `compiled_for`, the server proposes a new PENDING version and queues it (FR-07).

**Load targets.** Rules × Editions is never scanned.
- At 200 Editions/s with 2,000 live rules (k ≤ 20 relevant per card): ingest drops by at most 5%, and the matcher lag p95 is at most 5 s.
- A backfill over 1M cards takes at most 10 minutes.
- Caps: 2,000 dynamic rules per installation; 2 concurrent backfills; backfill claims run below Dock priority.

## 3. Security (all lanes; Fable gates)
**Per reader only.**
- Every member, facts, graph or search answer is computed from the reader's scope, `reader_edition` and membership, all together. No count that ignores the reader is ever stored or served.
- Pages are `{members, cursor}`, with no totals.
- Backfill status shows only `PENDING` or `ACTIVE`.

**Existence.**
- A homed SHELF is visible to `content.read` at its home node; editing needs `content.curate` there.
- A Study Table is visible to its owner and its current shares.
- An agent sees a Shelf only if every person behind it does.
- An unseen, nonexistent, expired or retired Shelf answers one identical 404: "There is no shelf X."
- Adding a node the caller cannot read answers the same 404 as a missing node.

**Rule text.**
- Only editors see `rule` and the static node list. Viewers see name, description, kind and their filtered members.
- At compile time, every Call Number in a rule or member list must be visible to the author.
- Granting EDIT requires the grantee to see every node referenced. This is checked at approval.

**Preview** (`POST /shelves/rules/preview`) runs under the author's own scope, with scope-first cost, and returns the first page only.

**Timing.**
- Member reads start from the reader's side: the reader's allowed-minus-denied ordinal ranges go into `shelf_volume_index`, with one `reader_edition` probe per visible Volume. Hidden Volumes cost nothing.
- The residual is a visible Volume whose only matches are hidden Editions. It costs one probe and is recorded in LIMITS. It is gated as S11 ended: two copied worlds that differ only in hidden plants, timed interleaved, the order-balanced paired shift two-sided within max(0.5 ms, 2%), with the K-S figure reported beside it. If it fails, the route is rebuilt to read nothing hidden; padding is not the remedy (S11 showed it covers only shifts well under a step).

**Free text.** A curator can type a secret into a Shelf title, as into any document. This goes in LIMITS.

## 4. Tier C (s13-tierc, Opus; Fable gates)
- `GraphScope.Rule.Subtrees` gains a narrowing selector, `shelf (shelfId, version)`.
- `ScopeSql.selectors` adds: the graph's card is a member card at (validAt, knownAt), using the same membership SQL as §1.
  - DOMAIN slices of member cards are included. Built-in slices are included only when named. DOMAIN reference data (no card) is excluded.
- `urn:focus:<shelfId>` is accepted in `graphs`, in FROM and in the `shelf` field of `/graph/query`, and resolves to the selector. It is never stored.
- `GET /api/v1/facts?shelf=` is added.
- **`shelf=` on search** (`POST /api/v1/search`):
  - A Shelf narrows, so the search is always carved, also for a reader of every Library: words "scope" and meaning "exact" only, never an index route.
  - The reader's visible members, as of the search's time, enter the cover as document keys (`ScopeDocs.Cover.docs`), intersected with the reader's scope and `under`. Members the reader cannot see are never read.
  - More keys than the cover allows (20,000) is refused with one sentence, as the S11 gate ruled for any Card too fine for keys.
  - The S11 limits apply to the intersected count: the 3 s budget over 20,000 passages, meaning only over 400,000, refused over 2,000,000. The count is of the reader's own visible members, so the answers reveal nothing about hidden ones.
  - `SearchRoutesLeakageTest` gains a Shelf with hidden members among its plants.
- **External store (S12, the `sparql` plugin as built):**
  - the scope expands to the visible member graphs only, as each query's `FROM` and `FROM NAMED`, so the `max-scope-graphs` refusal (2,000) and the `max-request-bytes` refusal reflect only what the reader can see;
  - the plugin keeps no history, so a Shelf read as of an earlier `knownAt` works for Edition graphs (they never change) and is refused with the plugin's existing sentence for Domain KG slices;
  - proven on Fuseki only, the one store the plugin is certified on. Neptune and SigV4 are not built (§7);
  - `GraphScope` is an SPI change: the conformance kit gains the shelf selector, and both providers pass it in the same merge.
- **Limits by vector size.** The figures above were measured at 384 dimensions and stay as written (S15 ruling 4).
- **Lens:** shelf scopes fall back to SQL in S13. A Lens member bitmap has no sprint: it is built only if the S14 canvas bench misses its target on SQL (S15 ruling 5).

## 5. API, MCP and console (s13-api Sonnet, s13-console Sonnet)
**REST**
- `POST /api/v1/shelves`, answering 201 with an ETag.
- `GET /api/v1/shelves?kind=&under=&cursor=`.
- `GET`, `PATCH` (If-Match) and `DELETE` (retire) on `/api/v1/shelves/{id}`.
- `POST` and `DELETE` on `…/members`.
- `GET …/members?validAt&knownAt&cursor&limit≤200`, answering callNumber, title, editionNo and `via` STATIC|RULE|PIN.
- `POST …/shares` (direct, or 202 with a changeId) and `DELETE …/shares/{p}`.
- `POST /api/v1/shelves/rules/validate` and `/rules/preview`.
- `POST …/proposals` for re-home and publish.
- Audit `shelf.*`, with ALLOWED, DENIED or FAILED.

**MCP:** `list_shelves`, `get_shelf` (members paged), a `shelf` argument on `query_graph` (and on `search_catalog`, through `LibrarySearch`), and `study_table_add`. Agents get no create-rule or share tools.

**Console**, thin (the server decides):
- `/shelves`: a grid;
- `/shelves/{id}`: Members, Rule (editors only) and Graph tabs; the Graph tab is the existing explorer with the selector;
- `/shelves/new`;
- "Add to Study Table" on Stacks rows;
- shares, re-home and publish in `/admin/approvals`;
- a sitemap entry under Library.

## 6. The bundled language model (s13-bundled-llm, Opus; Fable gates the provider contract, determinism, the language hold and the licence set)
The design is [Bundled_LLM.md](Bundled_LLM.md) §2–§4; this section fixes what S13 builds and where the exam result changed that note. Where the note says Granite, read Phi-4-mini.

**The model in `suci-models`.**
- Folder `phi-4-mini-instruct-q4km/`: `pieces.json`, `model.gguf.part-01 … part-51` (51 × 49,000,000 bytes, the last one shorter), `card.md`, `LICENSE` (MIT), `PROVENANCE.txt` (source revision, safetensors hashes, converted with llama.cpp v1.2.0; both files are on disk).
- Cut with `bin/suci-model-cut`; `suci-model-cut --verify <folder>` (new, small) runs before the commit. Committed once and pushed in batches under 2 GB (two pushes at least). **The push is the lead's act, after Fable's sign-off on the hashes and the licence set**; it cannot be undone.
- suci-server keeps the pins only: `models/phi-4-mini-instruct-q4km/{pieces.json, card.md, LICENSE}` and the `models.lock` entry, with `modelsCommit` moved to the new `suci-models` commit. The `pieces.json` beside the pieces must be byte-for-byte the pinned one, or the model is not loaded.
- Granite is not committed anywhere. An operator may add another model folder in the same format with its own card.

**The runtime.** llama.cpp `llama-server` v1.2.0 at commit `7b923e60…` (the engine measured in LIMITS), CPU only, no curl, no web UI, as a child process on `127.0.0.1` with a random key.
- `suci-models/runtime/llama-server-<version>/<os>-<arch>/llama-runtime.zip` with its own `pieces.json`, `LICENSE` and `PROVENANCE.txt` (the exact CMake line); pinned in `models.lock`.
- **linux-x64:** built in the glibc 2.28 image, libstdc++ static, so it starts on RHEL 8 and 9. Never cut.
- **win-x64:** built here with the approved Windows toolchain, C runtime static and OpenMP off, so that the lane does not wait for anyone; the owner's Windows test is its proof. If the owner builds `llama-server.exe` with MSVC from the same commit, that build replaces it as a new runtime folder. Never cut.
- **linux-aarch64:** with the arm64 toolchain. First on the cut line.
- Upstream's own release archives are not used.
- Unpacked to `<suci.home>/cache/runtime/<sha256>/`, every file hashed; `suci.llm.bundled.runtime-dir` for `noexec` or allow-listed folders. Never `/tmp`.

**The provider.** `BundledProvider implements LlmProvider`, kind `bundled`, in `java/suci-llm-bundled` (depends on `suci-llm`, and on `suci-embed` for `ModelPieces` and `ModelFolder`; they are not lifted into a shared module in S13). It owns the child and hands the wire work to `OpenAiCompatibleProvider`. `Gateway`, `Tier3Runner` and `Extract3Job` keep policy, budgets, redaction, output checks and evidence.
- Identity: `modelDigest` is the SHA-256 of the joined GGUF, which is the card's `model_sha256` and the hash `ModelGate` checks. Residency `local`, fixed in code.
- Start, warm-up, one request at a time, restart with a growing pause (3 times in 10 minutes), the pid file and orphan clean-up through `ProcessHandle`, the log without prompts: as the note's §4.
- **Memory:** refused with one sentence when total RAM is under `min-ram-gb` (8) or available memory is under the model's size × 1.3 + 1 GB (about 4.2 GB for Phi; about 3.5 GB resident, an estimate the lane measures). The server keeps running.
- **Settings:** as the note's table, with `suci.llm.provider.bundled.model` = `phi-4-mini-instruct-q4km`. `suci.llm.providers` defaults to `bundled`; an install that names providers today does not change.
- **Readiness:** `llm` in `/api/v1/health/ready` (`off`, `idle`, `starting`, `ready`, `unavailable` with the sentence). Reported, never DOWN.
- **No model at all** (providers `none`, no models folder, runtime refused, memory short): Tier 3 is off cleanly as today; Editions publish with Tier 1 and Tier 2 facts; nothing retries for ever.

**The language hold (rule c).**
- The card lists `languages: [en]` (§0). `Tier3Runner` reads the APPROVED card's languages with the provider it is about to use.
- A passage whose language is not on the list is **held before any call**: never sent, never run and discarded, never silent. The hold shows on the Dock like a model hold (`ModelHeld`), with one sentence: `Tier 3 was not run on this passage: the language model phi-4-mini-instruct is approved for English only, and this passage is in French.`
- A passage whose language is unknown is held the same way ("…and this document does not state its language"). `Tier3Runner` never guesses a language (it reads the front matter today), and S13 does not start guessing. The lane reports what share of the test corpora this holds; Fable rules on it at the gate.
- The hold is the card's, not the bundled provider's: any LLM card limits Tier 3 to its languages. Granite 3.3 8B or any other model on an operator's own server sits the same exam and gets its own list.
- LIMITS names French and German as held on the bundled model.

**The card and its evidence.**
- An `LLM` card for `phi-4-mini-instruct-q4km`, proposed and approved through `model.card.approve`, with `model_sha256` the joined GGUF's.
- **Attached: the signed S12 exam reports** from `~/suci-bench-scratch/s12-exam/phi` and `phi-rerun` (`report.json`, `report.sig.json`, `answers.jsonl`), as `T3_EXTRACT` exam evidence. They are copied into the card's evidence before the scratch folder is cleaned; the scratch signing key is not copied anywhere.
- **The exam is sat again through `BundledProvider`** (180 passages, about 25 minutes, the S12 run's thread count). At temperature 0 the answers should equal the S12 run's. If they do, the S12 reports stand as the card's evidence and the new report is attached beside them. If they differ, the new run is the evidence, the floor is applied to it, and Fable rules before the card is approved.

**Licence set, filed before the first commit to `suci-models`:** Phi's MIT `LICENSE` and `PROVENANCE.txt`; llama.cpp's MIT `LICENSE` and the third-party licences in its tree at the pinned commit, in NOTICE and `THIRD-PARTY.txt`; an SBOM entry with the commit. Haiku writes the entries; Fable checks them.

**Docs (Sonnet):** CONFIGURATION (every setting and child flag), SIZING (threads beside in-server embedding; memory), LIMITS (speed: reads 84 tokens/s, writes 18, about 8–9 s a passage; English only; no hard memory cap; the unsigned Windows executable and its allow-list hash), the install guide.

**Not in S13:** the Librarian's `ANSWER` path, its timeout and its passage count on the bundled model (S14, which rewords its decision 1 at its own refresh); code signing for the Windows runtime (before the first Windows pilot); a hard memory cap on the child.

**Rulings during S13 (Fable).** (1) Language hold: a pure-Java detector in suci-dock (function-word profiles, Latin-script check, fail closed) releases a passage with no stated language as English only when confident; a stated language always wins; OutputCheck still gets `und`; `suci.llm.language.detect` on by default (reverses "S13 does not start guessing"). Gate: zero FR/DE test passages released as English, ≥ 95% of the exam corpus released. (2) linux-aarch64 runtime cut to S14 (needs an arm64 host or the owner's yes to host binfmt). (3) The exam re-sit through BundledProvider stays in S13, run alone after the 1M bench; `op` scored straight after if the re-sit's answers equal S12's, else `op` goes to S15.

## 7. Carried from S12: what S13 takes and what waits
| Item (source) | Ruling | Where |
|---|---|---|
| Spring test context cache size (`spring.test.context.cache.maxSize=6`) | **S13** | §0, foundation |
| FeedGate test database teardown flake | **S13** | §0, foundation |
| Comparison (`op`) asked and scored in Tier 3 (S12 lanes ruling: "R3 asks for it") | **S13**, cut line 4 | `s13-bundled-llm`, below |
| Tier 3 re-extract job (the S12 cards lane did not add it) | **S13**, cut line 5 | `s13-bundled-llm`, below |
| Per-binding scope check in the `sparql` plugin (optional in LIMITS) | **S13**, cut line 3 | `s13-tierc`, below |
| Re-embed job | **S15** | it is S15's `search.reembed` (§3 there); the hourly embed sweep covers held Editions until then |
| GIN-first words for carved scopes, with the scope in the index key | **R3, after S15** | a side lane of S16's contract; not S13 or S14 |
| 10M in-memory rerun with its leakage gate | **R3, when a host exists** | with the GIN-first lane; before S18 sizes the pilot (owner question) |
| Webhooks (below the S12 cut line; tables exist) | **R4, S20** | with agents and per-reader delivery |
| Neptune and SigV4 | **no sprint** | when a bank asks; certified by the same kit run |

**Ruling (Fable, 2026-12-29; owner: reach R3 soon, performance later).** Performance-only targets (the 10-minute Shelves backfill, the 5 s matcher lag, embedding throughput, the 10M rerun) are recorded, not gating, and move to the R3/R4 performance run. Their correctness halves stay blocking: 50 kill -9s give the same result, the matcher lags and never skips, the lease behaves. The quiet leakage timing run (seven CLEAN at load ≤ 3) is due before the pilot bank (S18) and GA, not before the R3 tag.

**`op` in Tier 3.** The extraction schema already carries `op` (`Prompt.java`); the prompt does not ask for it, so R2 scored it only when given. S13 asks for it in a new prompt version (a new replay key) and the exam scores it on every item that has one. It lands only after the bundled card's re-sit, as its own exam run: if English stays above the floor, the new prompt ships and its report joins the card; if not, the R2 prompt stays, LIMITS says so, and `op` goes to S15.

**Re-extract.** `suci-admin tier3 reextract [--under <node>]` queues `tier3.reextract` for Editions that have no Tier 3 run under the provider and prompt now in use: those published before the card was approved or the policy turned on, and those held by a model hold that has since cleared. Newest first, on the background workers, resumable, charged once per passage, under the same policy, card and language checks as a fresh run. It never re-runs an Edition that already has a run with the same replay key. It does not make a fresh install wait: new Editions are extracted as today.

**Per-binding scope check.** Today the scope reaches the store only as `FROM` and `FROM NAMED`, and the dataset probe catches a store that ignores them. With Shelves the scope is narrower than the reader's ACL, so a store that leaked across it would show graphs the reader may read elsewhere but not on this Shelf. The plugin checks every `GRAPH ?g` binding it returns against the scope's graph set (already in memory, at most 2,000) and fails the query with the store-error sentence if one is outside. Setting `check-graph-bindings`, on by default; its cost goes in LIMITS.

**GIN-first and 10M, for the lead in `Suci_Sprint_Plan.md`.** S13's `shelf=` search uses the "scope" route only; `suci.search.words-gin-first` stays off and refused in production. The R3 fix (terms keyed by scope, or an index per scope) changes the search tables, and S15 changes the vector columns beside them, so it is measured once, after S15, in a lane of the S16 sprint (Diff and Ripple touch no search). The S11 carved limits stand until then.

## 8. Proof (s13-leakage: Fable designs, Opus builds; s13-diff and s13-bench: Sonnet, with Haiku generators)
**Leakage v7**, with 0 findings and a planted-leak control. It adds a `TIMING` kind and probes:
- hidden members in static, dynamic and hybrid Shelves;
- a pin to a superseded Edition;
- 404 twins for get, add and share;
- rule text;
- preview;
- an expired Study Table;
- the agent intersection;
- as-of before a grant;
- a shred, then a match probe;
- `shelf=` on graph and facts, on PostgreSQL and on the external store (Fuseki);
- a non-local rule atom planted on purpose, which the suite must catch.

**Timing gate**, as S11 ended: copied worlds timed interleaved, the order-balanced paired shift, two-sided, within max(0.5 ms, 2%); K-S (pooled, 600 per side) is reported beside it and is no longer the gate. Probes:
1. members with 50,000 hidden matches vs none;
2. a hidden Shelf id vs a nonexistent one;
3. adding a hidden node vs a missing one;
4. a shelf-scoped graph query, hidden-heavy vs empty;
5. `facts?shelf=`;
6. preview of a rule matching only hidden content vs one matching nothing;
7. search with `shelf=`, a Shelf with 10,000 hidden member passages vs none (words "scope" and meaning "exact").

**Differential test.**
- Random worlds (2k cards, 50 rules, 20 readers) under random publish, supersede, quarantine and release, shred, window, move, rule change and ontology Editions.
- The API members must be byte-equal to a direct SQL oracle: the compiled rule over `reader_edition`, plus the ACL, with no `shelf_matches`.
- 10,000 cases, including during ingest and across a rule change. The answer is the old rule or the new one, never a mix.

**Backfill tests:**
- 50 random kill -9s mid-batch give the same result as a clean run;
- a stale worker is rejected by fencing;
- a rule change mid-backfill ABANDONs;
- a publish racing the backfill start is matched;
- a matcher restart resumes with no gap.

**Bundled model tests** (§6), fast by default, on Linux and Windows:
- a fake `llama-server` (a small Java HTTP server started as a child) covers start, warm-up, crash and restart, orphan clean-up, the key, the memory refusal and every failure sentence;
- a `pieces.json` beside the pieces that differs by one byte from the pinned one: nothing is read, one sentence;
- a call without the key to the child's port is refused; the child's log holds no passage text;
- the language hold: a French and a German passage are never sent (the fake server counts calls), an English one is;
- one test loads the real model, only with `SUCI_TEST_LLM_MODEL=1`: the same request gives the same bytes 20 times across a restart.

## 9. Gate (s13-gate, Fable, last)
From a fresh database built from the full schema file at 0.25.0, with `SUCI_TEST_REQUIRE_MODELS=1`:
1. Leakage v7: 0 findings, and the planted-leak control fires, on PostgreSQL and on the external store.
2. The timing gate: all seven probes within max(0.5 ms, 2%), K-S reported.
3. The differential test: 10,000 cases, byte-equal to the oracle.
4. Backfill: the kill tests, fencing, ABANDON, the publish race, the matcher restart; the load targets of §2, each stated in LIMITS with its figure if missed.
5. SHELF tier: the constraint, the trigger and the two refusals; no SHELF graph exists.
6. Bundled model: a fresh install on Linux and on Windows (the owner's test), with no setting, embeds, and runs Tier 3 on one English Edition once the policy and the card allow it; a French passage is held with the sentence; with the models folder taken away the server starts and Tier 3 is off.
7. The Phi card is APPROVED, its hash equals `models.lock` and the joined GGUF, and the signed exam reports are attached. `suci-models` is at `modelsCommit` and every folder passes `--verify`.
8. The licence set is complete (NOTICE, `THIRD-PARTY.txt`, SBOM).
9. Full Maven verify, console pytest, suci-ml and suci-testdata pytest green on Linux; the Windows run by the owner; LIMITS, SIZING, CONFIGURATION and CHANGELOG updated; the traceability workbook current; test databases, buckets and scratch folders removed.

A leakage finding, a failed timing probe or a never-cut item missing blocks the close. Anything on the cut line that was cut is named in LIMITS and in the next contract's carry-overs.

## 10. Lanes (at most two builders at once)
| Lane | Model | Owns |
|---|---|---|
| s13-foundation (first, alone) | Opus | §0. Sole editor of schema, `ServerConfiguration`, sitemap and `java/pom.xml`; the two test fixes |
| s13-model | Opus | `suci-shelves`: `ShelfRule`, `RuleSql`, `PgShelves` membership |
| s13-backfill | Opus; Fable owns locality and gates | `ShelfBackfillJob`, `ShelfMatcher`, ontology recompile |
| s13-tierc | Opus; Fable gates | `GraphScope`, `ScopeSql`, `GraphQueries`, `facts?shelf`, `shelf=` on search, tier hardening, the plugin's shelf scope and binding check |
| s13-bundled-llm | Opus; Fable gates; Sonnet docs; Haiku licence and lock entries | §6 and the `op` and re-extract items of §7: `suci-llm-bundled`, `bin/`, Dockerfile, NOTICE, the `suci-models` folders, `Tier3Runner`'s language hold |
| s13-api | Sonnet | `ShelvesController`, `ShelfShareHandler`, MCP tools |
| s13-console | Sonnet | suci-ui shelves screens; the card's languages on the approval screen |
| s13-leakage | Fable designs, Opus builds | v7, the timing gate |
| s13-diff, s13-bench | Sonnet; Haiku generators | differential test, load |
| s13-gate (last) | Fable | §9 |

Opus merges; Fable signs each gated lane before its merge. Several lanes go into one full build and one tracker update; a lane runs only its affected tests.

**Order, two at a time:**
1. foundation, alone;
2. model ∥ bundled-llm, part 1 (provider on the fake server, pieces cut and verified, linux-x64 runtime, the language hold);
3. backfill ∥ bundled-llm, part 2 (win-x64 runtime, card and reports, the re-sit, the push to `suci-models`; then `op`, re-extract, aarch64 if not cut);
4. tierc ∥ api;
5. leakage ∥ console;
6. diff ∥ bench;
7. gate.

The Windows runtime is finished in step 3 at the latest, so the owner's Windows test has the rest of the sprint.

**Risks:**
- matcher load on ingest;
- the residual of hidden Editions inside visible Volumes;
- the cost of JSONB predicates;
- `GraphScope` is an SPI change that touches the S12 plugin and its conformance kit;
- locality eroding as atoms are added. Every new atom needs Fable's sign-off;
- **English only.** The bundled model gives no Tier 3 in French or German, which EU and Canadian banks will ask for. Until S15's hosted `EXTRACT` adapter, the only way is an operator's own model server with a card that passed the exam in those languages;
- documents that do not state their language get no Tier 3 on the bundled model (§6); the share is unknown until the lane measures it;
- the Windows build made here may be refused by AppLocker or WDAC as an unsigned executable; the allow-list hash is the answer until there is a certificate;
- a push of 2.5 GB to `suci-models` is permanent; a wrong byte is paid for twice;
- the re-sit may not reproduce the S12 answers (thread count, build flags); then the new run decides;
- the sprint now has two tracks. The cut line takes the bundled extras first, then the Shelves extras, and never the never-cut list.

**Deferred:**
- materialised Shelf graphs and the ontology lens;
- Lens shelf scopes (no sprint; only if the S14 canvas bench asks);
- saved-search rules;
- Tier 3 facts in rules;
- SPARQL `ASK` rules;
- Reading Room and the Librarian on the bundled model (S14);
- reader-facing `shelf.updated` feed events and webhooks, which need per-reader delivery (S20);
- per-Shelf LLM budgets;
- re-embed (S15); GIN-first words and the 10M rerun (R3, after S15); Neptune and SigV4 (when a bank asks);
- a model under 1B, Granite as a bundled model, code signing for the Windows runtime, a hard memory cap on the child.

## Owner question
**Is there a quiet host for the 10M in-memory rerun in R3** (at least 64 GB of RAM, since the search set is about 30 GB per 10M passages; about 150 GB of disk for two copied worlds at 67 GB each; nothing else running)? Recommended answer: **yes if one can be had before S18, for a few days; otherwise no rerun.** Without it the 10M figures stay stated limits, "200 ms p95 is shown at 1M only" stays in LIMITS, and the pilot Wing is sized inside what 1M proved. This machine is not that host. Nothing in S13 waits on the answer.
