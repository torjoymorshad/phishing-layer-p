"""
url_preprocessor.py  --  Layer P: deterministic URL canonicalization for
classification (NOT for navigation).

P produces a normalized *view* of a URL string that is fed to the feature
extractor. The output must never be used to fetch the resource: some steps
(zero-width stripping in the path, slash compression, confusable folding)
can change which resource a server would resolve.

Four modules, applied in a fixed order (M1 -> M3 -> M2 -> M4) and the whole
pipeline is re-applied until the string stops changing (bounded), so that
P(P(u)) == P(u) holds whenever the loop converges; non-convergence is
reported by canonicalize_checked().
  M1  unreserved-only percent decoding (RFC 3986 s2.3) + removal of
      percent-encoded control / zero-width bytes
  M3  non-printable / zero-width removal and path-slash compression
  M2  NFC + IDNA/Punycode decoding of host labels, lower-casing,
      optional confusable folding
  M4  DWORD / hexadecimal / octal / mixed-radix IPv4 host -> dotted decimal
"""
import re
import socket
import struct
import unicodedata
from urllib.parse import urlsplit, urlunsplit

MAX_DECODE_PASSES = 10
_HAS_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")

_UNRESERVED = set(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
)
_PCT = re.compile(r"%([0-9A-Fa-f]{2})")
# percent-encoded UTF-8 of U+200B..U+200D, U+FEFF and C0 controls / DEL
_PCT_NOISE = re.compile(
    r"%E2%80%(?:8[BbCcDd])|%EF%BB%BF|%(?:[01][0-9A-Fa-f]|7[Ff])", re.IGNORECASE
)
_NON_PRINTABLE = re.compile(r"[\x00-\x1F\x7F-\x9F\u200B-\u200D\u2060\uFEFF]")

# Small illustrative subset of Unicode UTS #39 confusables (Cyrillic/Greek ->
# Latin). A production system should load the full confusables.txt table.
_CONFUSABLES = {
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c",
    "\u0445": "x", "\u0443": "y", "\u0456": "i", "\u0458": "j", "\u0455": "s",
    "\u04bb": "h", "\u0501": "d", "\u051b": "q", "\u051d": "w",
    "\u03bf": "o", "\u03bd": "v", "\u03b1": "a", "\u03c1": "p",
}


def _decode_unreserved(s: str) -> str:
    """Decode %XX only where XX is an unreserved ASCII character."""
    def repl(m):
        ch = chr(int(m.group(1), 16))
        return ch if ch in _UNRESERVED else m.group(0)
    return _PCT.sub(repl, s)


def _parse_ipv4_component(tok: str):
    try:
        if tok.lower().startswith("0x"):
            return int(tok, 16)
        if len(tok) > 1 and tok.startswith("0"):
            return int(tok, 8)
        return int(tok, 10)
    except ValueError:
        return None


def _normalize_ipv4(host: str):
    """Return dotted-decimal string if host is a non-canonical IPv4 literal
    (WHATWG-style 1-4 components, mixed radix), else None."""
    parts = host.split(".")
    if not 1 <= len(parts) <= 4 or any(p == "" for p in parts):
        return None
    vals = [_parse_ipv4_component(p) for p in parts]
    if any(v is None for v in vals):
        return None
    if any(v < 0 for v in vals):
        return None
    *head, last = vals
    if any(v > 255 for v in head):
        return None
    if last >= 256 ** (5 - len(vals)):
        return None
    ip = last
    for i, v in enumerate(head):
        ip += v * 256 ** (3 - i)
    return socket.inet_ntoa(struct.pack("!I", ip))


class URLPreprocessor:
    def __init__(self, enabled=("M1", "M2", "M3", "M4"), fold_confusables=True):
        self.enabled = set(enabled)
        self.fold_confusables = fold_confusables

    # ---- M1 ---------------------------------------------------------------
    def m1_percent(self, url: str) -> str:
        for _ in range(MAX_DECODE_PASSES):
            new = _PCT_NOISE.sub("", url)
            new = _decode_unreserved(new)
            if new == url:
                break
            url = new
        return url

    # ---- M2 ---------------------------------------------------------------
    def m2_idn(self, url: str) -> str:
        url = unicodedata.normalize("NFC", url)
        try:
            sp = urlsplit(url)
        except ValueError:
            return url
        host = sp.hostname
        if not host:
            return url
        labels = []
        for lab in host.split("."):
            if lab.lower().startswith("xn--"):
                try:
                    lab = lab[4:].encode("ascii").decode("punycode")
                except Exception:
                    pass
            labels.append(lab)
        new_host = ".".join(labels).lower()
        if self.fold_confusables:
            new_host = "".join(_CONFUSABLES.get(c, c) for c in new_host)
        return self._replace_host(sp, new_host)

    # ---- M3 ---------------------------------------------------------------
    def m3_noise(self, url: str) -> str:
        url = _NON_PRINTABLE.sub("", url)
        try:
            sp = urlsplit(url)
        except ValueError:
            return url
        path = re.sub(r"/{2,}", "/", sp.path)
        return urlunsplit((sp.scheme, sp.netloc, path, sp.query, sp.fragment))

    # ---- M4 ---------------------------------------------------------------
    def m4_ip(self, url: str) -> str:
        try:
            sp = urlsplit(url)
            host = sp.hostname
        except ValueError:
            return url
        if not host:
            return url
        ip = _normalize_ipv4(host)
        if ip is None or ip == host:
            return url
        return self._replace_host(sp, ip)

    # ---- helpers ----------------------------------------------------------
    @staticmethod
    def _replace_host(sp, new_host: str) -> str:
        userinfo, _, hostport = sp.netloc.rpartition("@")
        port = ""
        if hostport.startswith("["):
            return urlunsplit(sp)  # IPv6 literal: leave untouched
        if ":" in hostport:
            port = ":" + hostport.rsplit(":", 1)[1]
        netloc = (userinfo + "@" if userinfo else "") + new_host + port
        return urlunsplit((sp.scheme, netloc, sp.path, sp.query, sp.fragment))

    def _one_pass(self, u: str) -> str:
        if "M1" in self.enabled:
            u = self.m1_percent(u)
        if "M3" in self.enabled:
            u = self.m3_noise(u)
        if "M2" in self.enabled:
            u = self.m2_idn(u)
        if "M4" in self.enabled:
            u = self.m4_ip(u)
        return u

    def canonicalize_checked(self, raw_url: str):
        """Return (canonical_url, converged). Iterates the pipeline to a
        fixpoint (at most MAX_DECODE_PASSES passes).

        v1.1: scheme-less inputs (e.g. 'example.com/login') are parsed with a
        temporary 'http://' prefix so that host-level modules (M2, M4) can see
        the host; the prefix is removed again so P never adds a scheme."""
        added = not _HAS_SCHEME.match(raw_url)
        u = ("http://" + raw_url.lstrip("/")) if added else raw_url
        converged = False
        for _ in range(MAX_DECODE_PASSES):
            new = self._one_pass(u)
            if new == u:
                converged = True
                break
            u = new
        if added and u.startswith("http://"):
            u = u[len("http://"):]
        return u, converged

    def canonicalize(self, raw_url: str) -> str:
        return self.canonicalize_checked(raw_url)[0]


if __name__ == "__main__":
    P = URLPreprocessor()
    cyr = "p\u0430ypal"  # Latin 'p' + Cyrillic a + 'ypal'
    puny = "xn--" + cyr.encode("punycode").decode()
    tests = [
        ("a1 IDN/Punycode", f"http://{puny}.com/login", "http://paypal.com/login"),
        ("a1 raw Unicode host", f"http://{cyr}.com/login", "http://paypal.com/login"),
        ("a2 DWORD IP", "http://3232235777/auth", "http://192.168.1.1/auth"),
        ("a2 hex IP", "http://0xC0A80101/auth", "http://192.168.1.1/auth"),
        ("a2 octal IP", "http://0300.0250.0001.0001/auth", "http://192.168.1.1/auth"),
        ("a2 mixed radix", "http://0xC0.168.1.1/auth", "http://192.168.1.1/auth"),
        ("a3 ZWSP + slashes", "http://bank.com/%E2%80%8Bsecure//login///index.php",
         "http://bank.com/secure/login/index.php"),
        ("a4 over-percent", "http://%6C%6F%67%69%6E.target.com/verify",
         "http://login.target.com/verify"),
        ("reserved kept", "http://a.com/x%2Fy%3Fz", "http://a.com/x%2Fy%3Fz"),
        ("benign unchanged", "https://example.com/a/b?q=1#f", "https://example.com/a/b?q=1#f"),
        ("port + userinfo kept", "http://u:p@3232235777:8080/x", "http://u:p@192.168.1.1:8080/x"),
    ]
    ok = 0
    for name, inp, exp in tests:
        out = P.canonicalize(inp)
        good = out == exp
        ok += good
        print(f"{'PASS' if good else 'FAIL'}  {name}: {inp!r} -> {out!r}")
    print(f"{ok}/{len(tests)} passed")
