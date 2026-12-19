# Sprint 9 contract: Domain KGs, scoped graph queries, Tier 2, maker-checker

Reconciled by the lead from two independent analyses (Fable and Opus). Builders follow [Builder_Rules.md](Builder_Rules.md). Each lane works in its own worktree, and only the lead changes shared files.

## 0. Foundation (one Opus builder, first)
- **Schema 0.17.1 → 0.18.0:**
  - `domain_kgs(kg_id, slug, iri 'urn:kg:<slug>', display_name, node_id, created_by, change_id, tx_from, tx_to)`: a KG is defined at a Directory node.
  - `domain_routes(kg_id, ontology_iri, tx_from, tx_to, change_id)`.
  - Checks on `rdf_graphs`:
    - EDITION ⇒ `card_id` and `kg_id` null.
    - DOMAIN ⇒ `card_id` and `kg_id` (a new column) not null; a DOMAIN slice always has a source card.
    - SHELF ⇒ `card_id` null.
  - `extractions.kind` gains `ENTITY`. `acquisitions.step` and `saga_steps.step` gain `extract2` and `route`.
  - `admin_changes` gains `scope_path ltree`, `subject_principal`, `summary`, `diff JSONB`, `basis_sha256`, `expires_at` (7 days), `decision_note` and `failure`, plus states `WITHDRAWN` and `FAILED`.
    - A trigger keeps the payload immutable and allows one decision only.
    - `CHECK decided_by <> proposed_by AND decided_by <> subject_principal`.
    - An index on `(state, proposed_at)`.
  - Permission `graph.manage` on the admin role.
- **SPI:** `GraphScope.Rule.Subtrees` gains `Set<GraphTier> tiers` and an optional `Set<Iri> kgs`. Both may only narrow. The old constructor defaults to EDITION and DOMAIN. Add an empty `ScopeRewriter` interface signature.
- **`GraphStores`** (replaces `DockGraphStore`): `writer()`, `reader()`, `capabilities()`.
- **DockService:** `QUEUED` becomes `commit → resolve → extract → extract2 → validate → graph → route → publish`. `extract2` and `route` start as stub steps that do nothing.
- **Interfaces:** `ChangeHandler` for maker-checker (lane F fills it in).
- **suci-ml.** In `ml.proto`, fields are appended only, never renumbered:
  - passages (id, text);
  - offsets in Unicode code points;
  - `model_sha256` pinned on the request, refused on mismatch;
  - an `Info` RPC;
  - runtime facts on the answer.
- **Build:**
  - Fetch the grpc and protobuf plugin, and protoc 4.x, into `lake-m2` once.
  - New module `suci-ml-client`.
  - Sitemap: `/graph` and `/admin/approvals` (moved from S17) are planned for S9.

## 1. Domain KGs (Tier B) are slices
- **Slices.** A Domain KG is logical: it is stored as **one slice graph per source Edition**, `urn:kg:<slug>/<cardId>`, tier DOMAIN.
  - Each slice carries the source's `card_id` and `ltree_path`. These are derived in SQL from the card, never passed in.
- **Scope.** `ScopeSql` admits a slice only through `card_id = reader_edition(volume, validAt, knownAt)`, exactly as Edition graphs are admitted.
  - Supersession, holds, withdrawal, windows and as-of answers therefore come with no retraction step.
  - Shredding drops every graph of the card.
- **The `route` step** runs after `graph`, in that step's transaction. For each KG defined at an ancestor-or-self of the Volume that routes an ontology the Edition validated against, it writes that ontology's namespace triples plus `rdf:type` as the slice.
  - The output is deterministic and carries `sliceSha256`.
  - The step refuses a slice whose subjects are not the Edition IRI or `<edition>#…`.
- **Tier 2 mentions** go to their own slice `urn:kg:mentions/<cardId>` (§4). Tier A stays exactly what the document says.
- **Defining a KG** (`graph.domain.create`) and **changing its routes** (`graph.domain.route`) are maker-checker kinds that need `graph.manage`.
- **Reference data** (for example FIBO): `suci-admin graph load --into urn:kg:<slug>` loads it as a slice of the KG's own node with no card. A reference slice is readable by anyone who can see the KG's node (`card_id` is null and the path is the KG node). The schema check allows this one case: DOMAIN with `kg_id` set and `card_id` null means reference data.

## 2. The compiler (`suci-graph-pg`, `suci-query`)
- **Tiers and KGs.** `ScopeSql` applies the `tiers` and `kgs` selectors.
- **Property paths.** Link, Inverse, Sequence, Alternative and Repeat (`*`, `+`, `?`) are supported, with a depth cap of 8 and cycle elimination, as recursive CTEs that join the scope and the current statements at **every step**.
  - Refused: NegatedSet, and zero-length paths with both ends unbound.
- **No timing leak.** An unknown constant resolves to a sentinel id and the query still runs, so response time does not reveal whether a term exists.
- **`ScopeRewriter`** (suci-query) rewrites a plan into a scoped plan for other providers:
  - a constant graph is kept if it is in scope, otherwise it becomes empty;
  - `?g` becomes `Values` joined to the pattern;
  - the default graph becomes a hidden `?_g` with `Values`, under Distinct/Project;
  - paths are supported only on a constant graph.
- **`PgGraphScopes.expand(Subtrees)`** expands to `Graphs`, up to `maxScopeGraphs`. Beyond that the answer is: "Your scope covers too many graphs for this graph store; narrow it with under."
- **Proofs:**
  - A Jena reference provider (test scope) runs rewritten plans with no scope, and must equal the oracle.
  - Conformance must reach at least 160 cases, including paths.
  - The random-scope property test is extended to paths and slices.
- **Deferred:** `PlanToSparql` (S12).

## 3. Query surface (`suci-app/graph`, `suci-mcp`)
- **`GraphScopes.forReader(principal, validAt, knownAt)`** turns the CardScope for content READ into `Subtrees`. For agents it intersects with the sponsor's card, matching `Authority` exactly. System-admin reads are audited as privileged. **This is the leak boundary.**
- **`POST /api/v1/graph/query`.**
  - Request body is at most 64 KiB, read with `Bodies.read`: `{query (≤32 KiB), validAt?, knownAt?, under?, graphs?: "editions"|"domain"|"all", kg?: [slug], limit? (default 1000, max 10000), timeoutMs? (default 10000, max 30000)}`.
  - Plans are capped at 48 patterns and 1000 VALUES rows.
  - Answer: W3C SPARQL JSON results (`head.vars`, `results.bindings`; ASK gives `{boolean}`), plus `truncated`, `truncatedBy: ROWS|TIME`, `validAt`, `knownAt` and `queryId`. **No elapsed time.**
  - An empty scope answers 200 with no rows. A hidden or nonexistent `under` answers 404 "there is no node …".
  - At most 2 concurrent queries per principal (429 beyond that), plus a node-wide semaphore.
  - **Errors:**
    - a parse error is 400 with the position only;
    - an unsupported operator is 400 naming it;
    - any other failure is a fixed sentence plus `queryId`, with the detail only in the server log;
    - errors never name a graph, give a count or show SQL.
  - **Audit:** action `graph.query`, target `sha256:<query hash>`. The detail holds `validAt`, `knownAt`, `rows` and `truncated`, **never the text**. Outcome is ALLOWED, DENIED or FAILED.
- **MCP `query_graph`** `{sparql, validAt?, under?, limit ≤500 (default 100)}` returns the same JSON, capped at about 64k characters. It is audited with `on_behalf_of`.
- **Explorer endpoints.** Built as `QueryPlan`s in code, not SPARQL text, and run through the same scope:
  - `GET /api/v1/graph/node?iri=&dir=out|in|both&validAt=&under=&limit≤100&cursor=` answers `{node:{iri, labels, types}, edges:[{dir, predicate, other, graph}], next, truncated}`.
  - `GET /api/v1/graph/kgs` lists only KGs with a slice in scope.
- **One door.** `GraphQueries` is the only path, shared by REST, MCP and the explorer.

## 4. Tier 2 GLiNER
- **Worker** (suci-ml, Python, gRPC):
  - Runs `onnxruntime`, `tokenizers`, `numpy` and `grpcio`; **no torch at run time**. A dev-only `export` extra produces the ONNX once.
  - Uses an **Apache-2.0** GLiNER v2.1 model (verify the licence and record it in `models.lock` with SHA-256, source and licence). Nothing is downloaded at run time.
  - CPU only. `intra_op` threads come from config, `inter_op=1`, sequential execution, deterministic compute, a fixed optimisation level, FP32.
  - One passage per run; parallelism comes from separate processes.
  - Scores are rounded to 1e-4; ties are broken by (start, end, label).
  - The worker refuses to start if the model hash does not match its manifest.
- **Java side.** `suci-ml-client` plus the Dock step `extract2`:
  - **Off by default**, enabled per subtree in settings. When off, the step's detail is `{skipped:"tier 2 is off"}`.
  - Windows of at most 384 tokens at paragraph boundaries, cut deterministically in Java.
  - Labels come from `suci.yaml extract.tier2.labels`.
  - Rows are `extractions(tier 2, kind ENTITY, label, value{text, score}, span_ref)`. Code-point offsets are converted to the Java form.
  - `tier2_fingerprint` (model, tokenizer, ORT version, labels, threshold, chunker version) and `resultSha256` go in the step detail.
  - When enabled the step blocks publish and retries with backoff. It has its own concurrency limit.
- **Graph.** Mentions are written as `<edition#mN> a suci:Mention; suci:label; suci:text; suci:span; suci:score; prov:wasGeneratedBy <urn:suci:software:tier2/<fingerprint>>` into the `urn:kg:mentions/<cardId>` slice. They are never typed with ontology classes. A built-in closed `suci:MentionShape` checks them.

## 5. Maker-checker (generalised)
- **Rule:** whatever grants or widens access needs a second person; whatever revokes or narrows applies at once and is audited.
- **`PgAdminChanges` with `ChangeHandler` beans.** Kinds in S9:
  - `role.assign` (every grant, not only self-grants);
  - `scim.member.add`;
  - `setting.change`;
  - `graph.domain.create` and `graph.domain.route`;
  - `group.member.add` when the group holds a role. This kind may be deferred.
- **Approval rules:**
  - The approver is neither the proposer nor the subject, holds `change.approve` covering `scope_path`, and is checked again at apply.
  - At apply, `basis_sha256` is compared and a changed before-state gives 409 STALE.
  - Approve-and-apply is atomic, under `FOR UPDATE`.
  - Expiry is 7 days.
- **API:**
  - `GET /api/v1/admin/changes?state=&kind=&mine=`. A change is visible only to its proposer and to eligible approvers; anything else is 404.
  - `GET /{id}` returns the diff and `you:{approve, reject, withdraw}`.
  - `POST /{id}/approve {note?}`, `/reject {reason ≥10}`, `/withdraw`.
  - Proposing answers `202 {changeId, state}`.
  - The old approve URLs remain for one sprint as aliases.
- **Development switch.** `suci.admin.maker-checker.enabled` defaults to true; the production profile refuses false.

## 6. Console
- **`/graph`:** a SPARQL editor with examples, a results table and a node page with linked IRIs. It uses server-rendered Jinja only; WebGL waits for S10.
- **`/admin/approvals`:** Waiting and Mine tabs, a diff view, and approve, reject or withdraw, each confirmed first.

## 7. Evidence for done
- **Leakage suite v3, 0 findings, with the control still detecting a planted leak.** Probes:
  - slices from hidden, held, superseded or shredded Editions never appear through REST, MCP or the explorer;
  - a path never hops through a hidden graph;
  - a hidden constant graph gives the same bytes as a nonexistent one;
  - error bodies are identical with and without hidden data;
  - the `truncated` flag and row counts do not change when hidden data is added;
  - the `kg` and `under` selectors cannot widen scope;
  - agent intersection;
  - the SCIM key refused.
- **Timing:** the latency distributions for a hidden term and a nonexistent term cannot be told apart (K-S test, p > 0.01).
- **Routing:** two runs give the same `sliceSha256`. After @3 is published, readers see the @3 slice; as of before @3 they see the @2 slice.
- **Tier 2:** a 200-document corpus run twice, with a worker restart and a different process count, gives identical rows and slice hash. A model mismatch is refused. Throughput is recorded in `LIMITS.md`.
- **Maker-checker:** self-approval, approval by the subject, a stale basis, approving twice and an expired change are all refused. The old flows pass their old tests. Every transition is audited.
- **Build:** full verify green, and suci-ml and suci-ui pytest green.

## Deferred
- `PlanToSparql` and remote SPARQL stores (S12).
- GROUP BY and aggregates; virtual `GRAPH <urn:kg:x>` constants.
- Java ONNX runtime.
- Tier 2 backfill of existing Editions; ontology-annotation labels.
- The graph canvas (S10).
- `retention.change` and `acl.change` kinds; there is no ACL write API yet.

## Addendum: response shapes, agreed with the console (lane G)
- **Changes list:** `GET /api/v1/admin/changes?state=&kind=&mine=` answers `{changes:[C]}`. `mine=true` returns the caller's own changes in any state.
- **Change object:** C = `{changeId, kind, state, summary, proposer, subject, scope, proposedAt, expiresAt, decidedBy?, decidedAt?, decisionNote?}`.
  - The detail adds `diff:{before, after}` and `you:{approve, reject, withdraw}`.
  - Approve takes the body `{note?}`, reject takes `{reason}`, and withdraw takes an empty body.
- **Knowledge graphs:** `GET /api/v1/graph/kgs` answers `{kgs:[{slug, iri, displayName, node (Call Number), routes:[ontologyIri]}]}`.
- **Node:** `GET /api/v1/graph/node`. `node.labels` and `node.types` are lists of strings. `edges[].other` is a W3C term `{type: uri|literal|bnode, value, datatype?, xml:lang?}`. `edges[].dir` is exactly `out` or `in`; `dir=both` returns both kinds.
- **Errors** use the error envelope `{code, detail, queryId?}`. The fixed failure sentence is in `detail`, and `queryId` is a sibling field.
- **Bounds:** `graphs` outside `editions|domain|all`, and `limit` or `timeoutMs` outside their bounds, answer 400 with one sentence.

## Addendum: carried in from the S8 gate
- **Term garbage collection after shredding.** Remove `rdf_terms` rows that no quad references once their graph is dropped by a shred (literals can hold plaintext). This must be safe with concurrent writers: lock the term rows (`FOR UPDATE`) and re-check for references in the same transaction, or run a periodic sweep that never races with the writer's insert-or-reuse of a term. Test: after a shred, no literal unique to that Edition remains in `rdf_terms`. Owner: lane C.

## Addendum: decided at the lane B gate (Fable)
- **Depth cap is flagged, not silent.** A repeated path that still has unreached pairs one step past depth 8 answers `truncated: true, truncatedBy: DEPTH`. The flag is computed from in-scope rows only, so it leaks nothing. `truncatedBy` is `ROWS|TIME|DEPTH`. Lane A carries it; the console shows `truncated` as it already does.
- **Seed cap.** A path seeded from a join starts from at most 10,000 distinct nodes; beyond that it is refused with one sentence before anything runs.
- **Resource limits.** `statement_timeout` is never 0. Running out of temporary space (53400) is answered like a timeout. The reader role carries `temp_file_limit`, set at deployment (superuser only; deployment docs and LIMITS).
- **Constant graphs resolve through the scope** inside the statement. A hidden graph and a nonexistent one then cost the same and show the planner nothing.
- **Hidden-term volume (residual under measurement).** A predicate used only in hidden graphs still has a real id, and its index entries may be walked. An opt-in K-S test with a high-fan-out hidden predicate measures it. If it fails, the residual is recorded in LIMITS and **S10 moves scans to scope-first order**.
- **Reserved graph IRIs.** `urn:suci:graph:*` (the sentinel `urn:suci:graph:nothing`, among others) can never be a stored graph: a CHECK on `rdf_graphs`, and refusals in the writer and the bulk loader.
