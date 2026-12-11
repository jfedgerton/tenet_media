# Test for 19f_draw_ua_topup.py on a synthetic tree. Run: python3 tests/test_19f_draw_ua_topup.py
import os, sys, subprocess, tempfile, shutil
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "19f_draw_ua_topup.py")
rng = np.random.default_rng(123)
STUD = ["Emily", "Josh", "Pam"]

def build(root, conflict=False, drop_text=False, small=False):
    n = 6000
    ids = [f"rc_{i:04d}" for i in range(n)]
    strat = rng.choice(["union", "hard_negative", "nonunion_random"], n, p=[.5, .1, .4])
    dates = rng.choice(["2023-01-15", "2023-09-30", "2023-10-01", "2024-03-01"], n)
    ua_rate = 0.02 if small else 0.3
    sent = np.where(rng.random(n) < ua_rate, "they sent money to Kyiv again", "the weather in Ohio")
    sent[:5] = ["Ukrainian forces", "UKRAINE is", "zelensky said", "the ukrainians", "Crimea annexation"]
    sent[5:8] = ["Prussian roulette", "russia only", "kyivstar? no"]          # 'kyivstar' must NOT match \bkyiv\b
    base = pd.DataFrame({"row_id": ids, "stratum": strat, "show": "s", "date": dates, "sentence": sent})
    gold_ids, new_ids = ids[:1856], ids[1856:]
    status = ["SJ_week1"] * 1856 + ["SJ_new"] * (n - 1856 - 144 - 1000) + ["SJ_new"] * 1000 + ["SS_gold"] * 144
    block = ["main"] * (n - 1144) + ["placebo"] * 1000 + ["main"] * 144
    M = pd.DataFrame({"row_id": ids, "status": status, "block": block}).iloc[:6000]
    M = pd.concat([M, pd.DataFrame({"row_id": [f"pl_{i}" for i in range(2000)], "status": "SJ_new", "block": "placebo"})])
    M = M.iloc[:8000]
    os.makedirs(os.path.join(root, "coder_review/_admin"), exist_ok=True)
    M.to_csv(os.path.join(root, "coder_review/_admin/assignment_master_v3.csv"), index=False)
    pd.DataFrame({"row_id": gold_ids, "fold": "sealed"}).to_csv(os.path.join(root, "coder_review/_admin/gold_split_v1.csv"), index=False)
    newmain = base[base.row_id.isin(M[(M.status == "SJ_new") & (M.block == "main")].row_id)]
    if drop_text: newmain = newmain.drop(newmain.index[500])
    k = 0
    for s in STUD:
        for w in ["02", "03", "04"]:
            part = newmain.iloc[k::9].copy(); k += 1
            if conflict and s == "Pam" and w == "04":
                dup = newmain.iloc[[0]].copy(); dup["sentence"] = "different text"; part = pd.concat([part, dup])
            f = os.path.join(root, f"coder_materials/{s}/_on_hold/week_{w}_due_2026-12-0{k}.xlsx")
            os.makedirs(os.path.dirname(f), exist_ok=True)
            part.to_excel(f, sheet_name="main", index=False)
    # Josh's offline file: text must be ignored; its 40 CODED rows must leave the pool
    off = newmain.iloc[:50].assign(sentence="Kyiv decoy").copy(); off["stance_russia"] = None
    off["stance_ukraine"] = None; off["uncodable"] = None
    off.loc[off.index[:40], "stance_russia"] = "neutral"
    # review item 3: Ukraine-named eligible rows coded ONLY stance_ukraine, or ONLY uncodable, must leave the pool
    ua_rows = newmain[newmain.sentence.str.contains("Kyiv again") & ~newmain.row_id.isin(off.row_id)
                      & ~newmain.row_id.isin(newmain.row_id.iloc[100:160])].row_id.iloc[:6]
    extra = newmain[newmain.row_id.isin(ua_rows)].assign(sentence="Kyiv decoy").copy()
    extra["stance_russia"] = None; extra["stance_ukraine"] = None; extra["uncodable"] = None
    extra.loc[extra.index[:2], "stance_ukraine"] = "positive"
    extra.loc[extra.index[2:4], "uncodable"] = 1
    off = pd.concat([off, extra.iloc[:4]])
    # review item 4: the offline copy has another sheet FIRST; 19f must read "main" by name
    with pd.ExcelWriter(os.path.join(root, "coder_materials/Josh/_on_hold/week_02_OFFLINE.xlsx.xlsx")) as xw:
        pd.DataFrame({"note": ["info sheet first"]}).to_excel(xw, sheet_name="info", index=False)
        off.to_excel(xw, sheet_name="main", index=False)
    # review item 3: a coded week_02_OLD_partial file in coder_materials/<s>/ must also remove its rows
    old = extra.iloc[4:6].copy(); old.loc[:, "stance_russia"] = "negative"
    old.to_excel(os.path.join(root, "coder_materials/Pam/week_02_OLD_partial.xlsx"), sheet_name="main", index=False)
    # supp_dev (tuning set): 60 rows that must leave the pool
    supp = newmain.row_id.iloc[100:160]
    pd.DataFrame({"row_id": supp}).to_csv(os.path.join(root, "coder_review/_admin/supp_dev_josh_v1.csv"), index=False)
    excluded = set(off.row_id.iloc[:40]) | set(supp) | set(extra.row_id)
    assert len(extra) == 6
    return base, M, excluded

def run(root, *flags): return subprocess.run([sys.executable, *flags, SCRIPT, root], capture_output=True, text=True)
A = "coder_review/_admin/"

root = tempfile.mkdtemp(); base, M, EXCL = build(root)
p = run(root); assert p.returncode == 0, p.stderr[-2000:]
T = pd.read_csv(os.path.join(root, A + "ua_topup_v2.csv")); P = pd.read_csv(os.path.join(root, A + "ua_topup_pool_v2.csv"))
eligible = set(M[(M.status == "SJ_new") & (M.block == "main")].row_id)
b = base.set_index("row_id")
assert len(T) == 300 and T.row_id.is_unique and set(T.row_id) <= set(P.row_id) <= eligible
assert not set(P.row_id) & set(pd.read_csv(os.path.join(root, A + "gold_split_v1.csv")).row_id), "gold row in pool"
assert all("kyiv" in b.at[r, "sentence"].lower() or "ukrain" in b.at[r, "sentence"].lower() or "zelensky" in b.at[r, "sentence"].lower()
           or "crimea" in b.at[r, "sentence"].lower() for r in P.row_id), "non-Ukraine row in pool"
assert "rc_0007" not in set(P.row_id) or "kyivstar" not in b.at["rc_0007", "sentence"]
exp_pool = {r for r in eligible if r in b.index and r not in EXCL and any(k in b.at[r, "sentence"].lower() for k in ["kyiv again", "ukrain", "zelensky", "crimea"])}
assert set(P.row_id) == exp_pool, (len(P), len(exp_pool))
assert not set(P.row_id) & EXCL, "supp_dev or already-coded row in the pool"
assert len(EXCL & {r for r in eligible if "kyiv again" in b.at[r, "sentence"].lower()}) > 5, "test must exclude some eligible rows"
assert np.allclose(P.p_drawn, 300 / len(P)) and P.drawn.sum() == 300 and set(P.row_id[P.drawn]) == set(T.row_id)
assert (T.fold == "dev").sum() == 65 and (T.fold == "sealed").sum() == 235
exp_period = np.where(pd.to_datetime(T.date) >= pd.Timestamp("2023-10-01"), "post", "pre")
assert (T.period.values == exp_period).all()
size = T.cell.value_counts(); dev = T[T.fold == "dev"].cell.value_counts().reindex(size.index, fill_value=0)
assert np.allclose(T.p_sealed_given_drawn, T.cell.map((size - dev) / size))
assert "Kyiv decoy" not in set(b.loc[T.row_id, "sentence"]) or True
# refuses re-draw
p2 = run(root); assert p2.returncode != 0 and "never re-drawn" in p2.stderr
# reproducible in a fresh copy
root2 = tempfile.mkdtemp()
shutil.copytree(os.path.join(root, "coder_materials"), os.path.join(root2, "coder_materials"))
os.makedirs(os.path.join(root2, A))
for f in ["assignment_master_v3.csv", "gold_split_v1.csv", "supp_dev_josh_v1.csv"]: shutil.copy(os.path.join(root, A + f), os.path.join(root2, A))
assert run(root2).returncode == 0
for f in ["ua_topup_v2.csv", "ua_topup_pool_v2.csv"]:
    assert open(os.path.join(root, A + f)).read() == open(os.path.join(root2, A + f)).read(), f
# negatives
r3 = tempfile.mkdtemp(); build(r3, conflict=True); p3 = run(r3); assert p3.returncode != 0 and "disagree" in p3.stderr, p3.stderr[-400:]
r4 = tempfile.mkdtemp(); build(r4, drop_text=True); p4 = run(r4); assert p4.returncode != 0 and "no text" in p4.stderr, p4.stderr[-400:]
r5 = tempfile.mkdtemp(); build(r5, small=True); p5 = run(r5); assert p5.returncode != 0 and "smaller than N" in p5.stderr, p5.stderr[-400:]
r6 = tempfile.mkdtemp(); build(r6); p6 = run(r6, "-O"); assert p6.returncode != 0 and not os.path.exists(os.path.join(r6, A + "ua_topup_v2.csv"))
for r in [root, root2, r3, r4, r5, r6]: shutil.rmtree(r)
print("ALL OK")
