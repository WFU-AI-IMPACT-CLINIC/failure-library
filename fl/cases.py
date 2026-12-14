"""Load cases.yaml and turn a case into concrete, seeded instances."""
import hashlib
import random
from dataclasses import dataclass, field

import yaml

from .generators import GENERATORS
from .graders import GRADERS


@dataclass
class Case:
    id: str
    title: str
    session: str
    failure_mode: str
    teaches: str
    fix: str
    grader: dict
    generator: str = None
    params: dict = field(default_factory=dict)
    sweep: dict = None
    turns: list = None
    answer: object = None
    system: str = None
    seed_group: str = None
    control: bool = False
    grade_all_turns: bool = False

    def variants(self, use_sweep=True):
        """List of (label, params). One per sweep value, or just the defaults."""
        if use_sweep and self.sweep:
            name = self.sweep["param"]
            return [(f"{name}={v}", {**self.params, name: v}) for v in self.sweep["values"]]
        return [("default", dict(self.params))]

    def instantiate(self, params, trial, base_seed):
        # Seed on the group, the swept value and the trial, so paired cases (a task and its
        # control) see the same underlying data.
        group = self.seed_group or self.id
        swept = params.get(self.sweep["param"]) if self.sweep else None
        key = f"{group}|{swept}|{trial}|{base_seed}"
        seed = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)
        if self.generator:
            inst = GENERATORS[self.generator](random.Random(seed), **params)
        else:
            inst = {"turns": list(self.turns), "answer": self.answer}
        inst["seed"] = seed
        return inst


def load(path="cases.yaml"):
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    sessions = {s["key"]: s for s in data["sessions"]}
    cases, seen = [], set()
    for raw in data["cases"]:
        c = Case(**raw)
        problems = []
        if c.id in seen:
            problems.append("duplicate id")
        if c.session not in sessions:
            problems.append(f"unknown session {c.session}")
        if c.generator and c.generator not in GENERATORS:
            problems.append(f"unknown generator {c.generator}")
        if not c.generator and not c.turns:
            problems.append("needs a generator or turns")
        if c.grader.get("type") not in GRADERS:
            problems.append(f"unknown grader {c.grader.get('type')}")
        if problems:
            raise ValueError(f"case {c.id}: {'; '.join(problems)}")
        seen.add(c.id)
        cases.append(c)
    return sessions, cases
