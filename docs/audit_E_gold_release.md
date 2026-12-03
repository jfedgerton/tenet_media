# GPT audit E: gold second coding (step 20), release (step 21), coding hints, and gold split lock (step 22), commit a12382d

Everything you need is in this file. The code is pasted at the bottom.

## Context
Human stance coding of podcast sentences (stance toward Russia and toward Ukraine, each positive / neutral / negative / unmentioned, plus uncodable=1). The design so far (assignment_master_v2.csv, 8,000 rows) paired each sentence with the PI (Jared) plus one student. The PI is stopping his coding. New plan: the gold set is the Week-1 rows. 1,762 Week-1 rows were coded once by a student (Jared's "batch A"). Jared coded 207 of them. The other 1,555 get a blind second code from a different student. The 94 rows already coded by two students stay as they are. Everything else goes on hold. The gold set will later serve as (a) validation data for an LLM coder and (b) the human-labeled random sample in design-based supervised learning (Egami et al. 2023), so inclusion must not depend on anything but the documented rules.

## Decisions the code must implement
1. A batch-A row counts as coded by Jared only if both targets are filled or uncodable=1. A row with one target filled is an error (stop).
2. Each of the 1,555 rows goes to exactly one student who is not its Week-1 coder and does not hold the row in their own Week-1 file (two rows Emily left blank that Pam coded can only go to Josh).
3. Forced rows first; then strata in the fixed order union, hard_negative, nonunion_random; rows shuffled within stratum (seed 123); each row to the less-loaded of its two candidates using running totals across strata. Totals within 3.
4. Each student's file is shuffled (seed 123) so a partly finished file is a random subset of that student's rows.
5. Students see prev_sentence, sentence, next_sentence, a hints column and the usual metadata. They never see the Week-1 code, who coded it, or Jared's codes. Code cells are blank with the same dropdowns as earlier files.
6. Master v3 = v2 plus columns v2_coder2 and phase. Reassigned rows get coder2 = new student, status SS_gold, jared_batch blank. phase = gold for batch A and SS_done rows, on_hold otherwise.
7. Hints are deterministic keyword rules. Each hint names a codebook rule and never a stance code. The LLM coder will not see hints.
9. Step 22: gold = batch A + SS_done rows (1,856). Cells = stratum x period (post if date >= 2023-10-01). 400 dev rows allocated to cells in proportion to cell size (largest remainder), SRS within cell (seed 123, sorted cells and ids). All other gold rows are sealed: they are the LLM test fold AND the human-labeled sample for design-based supervised learning (DSL). p_sealed per row = (cell size - dev in cell) / cell size. The script must refuse to overwrite an existing split.
8. Step 21 is dry run by default. With --go it moves the students' week_02-05 files to coder_materials/<student>/_on_hold/ (codes already in them are kept; Josh has 94 carried codes), copies the gold files, the hints reference list and master v3, checks md5 after each action, never overwrites, and writes a log. It validates every input before any action.

## Already verified
- Synthetic test (tests/test_20_gold_second_coding.py) passes. It checks no row goes to its Week-1 coder or a Week-1 holder, Jared's rows are not re-sent, balance within 3, master v3 matches the files, phase counts, blank code cells, identical output on a second run, and that a partial Jared row and an output path inside coder_materials both fail.
- Real run (staging only): 1,555 rows; Emily 519, Josh 518, Pam 518; by stratum 52-54 hard negative, 260-262 non-union, 204-205 union per student; 2 forced rows. Step 21 dry run lists 19 actions as expected.
- Step 21 has no synthetic test yet. It was ALREADY RUN for real on Dec 3 (19 actions, md5 verified after each). Students now hold the gold files. So for 20/21, report anything that requires patching the released files or master v3, and anything in 21's logic that would have been unsafe.
- Step 22 (locks a 400 dev / 1,456 sealed split of the 1,856 gold rows) was ALREADY RUN on Dec 3. Test tests/test_22_lock_gold_split.py passes (counts, proportional allocation within rounding, p_sealed equals the realized share per cell, refuses to re-draw, identical sha256 in a fresh tree). Real allocation (dev/sealed): hard_negative post 18/67, pre 22/78; nonunion_random post 105/383, pre 98/356; union post 33/119, pre 124/453.

## Please check
- Does 20 implement 1-6 exactly? Can any row reach a student who already saw it, or two students, or nobody? Can anything in the student file reveal the Week-1 code or coder (column, order, formatting)?
- Is the assignment independent of row content beyond stratum, so inclusion probabilities stay known? Does shuffling + greedy introduce any dependence on Week-1 coder that matters for estimating coder effects?
- Hints (coding_hints.py): any rule that effectively tells the coder a code? Regex bugs (word boundaries, the TOPIC list with `\bun\b` inside rx, which already adds boundaries)?
- Step 21: can a mid-run failure leave a half release? Can it overwrite or lose a student's work? Is the "codes kept" path safe for Josh's carried rows?
- The test: is it independent of the code? Name one concrete mutation of 20 it would miss.
- Step 22: is the allocation and draw correct and reproducible? Is p_sealed the right within-cell inclusion probability for DSL weights, given rows were first drawn into the 8,000-row sample and into Week 1 by earlier steps? Can the dev fold leak into the sealed fold or vice versa?

Report concrete bugs with file and line references first. List lower-priority suggestions separately. Do not propose new features or methods beyond what is needed to fix a bug.

## Code

### `code/3_human_coding/20_build_gold_second_coding.py`
```python
###############################################################################
# 20_build_gold_second_coding.py -- gold set by student-pair blind second coding (decided Dec 3, 2026).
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
# Usage: python3 20_build_gold_second_coding.py <podcast_analysis_root> <out_dir>
# Writes to <out_dir> only (refuses a path inside coder_materials):
#   <student>/gold_01_due_2026-12-14.xlsx, _admin/assignment_master_v3.csv, _admin/build_log.txt
# Release (moving files into coder_materials) is a separate step, run after approval.
# Test: tests/test_20_gold_second_coding.py
###############################################################################
import sys, os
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
r, u, k = J.stance_russia.notna(), J.stance_ukraine.notna(), J.uncodable.notna()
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
```

### `code/3_human_coding/21_release_gold.py`
```python
###############################################################################
# 21_release_gold.py -- release the Dec 3 gold files to the students (run once, after approval).
# 1. Moves each student's week_02-05 files to coder_materials/<student>/_on_hold/ (codes already in
#    them, e.g. Josh's 94 carried rows, are kept as is and logged).
# 2. Copies <staging>/<student>/gold_01_due_2026-12-14.xlsx into coder_materials/<student>/.
# 3. Copies the hints reference list (md/docx/pdf) into coder_materials/.
# 4. Copies assignment_master_v3.csv into coder_review/_admin/ (v2 is kept).
# Validates everything first, then acts; never overwrites; writes the log at the end.
# Usage: python3 21_release_gold.py <podcast_analysis_root> <staging_dir> [--go]   (dry run without --go)
# Test: tests/test_21_release_gold.py
###############################################################################
import sys, os, shutil, glob, hashlib, datetime
import pandas as pd
R, ST = sys.argv[1], sys.argv[2]
GO = "--go" in sys.argv
CM = f"{R}/coder_materials"
STUDENTS = ["Emily", "Josh", "Pam"]
GOLD = "gold_01_due_2026-12-14.xlsx"
HOLD = ["week_02_due_2026-12-04.xlsx", "week_03_due_2026-12-11.xlsx", "week_04_due_2026-12-18.xlsx", "week_05_due_2027-01-08.xlsx"]
REF = ["coding_hints_reference.md", "coding_hints_reference.docx", "coding_hints_reference.pdf"]
def md5(p): return hashlib.md5(open(p, "rb").read()).hexdigest()

# ---- validate --------------------------------------------------------------------
plan = []                                                   # (op, src, dst)
for s in STUDENTS:
    for f in HOLD:
        src = f"{CM}/{s}/{f}"; assert os.path.exists(src), f"missing {src}"
        d = pd.read_excel(src, sheet_name=0); c = "stance_russia" if "stance_russia" in d else "stance"
        dst = f"{CM}/{s}/_on_hold/{f}"; assert not os.path.exists(dst), f"exists {dst}"
        plan.append(("MOVE", src, dst, int(d[c].notna().sum())))
    g = f"{ST}/{s}/{GOLD}"; assert os.path.exists(g), f"missing {g}"
    dst = f"{CM}/{s}/{GOLD}"; assert not os.path.exists(dst), f"exists {dst}"
    x = pd.read_excel(g, sheet_name="main")
    assert x[["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]].isna().all().all()
    plan.append(("COPY", g, dst, len(x)))
for f in REF:
    src = f"{ST}/{f}"; assert os.path.exists(src), f"missing {src}"
    dst = f"{CM}/{f}"; assert not os.path.exists(dst), f"exists {dst}"
    plan.append(("COPY", src, dst, None))
src, dst = f"{ST}/_admin/assignment_master_v3.csv", f"{R}/coder_review/_admin/assignment_master_v3.csv"
assert os.path.exists(src) and not os.path.exists(dst)
plan.append(("COPY", src, dst, None))
ids = {s: set(pd.read_excel(f"{ST}/{s}/{GOLD}").row_id) for s in STUDENTS}
V3 = pd.read_csv(src, keep_default_na=False)
for s in STUDENTS:
    assert ids[s] == set(V3.row_id[(V3.status == "SS_gold") & (V3.coder2 == s)]), f"{s} gold file != master v3"

for op, a, b, n in plan:
    print(f"{op} {os.path.relpath(a, R)} -> {os.path.relpath(b, R)}" + (f"  ({n} {'codes kept' if op == 'MOVE' else 'rows'})" if n is not None else ""))
if not GO:
    print("\nDRY RUN: nothing changed. Re-run with --go to release."); sys.exit(0)

# ---- act -------------------------------------------------------------------------
log = []
for op, a, b, n in plan:
    h = md5(a); os.makedirs(os.path.dirname(b), exist_ok=True)
    (shutil.move if op == "MOVE" else shutil.copy2)(a, b)
    assert md5(b) == h, f"checksum mismatch {b}"
    log.append(f"{op} {os.path.relpath(a, R)} -> {os.path.relpath(b, R)} md5 {h}" + (f" n={n}" if n is not None else ""))
for s in STUDENTS:
    left = sorted(os.path.basename(p) for p in glob.glob(f"{CM}/{s}/*.xlsx"))
    assert GOLD in left and not set(HOLD) & set(left), (s, left)
stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
open(f"{R}/coder_review/_admin/release_log_gold_dec.txt", "w").write(f"release run {stamp}\n" + "\n".join(log) + "\n")
print(f"\n{len(log)} actions OK; log coder_review/_admin/release_log_gold_dec.txt")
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

### `tests/test_20_gold_second_coding.py`
```python
# Test for 20_build_gold_second_coding.py on a synthetic tree (seed 123).
# Run: python3 tests/test_20_gold_second_coding.py
import os, sys, subprocess, tempfile, shutil
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "20_build_gold_second_coding.py")
rng = np.random.default_rng(123)
S = ["Emily", "Josh", "Pam"]
W1 = {"Emily": "coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx",
      "Josh": "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
      "Pam": "coder_materials/Pam/week_01_due_2026-10-02.xlsx"}
STRAT = ["union", "hard_negative", "nonunion_random"]

def build(root, jared_n=207, partial=False):
    # 1,762 rows coded once (held by one student in Week 1) + 94 coded twice (held by two)
    ids = [f"rc_{i:04d}" for i in range(1856)]
    once, twice = ids[:1762], ids[1762:]
    held = {r: [str(rng.choice(S))] for r in once}
    held.update({r: list(rng.choice(S, 2, replace=False)) for r in twice})
    w1_coder = {r: held[r][0] for r in once}
    blank_holder = {}
    for r in once[:2]:                                   # mimic Emily blank / Pam coded
        held[r] = ["Pam", "Emily"]; w1_coder[r] = "Pam"; blank_holder[r] = "Emily"
    base = pd.DataFrame({"row_id": ids, "stratum": [STRAT[i % 3] for i in range(1856)], "show": "x", "date": "2024-01-01",
                         "prev_sentence": "Putin spoke.", "sentence": [f"Sentence {i} about Ukraine aid money?" for i in range(1856)],
                         "next_sentence": "", "kw_russia": "", "kw_ukraine": "", "filename": "f", "sentence_id": range(1856),
                         "uid": [f"u{i}" for i in range(1856)]})
    for s in S:
        mine = [r for r in ids if s in held[r]]
        d = base[base.row_id.isin(mine)].copy()
        d["stance_russia"] = ["neutral" if (r in twice or w1_coder.get(r) == s) else None for r in d.row_id]
        os.makedirs(os.path.dirname(os.path.join(root, W1[s])), exist_ok=True)
        d.to_excel(os.path.join(root, W1[s]), sheet_name="main", index=False)
    J = base[base.row_id.isin(once)].copy()
    J.insert(0, "coder", "J")
    for c in ["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]: J[c] = None
    J["stance_russia"] = J["stance_russia"].astype(object); J["stance_ukraine"] = J["stance_ukraine"].astype(object)
    J.iloc[:jared_n, J.columns.get_loc("stance_russia")] = "negative"
    J.iloc[:jared_n, J.columns.get_loc("stance_ukraine")] = "neutral"
    if partial: J.iloc[jared_n, J.columns.get_loc("stance_russia")] = "neutral"
    os.makedirs(os.path.join(root, "coder_review/Jared"), exist_ok=True)
    J.to_excel(os.path.join(root, "coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx"), sheet_name="main", index=False)
    rows = [dict(row_id=r, block="main", grp="union", uid="", status="SJ_week1", coder1=w1_coder[r], coder2="Jared",
                 student_new="", jared_batch="A") for r in once]
    rows += [dict(row_id=r, block="main", grp="union", uid="", status="SS_done", coder1=held[r][0], coder2=held[r][1],
                  student_new="", jared_batch="") for r in twice]
    rows += [dict(row_id=f"nw_{i:04d}", block="main", grp="union", uid="", status="SJ_new", coder1=S[i % 3], coder2="Jared",
                  student_new=S[i % 3], jared_batch="C") for i in range(8000 - 1856)]
    os.makedirs(os.path.join(root, "coder_review/_admin"), exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(root, "coder_review/_admin/assignment_master_v2.csv"), index=False)
    return w1_coder, held, blank_holder

def run(root, out):
    return subprocess.run([sys.executable, SCRIPT, root, out], capture_output=True, text=True)

# ---- main case ----
root = tempfile.mkdtemp(); out = os.path.join(root, "coder_review/_staging_gold")
w1, held, blank = build(root)
p = run(root, out); assert p.returncode == 0, p.stderr[-3000:]
V3 = pd.read_csv(os.path.join(out, "_admin/assignment_master_v3.csv"), keep_default_na=False)
got = {}
for s in S:
    x = pd.read_excel(os.path.join(out, s, "gold_01_due_2026-12-14.xlsx"), sheet_name="main")
    assert x[["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]].isna().all().all()
    assert "hints" in x.columns and x.hints.notna().all()
    for r in x.row_id: got[r] = s
J = pd.read_excel(os.path.join(root, "coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx"), sheet_name="main")
jdone = set(J.row_id[:207])
assert len(got) == 1762 - 207 and not (set(got) & jdone)                        # Jared's rows are not re-sent
assert all(got[r] != w1[r] for r in got)                                         # never the Week-1 coder
assert all(got[r] not in held[r] for r in got)                                   # never a Week-1 holder
assert all(got[r] != blank[r] for r in blank if r in got)
cnt = pd.Series(got).value_counts(); assert cnt.max() - cnt.min() <= 3, cnt
g = V3.set_index("row_id")
assert all(g.loc[r, "coder2"] == got[r] and g.loc[r, "status"] == "SS_gold" for r in got)
assert all(g.loc[r, "coder2"] == "Jared" for r in jdone)
assert (g.phase == "gold").sum() == 1762 + 94 and (g[g.jared_batch == "C"].phase == "on_hold").all()
# reproducible
out2 = os.path.join(root, "coder_review/_staging_gold2"); assert run(root, out2).returncode == 0
assert pd.read_csv(os.path.join(out2, "_admin/assignment_master_v3.csv")).equals(pd.read_csv(os.path.join(out, "_admin/assignment_master_v3.csv")))
for s in S:
    a = pd.read_excel(os.path.join(out, s, "gold_01_due_2026-12-14.xlsx")); b = pd.read_excel(os.path.join(out2, s, "gold_01_due_2026-12-14.xlsx"))
    assert list(a.row_id) == list(b.row_id)
print("main case OK", cnt.to_dict())

# ---- negative: output inside coder_materials ----
p = run(root, os.path.join(root, "coder_materials/x")); assert p.returncode != 0 and "coder_materials" in p.stderr
# ---- negative: Jared row with one target only ----
root2 = tempfile.mkdtemp(); build(root2, partial=True)
p = run(root2, os.path.join(root2, "coder_review/s")); assert p.returncode != 0 and "only one target" in p.stderr
shutil.rmtree(root); shutil.rmtree(root2)
print("ALL OK")
```

### `code/3_human_coding/22_lock_gold_split.py`
```python
###############################################################################
# 22_lock_gold_split.py -- lock the development / sealed split of the gold set (decided Dec 3, 2026).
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
# Usage: python3 22_lock_gold_split.py <podcast_analysis_root>
# Writes coder_review/_admin/gold_split_v1.csv and gold_split_v1.sha256 (never inside coder_materials).
# Test: tests/test_22_lock_gold_split.py
###############################################################################
import sys, os, hashlib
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
out.to_csv(OUT, index=False)
h = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
open(SHA, "w").write(f"{h}  gold_split_v1.csv\n")
print(f"[4] wrote {OUT}\n    sha256 {h}")
```

### `tests/test_22_lock_gold_split.py`
```python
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
```
