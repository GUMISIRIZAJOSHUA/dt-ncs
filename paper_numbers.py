import pandas as pd, numpy as np
from scipy import stats

RATES = {'low': 'alpha_075', 'base': 'baseline', 'high': 'alpha_125'}
def sm(r): return pd.read_csv(fr'merged\{r}\shift_metrics.csv')
def hp(r, metric, a, b):
    h = pd.read_csv(fr'merged\{r}\paired_comparisons_holm_120.csv')
    q = h[(h.metric == metric) & (((h.arm_a == a) & (h.arm_b == b)) | ((h.arm_a == b) & (h.arm_b == a)))]
    return float(q.holm_p_value.iloc[0])
def diffs(m, a, b, col):
    x = m[m.arm == a].set_index('scenario_id')[col]
    y = m[m.arm == b].set_index('scenario_id')[col]
    return x - y.reindex(x.index)
def stat(d, crit):
    se = d.std(ddof=1) / np.sqrt(len(d))
    return d.mean(), d.mean() - crit * se, d.mean() + crit * se

b = sm('baseline')
T = stats.t.ppf(0.975, 29)
print('TABLE 6.2 (baseline)')
g = b.groupby('arm')
t = pd.DataFrame({'total_jobs': g.completed_tasks.sum(), 'thr': g.throughput_tasks_per_hour.mean(),
                  'fatigue': g.final_fatigue.mean(), 'unsafe': g.safety_violations.mean(),
                  'energy_job': g.energy_per_task_kj.mean(), 'overall': g.overall_score.mean()})
print(t.round({'thr': 3, 'fatigue': 4, 'unsafe': 2, 'energy_job': 3, 'overall': 4}).to_string())

print('\n6.2.1 termination-time ranges over all 150 rows')
for c in ('observation_time_s', 'dispatch_end_time_s', 'makespan_s'):
    print(' ', c, round(b[c].min(), 3), round(b[c].max(), 3))

print('\nTABLE 6.3 (B3 minus B2, t-interval, Holm-120)')
for col in ('completed_tasks', 'throughput_tasks_per_hour', 'energy_per_task_kj', 'final_fatigue', 'safety_violations', 'overall_score'):
    m, lo, hi = stat(diffs(b, 'B3', 'B2', col), T)
    print(f'  {col}: {m:+.4f} [{lo:+.4f}, {hi:+.4f}] holm p {hp("baseline", col, "B3", "B2"):.5f}')

d = diffs(b, 'B3', 'B2', 'completed_tasks')
print('\n6.2.2 B3 vs B2 completed jobs: fewer', int((d < 0).sum()), 'tied', int((d == 0).sum()), 'higher', int((d > 0).sum()), '| total diff', int(d.sum()))
for o in ('B3a', 'B3b'):
    print(f'  B3 vs {o}: total jobs diff {int(diffs(b, "B3", o, "completed_tasks").sum())}')

print('\n6.2.3 baseline contrasts (mean diff, holm p)')
for a, c in (('B3', 'B3a'), ('B3', 'B3b'), ('B3a', 'B2'), ('B3b', 'B3a')):
    for col in ('throughput_tasks_per_hour', 'final_fatigue', 'overall_score', 'safety_violations'):
        print(f'  {a}-{c} {col}: {diffs(b, a, c, col).mean():+.5f} holm p {hp("baseline", col, a, c):.5f}')

print('\nTABLE 6.4 B3 row (fatigue 3dp, throughput 2dp)')
print('  ', [(k, round(sm(r)[sm(r).arm == 'B3'].final_fatigue.mean(), 3), round(sm(r)[sm(r).arm == 'B3'].throughput_tasks_per_hour.mean(), 3)) for k, r in RATES.items()])

print('\nTABLE 6.5 (normal approx 1.96) and Holm p for fatigue')
for a, c in (('B3', 'B2'), ('B3', 'B3b')):
    for k, r in RATES.items():
        m = sm(r)
        f = stat(diffs(m, a, c, 'final_fatigue'), 1.96)
        th = stat(diffs(m, a, c, 'throughput_tasks_per_hour'), 1.96)
        print(f'  {a}-{c} {k}: fatigue {f[0]:+.3f} [{f[1]:+.3f}, {f[2]:+.3f}] holm {hp(r, "final_fatigue", a, c):.5f} | throughput {th[0]:+.3f} [{th[1]:+.3f}, {th[2]:+.3f}]')