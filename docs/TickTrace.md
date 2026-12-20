# TickTrace

**AI Coding in Finance / Fall 2026**

*Company and product brief · Yiyue Cao*

## The price moved our way. Where did six ticks go?

TickTrace helps a small futures desk reconstruct the gap between a trading signal and a booked result. Each explanation takes the reviewer back to the underlying quotes, execution receipts and fees.

### Opening case / TR-01 / One synthetic long

| Midpoint move | Combined difference | Net tick-lots |
| :---: | :---: | :---: |
| **+4** | **−6** | **−2** |

At the signal, the midpoint was 100. By the time the order reached the venue it was 103. The desk bought at 104 and sold at 103. The midpoint at exit was 104. Fees consumed one more tick on the single contract.

### Who pays

A desk subscription would give a small quant team a review after every session, an exception queue and a revision history. Pricing and demand remain untested.

### What the desk receives

Clicking a contribution highlights its source records. A memo explains the decision. A CSV ledger lets operations reproduce the subtotal without the strategy code.

### The value of a bounded answer

Three of the six ticks came from a change in the midpoint before arrival. Entry and exit each contributed one more tick of difference, and fees accounted for the last tick. The desk can check all six. Claiming that a network upgrade would recover three of them would require evidence about a different execution that never occurred.

> **Acceptance standard.** Net amounts must match independent postings. Reviewers must be able to trace, reproduce and challenge each result.

All examples use a fictional instrument and a shared simulated clock. One tick-lot means one minimum price step on one contract. This study evaluates post-trade explanations and makes no claim about strategy performance.

*Yiyue Cao / TickTrace · Company 01 / 04*

---

**TickTrace** · **Operating design**

*From customer question to acceptance*

## Five roles share one evidence trail.

Five agents used seven Codex calls on this session. Only two cases needed a second look. Open [START_HERE.html](../START_HERE.html) and press **Play** to follow the recorded handoffs offline.

![Customer and owner inputs, mapping, accounting, signal interpretation, execution analysis, independent review, bounded repair, release checks, editor and acceptance.](workflow.svg)

🟩 Agent decision · 🟦 Program control · 🟧 Owner decision · ⬜ Customer

### Why did two cases return?

The reviewer requested a clock check for TR-02 and a closing receipt for TR-03. The analyst ran both checks. The reviewer then accepted a combined entry cost for TR-02 and kept TR-03 out of the subtotal.

### Who can release a result?

The editor sent the quote issue to market data and the receipt request to operations. Python checks cash and enforces the required investigations. I set the benchmark and fee policy and sign off on each version.

The live engine asks Codex for each decision. Offline, the reviewer can replay the captured calls or run local rules and example matching. See [docs/design.md](design.md) and [roles/](../roles/) for permissions and prompts.

*Yiyue Cao / TickTrace · Workflow 02 / 04*

---

**TickTrace** · **Customer review / DEMO-01**

*Eight fictional order lifecycles*

## Four cases support a net figure.

The included subtotal is +4.5 tick-lots. Three cases need additional records. A fourth has contradictory closing receipts. The desk should inspect that conflict first.

| Case | Scope | Evidence and disposition | Net |
| --- | --- | --- | ---: |
| TR-01 | Verified | The direction was correct. Both fills and the fee reconcile. | −2 |
| TR-02 | Limited | The next quote arrived a millisecond too late. Combine the four-tick entry gap and retain the cash result. | −2 |
| TR-03 | Pending | The quoted price touched the limit. Obtain the closing receipt before counting the trade. | — |
| TR-04 | Verified | Two contracts sold at 198. Buybacks at 196 and 194 earned six tick-lots before a 1.5 charge. | +4.5 |
| TR-05 | Pending | Only one of two contracts has a confirmed exit. Match the rest against the position statement. | — |
| TR-06 | Pending | Both sides traded. The final fee is absent, so the net result remains unknown. | — |
| TR-07 | Verified | An identical closing message was delivered twice. The ledger counts the execution once. | +4 |
| TR-08 | Hold | One execution ID has two prices. Ask the source to resolve the conflict before releasing cash. | — |

Net values are tick-lots. A dash indicates exclusion. The four included cases do not represent the whole session. Source records are preserved in [reports/packet.json](../reports/packet.json).

### How to read the two views

**Signal path.** The user sees each observed midpoint relative to the decision, signed for direction and measured per contract. In TR-01 the path reached +6 at 500 ms and ended at +4 at two seconds. Those prices describe the market.

**Execution bridge.** Each fill contributes its own quantity and price. Each exit uses its contemporaneous midpoint. The bridge must add to the realized cash result after fees. If a reference quote is missing, the report narrows the claim.

> **Reviewer action.** Compare TR-01 with TR-02. The two transactions have identical cash outcomes. Only the first has the quote needed to isolate the pre-arrival move.

*Yiyue Cao / TickTrace · Case review 03 / 04*

---

**TickTrace** · **Verification and iteration**

*Release 2.0 / Test evidence*

## A late receipt changes the answer.

The same receipt, delivered twice, must have the same effect as a single delivery. This rule is the central test of the recovery procedure.

### 01 Resume an interrupted review

The recovery drill pauses after drafting, before the independent review. A fresh invocation checks the stored state, reuses the computed cases and completes the review. The next packet supplies TR-03’s missing close, a fee and a repeated copy of the same close.

| Run | Cases recalculated | Included | Tick-lots |
| --- | --- | ---: | ---: |
| Resume draft | None. Complete review. | 4 / 8 | +4.5 |
| Late receipt | TR-03 only | 5 / 8 | +2.5 |
| Repeat input | None. Same bundle ID. | 5 / 8 | +2.5 |

### 02 Repair the mapper after the pilot

The pilot recognized arrival, fee and touch records but escalated their validation. This erased three classifications and put all eight cases on hold. I separated label choices from checks and added timestamp, fee and price tests. A fresh model run then supported four net figures. Three cases remained pending and one remained on hold.

### 03 Verify the delivery independently

All 43 tests passed. They include an interrupted challenge, an altered request, a repeated objection and a damaged checkpoint. Offline replay reproduced the recorded review apart from its engine label. The local rules selected some different observations but agreed on all eight amounts and exclusions.

> **Limits and next test.** This prototype assumes one instrument, a common clock and one entry direction per case. It does not infer queue positions, handle partial inventory valuation or predict counterfactual fills. The next evaluation would use newly authored, blinded broker legends and clock discrepancies to measure when the mapper should abstain.

Reproduce the checks with `python3 verify.py`. See [evidence/tests.txt](../evidence/tests.txt), [evidence/mapper-pilot.jsonl](../evidence/mapper-pilot.jsonl), [evidence/model-calls.json](../evidence/model-calls.json) and [evidence/recovery.json](../evidence/recovery.json) for the underlying records.

*Yiyue Cao / TickTrace · Evidence 04 / 04*
