#!/usr/bin/env python3
"""CSC 191 failure-case library. See README.md.

  python run.py list
  python run.py preview CASE_ID [--seed N]
  python run.py run --provider anthropic --model MODEL_ID
  python run.py rescore results/RUN_FOLDER
  python run.py catalog
  python run.py compare results/RUN_A results/RUN_B
"""
import argparse
import datetime
import json
import os
import re
import sys

import yaml

from fl import cases as caselib
from fl import report, runner
from fl.providers import PROVIDERS

HERE = os.path.dirname(os.path.abspath(__file__))
KEY_ENVS = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY",
            "gemini": "GEMINI_API_KEY"}


def _load():
    return caselib.load(os.path.join(HERE, "cases.yaml"))


def _select(cases, args):
    if args.cases:
        want = set(args.cases.split(","))
        missing = want - {c.id for c in cases}
        if missing:
            sys.exit(f"Unknown case ids: {', '.join(sorted(missing))}")
        cases = [c for c in cases if c.id in want]
    if args.sessions:
        want = set(args.sessions.split(","))
        cases = [c for c in cases if c.session in want]
    return cases


def cmd_list(args):
    sessions, cases = _load()
    for key, s in sessions.items():
        print(f"\n{key}  {s['week']}: {s['title']}")
        for c in cases:
            if c.session == key:
                print(f"    {c.id:<28} {c.title}")


def cmd_preview(args):
    _, cases = _load()
    case = next((c for c in cases if c.id == args.case_id), None)
    if not case:
        sys.exit(f"No case {args.case_id}. Try: python run.py list")
    params = dict(case.params)
    for kv in args.param or []:
        k, v = kv.split("=", 1)
        params[k] = yaml.safe_load(v)
    inst = case.instantiate(params, 0, args.seed)
    for i, t in enumerate(inst["turns"], 1):
        print(f"--- turn {i} ---\n{t}\n")
    print(f"--- answer ---\n{inst['answer']}")


def cmd_run(args):
    sessions, cases = _load()
    cases = _select(cases, args)
    if not cases:
        sys.exit("No cases selected.")
    key_env = args.api_key_env or KEY_ENVS.get(args.provider, "OPENAI_API_KEY")
    provider = PROVIDERS[args.provider](model=args.model, base_url=args.base_url,
                                        key_env=key_env, max_tokens=args.max_tokens,
                                        temperature=args.temperature)
    workers = 1 if args.provider == "manual" else args.workers
    trials = 1 if args.quick else args.trials
    use_sweep = not (args.quick or args.no_sweep)
    results = runner.run(cases, provider, trials=trials, base_seed=args.seed,
                         use_sweep=use_sweep, workers=workers)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", f"{stamp}_{args.provider}_{args.model}")
    out = os.path.join(args.out, name)
    os.makedirs(out, exist_ok=True)
    meta = {"provider": args.provider, "model": args.model, "date": stamp, "trials": trials,
            "seed": args.seed, "sweep": use_sweep, "base_url": args.base_url,
            "temperature": args.temperature, "max_tokens": args.max_tokens,
            "model_reported": next((r["model_reported"] for r in results
                                    if r.get("model_reported")), None),
            "cases": [c.id for c in cases]}
    with open(os.path.join(out, "run.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    _write_outputs(results, meta, sessions, cases, out)


def _write_outputs(results, meta, sessions, cases, out):
    runner.save_jsonl(results, os.path.join(out, "results.jsonl"))
    rows = report.summarize(results)
    report.write_summary_csv(rows, os.path.join(out, "summary.csv"))
    n = report.write_review_csv(results, os.path.join(out, "review.csv"))
    report.write_report(results, rows, meta, sessions, cases, os.path.join(out, "report.md"))
    print(f"\nSaved to {out}/  (report.md, summary.csv, results.jsonl"
          + (f", review.csv with {n} replies to judge)" if n else ")"))


def cmd_rescore(args):
    sessions, cases = _load()
    with open(os.path.join(args.run_dir, "run.json"), encoding="utf-8") as f:
        meta = json.load(f)
    results = runner.load_jsonl(os.path.join(args.run_dir, "results.jsonl"))
    changed = report.apply_review(results, os.path.join(args.run_dir, "review.csv"))
    used = [c for c in cases if c.id in set(meta["cases"])]
    print(f"Applied {changed} reviewed verdicts.")
    _write_outputs(results, meta, sessions, used, args.run_dir)


def cmd_catalog(args):
    sessions, cases = _load()
    path = os.path.join(HERE, "CATALOG.md")
    report.write_catalog(sessions, cases, path)
    print(f"Wrote {path}")


def cmd_compare(args):
    text = report.compare(args.run_a, args.run_b)
    print(text)
    if args.save:
        with open(args.save, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Saved to {args.save}")


def main():
    p = argparse.ArgumentParser(description="CSC 191 failure-case library")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list cases by session").set_defaults(fn=cmd_list)

    pv = sub.add_parser("preview", help="print one instance of a case")
    pv.add_argument("case_id")
    pv.add_argument("--seed", type=int, default=0)
    pv.add_argument("--param", action="append", help="override a parameter, e.g. length=200")
    pv.set_defaults(fn=cmd_preview)

    r = sub.add_parser("run", help="run cases against a model")
    r.add_argument("--provider", required=True, choices=sorted(PROVIDERS))
    r.add_argument("--model", default="chat-app")
    r.add_argument("--base-url", help="OpenAI-compatible server, e.g. http://localhost:11434/v1")
    r.add_argument("--api-key-env", help="environment variable holding the API key")
    r.add_argument("--trials", type=int, default=5)
    r.add_argument("--sessions", help="comma-separated session keys, e.g. s01,s03")
    r.add_argument("--cases", help="comma-separated case ids")
    r.add_argument("--no-sweep", action="store_true", help="default difficulty only")
    r.add_argument("--quick", action="store_true", help="1 trial, no sweeps")
    r.add_argument("--workers", type=int, default=4)
    r.add_argument("--seed", type=int, default=2026)
    r.add_argument("--max-tokens", type=int)
    r.add_argument("--temperature", type=float)
    r.add_argument("--out", default=os.path.join(HERE, "results"))
    r.set_defaults(fn=cmd_run)

    rs = sub.add_parser("rescore", help="apply review.csv verdicts and rebuild the report")
    rs.add_argument("run_dir")
    rs.set_defaults(fn=cmd_rescore)

    sub.add_parser("catalog", help="rebuild CATALOG.md").set_defaults(fn=cmd_catalog)

    cp = sub.add_parser("compare", help="compare two runs case by case")
    cp.add_argument("run_a")
    cp.add_argument("run_b")
    cp.add_argument("--save", help="also write the comparison to this Markdown file")
    cp.set_defaults(fn=cmd_compare)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
