"""Two decision roles work on code-generated, evidence-bound alternatives."""
from decimal import Decimal
from .agents import infer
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
        return f'{point["value"]} ticks at {point["ms"]} ms ({point["id"]})'
    end = curve[-1]
    choices = {"endpoint":"The last observed signed move was "+fmt(end)+"."}
    at = next((pt for pt in curve if pt["arrival"]),None)
    if at:
        choices["arrival"] = "By order arrival the signed move was "+fmt(at)+"."
    peak = max(curve,key=lambda r:Decimal(r["value"]))
    if Decimal(peak["value"])>0 and Decimal(peak["value"])>Decimal(end["value"]):
        choices["fade"] = "The observed peak was "+fmt(peak)+". The path ended at "+fmt(end)+"."
    return curve, choices


def select_paths(cases, facts, engine):
    tasks, defaults = {}, {}
    for c in cases:
        i = c["id"]
        curve, choices = path_evidence(facts[i])
        default = next(k for k in ("fade","arrival","endpoint","missing") if k in choices)
        if "arrival" in choices and any(t in c["question"].lower() for t in ("network","faster","drift")):
            default = "arrival"
        defaults[i] = default
        tasks[i] = dict(question=c["question"],curve=curve,eligible=choices)
    plans = infer("signal",tasks,["arrival","fade","endpoint","missing"]) if engine=="codex" else defaults
    for i,task in tasks.items():
        key = plans[i] if plans[i] in task["eligible"] else defaults[i]
        facts[i]["signal"] = dict(curve=task["curve"],choice=key,
                     text=task["eligible"][key],fallback=key!=plans[i])
    return {i:facts[i]["signal"]["choice"] for i in tasks}


ACTIONS = {"HOLD":"Inspect the quarantined records with the desk owner before relying on this session.",
           "PENDING":"Request missing confirmations and charges before closing the session.",
           "LIMITED":"Preserve the cash result and request the missing price references.",
           "VERIFIED":"Send this reconciled session to the owner for review."}


def edit(items, engine):
    buckets = {s:[r["id"] for r in items if r["fact"]["status"]==s] for s in ACTIONS}
    eligible = {k:v for k,v in buckets.items() if v}
    if len(eligible)>1:
        eligible.pop("VERIFIED",None)
    key = next(iter(eligible))
    decision = key
    if engine=="codex":
        decision = infer("editor",{"session":eligible},{s:ACTIONS[s] for s in eligible})["session"]
    if decision in eligible and "HOLD" not in eligible:
        key = decision
    return dict(action=key, instruction=ACTIONS[key], cases=eligible[key],fallback=key!=decision)
