"""round12_string_changes.py -- share of Kaggle-sample URL strings changed by P and by naive unquote(), per class.
Replaces three constants that earlier manuscript versions carried from an unreleased audit script."""
import os, json
import pandas as pd
from urllib.parse import unquote
from url_preprocessor import URLPreprocessor
HERE = os.path.dirname(os.path.abspath(__file__))
KAGGLE = os.environ.get('KAGGLE', '/mnt/user-data/uploads/phishing_site_urls.csv')
kag = pd.read_csv(KAGGLE).drop_duplicates('URL')
amb = kag.groupby('URL')['Label'].nunique(); kag = kag[~kag.URL.isin(amb[amb > 1].index)]
kag['y'] = (kag.Label == 'bad').astype(int)
df = pd.concat([kag[kag.y == 1].sample(25000, random_state=0), kag[kag.y == 0].sample(25000, random_state=0)]).reset_index(drop=True)
P = URLPreprocessor()
out = {}
for y, name in [(0, 'benign'), (1, 'phishing')]:
    u = df[df.y == y].URL
    out[name] = {'n': int(len(u)), 'changed_by_P_pct': float((u.map(P.canonicalize) != u).mean() * 100), 'changed_by_naive_pct': float((u.map(unquote) != u).mean() * 100)}
json.dump(out, open(os.path.join(HERE, 'results', 'results_round12_string_changes.json'), 'w'), indent=1)
print(out)
