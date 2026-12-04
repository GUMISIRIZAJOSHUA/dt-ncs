import os, sys, numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
sys.path.insert(0, os.getcwd())
from src.visualization import (plot_safety_violations, plot_fatigue,
    plot_throughput_energy_tradeoff, plot_wellbeing_productivity_tradeoff)

R = r'C:\Users\Josh\Desktop\DT-NCS-UPLOAD'
OLD = {
    'baseline': R + r'\batch_02\results\stage_a_full_20261124_091315_391055',
    'alpha_075': R + r'\batch_02\results\stage_a_full_20261125_035846_490619',
    'alpha_125': R + r'\batch_03\results\stage_a_full_20261126_021248_243744',
}
PNG4 = ['safety_violations.png', 'final_fatigue.png',
        'throughput_energy_tradeoff.png', 'wellbeing_productivity_tradeoff.png']
OLD_SENS = {
    0.00075: r"results\stage_a_full_20261125_035846_490619",
    0.001: r"results\stage_a_full_20261125_145934_824098",
    0.00125: r"results\stage_a_full_20261126_021248_243744",
}
NEW_SENS = {0.00075: r'merged\alpha_075', 0.001: r'merged\baseline', 0.00125: r'merged\alpha_125'}

def draw4(csv, outdir):
    rows = pd.read_csv(csv).to_dict('records')
    plot_safety_violations(rows, outdir)
    plot_fatigue(rows, outdir)
    plot_throughput_energy_tradeoff(rows, outdir)
    plot_wellbeing_productivity_tradeoff(rows, outdir)

def cmp(a, b):
    A, B = mpimg.imread(a), mpimg.imread(b)
    if A.shape != B.shape:
        return 'SHAPE DIFFERS %s vs %s' % (A.shape, B.shape)
    return 'max pixel diff %.4f' % float(np.abs(A - B).max())

def sensitivity(data, OUT):
    os.makedirs(OUT, exist_ok=True)
    ALPHAS = list(data)
    ARMS = ["B1", "B2", "B3a", "B3b", "B3"]

    def paired(m, a, b, col):
        x = m[m.arm == a].set_index("scenario_id")[col]
        y = m[m.arm == b].set_index("scenario_id")[col]
        d = (x - y.reindex(x.index)).dropna()
        se = d.std(ddof=1) / np.sqrt(len(d))
        return d.mean(), 1.96 * se

    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    for arm in ARMS:
        ys = [data[a][data[a].arm == arm]["final_fatigue"].mean() for a in ALPHAS]
        ax.plot(ALPHAS, ys, marker="o", label=arm)
    ax.set_xticks(ALPHAS)
    ax.set_xlabel("Fatigue accumulation rate (alpha, per s)")
    ax.set_ylabel("Mean endpoint fatigue (0-1)")
    ax.set_title("Endpoint fatigue by arm and accumulation rate")
    ax.legend(ncol=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig1_fatigue_by_arm.png"), dpi=200)
    plt.close(fig)

    contrasts = [("B3", "B2"), ("B3a", "B2"), ("B3", "B3b")]
    metrics = [("final_fatigue", "Delta endpoint fatigue"),
               ("throughput_tasks_per_hour", "Delta throughput (tasks/h)")]
    fig, axes = plt.subplots(2, 1, figsize=(7, 8), sharex=True)
    width = 0.18
    for ax, (col, label) in zip(axes, metrics):
        for i, (a, b) in enumerate(contrasts):
            xs, ms, es = [], [], []
            for j, al in enumerate(ALPHAS):
                mean, err = paired(data[al], a, b, col)
                xs.append(j + (i - 1) * width)
                ms.append(mean)
                es.append(err)
            ax.errorbar(xs, ms, yerr=es, fmt="o", capsize=3, label=f"{a} - {b}")
        ax.axhline(0, color="grey", lw=0.8)
        ax.set_ylabel(label)
        ax.legend(fontsize=8)
    axes[1].set_xticks(range(len(ALPHAS)))
    axes[1].set_xticklabels([str(a) for a in ALPHAS])
    axes[1].set_xlabel("Fatigue accumulation rate (alpha, per s)")
    axes[0].set_title("Paired differences over 30 scenarios (95% CI, normal approx.)")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig2_paired_differences.png"), dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    x = np.arange(len(ALPHAS))
    for k, arm in enumerate(["B1", "B2"]):
        ys = [data[a][data[a].arm == arm]["safety_violations"].mean() for a in ALPHAS]
        bars = ax.bar(x + (k - 0.5) * 0.35, ys, 0.35, label=arm)
        ax.bar_label(bars, fmt="%.0f", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([str(a) for a in ALPHAS])
    ax.set_xlabel("Fatigue accumulation rate (alpha, per s)")
    ax.set_ylabel("Mean selected-assignment violations per shift")
    ax.set_title("Safety violations (B3a, B3b, B3: 0 by construction)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig3_safety_violations.png"), dpi=200)
    plt.close(fig)

print('=== STAGE 1: redraw OLD run PNGs and compare with existing files')
for name, folder in OLD.items():
    tmp = os.path.join('check_old', name)
    draw4(folder + r'\shift_metrics.csv', tmp)
    for f in PNG4:
        print(f'  {name} {f}: {cmp(os.path.join(tmp, f), os.path.join(folder, f))}')

print('=== STAGE 1b: redraw OLD sensitivity figures and compare')
old_data = {a: pd.read_csv(p + r'\shift_metrics.csv') for a, p in OLD_SENS.items()}
sensitivity(old_data, 'check_old_sens')
for f in ('fig1_fatigue_by_arm.png', 'fig2_paired_differences.png', 'fig3_safety_violations.png'):
    ex = os.path.join('figures_sensitivity', f)
    print(f'  {f}:', cmp(os.path.join('check_old_sens', f), ex) if os.path.exists(ex) else 'no existing file to compare')

print('=== STAGE 2: draw NEW figures from merged data')
for name in OLD:
    draw4(fr'merged\{name}\shift_metrics.csv', fr'merged\figures\{name}')
    print('  wrote merged\\figures\\' + name)
new_data = {a: pd.read_csv(p + r'\shift_metrics.csv') for a, p in NEW_SENS.items()}
sensitivity(new_data, r'merged\figures_sensitivity')
print('  wrote merged\\figures_sensitivity')