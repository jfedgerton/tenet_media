###############################################################################
# 23_build_round2_files.py -- coder files for coding round 2 (Dec 28, 2026). Seed 123. PI: Jared Edgerton, PSU.
# Builds into a STAGING folder only; release into coder_materials / coder_review/Jared is a separate, approved step
# (as 17 -> 18). Replaces the Dec 9 build (staging_topup_20261209), which was never released.
#
# Why round 2 exists
#   (a) The pro-Ukraine top-up (300 rows, _admin/ua_topup_v2.csv, step 21) needs two codes per row.
#   (b) Pam left the project on Dec 28, 2026 without coding her gold second-code file (gold_01, 518 rows,
#       all blank). Her Week-1 codes stay in use as first codes. Her gold rows are split among Josh, Emily
#       and Jared, and her top-up share goes to Jared. Coders from now on: Emily, Josh, Jared.
#
# Design
#   Top-up pairs. The two coders other than the row's student_new, with Jared standing in for Pam:
#     student_new Pam -> Emily + Josh; Emily -> Josh + Jared; Josh -> Emily + Jared.
#     (student_new still holds the row, blank, in an on-hold week file, so a student never codes it twice.)
#   Pam's gold rows. The second coder must differ from the row's first (Week-1) coder (master v3 coder1):
#     coder1 Emily -> Josh or Jared; coder1 Josh -> Emily or Jared. Josh and Emily each get round(518/3) = 173,
#     drawn at random (seed 123) from the rows they may take; Jared gets the rest. Hard-coded, no optimiser.
#   Files show the hints column (as gold_01 does), are shuffled (seed 123), and say nothing about dev/sealed.
#   Master v5 = master v3 with (a) top-up rows: coder1/coder2 = the pair, status SS_topup, phase topup;
#   (b) Pam's gold rows: coder2 = the new second coder (status and phase unchanged). No other row changes.
#
# Usage: python3 23_build_round2_files.py <podcast_analysis_root> <staging_dir> <due YYYY-MM-DD>
# Writes <staging_dir>/{Emily,Josh}/{gold_02,topup_ua_01}_due_<due>.xlsx,
#        <staging_dir>/Jared/jared_{gold_02,topup_ua_01}_due_<due>.xlsx,
#        <staging_dir>/_admin/assignment_master_v5.csv, <staging_dir>/_admin/build_log.txt.
# Refuses a staging_dir inside coder_materials or one that exists, and refuses if Pam's gold_01 has any code.
# Test: tests/test_23_build_round2_files.py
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
assert re.fullmatch(r"20\d\d-\d\d-\d\d", DUE) and pd.Timestamp(DUE) > pd.Timestamp("2026-12-28"), f"bad due date {DUE}"
SEED = 123
OLD = ["Emily", "Josh", "Pam"]                       # student_new values in master v3
NEW = ["Emily", "Josh", "Jared"]                     # coders in round 2
SUB = {"Pam": "Jared"}                               # Pam's place goes to Jared
LETTER = {"Emily": "A", "Josh": "B", "Jared": "J"}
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
for v in ["assignment_master_v4.csv", "assignment_master_v5.csv"]:
    assert not os.path.exists(os.path.join(ADMIN, v)), f"{v} already released"
rng = np.random.default_rng(SEED)
log = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)

# ---- 1. inputs ---------------------------------------------------------------------------
M = pd.read_csv(os.path.join(ADMIN, "assignment_master_v3.csv"), dtype=str, keep_default_na=False)
assert len(M) == 8000 and M.row_id.is_unique
MI = M.set_index("row_id")
T = pd.read_csv(os.path.join(ADMIN, "ua_topup_v2.csv"), dtype=str)
assert len(T) == 300 and T.row_id.is_unique and set(T.fold) == {"dev", "sealed"}
sub = MI.loc[T.row_id]
assert (sub.status == "SJ_new").all() and (sub.block == "main").all() and (sub.phase == "on_hold").all()
assert sub.student_new.isin(OLD).all() and (sub.coder1 == sub.student_new).all() and (sub.coder2 == "Jared").all()
supp = set(pd.read_csv(os.path.join(ADMIN, "supp_dev_josh_v1.csv"), dtype=str).row_id)
assert not set(T.row_id) & supp, "top-up row in the supp_dev tuning set"
PG_F = os.path.join(ROOT, "coder_materials/Pam/gold_01_due_2026-12-14.xlsx")
sh = pd.ExcelFile(PG_F).sheet_names
assert "main" in sh, f"Pam's gold file has no 'main' sheet: {sh}"
PG = pd.read_excel(PG_F, sheet_name="main")
assert PG.row_id.is_unique and len(PG) > 0
assert PG[["stance_russia", "stance_ukraine", "uncodable"]].isna().all().all(), \
    "Pam's gold file carries codes: stop and decide how to use them before reassigning"
pg = MI.loc[PG.row_id]
assert (pg.status == "SS_gold").all() and (pg.coder2 == "Pam").all() and pg.coder1.isin(["Emily", "Josh"]).all()
assert not set(PG.row_id) & set(T.row_id), "a row is both in Pam's gold file and in the top-up"
say(f"[1] top-up {len(T)} rows, student_new {sub.student_new.value_counts().to_dict()}; "
    f"Pam's gold {len(PG)} rows, first coder {pg.coder1.value_counts().to_dict()}")

# ---- 2. top-up pairs --------------------------------------------------------------------------
pair = {r: sorted(SUB.get(c, c) for c in OLD if c != s) for r, s in zip(sub.index, sub.student_new)}
assert all(len(p) == 2 and p[0] != p[1] for p in pair.values())
assert all(s not in p for (r, p), s in zip(pair.items(), sub.student_new))
tload = {c: sum(c in p for p in pair.values()) for c in NEW}
say(f"[2] top-up rows per pair {pd.Series([' + '.join(p) for p in pair.values()]).value_counts().sort_index().to_dict()}; "
    f"per coder {tload}")
assert sum(tload.values()) == 600

# ---- 3. Pam's gold rows: new second coder ------------------------------------------------------
N_EACH = round(len(PG) / 3)
fromE = sorted(pg.index[pg.coder1 == "Emily"])         # may go to Josh or Jared
fromJ = sorted(pg.index[pg.coder1 == "Josh"])          # may go to Emily or Jared
assert len(fromE) >= N_EACH and len(fromJ) >= N_EACH, (len(fromE), len(fromJ), N_EACH)
toJosh = set(rng.choice(fromE, size=N_EACH, replace=False))
toEmily = set(rng.choice(fromJ, size=N_EACH, replace=False))
newc = {r: ("Josh" if r in toJosh else "Jared") for r in fromE}
newc.update({r: ("Emily" if r in toEmily else "Jared") for r in fromJ})
assert set(newc) == set(PG.row_id) and all(newc[r] != MI.at[r, "coder1"] for r in newc)
gload = {c: sum(v == c for v in newc.values()) for c in NEW}
say(f"[3] Pam's gold rows reassigned {gload} (from Emily-first: Josh {len(toJosh)}, Jared {len(fromE) - len(toJosh)}; "
    f"from Josh-first: Emily {len(toEmily)}, Jared {len(fromJ) - len(toEmily)})")
assert sum(gload.values()) == len(PG)

# ---- 4. text: top-up from the on-hold week files; Pam's gold from her gold_01 file -------------
TEXT = sorted(f for s in OLD for w in ["02", "03", "04"]
              for f in glob.glob(os.path.join(ROOT, f"coder_materials/{s}/_on_hold/week_{w}_due_*.xlsx")))
assert len(TEXT) == 9, TEXT
W = pd.concat([pd.read_excel(f, sheet_name="main") for f in TEXT])
W = W[W.row_id.isin(set(T.row_id))]
assert (W.groupby("row_id").sentence.nunique() <= 1).all(), "student files disagree on text"
W = W.drop_duplicates("row_id").set_index("row_id")
assert set(W.index) == set(T.row_id), "top-up row without text"
assert W[CODE[:2]].isna().all().all(), "a top-up row already carries a code in its on-hold file"
G = PG.set_index("row_id")

# ---- 5. master v5 -------------------------------------------------------------------------------
V5 = M.copy()
isT = V5.row_id.isin(set(T.row_id))
V5.loc[isT, "coder1"] = V5.loc[isT, "row_id"].map(lambda r: pair[r][0])
V5.loc[isT, "coder2"] = V5.loc[isT, "row_id"].map(lambda r: pair[r][1])
V5.loc[isT, "status"] = "SS_topup"
V5.loc[isT, "phase"] = "topup"
isG = V5.row_id.isin(set(newc))
V5.loc[isG, "coder2"] = V5.loc[isG, "row_id"].map(newc)
assert (V5.coder1 != V5.coder2).all() and (V5.phase == "topup").sum() == 300
assert not ((V5.coder1 == "Pam") & V5.phase.isin(["topup"])).any() and not (V5.loc[isG | isT, ["coder1", "coder2"]] == "Pam").any().any()
assert (V5.loc[~(isT | isG)] == M.loc[~(isT | isG)]).all().all(), "master v5 changed a row outside round 2"
say("[5] master v5:", V5.groupby(["phase", "status"]).size().to_dict())

# ---- 6. files ----------------------------------------------------------------------------------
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

def info(c, kind, n):
    what = "Extra gold coding (mostly Ukraine sentences)" if kind == "topup_ua_01" else "Gold second coding (part 2)"
    return [f"{c} - {what}. DUE {DUE}.", None,
            f"{n} sentences: stance_russia + stance_ukraine per row. Codebook v2.6.",
            "Code in order, top to bottom. Fill only the yellow columns; save this file in place (keep the filename).",
            "The hints column points to a codebook rule; it never tells you the code. See coding_hints_reference.",
            "Do not compare answers with other coders. Use notes for judgment calls and devices."]

files = []
for c in NEW:
    pre = "jared_" if c == "Jared" else ""
    for kind, ids, src in [("gold_02", sorted(r for r, v in newc.items() if v == c), G),
                           ("topup_ua_01", sorted(r for r, p in pair.items() if c in p), W)]:
        ids = [ids[i] for i in rng.permutation(len(ids))]
        d = src.loc[ids].reset_index()
        d["hints"] = [" | ".join(hints(p, t, nx)) for p, t, nx in zip(d.prev_sentence, d.sentence, d.next_sentence)]
        path = os.path.join(OUT, c, f"{pre}{kind}_due_{DUE}.xlsx")
        write(d, path, LETTER[c], info(c, kind, len(ids)))
        files.append((c, kind, path, ids, src))
os.makedirs(os.path.join(OUT, "_admin"))
with open(os.path.join(OUT, "_admin", "assignment_master_v5.csv"), "x", newline="") as fh: V5.to_csv(fh, index=False)

# ---- 7. re-read and verify ---------------------------------------------------------------------
seenT, seenG = {}, {}
for c, kind, p, ids, src in files:
    x = pd.read_excel(p, sheet_name="main")
    assert list(x.row_id) == ids and x[CODE].isna().all().all()
    assert (x.sentence.astype(str).values == src.loc[ids, "sentence"].astype(str).values).all()
    assert not set(x.columns) & {"fold", "coder1", "coder2", "p_drawn", "student_new"}, "design leak"
    for r in ids: (seenT if kind == "topup_ua_01" else seenG).setdefault(r, []).append(c)
    say(f"[7] {os.path.relpath(p, OUT)}  {len(ids)} rows")
assert set(seenT) == set(T.row_id) and all(sorted(v) == pair[r] for r, v in seenT.items())
assert set(seenG) == set(newc) and all(v == [newc[r]] for r, v in seenG.items())
tot = {c: gload[c] + tload[c] for c in NEW}
say(f"[7] verified. Rows per coder (gold_02 + top-up): {tot}")
open(os.path.join(OUT, "_admin", "build_log.txt"), "x").write("\n".join(log) + "\n")
