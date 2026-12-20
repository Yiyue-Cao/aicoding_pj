# TickTrace

**Yiyue Cao** · Individual final project · AI Coding in Finance · Fudan FISF · Fall 2026

[Project report](docs/TickTrace.pdf) · [Interactive review](reports/index.html) · [Customer memo](reports/memo.md) · [Role contracts](docs/design.md) · [GitHub repository](https://github.com/Yiyue-Cao/aicoding_pj)

A futures desk buys one contract after a signal. Two seconds later the midpoint has risen four ticks, yet the account has lost two ticks. **Where did the six ticks go?**

TickTrace is a proposed post-trade review service for small quant teams. A desk supplies a question, a broker legend and an event packet after each session. Five roles return a reviewed execution breakdown, an exception queue and a machine-readable ledger. An owner decides which conclusions can be released. All data in this submission are synthetic.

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

A reviewer veto blocks the acknowledgement. Correctly disclosed missing evidence can remain open. No approval has been entered on behalf of the owner.

## What is in the submission

| Location | Contents |
|---|---|
| [docs/TickTrace.pdf](docs/TickTrace.pdf) | Four-page English report with the company brief, workflow, case results and validation. [Print source](docs/project-report.html) uses the adjacent SVG. |
| [docs/mandate.md](docs/mandate.md) and [docs/design.md](docs/design.md) | Initial acceptance criteria, full field dictionary, role permissions, handoffs, formulas and failure policy |
| [config.json](config.json) and [roles](roles/) | Release, thresholds, time limit, revision budget, role prompts, procedures and example banks |
| [examples](examples/) | Original eight cases, late update and alternate fee description. Rebuild the fictional inputs with `python3 -m tools.fixtures`. |
| [run.py](run.py) and [ticktrace/workflow.py](ticktrace/workflow.py) | Entry point, controller, checkpoints, case invalidation, manifests and approval |
| [ticktrace/agents.py](ticktrace/agents.py) and [specialists.py](ticktrace/specialists.py) | Local retrieval, constrained Codex calls, exact signed paths and editor priorities |
| [ledger.py](ticktrace/ledger.py) and [critic.py](ticktrace/critic.py) | Decimal accounting and independent rational cash checks, claim limits and revision routing |
| [render.py](ticktrace/render.py) and [web](web/) | Self-contained interactive dashboard, Markdown memo and CSV generation |
| [reports](reports/) | Customer deliverables, frozen packet, structured decisions and artifact manifest. In the CSV, net and unmatched size occur once per case. Each subsequent row represents another component. |
| [tests](tests/), [verify.py](verify.py) and [tools](tools/) | Automated tests, offline artifact verification, mapper comparison and recovery drill |
| [evidence](evidence/) | Test log, both engine traces, old mapper examples, revision comparison and recovery record |

## System design and verification

![Annotated control flow](docs/workflow.svg)

- [Validation notes](docs/validation.md) explain the test coverage, actual defects, interventions and limits of the results.
- To run the individual exercises, use `python3 -m unittest discover -s tests -v`, `python3 -m tools.evaluate` and `python3 -m tools.rehearse`. These write results to the terminal. No external API is called.
- All orders are isolated to a single instrument and one venue clock. Negative prices, rebates, interleaved positions, queue reconstruction and counterfactual executions are outside the prototype. There is no trading connection.

## AI use

Codex assisted with implementation, tests, interface design, documentation and packaging. At runtime the five model roles choose evidence interpretations, review limits and the next desk action. The controller performs all numerical calculations. The student owner is responsible for defining the customer need, deciding acceptable assumptions and approving any release.
