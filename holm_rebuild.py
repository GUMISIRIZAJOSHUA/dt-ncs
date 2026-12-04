import sys, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")
UP = Path(r"C:\Users\Josh\Desktop\DT-NCS-UPLOAD")
ORIGN = "stage_a_full_20261124_091315_391055"
KEY = ["metric", "arm_a", "arm_b"]

hits = [p for p in UP.rglob("paired_comparisons_holm_120.csv") if ORIGN in str(p)]
print("Holm reference files found:", [str(h) for h in hits])
if not hits:
    sys.exit("No reference Holm file found. Stop.")
ref = pd.read_csv(hits[0])
print("ref columns:", list(ref.columns), "rows:", len(ref))
if len(ref) != 120:
    sys.exit("Reference does not have 120 rows. Stop.")

OLD = {
    "baseline": hits[0].parent,
    "alpha_075": UP / "batch_02" / "results" / "stage_a_full_20261125_035846_490619",
    "alpha_125": UP / "batch_03" / "results" / "stage_a_full_20261126_021248_243744",
}
NEW = {k: Path("merged") / k for k in OLD}

def holm(p):
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    adj, run = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * p[i]))
        adj[i] = run
    return adj

def compute(d):
    rows = []
    for a_, b_, m in zip(ref.arm_a, ref.arm_b, ref.metric):
        da = d[d.arm == a_].sort_values("scenario_id")
        db = d[d.arm == b_].sort_values("scenario_id")
        if len(da) != 30 or list(da.scenario_id) != list(db.scenario_id):
            sys.exit("Scenario mismatch for " + a_ + " vs " + b_)
        x = da[m].to_numpy(float)
        y = db[m].to_numpy(float)
        diff = x - y
        se0 = diff.std(ddof=1) / np.sqrt(len(diff))
        t = diff.mean() / se0 if se0 > 0 else (0.0 if diff.mean() == 0 else np.nan)
        p = 2 * stats.t.sf(abs(t), len(diff) - 1) if not np.isnan(t) else np.nan
        sd = diff.std(ddof=1)
        rows.append({"metric": m, "arm_a": a_, "arm_b": b_,
                     "mean_diff": diff.mean(), "t_statistic": t,
                     "df": len(diff) - 1, "p_value": p,
                     "cohens_dz": diff.mean() / sd if sd > 0 else np.nan})
    return pd.DataFrame(rows)

def same(x, y, label):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    nan_ok = bool((np.isnan(x) == np.isnan(y)).all())
    both = ~np.isnan(x) & ~np.isnan(y)
    mx = float(np.abs(x[both] - y[both]).max()) if both.any() else 0.0
    ok = nan_ok and mx <= 1e-9
    print("%-45s max abs diff = %.3g | NaN pattern equal: %s | %s"
          % (label, mx, nan_ok, "PASS" if ok else "FAIL"))
    return ok

all_ok = True
old_c, new_c = {}, {}
for lab in OLD:
    oc = compute(pd.read_csv(OLD[lab] / "shift_metrics.csv"))
    old_c[lab] = oc
    raw = pd.read_csv(OLD[lab] / "paired_comparisons.csv")
    mg = ref[KEY].merge(raw[KEY + ["p_value"]], on=KEY, how="left")
    all_ok &= same(oc.p_value, mg.p_value, "OLD " + lab + " p-values recomputed")

all_ok &= same(holm(ref.p_value.tolist()), ref.holm_p_value, "Holm on stored ref p-values")
all_ok &= same(holm(old_c["baseline"].p_value.tolist()), ref.holm_p_value, "Holm on recomputed baseline")

nonb3 = ~((ref.arm_a == "B3") | (ref.arm_b == "B3")).to_numpy()
for lab in NEW:
    nc = compute(pd.read_csv(NEW[lab] / "shift_metrics.csv"))
    new_c[lab] = nc
    all_ok &= same(nc.p_value.to_numpy()[nonb3], old_c[lab].p_value.to_numpy()[nonb3],
                   "NEW " + lab + " non-B3 rows vs old")

if not all_ok:
    sys.exit("VALIDATION FAILED. Nothing was written.")

Path("output").mkdir(exist_ok=True)
pairs = [("B3", "B2"), ("B3a", "B2"), ("B3", "B3b"), ("B3", "B3a")]
show = ["final_fatigue", "throughput_tasks_per_hour", "completed_tasks", "overall_score"]
for lab, nc in new_c.items():
    nc = nc.copy()
    nc["holm_p_value"] = holm(nc.p_value.tolist())
    nc["holm_family_size"] = len(nc)
    nc.to_csv("output/paired_comparisons_holm_120_" + lab + "_NEW.csv", index=False)
    sel = nc[nc.metric.isin(show) &
             nc.apply(lambda r: (r.arm_a, r.arm_b) in pairs or (r.arm_b, r.arm_a) in pairs, axis=1)]
    print("\n" + lab)
    print(sel[["metric", "arm_a", "arm_b", "mean_diff", "p_value", "holm_p_value"]].to_string(index=False))
print("\nDONE. Files written to output\\")