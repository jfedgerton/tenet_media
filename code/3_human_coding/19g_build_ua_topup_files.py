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
