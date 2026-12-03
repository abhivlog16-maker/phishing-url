import itertools
import random
import unittest

from detector import IP_DFA, KEYWORD_DFA, KEYWORD_NFA, classify

ACCEPTABLE = [
    "https://www.google.com",
    "http://example.com/about",
    "https://en.wikipedia.org/wiki/Automata_theory",
    "https://github.com/user/repo?tab=readme#top",
    "http://example.com:8080/index.html",
]
SUSPICIOUS = [
    "http://paypal-login.com",
    "https://verify-account.example.com",
    "https://secure.bank.example.net/home",
    "http://192.168.1.1/admin",
    "http://paypal.com@evil.example.org",
    "http://www.a.b.c.d.example.com",
]
INVALID = [
    "htp://example.com",
    "http:/example.com",
    "http://",
    "http://exa mple.com",
    "http://-bad.com",
    "http://a..com",
    "http://example.com:99999",
    "just some text",
    "",
]


class ClassificationTests(unittest.TestCase):
    def check(self, urls, label):
        for u in urls:
            with self.subTest(url=u):
                self.assertEqual(classify(u).label, label, classify(u).reasons)

    def test_acceptable(self):
        self.check(ACCEPTABLE, "acceptable")

    def test_suspicious(self):
        self.check(SUSPICIOUS, "suspicious")

    def test_invalid(self):
        self.check(INVALID, "invalid")


class AutomataTests(unittest.TestCase):
    def test_keyword_dfa_basic(self):
        for s in ("login", "xxverifyxx", "mysecure", "a@b"):
            self.assertTrue(KEYWORD_DFA.run(s), s)
        for s in ("", "logi", "verif", "secur", "lgoin", "example"):
            self.assertFalse(KEYWORD_DFA.run(s), s)

    def test_overlapping_prefixes(self):  
        self.assertTrue(KEYWORD_DFA.run("lologin"))
        self.assertTrue(KEYWORD_DFA.run("vesecure"))
        self.assertTrue(KEYWORD_DFA.run("sverify"))

    def test_nfa_dfa_equivalence(self):
        
        subset_dfa = KEYWORD_NFA.to_dfa()
        rng = random.Random(1)
        alphabet = "loginverfysc@xz."
        for _ in range(5000):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 14)))
            expected = any(k in s for k in ("login", "verify", "secure", "@"))
            self.assertEqual(KEYWORD_DFA.run(s), expected, s)
            self.assertEqual(KEYWORD_NFA.accepts(s), expected, s)
            self.assertEqual(subset_dfa.run(s), expected, s)

    def test_ip_dfa(self):
        for s in ("1.2.3.4", "192.168.0.1", "255.255.255.255"):
            self.assertTrue(IP_DFA.run(s), s)
        for s in ("1.2.3", "1.2.3.4.5", "1234.1.1.1", "a.b.c.d", "1..2.3", ""):
            self.assertFalse(IP_DFA.run(s), s)


if __name__ == "__main__":
    unittest.main()