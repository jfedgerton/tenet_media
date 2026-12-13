###############################################################################
# 22_draw_topup2.py -- second top-up for the gold set (decided Dec 11-12, 2026). PI: Jared Edgerton, PSU.
# Seed 123. Run ONCE; refuses to overwrite an existing draw.
#
# Part A, funded-post draw. Gold has too few stance-bearing sentences from funded shows after payment (~8 Russia,
# ~5 Ukraine) to test or correct the labeler's error in the cell H2 rests on. Frame = the Roar extract
# funded_post_frame_v1.csv (admin/extract_funded_post_frame.py): every Russia/Ukraine-topic sentence (step 10's
# union frame) from a funded show dated 2023-10-01 <= date < 2024-09-01. Pool = frame minus (a) the 8,000 design
# rows (they keep their own inclusion chain) and (b) sentences coded in earlier rounds under the old codebook
# (old_sheet = 1; probability 0, disclosed). N_A = 80 rows by simple random sampling; known probability 80 / pool.
#
# Part B, Week-1 blanks. Gold = the seeded random Week-1 subset, but rows a student left blank in Week 1 were
# kept out of gold (a non-random step). All of them (none sampled) are added, restoring the full Week-1 subset;
# rows already in gold (a second student coded them) are skipped. p_drawn = 1 given Week-1 membership.
#
# Both parts are split dev / sealed in the gold split's share (400 / 1,856), largest remainder over cells,
# drawn at random within cell (same method as steps 19 and 21). Writes nothing into coder_materials.
#
# Usage: python3 22_draw_topup2.py <podcast_analysis_root>
# Reads coder_review/_admin/funded_post_frame_v1.csv (+ .sha256, copied from Roar), assignment_master_v3.csv,
#   gold_split_v1.csv, ua_topup_v2.csv, supp_dev_josh_v1.csv, the three Week-1 files.
# Writes coder_review/_admin/topup2_v1.csv, topup2_fp_pool_v1.csv, topup2_v1.sha256.
# Test: tests/test_22_draw_topup2.py
###############################################################################
import sys, os, hashlib
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import numpy as np, pandas as pd

ROOT = sys.argv[1]
SEED, N_A = 123, 80
CUT, END = pd.Timestamp("2023-10-01"), pd.Timestamp("2024-09-01")
FUNDED = {"tim_pool_daily_news", "timcast_irl", "the_culture_war_podcast_with_tim_pool",
          "the_rubin_report", "the_benny_show", "benny_johnson_arena"}
ADMIN = os.path.join(ROOT, "coder_review", "_admin")
OUT, POOL_OUT, SHA = (os.path.join(ADMIN, f) for f in ["topup2_v1.csv", "topup2_fp_pool_v1.csv", "topup2_v1.sha256"])
for f in [OUT, POOL_OUT, SHA]: assert not os.path.exists(f), f"{f} exists; the second top-up is drawn once, never re-drawn"
FRAME = os.path.join(ADMIN, "funded_post_frame_v1.csv")
MASTER = os.path.join(ADMIN, "assignment_master_v3.csv")
SPLIT = os.path.join(ADMIN, "gold_split_v1.csv")
TOPUP1 = os.path.join(ADMIN, "ua_topup_v2.csv")
SUPP = os.path.join(ADMIN, "supp_dev_josh_v1.csv")
WEEK1 = [os.path.join(ROOT, f) for f in ["coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx",
                                         "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
                                         "coder_materials/Pam/week_01_due_2026-10-02.xlsx"]]
for f in [FRAME, FRAME + ".sha256", MASTER, SPLIT, TOPUP1, SUPP] + WEEK1: assert os.path.exists(f), f"missing input {f}"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
rec = [l.split() for l in open(FRAME + ".sha256") if l.strip().endswith("funded_post_frame_v1.csv")]
assert len(rec) == 1 and rec[0][0] == sha(FRAME), "funded_post_frame_v1.csv does not match the hash written on Roar"
rng = np.random.default_rng(SEED)
def dev_split(T, n_dev):                         # largest remainder over cells, SRS within cell (as steps 19, 21)
    size = T.cell.value_counts().sort_index()
    raw = size / size.sum() * n_dev
    alloc = np.floor(raw).astype(int)
    rem = (raw - alloc).sort_values(ascending=False, kind="mergesort")
    for c in rem.index[: n_dev - alloc.sum()]: alloc[c] += 1
    assert alloc.sum() == n_dev and (alloc <= size).all()
    dev = set()
    for c in size.index:
        ids = sorted(T.loc[T.cell == c, "row_id"])
        dev |= set(rng.choice(ids, size=int(alloc[c]), replace=False))
    return np.where(T.row_id.isin(dev), "dev", "sealed"), T.cell.map((size - alloc) / size)

# ---- 1. inputs ---------------------------------------------------------------------------------
M = pd.read_csv(MASTER, dtype=str, keep_default_na=False)
assert len(M) == 8000 and M.row_id.is_unique and M.uid.is_unique and (M.uid != "").all()
S = pd.read_csv(SPLIT, dtype=str, keep_default_na=False)
assert len(S) == 1856 and S.row_id.is_unique and set(S.row_id) <= set(M.row_id)
T1 = set(pd.read_csv(TOPUP1, dtype=str).row_id)
supp = set(pd.read_csv(SUPP, dtype=str).row_id)
F = pd.read_csv(FRAME, dtype={"uid": str, "show_slug": str, "date": str}, keep_default_na=False, na_values=[""])
assert F.uid.is_unique and len(F) > 0
assert set(F.show_slug) <= FUNDED, f"non-funded show in frame: {sorted(set(F.show_slug) - FUNDED)}"
fd = pd.to_datetime(F.date)
assert fd.notna().all() and (fd >= CUT).all() and (fd < END).all(), "frame row outside the post window"
assert set(F.old_sheet.astype(int)) <= {0, 1}

# ---- 2. Part A: funded-post pool and draw --------------------------------------------------------
in_design = F.uid.isin(M.uid)
M["show_slug"] = M.uid.str.replace(r"_\d{8,}.*$", "", regex=True)
M["date_"] = pd.to_datetime(M.uid.str.extract(r"_(\d{8})")[0], format="%Y%m%d", errors="coerce")
dfp = M[(M.block == "main") & (M.grp == "union") & M.show_slug.isin(FUNDED) & (M.date_ >= CUT) & (M.date_ < END)]
assert set(dfp.uid) <= set(F.uid), "a funded-post design union row is missing from the frame: frame and design disagree"
print(f"[2] frame {len(F)}; in 8,000 design {int(in_design.sum())} (design funded-post union rows {len(dfp)}); "
      f"old-codebook sheets {int((F.old_sheet.astype(int) == 1).sum())}")
pool = F[~in_design & (F.old_sheet.astype(int) == 0)].sort_values("uid").reset_index(drop=True)
assert len(pool) >= N_A, f"pool ({len(pool)}) smaller than N ({N_A})"
idx = rng.choice(len(pool), size=N_A, replace=False)
pool["drawn"] = False
pool.loc[idx, "drawn"] = True
pool["p_drawn"] = N_A / len(pool)
A = pool[pool.drawn].sort_values("uid").reset_index(drop=True)
A.insert(0, "row_id", [f"fp_{i:04d}" for i in range(len(A))])
A["source"], A["stratum"], A["period"] = "funded_post_draw", "funded_post_union", "post"
A["cell"] = A.stratum + "|" + A.period
A["show"] = A.show_slug
print(f"[2] pool {len(pool)}; drawn {N_A} (p = {N_A / len(pool):.4f})\n" + A.show_slug.value_counts().to_string())

# ---- 3. Part B: Week-1 blanks --------------------------------------------------------------------
BL = []
for f in WEEK1:
    sh = pd.ExcelFile(f).sheet_names
    assert "main" in sh, f"{f} has no 'main' sheet (sheets: {sh}); never fall back to another sheet"
    d = pd.read_excel(f, sheet_name="main")
    need = ["row_id", "stratum", "show", "date", "prev_sentence", "sentence", "next_sentence",
            "stance_russia", "stance_ukraine", "uncodable"]
    assert set(need) <= set(d.columns), f"{f} lacks {sorted(set(need) - set(d.columns))}"
    blank = d[["stance_russia", "stance_ukraine", "uncodable"]].isna().all(axis=1)
    BL.append(d.loc[blank, need[:7]].assign(week1_file=os.path.basename(f)))
B = pd.concat(BL, ignore_index=True)
n_all = len(B)
B = B[~B.row_id.isin(S.row_id)].drop_duplicates("row_id").sort_values("row_id").reset_index(drop=True)
mi = M.set_index("row_id")
assert B.row_id.isin(mi.index).all(), "Week-1 blank row not in master v3"
assert (mi.loc[B.row_id, "block"] == "main").all(), "placebo row among Week-1 blanks"
assert not B.row_id.isin(T1).any() and not B.row_id.isin(supp).any(), "Week-1 blank already in top-up 1 or supp_dev"
B["date"] = pd.to_datetime(B.date)
assert B.date.notna().all()
B["period"] = np.where(B.date >= CUT, "post", "pre")
B["cell"] = B.stratum + "|" + B.period
B["source"], B["p_drawn"] = "week1_blank", 1.0
B["uid"] = mi.loc[B.row_id, "uid"].values
B["date"] = B.date.dt.strftime("%Y-%m-%d")
print(f"[3] Week-1 blank slots {n_all}; already in gold {n_all - len(B)}; added {len(B)}\n"
      + B.groupby(["week1_file", "cell"]).size().to_string())
assert len(B) > 0

# ---- 4. dev / sealed within each part --------------------------------------------------------------
A["fold"], A["p_sealed_given_drawn"] = dev_split(A, round(N_A * 400 / 1856))
B["fold"], B["p_sealed_given_drawn"] = dev_split(B, round(len(B) * 400 / 1856))
T = pd.concat([A, B], ignore_index=True)
assert T.row_id.is_unique and T.uid.is_unique
assert not A.uid.isin(M.uid).any() and B.uid.isin(M.uid).all()
assert not set(T.row_id) & (set(S.row_id) | T1 | supp)
print("[4] folds\n" + T.groupby(["source", "fold"]).size().unstack(fill_value=0).to_string())

# ---- 5. write (exclusive create) + checksums ---------------------------------------------------------
cols = ["row_id", "source", "uid", "stratum", "show", "date", "period", "cell", "fold", "p_drawn",
        "p_sealed_given_drawn", "prev_sentence", "sentence", "next_sentence"]
with open(OUT, "x", newline="") as fh: T[cols].to_csv(fh, index=False)
with open(POOL_OUT, "x", newline="") as fh: pool[["uid", "show_slug", "date", "drawn", "p_drawn"]].to_csv(fh, index=False)
here = os.path.abspath(__file__) if "__file__" in globals() else None
with open(SHA, "x") as fh:
    for p in [FRAME, MASTER, SPLIT, TOPUP1, SUPP] + WEEK1 + [OUT, POOL_OUT] + ([here] if here and os.path.exists(here) else []):
        fh.write(f"{sha(p)}  {os.path.relpath(os.path.abspath(p), os.path.abspath(ROOT))}\n")
print(f"[5] wrote {OUT} ({len(T)} rows)\n    {POOL_OUT}\n    {SHA}")
