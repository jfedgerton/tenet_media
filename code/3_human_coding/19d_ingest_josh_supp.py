###############################################################################
# 19d_ingest_josh_supp.py -- turn Josh's on-hold coding into a supplementary development set and build
# Jared's blind double-coding file (decided Dec 3, 2026). PI: Jared Edgerton, PSU. Seed 123.
#
# Inputs (all in coder_materials/Josh/_on_hold/, moved there by step 19b):
#   week_02_OFFLINE.xlsx.xlsx   Josh's offline coding of his released week_02 (filename as uploaded)
#   week_02/03/04_due_*.xlsx    the released files holding his 94 rows carried from the OLD partial
# Rules
#   - The offline file must hold exactly the released week_02 rows with identical sentences.
#   - A row counts as coded if either target or uncodable is filled. Josh's coded rows = union of the
#     offline file and the carried rows. If a row is coded in both, the OFFLINE code wins (it is newer);
#     every such case is logged with whether the codes differed.
#   - These rows are all assignment-master on-hold rows with Josh as coder1 and Jared as coder2. They are
#     outside the gold set and the locked split, and become the SUPPLEMENTARY DEVELOPMENT set (never
#     sealed, never DSL). Refuses if any of them is in gold_split_v1.csv.
#   - Jared's file shows sentence + context only (no Josh codes, no hints, matching how he coded TG_A),
#     shuffled with seed 123 so a partly finished file is a random subset.
# Writes (exclusively; refuses if any output exists):
#   coder_review/_admin/supp_dev_josh_v1.csv          row_id, block, grp, coder1, coder2, set, source,
#                                                       position, overlap_carried, codes_differed
#   coder_review/_admin/josh_supp_codes_v1.csv         Josh's effective codes (admin only; never shown to Jared)
#   coder_review/_admin/josh_supp_inputs_v1.sha256     checksums of every input file
#   coder_review/Jared/jared_SUPP_josh_double_code.xlsx Jared's blind file
# Usage: python3 19d_ingest_josh_supp.py <podcast_analysis_root>
# Test: tests/test_19d_ingest_josh_supp.py
###############################################################################
import sys, os, hashlib
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import numpy as np, pandas as pd, openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = sys.argv[1]
SEED = 123
H = os.path.join(ROOT, "coder_materials", "Josh", "_on_hold")
OFF = os.path.join(H, "week_02_OFFLINE.xlsx.xlsx")
CARRY = [os.path.join(H, f) for f in ["week_02_due_2026-12-04.xlsx", "week_03_due_2026-12-11.xlsx", "week_04_due_2026-12-18.xlsx"]]
MASTER = os.path.join(ROOT, "coder_review", "_admin", "assignment_master_v3.csv")
SPLIT = os.path.join(ROOT, "coder_review", "_admin", "gold_split_v1.csv")
A = os.path.join(ROOT, "coder_review", "_admin")
O_MAN, O_COD, O_SHA = f"{A}/supp_dev_josh_v1.csv", f"{A}/josh_supp_codes_v1.csv", f"{A}/josh_supp_inputs_v1.sha256"
O_JAR = os.path.join(ROOT, "coder_review", "Jared", "jared_SUPP_josh_double_code.xlsx")
CODE = ["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]
COLS = ["row_id", "stratum", "show", "date", "prev_sentence", "sentence", "next_sentence",
        "stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes",
        "kw_russia", "kw_ukraine", "filename", "sentence_id", "uid"]
for p in [O_MAN, O_COD, O_SHA, O_JAR]: assert not os.path.exists(p), f"output exists, refusing: {p}"
rng = np.random.default_rng(SEED)
def coded(d): return d[["stance_russia", "stance_ukraine", "uncodable"]].notna().any(axis=1)

# ---- 1. read + validate the offline file against the released week_02 ------------------------
off = pd.read_excel(OFF, sheet_name="main")
rel = pd.read_excel(CARRY[0], sheet_name="main")
assert off.row_id.is_unique and list(off.row_id) == list(rel.row_id), "offline file rows/order differ from released week_02"
assert (off.sentence.astype(str).values == rel.sentence.astype(str).values).all(), "offline sentences differ from released week_02"
off["position"] = range(len(off))
oc = off[coded(off)].copy()
print(f"[1] offline: {len(off)} rows, {len(oc)} coded; positions {oc.position.min()}-{oc.position.max()}; "
      f"skipped inside that range: {sorted(set(range(oc.position.min(), oc.position.max() + 1)) - set(oc.position))}")

# ---- 2. carried rows ------------------------------------------------------------------------
car = pd.concat([pd.read_excel(f, sheet_name="main").assign(source=os.path.basename(f)) for f in CARRY])
assert car.row_id.is_unique, "a row appears in two released week files"
cc = car[coded(car)].copy()
print(f"[2] carried coded rows: {len(cc)}")

# ---- 3. union + overlap rule (offline wins) ------------------------------------------------------
ov = oc.merge(cc[["row_id"] + CODE], on="row_id", suffixes=("", "_car"))
same = lambda a, b: (a.fillna("").astype(str) == b.fillna("").astype(str))
ov["differ"] = ~(same(ov.stance_russia, ov.stance_russia_car) & same(ov.stance_ukraine, ov.stance_ukraine_car)
                 & same(ov.uncodable, ov.uncodable_car))
eff = pd.concat([oc.assign(source=os.path.basename(OFF)), cc[~cc.row_id.isin(oc.row_id)].assign(position=np.nan)])
assert eff.row_id.is_unique
print(f"[3] coded in both: {len(ov)} (codes differed in {int(ov.differ.sum())}; offline kept); unique rows: {len(eff)}")

# ---- 4. check against the assignment master and the locked split ----------------------------------
M = pd.read_csv(MASTER, keep_default_na=False).set_index("row_id")
assert set(eff.row_id) <= set(M.index), "row not in master v3"
m = M.loc[eff.row_id]
assert (m.coder1 == "Josh").all() and (m.coder2 == "Jared").all() and (m.phase == "on_hold").all(), \
    m[(m.coder1 != "Josh") | (m.coder2 != "Jared") | (m.phase != "on_hold")].head()
S = pd.read_csv(SPLIT)
assert not eff.row_id.isin(S.row_id).any(), "a supplementary row is in the locked gold split"

# ---- 5. write manifest, codes, checksums --------------------------------------------------------
man = pd.DataFrame({"row_id": eff.row_id.values, "block": m.block.values, "grp": m.grp.values, "coder1": "Josh",
                    "coder2": "Jared", "set": "supp_dev", "source": eff.source.values, "position": eff.position.values,
                    "overlap_carried": eff.row_id.isin(ov.row_id).values,
                    "codes_differed": eff.row_id.isin(ov.row_id[ov.differ]).values}).sort_values("row_id")
os.makedirs(A, exist_ok=True)
with open(O_MAN, "x") as fh: man.to_csv(fh, index=False)
with open(O_COD, "x") as fh: eff[["row_id"] + CODE + ["source"]].sort_values("row_id").to_csv(fh, index=False)
with open(O_SHA, "x") as fh:
    for f in [OFF] + CARRY + [MASTER, SPLIT]:
        fh.write(f"{hashlib.sha256(open(f, 'rb').read()).hexdigest()}  {os.path.relpath(f, ROOT)}\n")
print(f"[5] wrote {os.path.relpath(O_MAN, ROOT)} ({len(man)} rows; by grp {man.grp.value_counts().to_dict()})")

# ---- 6. Jared's blind file (shuffled, no Josh codes, no hints) -----------------------------------
src = pd.concat([off, car]).drop_duplicates("row_id").set_index("row_id")
ids = sorted(eff.row_id); ids = [ids[i] for i in rng.permutation(len(ids))]
d = src.loc[ids].reset_index()[COLS].copy()
for c in CODE: d[c] = None
d.insert(0, "coder", "J")
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "main"
ws.append(list(d.columns))
for t in d.itertuples(index=False):
    ws.append([None if (isinstance(v, float) and np.isnan(v)) else v for v in t])
n = len(d) + 1; cols = list(d.columns)
hdr = PatternFill("solid", fgColor="404040"); yel = PatternFill("solid", fgColor="FFF2CC")
for c in ws[1]: c.fill = hdr; c.font = Font(bold=True, color="FFFFFF")
first, last, sent = cols.index(CODE[0]), cols.index(CODE[-1]), cols.index("sentence")
for row in ws.iter_rows(min_row=2, max_row=n):
    for c in row[first:last + 1]: c.fill = yel
    row[sent].font = Font(bold=True); row[sent].alignment = Alignment(wrap_text=True)
for i, col in enumerate(cols):
    ws.column_dimensions[openpyxl.utils.get_column_letter(i + 1)].width = \
        {"prev_sentence": 40, "sentence": 48, "next_sentence": 40, "notes": 26, "show": 16}.get(col, 11)
ws.freeze_panes = "F2"
L = {c: openpyxl.utils.get_column_letter(cols.index(c) + 1) for c in cols}
for rg, f in [(f"{L['stance_russia']}2:{L['stance_ukraine']}{n}", '"positive,neutral,negative,unmentioned"'),
              (f"{L['historical']}2:{L['historical']}{n}", '"0,1"'), (f"{L['uncodable']}2:{L['uncodable']}{n}", '"1"'),
              (f"{L['confidence']}2:{L['confidence']}{n}", '"high,med,low"')]:
    dv = DataValidation(type="list", formula1=f, allow_blank=True); dv.add(rg); ws.add_data_validation(dv)
wi = wb.create_sheet("info")
for line in [f"Jared - supplementary double coding of Josh's on-hold rows ({len(d)} sentences). Codebook v2.6.",
             "Code top to bottom; the order is random, so a partly finished file is a random subset.",
             "Blind: Josh's codes are not shown. These rows are development data, outside the gold split."]: wi.append([line])
os.makedirs(os.path.dirname(O_JAR), exist_ok=True)
with open(O_JAR, "xb") as fh: wb.save(fh)

# ---- 7. verify --------------------------------------------------------------------------------
x = pd.read_excel(O_JAR, sheet_name="main")
assert list(x.row_id) == ids and x[CODE].isna().all().all() and "hints" not in x.columns
assert (x.sentence.astype(str).values == src.loc[ids, "sentence"].astype(str).values).all()
print(f"[7] wrote {os.path.relpath(O_JAR, ROOT)}: {len(x)} rows, blind, shuffled (seed {SEED})")
