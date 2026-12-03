###############################################################################
# 19b_release_gold.py -- release the Dec 3 gold files to the students (ran once on Dec 3, 2026;
# log: coder_review/_admin/release_log_gold_dec.txt). Hardened after GPT audit E (Dec 3).
# 1. Moves each student's week_02-05 files to coder_materials/<student>/_on_hold/ (codes already in
#    them, e.g. Josh's 94 carried rows, are kept as is and logged).
# 2. Copies <staging>/<student>/gold_01_due_2026-12-14.xlsx into coder_materials/<student>/.
# 3. Copies the hints reference list (md/docx/pdf) into coder_materials/.
# 4. Copies assignment_master_v3.csv into coder_review/_admin/ (v2 is kept).
# Safety: validates every input first; writes the full plan to the log (created exclusively) before
# acting; every destination is created exclusively (never overwritten, even if it appears after the
# check); md5 checked after each action and appended to the log at once; --resume re-verifies actions
# already logged as done and continues from there.
# Usage: python3 19b_release_gold.py <root> <staging_dir> [--go] [--resume]   (dry run without --go)
# Test: tests/test_19b_release_gold.py
###############################################################################
import sys, os, shutil, glob, hashlib, datetime
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import pandas as pd
R, ST = sys.argv[1], sys.argv[2]
GO, RESUME = "--go" in sys.argv, "--resume" in sys.argv
CM = f"{R}/coder_materials"
LOG = f"{R}/coder_review/_admin/release_log_gold_dec.txt"
STUDENTS = ["Emily", "Josh", "Pam"]
GOLD = "gold_01_due_2026-12-14.xlsx"
HOLD = ["week_02_due_2026-12-04.xlsx", "week_03_due_2026-12-11.xlsx", "week_04_due_2026-12-18.xlsx", "week_05_due_2027-01-08.xlsx"]
REF = ["coding_hints_reference.md", "coding_hints_reference.docx", "coding_hints_reference.pdf"]
CODE = ["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]
def md5(p): return hashlib.md5(open(p, "rb").read()).hexdigest()
def rel(p): return os.path.relpath(p, R)

def n_coded(path):                                          # rows with ANY code (either target or uncodable)
    d = pd.read_excel(path, sheet_name=0)
    cols = [c for c in ["stance_russia", "stance_ukraine", "stance", "uncodable"] if c in d]
    return int(d[cols].notna().any(axis=1).sum())

# ---- plan (same order as the Dec 3 run) ------------------------------------------
plan = []                                                   # (op, src, dst, n)
for s in STUDENTS:
    for f in HOLD: plan.append(("MOVE", f"{CM}/{s}/{f}", f"{CM}/{s}/_on_hold/{f}"))
    plan.append(("COPY", f"{ST}/{s}/{GOLD}", f"{CM}/{s}/{GOLD}"))
for f in REF: plan.append(("COPY", f"{ST}/{f}", f"{CM}/{f}"))
plan.append(("COPY", f"{ST}/_admin/assignment_master_v3.csv", f"{R}/coder_review/_admin/assignment_master_v3.csv"))

done = {}                                                   # dst -> md5 logged as done
if os.path.exists(LOG):
    assert RESUME, f"{rel(LOG)} exists: the release already ran (or failed midway). Use --resume to verify/continue."
    for line in open(LOG):
        p = line.split()
        if len(p) >= 6 and p[0] in ("MOVE", "COPY") and p[4] == "md5": done[os.path.join(R, p[3])] = p[5]

# ---- validate ---------------------------------------------------------------------
V3 = pd.read_csv(f"{ST}/_admin/assignment_master_v3.csv", keep_default_na=False)
assert V3.row_id.is_unique and (V3.row_id != "").all(), "master v3 row ids not unique / blank"
rows = []
for op, a, b in plan:
    if b in done:                                           # already done: verify, do not redo
        assert os.path.exists(b) and md5(b) == done[b], f"logged as done but changed or missing: {rel(b)}"
        if op == "MOVE": assert not os.path.exists(a), f"moved file reappeared at source: {rel(a)}"
        rows.append((op, a, b, "done")); continue
    assert os.path.exists(a), f"missing {rel(a)}"
    assert not os.path.exists(b), f"destination exists: {rel(b)}"
    n = None
    if op == "MOVE": n = n_coded(a)
    if b.endswith(GOLD):
        s = b.split("/")[-2]
        x = pd.read_excel(a, sheet_name="main")
        assert x.row_id.notna().all() and x.row_id.is_unique, f"{s}: blank or duplicate row ids in gold file"
        want = V3.row_id[(V3.status == "SS_gold") & (V3.coder2 == s)]
        assert len(x) == len(want) and set(x.row_id) == set(want), f"{s}: gold file != master v3 ({len(x)} vs {len(want)})"
        assert x[CODE].isna().all().all(), f"{s}: code cells not blank"
        n = len(x)
    rows.append((op, a, b, n))
for op, a, b, n in rows:
    print(f"{op} {rel(a)} -> {rel(b)}" + ("" if n is None else f"  ({n} {'done, verified' if n == 'done' else ('coded rows kept' if op == 'MOVE' else 'rows')})"))
if not GO:
    print("\nDRY RUN: nothing changed. Re-run with --go to release."); sys.exit(0)

# ---- act --------------------------------------------------------------------------
def copy_exclusive(a, b):
    with open(a, "rb") as fi, open(b, "xb") as fo: shutil.copyfileobj(fi, fo)   # "x": fails if b appeared
    shutil.copystat(a, b)

os.makedirs(os.path.dirname(LOG), exist_ok=True)
lg = open(LOG, "a" if RESUME else "x")                     # "x": never overwrite an existing log
stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
lg.write(f"{'resume' if RESUME else 'release'} run {stamp}\n")
for op, a, b, n in rows: lg.write(f"PLAN {op} {rel(a)} -> {rel(b)}\n")
lg.flush(); os.fsync(lg.fileno())
for op, a, b, n in rows:
    if n == "done": continue
    h = md5(a); os.makedirs(os.path.dirname(b), exist_ok=True)
    if op == "MOVE":
        os.link(a, b)                                       # fails if b exists; same filesystem
        assert md5(b) == h, f"checksum mismatch {rel(b)}"
        os.unlink(a)
    else:
        copy_exclusive(a, b)
        assert md5(b) == h, f"checksum mismatch {rel(b)}"
    lg.write(f"{op} {rel(a)} -> {rel(b)} md5 {h}" + (f" n={n}" if n is not None else "") + "\n")
    lg.flush(); os.fsync(lg.fileno())
for s in STUDENTS:
    left = sorted(os.path.basename(p) for p in glob.glob(f"{CM}/{s}/*.xlsx"))
    assert GOLD in left and not set(HOLD) & set(left), (s, left)
lg.write("ALL ACTIONS OK\n"); lg.close()
print(f"\nrelease complete; log {rel(LOG)}")
