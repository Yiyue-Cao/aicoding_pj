# AI Coding Final project

**27E Yiyue Cao曹轶玥**

[Project report](TickTrace.pdf) · [Interactive review](reports/index.html) · [Customer memo](reports/memo.md) · [Role contracts](docs/design.md) · [GitHub repository](https://github.com/Yiyue-Cao/aicoding_pj)

A futures desk buys one contract after a signal. Two seconds later the midpoint has risen four ticks, yet the account has lost two ticks. **Where did the six ticks go?**

My project is a proposed post-trade review service for small quant teams. A desk supplies a question, a broker legend and an event packet after each session. Five roles return a reviewed execution breakdown, an exception queue and a machine-readable ledger. An owner decides which conclusions can be released. All data in this submission are synthetic.

## Start here

The [PDF report](TickTrace.pdf) includes the workflow diagram. Open the [Markdown version](docs/TickTrace.md) for links that work after extraction, including the [design note](docs/design.md), [agent prompts and skills](roles/) and [session records](reports/packet.json).

1. Double-click **[START_HERE.html](START_HERE.html)** after extraction. It runs offline in a browser with JavaScript. The three tabs show saved results. No Python, account or server is needed to view them.
2. In **Codex replay**, press **Play** for **TR-03**. At turn 4 the reviewer asks for closing evidence. At turn 5 the analyst finds only a price touch. The reviewer accepts the narrower conclusion and the editor assigns the follow-up. The amount stays blank.
3. Switch to **Late receipt**. A confirmed close and fee change TR-03 to −2. Inspect the five turns and the updated subtotal. **Local run** shows what the offline policies did with the original packet.
4. Pick **TR-02** and inspect the second check. The quote at 81 ms cannot fill a gap at 80 ms. Compare **TR-01** in the case ledger. Click **Before arrival** to highlight the five supporting records.

The original subtotal is **+4.5 tick-lots from four of eight cases**. One tick-lot is one minimum price change on one contract. Pending and disputed cases stay outside the subtotal.

## Run the team

Use Python 3.9 or later in this folder with a writable output directory. The offline commands use the standard library. On Windows replace `python3` with `py -3`. Run one command at a time. The monitor opens a private loopback address and saves a report under `runs/`. Press Ctrl+C in the terminal to close it after the run.

| Command | What happens | New model calls |
|---|---|---|
| `python3 demo.py --engine replay` | Recheck the original packet, read seven captured Codex responses, rerun the tools and inspect the handoffs. | None |
| `python3 demo.py --engine local` | Run the same five roles using weighted examples and decision rules. This is the default engine. | None |
| `python3 demo.py --engine codex` | Send each turn to a signed-in Codex CLI. A disputed case can trigger further calls. | Yes |

For live inference install and authenticate the Codex CLI on the computer running the project. The captured run used CLI 0.169.0. Network access and account quota are required. Each call sends instructions and synthetic task data to the model service. Keep confidential data out of the demo. No credentials are bundled. A failed model call stops the run without changing engines. Decisions may vary across live runs.

For a terminal-only test, `python3 verify.py` rechecks the archived run offline. `python3 run.py` creates a fresh local review at `runs/demo/index.html`. For fresh model inference use `python3 run.py --engine codex --out runs/model`. Repeat that command with `--resume` to continue from a saved checkpoint. Replay only accepts the archived session and matching requests.

## Where to inspect the work

- [Design and permissions](docs/design.md) and [workflow diagram](docs/workflow.svg) explain what each role, the controller and the owner decide. [Role folders](roles/) contain the prompts, skills and examples.
- [Controller](ticktrace/workflow.py), [decision validation](ticktrace/board.py) and [review tools](ticktrace/review.py) coordinate the agents. [Examples](examples/) contain the original and late packets.
- [Model decisions](evidence/model-calls.json), [ordered trace](evidence/model-run.jsonl), [verification record](docs/validation.md) and [tests](tests/) document the run. [Reports](reports/) holds the original customer bundle.
- Use `git log --oneline --reverse` to inspect the full local project history in the submission. The remote also contains the earlier course workspace history.

## Repeatable review and recovery

Use these commands once with a fresh `runs/drill` directory. They pause after the reviewer sends two cases back, resume those checks, add a late receipt and repeat the same packet.

```sh
python3 run.py --out runs/drill --pause-after challenge
python3 run.py --out runs/drill --resume
python3 run.py --out runs/drill --resume --input examples/late.json
python3 run.py --out runs/drill --resume --input examples/late.json
```

The first command writes a checkpoint. The second completes four cases. The third recomputes TR-03 alone and changes the included subtotal to **+2.5 across five cases**. The fourth retains the bundle ID. The previous version remains under `runs/drill/versions/`. After an update, always supply the intended full input packet on resume. The default input is the original session.

Each run folder includes a CURRENT pointer, an immutable-by-convention version directory, a structured state file and ordered trace records. Use one writer per folder. If CURRENT says IN_PROGRESS, a prior customer view may still be on disk. Wait for the completed bundle ID. A different session, program version, engine or legend needs a fresh folder.

**Owner review.** Inspect the exceptions and verify the version first. The optional command below records a local acknowledgement of the exact report, including any disclosed exceptions. Replace both quoted placeholders. It performs no external delivery and provides no authentication of the person typing the name.

```sh
python3 run.py --out runs/demo --approve "Reviewer name" --bundle "ID printed by run.py"
```
