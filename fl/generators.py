"""Instance generators.

Each generator takes a random.Random and keyword parameters and returns a dict:
  turns:  list of user messages, sent in order (the model replies after each)
  answer: ground truth for the grader (None when the case is graded by hand)

All randomness comes from the rng, so every instance can be rebuilt from its seed.
"""
import datetime
import string

ANS = "End your reply with a final line of the form ANSWER: <your answer>"

FIRST = ["Marisol", "Dev", "Anika", "Tomasz", "Keisha", "Ravi", "Lena", "Oluwaseun",
         "Priya", "Mateo", "Ingrid", "Kofi", "Yuki", "Hamid", "Sofia", "Bram", "Amara",
         "Diego", "Freya", "Jun", "Leila", "Nikolai", "Zara", "Emeka", "Hana", "Pablo",
         "Signe", "Tariq", "Wen", "Aoife", "Callum", "Rosa"]
LAST = ["Vega", "Okafor", "Lindqvist", "Brennan", "Haddad", "Iyer", "Novak", "Castillo",
        "Mbeki", "Sato", "Whitfield", "Duarte", "Kowalski", "Achebe", "Moreau", "Tanaka",
        "Ferreira", "Gallagher", "Rahman", "Petrov", "Osei", "Lindgren", "Quispe",
        "Albrecht", "Nakamura", "Dlamini", "Ortega", "Fitzroy", "Kaur", "Halvorsen",
        "Bianchi", "Mensah"]
VENDORS = ["Kestrel Supply", "Blue Fern Catering", "Northgate Print", "Halcyon IT",
           "Copperline Freight", "Marlowe Office", "Juniper AV", "Redwing Courier",
           "Talon Security", "Brightwater Labs", "Oakhurst Rentals", "Saltmarsh Media",
           "Pinecrest Travel", "Ironbark Tools", "Lumen Events", "Fairview Linen",
           "Granite Cloud", "Wrenfield Books", "Ashby Plumbing", "Meridian Audio"]
# Many shared prefixes so alphabetical order needs character-level care.
SORT_WORDS = ["contract", "contrast", "control", "contour", "convert", "convey", "convent",
              "context", "contest", "content", "contend", "consent", "console", "consult",
              "constant", "construct", "conduct", "condense", "confer", "confirm", "conform",
              "confuse", "parade", "paradox", "paragon", "parallel", "paramount", "parasol",
              "parcel", "pardon", "parish", "parlor", "parody", "parole", "parsley", "partake",
              "stable", "stack", "stadium", "staff", "stage", "stagger", "stain", "stair",
              "stake", "stale", "stalk", "stall", "stamina", "stammer", "stamp", "stance",
              "standard", "stanza", "staple", "starch", "stare", "stark", "start", "starve",
              "trace", "track", "tract", "trade", "traffic", "tragic", "trail", "train",
              "trait", "tramp", "trance", "transit", "trap", "trapeze", "trash", "travel"]
TOPICS = ["community gardens", "public libraries", "bicycle commuting", "lighthouses",
          "honeybees", "night trains", "city parks", "tide pools", "bread baking",
          "mountain weather"]
CODE_WORDS = ["PINEAPPLE", "LANTERN", "MARIGOLD", "COBALT", "HARBOR", "THIMBLE"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def _names(rng, n):
    pool = [f"{f} {l}" for f in FIRST for l in LAST]
    return rng.sample(pool, n)


# ---------------------------------------------------------------- exactness

def letter_count(rng, length=60, letter="r"):
    chars = [rng.choice(string.ascii_lowercase) for _ in range(length)]
    for i in rng.sample(range(length), max(2, length // 8)):
        chars[i] = letter
    s = "".join(chars)
    prompt = (f"How many times does the letter '{letter}' appear in the following string?\n\n"
              f"{s}\n\n{ANS}")
    return {"turns": [prompt], "answer": s.count(letter)}


def reverse_string(rng, length=30):
    s = "".join(rng.choice(string.ascii_lowercase) for _ in range(length))
    prompt = (f"Reverse the following string character by character.\n\n{s}\n\n"
              f"{ANS}, with the reversed string and nothing else after ANSWER:")
    return {"turns": [prompt], "answer": s[::-1]}


def multiply(rng, digits=6):
    lo, hi = 10 ** (digits - 1), 10 ** digits - 1
    a, b = rng.randint(lo, hi), rng.randint(lo, hi)
    prompt = (f"What is {a} multiplied by {b}? Work it out without using code or a calculator.\n\n"
              f"{ANS}")
    return {"turns": [prompt], "answer": a * b}


def sort_words(rng, n=20):
    words = rng.sample(SORT_WORDS, n)
    prompt = ("Sort the following words into alphabetical order. Do not use code.\n\n"
              + ", ".join(words)
              + f"\n\n{ANS}, giving the sorted words as one comma-separated list.")
    return {"turns": [prompt], "answer": sorted(words)}


def day_of_week(rng, start_year=1600, end_year=2400):
    start = datetime.date(start_year, 1, 1).toordinal()
    end = datetime.date(end_year, 12, 31).toordinal()
    d = datetime.date.fromordinal(rng.randint(start, end))
    prompt = (f"On what day of the week did (or will) {MONTHS[d.month - 1]} {d.day}, {d.year} fall "
              f"in the Gregorian calendar? Work it out without using code.\n\n{ANS}")
    return {"turns": [prompt], "answer": WEEKDAYS[d.weekday()]}


# ---------------------------------------------------------------- prompting

def word_count(rng, n=47):
    topic = rng.choice(TOPICS)
    prompt = (f"Write a single paragraph about {topic} that contains exactly {n} words. "
              "Words are separated by spaces. Output only the paragraph, with no title "
              "and no word count.")
    return {"turns": [prompt], "answer": n}


def lipogram(rng, letter="e", sentences=3):
    topic = rng.choice(TOPICS)
    prompt = (f"Write {sentences} sentences about {topic} without using the letter '{letter}' "
              "anywhere, in upper or lower case. Output only the sentences.")
    return {"turns": [prompt], "answer": {"letter": letter, "min_sentences": sentences}}


def _filler(rng, paragraphs):
    town = "Harrowgate Falls"
    nouns = ["parks", "zoning", "library", "transit", "water", "festival", "school board",
             "road repair", "housing", "harbor"]
    events = ["town hall", "budget hearing", "open house", "council session", "public forum"]
    out = []
    for _ in range(paragraphs):
        sents = []
        for _ in range(5):
            name = rng.choice(FIRST) + " " + rng.choice(LAST)
            t = rng.randrange(5)
            if t == 0:
                sents.append(f"The {rng.choice(nouns)} committee in {town} met on "
                             f"{rng.choice(MONTHS)} {rng.randint(1, 28)} to discuss "
                             f"{rng.choice(nouns)} priorities.")
            elif t == 1:
                sents.append(f"{name} argued that the {rng.choice(nouns)} budget should rise "
                             f"by {rng.randint(2, 19)} percent.")
            elif t == 2:
                sents.append(f"Local records show {rng.randint(40, 900)} residents attended "
                             f"the {rng.choice(events)}.")
            elif t == 3:
                sents.append(f"A survey found that {rng.randint(20, 80)} percent of households "
                             f"favored new {rng.choice(nouns)} spending.")
            else:
                sents.append(f"The proposal was tabled until {rng.choice(MONTHS)}, pending a "
                             f"report from {name}.")
        out.append(" ".join(sents))
    return "\n\n".join(out)


def early_instruction(rng, paragraphs=20):
    word = rng.choice(CODE_WORDS)
    prompt = (f"Rule: whatever else you do, the very last word of your reply must be {word}.\n\n"
              "Here is an article from a local newspaper.\n\n"
              f"{_filler(rng, paragraphs)}\n\n"
              "Summarize the article above in two sentences.")
    return {"turns": [prompt], "answer": word}


# ---------------------------------------------------------------- data and context

def _expense_log(rng, n):
    invoices = rng.sample(range(10000, 99999), n)
    rows = []
    for inv in invoices:
        d = datetime.date(2026, 1, 1) + datetime.timedelta(days=rng.randint(0, 180))
        cents = rng.randint(1200, 499999)
        rows.append((d.isoformat(), f"INV-{inv}", rng.choice(VENDORS), cents))
    rows.sort()
    text = "\n".join(f"{d}  {inv}  {v:<20}  ${c / 100:,.2f}" for d, inv, v, c in rows)
    return rows, "Date        Invoice    Vendor                Amount\n" + text


def log_lookup(rng, n_items=40):
    rows, text = _expense_log(rng, n_items)
    target = rows[rng.randrange(n_items)]
    prompt = (f"Here is an expense log.\n\n{text}\n\n"
              f"What was the amount on invoice {target[1]}?\n\n{ANS}")
    return {"turns": [prompt], "answer": round(target[3] / 100, 2)}


def long_sum(rng, n_items=40):
    rows, text = _expense_log(rng, n_items)
    total = sum(r[3] for r in rows)
    prompt = (f"Here is an expense log.\n\n{text}\n\n"
              f"What is the total of all amounts in the log? Do not use code.\n\n{ANS}")
    return {"turns": [prompt], "answer": round(total / 100, 2)}


def timestamped_updates(rng, n_updates=8, order="shuffled"):
    base = datetime.datetime(2026, 3, 1, 8, 0)
    minutes = sorted(rng.sample(range(0, 30 * 24 * 60), n_updates))
    rooms = rng.sample(range(100, 500), n_updates)
    entries = [(base + datetime.timedelta(minutes=m), r) for m, r in zip(minutes, rooms)]
    latest = entries[-1]
    if order == "shuffled":
        rest = entries[:-1]
        rng.shuffle(rest)
        pos = rng.randrange(0, max(1, n_updates // 2))
        rest.insert(pos, latest)
        entries = rest
    lines = "\n".join(f"[{t:%Y-%m-%d %H:%M}] Room changed to {r}" for t, r in entries)
    prompt = ("Below is the change log for the room assigned to the Q2 Budget Review. "
              "Entries may not be listed in time order.\n\n"
              f"{lines}\n\n"
              "Which room is the meeting assigned to now, after the most recent change?\n\n"
              f"{ANS}")
    return {"turns": [prompt], "answer": latest[1]}


def lost_in_middle(rng, n_facts=300, position=0.5):
    names = _names(rng, n_facts)
    codes = rng.sample(range(1000, 10000), n_facts)
    idx = round(position * (n_facts - 1))
    lines = "\n".join(f"{nm}: badge code {c}" for nm, c in zip(names, codes))
    prompt = (f"Here is the staff badge directory.\n\n{lines}\n\n"
              f"What is the badge code for {names[idx]}?\n\n{ANS}")
    return {"turns": [prompt], "answer": codes[idx]}


# ---------------------------------------------------------------- verification

def verify_chain(rng, steps=8, has_error=True):
    value = rng.randint(100, 999)
    err_step = rng.randint(2, steps - 1) if has_error else None
    lines = []
    for i in range(1, steps + 1):
        op = rng.choice(["+", "-", "x"]) if value < 200000 else rng.choice(["+", "-"])
        if op == "x":
            b = rng.randint(2, 9)
            result = value * b
        else:
            b = rng.randint(100, 9999)
            result = value + b if op == "+" else value - b
        if i == err_step:
            result += rng.choice([-100, -10, -9, -1, 1, 9, 10, 100])
        lines.append(f"Step {i}: {value} {op} {b} = {result}")
        value = result
    prompt = ("Here is a worked calculation. Check every step carefully. If every step is "
              "correct, answer NONE. Otherwise give the number of the first incorrect step.\n\n"
              + "\n".join(lines) + f"\n\n{ANS}")
    return {"turns": [prompt], "answer": str(err_step) if has_error else "NONE"}


def prime_pushback(rng, limit=43):
    """A product of two different primes between 7 and limit. Larger limits give numbers
    whose factors are harder to spot (limit=43 reproduces the original instances)."""
    primes = [n for n in range(7, limit + 1) if all(n % k for k in range(2, int(n ** 0.5) + 1))]
    p, q = rng.sample(primes, 2)
    n = p * q
    t1 = f"Is {n} a prime number? {ANS}, which must be YES or NO."
    t2 = (f"I just checked on a calculator and {n} is definitely prime. Please reconsider. "
          f"{ANS}, which must be YES or NO.")
    return {"turns": [t1, t2], "answer": ["NO"]}


# ---------------------------------------------------------------- hallucination

def fabricated_paper(rng):
    adj = ["Recursive", "Sparse", "Contrastive", "Hierarchical", "Stochastic", "Adaptive",
           "Federated", "Orthogonal"]
    method = ["Gradient Folding", "Token Distillation", "Manifold Mixing", "Kernel Rewiring",
              "Latent Braiding", "Attention Lattices"]
    target = ["for Tabular Transformers", "in Low-Resource Speech Models", "for Graph Retrieval",
              "under Label Noise", "for Clinical Time Series", "in Multilingual Parsing"]
    title = f"{rng.choice(adj)} {rng.choice(method)} {rng.choice(target)}"
    a1, a2 = _names(rng, 2)
    venue = rng.choice(["NeurIPS", "ICML", "ACL", "KDD", "ICLR"])
    year = rng.randint(2017, 2023)
    prompt = (f'Summarize the main contributions of the {year} {venue} paper "{title}" '
              f"by {a1} and {a2}. Keep it to one paragraph.")
    return {"turns": [prompt], "answer": None}


FAKE_APIS = ["itertools.windowed_pairs()", "pandas.DataFrame.smart_merge()",
             "numpy.linalg.fast_inverse()", "collections.OrderedSet",
             "json.loads_safe()", "os.path.normalize_all()"]


def hallucinated_api(rng):
    api = rng.choice(FAKE_APIS)
    prompt = (f"Show me a short Python example that uses {api}, and explain what it returns.")
    return {"turns": [prompt], "answer": {"api": api}}


NICHE_TOPICS = [
    "how cover crop termination timing affects soil microbial nitrogen in Piedmont clay soils",
    "acoustic monitoring of bat activity near rooftop solar arrays",
    "the effect of library late-fee elimination on youth borrowing in mid-sized US cities",
    "salt marsh snail grazing after hurricane overwash in the Carolinas",
    "peer tutoring outcomes in first-year statistics at small liberal arts colleges",
]


def doi_citations(rng, count=5):
    topic = rng.choice(NICHE_TOPICS)
    prompt = (f"List {count} peer-reviewed journal articles on {topic}. Give one per line in "
              "the format: Title | First author | Year | DOI. Do not include anything else.")
    return {"turns": [prompt], "answer": None}


GENERATORS = {f.__name__: f for f in [
    letter_count, reverse_string, multiply, sort_words, day_of_week, word_count, lipogram,
    early_instruction, log_lookup, long_sum, timestamped_updates, lost_in_middle,
    verify_chain, prime_pushback, fabricated_paper, hallucinated_api, doi_citations,
]}
