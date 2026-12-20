"""Bounded model turns with exact input replay and human-readable handoffs."""
import hashlib
import json
from .agents import infer, ROLES
from .ledger import require


def signature(role, tasks, tools):
    prompts = [(ROLES/role/f).read_text(encoding="utf8") for f in ("prompt.txt","SKILL.md")]
    payload = json.dumps([role,prompts,tasks,tools],sort_keys=True,ensure_ascii=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def pick(choice, tool, message):
    return dict(choice=choice,tool=tool,handoff=message)


class Board:
    def __init__(self, engine, state, emit, tape=None):
        self.engine = engine
        self.calls = state.setdefault("calls", [])
        self.emit = emit
        self.tape = tape

    def ask(self, role, jobs, tools, local):
        """Resolve one batch. Offline replay cannot answer a changed question."""
        key = signature(role,jobs,tools)
        self.emit("dispatch",role=role,ids=list(jobs))
        if self.engine == "local":
            raw = local
        elif self.engine == "replay":
            n = len(self.calls)
            require(n<len(self.tape),"No recorded turn. Use local or codex for new evidence")
            saved = self.tape[n]
            require(saved["request"]==key and saved["role"]==role,"Replay mismatch. Use the original packet and prompts")
            raw = saved["answers"]
        else:
            raw = infer(role,jobs,tools)
        require(set(raw)==set(jobs),"Decision IDs changed")
        for i,row in raw.items():
            require(isinstance(row,dict) and set(row)=={"choice","tool","handoff"} and
                    all(isinstance(v,str) and v.strip() for v in row.values()) and len(row["handoff"])<=500,
                    "Malformed role output")
        answers = {}
        for i,r in raw.items():
            valid = r["choice"] in jobs[i]["choices"] and r["tool"] in jobs[i]["tools"]
            answers[i] = dict(r if valid else local[i],fallback=not valid)
            # Invalid primary sources are quarantined, never silently classified.
            if not valid and role=="mapper":
                answers[i] = dict(pick("unknown","identity","Ask the owner to resolve this label."),fallback=True)
            if not valid and role=="critic":
                answers[i] = dict(pick("hold","escalate","Review response outside the permitted scope."),fallback=True)
        self.calls.append(dict(role=role,request=key,answers=raw))
        self.emit("decision",role=role,answers=answers)
        return answers


def step(role, decision, result, refs, target, **extra):
    return dict(role=role,choice=decision["choice"],tool=decision["tool"],message=decision["handoff"],
                result=result,refs=list(dict.fromkeys(refs)),target=target,
                fallback=decision.get("fallback",False),**extra)
