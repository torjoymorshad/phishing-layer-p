"""Shared helpers (identical to run_experiments_v8.py): URL parsing, features, attacks, defences, models."""
import re, os, sys
from urllib.parse import unquote
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from url_preprocessor import URLPreprocessor
# ---------------------------------------------------------------- URL helpers
_SPLIT = re.compile(r'^([A-Za-z][A-Za-z0-9+.-]*://)?([^/?#]*)(.*)$', re.S)
def split_url(url):
    m = _SPLIT.match(url); return m.group(1) or '', m.group(2), m.group(3)
def host_of(url):
    _, auth, _ = split_url(url)
    h = auth.rsplit('@', 1)[-1]
    if not h.startswith('['): h = h.split(':')[0]
    return h
def with_host(url, new_host):
    sch, auth, rest = split_url(url)
    ui, sep, hp = auth.rpartition('@')
    port = ''
    if ':' in hp and not hp.startswith('['): port = ':' + hp.split(':', 1)[1]
    return sch + (ui + '@' if sep else '') + new_host + port + rest
_SLD = {'co', 'com', 'net', 'org', 'gov', 'ac', 'edu', 'or', 'ne', 'go'}
def domain_key(url):
    h = host_of(url).lower().strip('.')
    if re.fullmatch(r'[\d.]+', h): return h
    lab = h.split('.')
    if len(lab) >= 3 and lab[-2] in _SLD and len(lab[-1]) == 2: return '.'.join(lab[-3:])
    return '.'.join(lab[-2:])

# ---------------------------------------------------------------- features
def lexical(url):
    u = url.lower(); h = host_of(url); L = max(len(url), 1)
    return [any(u.endswith(t) or ('.' + t.strip('.') + '/') in u for t in
                ['.xyz', '.cf', '.tk', '.gq', '.ml', '.top', '.pw', '.cc']),
            bool(re.fullmatch(r'[\d.]+', h)), '@' in u, u.count('.'), u.count('-'),
            u.count('/'), u.count('?'), u.count('='), u.count('&'), u.count('%'),
            len(url), len(h), len(url) - len(h),
            sum(c.isdigit() for c in h) / max(len(h), 1), u.startswith('https'),
            h.count('.'), 'xn--' in h.lower(),
            any(c in url for c in '​‌‍﻿'), '//' in split_url(url)[2],
            sum(c.isupper() for c in url) / L]
class Featurizer:
    def __init__(self):
        self.tf = TfidfVectorizer(analyzer='char', ngram_range=(3, 4),
                                  max_features=600, lowercase=True, dtype=np.float32)
    def fit(self, urls): self.tf.fit(urls); return self
    def transform(self, urls):
        return np.hstack([np.asarray([lexical(u) for u in urls], dtype=np.float32),
                          self.tf.transform(urls).toarray()])

# ---------------------------------------------------------------- attacks
CONF = {'a': 'а', 'e': 'е', 'o': 'о', 'p': 'р',
        'c': 'с', 'x': 'х', 'y': 'у', 'i': 'і'}
def a1_idn(u, r):
    h = host_of(u); lab = h.split('.')
    if len(lab) < 2: return u
    i = r.randint(0, len(lab) - 2)            # never the TLD
    new = ''.join(CONF[c] if c in CONF and r.random() < 0.6 else c for c in lab[i])
    if new == lab[i]: return u
    try: lab[i] = new.encode('idna').decode('ascii')
    except Exception: return u
    return with_host(u, '.'.join(lab))
def a2_ipv4(u, r):
    m = re.fullmatch(r'(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})', host_of(u))
    if not m: return u
    o = [int(x) for x in m.groups()]
    if max(o) > 255: return u
    d = (o[0] << 24) | (o[1] << 16) | (o[2] << 8) | o[3]
    return with_host(u, str(d) if r.random() < 0.5 else hex(d))
def a3_noise(u, r):
    if r.random() < 0.5:
        h = host_of(u)
        if len(h) < 2: return u
        p = r.randint(1, len(h) - 1)
        return with_host(u, h[:p] + '​' + h[p:])
    sch, auth, rest = split_url(u)
    if '/' not in rest: return u
    return sch + auth + rest.replace('/', '//', 1)
def a4_overpct(u, r):
    h = host_of(u)
    new = ''.join('%{:02X}'.format(ord(c)) if c.isalpha() and r.random() < 0.8 else c for c in h)
    return u if new == h else with_host(u, new)
BRANDS = ['paypal', 'apple', 'microsoft', 'google', 'amazon', 'netflix']
def a5_brand(u, r):
    return with_host(u, BRANDS[r.randint(0, 5)] + '-secure.' + host_of(u))
ATTACKS = {'a1_idn': a1_idn, 'a2_ipv4': a2_ipv4, 'a3_noise': a3_noise,
           'a4_overpct': a4_overpct, 'a5_brand': a5_brand}

# ---------------------------------------------------------------- defences
P = {'full': URLPreprocessor(("M1", "M2", "M3", "M4")),
     '-M1': URLPreprocessor(("M2", "M3", "M4")), '-M2': URLPreprocessor(("M1", "M3", "M4")),
     '-M3': URLPreprocessor(("M1", "M2", "M4")), '-M4': URLPreprocessor(("M1", "M2", "M3"))}
DEF = {'none': lambda u: u, 'naive': lambda u: unquote(u), 'P': P['full'].canonicalize}
for k in ['-M1', '-M2', '-M3', '-M4']: DEF['P' + k] = P[k].canonicalize

MODELS = {'RF': lambda s: RandomForestClassifier(n_estimators=100, max_depth=20, n_jobs=2, random_state=s),
          'HGB': lambda s: HistGradientBoostingClassifier(learning_rate=0.05, max_depth=6, max_iter=150, random_state=s)}

