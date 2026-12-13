
import string
from collections import defaultdict
from dataclasses import dataclass, field

from automata import ANY, DFA, EPS, NFA
from url_grammar import ParseError, ParsedURL, parse_url

KEYWORDS = ("login", "verify", "secure")
TRIGGER_CHARS = ("@",)  


def build_keyword_dfa(keywords=KEYWORDS, trigger_chars=TRIGGER_CHARS):
   
    complete = set(keywords)
    names = {"": "q0"}
    for kw in keywords:
        for i in range(1, len(kw)):
            if kw[:i] not in names and kw[:i] not in complete:
                names[kw[:i]] = f"q{len(names)}"

    def target(prefix, ch):
        t = prefix + ch
        if any(t[i:] in complete for i in range(len(t))):
            return "qF"
        for i in range(len(t) + 1):          
            if t[i:] in names:
                return names[t[i:]]

    letters = sorted({c for kw in keywords for c in kw})
    delta, default = {}, {}
    for prefix, name in names.items():
        delta[name] = {c: target(prefix, c) for c in letters}
        delta[name].update({t: "qF" for t in trigger_chars})
        default[name] = "q0"
    delta["qF"], default["qF"] = {}, "qF"
    return DFA(list(names.values()) + ["qF"], "q0", {"qF"}, delta, default)


def build_keyword_nfa(keywords=KEYWORDS, trigger_chars=TRIGGER_CHARS):
    
    delta = defaultdict(set)
    delta[("n0", ANY)].add("n0")             
    count = 1
    for kw in keywords:
        prev = "n0"
        for i, ch in enumerate(kw):
            if i == len(kw) - 1:
                nxt = "nF"
            else:
                nxt, count = f"n{count}", count + 1
            delta[(prev, ch)].add(nxt)
            prev = nxt
    for t in trigger_chars:
        delta[("n0", t)].add("nF")
    delta[("nF", ANY)].add("nF")
    states = {s for (s, _) in delta} | {s for v in delta.values() for s in v}
    return NFA(sorted(states), "n0", {"nF"}, dict(delta))


def build_keyword_eps_nfa(keywords=KEYWORDS, trigger_chars=TRIGGER_CHARS):
    
    delta = defaultdict(set)
    patterns = [(kw[0].upper(), kw) for kw in keywords] + [("A", t) for t in trigger_chars]
    accepting = set()
    for tag, pat in patterns:
        delta[("s", EPS)].add(f"{tag}0")
        delta[(f"{tag}0", ANY)].add(f"{tag}0")
        for i, ch in enumerate(pat):
            delta[(f"{tag}{i}", ch)].add(f"{tag}{i + 1}")
        last = f"{tag}{len(pat)}"
        delta[(last, ANY)].add(last)
        accepting.add(last)
    states = {x for (x, _) in delta} | {x for v in delta.values() for x in v}
    return NFA(sorted(states), "s", accepting, dict(delta))


def build_ip_dfa():
   
    digits = "0123456789"
    states, delta, default = [], {}, {}
    for g in range(1, 5):
        for n in range(4):
            name = f"g{g}_{n}"
            row = {d: (f"g{g}_{n + 1}" if n < 3 else "dead") for d in digits}
            row["."] = f"g{g + 1}_0" if (n >= 1 and g < 4) else "dead"
            states.append(name)
            delta[name], default[name] = row, "dead"
    states.append("dead")
    delta["dead"], default["dead"] = {}, "dead"
    accepting = {f"g4_{n}" for n in (1, 2, 3)}
    return DFA(states, "g1_0", accepting, delta, default)


def build_mixed_alnum_dfa():
   
    letters, digits = string.ascii_lowercase, string.digits
    delta = {"start": {}, "in_letter": {}, "in_digit": {}, "mixed": {}}
    for c in letters:
        delta["start"][c] = "in_letter"
        delta["in_letter"][c] = "in_letter"
        delta["in_digit"][c] = "mixed"
    for c in digits:
        delta["start"][c] = "in_digit"
        delta["in_letter"][c] = "mixed"
        delta["in_digit"][c] = "in_digit"
    default = {"start": "start", "in_letter": "start", "in_digit": "start", "mixed": "mixed"}
    return DFA(["start", "in_letter", "in_digit", "mixed"], "start", {"mixed"}, delta, default)


def build_mixed_case_dfa():
   
    lower, upper = string.ascii_lowercase, string.ascii_uppercase
    delta = {"start": {}, "after_lower": {}, "irregular_case": {}}
    for c in lower:
        delta["start"][c] = "after_lower"
        delta["after_lower"][c] = "after_lower"
    for c in upper:
        delta["start"][c] = "start"
        delta["after_lower"][c] = "irregular_case"
    default = {"start": "start", "after_lower": "start", "irregular_case": "irregular_case"}
    return DFA(["start", "after_lower", "irregular_case"], "start", {"irregular_case"}, delta, default)


DIGIT_RUN = 5


def build_digit_run_dfa(run=DIGIT_RUN):
    """DFA that accepts a string containing `run` digits in a row."""
    states = [f"d{i}" for i in range(run + 1)]
    delta, default = {}, {}
    for i in range(run):
        delta[f"d{i}"] = {d: f"d{i + 1}" for d in string.digits}
        default[f"d{i}"] = "d0"
    delta[f"d{run}"], default[f"d{run}"] = {}, f"d{run}"
    return DFA(states, "d0", {f"d{run}"}, delta, default)


# Brands that look-alike domains imitate, and the digit-for-letter swaps used.
BRANDS = ("amazon", "paypal", "google", "microsoft", "apple", "facebook",
          "netflix", "instagram", "whatsapp", "linkedin")
LOOKALIKE_TABLES = (str.maketrans("013457", "oleast"),   # 1 -> l  (paypa1 -> paypal)
                    str.maketrans("013457", "oieast"))   # 1 -> i

KEYWORD_DFA = build_keyword_dfa()
KEYWORD_NFA = build_keyword_nfa()
KEYWORD_EPS_NFA = build_keyword_eps_nfa()
IP_DFA = build_ip_dfa()
MIXED_ALNUM_DFA = build_mixed_alnum_dfa()
DIGIT_RUN_DFA = build_digit_run_dfa()
MIXED_CASE_DFA = build_mixed_case_dfa()
_BRAND_DFAS = {b: build_keyword_dfa((b,), ()) for b in BRANDS}
_SINGLE_KEYWORD_DFAS = {kw: build_keyword_dfa((kw,), ()) for kw in KEYWORDS}


@dataclass
class Result:
    url: str
    label: str                      # "acceptable" | "suspicious" | "invalid"
    reasons: list = field(default_factory=list)
    parsed: ParsedURL = None


def _raw_host(raw, parsed):
    """The host exactly as typed (original capitalisation)."""
    start = len(parsed.scheme) + 3
    end = start
    while end < len(raw) and raw[end] not in "/?#":
        end += 1
    at = raw.rfind("@", start, end)
    start = at + 1 if at != -1 else start
    return raw[start:start + len(parsed.host)]


def classify(url):
    raw = url.strip()
    text = raw.lower()       # automata run on lowercase; the case check uses `raw`

    # Step 1 - CFG: is it a well-formed URL at all?
    try:
        parsed = parse_url(text)
    except ParseError as err:
        return Result(url, "invalid", [f"rejected by URL grammar: {err}"])

    # Step 2 - finite automata: look for suspicious patterns.
    reasons = []
    if KEYWORD_DFA.run(text):
        for kw, dfa in _SINGLE_KEYWORD_DFAS.items():
            if dfa.run(text):
                reasons.append(f"contains suspicious keyword '{kw}' (keyword DFA reached qF)")
        for t in TRIGGER_CHARS:
            if t in text:
                reasons.append(f"contains '{t}' (can hide the real host)")
    if IP_DFA.run(parsed.host):
        reasons.append("host is an IP address instead of a domain name (IP DFA)")
    if MIXED_ALNUM_DFA.run(parsed.host):
        reasons.append("host mixes letters and digits inside one label, a possible "
                       "look-alike domain (alphanumeric DFA)")
    if "." in parsed.host and MIXED_ALNUM_DFA.run(parsed.host.rsplit(".", 1)[-1]):
        reasons.append("top-level domain mixes letters and digits, e.g. 'c0m' instead of 'com' "
                       "(alphanumeric DFA)")
    if MIXED_CASE_DFA.run(_raw_host(raw, parsed)):
        reasons.append("irregular capital letters inside the host, e.g. 'cOm' or 'paYpa1' "
                       "(mixed-case DFA)")
    for brand, dfa in _BRAND_DFAS.items():
        if not dfa.run(parsed.host) and any(dfa.run(parsed.host.translate(t)) for t in LOOKALIKE_TABLES):
            reasons.append(f"host imitates the brand '{brand}' using digits for letters "
                           f"(look-alike check with brand DFA)")
    if DIGIT_RUN_DFA.run(parsed.host):
        reasons.append(f"host contains {DIGIT_RUN} or more digits in a row (digit-run DFA)")
    if parsed.host.count(".") >= 4:
        reasons.append("unusually many subdomains (simple heuristic, not an automaton)")

    return Result(url, "suspicious" if reasons else "acceptable", reasons, parsed)