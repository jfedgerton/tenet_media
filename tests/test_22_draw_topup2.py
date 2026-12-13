# Test for 22_draw_topup2.py on a synthetic tree (seed 123). Run: python3 tests/test_22_draw_topup2.py
import os, sys, subprocess, tempfile, shutil, hashlib
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "22_draw_topup2.py")
A = "coder_review/_admin/"
FUNDED = ["tim_pool_daily_news", "timcast_irl", "the_culture_war_podcast_with_tim_pool",
          "the_rubin_report", "the_benny_show", "benny_johnson_arena"]
WEEK1 = {"Emily": "coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx",
         "Josh": "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
         "Pam": "coder_materials/Pam/week_01_due_2026-10-02.xlsx"}

def build(root, bad_show=False, drop_design_row=False, no_main=False, small_pool=False):
    rng = np.random.default_rng(123)
    n = 8000
    ids = [f"rc_{i:04d}" for i in range(n)]
    shows = rng.choice(FUNDED + ["other_show_a", "other_show_b"], n)
    days = rng.choice(["20230115", "20231105", "20240310", "20240915"], n)
    uid = [f"{s}_{d}120000_{i}#{i % 50}" for i, (s, d) in enumerate(zip(shows, days))]
    grp = rng.choice(["union", "nonunion_random", "hard_negative"], n, p=[.5, .35, .15])
    block = np.where(np.arange(n) >= 7000, "placebo", "main")
    M = pd.DataFrame({"row_id": ids, "block": block, "grp": grp, "uid": uid, "status": "SJ_new"})
    gold = ids[:1856]
    M.loc[M.row_id.isin(gold), "status"] = "SJ_week1"
    os.makedirs(os.path.join(root, A), exist_ok=True)
    M.to_csv(os.path.join(root, A, "assignment_master_v3.csv"), index=False)
    pd.DataFrame({"row_id": gold, "fold": "sealed"}).to_csv(os.path.join(root, A, "gold_split_v1.csv"), index=False)
    pd.DataFrame({"row_id": ids[3000:3300]}).to_csv(os.path.join(root, A, "ua_topup_v2.csv"), index=False)
    pd.DataFrame({"row_id": ids[3300:3574]}).to_csv(os.path.join(root, A, "supp_dev_josh_v1.csv"), index=False)
    # Week-1 files: 667 rows each from rows 0..2000 (gold) and 2000..2100 (not gold); some blanks in both
    w1 = {"Emily": ids[0:620] + ids[2000:2047], "Josh": ids[620:1287], "Pam": ids[1287:1900] + ids[2047:2101]}
    blanks_expected = set()
    for s, rows in w1.items():
        d = pd.DataFrame({"row_id": rows})
        mm = M.set_index("row_id").loc[rows]
        d["stratum"] = mm.grp.values; d["show"] = [u.split("_2")[0] for u in mm.uid]
        d["date"] = pd.to_datetime([u.rsplit("_", 2)[-2][:8] for u in mm.uid]).strftime("%Y-%m-%d")
        d["prev_sentence"], d["sentence"], d["next_sentence"] = "p", [f"s {r}" for r in rows], "n"
        d["stance_russia"], d["stance_ukraine"], d["uncodable"] = "neutral", "unmentioned", np.nan
        blank_idx = list(range(0, len(d), 23))                       # blanks among gold and non-gold rows
        d.loc[blank_idx, ["stance_russia", "stance_ukraine"]] = np.nan
        for j in ([625] if s == "Emily" else [620] if s == "Pam" else []):          # non-gold, uncodable only: NOT blank
            assert j % 23 != 0 and d.row_id[j] not in set(gold)
            d.loc[j, ["stance_russia", "stance_ukraine"]] = np.nan; d.loc[j, "uncodable"] = 1
        blanks_expected |= {r for r in d.row_id[blank_idx] if r not in set(gold)}
        f = os.path.join(root, WEEK1[s]); os.makedirs(os.path.dirname(f), exist_ok=True)
        with pd.ExcelWriter(f) as xw:
            pd.DataFrame({"x": [1]}).to_excel(xw, sheet_name="info", index=False)          # info FIRST
            if not no_main or s != "Pam": d.to_excel(xw, sheet_name="main", index=False)
    # frame: design funded-post union rows + 600 non-design sentences (some old-codebook)
    dts = pd.to_datetime(M.uid.str.extract(r"_(\d{8})")[0])
    dfp = M[(M.block == "main") & (M.grp == "union") & M.uid.str.replace(r"_\d{8,}.*$", "", regex=True).isin(FUNDED)
            & (dts >= "2023-10-01") & (dts < "2024-09-01")]
    k = 60 if small_pool else 600
    extra = [f"{FUNDED[i % 6]}_20240{1 + i % 8}15090000_{9000 + i}#{i}" for i in range(k)]
    fr = pd.DataFrame({"uid": list(dfp.uid) + extra})
    fr["show_slug"] = fr.uid.str.replace(r"_\d{8,}.*$", "", regex=True)
    fr["show"] = fr.show_slug.str.title()
    fr["date"] = pd.to_datetime(fr.uid.str.extract(r"_(\d{8})")[0]).dt.strftime("%Y-%m-%d")
    fr["prev_sentence"], fr["sentence"], fr["next_sentence"] = "p", "Putin said", "n"
    fr["kw_russia"], fr["kw_ukraine"] = 1, 0
    fr["old_sheet"] = [1 if (u in extra and int(u.split("_")[-1].split("#")[0]) % 10 == 0) else 0 for u in fr.uid]
    fr["filename"], fr["sentence_id"] = fr.uid.str.split("#").str[0], fr.uid.str.split("#").str[1]
    if drop_design_row: fr = fr[fr.uid != dfp.uid.iloc[0]]
    if bad_show: fr.loc[fr.index[-1], "show_slug"] = "other_show_a"
    fr = fr.sort_values("uid")
    fp = os.path.join(root, A, "funded_post_frame_v1.csv"); fr.to_csv(fp, index=False)
    h = hashlib.sha256(open(fp, "rb").read()).hexdigest()
    open(fp + ".sha256", "w").write(f"aaaa  /roar/russia_corpus.parquet\n{h}  /roar/out/funded_post_frame_v1.csv\n")
    pool_expected = set(extra) - set(fr.uid[fr.old_sheet == 1])
    return M, set(dfp.uid), pool_expected, blanks_expected

def run(root, *flags): return subprocess.run([sys.executable, *flags, SCRIPT, root], capture_output=True, text=True)

root = tempfile.mkdtemp(); M, DFP, POOL, BLANKS = build(root)
p = run(root); assert p.returncode == 0, p.stderr[-3000:]
T = pd.read_csv(os.path.join(root, A, "topup2_v1.csv")); P = pd.read_csv(os.path.join(root, A, "topup2_fp_pool_v1.csv"))
a, b = T[T.source == "funded_post_draw"], T[T.source == "week1_blank"]
# Part A
assert set(P.uid) == POOL, (len(P), len(POOL))
assert not set(P.uid) & set(M.uid), "design row in the funded-post pool"
assert len(a) == 80 and a.uid.is_unique and set(a.uid) <= POOL and set(a.uid) == set(P.uid[P.drawn])
assert np.allclose(a.p_drawn, 80 / len(POOL)) and np.allclose(P.p_drawn, 80 / len(POOL))
assert list(a.row_id) == [f"fp_{i:04d}" for i in range(80)] and list(a.uid) == sorted(a.uid)
assert (a.fold == "dev").sum() == round(80 * 400 / 1856) and np.allclose(a.p_sealed_given_drawn, 1 - 17 / 80)
assert (a.period == "post").all() and (a.stratum == "funded_post_union").all()
# Part B
assert set(b.row_id) == BLANKS, (sorted(set(b.row_id) ^ BLANKS)[:5])
assert (b.p_drawn == 1).all() and (b.fold == "dev").sum() == round(len(BLANKS) * 400 / 1856)
mi = M.set_index("row_id")
assert (b.uid.values == mi.loc[b.row_id, "uid"].values).all()
assert set(b.sentence) == {f"s {r}" for r in b.row_id}, "Week-1 blank text not carried"
exp_period = np.where(pd.to_datetime(b.date) >= "2023-10-01", "post", "pre")
assert (b.period.values == exp_period).all()
size = b.cell.value_counts(); dev = b[b.fold == "dev"].cell.value_counts().reindex(size.index, fill_value=0)
assert np.allclose(b.p_sealed_given_drawn, b.cell.map((size - dev) / size))
# refuses re-draw; reproducible in a fresh tree
p2 = run(root); assert p2.returncode != 0 and "never re-drawn" in p2.stderr
root2 = tempfile.mkdtemp(); build(root2); assert run(root2).returncode == 0
for f in ["topup2_v1.csv", "topup2_fp_pool_v1.csv"]:
    assert open(os.path.join(root, A, f)).read() == open(os.path.join(root2, A, f)).read(), f
# negatives (each must fail for the right reason, writing nothing)
def neg(msg, *flags, **kw):
    r = tempfile.mkdtemp(); build(r, **kw); q = run(r, *flags)
    assert q.returncode != 0 and msg in q.stderr, (msg, q.stderr[-500:])
    assert not os.path.exists(os.path.join(r, A, "topup2_v1.csv")); shutil.rmtree(r)
neg("non-funded show", bad_show=True)
neg("missing from the frame", drop_design_row=True)
neg("no 'main' sheet", no_main=True)
neg("smaller than N", small_pool=True)
neg("run without -O", "-O")
r = tempfile.mkdtemp(); build(r); open(os.path.join(r, A, "funded_post_frame_v1.csv"), "a").write("x\n")
q = run(r); assert q.returncode != 0 and "does not match the hash" in q.stderr; shutil.rmtree(r)
for d in [root, root2]: shutil.rmtree(d)
print(f"ALL OK (pool {len(POOL)}, drawn 80, Week-1 blanks {len(BLANKS)})")
