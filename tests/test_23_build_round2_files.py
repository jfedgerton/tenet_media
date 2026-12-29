# Test for 23_build_round2_files.py on a synthetic tree (seed 123). Run: python3 tests/test_23_build_round2_files.py
import os, sys, subprocess, tempfile, shutil
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "23_build_round2_files.py")
rng = np.random.default_rng(123)
ST = ["Emily", "Josh", "Pam"]
COLS = ["row_id", "stratum", "show", "date", "prev_sentence", "sentence", "next_sentence", "stance_russia", "stance_ukraine",
        "historical", "uncodable", "confidence", "notes", "kw_russia", "kw_ukraine", "filename", "sentence_id", "uid"]
DUE = "2027-01-15"

def blank(part, text):
    d = pd.DataFrame({c: None for c in COLS}, index=range(len(part)))
    d["row_id"] = part; d["stratum"] = "union"; d["show"] = "x"; d["date"] = "2023-01-01"
    d["prev_sentence"] = "p"; d["sentence"] = [text.format(r) for r in part]; d["next_sentence"] = "n"
    return d

def build(root, coded_topup=False, supp_overlap=False, pam_coded=False, pam_bad_c2=False):
    ids = [f"rc_{i:04d}" for i in range(8000)]
    sn = [ST[i % 3] for i in range(8000)]
    M = pd.DataFrame({"row_id": ids, "block": "main", "grp": "", "uid": ids, "status": "SJ_new", "coder1": sn, "coder2": "Jared",
                      "student_new": sn, "jared_batch": "", "v2_coder2": "Jared", "phase": "on_hold"})
    # gold: rows 0..1855, coder1 = Week-1 coder, coder2 = second student
    g1 = [ST[i % 3] for i in range(1856)]
    g2 = [ST[(i + 1 + (i // 3) % 2) % 3] for i in range(1856)]
    M.loc[:1855, ["status", "phase", "student_new"]] = ["SS_gold", "gold", ""]
    M.loc[:1855, "coder1"] = g1; M.loc[:1855, "coder2"] = g2
    pam = [r for r, c in zip(ids[:1856], g2) if c == "Pam"]
    if pam_bad_c2: M.loc[M.row_id == pam[0], "coder2"] = "Emily"
    A = os.path.join(root, "coder_review/_admin"); os.makedirs(A)
    M.to_csv(os.path.join(A, "assignment_master_v3.csv"), index=False)
    pool = ids[1856:]
    top = sorted(rng.choice(pool, 300, replace=False))
    pd.DataFrame({"row_id": top, "fold": ["dev"] * 65 + ["sealed"] * 235}).to_csv(os.path.join(A, "ua_topup_v2.csv"), index=False)
    supp = [r for r in pool if r not in set(top)][:274]
    if supp_overlap: supp[0] = top[0]
    pd.DataFrame({"row_id": supp}).to_csv(os.path.join(A, "supp_dev_josh_v1.csv"), index=False)
    k = 0
    for s in ST:
        mine = [r for r, x in zip(ids, sn) if x == s and r in set(pool)]
        for w in ["02", "03", "04"]:
            part = mine[k % 3::3]; k += 1
            d = blank(part, "Kyiv {}")
            if coded_topup and s == "Pam" and w == "02":
                d.loc[d.row_id.isin(top), "stance_russia"] = "neutral"
            f = os.path.join(root, f"coder_materials/{s}/_on_hold/week_{w}_due_2026-12-0{k}.xlsx")
            os.makedirs(os.path.dirname(f), exist_ok=True); d.to_excel(f, sheet_name="main", index=False)
    pg = blank(pam, "Putin {}")
    if pam_coded: pg.loc[3, "uncodable"] = 1
    f = os.path.join(root, "coder_materials/Pam/gold_01_due_2026-12-14.xlsx")
    with pd.ExcelWriter(f) as xw:
        pd.DataFrame({"x": [1]}).to_excel(xw, sheet_name="info", index=False)     # info first: must read "main"
        pg.insert(0, "coder", "C"); pg.to_excel(xw, sheet_name="main", index=False)
    return M.set_index("row_id"), top, pam

def run(root, out, due=DUE, *flags):
    return subprocess.run([sys.executable, *flags, SCRIPT, root, out, due], capture_output=True, text=True)

root = tempfile.mkdtemp(); M, top, pam = build(root); out = os.path.join(root, "staging")
p = run(root, out); assert p.returncode == 0, p.stderr[-2000:]
V5 = pd.read_csv(os.path.join(out, "_admin/assignment_master_v5.csv"), keep_default_na=False).set_index("row_id")
# top-up: two coders other than student_new, Jared in Pam's place, never Pam
exp_pair = {"Pam": {"Emily", "Josh"}, "Emily": {"Josh", "Jared"}, "Josh": {"Emily", "Jared"}}
assert (V5.phase == "topup").sum() == 300 and set(V5.index[V5.phase == "topup"]) == set(top)
for r in top:
    assert {V5.at[r, "coder1"], V5.at[r, "coder2"]} == exp_pair[M.at[r, "student_new"]] and V5.at[r, "status"] == "SS_topup"
# Pam's gold rows: new coder2 != coder1, never Pam; counts Josh = Emily = round(n/3)
nE = round(len(pam) / 3)
assert not (V5.loc[pam, "coder2"] == "Pam").any() and (V5.loc[pam, "coder2"] != V5.loc[pam, "coder1"]).all()
assert (V5.loc[pam, "coder2"] == "Josh").sum() == nE and (V5.loc[pam, "coder2"] == "Emily").sum() == nE
assert (V5.loc[pam, ["status", "phase", "coder1"]] == M.loc[pam, ["status", "phase", "coder1"]]).all().all()
# nothing else changed
others = [r for r in V5.index if r not in set(top) | set(pam)]
assert (V5.loc[others].astype(str) == M.loc[others][V5.columns].astype(str)).all().all()
# files
seenT, seenG = {}, {}
paths = {("Emily", "gold_02"): f"Emily/gold_02_due_{DUE}.xlsx", ("Emily", "topup"): f"Emily/topup_ua_01_due_{DUE}.xlsx",
         ("Josh", "gold_02"): f"Josh/gold_02_due_{DUE}.xlsx", ("Josh", "topup"): f"Josh/topup_ua_01_due_{DUE}.xlsx",
         ("Jared", "gold_02"): f"Jared/jared_gold_02_due_{DUE}.xlsx", ("Jared", "topup"): f"Jared/jared_topup_ua_01_due_{DUE}.xlsx"}
assert not os.path.exists(os.path.join(out, "Pam")), "a file was built for Pam"
for (c, kind), rel in paths.items():
    x = pd.read_excel(os.path.join(out, rel), sheet_name="main")
    assert "hints" in x.columns and not set(x.columns) & {"fold", "coder1", "coder2", "student_new"}
    assert x[["stance_russia", "stance_ukraine", "uncodable"]].isna().all().all()
    assert list(x.row_id) != sorted(x.row_id), f"{rel} not shuffled"
    want = "Kyiv " if kind == "topup" else "Putin "
    assert (x.sentence == [want + r for r in x.row_id]).all(), f"{rel}: text not carried with its row"
    for r in x.row_id: (seenT if kind == "topup" else seenG).setdefault(r, set()).add(c)
assert set(seenT) == set(top) and all(v == exp_pair[M.at[r, "student_new"]] for r, v in seenT.items())
assert set(seenG) == set(pam) and all(v == {V5.at[r, "coder2"]} for r, v in seenG.items())
# reproducible
out2 = os.path.join(root, "staging2"); assert run(root, out2).returncode == 0
for rel in paths.values():
    a = pd.read_excel(os.path.join(out, rel)); b = pd.read_excel(os.path.join(out2, rel)); assert a.equals(b), rel
assert open(os.path.join(out, "_admin/assignment_master_v5.csv")).read() == open(os.path.join(out2, "_admin/assignment_master_v5.csv")).read()
# negatives
def neg(msg, *flags, due=DUE, **kw):
    r = tempfile.mkdtemp(); build(r, **kw); q = run(r, os.path.join(r, "st"), due, *flags)
    assert q.returncode != 0 and msg in q.stderr, (msg, q.stderr[-500:]); shutil.rmtree(r)
assert run(root, out).returncode != 0                                     # staging exists
assert run(root, os.path.join(root, "coder_materials/x")).returncode != 0  # inside coder_materials
neg("bad due date", due="2026-12-20")
neg("already carries a code", coded_topup=True)
neg("supp_dev", supp_overlap=True)
neg("Pam's gold file carries codes", pam_coded=True)
neg("AssertionError", pam_bad_c2=True)
neg("run without -O", "-O")
for r in [root]: shutil.rmtree(r)
print("ALL OK")
