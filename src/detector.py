
from collections import defaultdict
from dataclasses import dataclass, field

from automata import ANY, DFA, NFA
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


KEYWORD_DFA = build_keyword_dfa()
KEYWORD_NFA = build_keyword_nfa()
IP_DFA = build_ip_dfa()
_SINGLE_KEYWORD_DFAS = {kw: build_keyword_dfa((kw,), ()) for kw in KEYWORDS}


@dataclass
class Result:
    url: str
    label: str                     
    reasons: list = field(default_factory=list)
    parsed: ParsedURL = None


def classify(url):
    text = url.strip().lower()

   
    try:
        parsed = parse_url(text)
    except ParseError as err:
        return Result(url, "invalid", [f"rejected by URL grammar: {err}"])

   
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
    if parsed.host.count(".") >= 4:
        reasons.append("unusually many subdomains (simple heuristic, not an automaton)")

    return Result(url, "suspicious" if reasons else "acceptable", reasons, parsed)