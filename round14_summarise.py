"""round14_summarise.py -- unconditional post-attack phishing recall and miss rates (Round 14, Comment 2).

For every phishing test URL u the attacker submits T(u) if the tactic yields a valid URL (applicable), otherwise the
original u. Post-attack recall = fraction of ALL phishing test URLs flagged after this substitution (baseline misses
included); miss rate = 1 - post-attack recall. Clean recall (same defended detector, original URLs) is reported
alongside, so that recall lost to the attack = clean recall - post-attack recall. Conditional ASR (evaded / detected)
is recomputed from the same rows for reference.
Two attacker models are reported. BLIND: the tactic is applied to every phishing URL where it yields a valid URL.
SELECTIVE (per-URL oracle, the worst case for the defender): the attacker applies a tactic only where it turns a detected
URL into a miss, so post-attack recall = (detected - evaded) / |Q|; for a set of tactics the attacker uses any tactic of
the set that evades. Without defense, blind application often RAISES recall because obfuscated URLs look unusual.
Uncertainty: pooled values are descriptive; dependence-aware intervals resample registrable domains within each
seed (B = 1,000) and the per-seed range is reported."""
import os, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
B = 1000

def summarise(R, keys):
    R = R.copy()
    R['post_eff'] = np.where(R.applicable == 1, R.post_detected, R.detected)
    out = {}
    rng = np.random.default_rng(0)
    for k, g in R.groupby(keys, observed=True):
        n = len(g); rc = g.detected.mean(); rp = g.post_eff.mean()
        app = g[g.applicable == 1]; det = app[app.detected == 1]
        per_seed = {int(sd): [float(z.detected.mean()), float(z.post_eff.mean())] for sd, z in g.groupby('seed')}
        # domain-clustered bootstrap of post-attack recall and of the recall loss, within seed
        reps_p, reps_l = [], []
        grp = []
        for sd, z in g.groupby('seed'):
            d = z.groupby('dom', observed=True).agg(n=('post_eff', 'size'), p=('post_eff', 'sum'), c=('detected', 'sum'))
            grp.append(d[['n', 'p', 'c']].to_numpy())
        tot = np.zeros((B, 3))
        for a in grp:
            step = max(1, 2_000_000 // max(len(a), 1))
            for b0 in range(0, B, step):
                b1 = min(B, b0 + step)
                tot[b0:b1] += a[rng.integers(0, len(a), size=(b1 - b0, len(a)))].sum(1)
        reps_p = tot[:, 1] / tot[:, 0]; reps_l = (tot[:, 2] - tot[:, 1]) / tot[:, 0]
        out['|'.join(map(str, k))] = {
            'n_phishing': int(n), 'n_applicable': int(len(app)), 'recall_clean': float(rc), 'recall_post_attack': float(rp),
            'miss_rate_post_attack': float(1 - rp), 'recall_lost': float(rc - rp),
            'recall_post_attack_cluster95': [float(np.quantile(reps_p, .025)), float(np.quantile(reps_p, .975))],
            'recall_lost_cluster95': [float(np.quantile(reps_l, .025)), float(np.quantile(reps_l, .975))],
            'per_seed_recall_clean_post': per_seed,
            'asr_conditional': [int(det.evaded.sum()), int(len(det))]}
    return out

def selective(R, keys, sets):
    R = R.copy(); R['ev'] = ((R.applicable == 1) & (R.evaded == 1)).astype(int)
    out = {}; rng = np.random.default_rng(1)
    for name, tac in sets.items():
        S = R[R.attack.isin(tac)]
        W = S.groupby(keys + ['seed', 'url_idx'], observed=True).agg(det=('detected', 'max'), ev=('ev', 'max'), dom=('dom', 'first')).reset_index()
        W['ok'] = ((W.det == 1) & (W.ev == 0)).astype(int)
        for k, g in W.groupby(keys, observed=True):
            tot = np.zeros((B, 2)); grp = []
            for sd, z in g.groupby('seed'):
                d = z.groupby('dom', observed=True).agg(n=('ok', 'size'), o=('ok', 'sum')); a = d[['n', 'o']].to_numpy()
                step = max(1, 2_000_000 // max(len(a), 1))
                for b0 in range(0, B, step):
                    b1 = min(B, b0 + step); tot[b0:b1] += a[rng.integers(0, len(a), size=(b1 - b0, len(a)))].sum(1)
            r = tot[:, 1] / tot[:, 0]
            out['|'.join(map(str, k)) + '|' + name] = {'n_phishing': int(len(g)), 'recall_clean': float(g.det.mean()), 'recall_selective': float(g.ok.mean()),
                'miss_rate_selective': float(1 - g.ok.mean()), 'recall_selective_cluster95': [float(np.quantile(r, .025)), float(np.quantile(r, .975))],
                'per_seed': {int(sd): float(z.ok.mean()) for sd, z in g.groupby('seed')}}
    return out

OUT = {'meta': {'definition': 'post-attack URL = T(u) if the tactic yields a WHATWG-valid change, else u; recall over ALL phishing test URLs',
                'bootstrap': f'registrable-domain clusters resampled within each seed, B = {B}'}}
p10 = os.path.join(HERE, 'predictions', 'predictions_round14_unconditional.csv.gz')
if not os.path.exists(p10): p10 = p10[:-3] + '.xz'
if os.path.exists(p10):
    R = pd.read_csv(p10, usecols=['setting', 'seed', 'model', 'cond', 'attack', 'url_idx', 'dom', 'applicable', 'detected', 'evaded', 'post_detected'], dtype={'setting': 'category', 'model': 'category', 'cond': 'category', 'attack': 'category', 'dom': 'category'})
    OUT['round10_conditions'] = summarise(R, ['setting', 'model', 'cond', 'attack'])
    T5 = ['a1_idn', 'a2_ipv4', 'a3_noise', 'a4_overpct', 'a5_brand']
    OUT['round10_selective'] = selective(R, ['setting', 'model', 'cond'], {**{a: [a] for a in T5}, 'any_a1-a4': T5[:4], 'any_a1-a5': T5})
    OUT['round10_rerun_check'] = {k: v for k, v in json.load(open(os.path.join(HERE, 'results', 'round14_rerun_check.json'))).items() if k in ('checked', 'mismatches')}
p11 = os.path.join(HERE, 'predictions', 'predictions_round14b_unconditional.csv.gz')
if not os.path.exists(p11): p11 = p11[:-3] + '.xz'
if os.path.exists(p11):
    R = pd.read_csv(p11); R = R[R.model.isin(['RF', 'HGB', 'CharCNN'])]
    OUT['round11_conditions'] = summarise(R, ['model', 'cond', 'attack'])
    A11 = sorted(R.attack.unique())
    OUT['round11_selective'] = selective(R, ['model', 'cond'], {**{a: [a] for a in A11}, 'any_round11': A11})
    OUT['round11_rerun_check'] = {k: v for k, v in json.load(open(os.path.join(HERE, 'results', 'round14b_rerun_check.json'))).items() if k in ('checked', 'mismatches')}
json.dump(OUT, open(os.path.join(HERE, 'results', 'results_round14_unconditional.json'), 'w'), indent=1)
print('written', [k for k in OUT])
