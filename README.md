# AI Coding Final project

**27E Yiyue Cao曹轶玥** 

[Project report](docs/TickTrace.pdf) · [Interactive review](reports/index.html) · [Customer memo](reports/memo.md) · [Role contracts](docs/design.md) · [GitHub repository](https://github.com/Yiyue-Cao/aicoding_pj)

A futures desk buys one contract after a signal. Two seconds later the midpoint has risen four ticks, yet the account has lost two ticks. **Where did the six ticks go?**

My project is a proposed post-trade review service for small quant teams. A desk supplies a question, a broker legend and an event packet after each session. Five roles return a reviewed execution breakdown, an exception queue and a machine-readable ledger. An owner decides which conclusions can be released. All data in this submission are synthetic.

## Start here

1. Open **reports/index.html** in a browser from the extracted folder. It needs no server. Select **TR-01**, then **Before arrival** to highlight the five records behind the three-tick adjustment. Compare **TR-02**, where a missing quote prevents that split.
2. Select **TR-03**. The midpoint path is observable. A last-price touch alone cannot confirm an exit, so final net stays blank. Filter to **HOLD** for the conflicting receipt in **TR-08**.
3. From the folder that contains this README, run the commands below. The first rechecks the submission in temporary storage. The second creates a new local review in `runs/demo/`.

```sh
python3 verify.py
python3 run.py
```

Open `runs/demo/index.html`. The expected subtotal is **+4.5 tick-lots from four of eight cases**. A tick-lot is one minimum price change on one contract. The subtotal excludes unresolved trades. Select a new output directory for a different session, or use `python3 run.py --resume` to repeat this one.

### Dependencies

- Offline mode needs Python 3.9 or later, its standard library, a writable output directory and a modern browser with JavaScript. No package installation, model account, data download or API key is needed for the offline review. Tested with Python 3.9.6. On Windows use `py -3` instead of `python3`.
- Git is only needed to inspect history. Use `git log --oneline --reverse` from the extracted project root. The submission includes its complete local Git history. The remote also contains the earlier course workspace history.
- The optional live model mode uses an authenticated Codex CLI with network access. The captured run used CLI 0.169.0. The account is external to the project. No credentials are distributed.

### Two ways to run the team

**Recorded model run.** The files in [reports](reports/) come from the five-role Codex run. [The recorded decisions](evidence/model-run.jsonl) show the classifications, observations, issue lenses, review verdicts and editorial priority. The offline verifier rerenders the three customer views from those saved decisions and checks the original digests.

**Local execution.** The default engine classifies descriptions and questions with weighted examples, selects supported price observations by policy, independently recomputes cash flows and prioritizes exceptions. This allows a reviewer to reproduce the financial conclusions without a model service. The two engines can highlight different observations. Their cash results and accounting scope match on this packet.

To run fresh model inference on the supplied synthetic session with a signed-in CLI, use a new folder.

```sh
python3 run.py --engine codex --out runs/model
```

This transmits role prompts and synthetic task data to the configured model service. Keep confidential records out of this demo. Each role receives a constrained JSON task in a separate ephemeral read-only session. The model chooses from an approved vocabulary. Python binds each numeric statement to checked records. A failed model call stops at the last saved stage. Repeat the same command with `--resume` to continue. No silent change of engine occurs.

## Repeatable review and recovery

Use these commands once with a fresh `runs/drill` directory. They simulate a pause after drafting, resume the review, add a late receipt and repeat the same packet.

```sh
python3 run.py --out runs/drill --pause-after draft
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


