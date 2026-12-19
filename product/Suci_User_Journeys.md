<!-- Copyright (c) 2026 Ashutosh Sinha. All rights reserved. Proprietary: see LICENSE. -->

# How people use Sūci: user journeys, with the AI

**Every answer has a Call Number.**

This document follows the people who use Sūci at a bank through a normal week. The bank, its people and its documents are illustrative.
Every feature named is in the [Product Document](Suci_Product_Document.md), and the [Feature List](Suci_Feature_List.md) gives its release.

| Person | Role in Sūci | What they mostly do |
|---|---|---|
| **Priya**, credit risk analyst | Reader | Asks questions, reads policies, compares versions |
| **Marc**, policy owner, Market Risk | Curator (includes Writer and Reader) | Publishes new policy versions, handles the effect of changes |
| **Aisha**, knowledge curator | Curator | Keeps content clean: Hold Shelf, ontology, Shelves |
| **Daniel**, compliance officer | Compliance Officer | Obligations, attestations, legal holds, the Exam Room |
| **An agent** in Copilot, Claude or watsonx | Agent | Works for a person through MCP, within that person's access |
| **Elena**, Library administrator | Admin at `o=Bank` | People, roles, access, approvals |
| **An examiner** from the ECB, OSFI or the Fed | Examiner, time-boxed | Reviews evidence in the Exam Room |

---

## 1. Priya asks a question (Reading Room, Reference Librarian)

Priya opens the **Reading Room** and picks the Shelf *Counterparty Credit*. A Shelf is a curated collection: it holds only what she may read.

> **Priya:** What is our current limit for unsecured exposure to a single non-bank financial counterparty, and who can approve an excess?
>
> **Reference Librarian:** The limit is **EUR 50 million** per counterparty group for unsecured exposure to non-bank financial institutions
> **[1]**. An excess of up to 10% can be approved by the Head of Counterparty Credit Risk. Above that, it needs the Credit Committee **[2]**.
>
> [1] *Counterparty Credit Policy* `cn=Counterparty Credit Policy,ou=Credit Risk,ou=Risk,o=Bank` **@7**, §4.2, table 3
> [2] same Edition, §6.1
>
> *Answer Receipt* `rcpt-2027-03-14-8F2C…` · as of 14 March 2027 09:12 · 2 sources · 2 of 2 claims grounded

What Sūci did:

- **Retrieved only what Priya may read.** Access was checked before ranking and at every graph hop.
- **Grounded each claim.** Each sentence is tied to an exact passage or table cell. A claim Sūci cannot ground is withheld, and the
  answer says so.
- **Signed an Answer Receipt.** It records the question, the date, Priya's scope, the evidence, the models and a signature, so the
  answer can be replayed years later.
- **Gave Call Numbers.** Clicking **[1]** opens the exact Edition (@7) at the table, not "the latest copy" of the document.

**Follow-up, with the Time Machine:**

> **Priya:** What was the limit on 1 October 2026, when we approved the Acme Re line?
>
> **Reference Librarian:** On 1 October 2026 the limit was **EUR 40 million** **[1]**. It was raised to EUR 50 million in Edition @7,
> effective 1 January 2027 **[2]**.
>
> [1] *Counterparty Credit Policy* **@6**, §4.2 · [2] **@7**, §4.2 and change note

The answer used the documents, the facts *and Priya's access* as they were on that date.

**When sources disagree (Contradiction Radar):**

> **Reference Librarian:** Two sources disagree. The *Counterparty Credit Policy* @7 says EUR 50 million **[1]**; the *Treasury Limits
> Handbook* @3 still says EUR 40 million **[2]**. The policy is the governing document (it is bound to the `Policy` class in the
> ontology), so the answer uses it. The disagreement has been sent to the handbook's owner.

**Comparing versions:** Priya opens **Diff** on @6 and @7. She sees the text changes, the changed facts (the limit 40 → 50, its currency,
its effective date) and the changed graph links (a new approver role).

---

## 2. Marc publishes a new policy version (Receiving Dock, Impact Ripple)

Marc uploads the new *Market Risk Limits Policy* (Word or PDF) to its Call Number. The **Receiving Dock** shows live progress:

1. **Stored as a new Edition (@5).** Hashed, signed and written to the lake. @4 is untouched.
2. **Extraction**, in tiers:
   - rules first: tables, limits, LEIs, control ids;
   - pinned ML models next;
   - an optional budgeted LLM step last, constrained to the ontology.
3. **Checked against the ontology (SHACL).** A limit without a currency, for example, is not accepted. The Edition waits on the Hold Shelf.
4. **Published.** Its graph, facts and vectors are indexed.

Then **Impact Ripple** runs:

> **Sūci:** Edition @5 changes 3 facts: the VaR limit for Rates (EUR 12m → 10m), the stress-loss trigger, and the escalation owner.
> Affected:
> - 4 procedures that quote the old VaR limit (owner tasks created);
> - 2 controls in the obligations graph (`CTL-MR-014`, `CTL-MR-022`);
> - **17 earlier answers** that relied on @4 (*Stale-Answer Recall*: their askers will be told).

The next morning Priya finds a notice: *"An answer you received on 3 March relied on a policy that has changed. See the updated answer."*

---

## 3. Aisha keeps the library clean (Hold Shelf, ontology co-pilot)

Aisha starts her day at the **Hold Shelf**, where content that failed validation waits.

> **Ontology co-pilot:** 23 of this week's 31 rejected Editions fail for the same reason: they state limits per *desk*, but the ontology
> allows limits only per *legal entity* or *portfolio*. Proposal: add `Desk` as a limit scope (LinkML change attached).
> Impact preview: 2 Shelves and 5 SHACL shapes change; no published Edition becomes invalid.

Aisha reviews the change, sends it for approval and, once approved, publishes the ontology as a new Edition. The 23 held Editions are
re-validated and released. She also builds a dynamic Shelf, *All limits on Tier-1 counterparties*: a rule over the graph that stays
current as content changes.

---

## 4. Daniel prepares for an examination (Regulation-as-Code, Exam Room)

Daniel opens **Obligations**: the bank's regulations as a graph, from obligation to policy to control to evidence, with coverage by
regulation. OSFI E-23, which takes effect on 1 May 2027, shows two obligations without evidence.

> **Daniel:** Which of our models are in scope for E-23 and don't have a validation report dated within the last twelve months?
>
> **Reference Librarian:** 3 models: `PD-SME-v4`, `LGD-CRE-v2` and `EAD-Cards-v1` **[1–3]**. Each has a model card. Their latest
> validation reports are dated 2025-11, 2025-09 and none.

He starts an **attestation campaign** ("all model owners confirm their inventory entries by 30 April") and places a **legal hold** for an
unrelated matter. The hold overrides retention and erasure for the custodians named.

When the examiner arrives, Daniel opens an **Exam Room**: read-only, limited to the agreed scope and dates, fully logged. The examiner can:

- browse the evidence, and ask the Reference Librarian, inside that scope only;
- replay any Answer Receipt the bank has issued in scope;
- export a signed **evidence package**, with C2PA credentials and qualified time-stamps.

---

## 5. An agent works for Priya (MCP)

Priya works in Copilot or Claude, which connects to Sūci's **MCP server**. The agent acts **on behalf of** Priya with the
*intersection* of its own Library Card and hers: never more than she may see.

> **Priya (in Claude):** Draft a note to the credit committee comparing our NBFI limits with last year's, with sources.
>
> **Agent** → `search_catalog`, `compare_editions`, `ask_reading_room` (Sūci MCP tools)
>
> **Agent:** Here is the draft… Every figure cites a Call Number and Edition. Sūci's Answer Receipts are attached.

What the agent cannot do:

- **Read beyond Priya's scope.** Its scope is the intersection of its own and hers.
- **Obey instructions hidden in documents.** Untrusted text is tainted and never treated as an instruction.
- **Write without a capability token.** Governed write tools (e.g. proposing a Shelf) need one, plus human approval where policy says so.

Each call is in the audit log under the agent's own name, with Priya named as the person it acted for.

---

## 6. Elena runs access (RBAC, admin UI)

Elena's screens are **People**, **Roles**, **Access Explorer** and **Approvals**.

- **A joiner:** SCIM creates the user from the bank's identity provider. Their group gives them the role *Reader* at
  `ou=Credit Risk,ou=Risk,o=Bank`.
- **A mover:** a new group adds *Writer* at `ou=Market Risk`, and the old role ends that day. History is kept, so the Time Machine
  still answers *what could they see in March?*
- **A leaver:** access is revoked at once.
- **Access Explorer:**

  > *Who can read* `cn=Board Minutes 2027-02,ou=Board,o=Bank` *?* → 14 people. For each, it shows **why**: the role, the
  > assignment, the ACL path, any wall.
- **Maker-checker:** Elena grants *Admin* of Treasury to its new head directly. When she needs a role for herself, the request waits
  in **Approvals** until a second person holding `change.approve` approves it. The database refuses an approval by the proposer or
  by the person receiving the role.
- **Need-to-know:** Elena manages the Board Wing from the **Directory** view (nodes, editions, windows, protection) but cannot read
  the board minutes. Administration does not grant content access. If she needs it, she asks for Reader, and a second person approves.
- **System Administrator:** the platform team's system administrators can read everything. Every such read is flagged, and Omar
  (compliance) reviews the list of privileged reads each month.

---

## 7. What every user sees, everywhere

| Promise | How the user sees it |
|---|---|
| Only what you may see | Results, counts and graph views never include restricted items. Inference control stops counts revealing them. |
| Exact sources | Every claim has a Call Number and an Edition (@N). Clicking it opens the exact passage. |
| Proof | Every AI answer has an Answer Receipt that can be verified and replayed. |
| As of any date | A Time Machine control on every screen and in every question ("as of…"). |
| Change is visible | Notices when an answer you received has gone stale; Diff between any two Editions. |
| No silent AI | AI-generated content is labelled (EU AI Act Art. 50) and carries Content Credentials when exported. |
