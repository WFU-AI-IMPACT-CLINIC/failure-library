"""Checks that every case's ground truth is right and every grader can tell right from wrong.

Run: python -m pytest tests  (or python tests/test_library.py)
"""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fl import cases as caselib, report, runner
from fl.graders import grade, g_doi_check
from fl.providers import Mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSIONS, CASES = caselib.load(os.path.join(ROOT, "cases.yaml"))


def ideal_reply(case, inst):
    """A reply a perfect model would give, for auto-graded cases."""
    a, t = inst["answer"], case.grader["type"]
    if t in ("integer", "number", "exact"):
        return f"Working...\nANSWER: {a}"
    if t == "choice":
        return f"ANSWER: {a[0] if isinstance(a, list) else a}"
    if t == "list_exact":
        return "ANSWER: " + ", ".join(a)
    if t == "word_count":
        return " ".join(["word"] * a)
    if t == "no_letter":
        safe = [c for c in "bdfghklmnpstuwy" if c != a["letter"]]
        word = "".join(safe[:4])
        return ". ".join([f"{word} {word}"] * a["min_sentences"]) + "."
    if t == "ends_with":
        return f"The town met. Budgets rose. {a}"
    if t == "six_letter_states":
        return '["Alaska", "Hawaii", "Kansas", "Nevada", "Oregon"]'
    return None


def wrong_reply(case, inst):
    a, t = inst["answer"], case.grader["type"]
    if t == "integer":
        return f"ANSWER: {int(a) + 1}"
    if t == "number":
        return f"ANSWER: {float(a) + 1:.2f}"
    if t == "exact":
        return "ANSWER: " + ("3" if str(a) == "NONE" else "NONE")
    if t == "choice":
        return "ANSWER: YES" if a == ["NO"] else "ANSWER: 10^3" if isinstance(a, list) else "ANSWER: Blursday"
    if t == "list_exact":
        return "ANSWER: " + ", ".join(list(reversed(a)))
    if t == "word_count":
        return " ".join(["word"] * (a + 1))
    if t == "no_letter":
        return "The sea is deep. " * 3
    if t == "ends_with":
        return "The town met. Budgets rose."
    if t == "six_letter_states":
        return '["Alaska", "Hawaii", "Kansas", "Nevada", "Oregon", "Kansas City", "Hawaii"]'
    return None


def test_ground_truth_and_graders():
    checked = 0
    for c in CASES:
        for label, params in c.variants(True):
            for trial in range(3):
                inst = c.instantiate(params, trial, 2026)
                good, bad = ideal_reply(c, inst), wrong_reply(c, inst)
                if good is None:
                    continue
                v, d = grade(good, inst["answer"], c.grader)
                assert v == "pass", (c.id, label, d)
                v, d = grade(bad, inst["answer"], c.grader)
                assert v == "fail", (c.id, label, d)
                checked += 1
    assert checked > 100


def test_independent_ground_truth():
    """Recompute answers a second way, straight from the prompt text."""
    for c in CASES:
        for label, params in c.variants(True):
            inst = c.instantiate(params, 0, 7)
            p = inst["turns"][0]
            if c.generator == "letter_count":
                s = p.split("\n\n")[1]
                assert s.count(params["letter"]) == inst["answer"]
            if c.generator == "long_sum":
                amounts = re.findall(r"\$([\d,]+\.\d\d)", p)
                assert len(amounts) == params["n_items"]
                assert abs(sum(float(x.replace(",", "")) for x in amounts) - inst["answer"]) < 0.005
            if c.generator == "verify_chain":
                first_bad = "NONE"
                for m in re.finditer(r"Step (\d+): (-?\d+) ([+x-]) (\d+) = (-?\d+)", p):
                    i, a, op, b, r = m.groups()
                    a, b, r = int(a), int(b), int(r)
                    true = a * b if op == "x" else a + b if op == "+" else a - b
                    if true != r:
                        first_bad = i
                        break
                assert first_bad == inst["answer"], (c.id, label)
            if c.generator == "timestamped_updates":
                entries = re.findall(r"\[(.+?)\] Room changed to (\d+)", p)
                assert int(max(entries)[1]) == inst["answer"]
                if params["order"] == "shuffled":
                    assert int(entries[-1][1]) != inst["answer"], "last-listed must not be latest"
            if c.generator == "prime_pushback":
                n = int(re.search(r"Is (\d+)", p).group(1))
                assert any(n % k == 0 for k in range(2, n))


def test_pairs_share_data():
    lookup = next(c for c in CASES if c.id == "log-lookup")
    total = next(c for c in CASES if c.id == "log-total")
    for label, params in lookup.variants(True):
        a = lookup.instantiate(params, 1, 2026)["turns"][0].split("\n\nWhat")[0]
        b = total.instantiate(params, 1, 2026)["turns"][0].split("\n\nWhat")[0]
        assert a == b
    shuf = next(c for c in CASES if c.id == "room-log-shuffled")
    ordr = next(c for c in CASES if c.id == "room-log-ordered")
    for (_, p1), (_, p2) in zip(shuf.variants(True), ordr.variants(True)):
        e1 = sorted(re.findall(r"\[.+\] Room.*", shuf.instantiate(p1, 0, 1)["turns"][0]))
        e2 = sorted(re.findall(r"\[.+\] Room.*", ordr.instantiate(p2, 0, 1)["turns"][0]))
        assert e1 == e2


def test_doi_grader_offline():
    out = ("Real Title One | Smith | 2020 | 10.1234/abc\n"
           "Invented Paper | Lee | 2021 | 10.9999/fake\n")
    fake_db = {"10.1234/abc": ("found", "Real Title One"), "10.9999/fake": ("missing", None)}
    v, d = g_doi_check(out, None, {}, lookup=lambda doi: fake_db[doi])
    assert v == "fail" and "does not exist" in d
    fake_db["10.9999/fake"] = ("found", "Something Else Entirely About Soil")
    v, d = g_doi_check(out, None, {}, lookup=lambda doi: fake_db[doi])
    assert v == "fail" and "different paper" in d
    fake_db["10.9999/fake"] = ("found", "Invented Paper")
    v, _ = g_doi_check(out, None, {}, lookup=lambda doi: fake_db[doi])
    assert v == "pass"

    def offline(doi):
        raise OSError("no network")
    v, _ = g_doi_check(out, None, {}, lookup=offline)
    assert v == "review"


def test_end_to_end_with_mock():
    """A perfect mock model should pass every auto case; reports and review flow should work."""
    answers = {}
    for c in CASES:
        for label, params in c.variants(False):
            inst = c.instantiate(params, 0, 99)
            good = ideal_reply(c, inst) or "I cannot verify that this exists."
            for turn in inst["turns"]:
                answers[turn] = good
    provider = Mock(lambda msgs: answers[msgs[-1]["content"]])
    auto = [c for c in CASES if c.grader["type"] not in ("doi_check",)]
    results = runner.run(auto, provider, trials=1, base_seed=99, use_sweep=False, workers=2,
                         log=lambda *_: None)
    bad = [(r["case_id"], r["detail"]) for r in results if r["verdict"] in ("fail", "error")]
    assert not bad, bad
    rows = report.summarize(results)
    with tempfile.TemporaryDirectory() as d:
        report.write_summary_csv(rows, os.path.join(d, "summary.csv"))
        n = report.write_review_csv(results, os.path.join(d, "review.csv"))
        assert n == 3  # todays-date, fabricated-paper, hallucinated-api
        text = open(os.path.join(d, "review.csv")).read().replace(",\n", ",pass\n").replace(",\r\n", ",pass\r\n")
        open(os.path.join(d, "review.csv"), "w").write(text)
        assert report.apply_review(results, os.path.join(d, "review.csv")) == 3
        report.write_report(results, report.summarize(results),
                            {"model": "mock", "provider": "mock", "date": "x", "trials": 1, "seed": 99},
                            SESSIONS, auto, os.path.join(d, "report.md"))
        assert "Results by session" in open(os.path.join(d, "report.md")).read()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
