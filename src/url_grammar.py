
import string
from dataclasses import dataclass

ALNUM = set(string.ascii_letters + string.digits)
HEX = set(string.hexdigits)
SUB_DELIMS = set("!$&'()*+,;=")
PCHAR = ALNUM | set("-._~:@") | SUB_DELIMS
UCHAR = ALNUM | set("-._~:") | SUB_DELIMS


class ParseError(ValueError):
    pass


@dataclass
class ParsedURL:
    scheme: str
    userinfo: str
    host: str
    port: str
    path: str
    query: str
    fragment: str


class _Parser:
    def __init__(self, text):
        self.s, self.i = text, 0

    def peek(self):
        return self.s[self.i] if self.i < len(self.s) else ""

    def fail(self, msg):
        raise ParseError(f"{msg} (position {self.i})")

    def eat(self, literal):
        if not self.s.startswith(literal, self.i):
            self.fail(f"expected {literal!r}")
        self.i += len(literal)

    def chars(self, allowed):
        """Consume PChar-style characters, validating %XX escapes."""
        start = self.i
        while self.peek():
            c = self.peek()
            if c == "%":
                if not (set(self.s[self.i + 1:self.i + 3]) <= HEX and len(self.s[self.i + 1:self.i + 3]) == 2):
                    self.fail("bad %-escape")
                self.i += 3
            elif c in allowed:
                self.i += 1
            else:
                break
        return self.s[start:self.i]

    
    def url(self):
        scheme = self.scheme()
        self.eat("://")
        userinfo, host, port = self.authority()
        path, query, fragment = self.path(), self.query(), self.fragment()
        if self.i != len(self.s):
            self.fail(f"unexpected character {self.peek()!r}")
        return ParsedURL(scheme, userinfo, host, port, path, query, fragment)

    def scheme(self):
        for s in ("https", "http"):
            if self.s.startswith(s, self.i):
                self.i += len(s)
                return s
        self.fail("scheme must be http or https")

    def authority(self):
        end = self.i
        while end < len(self.s) and self.s[end] not in "/?#":
            end += 1
        userinfo = ""
        at = self.s.rfind("@", self.i, end)
        if at != -1:
            userinfo = self.chars(UCHAR)
            if self.i != at:
                self.fail("bad character in user info")
            self.eat("@")
        host = self.host()
        port = ""
        if self.peek() == ":":
            self.i += 1
            start = self.i
            while self.peek().isdigit():
                self.i += 1
            port = self.s[start:self.i]
            if not port or int(port) > 65535:
                self.fail("bad port")
        return userinfo, host, port

    def host(self):
        start = self.i
        self.label()
        while self.peek() == ".":
            self.i += 1
            self.label()
        return self.s[start:self.i]

    def label(self):
        start = self.i
        if self.peek() not in ALNUM or not self.peek():
            self.fail("host label must start with a letter or digit")
        while self.peek() and (self.peek() in ALNUM or self.peek() == "-"):
            self.i += 1
        if self.s[self.i - 1] == "-":
            self.fail("host label must not end with '-'")
        if self.i - start > 63:
            self.fail("host label too long")

    def path(self):
        start = self.i
        while self.peek() == "/":
            self.i += 1
            self.chars(PCHAR)
        return self.s[start:self.i]

    def query(self):
        if self.peek() != "?":
            return ""
        self.i += 1
        return self.chars(PCHAR | {"/", "?"})

    def fragment(self):
        if self.peek() != "#":
            return ""
        self.i += 1
        return self.chars(PCHAR | {"/", "?"})


def parse_url(text):
    
    return _Parser(text).url()