import pandas as pd, numpy as np

OLD = r'C:\Users\Josh\Desktop\DT-NCS-UPLOAD\batch_02\results\stage_a_full_20261124_091315_391055'
KEY = ['metric', 'arm_a', 'arm_b']

def fix(path):
    d = pd.read_csv(path)
    z = d['p_value'].isna() & (d['standard_deviation_difference'] == 0) & (d['mean_difference'] == 0)
    d.loc[z, ['t_statistic', 'p_value', 'cohens_d']] = [0.0, 1.0, 0.0]
    d.to_csv(path, index=False)
    left = d.isna().sum()
    print(path, '| zero-variance rows fixed:', int(z.sum()),
          '| NaN left:', {k: int(v) for k, v in left.items() if v})
    return d

for name in ('baseline', 'alpha_075', 'alpha_125'):
    fix(fr'merged\{name}\paired_comparisons.csv')
    fix(fr'merged\{name}\paired_comparisons_holm_120.csv')

old = pd.read_csv(OLD + r'\paired_comparisons_holm_120.csv')
new = pd.read_csv(r'merged\baseline\paired_comparisons_holm_120.csv')
m = old.merge(new, on=KEY, suffixes=('_o', '_n'))
nonb3 = m[(m.arm_a != 'B3') & (m.arm_b != 'B3')]
print('\nbaseline, rows without B3 (should equal old):', len(nonb3))
for c in old.columns:
    if c in KEY: continue
    a, b = nonb3[c + '_o'], nonb3[c + '_n']
    if pd.api.types.is_numeric_dtype(a):
        bad = (a.isna() != b.isna()).sum()
        mx = np.nanmax(np.abs(a.to_numpy(float) - b.to_numpy(float)))
        print(f'  {c}: NaN mismatches {bad}, max abs diff {mx:.2e}')
    else:
        print(f'  {c}: text mismatches {int((a != b).sum())}')