"""Constrained role decisions. The offline backend is a small supervised retriever."""
import json
import math
import re
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf8"))
ROLES = ROOT / "roles"

LENSES = {
    "timing": "A move before arrival does not establish a saving from faster routing. Check synchronized gateway stamps.",
    "fill": "A touch cannot establish a fill or queue position. Match the execution ID to a receipt.",
    "position": "Compare unmatched quantity with a position statement. A mark is insufficient for a realized close.",
    "charges": "Match the round-trip charge to the fee statement before releasing a net number.",
    "integrity": "Check execution IDs before aggregating. Keep one exact copy and quarantine conflicting copies.",
    "general": "Check the cash ledger first. Treat the quoted midpoint as a comparison price only."
}


def corpus(role):
    return json.loads((ROLES / role / "examples.json").read_text(encoding="utf8"))


def terms(text):
    stop = set("a an of the at to our did we how can is do from have".split())
    words = re.findall("[a-z0-9]+", text.lower())
    return {w for w in words if w not in stop}


def classify(text, samples):
    """One-nearest-document retrieval by inverse-document-frequency weighted cosine."""
    docs = [(label, terms(t)) for label, lines in samples.items() for t in lines]
    counts = Counter(w for _, doc in docs for w in doc)
    def weight(w):
        return (1 + math.log((1+len(docs))/(1+counts[w])))**2
    def norm(doc):
        return math.sqrt(sum(map(weight,doc))) or 1
    query = terms(text)
    best = {}
    for label, doc in docs:
        score = sum(weight(w) for w in sorted(query & doc)) / (norm(query)*norm(doc))
        best[label] = max(best.get(label, 0), score)
    ranked = sorted(best.items(), key=lambda v: (-v[1], v[0]))
    key, top = ranked[0]
    return key, round(top,4), round(top-ranked[1][1],4)


def infer(role, packet, options):
    """Optional bounded Codex model inference in an empty working directory."""
    schema = {"type":"object","additionalProperties":False,"required":["decisions"],
              "properties":{"decisions":{"type":"array","items":{"type":"object",
               "additionalProperties":False,"required":["id","choice"],"properties":{
                 "id":{"type":"string","enum":list(packet)},
                 "choice":{"type":"string","enum":list(options)}}}}}}
    folder = ROLES / role
    prompt = (folder/"prompt.txt").read_text(encoding="utf8") + "\n" + (folder/"SKILL.md").read_text(encoding="utf8")
    prompt += "\n" + json.dumps(dict(options=options,items=packet), ensure_ascii=True)
    with tempfile.TemporaryDirectory() as tmp:
        response = Path(tmp)/"decision.json"
        contract = Path(tmp)/"schema.json"
        contract.write_text(json.dumps(schema), encoding="utf8")
        proc = subprocess.run(["codex","exec","--ephemeral","--ignore-user-config",
                "--skip-git-repo-check","--sandbox","read-only","--output-schema",str(contract),
                "--output-last-message",str(response),"-"], input=prompt, text=True, cwd=tmp,
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=CONFIG["request_timeout_seconds"])
        if proc.returncode:
            err = proc.stderr.lower()
            reason = next((x for x in ("unauthorized","not logged in","connection","timeout",
                                       "network","rate limit","quota","model is not supported") if x in err),
                          "check CLI setup")
            raise RuntimeError("Codex failed at "+role+" ("+reason+"). No silent fallback.")
        answers = json.loads(response.read_text(encoding="utf8"))["decisions"]
    return validate(packet, options, answers)


def validate(packet, options, answers):
    out = {a["id"]:a["choice"] for a in answers}
    if set(out)!=set(packet) or len(answers)!=len(packet) or any(v not in options for v in out.values()):
        raise ValueError("Role output does not match its decision contract")
    return out


def map_labels(labels, engine, samples=None):
    data = samples or corpus("mapper")
    predictions, diagnostics = {}, {}
    for tag, text in labels.items():
        k, score, margin = classify(text, data)
        diagnostics[tag] = dict(nearest=k, similarity=score, gap=margin)
        predictions[tag] = k if score >= CONFIG["mapper_floor"] and margin >= CONFIG["mapper_margin"] else "unknown"
    if engine == "codex":
        predictions = infer("mapper", labels, dict(data,unknown=["unresolved"]))
    return predictions, diagnostics


def propose(cases, facts, engine):
    if engine == "codex":
        items = {c["id"]:dict(question=c["question"], status=facts[c["id"]]["status"],
                  finding=facts[c["id"]]["issue"], path=facts[c["id"]].get("signal",{}), rows=facts[c["id"]]["rows"]) for c in cases}
        return infer("analyst", items, LENSES)
    data = corpus("analyst")
    result = {}
    for c in cases:
        k, score, margin = classify(c["question"], data)
        result[c["id"]] = k if score >= .23 and margin >= .04 else "general"
    return result


def draft(fact, lens):
    if fact["net"] is None:
        message = fact["issue"] + ". Final net withheld."
    else:
        message = "Closed result " + fact["net"] + " tick-lots."
        if fact["issue"]:
            message += " " + fact["issue"] + "."
        elif fact["rows"]:
            move = fact["rows"][0]["value"]
            message += " Direction-adjusted midpoint change " + move + " tick-lots."
    if fact["duplicates"]:
        message += " Ignored exact repeats of " + ", ".join(fact["duplicates"]) + "."
    refs = [r["id"] for r in fact["events"]]
    return dict(lens=lens,text=message,focus=LENSES[lens],references=refs)
