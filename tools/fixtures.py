"""Write deterministic fictional session packets."""
import json
from pathlib import Path
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
TAGS = {"D":"Desk sends a trading decision", "B":"Venue best bid and ask snapshot",
        "A":"Order arrives at the exchange", "E":"Opening fill confirmed",
        "X":"Closing execution confirmation", "C":"Total commission charged",
        "T":"Limit price touched without execution evidence"}


def event(rid, tag, ms, **data):
    return dict(id=rid, tag=tag, ms=ms, **data)


def book(rid, ms, center):
    return event(rid, "B", ms, bid=center-1, ask=center+1)


def example(key, title, question, side="BUY", qty=1, start=100, arrived=103,
            end=104, entry=104, exit_price=103, cost="1"):
    rows = [event("I1", "D", 0, side=side, qty=qty), book("Q1", 0, start),
            event("A1", "A", 80), book("Q2", 80, arrived),
            event("F1", "E", 80, qty=qty, px=entry), book("Q3", 2000, end),
            event("F2", "X", 2000, qty=qty, px=exit_price),
            event("C1", "C", 2100, cost=cost)]
    sign = 1 if side=="BUY" else -1
    rows.extend(book("V"+str(j),ms,start+sign*ticks)
                for j,(ms,ticks) in enumerate([(250,5),(500,6),(1000,5)],1))
    # Keep the closing quote, fill and final charge at the end of the fixture.
    rows = rows[:5] + rows[8:] + rows[5:8]
    return dict(id=key, title=title, question=question, clock="venue_ms", events=rows)


def sample():
    a = example("TR-01", "The missing six ticks", "Would a faster network have saved the loss?")
    b = example("TR-02", "Gap in the feed", "Can we separate arrival drift from entry price?")
    del b["events"][3]
    # A later quote must never be used as the arrival book.
    b["events"].append(book("Q4", 81, 102))
    c = example("TR-03", "A touch without a receipt", "Did the quote touch prove a closing fill?")
    c["events"] = c["events"][:-2] + [event("T1", "T", 2000, price=103)]
    d = example("TR-04", "Two exits on a short", "How much did we retain after fees?",
                "SELL", 2, 200, 199, 193, 198, 194, "1.5")
    d["events"][-2]["qty"] = 1
    d["events"].extend([book("Q4", 1500, 195), event("F3", "X", 1500, px=196, qty=1)])
    e = example("TR-05", "Half the position", "Is the remaining position closed or marked?", qty=2)
    e["events"][-2]["qty"] = 1
    e["events"].pop()
    f = example("TR-06", "Fee file outstanding", "Can we publish net profit before fees?")
    f["events"].pop()
    g = example("TR-07", "Retransmitted closing fill", "Did duplicate messages change our net?",
                end=110, exit_price=109)
    g["events"].append(deepcopy(g["events"][-2]))
    h = example("TR-08", "Conflicting confirmations", "Which conflicting fill should we trust?")
    h["events"].append(dict(h["events"][-2], px=105))
    return dict(session="DEMO-01", instrument="SIM-FUT", labels=dict(TAGS), cases=[a,b,c,d,e,f,g,h])


def write(name, packet):
    (ROOT/"examples"/(name+".json")).write_text(json.dumps(packet, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    data = sample()
    write("session", data)
    update = deepcopy(data)
    late = update["cases"][2]["events"]
    late.extend(deepcopy(data["cases"][0]["events"][-2:]))
    late.append(deepcopy(late[-2]))
    write("late", update)
    alt = deepcopy(data)
    alt["labels"]["C"] = "Aggregate brokerage levy"
    alt["cases"] = [alt["cases"][0]]
    alt["session"] = "BROKER-B"
    write("alternate", alt)
