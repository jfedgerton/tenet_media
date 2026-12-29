# test_24_round2.py -- round-2 changes in 24_build_adjudication.py (Dec 29, 2026) on a small synthetic tree, seed 123.
#   python3 tests/test_24_round2.py
# Tree: an 8000-row master (v3 and v5), 60 gold rows, 30 top-up rows; every file 24 requires, with synthetic codes.
# Checks (positive): v5 is used; Pam's reassigned rows get their new second coder's codes from gold_02 (students) or
#   jared_gold_02 (Jared); Pam's blank gold_01 rows are ignored; Emily's codes come from her _submission file; top-up
#   units get set "topup" and their fold; blank older copies of Jared's round-2 rows (TG_A, WB_C1) are allowed; an old
#   partial code on a round-2 row is skipped, not compared.
# Checks (negative, each must stop 24 with its own message): both gold_01 files coded; submission rows in another order;
#   a filled older copy of a round-2 row; a round-2 row in two round-2 files; no jared_topup file with v5; Pam has a
#   top-up file with v5; a student has no gold_02 file with v5.
import os, sys, shutil, subprocess, tempfile
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
S24 = os.path.join(HERE, "..", "code", "3_human_coding", "24_build_adjudication.py")
rng = np.random.default_rng(123)
ST = ["Emily", "Josh", "Pam"]
STANCE = ["positive", "neutral", "negative", "unmentioned"]
MAINC = ["row_id", "show", "date", "prev_sentence", "sentence", "next_sentence", "stance_russia", "stance_ukraine",
         "historical", "uncodable", "confidence", "notes"]
PLACC = ["row_id", "show", "date", "prev_sentence", "sentence", "next_sentence", "stance", "uncodable", "confidence", "notes"]

# ---- master v3 / v5 ----------------------------------------------------------------------
ids = [f"rc_{i:04d}" for i in range(7000)] + [f"pl_{i:04d}" for i in range(1000)]
M3 = pd.DataFrame({"row_id": ids, "block": ["main"] * 7000 + ["placebo"] * 1000,
                   "grp": ["union"] * 7000 + ["nato"] * 1000, "uid": ids, "status": "SJ_new",
                   "coder1": [ST[i % 3] for i in range(8000)], "coder2": "Jared", "student_new": [ST[i % 3] for i in range(8000)],
                   "jared_batch": "", "v2_coder2": "Jared", "phase": "on_hold"})
G = ids[:60]                                                   # gold: coder1 = ST[i%3], coder2 = next student
M3.loc[:59, ["status", "phase", "student_new"]] = ["SS_gold", "gold", ""]
M3.loc[:59, "coder2"] = [ST[(i + 1) % 3] for i in range(60)]
T = ids[100:130]                                               # top-up rows (on_hold in v3)
M5 = M3.copy()
pam_rows = [r for r, c in zip(G, M3.coder2[:60]) if c == "Pam"]           # coder1 = Josh, coder2 = Pam (20 rows)
new2 = ["Emily" if i % 2 == 0 else "Jared" for i in range(len(pam_rows))]
M5.loc[M5.row_id.isin(pam_rows), "coder2"] = new2
pairs = [("Emily", "Josh"), ("Emily", "Jared"), ("Jared", "Josh")]
M5.loc[100:129, ["status", "phase", "student_new"]] = ["SS_topup", "topup", ""]
M5.loc[100:129, "coder1"] = [pairs[i % 3][0] for i in range(30)]; M5.loc[100:129, "coder2"] = [pairs[i % 3][1] for i in range(30)]
assert (M5.coder1 != M5.coder2).all()
MI = M5.set_index("row_id")
truth = {(r, t): STANCE[rng.integers(4)] for r in G + T for t in ("russia", "ukraine")}
def code(r, t, coder):                                         # each coder agrees with truth 80% of the time
    return truth[(r, t)] if rng.random() < 0.8 else STANCE[rng.integers(4)]

def frame(rows, coder=None, kind="main"):
    d = pd.DataFrame({c: None for c in (MAINC if kind == "main" else PLACC)}, index=range(len(rows)))
    d["row_id"] = rows; d["show"] = "s"; d["date"] = "2023-01-01"; d["prev_sentence"] = "p"
    d["sentence"] = [f"sentence {r}" for r in rows]; d["next_sentence"] = "n"
    if coder is not None and kind == "main":
        d["stance_russia"] = [code(r, "russia", coder) for r in rows]; d["stance_ukraine"] = [code(r, "ukraine", coder) for r in rows]
    return d

def build(root):
    A = os.path.join(root, "coder_review/_admin"); os.makedirs(A)
    M3.to_csv(os.path.join(A, "assignment_master_v3.csv"), index=False)
    M5.to_csv(os.path.join(A, "assignment_master_v5.csv"), index=False)
    pd.DataFrame({"row_id": G, "fold": ["dev", "sealed"] * 30}).to_csv(os.path.join(A, "gold_split_v1.csv"), index=False)
    pd.DataFrame({"row_id": T, "fold": ["dev"] * 10 + ["sealed"] * 20}).to_csv(os.path.join(A, "ua_topup_v2.csv"), index=False)
    W1 = {"Emily": "week_01_SUBMITTED_by_Emily (1).xlsx", "Josh": "week_01_due_2026-10-02-2.xlsx", "Pam": "week_01_due_2026-10-02.xlsx"}
    written = {}
    def put(rel, d, sheet="main"):
        p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        d.to_excel(p, sheet_name=sheet, index=False); written[rel] = d
    for s in ST:
        put(f"coder_materials/{s}/{W1[s]}", frame([]))
        mine1 = [r for r in G if MI.at[r, "coder1"] == s]                     # first-coder gold codes in week_02
        put(f"coder_materials/{s}/_on_hold/week_02_due_2026-12-04.xlsx", frame(mine1, s))
        put(f"coder_materials/{s}/_on_hold/week_03_due_2026-12-11.xlsx", frame([]))
        put(f"coder_materials/{s}/_on_hold/week_04_due_2026-12-18.xlsx", frame([]))
        put(f"coder_materials/{s}/_on_hold/week_05_due_2027-01-08.xlsx", frame([], kind="placebo"), "placebo")
        g1 = [r for r in G if M3.set_index("row_id").at[r, "coder2"] == s]   # second-coder gold_01 (v3 assignment)
        put(f"coder_materials/{s}/gold_01_due_2026-12-14.xlsx", frame(g1, None if s in ("Pam", "Emily") else s))
        if s == "Emily": put(f"coder_materials/Emily/gold_01_due_2026-12-14_submission.xlsx", frame(g1, "Emily"))
        if s != "Pam":
            put(f"coder_materials/{s}/gold_02_due_2027-01-15.xlsx", frame([r for r in pam_rows if MI.at[r, "coder2"] == s], s))
            put(f"coder_materials/{s}/topup_ua_01_due_2027-01-15.xlsx", frame([r for r in T if s in (MI.at[r, "coder1"], MI.at[r, "coder2"])], s))
    jg = [r for r in pam_rows if MI.at[r, "coder2"] == "Jared"]
    jt = [r for r in T if "Jared" in (MI.at[r, "coder1"], MI.at[r, "coder2"])]
    put("coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx", frame(jg))           # blank older copies
    put("coder_review/Jared/jared_WB_C1_main.xlsx", frame(jt[:5]))
    put("coder_review/Jared/jared_gold_02_due_2027-01-15.xlsx", frame(jg, "Jared"))
    put("coder_review/Jared/jared_topup_ua_01_due_2027-01-15.xlsx", frame(jt, "Jared"))
    # Josh's old partial: one filled code on a round-2 row of his (skipped, not compared)
    jr2 = [r for r in T if "Josh" in (MI.at[r, "coder1"], MI.at[r, "coder2"])][0]
    op = frame([jr2]); op["stance_russia"] = "negative"; put("coder_materials/Josh/week_02_OLD_partial.xlsx", op)
    return written

def run(root, *flags):
    return subprocess.run([sys.executable, *flags, S24, root], capture_output=True, text=True)

# ---- positive run --------------------------------------------------------------------------
root = tempfile.mkdtemp(); W = build(root)
p = run(root); assert p.returncode == 0, p.stderr[-2500:]
log = p.stdout
assert "assignment_master_v5.csv" in log, log[:400]
assert "ignored 20 blank rows held by Pam but no longer assigned to them (coder_materials/Pam/gold_01_due_2026-12-14.xlsx)" in log, log
assert "round-2 coder-rows also sit (blank) in older files" in log and "15 round-2 coder-rows" in log, log
assert "1 in a round-2 file" in log, log                                    # one row, russia filled only
U = pd.read_csv(os.path.join(root, "coder_review/adjudication/adjudicated_final.csv"), keep_default_na=False).set_index(["row_id", "target"])
def file_code(rel, r, t):
    d = W[rel].set_index("row_id"); return d.at[r, f"stance_{t}"]
for r in pam_rows:                                         # new coder2's codes from the round-2 file
    c2 = MI.at[r, "coder2"]
    rel = "coder_review/Jared/jared_gold_02_due_2027-01-15.xlsx" if c2 == "Jared" else f"coder_materials/{c2}/gold_02_due_2027-01-15.xlsx"
    for t in ("russia", "ukraine"):
        u = U.loc[(r, t)]
        assert u.coder2 == c2 and u.code_2 == file_code(rel, r, t), (r, t, u.coder2, u.code_2)
        assert u.code_1 == file_code("coder_materials/Josh/_on_hold/week_02_due_2026-12-04.xlsx", r, t)
        assert u.status == ("agreed" if u.code_1 == u.code_2 else "disagree") and u.set == "gold"
for r in G:                                                # Emily's second-coder codes from the submission file
    if MI.at[r, "coder2"] == "Emily" and r not in pam_rows:
        for t in ("russia", "ukraine"):
            assert U.loc[(r, t)].code_2 == file_code("coder_materials/Emily/gold_01_due_2026-12-14_submission.xlsx", r, t)
fold = dict(zip(T, ["dev"] * 10 + ["sealed"] * 20))
for r in T:
    c1, c2 = MI.at[r, "coder1"], MI.at[r, "coder2"]
    rel = {s: (f"coder_review/Jared/jared_topup_ua_01_due_2027-01-15.xlsx" if s == "Jared" else f"coder_materials/{s}/topup_ua_01_due_2027-01-15.xlsx") for s in (c1, c2)}
    for t in ("russia", "ukraine"):
        u = U.loc[(r, t)]
        assert u.set == "topup" and u.fold == fold[r] and u.code_1 == file_code(rel[c1], r, t) and u.code_2 == file_code(rel[c2], r, t)
assert (U.loc[U.set == "gold", "status"] != "incomplete").all(), "a gold unit is incomplete"
print("[1] v5 run: reassigned rows, Emily's submission, top-up units, blank older copies, old partial skip: OK")

# ---- negative tests --------------------------------------------------------------------------
def neg(tag, mutate, msg):
    r2 = tempfile.mkdtemp(); shutil.rmtree(r2); shutil.copytree(root, r2)
    shutil.rmtree(os.path.join(r2, "coder_review/adjudication"))
    mutate(r2); q = run(r2)
    assert q.returncode != 0 and msg in q.stderr, f"{tag}: expected failure with {msg!r}, got rc {q.returncode}\n{q.stderr[-1500:]}"
    shutil.rmtree(r2); print(f"[2] {tag}: stops as it should")
def rw(r2, rel, f, sheet="main"):
    p = os.path.join(r2, rel); d = pd.read_excel(p, sheet_name=sheet); d = f(d); d.to_excel(p, sheet_name=sheet, index=False)
def fill_first(d): d = d.copy(); d["stance_russia"] = d.stance_russia.astype(object); d.loc[0, "stance_russia"] = "neutral"; return d
neg("both gold_01 files coded", lambda r2: rw(r2, "coder_materials/Emily/gold_01_due_2026-12-14.xlsx", fill_first), "are coded: say which one counts")
neg("submission in another order", lambda r2: rw(r2, "coder_materials/Emily/gold_01_due_2026-12-14_submission.xlsx", lambda d: d.iloc[::-1]),
    "does not hold the rows of")
neg("filled older copy of a round-2 row", lambda r2: rw(r2, "coder_review/Jared/jared_TG_A_complete_week1_pairs.xlsx", fill_first),
    "a round-2 row is coded in an older file too")
def dup_r2(r2):
    t = [r for r in T if "Josh" in (MI.at[r, "coder1"], MI.at[r, "coder2"])][0]
    rw(r2, "coder_materials/Josh/gold_02_due_2027-01-15.xlsx", lambda d: pd.concat([d, frame([t])], ignore_index=True))
neg("row in two round-2 files", dup_r2, "unexpected duplicate rows across files")
neg("no jared_topup file", lambda r2: os.remove(os.path.join(r2, "coder_review/Jared/jared_topup_ua_01_due_2027-01-15.xlsx")),
    "Jared has no jared_topup_ua_01_due_*.xlsx file")
neg("Pam has a top-up file", lambda r2: frame([]).to_excel(os.path.join(r2, "coder_materials/Pam/topup_ua_01_due_2027-01-15.xlsx"), sheet_name="main", index=False),
    "master v5 in use but Pam has a top-up file")
neg("no gold_02 for Josh", lambda r2: os.remove(os.path.join(r2, "coder_materials/Josh/gold_02_due_2027-01-15.xlsx")),
    "master v5 in use but Josh has no gold_02 file")
shutil.rmtree(root)
print("ALL OK")
