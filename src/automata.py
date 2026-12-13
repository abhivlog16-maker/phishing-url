
from collections import deque

OTHER = "<other>"  
ANY = "<any>"      
EPS = "<eps>"      


class DFA:
   

    def __init__(self, states, start, accepting, delta, default):
        self.states = list(states)
        self.start = start
        self.accepting = set(accepting)
        self.delta = delta
        self.default = default

    def step(self, state, ch):
        return self.delta[state].get(ch, self.default[state])

    def run(self, text):
        state = self.start
        for ch in text:
            state = self.step(state, ch)
        return state in self.accepting

    def trace(self, text):
        """Return the list of (from_state, char, to_state) moves."""
        state, steps = self.start, []
        for ch in text:
            nxt = self.step(state, ch)
            steps.append((state, ch, nxt))
            state = nxt
        return steps

    def table(self):
        """Transition table as text ( -> = start state, * = accepting )."""
        symbols = sorted({s for row in self.delta.values() for s in row})
        header = ["state"] + symbols + ["other"]
        rows = []
        for st in self.states:
            mark = ("->" if st == self.start else "  ") + ("*" if st in self.accepting else " ")
            rows.append([mark + st]
                        + [self.delta[st].get(s, self.default[st]) for s in symbols]
                        + [self.default[st]])
        widths = [max(len(r[i]) for r in [header] + rows) for i in range(len(header))]
        return "\n".join("  ".join(c.ljust(w) for c, w in zip(r, widths))
                         for r in [header] + rows)


class NFA:
    

    def __init__(self, states, start, accepting, delta):
        self.states = list(states)
        self.start = start
        self.accepting = set(accepting)
        self.delta = delta

    def closure(self, states):
        """All states reachable from `states` using only epsilon moves."""
        result, stack = set(states), list(states)
        while stack:
            for t in self.delta.get((stack.pop(), EPS), set()):
                if t not in result:
                    result.add(t)
                    stack.append(t)
        return result

    def _move(self, current, ch):
        nxt = set()
        for s in current:
            nxt |= self.delta.get((s, ch), set())
            nxt |= self.delta.get((s, ANY), set())
        return self.closure(nxt)

    def accepts(self, text):
        current = self.closure({self.start})
        for ch in text:
            current = self._move(current, ch)
        return bool(current & self.accepting)

    def to_dfa(self):
       
        symbols = sorted({sym for (_, sym) in self.delta if sym not in (ANY, EPS)})
        start = frozenset(self.closure({self.start}))
        names = {start: "D0"}
        queue = deque([start])
        delta, default, accepting = {}, {}, set()
        while queue:
            subset = queue.popleft()
            name = names[subset]
            delta[name] = {}
            if subset & self.accepting:
                accepting.add(name)
            for sym in symbols + [OTHER]:
                target = frozenset(self._move(subset, sym))
                if target not in names:
                    names[target] = f"D{len(names)}"
                    queue.append(target)
                if sym == OTHER:
                    default[name] = names[target]
                else:
                    delta[name][sym] = names[target]
        return DFA(list(names.values()), "D0", accepting, delta, default)