"""Review by independent cash postings rather than the signal attribution formula."""
from fractions import Fraction
from .specialists import path_evidence
from .agents import infer, LENSES, draft, CONFIG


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


def review(cases, tags, facts, notes, engine):
    history = {c["id"]:[] for c in cases}
    current = list(cases)
    for n in range(CONFIG["max_repairs"]+1):
        if not current:
            break
        model = {}
        if engine == "codex":
            payload = {c["id"]:dict(request=c["question"], raw=c["events"],
                       map=tags, fact=facts[c["id"]], draft=notes[c["id"]]) for c in current}
            model = infer("critic", payload, ["accept","revise","hold"])
        queue = []
        for c in current:
            i = c["id"]
            verdict, reason = challenge(c, tags, facts[i], notes[i])
            if verdict == "accept" and model.get(i,"accept") != "accept":
                verdict, reason = model[i],"Independent model requested review"
            if verdict == "revise" and n == CONFIG["max_repairs"]:
                verdict, reason = "hold","Revision limit reached"
            history[i].append(dict(round=n+1,verdict=verdict,reason=reason,lens=notes[i]["lens"]))
            if verdict == "revise":
                notes[i] = draft(facts[i],"general")
                queue.append(c)
        current = queue
    return history
