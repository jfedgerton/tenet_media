# GPT audit F: pro-Ukraine top-up (19f v2 draw, 19g coder files + master v4), step 17/18 changes (top-up set, Jon's keyword-stratified sample), commit d97dd85

Everything you need is in this file. The code is pasted at the bottom.

## Context
Human stance coding of podcast sentences (stance toward Russia and toward Ukraine, each positive / neutral / negative / unmentioned, plus uncodable=1). The gold set is 1,856 double-coded sentences, split 400 dev / 1,456 sealed (gold_split_v1.csv, already locked). Gold has only 44 pro-Ukraine sentences, so a top-up of 300 sentences that name Ukraine is drawn from the rest of the 8,000-row design and double-coded by students. Gold and top-up rows serve as (a) the dev and sealed sets for an LLM labeler and a BERT classifier and (b) the human-labeled random sample for design-based supervised learning (Egami et al. 2023), so every inclusion probability must be known. A separate 274-row set (supp_dev, Josh + Jared) is the LLM tuning set and must never appear in dev or sealed.

## Decisions the code must implement
1. 19f v2. Pool = master v3 rows with status SJ_new, block main, minus every supp_dev row, minus every row that already has a filled code in any student file (on-hold week_02-04, Josh's week_02_OFFLINE, any week_02_OLD_partial), restricted to sentences where the coding_hints.UA regex matches. Simple random sample of 300 (seed 123). p_drawn = 300 / pool size for every pool row. Split 65 dev / 235 sealed (gold proportion 400/1,856) by largest remainder over stratum x period cells (post if date >= 2023-10-01), SRS within cell. Refuses to overwrite. (v1 of Dec 4 forgot the supp_dev exclusion and contained 25 tuning rows; it was never released or coded.)
2. 19g. Each top-up row goes to the two students other than its student_new in master v3 (student_new already holds the row blank in an on-hold week file). Each student file is shuffled (seed 123), shows a hints column, and reveals nothing about fold, pair or design. Master v4 = master v3 with top-up rows set to coder1/coder2 = the pair, status SS_topup, phase topup; no other row changes. Writes to a staging folder only; refuses a folder inside coder_materials or one that exists. Release into coder_materials is a separate step.
3. Step 17. Uses master v4 when present (else v3, else v2). Reads each student's topup_ua_01_due_*.xlsx (required with v4). Top-up units get set "topup" and their fold from ua_topup_v2.csv. They appear on the blind adjudication sheet with gold rows (dev first) but are excluded from Jon's sample and from the headline ICR scope (18 reports them as scope "topup", with its own RNG so other CIs do not shift).
4. Step 17, Jon's blind sample (drawn once, only when no main gold unit is pending or incomplete; never redrawn). 200 main gold sentences, both targets: 150 whose sentence matches coding_hints RU or UA, 50 that match neither; SRS within stratum (seed 123, sorted ids); p_incl per stratum in the key (_admin/jon_audit_key.csv) with the final codes; Jon's file has sentence and context only (no hints, codes, decisions, stratum or p_incl) and is shuffled. Placebo rows are excluded. Stratifying on the keyword rule (not on the adjudicated labels) keeps the sample independent of the labels Jon checks.

## Already verified
- tests/test_19f_draw_ua_topup.py passes (pool rule incl. both exclusions, p_drawn, 65/235 allocation, reproducible, refuses re-draw, negatives).
- tests/test_19g_build_ua_topup_files.py passes (pair rule, master v4 changes only top-up rows, hints present, no design leak, shuffled, reproducible, negatives incl. a top-up row already coded and a supp_dev overlap).
- tests/test_17_18_adjudication_icr.py (v2 layout) passes with the new Jon sample (150/50 strata, p_incl exact, blind, waits while a main unit is pending, never redrawn).
- Real data: 19f v2 ran once on Dec 9 (pool 1,175 of 4,764 eligible after excluding 380; 300 drawn; 0 overlap with supp_dev). 19g staged with a provisional due date (pairs 98/102/100; students 200/198/202). 17/18 were run on a copy of the real tree with master v4 and synthetic top-up codes: gold and supp_dev counts and headline alpha unchanged; 600 top-up units, 130 dev / 470 sealed. Nothing released.
- Known gap: no synthetic test of 17 in the v3/v4 layout (gold, supp_dev, topup sets); the check above used real files.

## Please check
- 19f: is the pool rule exactly as stated? Is p_drawn the correct inclusion probability given the exclusions (exclusions depend only on supp_dev membership and pre-existing codes, not on text or labels)? Any way a tuning row or a gold row can enter the draw?
- 19g: can a row reach a student who already holds it in another file, or a wrong number of students? Any leak of fold/design in the file? Is master v4 identical to v3 outside the top-up?
- 17: with v4, can a top-up unit be mis-assigned to gold or on_hold, get the wrong fold, or enter Jon's sample or the headline ICR? Do the duplicate-file rules still hold (a student_new holds the row blank in an on-hold week file and is no longer assigned)?
- Jon's sample: is p_incl correct for weighting alpha back to the gold mix? Any leak in the file? Any path that redraws it?
- Tests: name one concrete mutation of each script the tests would miss.

Report concrete bugs with file and line references first. List lower-priority suggestions separately. Do not propose new features or methods beyond what is needed to fix a bug.

## Code

### `code/3_human_coding/19f_draw_ua_topup.py`
```python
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
    d = pd.read_excel(f, sheet_name=0)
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

```

### `code/3_human_coding/19g_build_ua_topup_files.py`
```python
###############################################################################
# 19g_build_ua_topup_files.py -- coder files for the pro-Ukraine top-up (19f v2). Seed 123.
# PI: Jared Edgerton, PSU. Builds into a STAGING folder only; release into coder_materials is a separate,
# approved step (as 19a -> 19b).
#
# Design (Dec 9, 2026)
#   Each of the 300 top-up rows (_admin/ua_topup_v2.csv) is double-coded by two STUDENTS: the two students who
#   are NOT the row's student_new in assignment_master_v3 (student_new still holds the row, blank, in an on-hold
#   week file; giving the row to the other two avoids a coder holding the same row in two files). This fixes the
#   pair for every row with no extra randomness; pairs come out near 100 rows each (each student ~200).
#   Files show the hints column, as the gold files do. Each file is shuffled (seed 123), so a partly finished
#   file is a random subset. Nothing tells the coder which rows are dev or sealed.
#   Master v4 = master v3 with the top-up rows set to coder1/coder2 = the pair, status SS_topup, phase topup.
#
# Usage: python3 19g_build_ua_topup_files.py <podcast_analysis_root> <staging_dir> <due YYYY-MM-DD>
# Writes <staging_dir>/<student>/topup_ua_01_due_<due>.xlsx, <staging_dir>/_admin/assignment_master_v4.csv,
#        <staging_dir>/_admin/build_log.txt. Refuses a staging_dir inside coder_materials or one that exists.
# Test: tests/test_19g_build_ua_topup_files.py
###############################################################################
import sys, os, re, glob
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import numpy as np, pandas as pd, openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
_d = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(_d, "admin"), _d]
from coding_hints import hints

ROOT, OUT, DUE = sys.argv[1], sys.argv[2], sys.argv[3]
assert re.fullmatch(r"20\d\d-\d\d-\d\d", DUE) and pd.Timestamp(DUE) > pd.Timestamp("2026-12-09"), f"bad due date {DUE}"
SEED = 123
STUDENTS = ["Emily", "Josh", "Pam"]
LETTER = {"Emily": "A", "Josh": "B", "Pam": "C"}
COLS = ["row_id", "stratum", "show", "date", "prev_sentence", "sentence", "next_sentence", "hints",
        "stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes",
        "kw_russia", "kw_ukraine", "filename", "sentence_id", "uid"]
CODE = ["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]
ADMIN = os.path.join(ROOT, "coder_review", "_admin")
CM = os.path.realpath(os.path.join(ROOT, "coder_materials"))
def outside_cm(p):
    rp = os.path.realpath(p)
    assert rp != CM and not rp.startswith(CM + os.sep), f"refusing to write inside coder_materials: {p}"
outside_cm(OUT)
assert not os.path.exists(OUT), f"staging dir {OUT} exists; use a new one"
assert not os.path.exists(os.path.join(ADMIN, "assignment_master_v4.csv")), "master v4 already released"
rng = np.random.default_rng(SEED)
log = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

# ---- 1. inputs ---------------------------------------------------------------------------
M = pd.read_csv(os.path.join(ADMIN, "assignment_master_v3.csv"), dtype=str, keep_default_na=False)
assert len(M) == 8000 and M.row_id.is_unique
T = pd.read_csv(os.path.join(ADMIN, "ua_topup_v2.csv"), dtype=str)
assert len(T) == 300 and T.row_id.is_unique and set(T.fold) == {"dev", "sealed"}
MI = M.set_index("row_id")
sub = MI.loc[T.row_id]
assert (sub.status == "SJ_new").all() and (sub.block == "main").all() and (sub.phase == "on_hold").all()
assert sub.student_new.isin(STUDENTS).all() and (sub.coder1 == sub.student_new).all() and (sub.coder2 == "Jared").all()
supp = set(pd.read_csv(os.path.join(ADMIN, "supp_dev_josh_v1.csv"), dtype=str).row_id)
assert not set(T.row_id) & supp, "top-up row in the supp_dev tuning set"
say(f"[1] top-up rows {len(T)}; student_new {sub.student_new.value_counts().to_dict()}")

# ---- 2. pairs: the two students other than student_new -------------------------------------
pair = {r: sorted(set(STUDENTS) - {s}) for r, s in zip(sub.index, sub.student_new)}
load = {s: sum(s in p for p in pair.values()) for s in STUDENTS}
pc = pd.Series([" + ".join(p) for p in pair.values()]).value_counts().sort_index()
say(f"[2] rows per pair {pc.to_dict()}; rows per student {load}")
assert all(len(p) == 2 for p in pair.values()) and sum(load.values()) == 600

# ---- 3. text from the student's on-hold week files (released by step 16) --------------------
TEXT = sorted(f for s in STUDENTS for w in ["02", "03", "04"]
              for f in glob.glob(os.path.join(ROOT, f"coder_materials/{s}/_on_hold/week_{w}_due_*.xlsx")))
assert len(TEXT) == 9, TEXT
W = pd.concat([pd.read_excel(f, sheet_name="main") for f in TEXT])
W = W[W.row_id.isin(set(T.row_id))]
conf = W.groupby("row_id").sentence.nunique()
assert (conf <= 1).all(), "student files disagree on text"
W = W.drop_duplicates("row_id").set_index("row_id")
assert set(W.index) == set(T.row_id), "top-up row without text"
assert W[CODE[:2]].isna().all().all(), "a top-up row already carries a code in its on-hold file"

# ---- 4. master v4 -------------------------------------------------------------------------
V4 = M.copy()
isT = V4.row_id.isin(set(T.row_id))
V4.loc[isT, "coder1"] = V4.loc[isT, "row_id"].map(lambda r: pair[r][0])
V4.loc[isT, "coder2"] = V4.loc[isT, "row_id"].map(lambda r: pair[r][1])
V4.loc[isT, "status"] = "SS_topup"
V4.loc[isT, "phase"] = "topup"
assert (V4.coder1 != V4.coder2).all() and (V4.phase == "topup").sum() == 300
assert (V4.loc[~isT] == M.loc[~isT]).all().all(), "master v4 changed a non-top-up row"
say("[4] master v4:", V4.groupby(["phase", "status"]).size().to_dict())

# ---- 5. one file per student ---------------------------------------------------------------
def write(df, path, coder, info):
    df = df[COLS].copy()
    for c in CODE: df[c] = None
    df.insert(0, "coder", coder)
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "main"
    ws.append(list(df.columns))
    for t in df.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and np.isnan(v)) else v for v in t])
    n = len(df) + 1
    hdr = PatternFill("solid", fgColor="404040"); yel = PatternFill("solid", fgColor="FFF2CC")
    cols = list(df.columns)
    for c in ws[1]: c.fill = hdr; c.font = Font(bold=True, color="FFFFFF")
    first, last, sent, hi = cols.index(CODE[0]), cols.index(CODE[-1]), cols.index("sentence"), cols.index("hints")
    for row in ws.iter_rows(min_row=2, max_row=n):
        for c in row[first:last + 1]: c.fill = yel
        row[sent].font = Font(bold=True); row[sent].alignment = Alignment(wrap_text=True)
        row[hi].font = Font(italic=True, color="7F6000"); row[hi].alignment = Alignment(wrap_text=True)
    for i, col in enumerate(cols):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = \
            {"prev_sentence": 40, "sentence": 48, "next_sentence": 40, "hints": 24, "notes": 26, "show": 16}.get(col, 11)
    ws.freeze_panes = "F2"
    L = {c: openpyxl.utils.get_column_letter(cols.index(c) + 1) for c in cols}
    for rg, f in [(f"{L['stance_russia']}2:{L['stance_ukraine']}{n}", '"positive,neutral,negative,unmentioned"'),
                  (f"{L['historical']}2:{L['historical']}{n}", '"0,1"'),
                  (f"{L['uncodable']}2:{L['uncodable']}{n}", '"1"'),
                  (f"{L['confidence']}2:{L['confidence']}{n}", '"high,med,low"')]:
        dv = DataValidation(type="list", formula1=f, allow_blank=True); dv.add(rg); ws.add_data_validation(dv)
    wi = wb.create_sheet("info")
    for line in info: wi.append([line])
    outside_cm(path); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "xb") as fh: wb.save(fh)

files = []
for s in STUDENTS:
    mine = sorted(r for r, p in pair.items() if s in p)
    mine = [mine[i] for i in rng.permutation(len(mine))]
    d = W.loc[mine].reset_index()
    d["hints"] = [" | ".join(hints(p, t, nx)) for p, t, nx in zip(d.prev_sentence, d.sentence, d.next_sentence)]
    p = os.path.join(OUT, s, f"topup_ua_01_due_{DUE}.xlsx")
    write(d, p, LETTER[s],
          [f"{s} - Extra gold coding (Ukraine sentences). DUE {DUE}.", None,
           f"{len(mine)} sentences: stance_russia + stance_ukraine per row. Codebook v2.6.",
           "Code in order, top to bottom. Fill only the yellow columns; save this file in place (keep the filename).",
           "The hints column points to a codebook rule; it never tells you the code. See coding_hints_reference.",
           "Do not compare answers with other coders. Use notes for judgment calls and devices."])
    files.append((s, p, mine))
os.makedirs(os.path.join(OUT, "_admin"))
with open(os.path.join(OUT, "_admin", "assignment_master_v4.csv"), "x", newline="") as fh: V4.to_csv(fh, index=False)

# ---- 6. re-read and verify -------------------------------------------------------------------
seen = {}
for s, p, ids in files:
    x = pd.read_excel(p, sheet_name="main")
    assert list(x.row_id) == ids and x[CODE].isna().all().all()
    assert (x.sentence.astype(str).values == W.loc[ids, "sentence"].astype(str).values).all()
    assert not set(x.columns) & {"fold", "coder1", "coder2", "p_drawn", "student_new"}, "design leak"
    for r in ids: seen.setdefault(r, []).append(s)
    say(f"[6] {os.path.relpath(p, OUT)}  {len(ids)} rows")
assert set(seen) == set(T.row_id) and all(sorted(v) == pair[r] for r, v in seen.items())
open(os.path.join(OUT, "_admin", "build_log.txt"), "x").write("\n".join(log) + "\n")
say("[6] verified: every top-up row is in exactly its two students' files")

```

### `code/3_human_coding/17_build_adjudication.py`
```python
###############################################################################
# 17_build_adjudication.py -- collect every coder's raw codes, auto-accept agreements,
# and build a BLIND A/B adjudication sheet for the PI. Seed 123. Safe to re-run any time.
#
# Unit of comparison: one (row_id, target). Main rows have two targets (russia, ukraine);
# placebo rows have one (the row's entity). A coder's code for a target is one of
#   positive | neutral | negative | unmentioned | uncodable
# where uncodable=1 overrides the stance columns. Disagreement = the two coders' codes differ
# (stance + uncodable). Confidence and historical are recorded in the raw file, not adjudicated.
#
# Rules decided Nov 23, 2026
#   - If a coder has the same row in two files (Week-1 blank re-sent in week_02, or the five
#     Week-1 uncodable rows), the Week-1 code wins when it is filled; otherwise the later one.
#   - A blank row held by a coder who is no longer assigned to it (a Week-1 blank the other student
#     coded; Emily hn_0013, rc_3195) is ignored. A filled code from an unassigned coder is an error.
#   - Coder identities are hidden. Code A / Code B order is fixed per (row_id, target) by a hash
#     with seed 123, so it never changes between runs. The key is written to _admin only.
#   - Decisions already entered in the sheet are kept on re-run. If a coder later edits a raw
#     code behind an adjudicated row, the decision is cleared (kept in previous_final_code), the row
#     turns red (changed_since_adjudicated = 1) and is pending again. A decision needs a cited rule.
#   - Optional: coder_materials/<student>/week_02_OLD_partial.xlsx (an old week_02 coded on the student's
#     computer). Rows still assigned to that student were carried into the new files by
#     admin/carryover_old_partial.py and are skipped; rows now assigned to another student + Jared become
#     extra student-student pairs (supplementary_pairs.csv) for step 18 only, never final labels.
#   - Jon Green's blind sample is drawn once, only when nothing in scope is pending or incomplete, and is
#     never redrawn (design updated Dec 9; see section 8).
# Updated Dec 3, 2026 for the gold design (steps 19a-19d)
#   - Uses assignment_master_v3.csv when it exists (else v2). Students' week_02-05 files are read from
#     coder_materials/<s>/ or coder_materials/<s>/_on_hold/ (step 19b moved them). New sources: each student's
#     gold_01 file, Josh's week_02_OFFLINE file, Jared's SUPP file (step 19d). Missing optional files are logged.
#   - Same coder + row in several files is allowed only for Week-1 / week_02_OFFLINE / week_02 (in that
#     priority: the first filled code wins; offline beats week_02, matching step 19d).
#   - Every unit gets a set: gold (phase gold in v3), supp_dev (step 19d manifest), on_hold, or design (v2).
#     Gold units also get their fold (dev / sealed) from gold_split_v1.csv. The sheet lists dev rows first,
#     then supp_dev, then sealed, so the PI can adjudicate dev rows first.
#   - Jon's sample is drawn from ALL gold sentences with final labels (agreed or adjudicated), not only from
#     disagreements, so his blind agreement estimates the reliability of the gold labels. His file is BLIND:
#     sentence and context only; codes and decisions go to _admin/jon_audit_key.csv.
# Updated Dec 9, 2026 (decided Dec 4): Jon's sample = 200 main gold sentences, 150 that name Russia or Ukraine
#   by the keyword rule and 50 that name neither; inclusion probabilities in the key; no hints column.
#
# Updated Dec 9, 2026 for the pro-Ukraine top-up (19f v2, 19g): uses assignment_master_v4.csv when it exists; each
#   student's coder_materials/<s>/topup_ua_01_due_*.xlsx is read (required with v4); top-up units get set "topup" and
#   their fold from ua_topup_v2.csv. They are adjudicated with the gold rows but are kept out of Jon's sample and
#   out of the headline ICR scope (step 18 reports them separately).
#
# Usage: python3 17_build_adjudication.py <podcast_analysis_root>
# Reads  coder_materials/<student>/... , coder_review/Jared/... , coder_review/_admin/assignment_master_v3.csv (or v2),
#        coder_review/_admin/gold_split_v1.csv and supp_dev_josh_v1.csv (if present)
# Writes coder_review/adjudication/{adjudication_sheet.xlsx, adjudicated_final.csv, codes_raw_long.csv, supplementary_pairs.csv,
#        problems.csv, jon_audit_sample.xlsx (when complete), build_log.txt}
#        coder_review/_admin/adjudication_key.csv, coder_review/_admin/jon_audit_key.csv (with Jon's sample)
# Never writes inside coder_materials.
# Test: tests/test_17_18_adjudication_icr.py
###############################################################################
import sys, os, glob, hashlib
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import numpy as np, pandas as pd, openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = sys.argv[1]
SEED = 123
CM = os.path.join(ROOT, "coder_materials")
CR = os.path.join(ROOT, "coder_review")
OUT = os.path.join(CR, "adjudication")
MASTER_V3 = os.path.join(CR, "_admin", "assignment_master_v3.csv")
MASTER_V4 = os.path.join(CR, "_admin", "assignment_master_v4.csv")      # v3 + pro-Ukraine top-up pairs (19g)
MASTER = MASTER_V4 if os.path.exists(MASTER_V4) else MASTER_V3 if os.path.exists(MASTER_V3) else os.path.join(CR, "_admin", "assignment_master_v2.csv")
V3 = MASTER in (MASTER_V3, MASTER_V4)
V4 = MASTER == MASTER_V4
TOPUP = os.path.join(CR, "_admin", "ua_topup_v2.csv")
SPLIT = os.path.join(CR, "_admin", "gold_split_v1.csv")
SUPP = os.path.join(CR, "_admin", "supp_dev_josh_v1.csv")
KEY = os.path.join(CR, "_admin", "adjudication_key.csv")
JON_KEY = os.path.join(CR, "_admin", "jon_audit_key.csv")
SHEET = os.path.join(OUT, "adjudication_sheet.xlsx")
JON = os.path.join(OUT, "jon_audit_sample.xlsx")
CODES = ["positive", "neutral", "negative", "unmentioned", "uncodable"]
STANCES = CODES[:4]

# Every coded file, in priority order per coder (Week-1 first). (coder, path, sheet, required)
# A student's week_02-05 file is read from coder_materials/<s>/ or, after step 19b, from <s>/_on_hold/.
def week(s, f):
    a, b = f"coder_materials/{s}/{f}", f"coder_materials/{s}/_on_hold/{f}"
    ea, eb = os.path.exists(os.path.join(ROOT, a)), os.path.exists(os.path.join(ROOT, b))
    assert not (ea and eb), f"{f} exists both in {s}/ and {s}/_on_hold/"
    return b if eb else a
SOURCES = [
    ("Emily", "coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx", "main", True),
    ("Josh",  "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx", "main", True),
    ("Pam",   "coder_materials/Pam/week_01_due_2026-10-02.xlsx", "main", True),
]
for s in ["Emily", "Josh", "Pam"]:
    if s == "Josh": SOURCES.append((s, "coder_materials/Josh/_on_hold/week_02_OFFLINE.xlsx.xlsx", "main", False))
    SOURCES += [(s, week(s, "week_02_due_2026-12-04.xlsx"), "main", True),
                (s, week(s, "week_03_due_2026-12-11.xlsx"), "main", True),
                (s, week(s, "week_04_due_2026-12-18.xlsx"), "main", True),
                (s, week(s, "week_05_due_2027-01-08.xlsx"), "placebo", True),
                (s, f"coder_materials/{s}/gold_01_due_2026-12-14.xlsx", "main", V3)]
    tu = sorted(glob.glob(os.path.join(ROOT, f"coder_materials/{s}/topup_ua_01_due_*.xlsx")))
    assert len(tu) <= 1, f"several top-up files for {s}: {tu}"
    if V4: assert tu, f"master v4 in use but {s} has no topup_ua_01 file"
    if tu: SOURCES.append((s, os.path.relpath(tu[0], ROOT), "main", V4))
SOURCES += [("Jared", "coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx", "main", True),
            ("Jared", "coder_review/Jared/jared_SUPP_josh_double_code.xlsx", "main", False),   # before the old batches
            ("Jared", "coder_review/Jared/jared_TG_B_union_new.xlsx", "main", False),
            ("Jared", "coder_review/Jared/jared_WB_C1_main.xlsx", "main", False),
            ("Jared", "coder_review/Jared/jared_WB_C2_main.xlsx", "main", False),
            ("Jared", "coder_review/Jared/jared_WB_D_placebo.xlsx", "placebo", False)]
def kind(rel):
    b = os.path.basename(rel)
    if b.startswith("jared_SUPP"): return "jsupp"
    if b.startswith(("jared_TG_B", "jared_WB_")): return "jold"           # Jared's on-hold batches (stopped Dec 3)
    return "w1" if b.startswith("week_01") else "off" if "OFFLINE" in b else "w2" if b.startswith("week_02") else "other"
RULES_MAIN = ["Plain reading (no special rule)", "Decision procedure (s.1)", "Tie-breakers (s.1)",
              "Rule A: target named or heavily implied", "Rule B: battlefield events neutral",
              "Rule C: territory disputes neutral", "Rule D: questions default neutral",
              "1b: framing devices = stance", "1c: referent test / reported speech",
              "1d: collusion / Russiagate", "Uncodable (s.2)", "Other (see notes)"]
RULES_PLAC = ["Placebo: plain reading", "Placebo: stance label (s.1)", "Placebo: tie-breakers",
              "Placebo: worked example (s.3)", "Placebo: uncodable (s.2)", "Other (see notes)"]

_cm = os.path.realpath(CM)
def assert_outside_cm(path):
    rp = os.path.realpath(path)
    assert rp != _cm and not rp.startswith(_cm + os.sep), f"refusing to write inside coder_materials: {path}"
log, problems = [], []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

def is_one(v):
    return str(v).strip() in ("1", "1.0", "True", "true")

def norm(v):
    if v is None or (isinstance(v, float) and np.isnan(v)): return None
    s = str(v).strip().lower()
    return s if s else None

# ---- 1. assignment master ------------------------------------------------------
M = pd.read_csv(MASTER, keep_default_na=False)
assert len(M) == 8000 and M.row_id.is_unique, (len(M), M.row_id.is_unique)
assert (M[["coder1", "coder2"]] != "").all().all(), "blank coder in master"
assert set(M.block) == {"main", "placebo"} and M[["coder1", "coder2"]].notna().all().all()
assert (M.coder1 != M.coder2).all()
MI = M.set_index("row_id")
supp_ids = set(pd.read_csv(SUPP).row_id) if os.path.exists(SUPP) else set()
assert supp_ids <= set(MI.index), "supp_dev row not in master"
fold_of = dict(zip(*pd.read_csv(SPLIT)[["row_id", "fold"]].values.T)) if os.path.exists(SPLIT) else {}
if V4:
    TU = pd.read_csv(TOPUP)
    assert set(TU.row_id) == set(MI.index[MI.phase == "topup"]), "master v4 top-up rows differ from ua_topup_v2.csv"
    assert not set(TU.row_id) & set(fold_of) and not set(TU.row_id) & supp_ids
    fold_of.update(dict(zip(TU.row_id, TU.fold)))
def set_of(r):
    if not V3: return "design"
    if MI.at[r, "phase"] == "gold": return "gold"
    if MI.at[r, "phase"] == "topup": return "topup"
    return "supp_dev" if r in supp_ids else "on_hold"
if V3: assert not any(MI.at[r, "phase"] == "gold" for r in supp_ids), "supp_dev row is a gold row"
say(f"[1] master: {os.path.basename(MASTER)}, {len(M)} rows; status {M.status.value_counts().to_dict()}; "
    f"supp_dev {len(supp_ids)}; split {'yes' if fold_of else 'no'}")

# ---- 2. raw codes from every file ---------------------------------------------
raw = []                      # one record per (coder, file, row_id, target)
n_unassigned_blank = {}       # (coder, file) -> blank rows ignored because the coder is no longer assigned (logged)
ctx = {}                      # row_id -> context for the sheet
for prio, (coder, rel, sheet, required) in enumerate(SOURCES):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        assert not required, f"missing coded file {rel}"
        say(f"    (optional file not present: {rel})"); continue
    d = pd.read_excel(p, sheet_name=sheet)
    assert d.row_id.is_unique, f"duplicate row_id inside {rel}"
    unknown = set(d.row_id) - set(MI.index)
    assert not unknown, f"{rel} has {len(unknown)} rows not in the assignment master, e.g. {sorted(unknown)[:3]}"
    for t in d.itertuples(index=False):
        r = t.row_id
        if coder not in (MI.at[r, "coder1"], MI.at[r, "coder2"]):
            # Allowed only for an untouched row: a Week-1 blank the other student coded (step 15, A2 case).
            vals = [getattr(t, c) for c in ("stance_russia", "stance_ukraine", "stance") if hasattr(t, c)]
            assert all(norm(v) is None for v in vals) and not is_one(getattr(t, "uncodable")), \
                f"{coder} has {r} in {rel} but is not assigned to it"
            n_unassigned_blank[(coder, rel)] = n_unassigned_blank.get((coder, rel), 0) + 1
            continue
        if r not in ctx:
            ctx[r] = dict(show=t.show, date=str(t.date)[:10], prev_sentence=t.prev_sentence, sentence=t.sentence,
                          next_sentence=t.next_sentence)
        unc = is_one(getattr(t, "uncodable"))
        targets = [("russia", "stance_russia"), ("ukraine", "stance_ukraine")] if sheet == "main" \
            else [(MI.at[r, "grp"], "stance")]
        for tgt, col in targets:
            v = norm(getattr(t, col))
            if unc:
                code = "uncodable"
            elif v is None:
                code = None
            elif v in STANCES:
                code = v
            else:
                code = None; problems.append(dict(kind="invalid_code", coder=coder, file=rel, row_id=r, target=tgt, value=v))
            raw.append(dict(coder=coder, file=rel, prio=prio, row_id=r, target=tgt, code=code,
                            confidence=norm(getattr(t, "confidence")),
                            historical=(norm(getattr(t, "historical")) if sheet == "main" else None)))
R = pd.DataFrame(raw)
for (c, f), n in sorted(n_unassigned_blank.items()):
    say(f"    ignored {n} blank rows held by {c} but no longer assigned to them ({f})")
# a coder may hold a row in several files only across Week-1 / week_02_OFFLINE / week_02 (re-sent blanks,
# Week-1 uncodables, Josh's offline copy of week_02); priority = SOURCES order (Week-1, offline, week_02)
dup = R.sort_values("prio", kind="stable").drop_duplicates(["coder", "file", "row_id"]).groupby(["coder", "row_id"]).file.apply(list)
multi = dup[dup.apply(len) > 1]
bad = multi[~multi.apply(lambda fs: [kind(f) for f in fs] in (["w1", "w2"], ["off", "w2"], ["w1", "off", "w2"], ["jsupp", "jold"]))]
assert bad.empty, f"unexpected duplicate rows across files, e.g. {bad.head(3).to_dict()}"
# a SUPP row may also sit in one of Jared's old on-hold batch files, but only blank there (else it is ambiguous)
old_coded = R[R.file.map(kind).eq("jold") & R.code.notna() & R.row_id.isin(R.row_id[R.file.map(kind).eq("jsupp")])]
assert old_coded.empty, f"Jared coded a SUPP row in an old batch file too: {old_coded.row_id.unique()[:5]}"
say(f"[2] raw codes: {R.file.nunique()} files, {R.row_id.nunique()} rows seen; {len(multi)} coder-rows in several files "
    f"(Week-1 / offline / week_02)")

# one code per (coder, row_id, target): first filled code in priority order (Week-1 first)
R = R.sort_values("prio", kind="stable")
filled = R[R.code.notna()].drop_duplicates(["coder", "row_id", "target"], keep="first")
assert_outside_cm(OUT); os.makedirs(OUT, exist_ok=True)
R.drop(columns="prio").to_csv(os.path.join(OUT, "codes_raw_long.csv"), index=False)
code_of = {(c, r, t): v for c, r, t, v in zip(filled.coder, filled.row_id, filled.target, filled.code)}

# ---- 2b. extra codes from old partial files (optional; never part of the design) ----------
# A student's old week_02 coded on their own computer (see admin/carryover_old_partial.py). Rows still
# assigned to that student were carried into the new files and are read there, so they are skipped here.
# Rows now assigned to another student + Jared become EXTRA student-student pairs for step 18 only.
extra, n_skip_carried, n_out = [], 0, 0
for s in ["Emily", "Josh", "Pam"]:
    rel = f"coder_materials/{s}/week_02_OLD_partial.xlsx"
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p): continue
    xl = pd.ExcelFile(p)
    d = pd.read_excel(p, sheet_name="main" if "main" in xl.sheet_names else xl.sheet_names[0])
    assert d.row_id.is_unique, f"duplicate row_id inside {rel}"
    for t in d.itertuples(index=False):
        r = t.row_id
        if r not in MI.index: n_out += 1; continue
        unc = is_one(getattr(t, "uncodable"))
        for tgt, col in (("russia", "stance_russia"), ("ukraine", "stance_ukraine")):
            v = norm(getattr(t, col))
            code = "uncodable" if unc else (v if v in STANCES else None)
            if v is not None and v not in STANCES and not unc:
                problems.append(dict(kind="invalid_code_extra", coder=s, file=rel, row_id=r, target=tgt, value=v))
            if code is None: continue
            if s in (MI.at[r, "coder1"], MI.at[r, "coder2"]):
                n_skip_carried += 1
                cur = code_of.get((s, r, tgt))
                if cur is not None and cur != code:
                    problems.append(dict(kind="carried_code_changed_in_new_file", coder=s, file=rel, row_id=r, target=tgt,
                                         value=f"old {code} -> new {cur}"))
                continue
            extra.append(dict(coder_x=s, row_id=r, target=tgt, code_x=code))
X = pd.DataFrame(extra, columns=["coder_x", "row_id", "target", "code_x"])
sup = []
for s, r, tgt, cx in zip(X.coder_x, X.row_id, X.target, X.code_x):
    for c in (MI.at[r, "coder1"], MI.at[r, "coder2"]):
        if c in ("Jared", s): continue
        cy = code_of.get((c, r, tgt))
        if cy is not None:
            sup.append(dict(row_id=r, block=MI.at[r, "block"], grp=MI.at[r, "grp"], target=tgt,
                            coder_x=s, coder_y=c, code_x=cx, code_y=cy))
SUP = pd.DataFrame(sup, columns=["row_id", "block", "grp", "target", "coder_x", "coder_y", "code_x", "code_y"])
SUP.to_csv(os.path.join(OUT, "supplementary_pairs.csv"), index=False)
say(f"[2b] extra codes from old partial files: {len(X)} (skipped {n_skip_carried} carried, {n_out} rows outside the sample); "
    f"{len(SUP)} complete extra student-student pairs so far")

# ---- 3. compare per (row_id, target) ------------------------------------------
units = []
for r in M.row_id:
    tg = ["russia", "ukraine"] if MI.at[r, "block"] == "main" else [MI.at[r, "grp"]]
    c1, c2 = MI.at[r, "coder1"], MI.at[r, "coder2"]
    for t in tg:
        a, b = code_of.get((c1, r, t)), code_of.get((c2, r, t))
        status = "incomplete" if (a is None or b is None) else ("agreed" if a == b else "disagree")
        units.append(dict(row_id=r, block=MI.at[r, "block"], grp=MI.at[r, "grp"], target=t, coder1=c1, coder2=c2,
                          code_1=a, code_2=b, status=status, set=set_of(r), fold=fold_of.get(r, "")))
U = pd.DataFrame(units)
assert len(U) == 2 * (M.block == "main").sum() + (M.block == "placebo").sum()
say(f"[3] units: {len(U)}; {U.status.value_counts().to_dict()}")
say("    by set: " + str(U.groupby(["set", "status"]).size().to_dict()))

# ---- 4. blind A/B order (stable hash, seed 123) and key ---------------------------
def a_is_coder1(r, t):
    return int(hashlib.sha256(f"{SEED}|{r}|{t}".encode()).hexdigest(), 16) % 2 == 0
D = U[(U.status == "disagree") & (U.set != "on_hold")].copy()     # on-hold pairs are not adjudicated now
first = [a_is_coder1(r, t) for r, t in zip(D.row_id, D.target)]
D["code_A"] = np.where(first, D.code_1, D.code_2); D["code_B"] = np.where(first, D.code_2, D.code_1)
D["coder_A"] = np.where(first, D.coder1, D.coder2); D["coder_B"] = np.where(first, D.coder2, D.coder1)
assert (D.code_A != D.code_B).all()
assert_outside_cm(KEY)
D[["row_id", "target", "coder_A", "coder_B"]].to_csv(KEY, index=False)

# ---- 5. carry over decisions already in the sheet --------------------------------
# A decision is stamped with the two codes it was made on (stamp_A, stamp_B). If either raw code
# later changes, the decision is cleared (kept as previous_final_code) and the row is pending again.
def txt(v):
    return v if isinstance(v, str) and v.strip() else None
prev = {}
if os.path.exists(SHEET):
    for sh in ("main", "placebo"):
        x = pd.read_excel(SHEET, sheet_name=sh)
        for t in x.to_dict("records"):
            prev[(t["row_id"], t["target"])] = dict(final_code=norm(t.get("final_code")), rule=txt(t.get("rule")),
                notes=txt(t.get("notes")), code_A=t.get("code_A"), code_B=t.get("code_B"),
                stamp_A=txt(t.get("stamp_A")), stamp_B=txt(t.get("stamp_B")),
                previous_final_code=txt(t.get("previous_final_code")))
cur_keys = set(zip(D.row_id, D.target))
for k, v in prev.items():
    if k not in cur_keys and v["final_code"] is not None:
        problems.append(dict(kind="adjudicated_row_no_longer_a_disagreement", coder="", file="adjudication_sheet.xlsx",
                             row_id=k[0], target=k[1], value=v["final_code"]))
fin, rule, notes, prevfin, stA, stB = [], [], [], [], [], []
for r, t, a, b in zip(D.row_id, D.target, D.code_A, D.code_B):
    p = prev.get((r, t))
    if p is None:
        fin.append(None); rule.append(None); notes.append(None); prevfin.append(None); stA.append(None); stB.append(None); continue
    notes.append(p["notes"])
    fc = p["final_code"]
    if fc is None:
        fin.append(None); rule.append(p["rule"]); prevfin.append(p["previous_final_code"]); stA.append(None); stB.append(None); continue
    stamp = (p["stamp_A"], p["stamp_B"]) if p["stamp_A"] else (p["code_A"], p["code_B"])
    if stamp != (a, b):                                   # raw codes changed after the decision
        fin.append(None); rule.append(None); prevfin.append(fc); stA.append(None); stB.append(None)
        problems.append(dict(kind="raw_code_changed_after_adjudication", coder="", file="adjudication_sheet.xlsx",
                             row_id=r, target=t, value=f"{stamp} -> {(a, b)}; previous decision {fc}"))
        continue
    if fc not in CODES:
        problems.append(dict(kind="invalid_final_code", coder="Jared", file="adjudication_sheet.xlsx", row_id=r, target=t, value=fc))
    elif p["rule"] is None:
        problems.append(dict(kind="final_code_without_rule", coder="Jared", file="adjudication_sheet.xlsx", row_id=r, target=t, value=fc))
    fin.append(fc); rule.append(p["rule"]); prevfin.append(p["previous_final_code"]); stA.append(stamp[0]); stB.append(stamp[1])
D["final_code"], D["rule"], D["notes"] = fin, rule, notes
D["previous_final_code"], D["stamp_A"], D["stamp_B"] = prevfin, stA, stB
D["changed_since_adjudicated"] = (D.previous_final_code.notna() & D.final_code.isna()).astype(int)
done = D.final_code.isin(CODES) & D.rule.notna()
say(f"[5] disagreements {len(D)}: adjudicated {int(done.sum())}, pending {int((~done).sum())}, "
    f"re-check after raw-code change {int(D.changed_since_adjudicated.sum())}")

# ---- 6. write the blind sheet -------------------------------------------------------
cols = ["row_id", "target", "show", "date", "prev_sentence", "sentence", "next_sentence",
        "code_A", "code_B", "final_code", "rule", "notes", "changed_since_adjudicated",
        "previous_final_code", "stamp_A", "stamp_B", "fold"]
D["fold"] = np.where(D.set == "supp_dev", "supp_dev", D.fold)
D["_ord"] = D.fold.map({"dev": 0, "supp_dev": 1, "sealed": 2}).fillna(3)
for k in ["show", "date", "prev_sentence", "sentence", "next_sentence"]:
    D[k] = [ctx[r][k] for r in D.row_id]
wb = openpyxl.Workbook(); wb.remove(wb.active)
wr = wb.create_sheet("rules")
for i, v in enumerate(RULES_MAIN): wr.cell(row=i + 1, column=1, value=v)
for i, v in enumerate(RULES_PLAC): wr.cell(row=i + 1, column=2, value=v)
for i, v in enumerate(CODES): wr.cell(row=i + 1, column=3, value=v)
for sh, rule_rng in (("main", f"rules!$A$1:$A${len(RULES_MAIN)}"), ("placebo", f"rules!$B$1:$B${len(RULES_PLAC)}")):
    x = D[D.block == sh].sort_values(["_ord", "row_id", "target"])[cols]
    ws = wb.create_sheet(sh, 0 if sh == "main" else 1)
    ws.append(cols)
    for t in x.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and np.isnan(v)) else v for v in t])
    n = len(x) + 1
    hdr = PatternFill("solid", fgColor="404040"); yel = PatternFill("solid", fgColor="FFF2CC"); red = PatternFill("solid", fgColor="F4CCCC")
    for c in ws[1]: c.fill = hdr; c.font = Font(bold=True, color="FFFFFF")
    for row in ws.iter_rows(min_row=2, max_row=n):
        for c in row[9:12]: c.fill = yel
        if row[12].value == 1:
            for c in row: c.fill = red
        row[5].font = Font(bold=True); row[5].alignment = Alignment(wrap_text=True)
    for i, w in enumerate([10, 12, 16, 11, 40, 48, 40, 12, 12, 13, 30, 26, 10, 12, 10, 10, 10]):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = w
    for L in ("O", "P"): ws.column_dimensions[L].hidden = True       # stamps: codes the decision was made on
    ws.freeze_panes = "H2"
    if n > 1:
        dv = DataValidation(type="list", formula1=f"rules!$C$1:$C${len(CODES)}", allow_blank=True); dv.add(f"J2:J{n}"); ws.add_data_validation(dv)
        dv = DataValidation(type="list", formula1=rule_rng, allow_blank=True); dv.add(f"K2:K{n}"); ws.add_data_validation(dv)
wi = wb.create_sheet("info")
for line in ["Blind adjudication sheet. Code A and Code B are the two coders' codes; identities are hidden.",
             "Fill final_code and rule (dropdowns) and notes if useful. Save in place; re-running 17 keeps your entries.",
             "Red rows: a coder changed a raw code after you adjudicated it. Your old decision is in previous_final_code; re-enter final_code and rule.",
             "A decision counts only when both final_code and rule are filled.",
             "Rows are ordered dev first, then supp_dev, then sealed (fold column, far right). Adjudicate dev rows first.",
             "Codes: positive, neutral, negative, unmentioned, uncodable. Codebook v2.6 (main), placebo v1.3."]:
    wi.append([line])
wr.sheet_state = "hidden"
assert_outside_cm(SHEET); wb.save(SHEET)

# ---- 7. final labels for every unit ---------------------------------------------------
dec = {(r, t): (fc, ru) for r, t, fc, ru, ok in zip(D.row_id, D.target, D.final_code, D.rule, done) if ok}
fc, ru, st = [], [], []
for r, t, s, a in zip(U.row_id, U.target, U.status, U.code_1):
    if s == "agreed": fc.append(a); ru.append(None); st.append("agreed")
    elif s == "disagree" and (r, t) in dec: fc.append(dec[(r, t)][0]); ru.append(dec[(r, t)][1]); st.append("adjudicated")
    elif s == "disagree": fc.append(None); ru.append(None); st.append("pending")
    else: fc.append(None); ru.append(None); st.append("incomplete")
U["final_code"], U["rule"], U["final_status"] = fc, ru, st
U.loc[(U.set == "on_hold") & (U.final_status == "pending"), "final_status"] = "on_hold_disagree"
assert U.loc[U.final_status.isin(["agreed", "adjudicated"]), "final_code"].isin(CODES).all()
U.to_csv(os.path.join(OUT, "adjudicated_final.csv"), index=False)
say(f"[7] final status: {U.final_status.value_counts().to_dict()}")

# ---- 8. Jon's blind sample (once, when nothing in scope is pending or incomplete) -------------------
# Decided Dec 4, 2026: Jon codes 200 gold SENTENCES (both targets, like the coders), stratified by the
# deterministic keyword rule (coding_hints RU / UA, the NAMED-RU / NAMED-UA hint rule): 150 sentences that
# name Russia or Ukraine, 50 that name neither. Stratifying on the keyword rule, not on the adjudicated
# labels, keeps the sample independent of the labels Jon is checking. Inclusion probability per stratum is
# written to the key so alpha can be weighted back to the gold mix. Jon's file has no hints column and no
# codes or decisions. Scope = main gold rows (v3) or main design rows (v2); placebo rows are excluded
# (placebo plan is an open problem, Dec 4). A sentence is eligible when both of its units have a final label.
JON_STRATA = {"named": 150, "not_named": 50}
SC = U[U.set.isin(["gold", "design"]) & (U.block == "main")]
if os.path.exists(JON) or os.path.exists(JON_KEY):
    assert os.path.exists(JON) and os.path.exists(JON_KEY), "Jon sample or its key is missing: never redraw; restore it"
    say("[8] Jon sample already drawn; not redrawn")
elif (SC.final_status.isin(["pending", "incomplete"])).any():
    say(f"[8] Jon sample waits until every gold unit is coded and adjudicated "
        f"({int((SC.final_status == 'pending').sum())} pending, {int((SC.final_status == 'incomplete').sum())} incomplete)")
else:
    _d = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [os.path.join(_d, "admin"), _d]
    from coding_hints import RU as _RU, UA as _UA
    W = SC.pivot(index="row_id", columns="target", values="final_code")
    St = SC.pivot(index="row_id", columns="target", values="final_status")
    assert W.notna().all().all() and set(W.columns) == {"russia", "ukraine"}
    A = pd.DataFrame({"row_id": sorted(W.index)})
    A["sentence_txt"] = [str(ctx[r]["sentence"] or "") for r in A.row_id]
    A["kw_stratum"] = np.where([bool(_RU.search(s) or _UA.search(s)) for s in A.sentence_txt], "named", "not_named")
    size = A.kw_stratum.value_counts().reindex(list(JON_STRATA), fill_value=0)
    take = {s: min(n, int(size[s])) for s, n in JON_STRATA.items()}
    if any(take[s] < JON_STRATA[s] for s in JON_STRATA):
        problems.append(dict(kind="jon_stratum_short", coder="", file="jon_audit_sample.xlsx", row_id="", target="",
                             value=f"wanted {JON_STRATA}, available {size.to_dict()}"))
    rng = np.random.default_rng(SEED); pick = []
    for s in JON_STRATA:                                       # fixed stratum order, sorted ids -> reproducible
        ids = sorted(A.row_id[A.kw_stratum == s])
        idx = rng.choice(len(ids), take[s], replace=False)
        pick += [ids[i] for i in sorted(idx)]
    S = A.set_index("row_id").loc[pick].reset_index()
    S["p_incl"] = [take[s] / size[s] for s in S.kw_stratum]
    keyc = pd.DataFrame({"row_id": S.row_id, "kw_stratum": S.kw_stratum, "p_incl": S.p_incl,
                         "final_russia": [W.at[r, "russia"] for r in S.row_id], "final_ukraine": [W.at[r, "ukraine"] for r in S.row_id],
                         "status_russia": [St.at[r, "russia"] for r in S.row_id], "status_ukraine": [St.at[r, "ukraine"] for r in S.row_id],
                         "set": [MI.at[r, "phase"] if V3 else "design" for r in S.row_id], "fold": [fold_of.get(r, "") for r in S.row_id]})
    J = pd.DataFrame({"row_id": S.row_id})
    for k2 in ["show", "date", "prev_sentence", "sentence", "next_sentence"]:
        J[k2] = [ctx[r][k2] for r in J.row_id]
    for k2 in ["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]:
        J[k2] = None                                           # BLIND: no codes, decisions or hints
    J = J.sample(frac=1, random_state=SEED).reset_index(drop=True)   # strata not visible from row order
    assert J.row_id.is_unique and len(J) == sum(take.values()) and set(J.row_id) == set(keyc.row_id)
    assert not set(J.columns) & {"hints", "final_code", "code_A", "code_B", "rule", "kw_stratum", "p_incl"}
    assert_outside_cm(JON); assert_outside_cm(JON_KEY)
    with open(JON_KEY, "x") as fh: keyc.to_csv(fh, index=False)
    with open(JON, "xb") as fh: J.to_excel(fh, index=False, sheet_name="main")
    say(f"[8] Jon blind sample drawn: {len(J)} sentences {take} from strata {size.to_dict()}")

pd.DataFrame(problems, columns=["kind", "coder", "file", "row_id", "target", "value"]).to_csv(os.path.join(OUT, "problems.csv"), index=False)
if problems:
    say(f"WARNING: {len(problems)} problems written to adjudication/problems.csv "
        f"{pd.Series([p['kind'] for p in problems]).value_counts().to_dict()}")
open(os.path.join(OUT, "build_log.txt"), "w").write("\n".join(log) + "\n")

```

### `code/3_human_coding/18_icr_report.py`
```python
###############################################################################
# 18_icr_report.py -- inter-coder agreement from RAW (pre-adjudication) codes. Seed 123.
#
# Input: coder_review/adjudication/adjudicated_final.csv from step 17 (code_1, code_2 per
# (row_id, target) for the two assigned coders). Only complete pairs are used.
#
# Statistics
#   - Krippendorff's alpha, nominal, two coders per unit, no missing values within a unit:
#       coincidence matrix o_ck (each unit adds (a,b) and (b,a)); n_c = row sums; n = 2 * units
#       alpha = 1 - D_o / D_e,  D_o = sum_{c!=k} o_ck / n,  D_e = sum_{c!=k} n_c n_k / (n (n - 1))
#     Categories: positive, neutral, negative, unmentioned, uncodable. alpha is NaN when D_e = 0.
#   - 95% CI: nonparametric bootstrap over units (sentences for the gate, (row, target) otherwise),
#     1,000 resamples, seed 123, percentile interval.
#   - Percent agreement, and per-class specific agreement p_c = o_cc / n_c (share of a coder's
#     uses of class c that the other coder matched).
#   - Gate (mentioned vs unmentioned), per main sentence: "mentioned" if either target is
#     positive/neutral/negative for that coder, "unmentioned" if both targets are unmentioned;
#     sentences either coder marked uncodable are left out of the gate.
# Breakdowns: target (russia, ukraine, all placebo, each placebo entity), stratum x target,
# coder pair x target, and the gate overall / by stratum / by pair. Supplementary: extra student-student pairs
# from old partial files (step 17, supplementary_pairs.csv), alone and combined with the design's student pairs.
#
# Usage: python3 18_icr_report.py <podcast_analysis_root>
# Writes coder_review/icr/{icr_report.csv, icr_summary.md}
# Test: tests/test_17_18_adjudication_icr.py
###############################################################################
import sys, os
import numpy as np, pandas as pd

ROOT = sys.argv[1]
SEED = 123
B = 1000
IN = os.path.join(ROOT, "coder_review", "adjudication", "adjudicated_final.csv")
OUT = os.path.join(ROOT, "coder_review", "icr")
CODES = ["positive", "neutral", "negative", "unmentioned", "uncodable"]
GATE = ["mentioned", "unmentioned"]
cm = os.path.realpath(os.path.join(ROOT, "coder_materials")); ro = os.path.realpath(OUT)
assert not (ro == cm or ro.startswith(cm + os.sep)), "refusing to write inside coder_materials"
log = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

def coincidence(a, b, cats):
    ix = {c: i for i, c in enumerate(cats)}
    o = np.zeros((len(cats), len(cats)))
    np.add.at(o, ([ix[x] for x in a], [ix[y] for y in b]), 1)
    return o + o.T

def alpha_from(o):
    n_c = o.sum(axis=1); n = n_c.sum()
    if n < 2: return np.nan
    d_o = (o.sum() - np.trace(o)) / n
    d_e = (n_c.sum() ** 2 - (n_c ** 2).sum()) / (n * (n - 1))
    return np.nan if d_e == 0 else 1 - d_o / d_e

def stats(a, b, cats, rng):
    a, b = np.asarray(a), np.asarray(b); N = len(a)
    row = dict(n_units=N)
    if N == 0:
        return {**row, "alpha": np.nan, "ci_lo": np.nan, "ci_hi": np.nan, "pct_agree": np.nan}
    o = coincidence(a, b, cats)
    row["alpha"] = alpha_from(o)
    boots = []
    for _ in range(B):
        i = rng.integers(0, N, N)
        boots.append(alpha_from(coincidence(a[i], b[i], cats)))
    boots = np.array(boots, dtype=float); boots = boots[~np.isnan(boots)]
    row["ci_lo"], row["ci_hi"] = (np.percentile(boots, [2.5, 97.5]) if len(boots) else (np.nan, np.nan))
    row["pct_agree"] = float((a == b).mean())
    n_c = o.sum(axis=1)
    for j, c in enumerate(cats):
        row[f"n_{c}"] = int(n_c[j])
        row[f"agree_{c}"] = (o[j, j] / n_c[j]) if n_c[j] else np.nan
    return row

# ---- 1. load complete pairs -----------------------------------------------------
U = pd.read_csv(IN)
need = {"row_id", "block", "grp", "target", "coder1", "coder2", "code_1", "code_2", "status"}
assert need <= set(U.columns), need - set(U.columns)
C = U[U.status.isin(["agreed", "disagree"])].copy()
assert C.code_1.isin(CODES).all() and C.code_2.isin(CODES).all(), "unexpected code values"
# Dec 3 gold design: the headline scope is the gold set (or the whole design for a v2 run); the
# supplementary development pairs (step 19d) are reported separately; on-hold pairs are left out.
if "set" in C.columns:
    SD = C[C.set == "supp_dev"].copy()
    TP = C[C.set == "topup"].copy()                       # pro-Ukraine top-up (19f/19g), reported separately
    C = C[C.set.isin(["gold", "design"])].copy()
else:
    SD = C.iloc[0:0].copy(); TP = C.iloc[0:0].copy()
C["pair"] = [" + ".join(sorted(p)) for p in zip(C.coder1, C.coder2)]
C["family"] = np.where(C.block == "placebo", "placebo", C.target)
say(f"[1] complete pairs: {len(C)} of {len(U)} units; by family {C.family.value_counts().to_dict()}")

# ---- 2. target-level breakdowns -------------------------------------------------------
rng = np.random.default_rng(SEED)
rows = []
def add(scope, group, target, sub):
    rows.append(dict(scope=scope, group=group, target=target, **stats(sub.code_1, sub.code_2, CODES, rng)))
for fam in ["russia", "ukraine", "placebo"]:
    add("overall", "all", fam, C[C.family == fam])
for ent in sorted(C.loc[C.block == "placebo", "target"].unique()):
    add("placebo_entity", ent, ent, C[(C.block == "placebo") & (C.target == ent)])
for strat in sorted(C.loc[C.block == "main", "grp"].unique()):
    for fam in ["russia", "ukraine"]:
        add("stratum", strat, fam, C[(C.grp == strat) & (C.family == fam)])
for pair in sorted(C.pair.unique()):
    for fam in ["russia", "ukraine", "placebo"]:
        sub = C[(C.pair == pair) & (C.family == fam)]
        if len(sub): add("pair", pair, fam, sub)

# ---- 2a. supplementary development pairs (Josh + Jared, step 19d), separate from the headline scope ----
for fam in ["russia", "ukraine"]:
    sub = SD[SD.target == fam]
    if len(sub): rows.append(dict(scope="supp_dev", group="Josh + Jared (step 19d)", target=fam, **stats(sub.code_1, sub.code_2, CODES, rng)))
for fam in ["russia", "ukraine"]:
    sub = TP[TP.target == fam]
    if len(sub): rows.append(dict(scope="topup", group="pro-Ukraine top-up (step 19g)", target=fam,     # own RNG: adding the
                                  **stats(sub.code_1, sub.code_2, CODES, np.random.default_rng(SEED))))          # top-up never shifts other CIs

# ---- 2b. extra student-student pairs from old partial files (supplementary; not in the design) ----
SP = os.path.join(ROOT, "coder_review", "adjudication", "supplementary_pairs.csv")
if os.path.exists(SP):
    S = pd.read_csv(SP)
    if len(S):
        assert S.code_x.isin(CODES).all() and S.code_y.isin(CODES).all(), "unexpected code values in supplementary pairs"
        assert not (S.coder_x == "Jared").any() and not (S.coder_y == "Jared").any()
        S["family"] = np.where(S.block == "placebo", "placebo", S.target)
        for fam in ["russia", "ukraine"]:
            sub = S[S.family == fam]
            if len(sub):
                rows.append(dict(scope="supplementary_student_pairs", group="extra (old partial files)", target=fam,
                                 **stats(sub.code_x, sub.code_y, CODES, rng)))
            design_ss = C[(C.family == fam) & ~C.pair.str.contains("Jared")]
            both = pd.DataFrame({"a": list(design_ss.code_1) + list(sub.code_x), "b": list(design_ss.code_2) + list(sub.code_y)})
            if len(both):
                rows.append(dict(scope="student_student_combined", group="design + extra", target=fam,
                                 **stats(both.a, both.b, CODES, rng)))
        say(f"[2b] supplementary student-student pairs: {len(S)}")

# ---- 3. gate (mentioned vs unmentioned) per main sentence ---------------------------------
mm = C[C.block == "main"].pivot_table(index=["row_id", "grp", "pair"], columns="target",
                                      values=["code_1", "code_2"], aggfunc="first")
mm = mm.dropna()                                   # both targets complete for both coders
def gate(r, u):
    if "uncodable" in (r, u): return None
    return "mentioned" if (r in CODES[:3] or u in CODES[:3]) else "unmentioned"
G = pd.DataFrame({"g1": [gate(r, u) for r, u in zip(mm[("code_1", "russia")], mm[("code_1", "ukraine")])],
                  "g2": [gate(r, u) for r, u in zip(mm[("code_2", "russia")], mm[("code_2", "ukraine")])]},
                 index=mm.index).reset_index()
G = G.dropna(subset=["g1", "g2"])
def addg(scope, group, sub):
    rows.append(dict(scope=scope, group=group, target="gate", **stats(sub.g1, sub.g2, GATE, rng)))
addg("gate", "all", G)
for strat in sorted(G.grp.unique()): addg("gate_stratum", strat, G[G.grp == strat])
for pair in sorted(G.pair.unique()): addg("gate_pair", pair, G[G.pair == pair])

# ---- 4. write -------------------------------------------------------------------------
Rp = pd.DataFrame(rows)
os.makedirs(OUT, exist_ok=True)
Rp.to_csv(os.path.join(OUT, "icr_report.csv"), index=False)
def fmt(v): return "" if pd.isna(v) else f"{v:.2f}"
head = Rp[Rp.scope.isin(["overall", "gate"])]
md = ["# Inter-coder agreement (raw codes, before adjudication)", "",
      f"Complete pairs: {len(C)} (row, target) units; gate: {len(G)} sentences. Nominal Krippendorff's alpha; "
      f"95% CI from {B} bootstrap resamples of units (seed 123). Full breakdowns in icr_report.csv.", "",
      "| Target | Units | alpha | 95% CI | % agree |", "|---|---|---|---|---|"]
for t in head.itertuples():
    md.append(f"| {t.target} | {t.n_units} | {fmt(t.alpha)} | {fmt(t.ci_lo)}–{fmt(t.ci_hi)} | {fmt(t.pct_agree)} |")
md += ["", "| Pair | Target | Units | alpha | 95% CI |", "|---|---|---|---|---|"]
for t in Rp[Rp.scope == "pair"].itertuples():
    md.append(f"| {t.group} | {t.target} | {t.n_units} | {fmt(t.alpha)} | {fmt(t.ci_lo)}–{fmt(t.ci_hi)} |")
open(os.path.join(OUT, "icr_summary.md"), "w").write("\n".join(md) + "\n")
for t in head.itertuples():
    say(f"[4] {t.target:8s} units {t.n_units:5d}  alpha {fmt(t.alpha)}  CI {fmt(t.ci_lo)}-{fmt(t.ci_hi)}  agree {fmt(t.pct_agree)}")

```

### `code/3_human_coding/admin/coding_hints.py`
```python
###############################################################################
# coding_hints.py -- deterministic coding hints for the stance coders (decided Dec 3, 2026).
#
# Each hint points to a CODEBOOK RULE; no hint ever suggests a code. Hints come only from fixed
# keyword rules below (no model), so every coder sees the identical hint for the same sentence.
# Reference list: docs/coding_hints_reference.md -> coder_materials/ at release (one row per hint code).
# The LLM labeler does NOT get hints (decided Dec 3): shared wrong cues would inflate LLM-vs-gold agreement.
#
#   python3 coding_hints.py <podcast_analysis_root> --dry-run      sample + coverage, writes nothing
#   (writing the hints column into coder files is done by the gold release script, not here)
###############################################################################
import re

def rx(words):
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.I)

RU = rx([r"russia\w*", r"russian\w*", r"putin\w*", r"kremlin", r"moscow", r"lavrov", r"peskov", r"shoigu",
         r"prigozhin", r"wagner group", r"soviet union", r"the soviets", r"ussr", r"kgb", r"the russians"])
UA = rx([r"ukrain\w*", r"z[ae]l[ei]nsk\w*", r"kyiv", r"kiev", r"donbas+", r"donetsk", r"luhansk", r"crimea\w*",
         r"kharkiv", r"kharkov", r"karkov", r"mariupol", r"odesa", r"odessa", r"bakhmut", r"kherson", r"zaporizh\w*", r"azov",
         r"lviv", r"poroshenko", r"yanukovych", r"maidan"])
TERRITORY = rx([r"crimea\w*", r"donbas+", r"donetsk", r"luhansk", r"kyiv", r"kiev", r"kharkiv", r"kharkov", r"karkov", r"mariupol",
                r"odesa", r"odessa", r"bakhmut", r"kherson", r"zaporizh\w*", r"lviv"])
IMPLIED = re.compile(r"\b(?:the|this) (?:war|invasion|conflict)\b|special military operation|counter-?offensive|"
                     r"spring offensive|\bannexation\b|\breferend(?:um|a)\b|aid package|\$\s?\d+\s?billion|"
                     r"\d+\s?billion dollars|\bnuclear\b|\bnukes?\b", re.I)
COLLUSION = re.compile(r"\bcollu\w*|russia\s?-?gate|\bhoax\w*|\bmueller\b|\bsteele\b|\bdossier\b|"
                       r"russian? investigation|\binterference\b|\bruss(?:ia|ian) agent\b", re.I)
PLACE = re.compile(r"\bchernobyl\b|russian roulette|soviet-style|\bwagner\b(?!\s+group)", re.I)
MONEY = rx([r"aid", r"billions?", r"millions?", r"funding", r"fund\w*", r"money", r"taxpayers?", r"dollars?",
            r"blank check", r"spend\w*", r"send(?:ing)? weapons", r"arms packages?"])
SOVIET = re.compile(r"\bsoviet(?!\s+union)(?!-style)\w*", re.I)
WAR = re.compile(r"\b(?:the|this|that) war\b|\bthe conflict\b", re.I)
CORRUPT = rx([r"burisma", r"hunter", r"corrupt\w*", r"brib\w*", r"launder\w*", r"kickbacks?", r"money laundering"])
TOPIC = rx([r"nato", r"sanction\w*", r"elections?", r"swift", r"nord stream", r"united nations", r"\bun\b"])
PRE2014 = re.compile(r"\bsoviet\w*|\bussr\b|cold war|\byalta\b|\bstalin\w*|\blenin\w*|khrushchev|brezhnev|gorbachev|"
                     r"yeltsin|orange revolution|berlin wall|\b19[4-9]\d\b|\b200[0-9]\b|\bgeorgia\b.*\b(?:invad|war)\w*", re.I)

def found(pat, text):
    return sorted({m.group(0).lower() for m in pat.finditer(str(text or ""))})

CODES = ["NAMED-RU", "NAMED-UA", "RU-NEIGHBORS-ONLY", "UA-NEIGHBORS-ONLY", "IMPLIED", "COLLUSION", "PLACE",
         "SOVIET", "QUESTION", "AID/MONEY", "CORRUPTION", "TOPIC-ONLY", "TERRITORY", "PRE-2014?"]

def hints(prev, sent, nxt):
    """Return a list of short hint codes for one row (matched words in parentheses).
    Each code is one row of the reference list; a code names a rule, never a stance code."""
    s = str(sent or ""); ctx = f"{prev or ''} {nxt or ''}"
    out = []
    ru, ua = found(RU, s), found(UA, s)
    if ru: out.append(f"NAMED-RU ({', '.join(ru[:3])})")
    if ua: out.append(f"NAMED-UA ({', '.join(ua[:3])})")
    if not ru and found(RU, ctx): out.append("RU-NEIGHBORS-ONLY")
    if not ua and found(UA, ctx): out.append("UA-NEIGHBORS-ONLY")
    imp = found(IMPLIED, s)
    if imp: out.append(f"IMPLIED ({', '.join(imp[:3])})")
    col = found(COLLUSION, s)
    if col: out.append(f"COLLUSION ({', '.join(col[:3])})")
    pl = found(PLACE, s)
    if pl: out.append(f"PLACE ({', '.join(pl[:2])})")
    if found(SOVIET, s) and "soviet union" not in s.lower(): out.append("SOVIET")
    if s.strip().endswith("?"): out.append("QUESTION")
    if (ua or found(WAR, s) or found(re.compile(r"aid package", re.I), s)) and found(MONEY, s): out.append("AID/MONEY")
    cor = found(CORRUPT, s)
    if cor and (ua or "burisma" in cor): out.append(f"CORRUPTION ({', '.join(cor[:2])})")
    if not ru and not ua and not imp and found(TOPIC, s): out.append(f"TOPIC-ONLY ({', '.join(found(TOPIC, s)[:2])})")
    if ua and found(TERRITORY, s): out.append("TERRITORY")
    pre = found(PRE2014, s)
    if pre: out.append(f"PRE-2014? ({', '.join(pre[:2])})")
    assert all(h.split(" (")[0] in CODES for h in out), out
    return out

if __name__ == "__main__":
    import sys, os, glob
    import pandas as pd
    ROOT = sys.argv[1]
    assert "--dry-run" in sys.argv, "this script only has a dry run; writing is done by the release script"
    f = os.path.join(ROOT, "coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx")
    d = pd.read_excel(f, sheet_name="main")
    d["hints"] = [" | ".join(hints(p, s, n)) for p, s, n in zip(d.prev_sentence, d.sentence, d.next_sentence)]
    print(f"rows {len(d)}; rows with >=1 hint {int((d.hints != '').sum())} ({(d.hints != '').mean():.0%}); by stratum:")
    print(d.assign(h=d.hints != "").groupby("stratum").h.mean().round(2).to_string())
    codes = pd.Series([h.split(" (")[0] for hs in d.hints for h in hs.split(" | ") if h])
    print("\nhint counts:\n" + codes.value_counts().to_string())
    print("\n== rows from the Dec batch reviews (known errors)")
    for i in [55, 57, 101, 134, 154, 188, 22, 27, 126, 127, 178, 194, 88, 790]:
        print(f"#{i} {d.at[i,'row_id']}: {str(d.at[i,'sentence'])[:110]}\n     HINTS: {d.at[i,'hints'] or '(none)'}")
    print("\n== random sample of union rows")
    for i, t in d[d.stratum == "union"].sample(10, random_state=123).iterrows():
        print(f"#{i} {t.row_id}: {str(t.sentence)[:110]}\n     HINTS: {t.hints or '(none)'}")

```
