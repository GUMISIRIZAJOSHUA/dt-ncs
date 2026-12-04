import pandas as pd, numpy as np, os, itertools
from scipy import stats

R = r'C:\Users\Josh\Desktop\DT-NCS-UPLOAD'
OLD = {
 'baseline': R+r'\batch_02\results\stage_a_full_20261124_091315_391055',
 'alpha_075': R+r'\batch_02\results\stage_a_full_20261125_035846_490619',
 'alpha_125': R+r'\batch_03\results\stage_a_full_20261126_021248_243744',
}

def paired(df, metrics, arms):
    wide = {m: df.pivot(index='scenario_id', columns='arm', values=m) for m in metrics}
    rows = []
    for m in metrics:
        for a, b in itertools.permutations(arms, 2):
            d = (wide[m][a] - wide[m][b]).to_numpy(float)
            n = len(d); mean = d.mean(); sd = d.std(ddof=1); se = sd / np.sqrt(n)
            t = mean / se if se > 0 else np.nan
            p = 2 * stats.t.sf(abs(t), n - 1) if se > 0 else np.nan
            crit = stats.t.ppf(0.975, n - 1)
            rows.append(dict(metric=m, arm_a=a, arm_b=b, mean_difference=mean,
                             standard_deviation_difference=sd, standard_error_difference=se,
                             ci_lower=mean - crit * se, ci_upper=mean + crit * se,
                             t_statistic=t, degrees_of_freedom=n - 1, p_value=p,
                             cohens_d=mean / sd if sd > 0 else np.nan))
    return pd.DataFrame(rows)

for name, old in OLD.items():
    o_pc = pd.read_csv(old + r'\paired_comparisons.csv')
    metrics = list(dict.fromkeys(o_pc.metric))
    arms = sorted(set(o_pc.arm_a))
    o_sm = pd.read_csv(old + r'\shift_metrics.csv')
    chk = paired(o_sm, metrics, arms).merge(o_pc, on=['metric', 'arm_a', 'arm_b'], suffixes=('_new', '_old'))
    print(f'\n== {name}: validation on OLD data ({len(chk)} rows of {len(o_pc)})')
    for c in ['mean_difference', 'ci_lower', 'ci_upper', 'p_value', 'cohens_d']:
        print(f'  {c}: max abs diff {np.nanmax(np.abs(chk[c+"_new"] - chk[c+"_old"])):.3e}')
    m_sm = pd.read_csv(fr'merged\{name}_shift_metrics.csv')
    new_pc = paired(m_sm, metrics, arms)
    os.makedirs(fr'merged\{name}', exist_ok=True)
    m_sm.to_csv(fr'merged\{name}\shift_metrics.csv', index=False)
    new_pc.to_csv(fr'merged\{name}\paired_comparisons.csv', index=False)
    print(f'  wrote merged\\{name}\\paired_comparisons.csv ({len(new_pc)} rows)')