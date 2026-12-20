"""Reproduce local results and check the archived model delivery without a network."""
import csv
import hashlib
import json
from decimal import Decimal
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
sys.dont_write_bytecode = True
from ticktrace.workflow import ROOT, read, execute, digest, fingerprint, publish
from ticktrace.render import render
from tools.assemble import presentation, replay_and_check
from tools.evaluate import evaluate
from tools.rehearse import rehearse


def check(condition, label):
    if not condition:
        raise ValueError("Verification failed for "+label)
    print("PASS   "+label)


def main():
    if not __debug__:
        raise SystemExit("Run verify.py without Python optimization flags.")
    suite = unittest.defaultTestLoader.discover(str(ROOT/"tests"))
    result = unittest.TextTestRunner().run(suite)
    check(result.wasSuccessful() and result.testsRun >= 43, "automated test suite")
    folder = ROOT/"reports"
    model = read(folder/"review.json")
    files = read(folder/"manifest.json")
    check(set(files)==set(("ledger.csv","index.html","memo.md","packet.json","review.json"))
          and all(hashlib.sha256((folder/k).read_bytes()).hexdigest()==v for k,v in files.items()),
          "five model artifacts match their recorded digests")
    events = [json.loads(line) for line in (ROOT/"evidence/model-run.jsonl").read_text(encoding="utf8").splitlines()]
    check(events[-1]["bundle"]==digest(model) and model["engine"]=="codex" and
          model["program"]==fingerprint(), "recorded model trace and program")
    packet = read(ROOT/"examples/session.json")
    check(packet==read(folder/"packet.json") and digest(packet)==model["source"],"frozen input")
    check(all(text==(folder/name).read_text(encoding="utf8")
              for text,name in zip(render(model),("index.html","memo.md","ledger.csv"))),
          "regenerate the dashboard, memo and ledger from archived decisions")
    with (folder/"ledger.csv").open(encoding="utf8") as f:
        check(sum(Decimal(r["net_tick_lots"] or 0) for r in csv.DictReader(f))==Decimal("4.5"),
              "machine-readable subtotal")
    with TemporaryDirectory() as temp:
        local = execute(packet,temp)
        replay = execute(packet,Path(temp)/"replay","replay")
        replay_and_check(replay,model)
        check(replay["cases"]==model["cases"],"seven role calls reproduced from offline records")
        updated = execute(read(ROOT/"examples/late.json"),temp,resume=True)
        check((ROOT/"START_HERE.html").read_text(encoding="utf8")==presentation(model,local,updated),
              "standalone classroom view backed by all three runs")
        def economics(report):
            return [(c["id"],c["fact"]["status"],c["fact"]["net"],c["fact"]["rows"])
                    for c in report["cases"]]
        check(economics(model)==economics(local) and model["net"]==local["net"]=="4.5",
              "offline vs archived model arithmetic and coverage")
        check([r["fact"]["net"] for r in local["cases"]]==["-2","-2",None,"4.5",None,None,"4",None],
              "eight expected case outcomes")
    check(read(ROOT/"evidence/update.json")==evaluate(),"mapper regression comparison")
    check(read(ROOT/"evidence/recovery.json")==rehearse(),"interruption, late evidence and replay")
    print("All checks passed. No live inference or owner approval requested.")


if __name__=="__main__":
    main()
