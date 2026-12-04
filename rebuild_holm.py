import pandas as pd, numpy as np

R = r'C:\Users\Josh\Desktop\DT-NCS-UPLOAD'
OLD_BASE = R + r'\batch_02\results\stage_a_full_20261124_091315_391055'
KEY = ['metric', 'arm_a', 'arm_b']

def holm(p):
    p = np.asarray(p, float)
    m = len(p)
    order = np.argsort(p, kind='stable')
    adj = np.empty(m)
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, (m - i) * p[j])
        adj[j] = min(1.0, run)
    return adj

ref_full = pd.read_csv(OLD_BASE + r'\paired_comparisons_holm_120.csv')
ref = ref_full[KEY]
cols = list(ref_full.columns)
method = ref_full['adjustment_method'].iloc[0]
note = ref_full['confidence_interval_note'].iloc[0]

old_pc = pd.read_csv(OLD_BASE + r'\paired_comparisons.csv')
m = ref.merge(old_pc, on=KEY, how='left')
m['holm_p_value'] = holm(m['p_value'].fillna(1.0))
diff = np.abs(m['holm_p_value'].to_numpy() - ref_full['holm_p_value'].to_numpy())
print('VALIDATION on old baseline: rows', len(m), '| max abs diff in holm_p_value', f'{diff.max():.3e}')
if diff.max() > 1e-9:
    raise SystemExit('Holm does not match the original; stop and send me this output.')

for name in ('baseline', 'alpha_075', 'alpha_125'):
    d = pd.read_csv(fr'merged\{name}\paired_comparisons.csv')
    mm = ref.merge(d, on=KEY, how='left')
    print(f'\n{name}: matched rows', mm['p_value'].notna().sum(), 'of', len(ref))
    mm['holm_p_value'] = holm(mm['p_value'].fillna(1.0))
    mm['holm_family_size'] = len(mm)
    mm['adjustment_method'] = method
    mm['confidence_interval_note'] = note
    mm = mm[cols]
    mm.to_csv(fr'merged\{name}\paired_comparisons_holm_120.csv', index=False)
    b3 = mm[(mm.arm_a == 'B3') | (mm.arm_b == 'B3')]
    print(b3[['metric', 'arm_a', 'arm_b', 'mean_difference', 'p_value', 'holm_p_value']]
          .query("metric in ['final_fatigue','completed_tasks','overall_score']").round(5).to_string(index=False))
print('\nsaved')