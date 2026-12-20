#!/usr/bin/env python3
"""TickTrace command line."""
import argparse
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode = True
from ticktrace.workflow import read, execute, publish, sign, ROOT, digest


def main():
    parser = argparse.ArgumentParser(description="Review a synthetic trading session")
    parser.add_argument("--input",type=Path,default=ROOT/"examples/session.json")
    parser.add_argument("--out",type=Path,default=ROOT/"runs/demo")
    parser.add_argument("--engine",choices=("local","codex","replay"),default="local")
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--pause-after",choices=("ledger","draft","challenge"))
    parser.add_argument("--approve",metavar="OWNER")
    parser.add_argument("--bundle",metavar="ID")
    args = parser.parse_args()
    if args.approve:
        sign(args.out,args.approve,args.bundle)
        print("Recorded local owner approval. No delivery was sent.")
        return
    def progress(event):
        stage = event["stage"]
        if stage=="dispatch":
            print(f'  → {event["role"].upper()}  {", ".join(event["ids"])}',flush=True)
        elif stage=="decision":
            for key, answer in event["answers"].items():
                print(f'    {key}  {answer["choice"]} / {answer["tool"]}  {answer["handoff"]}',flush=True)
        elif stage=="review":
            for key, row in event["decisions"].items():
                if row["verdict"]!="accept":
                    print(f'    {key}  {row["verdict"].upper()}  {row["reason"]}',flush=True)
    print({"local":"Offline policy run","codex":"Live Codex calls","replay":"Offline playback of saved Codex decisions"}[args.engine],flush=True)
    result = execute(read(args.input),args.out,args.engine,args.resume,args.pause_after,progress)
    if result is None:
        print("Checkpoint saved. Resume without --pause-after.")
        return
    from ticktrace.render import render
    publish(args.out,result,*render(result))
    print("Review ready for owner inspection:",args.out/"index.html")
    print("Bundle", digest(result))
    print("Included", result["closed"], "of",len(result["cases"]),"Net tick-lots", result["net"])


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, TypeError, RuntimeError, subprocess.TimeoutExpired) as exc:
        sys.exit("Review stopped. " + str(exc))
