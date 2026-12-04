import pandas as pd, numpy as np

d = pd.read_csv(r'merged\b3_paired_contrasts.csv')

def holm(p):
    p = np.asarray(p, float)
    out = np.full(len(p), np.nan)
    ok = ~np.isnan(p)
    idx = np.where(ok)[0]
    order = idx[np.argsort(p[idx])]
    m = len(order)
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, (m - i) * p[j])
        out[j] = min(1.0, run)
    return out

def family(r):
    if r.rate == 'baseline':
        if r.metric == 'final_fatigue' and r.comparator in ('B2', 'B3a', 'B3b'):
            return 'primary_baseline'
        return 'secondary_baseline'
    return 'sensitivity_' + r.rate

d['family'] = d.apply(family, axis=1)
d['p_holm'] = np.nan
for f, g in d.groupby('family'):
    d.loc[g.index, 'p_holm'] = holm(g.wilcoxon_p_raw.values)
d['significant_0.05'] = d.p_holm < 0.05
d = d.sort_values(['family', 'rate', 'comparator', 'metric'])
d.to_csv(r'merged\b3_paired_contrasts_holm.csv', index=False)
cols = ['family', 'rate', 'comparator', 'metric', 'mean_diff', 'ci_lo', 'ci_hi',
        'wilcoxon_p_raw', 'p_holm', 'significant_0.05']
print(d[cols].round(4).to_string(index=False))