<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

# Sūci: entity extraction with GLiNER (Tier 2)

**Design note** · Sprint 9 (F-EXT-02) · contract: [S9_Contract.md §4](../design/S9_Contract.md) · status: **building; model `urchade/gliner_medium-v2.1` (Apache-2.0) approved by the owner on 2026-12-19**

## 1. Summary

GLiNER is a small, openly published AI model that finds named things in text: organisations, people, regulators, regulations, products, amounts. You give it the **kinds of thing to look for when you call it**, so it needs no retraining when a bank wants a new kind of entity.

In Sūci, GLiNER is **Tier 2** of extraction. It sits between Tier 1, the fast rules, and Tier 3, the large language model. It runs inside the bank, on ordinary CPUs, and gives **the same answer every time** for the same document. A large language model cannot promise either.

| Question | Answer |
|---|---|
| What does it do? | Finds spans of text and labels them (`counterparty`, `regulator`, …), each with a confidence score and its exact position |
| Where does it run? | A Python worker (`suci-ml`) beside the server, called over gRPC; CPU only, no GPU, no internet |
| Is it on by default? | **No.** It is switched on per part of the Library (a Library, Wing or Stack), because it is about a thousand times slower than Tier 1 |
| Does data leave the bank? | **No.** The model file is installed with Sūci; nothing is downloaded or sent out at run time |
| Is the result repeatable? | **Yes, bit for bit,** for the same model file, worker image and settings, as R2's gate requires |
| Where do the results go? | Extraction rows on the Edition, plus a *mentions* slice of the knowledge graph (Tier B). The Edition's own graph (Tier A) is never changed |

## 2. An example

Labels asked for: `counterparty`, `regulator`, `regulation`, `amount`.

> Exposure to Banco Example SA is capped at €25 million under the CRR large-exposure rules, as agreed with the ECB.

| Text | Label | Score | Position (code points) |
|---|---|---|---|
| Banco Example SA | counterparty | 0.9412 | 12–28 |
| €25 million | amount | 0.9107 | 43–54 |
| CRR | regulation | 0.8833 | 65–68 |
| ECB | regulator | 0.9304 | 107–110 |

Tier 1 would already find the amount, because it has a fixed pattern. Only Tier 2 finds *Banco Example SA* as a counterparty and *ECB* as a regulator: names follow no pattern that rules can rely on.

## 3. Why three tiers

| Tier | Method | Finds | Speed and cost | Repeatable |
|---|---|---|---|---|
| 1 | Rules: front matter, tables, regular expressions, identifiers with check digits (LEI, IBAN, ISIN) | Anything with a fixed shape | About 34,000 pages/s on 24 cores; free | Yes |
| **2** | **GLiNER** | Names without a fixed shape | A few documents per second (to be measured, then recorded in `LIMITS.md`); CPU only | **Yes** (§5) |
| 3 | Large language model, with budgets (Sprint 10) | Relationships and meaning ("this clause obliges X to do Y") | Slow; costs per call | No, so answers record the model and prompt |

Each tier is used only where the one before cannot do the job. Most of a bank's corpus is served by Tier 1. Tier 2 covers the names. Tier 3 is kept for the questions that need understanding.

## 4. How it works in Sūci

1. **Dock step `extract2`** runs after Tier 1 and before the SHACL gate, only where Tier 2 is switched on. Where it is off, the step records `tier 2 is off` and moves on.
2. **Java cuts the text into windows** of at most 384 tokens, at paragraph boundaries. Cutting is deterministic and versioned, so the same document always gives the same windows.
3. **The worker** runs the model on each window, with the labels from `suci.yaml` (`extract.tier2.labels`), and returns spans with scores and **Unicode code-point offsets**. Java converts those offsets to its own string positions.
4. **Results are stored** as extraction rows (`tier 2`, kind `ENTITY`), each with the label, the text, the score and the span. A hash of all the results is kept with the step.
5. **The graph step** writes each mention into the Edition's mentions slice, `urn:kg:mentions/<card>`:
   `<edition#mN> a suci:Mention; suci:label …; suci:text …; suci:span …; suci:score …; prov:wasGeneratedBy <urn:suci:software:tier2/<fingerprint>>`.
   Mentions are **not** typed with the bank's ontology classes. A probabilistic guess must never set off an ontology's rules and hold a document on the Hold Shelf. A built-in shape, `suci:MentionShape`, checks the mentions themselves.
6. **Readers see mentions only where they can read the Edition.** A slice belongs to its Edition, so holds, supersession, shredding and as-of answers apply to the mentions with no extra code.
7. **If the worker is down,** the step retries with backoff. Where Tier 2 is switched on, an Edition is not published without its Tier 2 results, because otherwise an Edition's facts would depend on whether a worker happened to be up.

## 5. Same answer every time

Regulators expect an extraction re-run to give the same result. Sūci pins everything that could change it:

- **The model file.** Its SHA-256 is recorded in `models.lock`. The worker refuses to start if the file differs, and the server refuses a worker that reports a different model.
- **The arithmetic.** CPU only, 32-bit floats, fixed thread counts, sequential execution, deterministic compute, a fixed optimisation level. Each worker handles one passage at a time; parallelism comes from separate processes.
- **The rounding.** Scores are rounded to four decimal places before the threshold is applied. Ties are broken by start, end, then label.
- **The fingerprint.** Model, tokenizer, ONNX Runtime version, labels, threshold and the chunker version are hashed into a `tier2_fingerprint`. The fingerprint is stored with every result and named in the graph's provenance.

The honest claim is: **identical results under the same fingerprint and worker image.** Identity across different CPU families is tested, not assumed, and the result is recorded.

## 6. Licence and supply chain

- **Licence.** Some GLiNER versions were trained on data under a *non-commercial* licence, and those cannot ship in a proprietary product. Our understanding is that the **v2.1 models (small, medium, large)** are published under **Apache-2.0**, which allows commercial use. The builder verifies this on the model's own page and records the licence in `models.lock`. **Chosen and approved by the owner (2026-12-19): `urchade/gliner_medium-v2.1`, revision `40ec4193…`, Apache-2.0.**
- **Format.** The model ships as **ONNX only.** No pickled Python objects are loaded at run time, and the PyTorch-based GLiNER package is used once, offline, for the export.
- **No downloads.** The model is part of the installation (`HF_HUB_OFFLINE`), and the worker needs no internet access.
- **Pinned dependencies.** `onnxruntime`, `tokenizers`, `numpy` and `grpcio`, locked with hashes in `uv.lock`.
- **Model card.** A short card per model: source, licence, hash, intended use and known limits (supporting OSFI E-23 and SR 11-7 model-risk files).

## 7. What it costs

The cost is CPU time on the bank's own machines. The worker runs as several single-threaded processes, sized to the cores you give it. The rate on this project's 24-core development machine will be measured in Sprint 9 and recorded in `LIMITS.md`. The estimate before measuring is single-digit documents per second. That is why Tier 2 is switched on per part of the Library, and not everywhere at once.

## 8. Not in Sprint 9

- Running GLiNER inside the Java server (ONNX Runtime for Java). The gRPC contract leaves the door open.
- Re-running Tier 2 over Editions published before it was switched on (backfill).
- Taking labels from ontology annotations; Sprint 9 uses the `suci.yaml` list.
- Resolving mentions to one real-world entity across documents ("Banco Example SA" = "Banco Example S.A."). That is entity resolution, planned for Sprint 10 or later.
