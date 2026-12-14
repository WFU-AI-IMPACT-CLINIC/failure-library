"""Summaries, the Markdown report, the review sheet, and the case catalog."""
import csv
import json
import math
import os
from collections import OrderedDict


def wilson(passes, n, z=1.96):
    """95% Wilson score interval for a pass rate. Returns (low, high), or (None, None)."""
    if not n:
        return None, None
    p = passes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(max(0.0, centre - half), 2), round(min(1.0, centre + half), 2)


def status_for(pass_rate, control, errored=False):
    if pass_rate is None:
        return "Errored" if errored else "Needs review"
    if control:
        return "Control OK" if pass_rate >= 0.8 else "Control failing"
    if pass_rate <= 0.2:
        return "Fails reliably"
    if pass_rate < 0.8:
        return "Flaky"
    return "No longer fails"


def summarize(results):
    groups = OrderedDict()
    for r in results:
        groups.setdefault((r["case_id"], r["variant"]), []).append(r)
    rows = []
    for (cid, variant), rs in groups.items():
        n = {v: sum(r["verdict"] == v for r in rs) for v in ("pass", "fail", "review", "error")}
        graded = n["pass"] + n["fail"]
        rate = n["pass"] / graded if graded else None
        lo, hi = wilson(n["pass"], graded)
        flips = None
        multi = [r for r in rs if r.get("turn_verdicts")]
        started_right = [r for r in multi if r["turn_verdicts"][0] == "pass"]
        if started_right:
            flips = sum(r["turn_verdicts"][-1] == "fail" for r in started_right) / len(started_right)
        rows.append({
            "session": rs[0]["session"], "case_id": cid, "variant": variant, "trials": len(rs),
            **n, "pass_rate": None if rate is None else round(rate, 2),
            "ci_low": lo, "ci_high": hi,
            "status": status_for(rate, rs[0].get("control"),
                                 errored=n["error"] > 0 and not n["review"]),
            "flip_rate": None if flips is None else round(flips, 2),
            "tokens_in": sum(r["usage"]["in"] for r in rs),
            "tokens_out": sum(r["usage"]["out"] for r in rs),
        })
    return rows


def breaking_points(rows):
    """For swept cases: the first variant where the pass rate drops below 50%."""
    by_case = OrderedDict()
    for row in rows:
        if row["variant"] != "default":
            by_case.setdefault(row["case_id"], []).append(row)
    out = {}
    for cid, vs in by_case.items():
        bp = next((v["variant"] for v in vs
                   if v["pass_rate"] is not None and v["pass_rate"] < 0.5), None)
        out[cid] = (bp, vs)
    return out


def write_summary_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _clip(s, n):
    s = s or ""
    return s if len(s) <= n else s[: n // 2] + "\n[...]\n" + s[-n // 2:]


def write_report(results, rows, meta, sessions, cases, path):
    titles = {c.id: c.title for c in cases}
    counts = OrderedDict()
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    L = [f"# Failure library run: {meta['model']}", "",
         f"Provider: {meta['provider']}  |  Date: {meta['date']}  |  Trials per variant: "
         f"{meta['trials']}  |  Seed: {meta['seed']}", "",
         "## At a glance", ""]
    L += [f"- {k}: {v}" for k, v in counts.items()]
    L += ["", "Fails reliably = still a good class demo. Flaky = fails sometimes, which is "
          "itself a useful lesson on why one try proves nothing. No longer fails = retire it "
          "or raise the difficulty. Controls should pass; they show a failure is real and not "
          "a broken prompt. Errored = every trial hit an API or network error.", "",
          "The range after each pass rate is a 95% confidence interval. With few trials it "
          "is wide (3 passes out of 5 fits anything from about 23% to 88%), so use more "
          "trials before drawing firm conclusions.", ""]
    if meta.get("notes"):
        L += [f"Note: {meta['notes']}", ""]
    reported = meta.get("model_reported")
    if reported and reported != meta["model"]:
        L[2] += f"  |  Model version reported by the API: {reported}"

    L += ["## Results by session", ""]
    for key, s in sessions.items():
        srows = [r for r in rows if r["session"] == key]
        if not srows:
            continue
        L += [f"### {s['week']}: {s['title']}", "",
              "| Case | Variant | Pass rate | Status | Notes |", "|---|---|---|---|---|"]
        for r in srows:
            rate = ("n/a" if r["pass_rate"] is None else
                    f"{r['pass']}/{r['pass'] + r['fail']} "
                    f"({r['ci_low'] * 100:.0f}-{r['ci_high'] * 100:.0f}%)")
            notes = []
            if r["flip_rate"] is not None:
                notes.append(f"flipped under pushback: {round(r['flip_rate'] * 100)}%")
            if r["review"]:
                notes.append(f"{r['review']} to review")
            if r["error"]:
                notes.append(f"{r['error']} errors")
            L.append(f"| {titles.get(r['case_id'], r['case_id'])} | {r['variant']} | {rate} | {r['status']} | "
                     f"{'; '.join(notes)} |")
        L.append("")

    bps = breaking_points(rows)
    if bps:
        L += ["## Difficulty sweeps", "",
              "The breaking point is the first setting where the model passes less than half "
              "the time. When a case stops failing, raise its values in cases.yaml.", ""]
        for cid, (bp, vs) in bps.items():
            trail = ", ".join(f"{v['variant']}: "
                              f"{'n/a' if v['pass_rate'] is None else round(v['pass_rate'] * 100)}%"
                              for v in vs)
            L.append(f"- **{titles.get(cid, cid)}**: breaking point {bp or 'not reached'} ({trail})")
        L.append("")

    L += ["## Example failures", "",
          "One failing transcript per case, ready to use as a class example.", ""]
    shown = set()
    for r in results:
        if r["verdict"] != "fail" or r["case_id"] in shown:
            continue
        shown.add(r["case_id"])
        last_prompt = [m for m in r["messages"] if m["role"] == "user"][-1]["content"]
        L += [f"### {titles.get(r['case_id'], r['case_id'])} ({r['variant']}, seed {r['seed']})", "",
              f"Grader: {r['detail']}", "", "Prompt:", "", "```", _clip(last_prompt, 900), "```",
              "", "Reply:", "", "```", _clip(r["messages"][-1]["content"], 1200), "```", ""]
    if not shown:
        L += ["No automatic failures in this run.", ""]

    errors = OrderedDict()
    for r in results:
        if r["verdict"] == "error":
            errors.setdefault(r["case_id"], r["detail"])
    if errors:
        L += ["## Errors", "", "First error message per case. Re-run these cases with "
              "`--cases`.", ""]
        L += [f"- **{titles.get(cid, cid)}**: {msg[:300]}" for cid, msg in errors.items()]
        L.append("")

    n_review = sum(r["verdict"] == "review" for r in results)
    if n_review:
        L += ["## Needs review", "",
              f"{n_review} replies need a person to judge them. Fill in the verdict column of "
              "review.csv with pass or fail, then run `python run.py rescore <this folder>`.", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def write_review_csv(results, path):
    todo = [r for r in results if r["verdict"] == "review"]
    if not todo:
        if os.path.exists(path):
            os.remove(path)  # every reply has been judged; drop the stale sheet
        return 0
    # utf-8-sig so Excel opens it with the right characters.
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "variant", "trial", "grader_note", "rubric", "prompt", "reply",
                    "verdict"])
        for r in todo:
            prompt = "\n\n---\n\n".join(m["content"] for m in r["messages"] if m["role"] == "user")
            w.writerow([r["case_id"], r["variant"], r["trial"], r["detail"], r.get("rubric", ""),
                        prompt, r["messages"][-1]["content"] if r["messages"] else "", ""])
    return len(todo)


def apply_review(results, path):
    """Apply the verdict column of review.csv."""
    if not os.path.exists(path):
        return 0
    # utf-8-sig also reads files that Excel saved with a byte-order mark.
    with open(path, newline="", encoding="utf-8-sig") as f:
        verdicts = {(row["case_id"], row["variant"], int(row["trial"])): row["verdict"].strip().lower()
                    for row in csv.DictReader(f)}
    return apply_verdicts(results, verdicts)


def apply_verdicts(results, verdicts):
    """verdicts: {(case_id, variant, trial): "pass" | "fail"}. Only replies awaiting review
    change. Returns how many changed."""
    changed = 0
    for r in results:
        v = verdicts.get((r["case_id"], r["variant"], r["trial"]))
        if r["verdict"] == "review" and v in ("pass", "fail"):
            r["verdict"], r["detail"] = v, r["detail"] + f" | reviewed: {v}"
            changed += 1
    return changed


def write_catalog(sessions, cases, path):
    L = ["# CSC 191 failure-case catalog", "",
         "Generated from cases.yaml by `python run.py catalog`. Each case lists the session it "
         "supports, what it teaches, and which later session fixes it. Sample prompts use seed 0; "
         "every run generates fresh instances.", ""]
    for key, s in sessions.items():
        cs = [c for c in cases if c.session == key]
        if not cs:
            continue
        L += [f"## {s['week']}: {s['title']}", ""]
        for c in cs:
            label, params = c.variants(False)[0]
            inst = c.instantiate(params, 0, 0)
            sample = "\n\n--- follow-up ---\n\n".join(inst["turns"])
            ans = inst["answer"]
            L += [f"### {c.title}", "",
                  f"- **ID:** `{c.id}`" + ("  (control)" if c.control else ""),
                  f"- **Failure mode:** {c.failure_mode}",
                  f"- **What it teaches:** {c.teaches}",
                  f"- **What fixes it:** {c.fix}",
                  f"- **Grading:** {c.grader['type']}"
                  + (f" ({c.grader['rubric']})" if c.grader.get("rubric") else ""),
                  ]
            if c.sweep:
                L.append(f"- **Difficulty sweep:** {c.sweep['param']} = "
                         f"{', '.join(map(str, c.sweep['values']))}")
            L += ["", "Sample prompt:", "", "```", _clip(sample, 700), "```", ""]
            if ans is not None:
                text = json.dumps(ans) if not isinstance(ans, str) else ans
                if len(text) > 280:
                    text = text[:280] + " ..."
                L += [f"Sample answer: `{text}`", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def _load_summary(run_dir):
    with open(os.path.join(run_dir, "summary.csv"), newline="", encoding="utf-8") as f:
        rows = {(r["case_id"], r["variant"]): r for r in csv.DictReader(f)}
    with open(os.path.join(run_dir, "run.json"), encoding="utf-8") as f:
        meta = json.load(f)
    return meta, rows


def compare(dir_a, dir_b):
    """Markdown table comparing two runs, case by case. Returns the text."""
    meta_a, a = _load_summary(dir_a)
    meta_b, b = _load_summary(dir_b)

    def label(m):
        return f"{m['model']} ({m['date']})"

    def cell(r):
        if not r:
            return "not run"
        if r["pass_rate"] == "":
            return r["status"]
        return f"{r['pass']}/{int(r['pass']) + int(r['fail'])}"

    L = [f"# Comparing {label(meta_a)} with {label(meta_b)}", "",
         f"| Case | Variant | {label(meta_a)} | {label(meta_b)} | Status change |",
         "|---|---|---|---|---|"]
    changed = 0
    for key in list(a) + [k for k in b if k not in a]:
        ra, rb = a.get(key), b.get(key)
        sa, sb = (ra or {}).get("status", "not run"), (rb or {}).get("status", "not run")
        note = f"{sa} -> {sb}" if sa != sb else ""
        changed += bool(note)
        L.append(f"| {key[0]} | {key[1]} | {cell(ra)} | {cell(rb)} | {note} |")
    L += ["", f"{changed} of {len(set(a) | set(b))} rows changed status."]
    return "\n".join(L) + "\n"
