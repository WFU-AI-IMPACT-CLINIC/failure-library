"""The read-only dashboard for GitHub Pages: `python run.py site` writes it to docs/."""
import json
import os
import shutil

from . import runs

UI_FILES = ["index.html", "app.js", "style.css"]


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        f.write("\n")


def build(root, sessions, cases, results_dir=None, out=None):
    results_dir = results_dir or os.path.join(root, "results")
    out = out or os.path.join(root, "docs")
    os.makedirs(out, exist_ok=True)
    for name in UI_FILES:
        shutil.copyfile(os.path.join(root, "ui", name), os.path.join(out, name))
    fonts = os.path.join(out, "fonts")
    if os.path.isdir(fonts):
        shutil.rmtree(fonts)
    shutil.copytree(os.path.join(root, "ui", "fonts"), fonts)
    # GitHub Pages would otherwise run the folder through Jekyll.
    open(os.path.join(out, ".nojekyll"), "w").close()

    _write_json(os.path.join(out, "data", "cases.json"), runs.case_catalog(sessions, cases))
    listing = runs.list_runs(results_dir)
    _write_json(os.path.join(out, "data", "runs.json"), listing)
    run_dir = os.path.join(out, "data", "runs")
    if os.path.isdir(run_dir):
        shutil.rmtree(run_dir)  # drop runs that were deleted from results/
    for r in listing:
        detail = runs.run_detail(os.path.join(results_dir, r["id"]), sessions, cases)
        _write_json(os.path.join(run_dir, f"{r['id']}.json"), detail)
    return out
