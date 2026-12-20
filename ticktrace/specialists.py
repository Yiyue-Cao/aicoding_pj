"""Two decision roles work on code-generated, evidence-bound alternatives."""
from decimal import Decimal
from .ledger import number


def path_evidence(fact):
    if not fact["events"]:
        return [], {"missing":"The event set is quarantined. Withhold the price path."}
    events = fact["events"]
    intent = next(e for e in events if e["kind"]=="intent")
    start = intent["ms"]
    book = {r["ms"]:r for r in events if r["kind"]=="quote"}
    arrival = next((r["ms"] for r in events if r["kind"]=="arrival"), None)
    if start not in book:
        return [], {"missing":"The intent book is missing. A signed path cannot be established."}
    sign = 1 if intent["side"]=="BUY" else -1
    def mid(r):
        return Decimal(r["bid"]+r["ask"])/2
    curve = []
    for t, row in sorted(book.items()):
        if 0 <= t-start <= 2000:
            curve.append(dict(ms=t-start, value=number(sign*(mid(row)-mid(book[start]))),
                              id=row["id"],arrival=t==arrival))
    if len(curve)==1:
        return curve, {"missing":"Only the decision quote is available inside two seconds."}
    def fmt(point):
        unit = "tick" if abs(Decimal(point["value"]))==1 else "ticks"
        return f'{point["value"]} {unit} at {point["ms"]} ms ({point["id"]})'
    end = curve[-1]
    choices = {"endpoint":"The last observed signed move was "+fmt(end)+"."}
    at = next((pt for pt in curve if pt["arrival"]),None)
    if at:
        choices["arrival"] = "By order arrival the signed move was "+fmt(at)+"."
    peak = max(curve,key=lambda r:Decimal(r["value"]))
    if Decimal(peak["value"])>0 and Decimal(peak["value"])>Decimal(end["value"]):
        choices["fade"] = "The observed peak was "+fmt(peak)+". The path ended at "+fmt(end)+"."
    return curve, choices


ACTIONS = {"HOLD":"Inspect the quarantined records with the desk owner before relying on this session.",
           "PENDING":"Request missing confirmations and charges before closing the session.",
           "LIMITED":"Preserve the cash result and request the missing price references.",
           "VERIFIED":"Send this reconciled session to the owner for review."}
