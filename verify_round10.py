"""verify_round10.py -- recompute every pooled ASR count in results_round10.json from the released
per-URL outcome files (predictions/round10/outcomes_<setting>.csv.gz). No dataset or model needed."""
import json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, 'results', 'results_round10.json')))['asr']
n = bad = 0
for st in ('kaggle', 'phi_within', 'cross_as_is', 'cross_scheme_stripped', 'cross_phi'):
    O = pd.read_csv(os.path.join(HERE, 'predictions', 'round10', f'outcomes_{st}.csv.gz'))
    O = O[O.detected == 1]
    for (m, c, a), g in O.groupby(['model', 'cond', 'attack']):
        ref = R[st][m][a][c]; n += 1
        if (int(g.evaded.sum()), len(g)) != (ref['evaded'], ref['detected']):
            bad += 1; print('MISMATCH', st, m, c, a, int(g.evaded.sum()), len(g), ref['evaded'], ref['detected'])
print(f'{n} pooled counts checked, {bad} mismatches'); sys.exit(1 if bad else 0)
