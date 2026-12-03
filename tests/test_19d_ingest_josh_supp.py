# Test for 19d_ingest_josh_supp.py on a synthetic tree. Run: python3 tests/test_19d_ingest_josh_supp.py
import os, sys, subprocess, tempfile, shutil
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "19d_ingest_josh_supp.py")
WEEKS = ["week_02_due_2026-12-04.xlsx", "week_03_due_2026-12-11.xlsx", "week_04_due_2026-12-18.xlsx"]
COLS = ["coder", "row_id", "stratum", "show", "date", "prev_sentence", "sentence", "next_sentence", "stance_russia",
        "stance_ukraine", "historical", "uncodable", "confidence", "notes", "kw_russia", "kw_ukraine", "filename", "sentence_id", "uid"]

def wk(ids):
    d = pd.DataFrame({c: [None] * len(ids) for c in COLS}); d["coder"] = "B"; d["row_id"] = ids
    d["sentence"] = [f"Sentence {i}" for i in ids]; d["stratum"] = "union"
    for c in ["stance_russia", "stance_ukraine", "uncodable", "notes"]: d[c] = d[c].astype(object)
    return d

def build(bad_sentence=False, in_split=False):
    R = tempfile.mkdtemp(); H = f"{R}/coder_materials/Josh/_on_hold"; os.makedirs(H)
    ids = {k: [f"n{k}_{i:03d}" for i in range(50)] for k in range(3)}
    rel = [wk(ids[k]) for k in range(3)]
    for k in range(3):                                   # carried rows: 5 per week file, first 5 rows
        rel[k].loc[:4, ["stance_russia", "stance_ukraine"]] = ["neutral", "unmentioned"]
    for k, f in enumerate(WEEKS): rel[k].to_excel(f"{H}/{f}", sheet_name="main", index=False)
    off = rel[0].copy()
    off.loc[:19, ["stance_russia", "stance_ukraine"]] = ["negative", "neutral"]   # coded 0-19 (overlaps carried 0-4: all differ)
    off.loc[7, ["stance_russia", "stance_ukraine"]] = [None, None]                # one skip
    off.loc[25, "uncodable"] = 1                                                   # uncodable-only counts as coded
    if bad_sentence: off.loc[3, "sentence"] = "changed"
    off.to_excel(f"{H}/week_02_OFFLINE.xlsx.xlsx", sheet_name="main", index=False)
    allids = sum(ids.values(), [])
    M = pd.DataFrame({"row_id": allids, "block": "main", "grp": "union", "coder1": "Josh", "coder2": "Jared", "phase": "on_hold"})
    os.makedirs(f"{R}/coder_review/_admin"); M.to_csv(f"{R}/coder_review/_admin/assignment_master_v3.csv", index=False)
    pd.DataFrame({"row_id": ["g1", "g2"] + ([ids[1][0]] if in_split else []), "fold": "sealed"}).to_csv(f"{R}/coder_review/_admin/gold_split_v1.csv", index=False)
    return R, ids

def run(R): return subprocess.run([sys.executable, SCRIPT, R], capture_output=True, text=True)

R, ids = build(); p = run(R); assert p.returncode == 0, p.stderr
man = pd.read_csv(f"{R}/coder_review/_admin/supp_dev_josh_v1.csv")
cod = pd.read_csv(f"{R}/coder_review/_admin/josh_supp_codes_v1.csv")
# offline coded: rows 0-19 minus 7, plus 25 -> 20; carried: 15, of which 5 overlap -> unique 30
assert len(man) == 30 and man.row_id.is_unique, len(man)
assert man.overlap_carried.sum() == 5 and man.codes_differed.sum() == 5
assert (cod.set_index("row_id").loc[ids[0][:5], "stance_russia"] == "negative").all()      # offline wins
assert ids[0][7] not in set(man.row_id) and ids[0][25] in set(man.row_id)
J = pd.read_excel(f"{R}/coder_review/Jared/jared_SUPP_josh_double_code.xlsx", sheet_name="main")
assert set(J.row_id) == set(man.row_id) and list(J.row_id) != sorted(J.row_id)
assert J[["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]].isna().all().all()
assert "hints" not in J.columns and (J.coder == "J").all()
p2 = run(R); assert p2.returncode != 0 and "output exists" in p2.stderr                   # never overwrites
shutil.rmtree(R)
R, _ = build(bad_sentence=True); p = run(R); assert p.returncode != 0 and "sentences differ" in p.stderr; shutil.rmtree(R)
R, _ = build(in_split=True); p = run(R); assert p.returncode != 0 and "locked gold split" in p.stderr; shutil.rmtree(R)
print("ALL OK")
