###############################################################################
# admin/extract_funded_post_frame.py -- Roar extract for step 22 (decided Dec 12, 2026). PI: Jared Edgerton, PSU.
# Deterministic (no randomness). Writes the sampling FRAME for the funded-post top-up; step 22 draws from it.
#
# Frame = every sentence in russia_corpus.parquet (the union of Russia/Ukraine topics, the same frame as step 10's
# union draw) that is (a) from a funded show, (b) dated 2023-10-01 <= date < 2024-09-01 (post period; step 10's
# window ends 2024-09-01), with prev/next sentences from corpus.parquet (same lookup as step 10).
# Each row also gets old_sheet = 1 if its uid is in step 10's exclusion files (sentences coded in earlier rounds
# under the old codebook); step 22 drops those (inclusion probability 0, disclosed) and the 8,000 design rows.
#
# Usage (Roar): python extract_funded_post_frame.py <collab_root> <out_csv>
# Job file: code/slurm/22_extract_funded_post_frame.sbatch. Test: tests/test_22_draw_topup2.py (extract part).
###############################################################################
import sys, os, glob, hashlib
if not __debug__: raise SystemExit("run without -O: every safety check in this script is an assert")
import pandas as pd
import pyarrow.dataset as ds

P, OUT = sys.argv[1], sys.argv[2]
assert not os.path.exists(OUT) and not os.path.exists(OUT + ".sha256"), f"{OUT} exists; the frame is extracted once"
W = P + "/data/windows/one_sentence"
O = P + "/data/label_sheets_fixed/one_sentence"
FUNDED = {"tim_pool_daily_news", "timcast_irl", "the_culture_war_podcast_with_tim_pool",
          "the_rubin_report", "the_benny_show", "benny_johnson_arena"}
CUT, END = pd.Timestamp("2023-10-01"), pd.Timestamp("2024-09-01")
def base(f): return str(f).rsplit("/", 1)[-1].replace(".txt", "")

rc = pd.read_parquet(W + "/russia_corpus.parquet")
n_rc = len(rc)
rc["uid"] = rc["filename"].map(base).astype(str) + "#" + rc["sentence_id"].astype(int).astype(str)
assert rc.uid.is_unique, "duplicate uid in russia_corpus"
rc["show_slug"] = rc["filename"].map(base).str.replace(r"_\d{8,}.*$", "", regex=True)
dt = pd.to_datetime(rc["date"], errors="coerce")
print("corpus", n_rc, "bad dates", int(dt.isna().sum()), flush=True)
found = set(rc.show_slug) & FUNDED
assert found == FUNDED, f"funded show slugs not found in russia_corpus: {sorted(FUNDED - found)}"
F = rc[rc.show_slug.isin(FUNDED) & (dt >= CUT) & (dt < END)].copy()
F["date"] = pd.to_datetime(F["date"]).dt.strftime("%Y-%m-%d")
print("funded-post frame", len(F), flush=True)
print(F.groupby(["show_slug", "show"]).size().to_string(), flush=True)
assert len(F) > 0

# old-codebook sheets: the same exclusion files step 10 used (no as-of cut)
ICR = [O + "/icr_batch_200.csv", O + "/icr_supplement_200.csv"]
ICR = [f if os.path.exists(f) else f.replace("/one_sentence/", "/archive_pre_twostage/") for f in ICR]
EXF = sorted(glob.glob(P + "/data/label_sheets*/one_sentence/label_*.csv")) + ICR
assert all(os.path.exists(f) for f in EXF), [f for f in EXF if not os.path.exists(f)]
ex = set()
for f in EXF:
    d = pd.read_csv(f)
    if "filename" in d.columns and "sentence_id" in d.columns:
        ex.update((d["filename"].map(base).astype(str) + "#" + d["sentence_id"].astype(int).astype(str)).tolist())
F["old_sheet"] = F.uid.isin(ex).astype(int)
print("exclusion files", len(EXF), "uids", len(ex), "frame rows in old sheets", int(F.old_sheet.sum()), flush=True)

# neighbors (same lookup as step 10)
flist = list(set(F["filename"].astype(str)))
tb = ds.dataset(W + "/corpus.parquet").to_table(columns=["filename", "sentence_id", "sentence"],
                                                filter=ds.field("filename").isin(flist)).to_pandas()
lut = {(f, int(i)): t for f, i, t in zip(tb.filename.astype(str), tb.sentence_id, tb.sentence)}
bad = sum(1 for f, i, t in zip(F.filename.astype(str), F.sentence_id, F.sentence) if lut.get((f, int(i))) != t)
assert bad == 0, f"{bad} frame sentences do not match corpus.parquet"
F["prev_sentence"] = [lut.get((f, int(i) - 1), "") for f, i in zip(F.filename.astype(str), F.sentence_id)]
F["next_sentence"] = [lut.get((f, int(i) + 1), "") for f, i in zip(F.filename.astype(str), F.sentence_id)]
low = F["sentence"].astype(str).str.lower()
F["kw_russia"] = low.str.contains("russia|putin|kremlin|moscow").astype(int)        # step 10's flags
F["kw_ukraine"] = low.str.contains("ukrain|zelensk|kyiv|kiev|donbas").astype(int)

keep = ["uid", "show_slug", "show", "date", "prev_sentence", "sentence", "next_sentence", "kw_russia", "kw_ukraine",
        "old_sheet", "filename", "sentence_id"]
F = F[keep].sort_values("uid").reset_index(drop=True)
with open(OUT, "x", newline="") as fh: F.to_csv(fh, index=False)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
with open(OUT + ".sha256", "x") as fh:
    for p in [W + "/russia_corpus.parquet", OUT]: fh.write(f"{sha(p)}  {p}\n")
print("WROTE", OUT, len(F), "rows; old_sheet", int(F.old_sheet.sum()), flush=True)
