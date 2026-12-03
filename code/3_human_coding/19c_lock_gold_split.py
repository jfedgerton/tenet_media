###############################################################################
# 19c_lock_gold_split.py -- lock the development / sealed split of the gold set (decided Dec 3, 2026).
# PI: Jared Edgerton, PSU. Seed 123. Run ONCE; refuses to overwrite an existing split.
#
# Gold = the 1,762 batch-A rows + the 94 Week-1 student-student rows (assignment_master_v2.csv).
# Cells = stratum x period (period: post if date >= 2023-10-01, the step-15 cut). 400 development rows
# are allocated to cells in proportion to cell size (largest remainder) and drawn by simple random
# sampling within cell. All other gold rows are SEALED: no model, prompt or person designing the
# LLM labeler may look at them until the single pre-registered test run. Sealed rows are both the
# LLM test fold and the human-labeled random sample for the DSL correction.
# Inclusion probability of a row in the sealed fold = (cell size - dev in cell) / cell size, written
# per row so DSL weights can use it.
#
# Usage: python3 19c_lock_gold_split.py <podcast_analysis_root>
# Writes coder_review/_admin/gold_split_v1.csv and gold_split_v1.sha256 (never inside coder_materials).
# Test: tests/test_19c_lock_gold_split.py
###############################################################################
import sys, os, hashlib
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import numpy as np, pandas as pd

ROOT = sys.argv[1]
SEED, N_DEV = 123, 400
CUT = pd.Timestamp("2023-10-01")
WEEK1 = ["coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx",
         "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
         "coder_materials/Pam/week_01_due_2026-10-02.xlsx"]
OUT = os.path.join(ROOT, "coder_review", "_admin", "gold_split_v1.csv")
SHA = OUT.replace(".csv", ".sha256")
assert not os.path.exists(OUT) and not os.path.exists(SHA), "split already locked; never re-draw it"
rng = np.random.default_rng(SEED)

# ---- 1. gold rows + stratum/date --------------------------------------------------
M = pd.read_csv(os.path.join(ROOT, "coder_review/_admin/assignment_master_v2.csv"), dtype=str, keep_default_na=False)
gold = M[(M.jared_batch == "A") | (M.status == "SS_done")].row_id
assert len(gold) == 1856 and gold.is_unique, len(gold)
W = pd.concat([pd.read_excel(os.path.join(ROOT, f), sheet_name="main")[["row_id", "stratum", "date"]] for f in WEEK1])
W["date"] = pd.to_datetime(W.date).dt.normalize()
conf = W.groupby("row_id").agg(nd=("date", "nunique"), ns=("stratum", "nunique"))
assert (conf.nd <= 1).all() and (conf.ns <= 1).all(), f"Week-1 files disagree on date/stratum for {list(conf.index[(conf.nd > 1) | (conf.ns > 1)][:5])}"
W = W.drop_duplicates("row_id").set_index("row_id")
assert set(gold) <= set(W.index), "gold row missing from Week-1 files"
G = W.loc[list(gold)].reset_index()
G["date"] = pd.to_datetime(G.date)
assert G.date.notna().all(), "missing date"
G["period"] = np.where(G.date >= CUT, "post", "pre")
G["cell"] = G.stratum + "|" + G.period
print("[1] gold rows by cell:\n" + G.cell.value_counts().sort_index().to_string())

# ---- 2. proportional allocation (largest remainder) --------------------------------
size = G.cell.value_counts().sort_index()
raw = size / size.sum() * N_DEV
alloc = np.floor(raw).astype(int)
rem = (raw - alloc).sort_values(ascending=False, kind="mergesort")
for c in rem.index[: N_DEV - alloc.sum()]: alloc[c] += 1
assert alloc.sum() == N_DEV and (alloc <= size).all()

# ---- 3. draw within cell -------------------------------------------------------------
dev = set()
for c in size.index:                                     # sorted cell order, sorted ids -> reproducible
    ids = sorted(G.row_id[G.cell == c])
    dev |= set(rng.choice(ids, alloc[c], replace=False))
G["fold"] = np.where(G.row_id.isin(dev), "dev", "sealed")
G["p_sealed"] = G.cell.map((size - alloc) / size)
assert (G.fold == "dev").sum() == N_DEV and (G.fold == "sealed").sum() == 1856 - N_DEV
tab = pd.crosstab(G.cell, G.fold)
print("[3] allocation:\n" + tab.to_string())

# ---- 4. write + checksum --------------------------------------------------------------
out = G.sort_values("row_id")[["row_id", "stratum", "period", "fold", "p_sealed"]]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "x") as fh: out.to_csv(fh, index=False)   # "x": never overwrite, even if it appeared after the check
h = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
with open(SHA, "x") as fh: fh.write(f"{h}  gold_split_v1.csv\n")
print(f"[4] wrote {OUT}\n    sha256 {h}")
