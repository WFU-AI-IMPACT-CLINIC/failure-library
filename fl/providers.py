"""Model providers. Each has chat(messages, system=None) -> (text, usage).

usage is {"in": input tokens, "out": output tokens, "model": model id the API reported}.

messages is a list of {"role": "user" | "assistant", "content": str}.
Only the Python standard library is used, so there is nothing extra to install.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request


def _post(url, headers, body, timeout=600, retries=4):
    data = json.dumps(body).encode()
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, method="POST",
                                     headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:500]
            if e.code in (429, 500, 502, 503, 529) and attempt < retries - 1:
                time.sleep(2 ** attempt * 5)
                continue
            raise RuntimeError(f"HTTP {e.code}: {msg}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt < retries - 1:
                time.sleep(2 ** attempt * 5)
                continue
            raise RuntimeError(f"network error: {e}") from None


def _key(env):
    val = os.environ.get(env)
    if not val:
        raise SystemExit(f"Set the {env} environment variable first.")
    return val


class OpenAICompatible:
    """OpenAI, or any OpenAI-compatible server (Ollama, LM Studio, vLLM) via base_url."""

    def __init__(self, model, base_url=None, key_env="OPENAI_API_KEY", max_tokens=None,
                 temperature=None):
        self.model = model
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        local = base_url and ("localhost" in base_url or "127.0.0.1" in base_url)
        self.key = os.environ.get(key_env, "local") if local else _key(key_env)
        self.max_tokens, self.temperature = max_tokens, temperature

    def chat(self, messages, system=None):
        msgs = ([{"role": "system", "content": system}] if system else []) + messages
        body = {"model": self.model, "messages": msgs}
        if self.max_tokens:
            body["max_completion_tokens"] = self.max_tokens
        if self.temperature is not None:
            body["temperature"] = self.temperature
        r = _post(f"{self.base_url}/chat/completions",
                  {"Authorization": f"Bearer {self.key}"}, body)
        u = r.get("usage") or {}
        return (r["choices"][0]["message"].get("content") or "",
                {"in": u.get("prompt_tokens"), "out": u.get("completion_tokens"),
                 "model": r.get("model")})


class TruncatedReply(RuntimeError):
    """The model hit the reply-length limit without writing any answer."""


class Anthropic:
    def __init__(self, model, key_env="ANTHROPIC_API_KEY", max_tokens=None, temperature=None,
                 **_):
        self.model, self.key = model, _key(key_env)
        self.max_tokens, self.temperature = max_tokens or 8000, temperature

    def chat(self, messages, system=None):
        body = {"model": self.model, "max_tokens": self.max_tokens, "messages": messages}
        if system:
            body["system"] = system
        if self.temperature is not None:
            body["temperature"] = self.temperature
        r = _post("https://api.anthropic.com/v1/messages",
                  {"x-api-key": self.key, "anthropic-version": "2023-06-01"}, body)
        text = "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
        if r.get("stop_reason") == "max_tokens" and not text.strip():
            # The reply budget ran out before any answer: a limit of the harness, not a wrong answer.
            raise TruncatedReply(f"used all {self.max_tokens} reply tokens before answering; "
                                 "rerun with a larger --max-tokens")
        u = r.get("usage") or {}
        return text, {"in": u.get("input_tokens"), "out": u.get("output_tokens"),
                      "model": r.get("model")}


class Gemini:
    def __init__(self, model, key_env="GEMINI_API_KEY", max_tokens=None, temperature=None, **_):
        self.model, self.key = model, _key(key_env)
        self.max_tokens, self.temperature = max_tokens, temperature

    def chat(self, messages, system=None):
        contents = [{"role": "model" if m["role"] == "assistant" else "user",
                     "parts": [{"text": m["content"]}]} for m in messages]
        body = {"contents": contents}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        cfg = {}
        if self.max_tokens:
            cfg["maxOutputTokens"] = self.max_tokens
        if self.temperature is not None:
            cfg["temperature"] = self.temperature
        if cfg:
            body["generationConfig"] = cfg
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{self.model}:generateContent")
        r = _post(url, {"x-goog-api-key": self.key}, body)
        parts = (r.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
        u = r.get("usageMetadata") or {}
        return ("".join(p.get("text", "") for p in parts if not p.get("thought")),
                {"in": u.get("promptTokenCount"), "out": u.get("candidatesTokenCount"),
                 "model": r.get("modelVersion")})


class Manual:
    """For chat apps (ChatGPT, Claude, Gemini web): paste each prompt in, paste the reply back."""

    def __init__(self, model="chat-app", **_):
        self.model = model

    def chat(self, messages, system=None):
        print("\n" + "=" * 70)
        if len(messages) == 1:
            print("Start a NEW chat and paste this prompt:\n")
        else:
            print("Send this follow-up in the SAME chat:\n")
        print(messages[-1]["content"])
        print("\n" + "-" * 70)
        print("Paste the full reply, then a line containing only END:")
        lines = []
        for line in sys.stdin:
            if line.strip() == "END":
                break
            lines.append(line.rstrip("\n"))
        return "\n".join(lines), {}


class BrowserManual:
    """Chat-app mode for the web app: the page shows each prompt, the person pastes the reply.
    pending holds the prompt being waited on; reply() hands back the pasted text."""

    def __init__(self, model="chat-app", **_):
        import queue
        import threading
        self.model = model
        self.pending = None
        self._replies = queue.Queue()
        self._lock = threading.Lock()
        self._count = 0

    def chat(self, messages, system=None):
        with self._lock:
            self._count += 1
            self.pending = {"n": self._count, "prompt": messages[-1]["content"],
                            "new_chat": len(messages) == 1, "system": system}
        text = self._replies.get()
        with self._lock:
            self.pending = None
        if text is None:
            raise RuntimeError("run cancelled")
        return text, {}

    def reply(self, text):
        self._replies.put(text)

    def cancel(self):
        self._replies.put(None)


class Mock:
    """For tests. reply_fn(messages) -> str."""

    def __init__(self, reply_fn=None, model="mock", **_):
        self.model = model
        self.reply_fn = reply_fn or (lambda m: "ANSWER: 0")

    def chat(self, messages, system=None):
        return self.reply_fn(messages), {"in": 0, "out": 0}


PROVIDERS = {"openai": OpenAICompatible, "anthropic": Anthropic, "gemini": Gemini,
             "manual": Manual, "mock": Mock, "browser": BrowserManual}
