from pathlib import Path

sp = Path("src/scheduler.py")
t = sp.read_text(encoding="utf-8")

old1 = '''    raise ValueError(
        f"Unknown objective for {arm}: {objective}"
    )'''
new1 = '''    if objective == "lexicographic_wellbeing":
        return (
            values.wellbeing,
            calculate_multiplicative_synergy(
                values, config["weights"]
            ).score,
        )

''' + old1
assert t.count(old1) == 1, "get_score tail not found"
t = t.replace(old1, new1, 1)

old2 = "                    objective_score=score,"
assert t.count(old2) == 1, "objective_score line not found"
t = t.replace(
    old2,
    "                    objective_score=score[0] if isinstance(score, tuple) else score,",
    1,
)
sp.write_text(t, encoding="utf-8")

ap = Path("configs/arms.yaml")
a = ap.read_text(encoding="utf-8")
old3 = 'objective: "multiplicative_synergy_harrington"'
assert a.count(old3) == 1, "B3 objective not found"
ap.write_text(a.replace(old3, 'objective: "lexicographic_wellbeing"'), encoding="utf-8")
print("patched OK")