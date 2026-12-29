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
