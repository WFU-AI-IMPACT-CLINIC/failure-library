"""The local web app: `python run.py ui`.

Serves the page in ui/ and a small JSON API. It listens on 127.0.0.1 only and accepts
changes only from its own page, so other websites cannot start runs with your API keys.
"""
import collections
import itertools
import json
import os
import re
import threading
import traceback
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import yaml

from . import cases as caselib
from . import runs

STATIC = {"index.html": "text/html", "app.js": "text/javascript", "style.css": "text/css"}
FONT_RE = re.compile(r"fonts/([A-Za-z0-9-]+\.woff2|OFL\.txt)")
MAX_BODY = 2 * 1024 * 1024
UI_PROVIDERS = ["anthropic", "openai", "gemini", "browser", "mock"]


class Job:
    """One run started from the page, running in a background thread."""

    def __init__(self, jid, total, provider, settings):
        self.id, self.total, self.provider, self.settings = jid, total, provider, settings
        self.done, self.status, self.run_id, self.error = 0, "running", None, None
        self.counts = collections.Counter()
        self.log = collections.deque(maxlen=200)

    def write(self, line):
        line = str(line)
        self.log.append(line)
        m = re.match(r"\[(\d+)/(\d+)\] .*: (\w+)$", line)
        if m:
            self.done = int(m.group(1))
            self.counts[m.group(3)] += 1

    def to_json(self):
        pending = getattr(self.provider, "pending", None)
        return {"id": self.id, "status": self.status, "done": self.done, "total": self.total,
                "counts": dict(self.counts), "log": list(self.log)[-40:],
                "run_id": self.run_id, "error": self.error, "settings": self.settings,
                "pending": pending}


class App:
    def __init__(self, root, results_dir):
        self.root, self.results_dir = root, results_dir
        self.jobs, self.ids = {}, itertools.count(1)
        self.write_lock = threading.Lock()

    def load(self):
        # Read cases.yaml on every request so edits show without restarting.
        return caselib.load(os.path.join(self.root, "cases.yaml"))

    # ---------------------------------------------------------------- reads
    def status(self):
        return {"local": True, "providers": UI_PROVIDERS,
                "keys": {p: bool(os.environ.get(env)) for p, env in runs.KEY_ENVS.items()},
                "results_dir": self.results_dir,
                "running": [j.id for j in self.jobs.values() if j.status == "running"]}

    def preview(self, q):
        _, cases = self.load()
        case = next((c for c in cases if c.id == q.get("case")), None)
        if not case:
            raise LookupError("no such case")
        params = dict(case.params)
        if case.sweep and q.get("value") not in (None, ""):
            params[case.sweep["param"]] = yaml.safe_load(q["value"])
        seed = int(q.get("seed") or 0)
        inst = case.instantiate(params, 0, seed)
        return {"turns": inst["turns"], "answer": inst["answer"], "seed": seed,
                "params": params}

    # ---------------------------------------------------------------- changes
    def start_run(self, body):
        sessions, cases = self.load()
        name = body.get("provider")
        if name not in UI_PROVIDERS:
            raise ValueError("choose a provider")
        try:
            chosen = runs.select(cases, body.get("cases") or None)
        except ValueError as e:
            raise ValueError(str(e))
        if not chosen:
            raise ValueError("choose at least one case")
        trials = max(1, min(int(body.get("trials") or 5), 100))
        use_sweep = bool(body.get("sweep", True))
        model = (body.get("model") or "").strip() or ("chat-app" if name == "browser" else "")
        if not model:
            raise ValueError("enter a model name")
        num = lambda k, f: f(body[k]) if body.get(k) not in (None, "") else None
        settings = {"provider": name, "model": model, "trials": trials, "sweep": use_sweep,
                    "seed": 2026 if num("seed", int) is None else num("seed", int), "base_url": body.get("base_url") or None,
                    "temperature": num("temperature", float),
                    "max_tokens": num("max_tokens", int), "cases": [c.id for c in chosen]}
        try:
            provider = runs.make_provider(name, model, base_url=settings["base_url"],
                                          max_tokens=settings["max_tokens"],
                                          temperature=settings["temperature"])
        except SystemExit as e:  # missing API key
            raise ValueError(str(e))
        job = Job(str(next(self.ids)), runs.conversation_count(chosen, trials, use_sweep),
                  provider, settings)
        self.jobs[job.id] = job
        workers = max(1, min(int(body.get("workers") or 4), 16))

        def work():
            try:
                out = runs.execute(sessions, chosen, provider, provider_name=name, model=model,
                                   trials=trials, use_sweep=use_sweep, seed=settings["seed"],
                                   workers=workers, out_root=self.results_dir,
                                   base_url=settings["base_url"],
                                   temperature=settings["temperature"],
                                   max_tokens=settings["max_tokens"], log=job.write)
                job.run_id, job.status = os.path.basename(out), "done"
            except Exception as e:
                job.status, job.error = "failed", f"{type(e).__name__}: {e}"
                job.write(traceback.format_exc())

        threading.Thread(target=work, daemon=True).start()
        return job.to_json()

    def review(self, run_id, body):
        sessions, cases = self.load()
        path = runs.run_path(self.results_dir, run_id)
        items = body.get("verdicts") or [body]
        verdicts = {}
        for v in items:
            if v.get("verdict") not in ("pass", "fail"):
                raise ValueError("verdict must be pass or fail")
            verdicts[(v["case_id"], v["variant"], int(v["trial"]))] = v["verdict"]
        with self.write_lock:
            changed = runs.rescore(path, sessions, cases, verdicts=verdicts, log=lambda *_: None)
        return {"changed": changed, "pending": len(runs.review_items(path, cases))}


def make_handler(app):
    ui_dir = os.path.join(app.root, "ui")

    class Handler(BaseHTTPRequestHandler):
        server_version = "FailureLibrary"

        def log_message(self, fmt, *args):  # keep the terminal quiet
            pass

        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype if ctype.startswith("font/") else f"{ctype}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def _host_ok(self):
            port = self.server.server_address[1]
            allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if self.headers.get("Host") not in allowed:
                return False
            origin = self.headers.get("Origin")
            return origin is None or origin in {f"http://{h}" for h in allowed}

        def _route(self, method):
            if not self._host_ok():
                return self._send(403, {"error": "forbidden"})
            url = urllib.parse.urlparse(self.path)
            path = url.path.strip("/")
            q = {k: v[0] for k, v in urllib.parse.parse_qs(url.query).items()}
            try:
                if method == "GET":
                    return self._get(path, q)
                if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                    return self._send(415, {"error": "send JSON"})
                n = int(self.headers.get("Content-Length") or 0)
                if n > MAX_BODY:
                    return self._send(413, {"error": "too large"})
                body = json.loads(self.rfile.read(n) or b"{}")
                return self._post(path, body)
            except (LookupError, FileNotFoundError) as e:
                self._send(404, {"error": str(e) or "not found"})
            except (ValueError, KeyError, TypeError) as e:
                self._send(400, {"error": str(e)})
            except Exception as e:
                traceback.print_exc()
                self._send(500, {"error": f"{type(e).__name__}: {e}"})

        def do_GET(self):
            self._route("GET")

        def do_POST(self):
            self._route("POST")

        def _get(self, path, q):
            if path in ("", "index.html") or path in STATIC:
                name = path or "index.html"
                with open(os.path.join(ui_dir, name), "rb") as f:
                    return self._send(200, f.read(), STATIC[name])
            m = FONT_RE.fullmatch(path)
            if m:
                name = m.group(1)
                with open(os.path.join(ui_dir, "fonts", name), "rb") as f:
                    return self._send(200, f.read(), "font/woff2" if name.endswith(".woff2") else "text/plain")
            if path == "data/cases.json":
                return self._send(200, runs.case_catalog(*app.load()))
            if path == "data/runs.json":
                return self._send(200, runs.list_runs(app.results_dir))
            m = re.fullmatch(r"data/runs/([^/]+)\.json", path)
            if m:
                sessions, cases = app.load()
                return self._send(200, runs.run_detail(
                    runs.run_path(app.results_dir, m.group(1)), sessions, cases))
            if path == "api/status":
                return self._send(200, app.status())
            if path == "api/preview":
                return self._send(200, app.preview(q))
            m = re.fullmatch(r"api/runs/([^/]+)/review", path)
            if m:
                _, cases = app.load()
                return self._send(200, runs.review_items(
                    runs.run_path(app.results_dir, m.group(1)), cases))
            if path == "api/jobs":
                return self._send(200, [j.to_json() for j in app.jobs.values()])
            m = re.fullmatch(r"api/jobs/(\d+)", path)
            if m and m.group(1) in app.jobs:
                return self._send(200, app.jobs[m.group(1)].to_json())
            raise LookupError("not found")

        def _post(self, path, body):
            if path == "api/runs":
                return self._send(200, app.start_run(body))
            m = re.fullmatch(r"api/runs/([^/]+)/review", path)
            if m:
                return self._send(200, app.review(m.group(1), body))
            m = re.fullmatch(r"api/jobs/(\d+)/(reply|cancel)", path)
            if m and m.group(1) in app.jobs:
                job = app.jobs[m.group(1)]
                if not hasattr(job.provider, "reply"):
                    raise ValueError("this run is not a chat-app run")
                if m.group(2) == "cancel":
                    job.provider.cancel()
                else:
                    text = body.get("text") or ""
                    if not text.strip():
                        raise ValueError("paste the reply first")
                    job.provider.reply(text)
                return self._send(200, job.to_json())
            raise LookupError("not found")

    return Handler


def make_server(root, results_dir=None, port=8191):
    app = App(root, results_dir or os.path.join(root, "results"))
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(app)), app


def serve(root, results_dir=None, port=8191, open_browser=True):
    httpd, _ = make_server(root, results_dir, port)
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    print(f"Failure library web app running at {url}  (Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()
