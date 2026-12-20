"""Fail-closed accounting for an isolated order lifecycle on one venue clock."""
from decimal import Decimal
import re

LABELS = {
    "move": "Midpoint move", "drift": "Before arrival",
    "entry": "Entry vs arrival", "combined": "Entry vs intent",
    "exit": "Exit vs midpoint", "fees": "Fees", "net": "Net result"
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def whole(v, positive=True):
    return type(v) is int and (v > 0 if positive else v >= 0) and v <= 10**9


def number(value):
    # Display an exact finite decimal in JSON. Never round a reconciliation.
    return format(Decimal(value), "f") if value % 1 else str(int(value))


def assess(case, tags):
    try:
        return reconcile(case, tags)
    except (KeyError, TypeError, ValueError, ArithmeticError) as error:
        return dict(status="HOLD", issue=str(error), net=None, rows=[], events=[],
                    duplicates=[], unmatched=None, proof=[])


def reconcile(case, tags):
    require(case.get("clock") == "venue_ms", "Clock needs owner confirmation")
    seen, duplicates, events = {}, [], []
    for raw in case["events"]:
        rid = raw["id"]
        require(isinstance(rid, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,24}", rid), "Bad event ID")
        if rid in seen:
            # Boolean True must not silently compare equal to an integer 1.
            require(repr(sorted(seen[rid].items())) == repr(sorted(raw.items())),
                    "Conflicting duplicate " + rid)
            duplicates.append(rid)
            continue
        seen[rid] = raw
        kind = tags.get(raw["tag"])
        require(kind in ("intent", "arrival", "quote", "entry", "exit", "fee", "touch"),
                "Unresolved event label on " + rid)
        require(whole(raw.get("ms"), False), "Invalid time on " + rid)
        fields = set(raw) - {"id", "tag", "ms"}
        shape = dict(intent={"side", "qty"}, quote={"bid", "ask"}, entry={"qty", "px"},
                     exit={"qty", "px"}, fee={"cost"}, arrival=set(), touch={"price"})
        require(fields == shape[kind], "Shape mismatch on " + rid)
        for name in fields - {"side", "cost"}:
            require(whole(raw[name]), "Invalid " + name + " on " + rid)
        events.append(dict(raw, kind=kind))
    events.sort(key=lambda r: r["ms"])

    def group(name):
        return [r for r in events if r["kind"] == name]

    intents, arrivals, fees = group("intent"), group("arrival"), group("fee")
    require(len(intents) == 1, "Expected exactly one intent")
    require(len(arrivals) <= 1 and len(fees) <= 1, "Ambiguous arrival or fee records")
    intent = intents[0]
    require(intent["side"] in ("BUY", "SELL"), "Unknown direction")
    sign = 1 if intent["side"] == "BUY" else -1
    quotes = {}
    for q in group("quote"):
        require(q["ask"] >= q["bid"], "Crossed quote " + q["id"])
        require(q["ms"] not in quotes, "Multiple books at one timestamp")
        quotes[q["ms"]] = q

    def mid(q):
        return Decimal(q["bid"] + q["ask"]) / 2

    entries, exits = group("entry"), group("exit")
    arrival = arrivals[0] if arrivals else None
    start = arrival or intent
    require(start["ms"] >= intent["ms"], "Arrival precedes intent")
    require(not entries or entries[0]["ms"] >= start["ms"], "Early entry")
    require(not exits or (entries and exits[0]["ms"] >= entries[-1]["ms"]),
            "Unpaired or overlapping exits")
    opened = sum(r["qty"] for r in entries)
    closed = sum(r["qty"] for r in exits)
    require(closed <= opened <= intent["qty"], "Quantity exceeds mandate")
    if fees:
        require(isinstance(fees[0]["cost"], str) and
                re.fullmatch(r"[0-9]{1,9}(?:[.][0-9]{1,4})?", fees[0]["cost"]),
                "Invalid fee amount")
        require(not exits or fees[0]["ms"] >= exits[-1]["ms"], "Premature fee statement")

    result = dict(rows=[], events=events, duplicates=duplicates, net=None, side=intent["side"],
                  opened=opened, closed=closed, unmatched=opened-closed, proof=[])
    if not entries or opened != closed:
        issue = "No opening fill confirmed" if not entries else "Unmatched quantity. Request closing fills and a position statement"
        return dict(result, status="PENDING", issue=issue)
    if not fees:
        return dict(result, status="PENDING", issue="Missing fee statement. Request the total charge")
    cost = Decimal(fees[0]["cost"])
    paid = sum(e["px"] * e["qty"] for e in entries)
    received = sum(e["px"] * e["qty"] for e in exits)
    net = sign * (received - paid) - cost
    result.update(net=number(net), proof=[r["id"] for r in entries+exits+fees])
    q0 = quotes.get(intent["ms"])
    qa = quotes.get(arrival["ms"]) if arrival else None
    if q0 is None or any(x["ms"] not in quotes for x in exits):
        return dict(result, status="LIMITED", issue="Missing exact intent or exit book. Cash result only")

    def add(key, value, sources):
        result["rows"].append(dict(key=key, label=LABELS[key], value=number(value),
                                   refs=list(dict.fromkeys(r["id"] for r in sources))))
    end_books = [quotes[x["ms"]] for x in exits]
    end_value = sum(mid(q)*x["qty"] for q, x in zip(end_books, exits))
    base = mid(q0)*opened
    add("move", sign*(end_value-base), [intent, q0]+end_books+exits)
    if qa:
        at_arrival = mid(qa)*opened
        add("drift", sign*(base-at_arrival), [intent, q0, arrival, qa]+entries)
        add("entry", sign*(at_arrival-paid), [arrival, qa]+entries)
    else:
        add("combined", sign*(base-paid), [intent, q0]+entries)
    add("exit", sign*(received-end_value), end_books+exits)
    add("fees", -cost, fees)
    require(sum(Decimal(r["value"]) for r in result["rows"]) == net, "Reconciliation failed")
    return dict(result, status="VERIFIED" if qa else "LIMITED",
                issue="" if qa else "No matched arrival book. Keep the entry difference combined")
