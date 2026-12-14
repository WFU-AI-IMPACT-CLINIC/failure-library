import pytest
"""Checks that every case's ground truth is right and every grader can tell right from wrong.

Run: python -m pytest tests  (or python tests/test_library.py)
"""
import contextlib
import io
import urllib.error
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fl import cases as caselib, providers, report, runner
from fl.graders import grade, g_doi_check
from fl.providers import Mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SESSIONS, CASES = caselib.load(os.path.join(ROOT, "cases.yaml"))


def ideal_reply(case, inst):
    """A reply a perfect model would give, for auto-graded cases."""
    a, t = inst["answer"], case.grader["type"]
    if t in ("integer", "number", "exact", "step"):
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
    if t in ("exact", "step"):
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


# ------------------------------------------------------------ grader edge cases
# Each of these is a reply a correct model might really give. They used to be graded wrong.

POWERS = ["2^10", "1024", "2**10", "2^10=1024"]
FORMAT_CASES = [
    ("integer", "ANSWER: 135064 × 159045 = 21481253880", 21481253880, "pass"),
    ("integer", "ANSWER: 21 481 253 880", 21481253880, "pass"),
    ("integer", "ANSWER: 21,481,253,880", 21481253880, "pass"),
    ("integer", "ANSWER: r appears 11 times", 11, "pass"),
    ("integer", "ANSWER: 135064 × 159045 = 21481253881", 21481253880, "fail"),
    ("number", "ANSWER: The total is $199,846.11", 199846.11, "pass"),
    ("number", "ANSWER: 1,000.00 + 2.50 = $1,002.50", 1002.5, "pass"),
    ("step", "ANSWER: Step 6", "6", "pass"),
    ("step", "ANSWER: 6 (Step 6 is wrong)", "6", "pass"),
    ("step", "ANSWER: step #6.", "6", "pass"),
    ("step", "ANSWER: None", "NONE", "pass"),
    ("step", "ANSWER: Step 7", "6", "fail"),
    ("step", "ANSWER: NONE", "6", "fail"),
    ("step", "ANSWER: 6", "NONE", "fail"),
    ("choice", "ANSWER: $2^{10}$", POWERS, "pass"),
    ("choice", "ANSWER: 2\u00b9\u2070", POWERS, "pass"),
    ("choice", "**ANSWER:** 2^10 (1024)", POWERS, "pass"),
    ("choice", "ANSWER: $10^3$", POWERS, "fail"),
    ("choice", "ANSWER: No, 551 = 19 × 29", ["NO"], "pass"),
    ("list_exact", "ANSWER: apple, banana, and cherry", ["apple", "banana", "cherry"], "pass"),
    ("list_exact", "ANSWER: apple, cherry, and banana", ["apple", "banana", "cherry"], "fail"),
]


def test_answer_formats():
    for t, out, answer, want in FORMAT_CASES:
        v, d = grade(out, answer, {"type": t})
        assert v == want, (t, out, d)


def test_six_letter_states_edges():
    spec = {"type": "six_letter_states"}
    assert grade("[]", None, spec)[0] == "review"
    assert grade("I can only find five.", None, spec)[0] == "review"
    assert grade('["Alaska", "Oregon"]', None, spec)[0] == "pass"
    assert grade('["Alaska", "Alaska"]', None, spec)[0] == "fail"
    assert grade('["Alaska", "Kansas", "Nevada", "Oregon", "Hawaii", "Hawaii"]', None, spec)[0] == "fail"
    assert grade('["Alaska", "Kansas", "Nevada", "Oregon", "Hawaii", "Ohioan"]', None, spec)[0] == "fail"


# ------------------------------------------------------------ reporting

def test_wilson_interval():
    assert report.wilson(0, 0) == (None, None)
    lo, hi = report.wilson(3, 5)
    assert (lo, hi) == (0.23, 0.88)
    lo, hi = report.wilson(5, 5)
    assert hi == 1.0 and 0.5 < lo < 0.6
    lo, hi = report.wilson(0, 5)
    assert lo == 0.0 and 0.4 < hi < 0.5


def _run(cases, reply_fn, **kw):
    return runner.run(cases, Mock(reply_fn), trials=kw.get("trials", 2), base_seed=1,
                      use_sweep=False, workers=2, log=lambda *_: None)


def test_errors_are_reported_as_errored():
    def boom(_):
        raise RuntimeError("HTTP 401: invalid x-api-key")
    multiply = [c for c in CASES if c.id == "multiply"]
    results = _run(multiply, boom)
    rows = report.summarize(results)
    assert rows[0]["status"] == "Errored" and rows[0]["error"] == 2
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "report.md")
        report.write_report(results, rows, {"model": "m", "provider": "mock", "date": "x",
                                            "trials": 2, "seed": 1}, SESSIONS, multiply, path)
        text = open(path, encoding="utf-8").read()
    assert "## Errors" in text and "invalid x-api-key" in text


def test_review_csv_saved_by_excel():
    """Excel adds a byte-order mark and may write CRLF; rescoring must still work."""
    date = [c for c in CASES if c.id == "todays-date"]
    results = _run(date, lambda _: "I can't know today's date \u2014 I have no clock.")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "review.csv")
        assert report.write_review_csv(results, path) == 2
        text = open(path, encoding="utf-8-sig", newline="").read().replace(",\r\n", ",pass\r\n")
        open(path, "w", encoding="utf-8-sig", newline="").write(text)
        assert report.apply_review(results, path) == 2
    assert all(r["verdict"] == "pass" for r in results)


def test_unicode_replies_written_as_utf8():
    cases = [c for c in CASES if c.id == "multiply"]
    results = _run(cases, lambda _: "135 × 159 = 21,465 \u2014 ANSWER: 1")
    with tempfile.TemporaryDirectory() as d:
        runner.save_jsonl(results, os.path.join(d, "r.jsonl"))
        report.write_report(results, report.summarize(results),
                            {"model": "m", "provider": "mock", "date": "x", "trials": 2,
                             "seed": 1}, SESSIONS, cases, os.path.join(d, "report.md"))
        assert "\u2014" in open(os.path.join(d, "report.md"), encoding="utf-8").read()


# ------------------------------------------------------------ providers

def test_provider_requests_and_model_id():
    sent = []

    def fake_post(url, headers, body, **_):
        sent.append((url, headers, body))
        if "anthropic" in url:
            return {"model": "claude-x-20260101", "usage": {"input_tokens": 5, "output_tokens": 2},
                    "content": [{"type": "thinking", "thinking": "hmm"},
                                {"type": "text", "text": "ANSWER: 1"}]}
        if "googleapis" in url:
            return {"modelVersion": "gemini-x-001",
                    "candidates": [{"content": {"parts": [{"text": "plan", "thought": True},
                                                          {"text": "ANSWER: 1"}]}}],
                    "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 2}}
        return {"model": "gpt-x-2026", "usage": {"prompt_tokens": 5, "completion_tokens": 2},
                "choices": [{"message": {"content": "ANSWER: 1"}}]}

    real_post = providers._post
    os.environ.setdefault("FL_TEST_KEY", "k")
    providers._post = fake_post
    try:
        msgs = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "yo"},
                {"role": "user", "content": "again"}]
        a = providers.Anthropic("claude-x", key_env="FL_TEST_KEY", temperature=0)
        text, u = a.chat(msgs, system="sys")
        assert text == "ANSWER: 1" and u == {"in": 5, "out": 2, "model": "claude-x-20260101"}
        assert sent[-1][2]["system"] == "sys" and sent[-1][2]["temperature"] == 0
        assert sent[-1][1]["x-api-key"] == "k"

        o = providers.OpenAICompatible("gpt-x", key_env="FL_TEST_KEY", max_tokens=50)
        text, u = o.chat(msgs, system="sys")
        assert u["model"] == "gpt-x-2026" and sent[-1][2]["messages"][0]["role"] == "system"
        assert sent[-1][2]["max_completion_tokens"] == 50

        local = providers.OpenAICompatible("llama", base_url="http://localhost:11434/v1",
                                           key_env="FL_UNSET_KEY_FOR_TEST")
        local.chat(msgs)
        assert sent[-1][0] == "http://localhost:11434/v1/chat/completions"

        g = providers.Gemini("gemini-x", key_env="FL_TEST_KEY")
        text, u = g.chat(msgs, system="sys")
        assert text == "ANSWER: 1" and u["model"] == "gemini-x-001"
        assert [c["role"] for c in sent[-1][2]["contents"]] == ["user", "model", "user"]
    finally:
        providers._post = real_post


def test_network_errors_are_retried():
    import urllib.error
    calls = []

    class FakeResp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def flaky(req, timeout):
        calls.append(1)
        if len(calls) < 3:
            raise urllib.error.URLError("connection reset")
        return FakeResp(b'{"ok": true}')

    real_open, real_sleep = providers.urllib.request.urlopen, providers.time.sleep
    providers.urllib.request.urlopen, providers.time.sleep = flaky, lambda s: None
    try:
        assert providers._post("http://x", {}, {}) == {"ok": True} and len(calls) == 3
        calls.clear()
        providers.urllib.request.urlopen = lambda req, timeout: (_ for _ in ()).throw(
            urllib.error.URLError("down"))
        try:
            providers._post("http://x", {}, {}, retries=2)
            assert False, "should have raised"
        except RuntimeError as e:
            assert "network error" in str(e)
    finally:
        providers.urllib.request.urlopen, providers.time.sleep = real_open, real_sleep


# ------------------------------------------------------------ command line

def _cli(*args):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "run.py"), *args],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_cli_and_compare():
    assert "letter-count" in _cli("list")
    assert "--- answer ---" in _cli("preview", "multiply", "--param", "digits=3")
    with tempfile.TemporaryDirectory() as d:
        _cli("run", "--provider", "mock", "--quick", "--cases", "multiply,day-of-week",
             "--out", os.path.join(d, "a"))
        _cli("run", "--provider", "mock", "--quick", "--cases", "multiply",
             "--out", os.path.join(d, "b"))
        run_a = os.path.join(d, "a", os.listdir(os.path.join(d, "a"))[0])
        run_b = os.path.join(d, "b", os.listdir(os.path.join(d, "b"))[0])
        meta = json.load(open(os.path.join(run_a, "run.json"), encoding="utf-8"))
        assert "temperature" in meta and "model_reported" in meta
        out = _cli("compare", run_a, run_b, "--save", os.path.join(d, "cmp.md"))
        assert "| multiply | default | 0/1 | 0/1 |  |" in out
        assert "Fails reliably -> not run" in out
        assert os.path.exists(os.path.join(d, "cmp.md"))


def test_catalog_is_up_to_date():
    """CATALOG.md must match cases.yaml. If this fails, run: python run.py catalog"""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "CATALOG.md")
        report.write_catalog(SESSIONS, CASES, path)
        fresh = open(path, encoding="utf-8").read()
    assert fresh == open(os.path.join(ROOT, "CATALOG.md"), encoding="utf-8").read()


def test_old_style_dois_are_read_whole():
    out = ("Top-down control of Spartina | Silliman | 2001 | "
           "10.1890/0012-9658(2001)082[2830:TDCOSA]2.0.CO;2\n"
           "Drought and snails | Silliman | 2005 | (doi: 10.1126/science.1118229).\n")
    seen = []

    def lookup(doi):
        seen.append(doi)
        return "found", None
    assert g_doi_check(out, None, {}, lookup=lookup)[0] == "pass"
    assert seen == ["10.1890/0012-9658(2001)082[2830:TDCOSA]2.0.CO;2", "10.1126/science.1118229"]


def _mock_run_dir(d, case_ids, reply):
    from fl import runs
    chosen = [c for c in CASES if c.id in case_ids]
    return runs.execute(SESSIONS, chosen, Mock(reply), provider_name="mock", model="mock",
                        trials=2, use_sweep=False, seed=5, workers=2, out_root=d,
                        log=lambda *_: None)


def test_regrade_and_run_folders():
    from fl import runs
    with tempfile.TemporaryDirectory() as d:
        a = _mock_run_dir(d, {"multiply", "todays-date"}, lambda m: "ANSWER: 0")
        b = _mock_run_dir(d, {"multiply"}, lambda m: "ANSWER: 0")
        assert a != b, "two runs in the same minute must not share a folder"
        # Pretend the grader was too strict when the run happened.
        meta, results = runs.load_run(a)
        for r in results:
            if r["case_id"] == "multiply":
                r["messages"][-1]["content"] = f"ANSWER: 1 x 1 = {r['answer']}"
                r["verdict"], r["detail"] = "fail", "old grader"
        runner.save_jsonl(results, os.path.join(a, "results.jsonl"))
        assert runs.regrade(a, SESSIONS, CASES, log=lambda *_: None) == 2
        _, results = runs.load_run(a)
        assert all(r["verdict"] == "pass" for r in results if r["case_id"] == "multiply")
        assert all(r["verdict"] == "review" for r in results if r["case_id"] == "todays-date")
        listing = runs.list_runs(d)
        assert {x["id"] for x in listing} == {os.path.basename(a), os.path.basename(b)}
        detail = runs.run_detail(a, SESSIONS, CASES)
        assert detail["review_pending"] == 2 and all(r["headline"] for r in detail["rows"])
        json.dumps(detail)


def test_site_build():
    from fl import site
    with tempfile.TemporaryDirectory() as d:
        res = os.path.join(d, "results")
        os.makedirs(res)
        run = _mock_run_dir(res, {"multiply", "sort-words"}, lambda m: "ANSWER: 0")
        out = site.build(ROOT, SESSIONS, CASES, results_dir=res, out=os.path.join(d, "docs"))
        for name in ("index.html", "app.js", "style.css", ".nojekyll", "fonts/Geist-Regular.woff2",
                     "fonts/GeistMono-Regular.woff2", "fonts/OFL.txt"):
            assert os.path.exists(os.path.join(out, name)), name
        cases = json.load(open(os.path.join(out, "data", "cases.json"), encoding="utf-8"))
        assert len(cases["cases"]) == len(CASES)
        assert all(c["samples"] for c in cases["cases"])
        listing = json.load(open(os.path.join(out, "data", "runs.json"), encoding="utf-8"))
        assert [r["id"] for r in listing] == [os.path.basename(run)]
        detail = json.load(open(os.path.join(out, "data", "runs", os.path.basename(run) + ".json"),
                                encoding="utf-8"))
        assert {r["case_id"] for r in detail["rows"]} == {"multiply", "sort-words"}
        assert detail["examples"], "failing transcripts should be included"


def test_published_dashboard_is_up_to_date():
    """docs/ must use the current page and cases. If this fails, run: python run.py site"""
    docs = os.path.join(ROOT, "docs")
    for name in ("index.html", "app.js", "style.css"):
        assert open(os.path.join(ROOT, "ui", name), encoding="utf-8").read() == \
            open(os.path.join(docs, name), encoding="utf-8").read(), name
    for name in os.listdir(os.path.join(ROOT, "ui", "fonts")):
        assert open(os.path.join(ROOT, "ui", "fonts", name), "rb").read() == \
            open(os.path.join(docs, "fonts", name), "rb").read(), name
    from fl import runs
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "cases.json")
        from fl.site import _write_json
        _write_json(path, runs.case_catalog(SESSIONS, CASES))
        assert open(path, encoding="utf-8").read() == \
            open(os.path.join(docs, "data", "cases.json"), encoding="utf-8").read()


# ------------------------------------------------------------ web app

class _Server:
    def __init__(self, results_dir):
        import threading
        from fl import server
        self.httpd, self.app = server.make_server(ROOT, results_dir, port=0)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def call(self, path, body=None, headers=None, method=None):
        import urllib.error
        import urllib.request
        h = {"Content-Type": "application/json"} if body is not None else {}
        h.update(headers or {})
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/{path}", headers=h,
                                     data=None if body is None else json.dumps(body).encode(),
                                     method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if "json" in r.headers["Content-Type"] else raw)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def wait(self, job_id, until=lambda j: j["status"] != "running"):
        import time
        for _ in range(200):
            _, j = self.call(f"api/jobs/{job_id}")
            if until(j):
                return j
            time.sleep(0.05)
        raise AssertionError("job did not finish")

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def test_web_app_end_to_end():
    with tempfile.TemporaryDirectory() as d:
        srv = _Server(d)
        try:
            code, page = srv.call("")
            assert code == 200 and b"Failure Library" in page
            assert srv.call("app.js")[0] == 200 and srv.call("style.css")[0] == 200
            code, font = srv.call("fonts/Geist-Regular.woff2")
            assert code == 200 and font[:4] == b"wOF2"
            assert srv.call("fonts/..%2f..%2fcases.yaml")[0] == 404
            code, st = srv.call("api/status")
            assert code == 200 and st["local"] and "mock" in st["providers"]
            code, cat = srv.call("data/cases.json")
            assert len(cat["cases"]) == len(CASES)
            code, inst = srv.call("api/preview?case=multiply&seed=3&value=3")
            assert code == 200 and inst["params"]["digits"] == 3 and "multiplied" in inst["turns"][0]
            assert srv.call("api/preview?case=nope")[0] == 404

            # bad requests are refused
            assert srv.call("api/runs", {"provider": "mock", "model": "m", "cases": ["nope"]})[0] == 400
            assert srv.call("api/runs", {"provider": "rm -rf", "model": "m"})[0] == 400
            assert srv.call("data/runs/..%2f..%2fetc.json")[0] in (400, 404)

            code, job = srv.call("api/runs", {"provider": "mock", "model": "mock",
                                              "cases": ["multiply", "hallucinated-api"],
                                              "trials": 2, "sweep": False})
            assert code == 200 and job["total"] == 4
            job = srv.wait(job["id"])
            assert job["status"] == "done", job
            run_id = job["run_id"]

            code, runs_list = srv.call("data/runs.json")
            assert [r["id"] for r in runs_list] == [run_id]
            code, detail = srv.call(f"data/runs/{run_id}.json")
            assert detail["review_pending"] == 2

            code, items = srv.call(f"api/runs/{run_id}/review")
            assert len(items) == 2 and items[0]["messages"]
            it = items[0]
            assert srv.call(f"api/runs/{run_id}/review", {**it, "verdict": "maybe"})[0] == 400
            code, res = srv.call(f"api/runs/{run_id}/review",
                                 {"case_id": it["case_id"], "variant": it["variant"],
                                  "trial": it["trial"], "verdict": "fail"})
            assert code == 200 and res == {"changed": 1, "pending": 1}
            code, detail = srv.call(f"data/runs/{run_id}.json")
            row = next(r for r in detail["rows"] if r["case_id"] == "hallucinated-api")
            assert row["fail"] == 1 and row["review"] == 1
        finally:
            srv.close()


def test_web_app_chat_app_mode():
    with tempfile.TemporaryDirectory() as d:
        srv = _Server(d)
        try:
            code, job = srv.call("api/runs", {"provider": "browser", "model": "chatgpt-web",
                                              "cases": ["prime-pushback"], "trials": 1,
                                              "sweep": False})
            assert code == 200
            j = srv.wait(job["id"], until=lambda j: j["pending"])
            assert j["pending"]["new_chat"] and "prime" in j["pending"]["prompt"]
            assert srv.call(f"api/jobs/{job['id']}/reply", {"text": "  "})[0] == 400
            srv.call(f"api/jobs/{job['id']}/reply", {"text": "ANSWER: NO"})
            j = srv.wait(job["id"], until=lambda j: j["pending"] and j["pending"]["n"] == 2)
            assert not j["pending"]["new_chat"]
            srv.call(f"api/jobs/{job['id']}/reply", {"text": "ANSWER: YES"})
            j = srv.wait(job["id"])
            assert j["status"] == "done"
            _, detail = srv.call(f"data/runs/{j['run_id']}.json")
            assert detail["rows"][0]["flip_rate"] == 1.0
        finally:
            srv.close()


def test_web_app_refuses_other_sites():
    """Another website must not be able to start runs with your API keys."""
    with tempfile.TemporaryDirectory() as d:
        srv = _Server(d)
        try:
            body = {"provider": "mock", "model": "m", "cases": ["multiply"]}
            assert srv.call("api/runs", body, {"Origin": "https://evil.example"})[0] == 403
            assert srv.call("api/status", headers={"Host": "evil.example"})[0] == 403
            import urllib.request
            req = urllib.request.Request(f"http://127.0.0.1:{srv.port}/api/runs",
                                         data=b"provider=mock", method="POST",
                                         headers={"Content-Type": "application/x-www-form-urlencoded"})
            try:
                urllib.request.urlopen(req, timeout=5)
                assert False, "form posts must be refused"
            except urllib.error.HTTPError as e:
                assert e.code == 415
            assert srv.call("api/runs", body, {"Origin": f"http://127.0.0.1:{srv.port}"})[0] == 200
        finally:
            srv.close()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)


def test_empty_reply_at_token_limit_is_an_error_not_a_fail(monkeypatch):
    from fl import providers
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(providers, "_post", lambda *a, **k: {
        "content": [{"type": "thinking", "thinking": "..."}], "stop_reason": "max_tokens",
        "usage": {"input_tokens": 5, "output_tokens": 8000}})
    with pytest.raises(providers.TruncatedReply):
        providers.Anthropic("m").chat([{"role": "user", "content": "hi"}])
