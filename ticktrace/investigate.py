"""Map semantics, verify payload structure and request targeted path calculations."""
from decimal import Decimal
import re
from .agents import map_labels, corpus
from .board import pick, step
from .ledger import number
from .specialists import path_evidence

SHAPES = dict(intent=["qty","side"],quote=["ask","bid"],entry=["px","qty"],exit=["px","qty"],
              arrival=[],fee=["cost"],touch=["price"])
PROBES = dict(quantity="Check positive whole-lot sizes",book="Check bid and ask ordering",
              identity="Count repeated keys by case",timestamp="Validate common venue timestamps",
              cost="Validate fee decimals",price="Validate observed touch price without inferring fills")
PATH = dict(peak="Measure the retreat from the observed peak",span="Measure the range over observed samples",
            coverage="Identify exact first and last timestamps",no_data="Record a coverage gap")


def mapping(board, packet):
    labels = packet["labels"]
    guesses, scores = map_labels(labels,"local")
    jobs, default, records = {}, {}, {}
    for k,desc in labels.items():
        events = [(c["id"],r) for c in packet["cases"] for r in c["events"] if r.get("tag")==k]
        records[k] = events
        shapes = sorted(set(tuple(sorted(set(r)-{"id","ms","tag"})) for _,r in events))
        options = [name for name,shape in SHAPES.items() if not shapes or tuple(shape) in shapes]+["unknown"]
        possible = ["identity","timestamp"]
        if any("price" in f for f in shapes):
            possible.append("price")
        if any("cost" in f for f in shapes):
            possible.append("cost")
        if any("qty" in f for f in shapes):
            possible.append("quantity")
        if any("bid" in f for f in shapes):
            possible.append("book")
        jobs[k] = dict(description=desc,common_fields=["id","ms","tag"],extra_fields=shapes,
                       source_clock="venue_ms",choices=options,tools=possible)
        g = guesses[k] if guesses[k] in options else "unknown"
        tool = possible[-1] if g!="unknown" else "identity"
        default[k] = pick(g,tool,"Resolve the label with the owner." if g=="unknown" else
                          "Treat this field as "+g+" and validate it against its records.")
    plans = board.ask("mapper", jobs, PROBES, default)
    checks, tags = {}, {}
    for k,p in plans.items():
        tool,events = p["tool"],records[k]
        if tool=="book":
            bad=sum(not(type(e.get("bid"))==type(e.get("ask"))==int and e["bid"]<=e["ask"]) for _,e in events)
            result=f"{bad} crossed or malformed quotes"
        elif tool=="quantity":
            bad=sum(type(e.get("qty"))!=int or e["qty"]<=0 for _,e in events)
            result=f"{bad} invalid sizes"
        elif tool in ("timestamp","price","cost"):
            field = "ms" if tool=="timestamp" else tool
            def ok(v):
                if field=="cost":
                    return isinstance(v,str) and re.fullmatch(r"[0-9]{1,9}(?:[.][0-9]{1,4})?",v)
                return type(v)==int and (v>=0 if field=="ms" else v>0)
            bad=sum(not ok(e.get(field)) for _,e in events)
            result=f"{bad} invalid {field} values"
        else:
            repeated=len(events)-len({(i,str(e.get("id"))) for i,e in events})
            result=f"{repeated} repeated keys, subject to case checks"
        tags[k] = p["choice"]
        checks[k]=dict(p,result=result,mapped=tags[k])
    return tags,scores,checks


def map_step(c, checks, tags, fact):
    labels = list(dict.fromkeys(r.get("tag") for r in c["events"]))
    used = {t: checks[t] for t in labels if t in checks}
    count = len(labels)
    msg = " / ".join(str(t)+" → "+tags.get(t,"unknown") for t in labels)
    result = fact["issue"] or "Event structure passed. The cash calculation is available."
    return step("mapper",pick(str(count)+" labels","inspect fields",msg or "Empty packet"),
                result,[r.get("id","?") for r in c["events"]],"signal",checks=used)


def signals(board, cases, facts):
    jobs, defaults = {}, {}
    for c in cases:
        k=c["id"]
        curve, texts=path_evidence(facts[k])
        choice=next(v for v in ("fade","arrival","endpoint","missing") if v in texts)
        if "arrival" in texts and any(x in c["question"].lower() for x in ("network","drift","faster")):
            choice="arrival"
        probes=["coverage","peak","span"] if len(curve)>1 else ["no_data"]
        jobs[k]=dict(question=c["question"],curve=curve,choices=texts,tools=probes)
        tool=("peak" if choice=="fade" else "coverage" if choice=="arrival" else "span")
        defaults[k]=pick(choice,tool if len(curve)>1 else "no_data",texts[choice])
    plans=board.ask("signal", jobs, PATH, defaults)
    results={}
    for k,p in plans.items():
        curve=jobs[k]["curve"]
        observation=jobs[k]["choices"][p["choice"]]
        if p["tool"]=="no_data":
            detail=observation
            refs=[v["id"] for v in curve]
        else:
            high=max(curve,key=lambda v:Decimal(v["value"]))
            low=min(curve,key=lambda v:Decimal(v["value"]))
            end=curve[-1]
            if p["tool"]=="coverage":
                detail=f'{len(curve)} samples from {curve[0]["ms"]} to {end["ms"]} ms.'
                refs=[r["id"] for r in curve]
            else:
                point=end if p["tool"]=="peak" else low
                amount=number(Decimal(high["value"])-Decimal(point["value"]))
                detail=("Peak to end" if p["tool"]=="peak" else "Observed range")+" · "+amount+" ticks."
                refs=[high["id"],point["id"]]
        facts[k]["signal"]=dict(curve=curve,choice=p["choice"],text=observation,fallback=p["fallback"])
        results[k]=step("signal",p,detail,refs,"analyst",observation=observation)
    return results
