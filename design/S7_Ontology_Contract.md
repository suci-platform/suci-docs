# Sprint 7 contract: ontology Editions and their bindings to nodes

Shared by three builders working at once. Change it only through the lead.

## The bundle (suci-packs builds it)

`tools/compile_ontology.py` turns a LinkML schema into `bundle.json`:

`{format:"suci-ontology-bundle/1", ontologyIri, versionIri, version, title, linkml, owl, shacl, sha256:{linkml,owl,shacl}, compiler:{tool,linkml}}`

- `owl` and `shacl` are Turtle.
- The OWL declares `<ontologyIri> a owl:Ontology ; owl:versionIRI <versionIri>`.
- `versionIri` = `<ontologyIri>/<version>`.
- The output is byte-identical on every run.

## Server API (suci-server)

Every call needs a signed-in user. Errors use the existing error envelope.

| Call | What | Who |
|---|---|---|
| `POST /api/v1/ontologies` with a bundle as the body | Publishes an **ontology Edition**. The server checks `format`, the SHA-256 of each text, that `ontologyIri`/`versionIri` match the OWL, that the OWL and SHACL parse as Turtle, and that the bundle is at most 8 MiB. It stores the Edition immutably and signs its manifest with the Edition keys (ML-DSA-65 + Ed25519), as content Editions are. Re-sending the same bytes returns **200** with the same Edition. The same `versionIri` with different content is **409**. Success is **201** | `ontology.publish` on any node |
| `GET /api/v1/ontologies` | `{ontologies:[{ontologyIri, title, editions:[{versionIri, version, title, publishedAt, publishedBy, sha256}]}], you:{publish:bool}}`, newest first | any user |
| `GET /api/v1/ontologies/edition?versionIri=…` | The Edition's metadata (the same fields as in the list, plus `ontologyIri`), plus `owl`, `shacl` and `linkml` texts and `signature:{algorithms:[…], verified:true/false}` | any user |
| `GET /api/v1/stacks/ontologies?at=<Call Number>[&validAt=…&knownAt=…]` | `{callNumber, direct:[B], inherited:[B + from], effective:[B + from], you:{bind:bool}}`. B = `{ontologyIri, versionIri, validFrom, validTo, boundBy, boundAt}`. **Inheritance:** bindings add up down the tree. For one `ontologyIri`, the nearest binding (the node's own, else its closest ancestor's) wins, so a node can pin another version. `effective` is the result, and includes the node's own bindings (their `from` is the node itself). Direct bindings carry no `from`. Without the time parameters it answers now; with them it answers bitemporally, like roles | anyone who can see the node (same visibility as `/api/v1/stacks`) |
| `POST /api/v1/stacks/ontologies/preview` with body `{at, ontologyIri, versionIri?, action:"BIND"\|"UNBIND"}` | The **impact preview**, changing nothing: `{at, action, ontologyIri, versionIri, replaces:<versionIri or null>, nodesAffected, volumesAffected, editionsAffected, shadowedBelow:[Call Numbers whose own binding for this ontologyIri keeps theirs]}`. Counts cover the subtree whose effective binding would change | `ontology.publish` at that node |
| `PUT /api/v1/stacks/ontologies` with body `{at, ontologyIri, versionIri, validFrom?}` | Binds. It replaces this node's current binding for that `ontologyIri` by closing the old one (valid_to/tx_to), never by updating it. The version must be a published Edition (else 404). Answers with the new B | `ontology.publish` at that node |
| `DELETE /api/v1/stacks/ontologies?at=…&ontologyIri=…` | Unbinds by closing the binding. **204** | `ontology.publish` at that node |

These rules hold across the API:
- Every change is audited with outcome exactly `ALLOWED`, `DENIED` or `FAILED`.
- A node the caller cannot see answers **404**, never 403, so its existence does not leak.
- Bindings live in `ontology_bindings`, which already exists (bitemporal). Ontology Editions need a new table in the one schema file, with the schema version bumped.
- The `ontology` cache epoch is bumped on every change.

## Console (suci-ui)

`/ontologies` screen (sitemap entry already planned S7):
- the list of ontologies and Editions;
- **Publish**: upload `bundle.json`;
- an Edition's page, showing its Turtle and signature;
- **Bindings on a node:** pick a node through the Stacks browse, see its direct, inherited and effective bindings, then bind or unbind with the impact preview shown first and a confirm step.

The console stays thin and decides nothing: buttons appear only where the server said the caller may act.
