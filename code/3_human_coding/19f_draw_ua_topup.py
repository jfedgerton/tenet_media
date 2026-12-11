###############################################################################
# 19f_draw_ua_topup.py -- draw the pro-Ukraine top-up for the gold set (decided Dec 4, 2026).
# PI: Jared Edgerton, PSU. Seed 123. Run ONCE; refuses to overwrite an existing draw.
#
# Why: gold has only 44 pro-Ukraine sentences (~34 in the sealed fold), too few for a per-class test.
# Pool = the 8,000-row design rows NOT in gold (assignment_master_v3 status SJ_new, block main) whose
# sentence names Ukraine by the same deterministic rule the coders' NAMED-UA hint uses (coding_hints.UA).
# 300 rows are drawn by simple random sampling from that pool. Every pool row has the same, known
# inclusion probability N / pool size (written per row), which DSL needs (Egami et al. 2023, Assumption 1).
# The 300 rows are then split dev / sealed in the gold split's proportion (400 / 1,856), allocated to
# stratum x period cells by largest remainder, drawn at random within cell (same method as 19c).
# Sentence text comes from the released student main files (week_02-04, now in _on_hold/), which step 16
# wrote from the checksummed samples. This script writes nothing into coder_materials (release is separate).
#
# v2 (Dec 9, 2026): the v1 draw (Dec 4) included 25 rows from the supplementary dev set (Josh + Jared, step 19d),
# which is the LLM tuning set; a tuning row must never sit in dev or sealed. Nothing from v1 was released or coded.
# v2 excludes from the pool (a) every supp_dev row and (b) every row that already carries a filled code in any
# student file (on-hold weeks 02-04, Josh's week_02_OFFLINE, any week_02_OLD_partial), then redraws with the same
# rule and seed. The v1 files stay in _admin as a record (superseded).
#
# Usage: python3 19f_draw_ua_topup.py <podcast_analysis_root>
# Writes coder_review/_admin/ua_topup_v2.csv, ua_topup_pool_v2.csv, ua_topup_v2.sha256.
# Test: tests/test_19f_draw_ua_topup.py
###############################################################################
import sys, os, glob, hashlib
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import numpy as np, pandas as pd
_d = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_d, "admin"), _d]          # repo layout (admin/) or a flat copy
from coding_hints import UA

ROOT = sys.argv[1]
SEED, N = 123, 300
N_DEV = round(N * 400 / 1856)                     # 65, same dev share as the locked gold split
CUT = pd.Timestamp("2023-10-01")
ADMIN = os.path.join(ROOT, "coder_review", "_admin")
OUT, POOL_OUT, SHA = (os.path.join(ADMIN, f) for f in ["ua_topup_v2.csv", "ua_topup_pool_v2.csv", "ua_topup_v2.sha256"])
for f in [OUT, POOL_OUT, SHA]: assert not os.path.exists(f), f"{f} exists; the top-up is drawn once, never re-drawn"
MASTER = os.path.join(ADMIN, "assignment_master_v3.csv")
SPLIT = os.path.join(ADMIN, "gold_split_v1.csv")
TEXT = sorted(f for s in ["Emily", "Josh", "Pam"] for w in ["02", "03", "04"]
              for f in glob.glob(os.path.join(ROOT, f"coder_materials/{s}/_on_hold/week_{w}_due_*.xlsx")))
assert len(TEXT) == 9, f"expected 9 released student main files (3 students x weeks 02-04), found {len(TEXT)}: {TEXT}"
SUPP = os.path.join(ADMIN, "supp_dev_josh_v1.csv")
assert os.path.exists(SUPP), "supp_dev_josh_v1.csv missing: the tuning set must be excluded from the pool"
EXTRA = sorted(glob.glob(os.path.join(ROOT, "coder_materials/Josh/_on_hold/week_02_OFFLINE*.xlsx")) +
               glob.glob(os.path.join(ROOT, "coder_materials/*/week_02_OLD_partial.xlsx")))
print(f"[0] extra coded files checked ({len(EXTRA)}): {[os.path.relpath(f, ROOT) for f in EXTRA]}")   # review item 4
rng = np.random.default_rng(SEED)

# ---- 1. pool: non-gold main design rows ---------------------------------------------
M = pd.read_csv(MASTER, dtype=str, keep_default_na=False)
assert len(M) == 8000 and M.row_id.is_unique
S = pd.read_csv(SPLIT, dtype=str, keep_default_na=False)
assert len(S) == 1856 and S.row_id.is_unique
cand = M[(M.status == "SJ_new") & (M.block == "main")].row_id
assert not cand.isin(S.row_id).any(), "a gold row is marked SJ_new"
supp = set(pd.read_csv(SUPP, dtype=str).row_id)
coded = set()
for f in TEXT + EXTRA:
    sh = pd.ExcelFile(f).sheet_names                    # review item 4: read "main" by name, as step 17 does
    d = pd.read_excel(f, sheet_name="main" if "main" in sh else 0)
    filled = d[[c for c in ["stance_russia", "stance_ukraine"] if c in d.columns]].notna().any(axis=1)
    if "uncodable" in d.columns: filled |= d.uncodable.notna()
    coded |= set(d.row_id[filled])
n0 = len(cand)
cand = cand[~cand.isin(supp) & ~cand.isin(coded)]
print(f"[1] non-gold main design rows: {n0}; excluded {n0 - len(cand)} (supp_dev or already coded); kept {len(cand)}")

# ---- 2. text from the released student files ------------------------------------------
W = pd.concat([pd.read_excel(f, sheet_name="main")[["row_id", "stratum", "show", "date", "sentence"]] for f in TEXT])
W["sentence"] = W.sentence.fillna("").astype(str)
conf = W.groupby("row_id").agg(n1=("sentence", "nunique"), n2=("stratum", "nunique"), n3=("date", "nunique"))
assert (conf <= 1).all().all(), f"student files disagree on text/stratum/date for {list(conf.index[(conf > 1).any(axis=1)][:5])}"
W = W.drop_duplicates("row_id").set_index("row_id")
missing = sorted(set(cand) - set(W.index))
assert not missing, f"{len(missing)} pool rows have no text in the student files, e.g. {missing[:5]}"
P = W.loc[sorted(cand)].reset_index()
assert (P.sentence.str.strip() != "").all(), "blank sentence in pool"
P["date"] = pd.to_datetime(P.date)
assert P.date.notna().all()
P["period"] = np.where(P.date >= CUT, "post", "pre")

# ---- 3. Ukraine-named rows (same rule as the NAMED-UA hint) -------------------------------
P["named_ua"] = P.sentence.map(lambda s: UA.search(s) is not None)
pool = P[P.named_ua].sort_values("row_id").reset_index(drop=True)
print(f"[3] Ukraine-named pool rows: {len(pool)} of {len(P)}\n" + pool.groupby(["stratum", "period"]).size().to_string())
assert len(pool) >= N, f"pool ({len(pool)}) smaller than N ({N})"

# ---- 4. simple random sample of N ----------------------------------------------------------
idx = rng.choice(len(pool), size=N, replace=False)
pool["drawn"] = False
pool.loc[idx, "drawn"] = True
pool["p_drawn"] = N / len(pool)
T = pool[pool.drawn].sort_values("row_id").reset_index(drop=True)
assert len(T) == N and T.row_id.is_unique

# ---- 5. dev / sealed split within the top-up (largest remainder over stratum x period) -------
T["cell"] = T.stratum + "|" + T.period
size = T.cell.value_counts().sort_index()
raw = size / size.sum() * N_DEV
alloc = np.floor(raw).astype(int)
rem = (raw - alloc).sort_values(ascending=False, kind="mergesort")
for c in rem.index[: N_DEV - alloc.sum()]: alloc[c] += 1
assert alloc.sum() == N_DEV and (alloc <= size).all()
dev = set()
for c in size.index:                                       # sorted cells, sorted ids -> reproducible
    ids = sorted(T.loc[T.cell == c, "row_id"])
    dev |= set(rng.choice(ids, size=int(alloc[c]), replace=False))
T["fold"] = np.where(T.row_id.isin(dev), "dev", "sealed")
T["p_sealed_given_drawn"] = T.cell.map((size - alloc) / size)
assert (T.fold == "dev").sum() == N_DEV and (T.fold == "sealed").sum() == N - N_DEV
print(f"[5] top-up folds: dev {N_DEV}, sealed {N - N_DEV}\n" + T.groupby(["cell", "fold"]).size().unstack(fill_value=0).to_string())

# ---- 6. write (exclusive create) + checksums ---------------------------------------------
cols = ["row_id", "stratum", "show", "date", "period", "cell", "fold", "p_drawn", "p_sealed_given_drawn"]
with open(OUT, "x", newline="") as fh: T[cols].to_csv(fh, index=False)
with open(POOL_OUT, "x", newline="") as fh: pool[["row_id", "stratum", "period", "drawn", "p_drawn"]].to_csv(fh, index=False)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
here = os.path.abspath(__file__) if "__file__" in globals() else None
with open(SHA, "x") as fh:
    for p in [MASTER, SPLIT] + TEXT + [OUT, POOL_OUT] + ([here] if here and os.path.exists(here) else []):
        fh.write(f"{sha(p)}  {os.path.relpath(os.path.abspath(p), os.path.abspath(ROOT))}\n")
print(f"[6] wrote {OUT}\n    {POOL_OUT}\n    {SHA}")
