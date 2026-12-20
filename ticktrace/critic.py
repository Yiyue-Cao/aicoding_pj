"""Review by independent cash postings rather than the signal attribution formula."""
from fractions import Fraction
from .specialists import path_evidence
from .agents import LENSES, draft


def challenge(case, tags, fact, note):
    if note["lens"] not in LENSES or note != draft(fact, note["lens"]):
        return "revise", "Unapproved language or inconsistent evidence links"
    if "signal" in fact:
        curve, options = path_evidence(fact)
        signal = fact["signal"]
        if signal["curve"]!=curve or options.get(signal["choice"])!=signal["text"]:
            return "hold","Unsupported signal observation"
    if fact["status"] == "HOLD":
        return ("accept", "Quarantined evidence") if fact["net"] is None else ("hold", "Quarantined cash")
    balance = Fraction(0)
    outstanding = 0
    charged = False
    unique = {}
    sign = 0
    for e in case["events"]:
        if e["id"] in unique and unique[e["id"]] != e:
            return "hold", "Conflicting IDs"
        unique[e["id"]] = e
        if tags[e["tag"]] == "intent":
            sign = 1 if e["side"]=="BUY" else -1
    if set(unique) != set(note["references"]):
        return "revise", "Incomplete trace"
    for e in unique.values():
        action = tags[e["tag"]]
        if action in ("entry","exit"):
            qty = e["qty"] if action=="entry" else -e["qty"]
            outstanding += qty
            balance -= sign * qty * e["px"]
        if action == "fee":
            charged = True
            balance -= Fraction(e["cost"])
    if outstanding != fact["unmatched"]:
        return "hold","Inventory mismatch"
    if fact["net"] is None:
        return ("accept","Correctly withheld") if fact["status"]=="PENDING" else ("hold","Wrong classification")
    if outstanding or not charged or Fraction(fact["net"]) != balance:
        return "hold", "Independent cash check failed"
    if fact["rows"] and sum(Fraction(row["value"]) for row in fact["rows"]) != balance:
        return "hold", "Broken attribution"
    if any(set(row["refs"])-set(unique) for row in fact["rows"]):
        return "hold","Missing reference"
    return "accept", "Independent postings agree"
