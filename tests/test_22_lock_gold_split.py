# Test for 22_lock_gold_split.py on a synthetic tree. Run: python3 tests/test_22_lock_gold_split.py
import os, sys, subprocess, tempfile, shutil
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "22_lock_gold_split.py")
rng = np.random.default_rng(123)
W1 = ["coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx", "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
      "coder_materials/Pam/week_01_due_2026-10-02.xlsx"]

def build(root):
    ids = [f"rc_{i:04d}" for i in range(2000)]
    strat = rng.choice(["union", "hard_negative", "nonunion_random"], 2000, p=[.4, .1, .5])
    dates = np.where(rng.random(2000) < .5, "2023-01-15", "2024-03-01")
    base = pd.DataFrame({"row_id": ids, "stratum": strat, "date": dates, "sentence": "x"})
    for k, f in enumerate(W1):
        os.makedirs(os.path.dirname(os.path.join(root, f)), exist_ok=True)
        base.iloc[k::3].to_excel(os.path.join(root, f), sheet_name="main", index=False)
    M = pd.DataFrame({"row_id": ids, "status": ["SJ_week1"] * 1762 + ["SS_done"] * 94 + ["SJ_new"] * 144,
                      "jared_batch": ["A"] * 1762 + [""] * 94 + ["C"] * 144})
    os.makedirs(os.path.join(root, "coder_review/_admin"), exist_ok=True)
    M.to_csv(os.path.join(root, "coder_review/_admin/assignment_master_v2.csv"), index=False)
    return base

root = tempfile.mkdtemp(); base = build(root)
p = subprocess.run([sys.executable, SCRIPT, root], capture_output=True, text=True); assert p.returncode == 0, p.stderr
S = pd.read_csv(os.path.join(root, "coder_review/_admin/gold_split_v1.csv"))
assert len(S) == 1856 and (S.fold == "dev").sum() == 400 and not S.row_id.isin([f"rc_{i:04d}" for i in range(1856, 2000)]).any()
cell = S.stratum + "|" + S.period
share = S[S.fold == "dev"].groupby(cell[S.fold == "dev"]).size() / cell.value_counts()
assert (abs(share - 400 / 1856) < 0.02).all(), share                     # proportional within rounding
pr = S.groupby(cell).apply(lambda d: (d.fold == "sealed").mean())
assert np.allclose(pr.sort_index().values, S.groupby(cell).p_sealed.first().sort_index().values)
# refuses to re-draw
p2 = subprocess.run([sys.executable, SCRIPT, root], capture_output=True, text=True); assert p2.returncode != 0 and "never re-draw" in p2.stderr
# reproducible in a fresh tree with the same inputs
root2 = tempfile.mkdtemp()
shutil.copytree(os.path.join(root, "coder_materials"), os.path.join(root2, "coder_materials"))
os.makedirs(os.path.join(root2, "coder_review/_admin"))
shutil.copy(os.path.join(root, "coder_review/_admin/assignment_master_v2.csv"), os.path.join(root2, "coder_review/_admin/"))
assert subprocess.run([sys.executable, SCRIPT, root2], capture_output=True).returncode == 0
assert open(os.path.join(root, "coder_review/_admin/gold_split_v1.sha256")).read() == open(os.path.join(root2, "coder_review/_admin/gold_split_v1.sha256")).read()
shutil.rmtree(root); shutil.rmtree(root2); print("ALL OK")
