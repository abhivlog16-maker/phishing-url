"""Unit tests for the generic DFA / NFA classes (automata.py)."""
import itertools
import unittest

import _path  # noqa: F401
from automata import ANY, DFA, EPS, NFA


def even_a_dfa():
    """DFA over {a, b} accepting strings with an even number of 'a'."""
    delta = {"even": {"a": "odd"}, "odd": {"a": "even"}}
    default = {"even": "even", "odd": "odd"}
    return DFA(["even", "odd"], "even", {"even"}, delta, default)


def ends_with_ab_nfa():
    delta = {("p", ANY): {"p"}, ("p", "a"): {"p", "q"}, ("q", "b"): {"r"}}
    return NFA(["p", "q", "r"], "p", {"r"}, delta)


class DFATests(unittest.TestCase):
    def test_accepts_and_rejects(self):
        d = even_a_dfa()
        for s in ("", "b", "aa", "abab", "baab"):
            self.assertTrue(d.run(s), s)
        for s in ("a", "aaa", "bab"):
            self.assertFalse(d.run(s), s)

    def test_default_transition_used_for_unknown_symbols(self):
        d = even_a_dfa()
        self.assertTrue(d.run("a#a"))      # '#' is not listed -> default

    def test_trace_records_every_move(self):
        steps = even_a_dfa().trace("aab")
        self.assertEqual(steps, [("even", "a", "odd"), ("odd", "a", "even"), ("even", "b", "even")])

    def test_table_mentions_all_states_and_markers(self):
        table = even_a_dfa().table()
        self.assertIn("even", table)
        self.assertIn("odd", table)
        self.assertIn("->", table)         # start marker
        self.assertIn("*", table)          # accepting marker


class NFATests(unittest.TestCase):
    def test_nondeterministic_acceptance(self):
        n = ends_with_ab_nfa()
        for s in ("ab", "aab", "bbab"):
            self.assertTrue(n.accepts(s), s)
        for s in ("", "a", "ba", "abb"):
            self.assertFalse(n.accepts(s), s)

    def test_epsilon_closure_and_acceptance(self):
        # s --eps--> a, s --eps--> b ; a reads 'x', b reads 'y'
        delta = {("s", EPS): {"a", "b"}, ("a", "x"): {"fa"}, ("b", "y"): {"fb"}}
        n = NFA(["s", "a", "b", "fa", "fb"], "s", {"fa", "fb"}, delta)
        self.assertEqual(n.closure({"s"}), {"s", "a", "b"})
        self.assertTrue(n.accepts("x"))
        self.assertTrue(n.accepts("y"))
        self.assertFalse(n.accepts("z"))
        self.assertFalse(n.accepts(""))

    def test_subset_construction_equivalence_exhaustive(self):
        n = ends_with_ab_nfa()
        d = n.to_dfa()
        for length in range(0, 9):
            for tup in itertools.product("abc", repeat=length):
                s = "".join(tup)
                self.assertEqual(n.accepts(s), d.run(s), s)


if __name__ == "__main__":
    unittest.main()