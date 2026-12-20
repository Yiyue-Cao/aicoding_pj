"""Assemble an offline classroom view from captured decisions and actual local runs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from ticktrace.workflow import read, execute, ROOT, publish, digest, atomic
from ticktrace.render import render, dashboard, panel


def presentation(model, local, updated):
    recorded = panel(model)
    offline = panel(local)
    offline["disclosure"] = "Saved offline execution on the same input. Retrieval and policies made the decisions."
    late = panel(updated)
    late.update(late=True,title="Late receipt",
                disclosure="Local rerun after a closing receipt and fee arrived. Select TR-03 to inspect the change.")
    return dashboard([recorded,offline,late])


def replay_and_check(result, original):
    if result["engine"]!="replay" or original["engine"]!="codex":
        raise ValueError("Unexpected engine")
    if dict(result,engine="codex")!=original:
        raise ValueError("The replay differed from the captured run")


def assemble():
    """Use only archived responses. Never contact the model while building the report."""
    packet = read(ROOT/"examples/session.json")
    model = read(ROOT/"reports/review.json")
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        replay=execute(packet,d/"replay","replay")
        replay_and_check(replay,model)
        trace=[json.loads(s) for s in (ROOT/"evidence/model-run.jsonl").read_text(encoding="utf8").splitlines()]
        if trace[-1]["bundle"]!=digest(model):
            raise ValueError("Unexpected model artifact")
        local=execute(packet,d/"local")
        atomic(ROOT/"evidence/local-run.jsonl",(d/"local/trace.jsonl").read_text(encoding="utf8"))
        updated=execute(read(ROOT/"examples/late.json"),d/"local",resume=True)
        dest=d/"delivery"
        version=dest/"versions"/digest(model)
        version.mkdir(parents=True)
        for name in ("packet.json","review.json"):
            (version/name).write_bytes((ROOT/"reports"/name).read_bytes())
        publish(dest,model,*render(model))
        for name in ("manifest.json","index.html","memo.md","ledger.csv"):
            (ROOT/"reports"/name).write_bytes((dest/name).read_bytes())
        atomic(ROOT/"START_HERE.html",presentation(model,local,updated))


if __name__=="__main__":
    assemble()
