"""Unit tests for the URL context-free grammar parser (url_grammar.py)."""
import unittest

import _path  # noqa: F401
from url_grammar import ParseError, parse_url


class ValidURLTests(unittest.TestCase):
    def test_components_are_extracted(self):
        p = parse_url("https://user:pw@www.example.com:8080/a/b?x=1&y=2#top")
        self.assertEqual(p.scheme, "https")
        self.assertEqual(p.userinfo, "user:pw")
        self.assertEqual(p.host, "www.example.com")
        self.assertEqual(p.port, "8080")
        self.assertEqual(p.path, "/a/b")
        self.assertEqual(p.query, "x=1&y=2")
        self.assertEqual(p.fragment, "top")

    def test_minimal_url(self):
        p = parse_url("http://example.com")
        self.assertEqual((p.scheme, p.host, p.path, p.port), ("http", "example.com", "", ""))

    def test_ip_host_and_percent_escape(self):
        self.assertEqual(parse_url("http://192.168.1.1/a%20b").host, "192.168.1.1")

    def test_hyphen_inside_label_is_allowed(self):
        self.assertEqual(parse_url("http://my-site.example.com").host, "my-site.example.com")


class InvalidURLTests(unittest.TestCase):
    CASES = {
        "wrong scheme": "htp://example.com",
        "ftp not supported": "ftp://example.com",
        "missing slash": "http:/example.com",
        "empty host": "http://",
        "space in host": "http://exa mple.com",
        "leading hyphen": "http://-bad.com",
        "trailing hyphen": "http://bad-.com",
        "empty label": "http://a..com",
        "port too large": "http://example.com:99999",
        "empty port": "http://example.com:",
        "bad percent escape": "http://example.com/a%zz",
        "illegal char in path": "http://example.com/a<b",
        "no scheme at all": "example.com",
        "empty string": "",
    }

    def test_all_rejected(self):
        for name, url in self.CASES.items():
            with self.subTest(case=name):
                with self.assertRaises(ParseError):
                    parse_url(url)


if __name__ == "__main__":
    unittest.main()