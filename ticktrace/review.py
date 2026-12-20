"""Analyst requests, an independent challenge and scoped follow-up work."""
from decimal import Decimal
from .agents import CONFIG, LENSES, classify, corpus, draft
from .board import pick, step
from .critic import challenge
from .ledger import number

TESTS = dict(
    price_bridge="Reconcile arrival and entry against decision",
    inventory="Compare opened and closed volume",
    charges="Check gross proceeds and confirmed charges",
    identity="Inspect repeated IDs and distinguish conflicts from retransmissions",
    clock_check="Find the nearest actual book to venue receipt. Never substitute it",
    receipt_check="Match a quoted touch to actual execution and fee evidence")
REQUESTS = dict(clear="Accept documented scope",escalate="Owner review required",**TESTS)
MSG = dict(price_bridge="Check how much of the entry difference can be separated.",
           inventory="Check whether all confirmed entries were offset.",
           charges="Separate execution proceeds from the recorded charge.",
           identity="Check whether a repeated receipt changes any fields.",
           clock_check="Check the exact venue timestamp and identify the nearest quote.",
           receipt_check="Look for the execution report behind the apparent touch.")


def probe(case, fact, name):
    """One requested, read-only calculation. Each result names the source records."""
    events=fact["events"]
    by_type=lambda k:[r for r in events if r["kind"]==k]
    if name=="identity":
        seen, copies, conflict = {},[],[]
        for row in case["events"]:
            k=str(row.get("id","?"))
            if k in seen:
                (copies if row==seen[k] else conflict).append(k)
            seen[k]=row
        return (f"{len(copies)} exact repeat(s), {len(conflict)} conflicting repeat(s).",
                conflict+copies or list(seen))
    if not events:
        return "Quarantined source. No financial inference.", []
    if name=="clock_check":
        a,books=by_type("arrival"),by_type("quote")
        if not a or not books:
            return "Arrival or quote evidence missing.",[r["id"] for r in a+books]
        t=a[0]["ms"]
        q=min(books,key=lambda r:(abs(r["ms"]-t),r["ms"]))
        delta=q["ms"]-t
        detail="Exact match." if not delta else "Reject this quote for arrival attribution."
        return (f'Arrival {t} ms. Nearest book {q["ms"]} ms ({delta:+d} ms). '+detail,
                [a[0]["id"],q["id"]])
    if name=="receipt_check":
        touched,closed,fees=by_type("touch"),by_type("exit"),by_type("fee")
        text=f"{len(touched)} touch(es), {len(closed)} exit receipt(s), {len(fees)} final charge(s)."
        if touched and not closed:
            text+=" Request a closing receipt. A touch cannot settle the order."
        return text,[r["id"] for r in by_type("entry")+touched+closed+fees]
    if name=="inventory":
        return (f'{fact["opened"]} opened, {fact["closed"]} closed, {fact["unmatched"]} unmatched.',
                [r["id"] for r in by_type("entry")+by_type("exit")])
    if name=="charges":
        fees=by_type("fee")
        if fact["net"] is None:
            return "A final charge or a complete round trip is missing.",[r["id"] for r in events]
        gross=number(Decimal(fact["net"])+Decimal(fees[0]["cost"]))
        return f'Gross {gross} less fees of {fees[0]["cost"]} = {fact["net"]} tick-lots.',fact["proof"]
    if name=="price_bridge":
        rows=[r for r in fact["rows"] if r["key"] in ("drift","entry","combined")]
        if not rows:
            return "No verified price bridge available.",fact["proof"]
        text=" · ".join(r["label"]+" "+r["value"] for r in rows)
        return text+" tick-lots.",[i for r in rows for i in r["refs"]]
    raise ValueError("Unrecognized diagnostic")


def needed(f):
    if any(r["key"]=="combined" for r in f["rows"]):
        return "clock_check"
    if f["unmatched"] and any(r["kind"]=="touch" for r in f["events"]):
        return "receipt_check"
    return None


def investigate(board, cases, slots):
    jobs,defaults={},{}
    for c in cases:
        i=c["id"]
        s=slots[i]
        f=s["fact"]
        lens,score,gap=classify(c["question"],corpus("analyst"))
        if score<.23 or gap<.04:
            lens="general"
        requested=s.get("request")
        tools=["inventory","identity"]
        if f["rows"]:
            tools.append("price_bridge")
        if f["net"] is not None or f["unmatched"]==0:
            tools.append("charges")
        if not f["events"]:
            tools=["identity"]
        preferred={"timing":"price_bridge","integrity":"identity","charges":"charges"}.get(lens,"inventory")
        if requested:
            tools=[requested]
        tool=preferred if preferred in tools else tools[0]
        defaults[i]=pick(lens,tool,MSG[tool])
        jobs[i]=dict(question=c["question"],scope=f["status"],issue=f["issue"],
                     signal=s["steps"][1],bridge=f["rows"],previous=s["steps"][-2:] if requested else [],
                     instruction=requested or "Start with the primary evidence",choices=LENSES,tools=tools)
    plans=board.ask("analyst",jobs,TESTS,defaults)
    for c in cases:
        i=c["id"]
        s=slots[i]
        p=plans[i]
        text,refs=probe(c,s["fact"],p["tool"])
        s["draft"]=draft(s["fact"],p["choice"])
        s["steps"].append(step("analyst",p,text,refs,"critic",follow_up=s.pop("request",None)))
    return {i:p["choice"] for i,p in plans.items()}


def audit(board,cases,slots,tags):
    jobs,defaults={},{}
    for c in cases:
        i=c["id"]
        s=slots[i]
        f=s["fact"]
        pending=needed(f)
        completed=[e["tool"] for e in s["steps"] if e["role"]=="analyst"]
        more=pending and pending not in completed
        checks=[k for k in TESTS if k not in completed and (f["events"] or k=="identity")]
        jobs[i]=dict(question=c["question"],source=c["events"],tags=tags,status=f["status"],
                     bridge=f["rows"],net=f["net"],note=s["draft"],investigation=s["steps"][1:],
                     completed=completed,required=pending if more else None,
                     choices=["accept","revise","hold"],tools=["clear","escalate"]+checks)
        defaults[i]=(pick("revise",pending,MSG[pending]) if more else
                     pick("accept","clear","The evidence supports this scope. Keep any exclusions in force."))
    plans=board.ask("critic",jobs,REQUESTS,defaults)
    for c in cases:
        i=c["id"]
        s=slots[i]
        p=plans[i]
        verdict, reason=challenge(c,tags,s["fact"],s["draft"])
        attempts=s.setdefault("reviews",[])
        mandated=jobs[i]["required"]
        tool=p["tool"]
        route="Independent check"
        if verdict=="accept":
            verdict=p["choice"]
            if verdict=="hold" or tool=="escalate":
                verdict,reason="hold","Reviewer escalated this case"
            elif mandated:
                route="Reviewer" if verdict=="revise" and tool==mandated else "Required policy"
                tool,verdict,reason=mandated,"revise",MSG[mandated]
            elif verdict=="revise":
                route="Reviewer"
                reason="Request a second diagnostic"
            elif tool!="clear":
                verdict,reason="revise","A second check was requested"
        else:
            route="Accounting control"
        if verdict=="revise":
            if len(attempts)>=CONFIG["max_repairs"]:
                verdict,reason="hold","Revision limit reached"
            else:
                if tool not in TESTS:
                    tool="identity"
                s["request"]=tool
        attempts.append(dict(round=len(attempts)+1,verdict=verdict,reason=reason,
                             lens=s["draft"]["lens"],source=route,request=s.get("request")))
        target="analyst" if verdict=="revise" else "editor"
        s["steps"].append(step("critic",p,reason,s["steps"][-1]["refs"],target,
                               verdict=verdict,gate=route,request=s.get("request")))
    return {c["id"]:slots[c["id"]]["reviews"][-1] for c in cases}


TICKETS = dict(correction="Resolve conflicting or quarantined source data",
               receipts="Obtain missing trade and position records",fee_file="Obtain the final fee file",
               exact_book="Request timestamp-matched quotes",bounded="Publish only the supported scope",
               reconcile="Retain the reconciliation for sign-off",monitor="Track this pattern next session")
OWNERS = dict(operations="Reconciliation desk",data="Market data team",
              research="Execution research",owner="Desk owner")


def edit_session(board,items):
    from .specialists import ACTIONS
    jobs,defaults={},{}
    for row in items:
        i,f=row["id"],row["fact"]
        available={"HOLD":["correction"],"PENDING":["receipts"] if f["unmatched"] else ["fee_file"],
                   "LIMITED":["exact_book","bounded"],"VERIFIED":["reconcile","monitor"]}[f["status"]]
        default={"HOLD":"owner","PENDING":"operations","VERIFIED":"research","LIMITED":"data"}[f["status"]]
        jobs[i]=dict(status=f["status"],question=row["question"],issue=f["issue"],
                     analyst=row["steps"][-2],reviewer=row["steps"][-1],
                     choices={k:TICKETS[k] for k in available},tools=list(OWNERS))
        defaults[i]=pick(available[0],default,TICKETS[available[0]]+".")
    plans=board.ask("editor",jobs,OWNERS,defaults)
    for row in items:
        p=plans[row["id"]]
        row["steps"].append(step("editor",p,TICKETS[p["choice"]]+". Route to "+OWNERS[p["tool"]]+".",
                                 row["steps"][-1]["refs"],"owner"))
    # The editor routes each ticket. Risk precedence is a non-negotiable desk rule.
    order=next(s for s in ACTIONS if any(i["fact"]["status"]==s for i in items))
    return dict(action=order,instruction=ACTIONS[order],cases=[i["id"] for i in items if i["fact"]["status"]==order])
