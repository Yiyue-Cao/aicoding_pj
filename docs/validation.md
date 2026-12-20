# Verification record

## Frozen examples

The source for the eight cases is [session.json](../examples/session.json). The financial assertions below are hand-checkable targets. All quantities and prices are illustrative. The [full ledger](../reports/ledger.csv) is exported from the reviewed model run.

| Case | Independent target | Observed scope |
|---|---|---|
| TR-01 | Sell 103 minus buy 104 minus 1. The four-tick reference move loses 3 before arrival, 1 at entry, 1 at exit and 1 to fees. | Verified, −2 |
| TR-02 | Same fills. The quote at 81 ms cannot stand in for the missing quote at 80 ms. | Limited, −2, combined entry gap −4 |
| TR-03 | Price touches the limit. No closing execution or final charge. | Pending, net absent |
| TR-04 | Two shorts at 198, closed at 196 and 194. Gross 6 less 1.5. | Verified, +4.5 |
| TR-05 | Two in, one out. The residual lot remains unmatched. | Pending, net absent |
| TR-06 | Confirmed executions with no final fee. | Pending, net absent |
| TR-07 | One repeated close ID. Count the 109 exit once against entry at 104 and a charge of 1. | Verified, +4 |
| TR-08 | The same close ID carries prices of 103 and 105. | Hold, net absent |

## What was actually tested

- **The offline suite** passes 43 checks in [tests.txt](../evidence/tests.txt). Tests include the eight outcomes, short and half-tick arithmetic, late evidence, state corruption, a revised statement, blocked sign-off and a deliberately repeated review objection. The last case uses a mock reviewer to exercise the retry limit. It is separate from the recorded model run.
- **The live role exercise** used the signed-in Codex CLI on the synthetic session. The [actual trace](../evidence/model-run.jsonl) contains seven batches across five roles. The reviewer returned TR-02 for a timestamp check and TR-03 for a receipt check. The [model responses](../evidence/model-calls.json) show that the reviewer chose both checks. Policy also requires them when the gaps remain. Only these two cases returned to analysis. The reviewer then accepted their limited and pending scopes. The independent cash check was still mandatory. Acceptance of TR-08 means the disputed result was correctly quarantined.
- **The offline comparison** in [local-run.jsonl](../evidence/local-run.jsonl) agrees with all eight statuses, amounts and components. TR-02 illustrates a qualitative difference. The model chose the final observed move and the local policy highlighted the decline from the observed peak. Both views cite valid records. Future inference may vary.
- **The replay check** recomputes all tools using the archived instructions and decisions. Changing the engine label back to Codex must give the exact recorded review object. Tests also cover a changed packet, a changed request signature, a second investigation initiated by a simulated reviewer and a model failure. The additional discretionary investigation is a test case.
- **The customer interface** was run offline in a Chromium browser at 1,360 and 375 pixels. The exercise selected all eight cases, tested all four status filters, checked horizontal overflow and confirmed that the arrival component highlights five supporting events. Playback, the three saved views, both evidence requests and the change from seven to five turns for TR-03 were checked offline. Both local and replay monitors completed seven team turns and opened their reports. The CSV subtotal was recomputed independently.

## Failures and changes

1. The first fixture writer ended each JSON file with a literal escape sequence. In-memory tests had missed it. The fix writes a real newline and adds a test that reads the distributed files.
2. An unfamiliar fee description, “Aggregate brokerage levy”, produced an unresolved label in the initial offline vocabulary. The revision adds one example in the mapper bank. On a frozen set of seven original descriptions, the alternate description and a negative control, agreement rose from 8/9 to 9/9. The alternate case moved from HOLD to VERIFIED at −2. All original net outcomes were unchanged. The comparison includes an example used to design the change. It measures a regression check only. Inspect the [baseline](../evidence/mapper-v1.json) and [comparison](../evidence/update.json).
3. A negative-input test changed a shared label dictionary and affected subsequent tests. The fixture generator now copies the dictionary for each packet. The entire suite was rerun after this fix.
4. In the [first model pilot](../evidence/mapper-pilot.jsonl) the mapper recognized the arrival, fee and touch labels, but chose escalation for each. That choice erased valid classifications and left all eight cases on HOLD. I separated classification from the choice of check, described the common timestamp fields and added checks for time, fee and touch price. The pilot file contains only the opening stages. On a fresh live run the reviewer accepted four cash results, three pending cases and one hold. This is a comparison on the same synthetic packet. It does not estimate accuracy on unfamiliar sources.

## Recovery and acceptance

[Recovery evidence](../evidence/recovery.json) records the state transitions. The interruption is a deliberate pause after the draft. A resumed invocation reuses saved work. The [replay test](../tests/test_playback.py) also pauses between the reviewer's objection and the second analysis. The first batch after resuming contains only TR-02 and TR-03. Supplying the late packet changes only TR-03. A duplicate F2 message is ignored. Its confirmed loss lowers the subtotal from +4.5 to +2.5 tick-lots. Repeating the late input produces the same content ID. A corruption test separately checks refusal to use a damaged checkpoint. These exercises do not simulate power loss during a disk write or concurrent writers.

The reviewer can inspect an exception without settling the trade. A real release would require the owner's review of all outstanding items, confirmation of the source mapping and sign-off on the specific bundle. No external client sign-off or trading performance is claimed.
