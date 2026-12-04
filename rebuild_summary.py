import json, numpy as np, pandas as pd
from scipy import stats

R = r'C:\Users\Josh\Desktop\DT-NCS-UPLOAD'
OLD = {
    'baseline': R + r'\batch_02\results\stage_a_full_20261124_091315_391055',
    'alpha_075': R + r'\batch_02\results\stage_a_full_20261125_035846_490619',
    'alpha_125': R + r'\batch_03\results\stage_a_full_20261126_021248_243744',
}
FIELDS = ['mean', 'standard_deviation', 'standard_error', 'ci_lower', 'ci_upper']

def summarize(df, arm_col, template):
    out = {}
    for metric, arms in template.items():
        out[metric] = {}
        for arm in arms:
            x = df.loc[df[arm_col] == arm, metric].astype(float).to_numpy()
            n = len(x)
            mean = float(x.mean())
            sd = float(x.std(ddof=1))
            se = sd / np.sqrt(n)
            h = stats.t.ppf(0.975, n - 1) * se
            out[metric][arm] = {'mean': mean, 'standard_deviation': sd,
                                'standard_error': float(se),
                                'ci_lower': float(mean - h),
                                'ci_upper': float(mean + h), 'n': int(n)}
    return out

def find_arm_col(df):
    for c in df.columns:
        if {'B1', 'B2', 'B3'} <= set(df[c].astype(str).unique()):
            return c
    raise SystemExit('Cannot find arm column. Columns: ' + str(list(df.columns)))

for name, folder in OLD.items():
    old_json = json.load(open(folder + r'\summary_statistics.json'))
    sm = pd.read_csv(folder + r'\shift_metrics.csv')
    arm_col = find_arm_col(sm)
    missing = [m for m in old_json if m not in sm.columns]
    if missing:
        raise SystemExit('Metrics missing from shift_metrics.csv: ' + str(missing))
    re = summarize(sm, arm_col, old_json)
    worst, bad_n = 0.0, 0
    for m in old_json:
        for a in old_json[m]:
            bad_n += int(old_json[m][a]['n'] != re[m][a]['n'])
            for f in FIELDS:
                worst = max(worst, abs(old_json[m][a][f] - re[m][a][f]))
    print(f'== {name}: validation on OLD data | arm column "{arm_col}" | max abs diff {worst:.3e} | n mismatches {bad_n}')
    if worst > 1e-6 or bad_n:
        raise SystemExit('Validation failed for ' + name + '; stop and send me this output.')
    new_sm = pd.read_csv(fr'merged\{name}\shift_metrics.csv')
    new = summarize(new_sm, find_arm_col(new_sm), old_json)
    with open(fr'merged\{name}\summary_statistics.json', 'w') as f:
        json.dump(new, f, indent=2)
    print(f'   wrote merged\\{name}\\summary_statistics.json (rows per arm: {new_sm[arm_col].value_counts().to_dict()})')
    for m in ('completed_tasks', 'final_fatigue', 'safety_violations', 'veto_events', 'well_being_score', 'overall_score'):
        print('   ', m, {a: round(new[m][a]['mean'], 4) for a in new[m]})