"""Tests for the detector: keyword / IP / alphanumeric automata and classify()."""
import random
import unittest

import _path  # noqa: F401
from detector import (DIGIT_RUN_DFA, IP_DFA, KEYWORD_DFA, KEYWORD_EPS_NFA, KEYWORD_NFA,
                      MIXED_ALNUM_DFA, MIXED_CASE_DFA, classify)

ACCEPTABLE = [
    "https://www.google.com",
    "http://example.com/about",
    "https://en.wikipedia.org/wiki/Automata_theory",
    "https://github.com/user/repo?tab=readme#top",
    "http://example.com:8080/index.html",
    "http://www.amazon.com/deals",
    "http://PAYPAL.COM",
    "http://Amazon.com",
    "http://example.com/CamelCase/Path",
]
SUSPICIOUS = [
    "http://paypal-login.com",
    "https://verify-account.example.com",
    "https://secure.bank.example.net/home",
    "http://192.168.1.1/admin",
    "http://paypal.com@evil.example.org",
    "http://www.a.b.c.d.example.com",
    "http://paypa1.com",
    "http://amaz0n.com/deals",
    "http://g00gle.com",
    "http://example12345.com",
    "http://amazon.c0m",
    "http://amazon.cOm",
    "http://paYpa1.com",
    "http://Amaz0n.com",
    "http://faceb00k.com/login",
    "http://micr0s0ft.com",
]
INVALID = ["htp://example.com", "http:/example.com", "http://", "http://exa mple.com",
           "http://-bad.com", "http://a..com", "http://example.com:99999",
           "just some text", ""]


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

    def test_reasons_name_the_rule_that_fired(self):
        self.assertIn("login", " ".join(classify("http://paypal-login.com").reasons))
        self.assertIn("'@'", " ".join(classify("http://a.com@b.org").reasons))
        self.assertIn("IP", " ".join(classify("http://10.0.0.1").reasons))
        self.assertIn("alphanumeric", " ".join(classify("http://paypa1.com").reasons))
        self.assertIn("digit-run", " ".join(classify("http://abc12345.com").reasons))

    def test_teacher_examples_explain_themselves(self):
        joined = lambda u: " ".join(classify(u).reasons)
        self.assertIn("top-level domain", joined("http://amazon.c0m"))
        self.assertIn("irregular capital", joined("http://amazon.cOm"))
        self.assertIn("irregular capital", joined("http://paYpa1.com"))
        self.assertIn("imitates the brand 'paypal'", joined("http://paYpa1.com"))
        self.assertIn("imitates the brand 'google'", joined("http://g00gle.com"))

    def test_real_brand_domain_is_not_flagged_as_imitation(self):
        self.assertEqual(classify("http://www.amazon.com").reasons, [])

    def test_capitals_in_path_are_ignored(self):
        self.assertEqual(classify("http://example.com/PaTh?Q=1").label, "acceptable")

    def test_known_false_positives_are_documented(self):
        """Limitation: odd capitals or letters mixed with digits are flagged."""
        self.assertEqual(classify("http://www.GitHub.com").label, "suspicious")
        self.assertEqual(classify("http://mp3.com").label, "suspicious")


class KeywordAutomataTests(unittest.TestCase):
    def test_keyword_dfa_basic(self):
        for s in ("login", "xxverifyxx", "mysecure", "a@b"):
            self.assertTrue(KEYWORD_DFA.run(s), s)
        for s in ("", "logi", "verif", "secur", "lgoin", "example"):
            self.assertFalse(KEYWORD_DFA.run(s), s)

    def test_overlapping_prefixes(self):
        for s in ("lologin", "vesecure", "sverify", "lologinn"):
            self.assertTrue(KEYWORD_DFA.run(s), s)

    def test_qF_is_absorbing(self):
        self.assertEqual(KEYWORD_DFA.trace("login!!!")[-1][2], "qF")

    def test_all_models_agree_on_random_strings(self):
        subset_dfa, eps_dfa = KEYWORD_NFA.to_dfa(), KEYWORD_EPS_NFA.to_dfa()
        rng = random.Random(1)
        alphabet = "loginverfysc@xz."
        for _ in range(3000):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 14)))
            expected = any(k in s for k in ("login", "verify", "secure", "@"))
            for name, model in (("dfa", KEYWORD_DFA.run), ("nfa", KEYWORD_NFA.accepts),
                                ("subset", subset_dfa.run), ("eps", KEYWORD_EPS_NFA.accepts),
                                ("eps-subset", eps_dfa.run)):
                self.assertEqual(model(s), expected, f"{name}: {s}")


class IPAutomatonTests(unittest.TestCase):
    def test_ip_dfa(self):
        for s in ("1.2.3.4", "192.168.0.1", "255.255.255.255"):
            self.assertTrue(IP_DFA.run(s), s)
        for s in ("1.2.3", "1.2.3.4.5", "1234.1.1.1", "a.b.c.d", "1..2.3", ""):
            self.assertFalse(IP_DFA.run(s), s)


class MixedCaseAutomatonTests(unittest.TestCase):
    def test_irregular_case_detected(self):
        for s in ("paYpa1.com", "amazon.cOm", "aB", "example.coM"):
            self.assertTrue(MIXED_CASE_DFA.run(s), s)

    def test_regular_case_not_flagged(self):
        for s in ("paypal.com", "PAYPAL.COM", "Amazon.com", "A.B", "1A", "ab-CD", ""):
            self.assertFalse(MIXED_CASE_DFA.run(s), s)


class AlphanumericAutomatonTests(unittest.TestCase):
    def test_mixed_label_detected(self):
        for s in ("paypa1.com", "amaz0n.com", "g00gle.com", "1abc.com", "www.a1.org"):
            self.assertTrue(MIXED_ALNUM_DFA.run(s), s)

    def test_pure_or_separated_labels_not_flagged(self):
        for s in ("google.com", "192.168.1.1", "my-4.com", "a.1.b", "123.org", ""):
            self.assertFalse(MIXED_ALNUM_DFA.run(s), s)

    def test_digit_run(self):
        self.assertTrue(DIGIT_RUN_DFA.run("abc12345.com"))
        self.assertTrue(DIGIT_RUN_DFA.run("x1234567"))
        self.assertFalse(DIGIT_RUN_DFA.run("1234.5678"))
        self.assertFalse(DIGIT_RUN_DFA.run("192.168.1.1"))


if __name__ == "__main__":
    unittest.main()