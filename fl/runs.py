"""Running, saving, rescoring and reading runs. Shared by the command line and the web app."""
import datetime
import json
import os
import re

from . import report, runner
from .providers import PROVIDERS

KEY_ENVS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY",
            "gemini": "GEMINI_API_KEY"}
RUN_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def select(cases, case_ids=None, sessions=None):
    """Filter cases by id and/or session. Raises ValueError on unknown ids."""
    if case_ids:
        want = set(case_ids)
        missing = want - {c.id for c in cases}
        if missing:
            raise ValueError(f"Unknown case ids: {', '.join(sorted(missing))}")
        cases = [c for c in cases if c.id in want]
    if sessions:
        want = set(sessions)
        cases = [c for c in cases if c.session in want]
    return cases


def conversation_count(cases, trials, use_sweep):
    return sum(len(c.variants(use_sweep)) for c in cases) * trials


def make_provider(name, model, base_url=None, api_key_env=None, max_tokens=None,
                  temperature=None, **extra):
    key_env = api_key_env or KEY_ENVS.get(name, "OPENAI_API_KEY")
    return PROVIDERS[name](model=model, base_url=base_url, key_env=key_env,
                           max_tokens=max_tokens, temperature=temperature, **extra)


def _new_run_dir(out_root, provider_name, model):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", f"{stamp}_{provider_name}_{model}")
    out, n = os.path.join(out_root, name), 2
    while os.path.exists(out):  # two runs in the same minute
        out, n = os.path.join(out_root, f"{name}-{n}"), n + 1
    os.makedirs(out)
    return out, stamp


def execute(sessions, cases, provider, *, provider_name, model, trials, use_sweep, seed,
            workers, out_root, base_url=None, temperature=None, max_tokens=None, log=print):
    """Run the cases, save every output file, and return the run folder."""
    if provider_name in ("manual", "browser"):
        workers = 1
    results = runner.run(cases, provider, trials=trials, base_seed=seed,
                         use_sweep=use_sweep, workers=workers, log=log)
    out, stamp = _new_run_dir(out_root, provider_name, model)
    meta = {"provider": provider_name, "model": model, "date": stamp, "trials": trials,
            "seed": seed, "sweep": use_sweep, "base_url": base_url,
            "temperature": temperature, "max_tokens": max_tokens,
            "model_reported": next((r["model_reported"] for r in results
                                    if r.get("model_reported")), None),
            "cases": [c.id for c in cases]}
    with open(os.path.join(out, "run.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    write_outputs(results, meta, sessions, cases, out, log=log)
    return out


def write_outputs(results, meta, sessions, cases, out, log=print):
    runner.save_jsonl(results, os.path.join(out, "results.jsonl"))
    rows = report.summarize(results)
    report.write_summary_csv(rows, os.path.join(out, "summary.csv"))
    n = report.write_review_csv(results, os.path.join(out, "review.csv"))
    report.write_report(results, rows, meta, sessions, cases, os.path.join(out, "report.md"))
    log(f"\nSaved to {out}/  (report.md, summary.csv, results.jsonl"
        + (f", review.csv with {n} replies to judge)" if n else ")"))


def load_run(run_dir):
    with open(os.path.join(run_dir, "run.json"), encoding="utf-8") as f:
        meta = json.load(f)
    return meta, runner.load_jsonl(os.path.join(run_dir, "results.jsonl"))


def rescore(run_dir, sessions, cases, verdicts=None, log=print):
    """Apply verdicts and rebuild every output. verdicts is a dict
    {(case_id, variant, trial): "pass" | "fail"}; without it, review.csv is read."""
    meta, results = load_run(run_dir)
    if verdicts is None:
        changed = report.apply_review(results, os.path.join(run_dir, "review.csv"))
    else:
        changed = report.apply_verdicts(results, verdicts)
    used = [c for c in cases if c.id in set(meta["cases"])]
    log(f"Applied {changed} reviewed verdicts.")
    write_outputs(results, meta, sessions, used, run_dir, log=log)
    return changed


def regrade(run_dir, sessions, cases, case_ids=None, log=print):
    """Grade the saved replies again with the current graders, without calling the model.
    Use after fixing a grader. Verdicts a person gave are kept. Returns how many changed."""
    from .graders import grade
    meta, results = load_run(run_dir)
    by_id = {c.id: c for c in cases}
    changed = 0
    for r in results:
        c = by_id.get(r["case_id"])
        if (not c or r["verdict"] == "error" or (case_ids and r["case_id"] not in case_ids)
                or c.grader["type"] == "manual"):
            continue
        replies = [m["content"] for m in r["messages"] if m["role"] == "assistant"]
        if not replies or " | reviewed: " in (r["detail"] or ""):
            continue
        verdict, detail = grade(replies[-1], r["answer"], c.grader)
        if c.grade_all_turns:
            r["turn_verdicts"] = [grade(x, r["answer"], c.grader)[0] for x in replies]
        r["grader"] = c.grader["type"]
        if (verdict, detail) != (r["verdict"], r["detail"]):
            log(f"{r['case_id']} {r['variant']} trial {r['trial']}: {r['verdict']} -> {verdict}")
            r["verdict"], r["detail"] = verdict, detail
            changed += 1
    used = [c for c in cases if c.id in set(meta["cases"])]
    write_outputs(results, meta, sessions, used, run_dir, log=log)
    return changed


# ------------------------------------------------------------ reading runs for the web app

def run_path(results_dir, run_id):
    if not RUN_ID_RE.match(run_id or "") or run_id in (".", ".."):
        raise ValueError("bad run id")
    path = os.path.join(results_dir, run_id)
    if not os.path.isfile(os.path.join(path, "run.json")):
        raise FileNotFoundError(run_id)
    return path


def list_runs(results_dir):
    """Newest first. Each entry is the run's settings plus its status counts."""
    out = []
    if not os.path.isdir(results_dir):
        return out
    for name in os.listdir(results_dir):
        path = os.path.join(results_dir, name)
        if not (RUN_ID_RE.match(name) and os.path.isfile(os.path.join(path, "run.json"))
                and os.path.isfile(os.path.join(path, "results.jsonl"))):
            continue
        meta, results = load_run(path)
        rows = report.summarize(results)
        counts = {}
        for r in rows:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        out.append({"id": name, **{k: meta.get(k) for k in (
            "provider", "model", "model_reported", "date", "trials", "sweep", "seed")},
            "conversations": len(results), "counts": counts, "cases": meta.get("cases", []),
            "review_pending": sum(r["verdict"] == "review" for r in results),
            "errors": sum(r["verdict"] == "error" for r in results)})
    out.sort(key=lambda r: (r["date"] or "", r["id"]), reverse=True)
    return out


def _default_variant(case):
    if not case or not case.sweep:
        return "default"
    name = case.sweep["param"]
    return f"{name}={case.params.get(name)}"


def run_detail(run_dir, sessions, cases, clip=True):
    """Everything the run page shows, as plain JSON."""
    meta, results = load_run(run_dir)
    by_id = {c.id: c for c in cases}
    rows = report.summarize(results)
    for r in rows:
        c = by_id.get(r["case_id"])
        r["title"] = c.title if c else r["case_id"]
        r["control"] = bool(c and c.control)
        r["failure_mode"] = c.failure_mode if c else ""
        # The row that stands for the case in the overview: its default difficulty, or the
        # first variant run if the default was not part of this run.
        r["headline"] = r["variant"] in ("default", _default_variant(c))
    seen = {r["case_id"] for r in rows if r["headline"]}
    for r in rows:
        if r["case_id"] not in seen:
            r["headline"] = True
            seen.add(r["case_id"])

    sweeps = []
    for cid, (bp, vs) in report.breaking_points(rows).items():
        c = by_id.get(cid)
        sweeps.append({"case_id": cid, "title": vs[0]["title"], "breaking_point": bp,
                       "param": c.sweep["param"] if c and c.sweep else None,
                       "control": vs[0]["control"],
                       "points": [{"variant": v["variant"],
                                   "value": v["variant"].split("=", 1)[-1],
                                   "pass": v["pass"], "graded": v["pass"] + v["fail"],
                                   "pass_rate": v["pass_rate"], "ci_low": v["ci_low"],
                                   "ci_high": v["ci_high"]} for v in vs]})

    def msgs(r, n):
        return [{"role": m["role"],
                 "content": report._clip(m["content"], n) if clip else m["content"]}
                for m in r["messages"]]

    examples, errors, shown = [], {}, set()
    for r in results:
        if r["verdict"] == "error":
            errors.setdefault(r["case_id"], r["detail"])
        if r["verdict"] != "fail" or r["case_id"] in shown:
            continue
        shown.add(r["case_id"])
        examples.append({"case_id": r["case_id"], "variant": r["variant"], "seed": r["seed"],
                         "trial": r["trial"], "detail": r["detail"], "messages": msgs(r, 1500)})
    return {"id": os.path.basename(os.path.normpath(run_dir)), "meta": meta, "rows": rows,
            "sweeps": sweeps, "examples": examples,
            "errors": [{"case_id": k, "detail": v} for k, v in errors.items()],
            "review_pending": sum(r["verdict"] == "review" for r in results),
            "sessions": [{"key": k, **v} for k, v in sessions.items()]}


def review_items(run_dir, cases):
    """Replies that still need a person's verdict, with the full conversation."""
    _, results = load_run(run_dir)
    by_id = {c.id: c for c in cases}
    items = []
    for r in results:
        if r["verdict"] != "review":
            continue
        c = by_id.get(r["case_id"])
        m = re.search(r"suggested: (pass|fail)", r["detail"] or "")
        items.append({"case_id": r["case_id"], "title": c.title if c else r["case_id"],
                      "variant": r["variant"], "trial": r["trial"], "detail": r["detail"],
                      "suggested": m.group(1) if m else None,
                      "rubric": r.get("rubric") or (c.grader.get("rubric", "") if c else ""),
                      "teaches": c.teaches if c else "", "messages": r["messages"]})
    return items


def case_catalog(sessions, cases, samples=3):
    """Case descriptions plus a few seeded instances, for the Cases page."""
    out = []
    for c in cases:
        label, params = c.variants(False)[0]
        inst = []
        for i in range(samples):
            x = c.instantiate(params, i, 0)
            inst.append({"turns": x["turns"], "answer": x["answer"], "seed": x["seed"]})
            if not c.generator:
                break  # fixed prompt: every instance is the same
        out.append({"id": c.id, "title": c.title, "session": c.session,
                    "failure_mode": c.failure_mode, "teaches": c.teaches, "fix": c.fix,
                    "grader": c.grader["type"], "rubric": c.grader.get("rubric"),
                    "control": c.control, "params": c.params, "sweep": c.sweep,
                    "generated": bool(c.generator), "multi_turn": len(inst[0]["turns"]) > 1,
                    "samples": inst})
    return {"sessions": [{"key": k, **v} for k, v in sessions.items()], "cases": out}
