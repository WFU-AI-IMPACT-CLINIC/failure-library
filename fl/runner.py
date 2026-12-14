"""Run cases against a provider and save raw results."""
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .graders import grade


def run_one(case, label, params, trial, base_seed, provider):
    inst = case.instantiate(params, trial, base_seed)
    messages, replies, usage = [], [], {"in": 0, "out": 0}
    rec = {"case_id": case.id, "session": case.session, "variant": label, "params": params,
           "trial": trial, "seed": inst["seed"], "answer": inst["answer"],
           "grader": case.grader["type"], "control": case.control}
    t0 = time.time()
    try:
        for turn in inst["turns"]:
            messages.append({"role": "user", "content": turn})
            text, u = provider.chat(messages, system=case.system)
            messages.append({"role": "assistant", "content": text})
            replies.append(text)
            for k in ("in", "out"):
                usage[k] += u.get(k) or 0
            if u.get("model"):
                rec["model_reported"] = u["model"]
        verdict, detail = grade(replies[-1], inst["answer"], case.grader)
        rec["turn_verdicts"] = ([grade(r, inst["answer"], case.grader)[0] for r in replies]
                                if case.grade_all_turns else None)
    except Exception as e:
        verdict, detail = "error", f"{type(e).__name__}: {e}"
    rec.update(verdict=verdict, detail=detail, messages=messages, usage=usage,
               seconds=round(time.time() - t0, 1))
    if case.grader["type"] == "manual":
        rec["rubric"] = case.grader.get("rubric", "")
    return rec


def run(cases, provider, trials=5, base_seed=2026, use_sweep=True, workers=4, log=print):
    jobs = [(c, label, params, t) for c in cases for label, params in c.variants(use_sweep)
            for t in range(trials)]
    log(f"{len(jobs)} model conversations to run")
    results = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(run_one, c, label, params, t, base_seed, provider)
                   for c, label, params, t in jobs]
        for i, f in enumerate(as_completed(futures), 1):
            r = f.result()
            results.append(r)
            log(f"[{i}/{len(jobs)}] {r['case_id']} {r['variant']} trial {r['trial']}: "
                f"{r['verdict']}")
    order = {(c.id, label): (i, j) for i, c in enumerate(cases)
             for j, (label, _) in enumerate(c.variants(use_sweep))}
    results.sort(key=lambda r: (order[(r["case_id"], r["variant"])], r["trial"]))
    return results


def save_jsonl(results, path):
    with open(path, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
