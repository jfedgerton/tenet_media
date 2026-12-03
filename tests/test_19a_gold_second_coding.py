# Test for 19a_build_gold_second_coding.py on a synthetic tree (seed 123).
# Run: python3 tests/test_19a_gold_second_coding.py
import os, sys, subprocess, tempfile, shutil
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "19a_build_gold_second_coding.py")
rng = np.random.default_rng(123)
S = ["Emily", "Josh", "Pam"]
W1 = {"Emily": "coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx",
      "Josh": "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
      "Pam": "coder_materials/Pam/week_01_due_2026-10-02.xlsx"}
STRAT = ["union", "hard_negative", "nonunion_random"]

def build(root, jared_n=207, partial=False, unc_value=None):
    # 1,762 rows coded once (held by one student in Week 1) + 94 coded twice (held by two)
    ids = [f"rc_{i:04d}" for i in range(1856)]
    once, twice = ids[:1762], ids[1762:]
    held = {r: [str(rng.choice(S))] for r in once}
    held.update({r: list(rng.choice(S, 2, replace=False)) for r in twice})
    w1_coder = {r: held[r][0] for r in once}
    blank_holder = {}
    for r in once[300:302]:                              # mimic Emily blank / Pam coded; OUTSIDE Jared's rows so they reach assignment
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
    J["uncodable"] = J["uncodable"].astype(object)
    J.iloc[jared_n + 1, J.columns.get_loc("uncodable")] = 1          # uncodable=1, no stance -> counts as Jared-complete
    if unc_value is not None: J.iloc[jared_n + 2, J.columns.get_loc("uncodable")] = unc_value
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
assert not (set(got) & jdone)                                                    # Jared's rows are not re-sent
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
# forced rows really reached assignment and went to the only eligible student
assert all(r in got and got[r] == "Josh" for r in blank), {r: got.get(r) for r in blank}
# uncodable=1 row counts as Jared-complete: not re-sent, coder2 stays Jared
unc_row = J.row_id.iloc[208]
assert unc_row not in got and g.loc[unc_row, "coder2"] == "Jared"
assert len(got) == 1762 - 208, len(got)
# each student file is shuffled (not sorted, not in master order)
for s in S:
    ids = list(pd.read_excel(os.path.join(out, s, "gold_01_due_2026-12-14.xlsx")).row_id)
    assert ids != sorted(ids), f"{s} file not shuffled"
print("main case OK", cnt.to_dict())

# ---- negative: output inside coder_materials ----
p = run(root, os.path.join(root, "coder_materials/x")); assert p.returncode != 0 and "coder_materials" in p.stderr
# ---- negative: Jared row with one target only ----
root2 = tempfile.mkdtemp(); build(root2, partial=True)
p = run(root2, os.path.join(root2, "coder_review/s")); assert p.returncode != 0 and "only one target" in p.stderr
# ---- negative: uncodable value other than blank/1 ----
root3 = tempfile.mkdtemp(); build(root3, unc_value=0)
p = run(root3, os.path.join(root3, "coder_review/s")); assert p.returncode != 0 and "uncodable must be blank or 1" in p.stderr
# ---- negative: run with -O is refused ----
p = subprocess.run([sys.executable, "-O", SCRIPT, root, os.path.join(root, "coder_review/o")], capture_output=True, text=True)
assert p.returncode != 0 and "without -O" in (p.stderr + p.stdout)
shutil.rmtree(root); shutil.rmtree(root2); shutil.rmtree(root3)
print("ALL OK")
