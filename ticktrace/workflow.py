"""Single-writer orchestration, incremental recovery and version-bound approvals."""
import hashlib
import json
from decimal import Decimal
from pathlib import Path
import re

from .agents import CONFIG, ROOT, map_labels, propose, draft
from .critic import review
from .specialists import select_paths, edit
from .ledger import assess, number, require


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",",":"))


def digest(data):
    return hashlib.sha256(encode(data).encode()).hexdigest()


def fingerprint():
    files = [ROOT/"config.json", ROOT/"run.py"]
    for pattern in ("ticktrace/*.py","roles/*/*.*","web/*.*"):
        files.extend(ROOT.glob(pattern))
    return digest({p.relative_to(ROOT).as_posix():p.read_text(encoding="utf8") for p in files})


def atomic(path, text):
    temp = path.with_suffix(path.suffix+".next")
    temp.write_text(text,encoding="utf8")
    temp.replace(path)


def dump(path, data):
    atomic(path,json.dumps(data, indent=2, ensure_ascii=False)+"\n")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def validate_packet(packet):
    require(isinstance(packet,dict),"Expected a session object")
    for name in ("session","instrument"):
        require(isinstance(packet.get(name),str) and 0<len(packet[name])<70, "Invalid "+name)
    labels = packet["labels"]
    require(isinstance(labels,dict) and 1<=len(labels)<=24,"Expected 1 to 24 event labels")
    require(all(isinstance(v,str) and len(v)<=180 for v in labels.values()),"Invalid legend")
    cases = packet["cases"]
    require(isinstance(cases,list) and 1<=len(cases)<=50,"Expected 1 to 50 lifecycles")
    for c in cases:
        require(isinstance(c,dict) and re.fullmatch(r"[A-Za-z0-9_-]{1,36}", c["id"]), "Invalid case ID")
        require(all(isinstance(c[n],str) and len(c[n])<=400 for n in ("question","title")),"Invalid request")
        require(isinstance(c["events"],list) and len(c["events"])<=100 and
                all(isinstance(e,dict) for e in c["events"]), "Invalid event list")
    require(len(set(c["id"] for c in cases))==len(cases),"Duplicate case ID")


def execute(packet, out, engine="local", resume=False, pause=None):
    validate_packet(packet)
    require(engine in ("codex","local"),"Unknown engine")
    program = fingerprint()
    out = Path(out)
    out.mkdir(parents=True,exist_ok=True)
    path = out/"state.json"
    identity = digest([engine, program, packet["session"], packet["instrument"], packet["labels"]])
    state = dict(identity=identity,revision=0,cases={},trace=[])
    if path.exists():
        require(resume,"Existing checkpoint. Use --resume or a fresh --out")
        record = read(path)
        state = record["state"]
        require(record["checksum"]==digest(state),"Corrupt checkpoint. Use a fresh output directory")
        require(state["identity"]==identity,"Program, session, legend or engine changed. Use a fresh --out")
    elif resume:
        raise ValueError("Missing checkpoint")
    elif any(out.iterdir()):
        raise ValueError("Choose an empty output directory")
    revision = state["revision"]+1
    state["revision"] = revision
    source = digest(packet)
    slots = state["cases"]
    cases = packet["cases"]
    ids = [c["id"] for c in cases]
    require(set(slots)<=set(ids),"A recorded case disappeared. Start a fresh session")
    changed = []
    reused = []
    for c in cases:
        i = c["id"]
        if i not in slots or slots[i]["hash"] != digest(c):
            slots[i] = {"hash":digest(c)}
            changed.append(i)
        elif "reviews" in slots[i]:
            reused.append(i)

    def save(stage, **detail):
        state["trace"].append(dict(revision=revision,stage=stage,**detail))
        dump(path,dict(state=state,checksum=digest(state)))
        atomic(out/"trace.jsonl","".join(encode(row)+"\n" for row in state["trace"]))

    # A pending revision cannot be confused with an approved bundle.
    atomic(out/"CURRENT","IN_PROGRESS\n")
    save("resume" if resume else "start",packet=source,changed=changed,reused=reused)
    if "tags" not in state:
        state["tags"],state["diagnostics"] = map_labels(packet["labels"],engine)
        save("map",tags=state["tags"])
    tags = state["tags"]
    unresolved = {}
    for c in cases:
        i = c["id"]
        if "fact" not in slots[i]:
            slots[i]["fact"] = assess(c,tags)
            unresolved[i] = slots[i]["fact"]["status"]
    save("ledger",computed=unresolved)
    if pause=="ledger":
        return None
    facts = {i:slots[i]["fact"] for i in ids}
    unsampled = [c for c in cases if "signal" not in facts[c["id"]]]
    if unsampled:
        observations = select_paths(unsampled,facts,engine)
        save("signal",observations=observations)
    missing = [c for c in cases if "draft" not in slots[c["id"]]]
    if missing:
        plans = propose(missing,facts,engine)
        for i in plans:
            slots[i]["draft"] = draft(facts[i], plans[i])
        save("draft",lenses=plans)
    if pause=="draft":
        return None
    waiting = [c for c in cases if "reviews" not in slots[c["id"]]]
    if waiting:
        notes = {i:slots[i]["draft"] for i in ids}
        reviews = review(waiting,tags,facts,notes,engine)
        for i in reviews:
            slots[i].update(reviews=reviews[i],draft=notes[i])
        save("review",history=reviews)

    items = []
    for c in cases:
        i = c["id"]
        s = slots[i]
        fact = s["fact"]
        note = s["draft"]
        if s["reviews"][-1]["verdict"] != "accept":
            fact = dict(fact,status="HOLD",net=None,rows=[],issue="Independent review blocked release")
            note = draft(fact,"general")
        items.append(dict(id=i,title=c["title"],question=c["question"],raw=c["events"],
                          fact=fact,note=note,review=s["reviews"],source=s["hash"]))
    totals = [Decimal(item["fact"]["net"]) for item in items if item["fact"]["net"] is not None]
    if state.get("edited") != digest(items):
        state["priority"] = edit(items, engine)
        state["edited"] = digest(items)
        save("editor",priority=state["priority"])
    report = dict(priority=state["priority"],session=packet["session"],instrument=packet["instrument"],source=source,
                  program=fingerprint(),version=CONFIG["version"],engine=engine,
                  legend=packet["labels"],mapping=tags,diagnostics=state["diagnostics"],cases=items,
                  closed=len(totals), net=number(sum(totals)) if totals else None)
    require(report["program"]==program,"Program changed during run. Start fresh")
    bundle = digest(report)
    folder = out/"versions"/bundle
    folder.mkdir(parents=True,exist_ok=True)
    dump(folder/"packet.json",packet)
    dump(folder/"review.json",report)
    save("review_complete",bundle=bundle,closed=len(totals))
    return report


def publish(out, report, html, memo, csv):
    folder = out/"versions"/digest(report)
    files = {"index.html":html,"memo.md":memo,"ledger.csv":csv}
    for name, body in files.items():
        atomic(folder/name,body)
    names = [*files,"review.json","packet.json"]
    manifest = {name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in names}
    dump(folder/"manifest.json",manifest)
    for name in names+["manifest.json"]:
        atomic(out/name,(folder/name).read_text(encoding="utf8"))
    atomic(out/"CURRENT",digest(report)+"\n")


def sign(out, name, expected):
    bundle = (out/"CURRENT").read_text().strip()
    require(re.fullmatch("[a-f0-9]{64}",bundle) and bundle==expected,"Select the exact completed bundle")
    folder = out/"versions"/bundle
    report = read(folder/"review.json")
    require(digest(report)==bundle and report["program"]==fingerprint(),"Version mismatch")
    require(bool(name.strip()),"Owner name required")
    manifest = read(folder/"manifest.json")
    require(set(manifest)=={"packet.json","review.json","ledger.csv","index.html","memo.md"},"Missing artifact")
    for filename, check in manifest.items():
        for base in (out,folder):
            require(hashlib.sha256((base/filename).read_bytes()).hexdigest()==check,"Artifact changed")
    require(all(c["review"][-1]["verdict"]=="accept" for c in report["cases"]),"Resolve critic holds first")
    dump(folder/"owner.json",dict(owner=name,bundle=bundle,manifest=digest(manifest),
         scope="Approve this report, including its exceptions. Unresolved trades remain excluded."))
