###############################################################################
# 24_build_adjudication.py -- collect every coder's raw codes, auto-accept agreements,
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
#     extra student-student pairs (supplementary_pairs.csv) for step 25 only, never final labels.
#   - Jon Green's blind sample is drawn once, only when nothing in scope is pending or incomplete, and is
#     never redrawn (design updated Dec 9; see section 8).
# Updated Dec 3, 2026 for the gold design (steps 17-20)
#   - Uses assignment_master_v3.csv when it exists (else v2). Students' week_02-05 files are read from
#     coder_materials/<s>/ or coder_materials/<s>/_on_hold/ (step 18 moved them). New sources: each student's
#     gold_01 file, Josh's week_02_OFFLINE file, Jared's SUPP file (step 20). Missing optional files are logged.
#   - Same coder + row in several files is allowed only for Week-1 / week_02_OFFLINE / week_02 (in that
#     priority: the first filled code wins; offline beats week_02, matching step 20).
#   - Every unit gets a set: gold (phase gold in v3), supp_dev (step 20 manifest), on_hold, or design (v2).
#     Gold units also get their fold (dev / sealed) from gold_split_v1.csv. The sheet lists dev rows first,
#     then supp_dev, then sealed, so the PI can adjudicate dev rows first.
#   - Jon's sample is drawn from ALL gold sentences with final labels (agreed or adjudicated), not only from
#     disagreements, so his blind agreement estimates the reliability of the gold labels. His file is BLIND:
#     sentence and context only; codes and decisions go to _admin/jon_audit_key.csv.
# Updated Dec 9, 2026 (decided Dec 4): Jon's sample = 200 main gold sentences, 150 that name Russia or Ukraine
#   by the keyword rule and 50 that name neither; inclusion probabilities in the key; no hints column.
# Updated Dec 11-12, 2026 (code reviews): Jon's file carries an opaque jon_id (jon_001-jon_200, in shuffled order),
#   never the row_id; the jon_id -> row_id map is only in _admin/jon_audit_key.csv. The draw also writes
#   _admin/jon_audit_drawn.sha256 (sha256 of the key and of Jon's file at draw time). If any of the three files exists,
#   all three must exist and the key must match its hash in the marker (Jon's file is not checked: he may code in it in
#   place); 24 never redraws. Before writing either file, 24 checks every Jon row shows the show, date and sentence of
#   its key row; before writing the marker, it re-reads both files and checks the same again.
#
# Updated Dec 9, 2026 for the pro-Ukraine top-up (21 v2, 23): uses assignment_master_v4.csv when it exists; each
#   student's coder_materials/<s>/topup_ua_01_due_*.xlsx is read (required with v4); top-up units get set "topup" and
#   their fold from ua_topup_v2.csv. They are adjudicated with the gold rows but are kept out of Jon's sample and
#   out of the headline ICR scope (step 25 reports them separately).
#
# Updated Dec 29, 2026 for round 2 (step 23 v2; Pam left the project Dec 28): uses assignment_master_v5.csv when it
#   exists (v5 > v4 > v3 > v2). v5 reassigns Pam's 518 blank gold_01 rows (Emily 173, Josh 173, Jared 172) and gives the
#   300 top-up rows to pairs from Emily, Josh and Jared. New required files with v5: coder_materials/{Emily,Josh}/
#   gold_02_due_*.xlsx and topup_ua_01_due_*.xlsx, coder_review/Jared/jared_gold_02_due_*.xlsx and
#   jared_topup_ua_01_due_*.xlsx. Pam has no top-up file with v5 (24 stops if one appears). Pam's blank gold_01 rows are
#   ignored by the unassigned-blank rule above; her finished codes (Week-1, first-coder gold rows) are kept.
#   - A student's gold_01_due_2026-12-14_submission.xlsx (Emily saved hers under a new name Dec 22) replaces the original
#     gold_01 file, which must then be entirely blank and hold the same rows in the same order.
#   - A round-2 file (gold_02 / topup_ua_01) may share rows with a coder's older files only if the older copies are blank
#     (Jared's TG_A and old batch files hold blank copies of his round-2 rows). A filled older copy stops 24.
#   - Old partial files (2b): a code for a row in that student's round-2 file is skipped (counted in the log). Those
#     rows were not carried over, so they are not checked against the new code.
#
# Usage: python3 24_build_adjudication.py <podcast_analysis_root>
# Reads  coder_materials/<student>/... , coder_review/Jared/... , coder_review/_admin/assignment_master_v3.csv (or v2),
#        coder_review/_admin/gold_split_v1.csv and supp_dev_josh_v1.csv (if present)
# Writes coder_review/adjudication/{adjudication_sheet.xlsx, adjudicated_final.csv, codes_raw_long.csv, supplementary_pairs.csv,
#        problems.csv, jon_audit_sample.xlsx (when complete), build_log.txt}
#        coder_review/_admin/adjudication_key.csv, coder_review/_admin/jon_audit_key.csv (with Jon's sample),
#        coder_review/_admin/jon_audit_drawn.sha256 (draw marker, written once with Jon's sample)
# Never writes inside coder_materials.
# Test: tests/test_24_25_adjudication_icr.py
###############################################################################
import sys, os, glob, hashlib, re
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
MASTER_V4 = os.path.join(CR, "_admin", "assignment_master_v4.csv")      # v3 + pro-Ukraine top-up pairs (never released)
MASTER_V5 = os.path.join(CR, "_admin", "assignment_master_v5.csv")      # v3 + top-up pairs + Pam's gold reassigned (23, Dec 28)
MASTER = (MASTER_V5 if os.path.exists(MASTER_V5) else MASTER_V4 if os.path.exists(MASTER_V4)
          else MASTER_V3 if os.path.exists(MASTER_V3) else os.path.join(CR, "_admin", "assignment_master_v2.csv"))
V3 = MASTER in (MASTER_V3, MASTER_V4, MASTER_V5)
V5 = MASTER == MASTER_V5
V4 = MASTER in (MASTER_V4, MASTER_V5)          # top-up rows in the master
TOPUP = os.path.join(CR, "_admin", "ua_topup_v2.csv")
SPLIT = os.path.join(CR, "_admin", "gold_split_v1.csv")
SUPP = os.path.join(CR, "_admin", "supp_dev_josh_v1.csv")
KEY = os.path.join(CR, "_admin", "adjudication_key.csv")
JON_KEY = os.path.join(CR, "_admin", "jon_audit_key.csv")
SHEET = os.path.join(OUT, "adjudication_sheet.xlsx")
JON = os.path.join(OUT, "jon_audit_sample.xlsx")
JON_MARK = os.path.join(CR, "_admin", "jon_audit_drawn.sha256")         # written once with the draw; never redraw
CODES = ["positive", "neutral", "negative", "unmentioned", "uncodable"]
STANCES = CODES[:4]

# Every coded file, in priority order per coder (Week-1 first). (coder, path, sheet, required)
# A student's week_02-05 file is read from coder_materials/<s>/ or, after step 18, from <s>/_on_hold/.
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
                (s, week(s, "week_05_due_2027-01-08.xlsx"), "placebo", True)]
    # Dec 29: a student's renamed submission of gold_01 replaces the original, which must be entirely blank
    g1 = f"coder_materials/{s}/gold_01_due_2026-12-14.xlsx"
    g1s = f"coder_materials/{s}/gold_01_due_2026-12-14_submission.xlsx"
    if os.path.exists(os.path.join(ROOT, g1s)):
        assert os.path.exists(os.path.join(ROOT, g1)), f"{g1s} exists but the original {g1} does not"
        o, n = pd.read_excel(os.path.join(ROOT, g1), sheet_name="main"), pd.read_excel(os.path.join(ROOT, g1s), sheet_name="main")
        assert list(o.row_id) == list(n.row_id), f"{g1s} does not hold the rows of {g1} in the same order"
        assert o[["stance_russia", "stance_ukraine"]].isna().all().all() and not o.uncodable.map(lambda v: str(v).strip() in ("1", "1.0", "True", "true")).any(), \
            f"both {g1} and {g1s} are coded: say which one counts"
        g1 = g1s
    SOURCES.append((s, g1, "main", V3))
    tu = sorted(glob.glob(os.path.join(ROOT, f"coder_materials/{s}/topup_ua_01_due_*.xlsx")))
    assert len(tu) <= 1, f"several top-up files for {s}: {tu}"
    if V5 and s == "Pam": assert not tu, f"master v5 in use but Pam has a top-up file: {tu}"
    elif V4: assert tu, f"master {os.path.basename(MASTER)} in use but {s} has no topup_ua_01 file"
    if tu: SOURCES.append((s, os.path.relpath(tu[0], ROOT), "main", V4))
    if s != "Pam":
        g2 = sorted(glob.glob(os.path.join(ROOT, f"coder_materials/{s}/gold_02_due_*.xlsx")))
        assert len(g2) <= 1, f"several gold_02 files for {s}: {g2}"
        if V5: assert g2, f"master v5 in use but {s} has no gold_02 file"
        if g2: SOURCES.append((s, os.path.relpath(g2[0], ROOT), "main", V5))
SOURCES += [("Jared", "coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx", "main", True),
            ("Jared", "coder_review/Jared/jared_SUPP_josh_double_code.xlsx", "main", False),   # before the old batches
            ("Jared", "coder_review/Jared/jared_TG_B_union_new.xlsx", "main", False),
            ("Jared", "coder_review/Jared/jared_WB_C1_main.xlsx", "main", False),
            ("Jared", "coder_review/Jared/jared_WB_C2_main.xlsx", "main", False),
            ("Jared", "coder_review/Jared/jared_WB_D_placebo.xlsx", "placebo", False)]
for pat in ["jared_gold_02_due_*.xlsx", "jared_topup_ua_01_due_*.xlsx"]:       # round 2 (v5), after Jared's older files
    f = sorted(glob.glob(os.path.join(ROOT, "coder_review/Jared", pat)))
    assert len(f) <= 1, f"several {pat} files for Jared: {f}"
    if V5: assert f, f"master v5 in use but Jared has no {pat} file"
    if f: SOURCES.append(("Jared", os.path.relpath(f[0], ROOT), "main", V5))
def kind(rel):
    b = os.path.basename(rel)
    if re.match(r"(jared_)?(gold_02|topup_ua_01)_due_", b): return "r2"      # round-2 files (v5)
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
def multi_ok(fs):
    k = [kind(f) for f in fs]
    if k in (["w1", "w2"], ["off", "w2"], ["w1", "off", "w2"], ["jsupp", "jold"]): return True
    return k[-1] == "r2" and "r2" not in k[:-1]          # Dec 29: one round-2 file, after older (blank) copies
bad = multi[~multi.apply(multi_ok)]
assert bad.empty, f"unexpected duplicate rows across files, e.g. {bad.head(3).to_dict()}"
# a round-2 row may also sit in the coder's older files, but only blank there (else it is ambiguous which code counts)
r2_keys = {(c, r) for (c, r), fs in multi.items() if kind(fs[-1]) == "r2"}
in_r2 = pd.Series([(c, r) in r2_keys for c, r in zip(R.coder, R.row_id)], index=R.index, dtype=bool)
old_r2 = R[in_r2 & ~R.file.map(kind).eq("r2") & R.code.notna()]
assert old_r2.empty, f"a round-2 row is coded in an older file too: {old_r2[['coder', 'file', 'row_id']].drop_duplicates().head(5).to_dict('records')}"
say(f"    {len(r2_keys)} round-2 coder-rows also sit (blank) in older files")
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
# Rows now assigned to another student + Jared become EXTRA student-student pairs for step 25 only.
extra, n_skip_carried, n_out, n_skip_r2 = [], 0, 0, 0
r2_rows = {s: set(R.row_id[(R.coder == s) & R.file.map(kind).eq("r2")]) for s in ["Emily", "Josh", "Pam"]}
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
            if r in r2_rows[s]:                         # Dec 29: row is in this student's round-2 file; not carried over
                n_skip_r2 += 1; continue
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
say(f"[2b] extra codes from old partial files: {len(X)} (skipped {n_skip_carried} carried, {n_skip_r2} in a round-2 file, "
    f"{n_out} rows outside the sample); "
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
             "Fill final_code and rule (dropdowns) and notes if useful. Save in place; re-running 24 keeps your entries.",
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
# Code review Dec 11 (item 9): a third marker in _admin records the draw, so deleting both files cannot
# trigger a silent redraw. (Item 8): Jon's file carries an opaque jon_id; the row_id prefix (rc_/nr_/hn_)
# encodes the sampling stratum, so the jon_id -> row_id map lives only in the key. Downstream comparisons
# should use the current adjudicated_final.csv, not the key's final codes (frozen at draw time).
if os.path.exists(JON) or os.path.exists(JON_KEY) or os.path.exists(JON_MARK):
    assert os.path.exists(JON) and os.path.exists(JON_KEY) and os.path.exists(JON_MARK), \
        "Jon sample, its key or its draw marker is missing: never redraw; restore it"
    # Code review Dec 12 (F4): the key must still be the one drawn (sha256 in the marker). Jon's workbook is not
    # checked, because Jon may code in it in place.
    mark = {}
    for line in open(JON_MARK).read().splitlines():
        # Review round 2 (R1-N2): each line is "<64 hex chars>  <file name>" (as 24 writes it)
        assert re.fullmatch(r"[0-9a-fA-F]{64}  \S+", line), \
            f"jon_audit_drawn.sha256 has a malformed line {line!r} (expected 64 hex chars, two spaces, file name): never redraw; restore the marker"
        h, name = line.split("  ")
        mark[name] = h
    assert mark.get(os.path.basename(JON_KEY)) == hashlib.sha256(open(JON_KEY, "rb").read()).hexdigest(), \
        "jon_audit_key.csv differs from the sha256 recorded in jon_audit_drawn.sha256 at the draw: never redraw; restore the key"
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
    S = S.sample(frac=1, random_state=SEED).reset_index(drop=True)   # strata not visible from row order
    S["jon_id"] = [f"jon_{i + 1:03d}" for i in range(len(S))]
    keyc = pd.DataFrame({"jon_id": S.jon_id, "row_id": S.row_id, "kw_stratum": S.kw_stratum, "p_incl": S.p_incl,
                         "final_russia": [W.at[r, "russia"] for r in S.row_id], "final_ukraine": [W.at[r, "ukraine"] for r in S.row_id],
                         "status_russia": [St.at[r, "russia"] for r in S.row_id], "status_ukraine": [St.at[r, "ukraine"] for r in S.row_id],
                         "set": [MI.at[r, "phase"] if V3 else "design" for r in S.row_id], "fold": [fold_of.get(r, "") for r in S.row_id]})
    J = pd.DataFrame({"jon_id": S.jon_id})
    for k2 in ["show", "date", "prev_sentence", "sentence", "next_sentence"]:
        J[k2] = [ctx[r][k2] for r in S.row_id]
    for k2 in ["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]:
        J[k2] = None                                           # BLIND: no codes, decisions or hints
    assert J.jon_id.is_unique and len(J) == sum(take.values()) and list(J.jon_id) == list(keyc.jon_id)
    assert keyc.row_id.is_unique and set(keyc.row_id) == set(pick)
    assert not set(J.columns) & {"row_id", "hints", "final_code", "code_A", "code_B", "rule", "kw_stratum", "p_incl"}
    # Review round 2 (R1-N1): the same alignment check on the two objects about to be written, before either file
    # exists, so a failed check leaves nothing on disk.
    for jid, r, sh2, dt2, se2 in zip(J.jon_id, keyc.row_id, J.show, J.date, J.sentence):
        assert (str(sh2), str(dt2)[:10], str(se2)) == (str(ctx[r]["show"]), str(ctx[r]["date"]), str(ctx[r]["sentence"])), \
            f"Jon file row {jid} does not show the text of key row {r} (checked before writing; no Jon file written)"
    assert_outside_cm(JON); assert_outside_cm(JON_KEY); assert_outside_cm(JON_MARK)
    with open(JON_KEY, "x") as fh: keyc.to_csv(fh, index=False)
    with open(JON, "xb") as fh: J.to_excel(fh, index=False, sheet_name="main")
    # Code review Dec 12 (F1): re-read both written files; every Jon row must show the show, date and sentence
    # of the key's row_id (from the coded files), else stop before the marker is written (second guard).
    JK2 = pd.read_csv(JON_KEY, keep_default_na=False)
    J2 = pd.read_excel(JON, sheet_name="main")
    assert list(JK2.jon_id) == list(J2.jon_id) and list(JK2.row_id) == list(S.row_id), \
        "Jon key and Jon file differ in jon_id order after writing; no marker written. Delete _admin/jon_audit_key.csv and adjudication/jon_audit_sample.xlsx by hand and re-run 24"
    for jid, r, sh2, dt2, se2 in zip(J2.jon_id, JK2.row_id, J2.show, J2.date, J2.sentence):
        assert (str(sh2), str(dt2)[:10], str(se2)) == (str(ctx[r]["show"]), str(ctx[r]["date"]), str(ctx[r]["sentence"])), \
            f"Jon file row {jid} does not show the text of key row {r} after writing; no marker written. Delete _admin/jon_audit_key.csv and adjudication/jon_audit_sample.xlsx by hand and re-run 24"
    import hashlib
    with open(JON_MARK, "x") as fh:
        for p in [JON_KEY, JON]:
            fh.write(f"{hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {os.path.basename(p)}\n")
    say(f"[8] Jon blind sample drawn: {len(J)} sentences {take} from strata {size.to_dict()}")

pd.DataFrame(problems, columns=["kind", "coder", "file", "row_id", "target", "value"]).to_csv(os.path.join(OUT, "problems.csv"), index=False)
if problems:
    say(f"WARNING: {len(problems)} problems written to adjudication/problems.csv "
        f"{pd.Series([p['kind'] for p in problems]).value_counts().to_dict()}")
open(os.path.join(OUT, "build_log.txt"), "w").write("\n".join(log) + "\n")
