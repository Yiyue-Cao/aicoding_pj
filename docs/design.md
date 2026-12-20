# Team design and control policy

![Five roles and the owner approval loop](workflow.svg)

## Who owns the decision

The customer sends a session question, a legend and isolated order lifecycles. I own the comparison price, venue clock, fee definition and permitted interpretations. I approve revised field meanings, decide how to handle unresolved exceptions and release the exact version I have inspected. An analyst cannot approve their own narrative. The client can accept the reviewed cases while asking for missing evidence on excluded orders.

The pipeline handles a batch at a time. Separate model contexts keep the reviewer independent of the analyst's conversation. The reviewer sees the proposed answer and primary evidence. A disagreement returns a narrowly constrained repair, with a hard limit of two. A persistent veto removes the amount from the deliverable. The editor cannot reverse that exclusion.

## Role contracts

Every role directory contains a live prompt and an English SKILL.md. The controller reads both for the Codex backend. The offline backend runs the bounded decision procedures in Python. No model receives direct write permissions, access to a broker, or authority to send a report.

| Role | Input and knowledge | Tools and skill | Decision and handoff | Permission boundary |
|---|---|---|---|---|
| Evidence mapper | Broker descriptions, [mapping examples](../roles/mapper/examples.json) | [Event classification](../roles/mapper/SKILL.md), weighted retrieval or model choice | Map each tag or return unknown. Send the dictionary to validation. | See descriptions only. Cannot infer fill quantity or edit messages. |
| Signal analyst | Question, exact observations, eligible statements | [Path interpretation](../roles/signal/SKILL.md), signed midpoint sampler | Select arrival, observed fade, endpoint or insufficient coverage. Forward the observation. | Can select a supported statement only. Cannot change a timestamp or price. |
| Execution analyst | Question, status, signal, components and [request examples](../roles/analyst/examples.json) | [Question matching](../roles/analyst/SKILL.md), approved diagnostic vocabulary | Choose timing, fills, position, fees, integrity or general review. The renderer binds the numbers and references. | Cannot change amounts or sign off. |
| Independent reviewer | Original events, tag map, computed facts and proposed note | [Challenge procedure](../roles/critic/SKILL.md), rational cash postings and model veto | Accept the scope, request a restricted revision or withhold. Send findings to the controller. | May block. Cannot change the source, raise the retry cap or relax a failed gate. |
| Report editor | Reviewed status buckets, [allowed actions](../ticktrace/specialists.py) | [Triage](../roles/editor/SKILL.md), deterministic renderer | Choose the first action for the owner. A quarantine takes precedence. | Cannot reinstate amounts or authorize release. |

## Execution contract

- A signed-in Codex CLI executes one ephemeral read-only inference per active role per batch. Each inference runs in an empty temporary folder. Only synthetic JSON and the role instructions are supplied as task data. The program validates the response IDs, count and enumerated choices. A backend failure stops the run. No automatic switch to a different engine occurs.
- Local mode uses a nearest-example classifier with inverse-document-frequency weighted cosine for mapping and analyst intent. The scorer records similarity and the margin over the next class. These are diagnostics, not calibrated confidence levels. The signal and editor roles choose from gated facts by policy. The independent reviewer recomputes cash postings with exact fractions. In Codex mode the same code checks remain active.
- The controller owns ordered stage transitions, exact arithmetic, the repair cap, checksummed checkpoints, versioned outputs and approval receipts. A model selects a view of the evidence. Numeric claims are rendered from verified records. A failed narrative check yields a restricted factual redraft. The reviewer may veto that redraft again.
- The reviewer accepts a correctly withheld result. That accepts the handling of uncertainty and leaves the underlying trade unresolved. The application records local owner acknowledgement only. It never sends anything externally.

## Input contract

Use one UTF-8 JSON object per synthetic session. The packet contains a session string, instrument, tag descriptions and up to 50 distinct cases. Each case has a stable ID, title, question, the clock name `venue_ms` and up to 100 one-level event records. IDs are unique per case except for transport replays. Time is an integer in milliseconds. Prices are positive integer ticks. Quantities are positive integer lots. The fee is the total nonnegative charge in tick-lots, supplied as a decimal string with at most four decimal places. Each event has an id, tag and ms plus the payload below.

| Canonical meaning | Extra fields | Interpretation |
|---|---|---|
| intent | side, qty | One BUY or SELL instruction and authorized size |
| arrival | none | Optional venue receipt on the common clock |
| quote | bid, ask | Exact top of book with bid no greater than ask |
| entry, exit | px, qty | Confirmed executions in one direction followed by reductions |
| touch | price | Informational observation only |
| fee | cost | One final charge after the last exit |

A case covers a single entry direction with all entries preceding exits. Interleaved inventory, currency conversion, negative prices, rebates, independent clock domains and incomplete event identities require a different contract. Only assess data that meet this contract. A partial entry that is completely unwound can be closed for its filled quantity. A partial exit keeps the whole lifecycle pending. Unknown or structurally incompatible messages are quarantined. The demo does not infer missing fills, queue priority or matching-engine behavior.

## Accounting

Let s be +1 for a buy and −1 for a sell. Let Q be the matched quantity, E and X the sums of price times quantity across entries and exits, M0 and Ma the intent and arrival midpoints, and H the sum of each exit midpoint times its exit size. F is the round-trip charge.

| Measure | Signed tick-lots |
|---|---|
| Direct net | s(X − E) − F |
| Decision to exit midpoint | s(H − Q M0) |
| Move before arrival | s Q(M0 − Ma) |
| Entry deviation | s(Q Ma − E) |
| Exit deviation | s(X − H) |
| Fees | −F |

The last five rows must sum to direct net. Missing Ma collapses the two entry rows to s(Q M0 − E). Missing an intent or exit book permits only a cash result. Missing confirmations or a final fee prevents final net. Attribution uses the exact millisecond and never the next available quote. The signal panel displays s times each observed midpoint change from the decision through two seconds, in ticks per contract. Those observations can continue after an exit. The accounting bridge stops at quantity-weighted exit observations.

## Repetition, changes and recovery

Run one writer per output directory. The controller saves state after mapping, accounting, path selection, drafting, independent review and editing. Each state is written by temporary-file replacement. A checksum detects accidental edits. Resume verifies the program fingerprint, engine, session, instrument and label definitions. Unchanged case hashes retain completed work. A changed case is recomputed from its raw inputs, and previously seen cases cannot disappear. A changed program or legend requires a new output directory.

The CURRENT file reads IN_PROGRESS during processing. Only a completed bundle ID designates a current report. Older bundles stay in versions. A sign-off is bound to one bundle and its manifest. A changed input cannot inherit that sign-off. Keep the prior version if a proposed rule fails any frozen check. To roll back a vocabulary change, restore the reviewed mapper example file from the previous Git commit, rerun the tests in a new directory and review the resulting exceptions before adoption.
