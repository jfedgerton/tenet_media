# Test for 19c_lock_gold_split.py on a synthetic tree. Run: python3 tests/test_19c_lock_gold_split.py
import os, sys, subprocess, tempfile, shutil
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "19c_lock_gold_split.py")
rng = np.random.default_rng(123)
W1 = ["coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx", "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
      "coder_materials/Pam/week_01_due_2026-10-02.xlsx"]

def build(root, conflict=False):
    ids = [f"rc_{i:04d}" for i in range(2000)]
    strat = rng.choice(["union", "hard_negative", "nonunion_random"], 2000, p=[.4, .1, .5])
    # dates on both sides of the cut, including the boundary days
    dates = rng.choice(["2023-01-15", "2023-09-30", "2023-10-01", "2024-03-01"], 2000)
    base = pd.DataFrame({"row_id": ids, "stratum": strat, "date": dates, "sentence": "x"})
    files = [base.iloc[k::3].copy() for k in range(3)]
    files[1] = pd.concat([files[1], base.iloc[0:30]])          # 30 rows held by two coders (agreeing metadata)
    if conflict:
        dup = base.iloc[[0]].copy(); dup["date"] = "2023-10-01" if base.date[0] != "2023-10-01" else "2023-09-30"
        files[2] = pd.concat([files[2], dup])
    for f, d in zip(W1, files):
        os.makedirs(os.path.dirname(os.path.join(root, f)), exist_ok=True)
        d.to_excel(os.path.join(root, f), sheet_name="main", index=False)
    M = pd.DataFrame({"row_id": ids, "status": ["SJ_week1"] * 1762 + ["SS_done"] * 94 + ["SJ_new"] * 144,
                      "jared_batch": ["A"] * 1762 + [""] * 94 + ["C"] * 144})
    os.makedirs(os.path.join(root, "coder_review/_admin"), exist_ok=True)
    M.to_csv(os.path.join(root, "coder_review/_admin/assignment_master_v2.csv"), index=False)
    return base

def run(root, *flags): return subprocess.run([sys.executable, *flags, SCRIPT, root], capture_output=True, text=True)

root = tempfile.mkdtemp(); base = build(root)
p = run(root); assert p.returncode == 0, p.stderr
S = pd.read_csv(os.path.join(root, "coder_review/_admin/gold_split_v1.csv"))
gold = base.iloc[:1856].set_index("row_id")
assert len(S) == 1856 and set(S.row_id) == set(gold.index) and (S.fold == "dev").sum() == 400

# period: exact cut (2023-10-01 is post, 2023-09-30 is pre)
exp_period = np.where(pd.to_datetime(gold.loc[S.row_id, "date"]).values >= np.datetime64("2023-10-01"), "post", "pre")
assert (S.period.values == exp_period).all(), "period cut wrong"

# exact largest-remainder allocation, computed independently
cell = S.stratum + "|" + S.period
size = cell.value_counts().sort_index()
raw = size / size.sum() * 400
fl = np.floor(raw).astype(int)
extra = (raw - fl).sort_values(ascending=False, kind="mergesort").index[: 400 - fl.sum()]
exp_alloc = fl.copy(); exp_alloc[extra] += 1
got_alloc = S[S.fold == "dev"].groupby(cell[S.fold == "dev"]).size().reindex(size.index, fill_value=0)
assert (got_alloc == exp_alloc).all(), (got_alloc, exp_alloc)

# p_sealed on EVERY row equals the realized sealed share of its cell
share = (size - exp_alloc) / size
assert np.allclose(S.p_sealed.values, cell.map(share).values)

# the draw is random within cell, not the first sorted ids
for c in size.index:
    ids = sorted(S.row_id[cell == c]); k = exp_alloc[c]
    if 0 < k < len(ids):
        assert set(S.row_id[(cell == c) & (S.fold == "dev")]) != set(ids[:k]), f"{c}: dev = first {k} sorted ids"

# refuses to re-draw
p2 = run(root); assert p2.returncode != 0 and "never re-draw" in p2.stderr
# reproducible in a fresh tree with the same inputs
root2 = tempfile.mkdtemp()
shutil.copytree(os.path.join(root, "coder_materials"), os.path.join(root2, "coder_materials"))
os.makedirs(os.path.join(root2, "coder_review/_admin"))
shutil.copy(os.path.join(root, "coder_review/_admin/assignment_master_v2.csv"), os.path.join(root2, "coder_review/_admin/"))
assert run(root2).returncode == 0
assert open(os.path.join(root, "coder_review/_admin/gold_split_v1.sha256")).read() == open(os.path.join(root2, "coder_review/_admin/gold_split_v1.sha256")).read()

# negative: conflicting metadata for the same row across Week-1 files
root3 = tempfile.mkdtemp(); build(root3, conflict=True)
p3 = run(root3); assert p3.returncode != 0 and "disagree on date/stratum" in p3.stderr, p3.stderr[-500:]
# negative: -O is refused (asserts would vanish)
root4 = tempfile.mkdtemp(); build(root4)
p4 = run(root4, "-O"); assert p4.returncode != 0 and "without -O" in (p4.stderr + p4.stdout)
assert not os.path.exists(os.path.join(root4, "coder_review/_admin/gold_split_v1.csv"))
for r in [root, root2, root3, root4]: shutil.rmtree(r)
print("ALL OK")
