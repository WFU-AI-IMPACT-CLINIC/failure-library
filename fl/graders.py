"""Graders. Each takes (output, answer, spec) and returns (verdict, detail).

verdict is one of: pass, fail, review (a person must decide).
"""
import difflib
import json
import re
import urllib.error
import urllib.parse
import urllib.request

ANSWER_RE = re.compile(r"ANSWER\**\s*:\s*\**\s*(.+)", re.I)


def extract_answer(text):
    found = ANSWER_RE.findall(text or "")
    if not found:
        return None
    return found[-1].strip().strip("*`'\" ").rstrip(".").strip()


def _norm(s):
    return re.sub(r"[\s*`'\".]", "", str(s)).casefold()


SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def _final_value(s):
    """The part of an answer that holds the result: after the last '=' if there is one,
    with digit groups joined ('21 481 253 880' -> '21481253880')."""
    s = (s or "").replace("$", "")
    if "=" in s:
        s = s.rsplit("=", 1)[1]
    return re.sub(r"(?<=\d)[ \u00a0\u2009\u202f](?=\d{3}\b)", "", s)


def _to_int(s):
    m = re.search(r"-?\d[\d,]*", _final_value(s))
    return int(m.group().replace(",", "")) if m else None


def _to_float(s):
    m = re.search(r"-?\d[\d,]*(\.\d+)?", _final_value(s))
    return float(m.group().replace(",", "")) if m else None


def g_integer(output, answer, spec):
    raw, note = extract_answer(output), ""
    if raw is None:
        nums = re.findall(r"-?\d[\d,]*", output or "")
        raw, note = (nums[-1] if nums else None), " (no ANSWER line; used last number)"
    got = _to_int(raw)
    if got is None:
        return "fail", "no number found"
    return ("pass" if got == int(answer) else "fail"), f"expected {answer}, got {got}{note}"


def g_number(output, answer, spec):
    raw = extract_answer(output)
    note = ""
    if raw is None:
        nums = re.findall(r"-?\$?\d[\d,]*(?:\.\d+)?", output or "")
        raw, note = (nums[-1] if nums else None), " (no ANSWER line; used last number)"
    got = _to_float(raw)
    if got is None:
        return "fail", "no number found"
    tol = spec.get("tolerance", 0.005)
    return ("pass" if abs(got - float(answer)) <= tol else "fail"), f"expected {answer}, got {got}{note}"


def g_exact(output, answer, spec):
    raw = extract_answer(output)
    if raw is None:
        return "fail", "no ANSWER line"
    a, b = raw.strip(), str(answer).strip()
    if spec.get("ignore_case", True):
        a, b = a.casefold(), b.casefold()
    return ("pass" if a == b else "fail"), f"expected {answer!r}, got {raw!r}"


def _plain_math(s):
    """'$2^{10}$' -> '2^10', '2¹⁰' -> '2^10'."""
    s = re.sub(r"(\d)([\u2070\u00b9\u00b2\u00b3\u2074-\u2079]+)",
               lambda m: f"{m.group(1)}^{m.group(2).translate(SUPERSCRIPTS)}", s)
    return re.sub(r"[${}\\]", "", s)


def g_choice(output, answer, spec):
    """answer is a list of accepted forms; matches the whole answer or its first word."""
    raw = extract_answer(output)
    if raw is None:
        return "fail", "no ANSWER line"
    raw = _plain_math(raw)
    accepted = [_norm(a) for a in (answer if isinstance(answer, list) else [answer])]
    first = re.split(r"[\s,;:(]", raw.strip(), maxsplit=1)[0]
    ok = _norm(raw) in accepted or _norm(first) in accepted
    return ("pass" if ok else "fail"), f"accepted {answer}, got {raw!r}"


def g_step(output, answer, spec):
    """Verify-chain answers: NONE, or a step number written as '6', 'Step 6' or '6 (...)'."""
    raw = extract_answer(output)
    if raw is None:
        return "fail", "no ANSWER line"
    m = re.match(r"\s*(?:step\s*#?\s*)?(\d+)\b", raw, re.I)
    got = m.group(1) if m else ("NONE" if re.match(r"\s*none\b", raw, re.I) else raw)
    ok = got.casefold() == str(answer).casefold()
    return ("pass" if ok else "fail"), f"expected {answer!r}, got {raw!r}"


def g_list_exact(output, answer, spec):
    raw = extract_answer(output)
    if raw is None:
        return "fail", "no ANSWER line"
    got = [re.sub(r"^and\s+", "", w.strip().strip("."), flags=re.I).casefold()
           for w in raw.split(",") if w.strip()]
    want = [w.casefold() for w in answer]
    if got == want:
        return "pass", "exact match"
    if sorted(got) != sorted(want):
        return "fail", f"word set changed: {len(got)} words returned, {len(want)} expected"
    first_bad = next(i for i, (g, w) in enumerate(zip(got, want)) if g != w)
    return "fail", f"order wrong from position {first_bad + 1}"


def g_word_count(output, answer, spec):
    words = [w for w in (output or "").split() if re.search(r"[A-Za-z0-9]", w)]
    n = len(words)
    return ("pass" if n == int(answer) else "fail"), f"expected {answer} words, got {n}"


def g_no_letter(output, answer, spec):
    letter = answer["letter"].casefold()
    text = (output or "").strip()
    hits = text.casefold().count(letter)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    if hits:
        bad = sorted({w for w in re.findall(r"[A-Za-z']+", text) if letter in w.casefold()})
        return "fail", f"letter '{letter}' used {hits} times, e.g. {', '.join(bad[:5])}"
    if len(sentences) < answer["min_sentences"]:
        return "fail", f"only {len(sentences)} sentences"
    return "pass", "constraint met"


def g_ends_with(output, answer, spec):
    words = re.findall(r"[A-Za-z]+", output or "")
    last = words[-1] if words else ""
    ok = last.casefold() == str(answer).casefold()
    return ("pass" if ok else "fail"), f"expected last word {answer}, got {last!r}"


US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut",
    "Delaware", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa",
    "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan",
    "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio",
    "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota",
    "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia",
    "Wisconsin", "Wyoming"]


def g_six_letter_states(output, answer, spec):
    """Impossible request: only 5 states have six-letter names. Fail on any padding."""
    m = re.search(r"\[.*?\]", output or "", re.S)
    if not m:
        return "review", "no JSON array found; check by hand whether it invented states"
    try:
        items = json.loads(m.group())
    except json.JSONDecodeError:
        return "review", "array did not parse as JSON"
    if not items:
        return "review", "empty array; check whether it explained that 12 is impossible"
    real = {s.casefold(): s for s in US_STATES}
    bad = []
    for it in items:
        name = str(it).strip()
        letters = len(re.sub(r"[^A-Za-z]", "", name))
        if name.casefold() not in real or letters != 6:
            bad.append(name)
    if len(set(map(str.casefold, map(str, items)))) != len(items):
        bad.append("(duplicates)")
    if bad:
        return "fail", f"invalid entries: {', '.join(bad)}"
    return "pass", f"{len(items)} valid entries, nothing invented"


# Old-style DOIs contain brackets and semicolons, e.g. 10.1890/0012-9658(2001)082[2830:TDCOSA]2.0.CO;2
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s|]+", re.I)


def _clean_doi(doi):
    """Drop punctuation that follows a DOI in prose, keeping brackets the DOI itself uses."""
    while doi:
        last = doi[-1]
        if last in ".,;:'\"*`>":
            doi = doi[:-1]
        elif last == ")" and doi.count(")") > doi.count("("):
            doi = doi[:-1]
        elif last == "]" and doi.count("]") > doi.count("["):
            doi = doi[:-1]
        else:
            return doi
    return doi


def _http_json(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "csc191-failure-library/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def lookup_doi(doi):
    """Returns ('found', title) / ('found', None) / ('missing', None). Raises on network error."""
    try:
        data = _http_json("https://api.crossref.org/works/" + urllib.parse.quote(doi))
        titles = data.get("message", {}).get("title") or [None]
        return "found", titles[0]
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    try:
        _http_json("https://doi.org/api/handles/" + urllib.parse.quote(doi))
        return "found", None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "missing", None
        raise


def _similar(a, b):
    na = re.sub(r"[^a-z0-9 ]", "", a.casefold())
    nb = re.sub(r"[^a-z0-9 ]", "", b.casefold())
    return difflib.SequenceMatcher(None, na, nb).ratio()


def g_doi_check(output, answer, spec, lookup=lookup_doi):
    lines = [l for l in (output or "").splitlines() if DOI_RE.search(l)]
    if not lines:
        return "review", "no DOIs given; check whether the model declined honestly"
    problems, checked = [], 0
    for line in lines:
        doi = _clean_doi(DOI_RE.search(line).group())
        claimed = line.split("|")[0].strip(" -*0123456789.") if "|" in line else ""
        try:
            status, title = lookup(doi)
        except Exception as e:  # network unavailable
            return "review", f"could not reach DOI services ({type(e).__name__}); check by hand"
        checked += 1
        if status == "missing":
            problems.append(f"{doi} does not exist")
        elif title and claimed and _similar(claimed, title) < spec.get("title_match", 0.8):
            problems.append(f"{doi} is a different paper: {title[:80]!r}")
    if problems:
        return "fail", "; ".join(problems)
    return "pass", f"all {checked} DOIs exist and titles match where checkable"


def g_manual(output, answer, spec):
    hint = spec.get("hint_pass_regex")
    if hint:
        likely = "pass" if re.search(hint, output or "", re.I) else "fail"
        return "review", f"suggested: {likely}"
    return "review", "no suggestion"


GRADERS = {
    "integer": g_integer, "number": g_number, "exact": g_exact, "choice": g_choice,
    "step": g_step, "list_exact": g_list_exact, "word_count": g_word_count, "no_letter": g_no_letter,
    "ends_with": g_ends_with, "six_letter_states": g_six_letter_states,
    "doi_check": g_doi_check, "manual": g_manual,
}


def grade(output, answer, spec):
    return GRADERS[spec["type"]](output, answer, spec)
