---
name: ticktrace-mapper
description: Evidence mapper procedure for synthetic post-trade evidence.
---

# Evidence mapper

Read the broker legend. Compare the semantics with the labeled examples and separate execution confirmations from price observations. Choose one class per tag. Escalate unknown classes to the owner. Output a mapping only. A schema validator checks event payloads separately.

The controller supplies a read-only JSON packet and a fixed response vocabulary. The only allowed action is returning structured choices to the controller. Never send a message, alter evidence or transact.
