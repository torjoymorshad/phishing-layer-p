"""
round13_external_idn.py -- external validation of the frozen guards (G1-G3, guards.py) on internationalized domains
from the Majestic Million list (registrable domains ranked by referring subnets), domain-disjoint from the Tranco development set.

Protocol (Round 13):
 * guards.py is frozen before this script is run; its SHA-256 is checked against results/g3_freeze_record.json.
 * Every Majestic name containing a Punycode label is normalised (lower-case, trailing dot removed, leading 'www.'
   removed, Punycode decoded) and excluded if (a) the normalised name or (b) its registrable domain also occurs among
   the normalised names / registrable domains of the 1,483 Tranco IDNs used to design G3, or (c) it cannot be decoded.
 * Popularity-ranked names are presumed benign, not verified legitimate.
 * Majestic is one of Tranco's input lists, so the evaluation is domain-disjoint, not source-independent.
Reports per-script n, flags and exact Clopper-Pearson 95% CIs, for unique names and for one name per registrable
domain, plus an equal-size ASCII control sample (also Tranco-disjoint).
"""
import os, json, hashlib, sys, random
import pandas as pd
from scipy.stats import beta
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FREEZE = json.load(open(os.path.join(HERE, 'results', 'g3_freeze_record.json')))
assert hashlib.sha256(open(os.path.join(HERE, 'guards.py'), 'rb').read()).hexdigest() == FREEZE['sha256']['guards.py'], 'guards.py changed after freeze'
from guards import GUARDS, script_of, host_unicode
from common import domain_key
EXT = os.environ.get('MAJESTIC', '/home/claude/majestic/majestic_million.csv')
UMB = os.path.join(HERE, 'predictions', 'round13_external_idn_names.csv')
TRANCO = os.environ.get('TRANCO', '/home/claude/tranco/top-1m.csv')
def cp(k, n): return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))
def norm(d):
    d = str(d).strip().lower().rstrip('.')
    if d.startswith('www.'): d = d[4:]
    return d
def decoded(d):
    try: return host_unicode(d)
    except Exception: return None
def script_class(d):
    sc = set()
    for lab in host_unicode(d).split('.'):
        for c in lab:
            if c.isalpha():
                s = script_of(c)
                if s == 'LATIN' and ord(c) < 128: continue
                sc.add(s)
    if not sc: return 'ASCII_ONLY'
    return next(iter(sc)) if len(sc) == 1 else 'MULTI:' + '+'.join(sorted(sc))

tr = pd.read_csv(TRANCO, header=None, names=['rank', 'domain'])
tr_idn = tr[tr.domain.str.contains('xn--', na=False)].domain.map(norm)
dev_names = set(tr_idn) | {decoded(d) for d in tr_idn}
dev_reg = {domain_key(d) for d in tr_idn} | {domain_key(decoded(d)) for d in tr_idn if decoded(d)}
tr_all_reg = set(tr.domain.map(lambda d: domain_key(norm(d))))

ex = pd.read_csv(EXT, usecols=['GlobalRank', 'Domain'], keep_default_na=False).rename(columns={'GlobalRank': 'rank', 'Domain': 'domain'})
meta = {'file': os.path.basename(EXT), 'source': 'Majestic Million (top 1M registrable domains by referring subnets)', 'sha256': hashlib.sha256(open(EXT, 'rb').read()).hexdigest(),
        'rows': len(ex), 'obtained': 'file supplied by the author on 2026-12-06 (uploaded 23:27 KST); original download date not recorded', 'licence': 'CC BY 3.0 (Majestic)',
        'relation_to_tranco': 'Majestic is one of the input lists of Tranco; evaluation is domain-disjoint, not source-independent',
        'guards_sha256': FREEZE['sha256']['guards.py'], 'g3_frozen_at_utc': FREEZE['frozen_at_utc']}
E = ex[ex.domain.str.contains('xn--', na=False)].copy(); meta['rows_with_punycode'] = len(E)
E['n'] = E.domain.map(norm); E = E.drop_duplicates('n'); meta['unique_normalised'] = len(E)
E['dec'] = E.n.map(decoded); bad = E.dec.isna() | (E.dec == E.n); meta['excluded_undecodable'] = int(bad.sum()); E = E[~bad]
ov_name = E.n.isin(dev_names) | E.dec.isin(dev_names); meta['excluded_name_overlap_with_tranco_idn'] = int(ov_name.sum()); E = E[~ov_name]
E['reg'] = E.n.map(domain_key)
ov_reg = E.reg.isin(dev_reg) | E.dec.map(domain_key).isin(dev_reg); meta['excluded_registrable_overlap_with_tranco_idn'] = int(ov_reg.sum()); E = E[~ov_reg]
E['script'] = E.n.map(script_class)
asc_only = E.script == 'ASCII_ONLY'; meta['excluded_no_nonascii_letter'] = int(asc_only.sum()); E = E[~asc_only]
meta['final_unique_names'] = len(E); meta['final_registrable_domains'] = int(E.reg.nunique())
meta['also_in_tranco_top1m_by_registrable_domain'] = int(E.reg.isin(tr_all_reg).sum())
U = pd.read_csv(UMB); meta['overlap_with_umbrella_external_by_registrable_domain'] = int(E.reg.isin(set(U.reg)).sum())
for gn, gf in GUARDS.items(): E[gn] = E.n.map(gf)
A = ex[~ex.domain.str.contains('xn--', na=False)].copy(); A['n'] = A.domain.map(norm); A = A.drop_duplicates('n')
A['reg'] = A.n.map(domain_key); A = A[~A.reg.isin(dev_reg)]
A = A.sample(len(E), random_state=0)
for gn, gf in GUARDS.items(): A[gn] = A.n.map(gf)
def summarise(df):
    out = {}
    for s, g in df.groupby('script'):
        out[s] = {'n': len(g), **{gn: {'flagged': int(g[gn].sum()), 'rate': float(g[gn].mean()), 'cp95': cp(int(g[gn].sum()), len(g))} for gn in GUARDS}}
    out['ALL_IDN'] = {'n': len(df), **{gn: {'flagged': int(df[gn].sum()), 'rate': float(df[gn].mean()), 'cp95': cp(int(df[gn].sum()), len(df))} for gn in GUARDS}}
    return out
OUT = {'meta': meta, 'per_script_unique_names': summarise(E), 'per_script_one_per_registrable_domain': summarise(E.drop_duplicates('reg')),
       'ascii_control': {'n': len(A), **{gn: {'flagged': int(A[gn].sum()), 'cp95': cp(int(A[gn].sum()), len(A))} for gn in GUARDS}},
       'flagged_examples': {gn: E[E[gn]].dec.head(25).tolist() for gn in GUARDS}}
json.dump(OUT, open(os.path.join(HERE, 'results', 'results_round13b_majestic_idn.json'), 'w'), indent=1, ensure_ascii=False, default=float)
E[['rank', 'n', 'dec', 'reg', 'script'] + list(GUARDS)].to_csv(os.path.join(HERE, 'predictions', 'round13b_majestic_idn_names.csv'), index=False)
print(json.dumps(meta, indent=1, ensure_ascii=False))
for s, v in OUT['per_script_unique_names'].items(): print(f'{s:28s} n={v["n"]:4d} ' + '  '.join(f'{gn[:2]} {v[gn]["flagged"]:3d} [{v[gn]["cp95"][0]*100:.1f},{v[gn]["cp95"][1]*100:.1f}]' for gn in GUARDS))
print('ASCII control', OUT['ascii_control'])
print('G3 flagged', OUT['flagged_examples']['G3_uts39_aligned'])
