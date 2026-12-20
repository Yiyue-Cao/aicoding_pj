"""Publish the same reviewed facts as a portable dashboard, memo and ledger."""
import csv
from io import StringIO
import json
import re
from .agents import ROOT


def render(report):
    value = report["net"] if report["net"] is not None else "withheld"
    closed = report["closed"]
    count = len(report["cases"])
    memo = ["# TickTrace | Execution review", "",
            "Synthetic customer delivery · " + report["session"] + " · " + report["instrument"], "",
            "## Decision for the desk", "",
            f"Recognize {closed} of {count} lifecycles in the closed subtotal. "
            f"The subtotal in tick-lots is **{value}**. "
            "Keep unresolved evidence out of the subtotal. The owner reviews exceptions before release.", "",
            report["priority"]["instruction"]+" Cases "+", ".join(report["priority"]["cases"])+".", "",
            "The benchmark uses the midpoint when the decision was recorded and the midpoint at each exit, "
            "weighted by quantity and signed for direction. One tick-lot is one price tick on one contract. "
            "No currency conversion or forecast of avoidable costs is implied.", ""]
    buf = StringIO()
    writer = csv.writer(buf,lineterminator="\n")
    writer.writerow(["case","status","net_tick_lots","unmatched_lots","component","tick_lots","source_ids"])
    for row in report["cases"]:
        f, note = row["fact"], row["note"]
        title = re.sub(r"[^a-zA-Z0-9 .,?'-]"," ",row["title"])
        memo.extend(["## "+row["id"]+" · "+title,"",f["status"]+" · "+note["text"],"",
                     f["signal"]["text"],"",note["focus"],""])
        for step in row["steps"]:
            if step.get("follow_up"):
                memo.extend(["Additional check · "+step["result"],""])
        memo.extend(["Desk ticket · "+row["steps"][-1]["result"],""])
        if f["rows"]:
            memo.extend(["| Component | Tick-lots | Evidence |","|---|---:|---|"])
        for j,item in enumerate(f["rows"] or [None]):
            line = [row["id"],f["status"],f["net"] if j==0 else None,f["unmatched"] if j==0 else None]
            if item:
                refs = ", ".join(item["refs"])
                memo.append(f'| {item["label"]} | {item["value"]} | {refs} |')
                line.extend([item["key"],item["value"],refs])
            else:
                line.extend(["","",", ".join(f["proof"])])
            writer.writerow(line)
        memo.extend(["","Review outcome · "+row["review"][-1]["reason"],""])
    memo.extend(["## Provenance","",f'Engine `{report["engine"]}` · release `{report["version"]}`',
                 "",f'Input fingerprint `{report["source"]}`',""])
    return dashboard([panel(report)]), "\n".join(memo), buf.getvalue()


def panel(report):
    mode = report["engine"]
    title,detail = {
        "local": ("Local run","Local retrieval and policy decisions. No language model was called."),
        "codex": ("Codex replay","Recorded model handoffs, replayed offline. The attached checks were performed by Python."),
        "replay": ("Verified replay","Saved Codex choices with freshly recomputed evidence. No model was called.")
    }[mode]
    return dict(report=report,title=title,disclosure=detail)


def dashboard(packs):
    html=(ROOT/"web/review.html").read_text(encoding="utf8")
    payload=json.dumps(packs,ensure_ascii=True,separators=(",",":")).replace("<","\\u003c")
    return html.replace("__REVIEW_DATA__",payload)
