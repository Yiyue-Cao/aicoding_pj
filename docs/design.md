# Team design and control policy

![Five roles and the owner approval loop](workflow.svg)

## Who owns the decision

The customer sends a session question, a legend and isolated order lifecycles. I own the comparison price, venue clock, fee definition and permitted interpretations. I approve revised field meanings, decide how to handle unresolved exceptions and release the exact version I have inspected. An analyst cannot approve their own narrative. The client can accept the reviewed cases while asking for missing evidence on excluded orders.

The pipeline handles a batch at a time. Separate model contexts keep the reviewer independent of the analyst's conversation. The reviewer sees the proposed answer and primary evidence. A disagreement returns a narrowly constrained repair, with a hard limit of two. A persistent veto removes the amount from the deliverable. The editor cannot reverse that exclusion.

## Role contracts

Every role directory contains a live prompt and an English SKILL.md. The controller reads both for the Codex backend. The offline backend runs the bounded decision procedures in Python. No model receives direct write permissions, access to a broker, or authority to send a report.

| Role | Input and knowledge | Tools and skill | Decision and handoff | Permission boundary |
|---|---|---|---|---|
| Evidence mapper | Broker descriptions, payload field names and [examples](../roles/mapper/examples.json) | [Map events](../roles/mapper/SKILL.md) and request a size, book, time, identity, price or fee check | Send the tag dictionary and check results to accounting. Refer ambiguous tags to the owner. | Sees field names and descriptions. Cannot change events or infer missing fills. |
| Signal analyst | Customer question, exact signed samples and eligible observations | [Interpret the path](../roles/signal/SKILL.md) using time coverage, range or peak retreat | Select a supported observation and pass its evidence to execution analysis. | Cannot move a timestamp or fill a price gap. |
| Execution analyst | Question, ledger, signal handoff, [examples](../roles/analyst/examples.json) and any review request | [Diagnose](../roles/analyst/SKILL.md) price differences, inventory, fees or identity. Recheck a clock or receipt on request. | Send a diagnostic result and cited records for review. Reopen only challenged cases. | Cannot change cash or approve the analysis. |
| Independent reviewer | Original events, mappings, ledger and proposed analysis | [Review](../roles/critic/SKILL.md) against independent rational cash postings and completed checks | Accept the stated scope, request a specific new check or block the case. | Can veto. Cannot waive a mandatory investigation or raise the two-repair limit. |
| Report editor | Reviewed status, issue, final analyst and reviewer messages | [Route follow-ups](../roles/editor/SKILL.md) using the [permitted actions](../ticktrace/review.py) | Assign an action and recipient to each ticket. Pass the queue and report to the owner. | Cannot bypass risk priority, reinstate a withheld amount or authorize release. |

## What happened in the recorded run

The roles work in batches. The [seven calls](../evidence/model-calls.json) proceeded from mapping to signal, analysis and review. Only TR-02 and TR-03 went back to the analyst. A second review cleared the restricted answers and the editor routed all eight cases.

| Case | Review request | New evidence from the tool | Scope after review |
|---|---|---|---|
| TR-02 | Find the nearest book to venue arrival. | The receipt is at 80 ms. The nearest quote is at 81 ms. | Keep net at −2. Combine the two entry components and request the missing book. |
| TR-03 | Check whether a price touch has a matching close. | The tape contains a touch, one open lot and no final fee. | Leave net blank. Request the execution receipt and fee. |

The reviewer selected these two checks. Desk policy requires both when the corresponding evidence gaps remain. The controller records whether a request came from the reviewer, a mandatory rule or an accounting check. A reviewer may request additional checks. A case can return at most twice. With the late receipt and fee, TR-03 finishes in five turns and enters the subtotal. **Accept** approves the accuracy of the stated scope. It can leave the trade unresolved.

## Execution contract

- **Codex** runs one ephemeral, read-only context per turn in an empty temporary directory. The model returns a decision, an allowed tool and a short handoff for each item. Python runs the tools. Handoffs are internal working notes. Numeric report fields come from checked records. Network or schema failures stop the run. An option outside an item's permitted set triggers a recorded fallback. The mapper marks it unknown, the reviewer blocks it and the other roles use their local choice.
- **Local** uses inverse-document-frequency weighted cosine similarity to match descriptions and questions against examples. The scores and margins measure retrieval similarity. They have no probabilistic interpretation. Policies select eligible tools, evidence and follow-up actions. No language model is loaded or contacted.
- **Replay** reuses the saved decisions. It checks the original packet and each ordered request against a digest covering the role, prompts, skill, tasks and tool catalog. An unmatched request stops replay. The controller executes all calculations and gates again. A new input requires local or live mode.
- **Shared controls** enforce cash reconciliation using exact fractions, risk priority, checkpoint validation and versioned owner acknowledgement. The report cannot trigger a trade, contact a desk or release itself.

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
