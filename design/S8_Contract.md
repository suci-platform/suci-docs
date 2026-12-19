# Sprint 8 contract: SHACL gate, Hold Shelf, PostgreSQL graph, SCIM

The lead reconciled this from two independent analyses (Fable and Opus). Builders work against it in parallel, and change it only through the lead.

## 0. Foundation (one builder, first; everything else starts only after it is committed)
- **Schema 0.16.0 → 0.17.0**, in the one schema file:
  - `hold_shelf(hold_id, card_id, held_at, reason IN ('SHACL','UNKNOWN_CLASS','UNPARSEABLE'), bindings JSONB, report_ttl, report_sha256, violations, resolved_at, resolution IN ('REVALIDATED','RELEASED','WITHDRAWN'), resolved_by, note)`. There is at most one open hold per card. A trigger allows only the `resolved_*` and `note` columns to be filled in, once.
  - acquisition state `HELD`.
  - `rdf_terms.term_id` = the first 63 bits of SHA-256 over the canonical term (kind byte, then lexical form, datatype IRI and language tag, each length-prefixed; no Unicode normalisation). It is no longer IDENTITY. On a collision, the colliding term takes its id from the negative-range sequence `rdf_term_collision_seq`. `term_hash` (16 bytes) stays the authority.
  - `graph_outbox.tx_id xid8 DEFAULT pg_current_xact_id()`.
  - index `rdf_graphs(card_id)`.
  - SCIM columns on `principals`: `user_name UNIQUE`, `email`, `scim_version`, `provisioned_by`.
  - permissions:
    - `scim.provision`, held only by a SERVICE role with no content rights;
    - `holdshelf.review` and `holdshelf.release`, both on the curator role. They are not `hold.*`, which means legal holds.
- **`reader_edition()`:** a reader sees an Edition only when it has a `PUBLISHED` or `RELEASED` event at or before `known_at`, and no open `QUARANTINED` or `SHREDDED` event. A held @3 therefore leaves readers on @2.
  - This changes behaviour. Existing tests that read right after an upload must wait for the Dock.
  - Leakage suite v1, as-of replay and all 172 tests must stay green.
- **SPI** (`suci-graph-spi`):
  - `GraphScope.Rule`, a sealed type with two forms:
    - `Graphs(Set<Iri>)`;
    - `Subtrees(List<CallNumber> allowed, List<CallNumber> denied, Instant validAt, Instant knownAt)`.
  - The PostgreSQL provider applies `Subtrees` inside the query. For other providers Sūci expands it into a set of graphs, capped by `maxScopeGraphs`.
  - `TransactionalGraphWriter extends GraphWriter { GraphPosition apply(Connection c, List<GraphChange> changes); }`.
  - A null or empty scope is refused with `UNSCOPED`.
- `jena-shacl` is added, at the same version as `jena-arq`.

## 1. Dock order
`commit → resolve → extract → validate → graph → publish`
- **resolve:** takes the effective bindings as of the card's `committed_at` (never "now") and stores `[{ontologyIri, versionIri, from}]` in the step's detail.
- **validate:**
  - **Data graph.** Built by `EditionGraphBuilder` from the Tier 1 extraction rows:
    - The subject is the Edition IRI.
    - The front-matter `type:` is the class with that local name in a bound ontology.
    - Each other non-system key becomes `ns+key` where a bound ontology declares it, else `urn:suci:fm:<key>`, so closed shapes reject it.
    - Datatypes come from `rdfs:range`; enum text maps to the `sh:in` IRIs (`suci:Sector.BANK`).
    - No blank nodes; quads sorted canonically; `graphSha256` recorded.
  - **Checking.** `ShaclGate` validates each bound ontology separately: the data triples in its namespace plus `rdf:type`, together with that ontology's `rdfs:subClassOf` closure. The Edition conforms only if it conforms to every bound ontology.
    - Bindings exist, but the class is in none of them: `UNKNOWN_CLASS`.
    - No bindings: pass, with `{ontologies:[]}`.
    - SHACL Core only. Publishing an ontology is now refused when its shapes use `sh:sparql` or `sh:js`.
    - Compiled shapes are cached per `version_iri`.
    - The report is canonical: sorted by focus node, path, component and value. Its SHA-256 is recorded.
  - **Failure.** `PgDock.hold` closes the work item without a step row, sets the acquisition to `HELD`, inserts into `hold_shelf`, and writes a `QUARANTINED` event. Nothing further is queued and no graph is written.
- **graph:** in its own transaction (never inside the lake group commit), it writes:
  - the `rdf_graphs` row (tier `EDITION`);
  - the terms, inserted in id order with `ON CONFLICT DO NOTHING`, then checked for collisions;
  - the quads, with `tx_from = committed_at`;
  - the PROV-O triples;
  - one `graph_outbox` row;
  - the step row.
- **PROV-O** (no wall-clock time):
  - On the Edition: `prov:Entity`, `suci:Edition`, `prov:wasRevisionOf` (the previous Edition), `prov:generatedAtTime` (`committed_at`), `prov:wasAttributedTo <urn:suci:principal:…>`, `prov:wasGeneratedBy` the activity, `suci:sha256`, `dct:conformsTo` each validated version IRI.
  - On the activity: `prov:used <urn:suci:content:sha256:…>` and `prov:wasAssociatedWith <urn:suci:software:tier1/…>`.
- **Shredding** an Edition drops its graph, erases its outbox bodies, and empties the report of its hold.

## 2. Hold Shelf API (`HoldShelfController`)

| Call | Who | Notes |
|---|---|---|
| `GET /api/v1/holdshelf?under=` | `holdshelf.review` at the node | Holds are scoped by node; a node the caller cannot see answers 404 |
| `GET /api/v1/holdshelf/{holdId}` | `holdshelf.review` at the node | Returns the report and the bindings used |
| `POST /api/v1/holdshelf/{holdId}/revalidate` | `holdshelf.review` at the node | Resolves against the bindings as they are now and validates again. A pass resolves `REVALIDATED` and queues `graph` |
| `POST /api/v1/holdshelf/{holdId}/release` with body `{reason}` | `holdshelf.release` at the node | The reason must be at least 10 characters. The releaser must not be the acquirer: if they are, the answer is 403 and the audit outcome DENIED. Resolves `RELEASED` and writes a `RELEASED` event |
| `POST /api/v1/holdshelf/{holdId}/withdraw` with body `{reason}` | `holdshelf.release` at the node | The Edition is never shown |

Audit outcomes are exactly `ALLOWED`, `DENIED` or `FAILED`. Each answer includes `you:{revalidate, release}`.

## 3. PostgreSQL graph provider: new module `suci-graph-pg` (ServiceLoader)
- **Parsing.** `suci-query/SparqlParser` turns Jena ARQ `Op` into `QueryPlan`.
- **Compiling.** `SqlCompiler` supports BGP, Join, LeftJoin, Filter (comparisons, `&&`, `||`, `!`, `bound`, `sameTerm`, `isIRI`, `str`, `lang`, `datatype`, `IN`), Union, Values, Extend, Project, Distinct, OrderBy, Slice and ASK.
  - Anything else is refused before it runs with `GraphException`, naming the operator.
  - Property paths are deferred.
- **Scope.** A `MATERIALIZED` scope CTE (`ltree <@` allowed, not denied; Edition graphs only through `reader_edition`) is applied to **every** quad alias, along with the bitemporal `tx_from`/`tx_to` at `knownAt`.
- **Execution.**
  - Constants are resolved by hash once; an unknown constant gives an empty answer.
  - Each hop uses an index lookup; terms are decoded only at the end.
  - `statement_timeout` comes from `QueryLimits`; `maxRows + 1` rows are read to detect `truncated`.
- **Writes.** `PgTransactionalWriter` implements `TransactionalGraphWriter`.
- **Outbox relay** (`suci-app/graph/GraphOutboxRelay`):
  - It holds the `graph-writer` lease and reads only `tx_id < pg_snapshot_xmin(pg_current_snapshot())`, in position order.
  - It applies with a fencing token and advances `graph_positions` only while that token is current.
  - In S8 it is tested against a stub provider only.
- **Bulk loader** (`suci-graph-pg/bulk`, `suci-admin graph load <file.nq>`):
  - streams with RIOT, hashing terms in parallel workers;
  - binary COPY into UNLOGGED staging tables;
  - remaps collisions;
  - rebuild mode (empty store): drop the indexes, then rebuild them per partition in parallel; `ANALYZE`.
  - incremental mode: staging table, then `INSERT … ON CONFLICT DO NOTHING`.
  - It reports quads/s. The target is at least 500k quads/s on this machine; the measured rate goes in `LIMITS.md`.

## 4. SCIM 2.0 at `/api/v1/scim/v2` (inside the token filter)
- **Authentication.** A SERVICE principal's access key carrying `scim.provision`. That key is refused on every non-SCIM endpoint, and `scim.provision` is refused everywhere else.
- **Endpoints.** `ServiceProviderConfig`, `ResourceTypes`, `Schemas`, `Users` and `Groups` (GET, POST, PUT, PATCH, DELETE).
  - Filters: `eq` on `userName`, `externalId`, `displayName` and `id`, combined with `and`; paging with `startIndex`/`count`.
  - PATCH: `replace` of `active`, `displayName`, `name` and `emails`; Groups `add`/`remove` `members`, including `members[value eq "x"]`.
  - Entra's habit of sending `active` as the string "False" is accepted.
  - The format is `application/scim+json` with SCIM errors. A duplicate POST is 409 `uniqueness`.
- **No rights from SCIM.** SCIM changes only membership (`source='SCIM'`). Rights come from role assignments on group principals, made through the existing four-eyes check. A membership change into a group that holds a PLATFORM role goes to `admin_changes` for approval.
- **Leaver** (`active=false` or DELETE), in one transaction (`PgScim.leave`):
  - deactivate the person;
  - end their sessions;
  - revoke their keys, so reactivation does not revive them;
  - close their memberships, direct roles and direct ACL lines bitemporally;
  - suspend the agents they sponsor;
  - bump the `acl` and `library-card-scope` epochs;
  - audit with source SCIM.
- **DELETE** is soft. Reactivation restores nothing.

## 5. Evidence for done
- **Gate:**
  - A `Policy` missing `owner` is held; readers stay on @N−1 through REST and MCP.
  - A curator sees the report. After the binding is fixed, revalidate publishes it.
  - Release by the acquirer is refused.
  - Two runs give the same `graphSha256` and the same report hash.
- **Provider:**
  - Conformance against Jena in memory: at least 100 cases.
  - A random scope property test: the answer equals the oracle run over only the in-scope graphs.
  - Hidden graphs never appear: sibling subtrees, denied subtrees, held, expired, and those beyond an earlier `knownAt`.
  - `UNSCOPED` is refused.
- **Outbox:** a late-committing lower position is not skipped; a stale fencing token is refused.
- **Loader:** the 10M-quad rate is recorded; an injected collision is handled.
- **SCIM:**
  - An Entra-style request trace is accepted.
  - A leaver is refused on their next request (token, key, session), while as-of answers before they left still show their access.
  - A SCIM group grants nothing until a role is assigned to it.
- **Leakage suite v2:** graph probes, held Editions, Hold Shelf reports, the SCIM key used on content endpoints, a leaver's session. 0 findings, and the control still detects a leak.

## Deferred
Property paths and EXISTS/MINUS/GROUP; RDF-star spans; mass revalidation when a binding changes; SCIM Bulk and ETag preconditions; the lake table `suci_edition_graphs`; a relay to a real external provider.

## Addendum: Hold Shelf response shapes (agreed between the console and the server)
- **List:** `GET /holdshelf?under=` answers `{holds:[{holdId, volume, volumeName, edition, reason, violations, heldAt, bindings:[{ontologyIri, versionIri, version}]}], you:{revalidate, release}}`.
- **One hold:** `GET /holdshelf/{id}` answers the same fields plus `report` (Turtle, or null once the Edition is shredded), `reportSha256`, `resolution`, `resolvedAt`, `resolvedBy`, `note` and `you`.
  - A resolved hold still answers 200, with both `you` flags false, because it is evidence.
- **Revalidate:** a pass answers `200 {resolution:"REVALIDATED"}`. A hold that still fails answers `200 {resolution:null, violations, reportSha256}`.
- **Release and withdraw:** both answer `200 {resolution:"RELEASED"|"WITHDRAWN"}`.
