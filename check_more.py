import os
import pandas as pd

for r in ("baseline", "alpha_075", "alpha_125"):
    p = os.path.join("merged", r, "shift_metrics.csv")
    d = pd.read_csv(p)
    print("=====", r, "=====")
    if r == "baseline":
        print("columns:", list(d.columns))
    print("termination_reason by arm:")
    print(d.groupby("arm").termination_reason.value_counts().to_string())
    tcols = [c for c in d.columns if "time" in c.lower() or "term" in c.lower()]
    for c in tcols:
        if pd.api.types.is_numeric_dtype(d[c]):
            print(c, "min", round(d[c].min(), 3), "max", round(d[c].max(), 3))
    f = d["final_fatigue"]
    print("ergonomic - 0.65*fatigue, max abs:", float((d["final_ergonomic_risk"] - 0.65 * f).abs().max()))
    print("well_being - (1 - 0.86*fatigue), max abs:", float((d["well_being_score"] - (1 - 0.86 * f)).abs().max()))
    print()