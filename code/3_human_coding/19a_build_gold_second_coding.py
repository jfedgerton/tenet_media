###############################################################################
# 19a_build_gold_second_coding.py -- gold set by student-pair blind second coding (decided Dec 3, 2026).
# PI: Jared Edgerton, PSU. Seed 123.
#
# Design
#   Gold = the 1,762 Week-1 rows coded once by a student (Jared's batch A) + the 94 Week-1 rows
#   already coded by two students. Jared coded 207 batch-A rows; those stay Jared + student.
#   Every other batch-A row (1,555) goes to ONE student who is not its Week-1 coder and who does
#   not hold the row in their own Week-1 file (two rows Emily left blank that Pam coded).
#   Balance: strata in a fixed order, rows shuffled within stratum, each row to the less-loaded of
#   its two candidate students (running totals across strata, as in step 15). Totals within 3.
#   Each student's file is shuffled (seed 123), so a partly finished file is still a random subset.
#   All other rows (Jared batches B, C, D and the students' week_02-05 rows) are put on hold.
#   Students see a hints column (admin/coding_hints.py). Week-1 codes are never shown.
#
# Usage: python3 19a_build_gold_second_coding.py <podcast_analysis_root> <out_dir>
# Writes to <out_dir> only (refuses a path inside coder_materials):
#   <student>/gold_01_due_2026-12-14.xlsx, _admin/assignment_master_v3.csv, _admin/build_log.txt
# Release (moving files into coder_materials) is a separate step, run after approval.
# Test: tests/test_19a_gold_second_coding.py
###############################################################################
import sys, os
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import numpy as np, pandas as pd, openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin"))
from coding_hints import hints

ROOT, OUT = sys.argv[1], sys.argv[2]
SEED = 123
DUE = "2026-12-14"
STUDENTS = ["Emily", "Josh", "Pam"]
LETTER = {"Emily": "A", "Josh": "B", "Pam": "C"}
WEEK1 = {"Emily": "coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx",
         "Josh": "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
         "Pam": "coder_materials/Pam/week_01_due_2026-10-02.xlsx"}
JARED_A = "coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx"
MASTER = "coder_review/_admin/assignment_master_v2.csv"
COLS = ["row_id", "stratum", "show", "date", "prev_sentence", "sentence", "next_sentence", "hints",
        "stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes",
        "kw_russia", "kw_ukraine", "filename", "sentence_id", "uid"]
CODE = ["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]
CM = os.path.realpath(os.path.join(ROOT, "coder_materials"))
def outside_cm(p):
    rp = os.path.realpath(p)
    assert rp != CM and not rp.startswith(CM + os.sep), f"refusing to write inside coder_materials: {p}"
outside_cm(OUT)
rng = np.random.default_rng(SEED)
log = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

# ---- 1. inputs ------------------------------------------------------------------
M = pd.read_csv(os.path.join(ROOT, MASTER), dtype=str, keep_default_na=False)
assert len(M) == 8000 and M.row_id.is_unique
A = M[M.jared_batch == "A"]
assert len(A) == 1762 and (A.coder2 == "Jared").all() and A.coder1.isin(STUDENTS).all()
J = pd.read_excel(os.path.join(ROOT, JARED_A), sheet_name="main")
assert set(J.row_id) == set(A.row_id) and J.row_id.is_unique
unc = J.uncodable.map(lambda v: None if pd.isna(v) else str(v).strip())
assert unc.isin([None, "1", "1.0"]).all(), f"uncodable must be blank or 1; got {sorted(set(unc.dropna()) - {'1', '1.0'})}"
r, u, k = J.stance_russia.notna(), J.stance_ukraine.notna(), unc.isin(["1", "1.0"])
assert not ((r ^ u) & ~k).any(), "Jared has a row with only one target coded; fix before building"
jared_done = set(J.row_id[(r & u) | k])
todo = A[~A.row_id.isin(jared_done)]
say(f"[1] batch A {len(A)}: Jared coded {len(jared_done)}, to reassign {len(todo)}; "
    f"Week-1 coder of rows to reassign {todo.coder1.value_counts().to_dict()}")

# ---- 2. candidates: not the Week-1 coder, and not a student holding the row in Week-1 --------------
held = {}                                           # row_id -> students with the row in their Week-1 file
for s, f in WEEK1.items():
    for rid in pd.read_excel(os.path.join(ROOT, f), sheet_name="main").row_id:
        held.setdefault(rid, set()).add(s)
cand = {}
for rid, w1 in zip(todo.row_id, todo.coder1):
    assert w1 in held.get(rid, set()), f"{rid}: Week-1 coder {w1} does not hold the row"
    c = sorted(set(STUDENTS) - held[rid])
    assert len(c) >= 1, f"{rid}: no eligible student"
    cand[rid] = c
n_one = sum(len(c) == 1 for c in cand.values())
say(f"[2] candidates: {len(cand)} rows; {n_one} with a single eligible student (held blank in another Week-1 file)")

# ---- 3. assign (forced rows first, then greedy by stratum) -----------------------------------
J = J.set_index("row_id")
gold_of, load = {}, {s: 0 for s in STUDENTS}
for rid, c in sorted(cand.items()):
    if len(c) == 1: gold_of[rid] = c[0]; load[c[0]] += 1
for strat in ["union", "hard_negative", "nonunion_random"]:
    rows = sorted(rid for rid in cand if rid not in gold_of and J.loc[rid, "stratum"] == strat)
    rows = [rows[i] for i in rng.permutation(len(rows))]
    for rid in rows:
        a, b = cand[rid]; s = a if load[a] <= load[b] else b
        gold_of[rid] = s; load[s] += 1
assert set(gold_of) == set(cand) and all(gold_of[x] in cand[x] for x in cand)
assert all(gold_of[x] != w for x, w in zip(todo.row_id, todo.coder1))
assert max(load.values()) - min(load.values()) <= 3, load
say(f"[3] rows per student {load}")
tab = pd.crosstab(pd.Series([J.loc[x, "stratum"] for x in gold_of], name="stratum"),
                  pd.Series(list(gold_of.values()), name="gold_coder"))
say("    by stratum (report only):\n" + tab.to_string())
pair = pd.crosstab(pd.Series(list(todo.set_index("row_id").loc[list(gold_of), "coder1"]), name="week1_coder"),
                   pd.Series(list(gold_of.values()), name="gold_coder"))
say("    Week-1 coder x gold coder:\n" + pair.to_string())

# ---- 4. master v3 ---------------------------------------------------------------------
V3 = M.copy()
V3["v2_coder2"] = V3.coder2
V3["phase"] = "on_hold"
V3.loc[V3.status == "SS_done", "phase"] = "gold"
isA = V3.jared_batch == "A"
V3.loc[isA, "phase"] = "gold"
re_ = V3.row_id.isin(list(gold_of))
V3.loc[re_, "coder2"] = V3.loc[re_, "row_id"].map(gold_of)
V3.loc[re_, "status"] = "SS_gold"
V3.loc[re_, "jared_batch"] = ""
assert (V3.coder1 != V3.coder2).all()
assert (V3.phase == "gold").sum() == 1762 + (M.status == "SS_done").sum()
assert ((V3.phase == "gold") & (V3.coder2 == "Jared")).sum() == len(jared_done)
say("[4] master v3:", V3.groupby(["phase", "status"]).size().to_dict())

# ---- 5. write one gold file per student -----------------------------------------------------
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
    outside_cm(path); os.makedirs(os.path.dirname(path), exist_ok=True); wb.save(path)

files = []
for s in STUDENTS:
    mine = sorted(x for x, g in gold_of.items() if g == s)
    mine = [mine[i] for i in rng.permutation(len(mine))]
    d = J.loc[mine].reset_index()
    d["hints"] = [" | ".join(hints(p, t, nx)) for p, t, nx in zip(d.prev_sentence, d.sentence, d.next_sentence)]
    p = os.path.join(OUT, s, f"gold_01_due_{DUE}.xlsx")
    write(d, p, LETTER[s],
          [f"{s} - Gold coding. DUE MONDAY {DUE}.", None,
           f"{len(mine)} sentences: stance_russia + stance_ukraine per row. Codebook v2.6.",
           "Code in order, top to bottom. Fill only the yellow columns; save this file in place (keep the filename).",
           "The hints column points to a codebook rule; it never tells you the code. See coding_hints_reference.",
           "Do not compare answers with other coders. Use notes for judgment calls and devices."])
    files.append((s, p, mine))

outside_cm(os.path.join(OUT, "_admin", "x")); os.makedirs(os.path.join(OUT, "_admin"), exist_ok=True)
V3.to_csv(os.path.join(OUT, "_admin", "assignment_master_v3.csv"), index=False)

# ---- 6. re-read and verify -----------------------------------------------------------------
seen = []
for s, p, ids in files:
    x = pd.read_excel(p, sheet_name="main")
    assert list(x.row_id) == ids, f"row mismatch {p}"
    assert x[CODE].isna().all().all(), f"code cells not blank {p}"
    assert (x.sentence.astype(str).values == J.loc[ids, "sentence"].astype(str).values).all()
    assert not any(c in x.columns for c in ["coder1", "coder2", "week1_code"]), "identity/code leak"
    seen += ids
    say(f"[6] {os.path.relpath(p, OUT)}  {len(ids)} rows; rows with >=1 hint {x.hints.notna().mean():.0%}")
assert sorted(seen) == sorted(gold_of) and len(seen) == len(set(seen))
open(os.path.join(OUT, "_admin", "build_log.txt"), "w").write("\n".join(log) + "\n")
say("[6] verified")
