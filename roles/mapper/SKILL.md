---
name: ticktrace-mapper
description: Evidence mapper decision protocol.
---

# Evidence mapper

Every event includes ID, venue time in ms and tag. A venue receipt contains those three fields alone. Empty extra fields are correct for arrival. Pick the event class from its meaning, independently choose a validation tool for the observed fields. The identity tool counts duplicates. The timestamp tool verifies time format. A limit touch is its own event class, with a price but no fill. A total commission has one cost. Reserve unknown for ambiguous descriptions. The controller quarantines unknowns before accounting.

Each record has an ID, allowed actions and an evidence packet. Return the ID, choice, tool and handoff. The controller validates this contract and executes only allowlisted operations. A handoff is an internal recommendation. The owner alone releases a report.
