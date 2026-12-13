# Test for admin/extract_funded_post_frame.py (Roar extract for step 22) on a synthetic collab tree.
# Run: python3 tests/test_extract_funded_post_frame.py
import os, sys, subprocess, tempfile, shutil
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "code", "3_human_coding", "admin", "extract_funded_post_frame.py")
FUNDED = ["tim_pool_daily_news", "timcast_irl", "the_culture_war_podcast_with_tim_pool",
          "the_rubin_report", "the_benny_show", "benny_johnson_arena"]

def build(root, drop_show=False):
    W = f"{root}/data/windows/one_sentence"; O = f"{root}/data/label_sheets_fixed/one_sentence"
    os.makedirs(W); os.makedirs(O)
    shows = FUNDED[:5] if drop_show else FUNDED + ["other_show"]
    rows = []
    for k, s in enumerate(shows):
        for d in ["2023-09-30", "2023-10-01", "2024-08-31", "2024-09-01"]:
            fn = f"/x/{s}_{d.replace('-', '')}120000_{k}.txt"
            for i in range(4):
                rows.append(dict(filename=fn, sentence_id=i, sentence=f"{s} {d} s{i}", show=s.title(), date=d))
    C = pd.DataFrame(rows)
    C.to_parquet(f"{W}/corpus.parquet")
    C[C.sentence_id.isin([1, 2])].to_parquet(f"{W}/russia_corpus.parquet")        # topic sentences: ids 1, 2
    old = C[(C.sentence_id == 1)].iloc[:3][["filename", "sentence_id"]]
    old.to_csv(f"{O}/label_old_round.csv", index=False)
    for f in ["icr_batch_200.csv", "icr_supplement_200.csv"]: old.iloc[:0].to_csv(f"{O}/{f}", index=False)
    return C, old

root = tempfile.mkdtemp(); C, old = build(root); out = f"{root}/frame.csv"
p = subprocess.run([sys.executable, SCRIPT, root, out], capture_output=True, text=True); assert p.returncode == 0, p.stderr[-2000:]
F = pd.read_csv(out)
base = lambda f: f.rsplit("/", 1)[-1].replace(".txt", "")
exp = C[C.sentence_id.isin([1, 2]) & C.show.str.lower().isin(FUNDED) & C.date.isin(["2023-10-01", "2024-08-31"])]
assert set(F.uid) == {base(f) + "#" + str(i) for f, i in zip(exp.filename, exp.sentence_id)}, "frame rows wrong (window or shows)"
assert len(F) == 6 * 2 * 2
old_uid = {base(f) + "#" + str(i) for f, i in zip(old.filename, old.sentence_id)}
assert set(F.uid[F.old_sheet == 1]) == old_uid & set(F.uid)
r = F.iloc[0]; i = int(r.sentence_id)
assert r.prev_sentence == r.sentence.replace(f"s{i}", f"s{i - 1}") and r.next_sentence == r.sentence.replace(f"s{i}", f"s{i + 1}")
assert os.path.exists(out + ".sha256")
q = subprocess.run([sys.executable, SCRIPT, root, out], capture_output=True, text=True); assert q.returncode != 0 and "extracted once" in q.stderr
r2 = tempfile.mkdtemp(); build(r2, drop_show=True)
q = subprocess.run([sys.executable, SCRIPT, r2, f"{r2}/frame.csv"], capture_output=True, text=True)
assert q.returncode != 0 and "not found" in q.stderr and not os.path.exists(f"{r2}/frame.csv")
for d in [root, r2]: shutil.rmtree(d)
print("ALL OK")
