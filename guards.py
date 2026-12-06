"""guards.py -- host-script guards applied to the host of P(u) (Punycode decoded by P).

G1 mixed_script   : flag if any host label contains letters of more than one Unicode script (ASCII Latin counts
                    as LATIN). Round 11 'mixed_script'.
G2 script_guard   : G1, or any non-ASCII letter of the Latin script. Round 11 'latin_ext_or_mixed' (v13).
G3 uts39_aligned  : designed in Round 12 after G1/G2 were seen to flag legitimate Japanese, Korean and accented-Latin
                    domains. A label is allowed if its scripts form one of the UTS #39 'Highly Restrictive'
                    combinations: a single script; Latin+Han+Hiragana+Katakana; Latin+Han+Bopomofo; Latin+Han+Hangul
                    (or subsets containing the non-Latin part). It is flagged otherwise, or if it contains a Latin
                    letter outside ASCII, Latin-1 Supplement/Latin Extended-A (U+00C0-U+017F) and Latin Extended
                    Additional (U+1E00-U+1EFF), i.e. IPA-extension look-alikes such as U+0251 or U+0261.
                    G3 inspects the host after P with confusable folding disabled, so that legitimate single-script
                    Cyrillic/Greek labels are not turned into mixed-script labels by the folding step.
"""
import unicodedata
from url_preprocessor import URLPreprocessor
from common import host_of
_P = URLPreprocessor()
_P_NOFOLD = URLPreprocessor(fold_confusables=False)   # G3 inspects scripts before confusable folding

def script_of(c):
    try: w = unicodedata.name(c).split()[0]
    except ValueError: return 'UNKNOWN'
    if w == 'CJK': return 'HAN'
    if w in ('HIRAGANA', 'KATAKANA', 'KATAKANA-HIRAGANA', 'HALFWIDTH'): return 'KANA'
    return w

def host_unicode(u):
    out = []
    for lab in host_of(u).lower().split('.'):
        if lab.startswith('xn--'):
            try: lab = lab[4:].encode('ascii').decode('punycode')
            except Exception: pass
        out.append(lab)
    return '.'.join(out)

def _labels(u, fold=True): return host_unicode((_P if fold else _P_NOFOLD).canonicalize(u)).split('.')
def _scripts(lab): return {script_of(c) for c in lab if c.isalpha()}

def g1_mixed(u): return any(len(_scripts(l)) > 1 for l in _labels(u))
def g2_script(u):
    for l in _labels(u):
        if len(_scripts(l)) > 1 or any(ord(c) > 127 and script_of(c) == 'LATIN' for c in l if c.isalpha()): return True
    return False
_ALLOWED = [{'HAN', 'KANA'}, {'HAN', 'BOPOMOFO'}, {'HAN', 'HANGUL'}]
def _ok_latin(c): return ord(c) < 128 or 0x00C0 <= ord(c) <= 0x017F or 0x1E00 <= ord(c) <= 0x1EFF
def g3_uts39(u):
    for l in _labels(u, fold=False):
        sc = _scripts(l)
        if any(script_of(c) == 'LATIN' and not _ok_latin(c) for c in l if c.isalpha()): return True
        if len(sc) <= 1: continue
        rest = sc - {'LATIN'}
        if len(rest) <= 1 and len(sc) == 2 and rest <= {'HAN', 'KANA', 'BOPOMOFO', 'HANGUL'}: continue   # Latin + one CJK script
        if any(rest <= a for a in _ALLOWED): continue
        return True
    return False
GUARDS = {'G1_mixed_script': g1_mixed, 'G2_script_guard': g2_script, 'G3_uts39_aligned': g3_uts39}
