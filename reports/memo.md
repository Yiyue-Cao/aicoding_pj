# TickTrace | Execution review

Synthetic customer delivery · DEMO-01 · SIM-FUT

## Decision for the desk

Recognize 4 of 8 lifecycles in the closed subtotal. The subtotal in tick-lots is **4.5**. Keep unresolved evidence out of the subtotal. The owner reviews exceptions before release.

Inspect the quarantined records with the desk owner before relying on this session. Cases TR-08.

The benchmark uses the midpoint when the decision was recorded and the midpoint at each exit, weighted by quantity and signed for direction. One tick-lot is one price tick on one contract. No currency conversion or forecast of avoidable costs is implied.

## TR-01 · The missing six ticks

VERIFIED · Closed result -2 tick-lots. Direction-adjusted midpoint change 4 tick-lots.

By order arrival the signed move was 3 ticks at 80 ms (Q2).

A move before arrival does not establish a saving from faster routing. Check synchronized gateway stamps.

Desk ticket · Track this pattern next session. Route to Execution research.

| Component | Tick-lots | Evidence |
|---|---:|---|
| Midpoint move | 4 | I1, Q1, Q3, F2 |
| Before arrival | -3 | I1, Q1, A1, Q2, F1 |
| Entry vs arrival | -1 | A1, Q2, F1 |
| Exit vs midpoint | -1 | Q3, F2 |
| Fees | -1 | C1 |

Review outcome · Independent postings agree

## TR-02 · Gap in the feed

LIMITED · Closed result -2 tick-lots. No matched arrival book. Keep the entry difference combined.

The last observed signed move was 4 ticks at 2000 ms (Q3).

A move before arrival does not establish a saving from faster routing. Check synchronized gateway stamps.

Additional check · Arrival 80 ms. Nearest book 81 ms (+1 ms). Reject this quote for arrival attribution.

Desk ticket · Request timestamp-matched quotes. Route to Market data team.

| Component | Tick-lots | Evidence |
|---|---:|---|
| Midpoint move | 4 | I1, Q1, Q3, F2 |
| Entry vs intent | -4 | I1, Q1, F1 |
| Exit vs midpoint | -1 | Q3, F2 |
| Fees | -1 | C1 |

Review outcome · Independent postings agree

## TR-03 · A touch without a receipt

PENDING · Unmatched quantity. Request closing fills and a position statement. Final net withheld.

The last observed signed move was 4 ticks at 2000 ms (Q3).

A touch cannot establish a fill or queue position. Match the execution ID to a receipt.

Additional check · 1 touch(es), 0 exit receipt(s), 0 final charge(s). Request a closing receipt. A touch cannot settle the order.

Desk ticket · Obtain missing trade and position records. Route to Reconciliation desk.


Review outcome · Correctly withheld

## TR-04 · Two exits on a short

VERIFIED · Closed result 4.5 tick-lots. Direction-adjusted midpoint change 12 tick-lots.

The last observed signed move was 7 ticks at 2000 ms (Q3).

Match the round-trip charge to the fee statement before releasing a net number.

Desk ticket · Retain the reconciliation for sign-off. Route to Desk owner.

| Component | Tick-lots | Evidence |
|---|---:|---|
| Midpoint move | 12 | I1, Q1, Q4, Q3, F3, F2 |
| Before arrival | -2 | I1, Q1, A1, Q2, F1 |
| Entry vs arrival | -2 | A1, Q2, F1 |
| Exit vs midpoint | -2 | Q4, Q3, F3, F2 |
| Fees | -1.5 | C1 |

Review outcome · Independent postings agree

## TR-05 · Half the position

PENDING · Unmatched quantity. Request closing fills and a position statement. Final net withheld.

The last observed signed move was 4 ticks at 2000 ms (Q3).

Compare unmatched quantity with a position statement. A mark is insufficient for a realized close.

Desk ticket · Obtain missing trade and position records. Route to Reconciliation desk.


Review outcome · Correctly withheld

## TR-06 · Fee file outstanding

PENDING · Missing fee statement. Request the total charge. Final net withheld.

The last observed signed move was 4 ticks at 2000 ms (Q3).

Match the round-trip charge to the fee statement before releasing a net number.

Desk ticket · Obtain the final fee file. Route to Reconciliation desk.


Review outcome · Correctly withheld

## TR-07 · Retransmitted closing fill

VERIFIED · Closed result 4 tick-lots. Direction-adjusted midpoint change 10 tick-lots. Ignored exact repeats of F2.

The last observed signed move was 10 ticks at 2000 ms (Q3).

Check execution IDs before aggregating. Keep one exact copy and quarantine conflicting copies.

Desk ticket · Retain the reconciliation for sign-off. Route to Desk owner.

| Component | Tick-lots | Evidence |
|---|---:|---|
| Midpoint move | 10 | I1, Q1, Q3, F2 |
| Before arrival | -3 | I1, Q1, A1, Q2, F1 |
| Entry vs arrival | -1 | A1, Q2, F1 |
| Exit vs midpoint | -1 | Q3, F2 |
| Fees | -1 | C1 |

Review outcome · Independent postings agree

## TR-08 · Conflicting confirmations

HOLD · Conflicting duplicate F2. Final net withheld.

The event set is quarantined. Withhold the price path.

Check execution IDs before aggregating. Keep one exact copy and quarantine conflicting copies.

Desk ticket · Resolve conflicting or quarantined source data. Route to Reconciliation desk.


Review outcome · Quarantined evidence

## Provenance

Engine `codex` · release `2.0`

Input fingerprint `b80ea9c5bfd8b1f152d0bfde2d736cc325dff7ae3801d16e88c7b82d7d6fe9bb`
