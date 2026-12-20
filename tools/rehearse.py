"""Recovery drill on fresh, temporary session storage. No external services."""
from tempfile import TemporaryDirectory
from pathlib import Path
from ticktrace.workflow import ROOT, read, execute, publish, digest
from ticktrace.render import render
import json


def rehearse():
    with TemporaryDirectory() as tmp:
        output = Path(tmp)
        a = read(ROOT/"examples/session.json")
        b = read(ROOT/"examples/late.json")
        records = []
        def deliver(packet, resume):
            r = execute(packet,output,resume=resume)
            publish(output,r,*render(r))
            return r
        assert execute(a,output,pause="draft") is None
        assert not (output/"index.html").exists()
        for packet in (a,b,b):
            r = deliver(packet,True)
            records.append(dict(bundle=digest(r),closed=r["closed"],net=r["net"],
                                case_03=r["cases"][2]["fact"]["status"]))
        trace = read(output/"state.json")["state"]["trace"]
        assert [row["closed"] for row in records]==[4,5,5]
        assert records[1]==records[2]
        assert [e["changed"] for e in trace if e["stage"]=="resume"] == [[],["TR-03"],[]]
        assert len(list((output/"versions").iterdir()))==2
        return dict(deliveries=records,trace=trace)


if __name__=="__main__":
    print(json.dumps(rehearse(), indent=2))
