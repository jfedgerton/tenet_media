# Test for 19g_build_ua_topup_files.py on a synthetic tree. Run: python3 tests/test_19g_build_ua_topup_files.py
import os, sys, subprocess, tempfile, shutil
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "19g_build_ua_topup_files.py")
rng = np.random.default_rng(123)
ST = ["Emily", "Josh", "Pam"]
COLS = ["row_id", "stratum", "show", "date", "prev_sentence", "sentence", "next_sentence", "stance_russia", "stance_ukraine",
        "historical", "uncodable", "confidence", "notes", "kw_russia", "kw_ukraine", "filename", "sentence_id", "uid"]

def build(root, coded_topup=False, supp_overlap=False):
    ids = [f"rc_{i:04d}" for i in range(8000)]
    sn = [ST[i % 3] for i in range(8000)]
    M = pd.DataFrame({"row_id": ids, "block": "main", "grp": "", "uid": ids, "status": "SJ_new", "coder1": sn, "coder2": "Jared",
                      "student_new": sn, "jared_batch": "", "v2_coder2": "Jared", "phase": "on_hold"})
    M.loc[:1855, ["status", "phase"]] = ["SS_gold", "gold"]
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
            d = pd.DataFrame({c: None for c in COLS}, index=range(len(part)))
            d["row_id"] = part; d["stratum"] = "union"; d["show"] = "x"; d["date"] = "2023-01-01"
            d["prev_sentence"] = "p"; d["sentence"] = [f"Kyiv {r}" for r in part]; d["next_sentence"] = "n"
            if coded_topup and s == "Pam" and w == "02":
                d.loc[d.row_id.isin(top), "stance_russia"] = "neutral"
            f = os.path.join(root, f"coder_materials/{s}/_on_hold/week_{w}_due_2026-12-0{k}.xlsx")
            os.makedirs(os.path.dirname(f), exist_ok=True); d.to_excel(f, sheet_name="main", index=False)
    return M.set_index("row_id"), top

def run(root, out, due="2026-12-18", *flags):
    return subprocess.run([sys.executable, *flags, SCRIPT, root, out, due], capture_output=True, text=True)

root = tempfile.mkdtemp(); M, top = build(root); out = os.path.join(root, "staging")
p = run(root, out); assert p.returncode == 0, p.stderr[-2000:]
V4 = pd.read_csv(os.path.join(out, "_admin/assignment_master_v4.csv"), keep_default_na=False).set_index("row_id")
assert (V4.phase == "topup").sum() == 300 and set(V4.index[V4.phase == "topup"]) == set(top)
for r in top:
    assert M.at[r, "student_new"] not in (V4.at[r, "coder1"], V4.at[r, "coder2"]) and "Jared" not in (V4.at[r, "coder1"], V4.at[r, "coder2"])
    assert V4.at[r, "status"] == "SS_topup"
others = [r for r in V4.index if r not in set(top)]
assert (V4.loc[others].astype(str) == M.loc[others].reset_index().set_index("row_id")[V4.columns].astype(str)).all().all()
seen = {}
for s in ST:
    x = pd.read_excel(os.path.join(out, s, "topup_ua_01_due_2026-12-18.xlsx"), sheet_name="main")
    assert "hints" in x.columns and x.hints.str.contains("NAMED-UA").all()
    assert not set(x.columns) & {"fold", "coder1", "coder2", "student_new"}
    assert x[["stance_russia", "stance_ukraine"]].isna().all().all()
    assert list(x.row_id) != sorted(x.row_id), "file not shuffled"
    for r in x.row_id: seen.setdefault(r, set()).add(s)
assert set(seen) == set(top) and all(len(v) == 2 and M.at[r, "student_new"] not in v for r, v in seen.items())
# reproducible
out2 = os.path.join(root, "staging2"); assert run(root, out2).returncode == 0
for s in ST:
    a = pd.read_excel(os.path.join(out, s, "topup_ua_01_due_2026-12-18.xlsx")); b = pd.read_excel(os.path.join(out2, s, "topup_ua_01_due_2026-12-18.xlsx"))
    assert a.equals(b)
# negatives
assert run(root, out).returncode != 0                                   # staging exists
assert run(root, os.path.join(root, "coder_materials/x")).returncode != 0  # inside coder_materials
assert run(root, os.path.join(root, "s3"), "2026-13-40").returncode != 0
r2 = tempfile.mkdtemp(); build(r2, coded_topup=True); p2 = run(r2, os.path.join(r2, "st"))
assert p2.returncode != 0 and "already carries a code" in p2.stderr, p2.stderr[-400:]
r3 = tempfile.mkdtemp(); build(r3, supp_overlap=True); p3 = run(r3, os.path.join(r3, "st"))
assert p3.returncode != 0 and "supp_dev" in p3.stderr, p3.stderr[-400:]
r4 = tempfile.mkdtemp(); build(r4); p4 = run(r4, os.path.join(r4, "st"), "2026-12-18", "-O"); assert p4.returncode != 0
for r in [root, r2, r3, r4]: shutil.rmtree(r)
print("ALL OK")
