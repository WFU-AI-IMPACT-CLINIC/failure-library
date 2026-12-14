#!/usr/bin/env python3
"""CSC 191 failure-case library. See README.md.

  python run.py list
  python run.py preview CASE_ID [--seed N]
  python run.py run --provider anthropic --model MODEL_ID
  python run.py rescore results/RUN_FOLDER
  python run.py regrade results/RUN_FOLDER
  python run.py catalog
  python run.py compare results/RUN_A results/RUN_B
  python run.py ui                 # web app
  python run.py site               # rebuild the GitHub Pages dashboard in docs/
"""
import argparse
import os
import sys

import yaml

from fl import cases as caselib
from fl import report, runs
from fl.providers import PROVIDERS

HERE = os.path.dirname(os.path.abspath(__file__))


def _load():
    return caselib.load(os.path.join(HERE, "cases.yaml"))


def _select(cases, args):
    try:
        return runs.select(cases, args.cases.split(",") if args.cases else None,
                           args.sessions.split(",") if args.sessions else None)
    except ValueError as e:
        sys.exit(str(e))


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
    provider = runs.make_provider(args.provider, args.model, base_url=args.base_url,
                                  api_key_env=args.api_key_env, max_tokens=args.max_tokens,
                                  temperature=args.temperature)
    runs.execute(sessions, cases, provider, provider_name=args.provider, model=args.model,
                 trials=1 if args.quick else args.trials,
                 use_sweep=not (args.quick or args.no_sweep), seed=args.seed,
                 workers=args.workers, out_root=args.out, base_url=args.base_url,
                 temperature=args.temperature, max_tokens=args.max_tokens)


def cmd_rescore(args):
    sessions, cases = _load()
    runs.rescore(args.run_dir, sessions, cases)


def cmd_regrade(args):
    sessions, cases = _load()
    n = runs.regrade(args.run_dir, sessions, cases,
                     case_ids=set(args.cases.split(",")) if args.cases else None)
    print(f"{n} verdicts changed.")


def cmd_catalog(args):
    sessions, cases = _load()
    path = os.path.join(HERE, "CATALOG.md")
    report.write_catalog(sessions, cases, path)
    print(f"Wrote {path}")


def cmd_ui(args):
    from fl import server
    server.serve(HERE, results_dir=args.results, port=args.port, open_browser=not args.no_browser)


def cmd_site(args):
    from fl import site
    sessions, cases = _load()
    site.build(HERE, sessions, cases, results_dir=args.results, out=args.out)
    print(f"Wrote the dashboard to {args.out}/")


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
    r.add_argument("--provider", required=True, choices=sorted(set(PROVIDERS) - {"browser"}))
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

    rg = sub.add_parser("regrade", help="grade a run's saved replies again with the current graders")
    rg.add_argument("run_dir")
    rg.add_argument("--cases", help="comma-separated case ids")
    rg.set_defaults(fn=cmd_regrade)

    sub.add_parser("catalog", help="rebuild CATALOG.md").set_defaults(fn=cmd_catalog)

    cp = sub.add_parser("compare", help="compare two runs case by case")
    cp.add_argument("run_a")
    cp.add_argument("run_b")
    cp.add_argument("--save", help="also write the comparison to this Markdown file")
    cp.set_defaults(fn=cmd_compare)

    ui = sub.add_parser("ui", help="open the web app in your browser")
    ui.add_argument("--port", type=int, default=8191)
    ui.add_argument("--results", default=os.path.join(HERE, "results"))
    ui.add_argument("--no-browser", action="store_true", help="do not open a browser tab")
    ui.set_defaults(fn=cmd_ui)

    st = sub.add_parser("site", help="build the read-only dashboard for GitHub Pages")
    st.add_argument("--results", default=os.path.join(HERE, "results"))
    st.add_argument("--out", default=os.path.join(HERE, "docs"))
    st.set_defaults(fn=cmd_site)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
