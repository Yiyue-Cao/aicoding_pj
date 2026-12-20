"""Replay a vocabulary revision on fixed labels with an explicit negative control."""
import json
from pathlib import Path
from ticktrace.agents import map_labels, corpus, ROOT
from ticktrace.ledger import assess


def evaluate():
    source = ROOT/"examples"
    control = json.loads((source/"session.json").read_text(encoding="utf8"))
    other = json.loads((source/"alternate.json").read_text(encoding="utf8"))
    expected = dict(zip("DBAEXCT","intent quote arrival entry exit fee touch".split()))
    examples = dict(control["labels"], negative="Unspecified record", broker_b=other["labels"]["C"])
    expected.update(negative="unknown", broker_b="fee")
    report = {}
    for v, bank in [("baseline",json.loads((ROOT/"evidence/mapper-v1.json").read_text(encoding="utf8"))),
                    ("candidate",corpus("mapper"))]:
        result, _ = map_labels(examples,"local",bank)
        mapping, _ = map_labels(other["labels"],"local",bank)
        case = assess(other["cases"][0],mapping)
        normal, _ = map_labels(control["labels"],"local",bank)
        report[v] = dict(correct=sum(result[i]==expected[i] for i in expected),
            total=len(expected), decisions=result, broker_b_status=case["status"],
            broker_b_net=case["net"], original=[assess(c,normal)["net"] for c in control["cases"]])
    assert report["baseline"]["original"] == report["candidate"]["original"]
    assert report["candidate"]["decisions"] == expected
    assert report["baseline"]["broker_b_status"] == "HOLD"
    assert report["candidate"]["broker_b_net"] == "-2"
    return report


if __name__=="__main__":
    print(json.dumps(evaluate(), indent=2))
