import pandas as pd, numpy as np, os
from scipy import stats

R = r'C:\Users\Josh\Desktop\DT-NCS-UPLOAD'
runs = {
 'baseline': (R+r'\batch_02\results\stage_a_full_20261124_091315_391055', r'results\stage_a_full_20261203_165839_165511'),
 'alpha_075': (R+r'\batch_02\results\stage_a_full_20261125_035846_490619', r'results\stage_a_full_20261203_192245_466517'),
 'alpha_125': (R+r'\batch_03\results\stage_a_full_20261126_021248_243744', r'results\stage_a_full_20261203_213527_871001'),
}
metrics = ['final_fatigue', 'completed_tasks', 'overall_score']
os.makedirs('merged', exist_ok=True)
rows = []
for name, (old, new) in runs.items():
    o = pd.read_csv(old + r'\shift_metrics.csv')
    n = pd.read_csv(new + r'\shift_metrics.csv')
    assert (n.arm == 'B3').all() and len(n) == 30, name
    ob = o[o.arm == 'B3'].sort_values('scenario_id').reset_index(drop=True)
    nb = n.sort_values('scenario_id').reset_index(drop=True)
    assert (ob.scenario_id == nb.scenario_id).all(), 'scenario mismatch'
    print(f'\n== {name}: old vs new B3')
    for m in metrics:
        d = (nb[m] - ob[m]).abs()
        print(f'  {m}: old mean {ob[m].mean():.4f} new mean {nb[m].mean():.4f} '
              f'max |diff| {d.max():.4f} scenarios changed {(d > 1e-9).sum()}/30')
    merged = pd.concat([o[o.arm != 'B3'], n]).sort_values(['scenario_id', 'arm'])
    merged.to_csv(f'merged\\{name}_shift_metrics.csv', index=False)
    b3 = merged[merged.arm == 'B3'].set_index('scenario_id')
    for comp in ['B1', 'B2', 'B3a', 'B3b']:
        c = merged[merged.arm == comp].set_index('scenario_id').loc[b3.index]
        for m in metrics:
            d = (b3[m] - c[m]).to_numpy()
            se = d.std(ddof=1) / np.sqrt(len(d))
            lo, hi = d.mean() - stats.t.ppf(0.975, len(d)-1) * se, d.mean() + stats.t.ppf(0.975, len(d)-1) * se
            try:
                p = stats.wilcoxon(d).pvalue
            except ValueError:
                p = np.nan
            rows.append(dict(rate=name, comparator=comp, metric=m, b3_mean=b3[m].mean(),
                             comp_mean=c[m].mean(), mean_diff=d.mean(), ci_lo=lo, ci_hi=hi,
                             wilcoxon_p_raw=p, b3_better_n=int((d < 0).sum() if m == 'final_fatigue' else (d > 0).sum())))
out = pd.DataFrame(rows)
out.to_csv('merged\\b3_paired_contrasts.csv', index=False)
print(out.round(4).to_string())