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
