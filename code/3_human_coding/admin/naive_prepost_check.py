###############################################################################
# naive_prepost_check.py -- NAIVE pre/post and difference-in-differences on the human-coded gold
# labels (exploratory sanity check only; Dec 4, 2026). Not an estimate of any population quantity:
#   - unweighted (ignores stratum sampling probabilities; union rows dominate the mentioned rows)
#   - label = final code if agreed/adjudicated, else the one existing code (mostly single-coded so far)
#   - sentence-level SEs (ignores clustering by show and episode, so SEs are too small)
#   - treated = the six funded feeds (Benny Johnson x2, Tim Pool x3, Rubin); period from gold_split_v1
# Usage: python3 naive_prepost_check.py <podcast_analysis_root>   (reads step 17/19c outputs; writes nothing)
###############################################################################
import sys, os
import numpy as np, pandas as pd
R = sys.argv[1]
U = pd.read_csv(f"{R}/coder_review/adjudication/adjudicated_final.csv")
S = pd.read_csv(f"{R}/coder_review/_admin/gold_split_v1.csv")[["row_id", "period", "stratum"]]
W1 = ["coder_materials/Emily/week_01_SUBMITTED_by_Emily (1).xlsx", "coder_materials/Josh/week_01_due_2026-10-02-2.xlsx",
      "coder_materials/Pam/week_01_due_2026-10-02.xlsx"]
W = pd.concat([pd.read_excel(f"{R}/{f}", sheet_name="main")[["row_id", "show"]] for f in W1]).drop_duplicates("row_id")
G = U[U.set == "gold"].merge(S, on="row_id").merge(W, on="row_id", how="left")
assert G.show.notna().all() and G.period.notna().all()
def best(r):
    if r.final_status in ("agreed", "adjudicated"): return r.final_code
    v = [x for x in (r.code_1, r.code_2) if isinstance(x, str)]
    return v[0] if len(v) == 1 else None                   # pending disagreements dropped
G["label"] = G.apply(best, axis=1)
G = G[G.label.notna() & (G.label != "uncodable")]
TRE = ["benny_johnson_arena", "the_benny_show", "the_culture_war_podcast_with_tim_pool", "tim_pool_daily_news",
       "timcast_irl", "the_rubin_report"]
G["treated"] = G.show.isin(TRE)
G["pos"] = (G.label == "positive").astype(int); G["neg"] = (G.label == "negative").astype(int)
G["ment"] = (G.label != "unmentioned").astype(int); G["net"] = G.pos - G.neg
def cell(d, y):
    n = len(d); return (d[y].mean(), d[y].std(ddof=1) / np.sqrt(n) if n > 1 else np.nan, n)
rows = []
for scope, base in [("all gold (unweighted)", G), ("mentioned only", G[G.ment == 1])]:
    for tgt in ["russia", "ukraine"]:
        b = base[base.target == tgt]
        for y in (["ment"] if scope.startswith("all") else []) + ["pos", "neg", "net"]:
            e = {(t, p): cell(b[(b.treated == t) & (b.period == p)], y) for t in (True, False) for p in ("pre", "post")}
            dT, dC = e[(True, "post")][0] - e[(True, "pre")][0], e[(False, "post")][0] - e[(False, "pre")][0]
            se = np.sqrt(sum(e[k][1] ** 2 for k in e))
            rows.append(dict(scope=scope, target=tgt, outcome=y,
                             **{f"{'T' if t else 'C'}_{p}": f"{e[(t, p)][0]:.3f} (n={e[(t, p)][2]})" for t in (True, False) for p in ("pre", "post")},
                             T_change=round(dT, 3), C_change=round(dC, 3), DiD=round(dT - dC, 3), DiD_se_naive=round(se, 3)))
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
print(pd.DataFrame(rows).to_string(index=False))
print("label basis:", G.final_status.value_counts().to_dict())

# ---- combined side (Dec 4): pro-Russia side = Russia positive OR Ukraine negative; pro-Ukraine side =
# Russia negative OR Ukraine positive. One row per sentence; sentences missing either target's label dropped.
w = G.pivot_table(index=["row_id", "treated", "period"], columns="target", values="label", aggfunc="first").dropna().reset_index()
w["pro_ru"] = ((w.russia == "positive") | (w.ukraine == "negative")).astype(int)
w["pro_ua"] = ((w.russia == "negative") | (w.ukraine == "positive")).astype(int)
w["side_net"] = w.pro_ru - w.pro_ua
w["ment"] = ((w.russia != "unmentioned") | (w.ukraine != "unmentioned")).astype(int)
rows = []
for scope, base in [("all gold (unweighted)", w), ("mentions either target", w[w.ment == 1])]:
    for y in ["pro_ru", "pro_ua", "side_net"]:
        e = {(t, p): cell(base[(base.treated == t) & (base.period == p)], y) for t in (True, False) for p in ("pre", "post")}
        dT, dC = e[(True, "post")][0] - e[(True, "pre")][0], e[(False, "post")][0] - e[(False, "pre")][0]
        se = np.sqrt(sum(e[k][1] ** 2 for k in e))
        rows.append(dict(scope=scope, outcome=y,
                         **{f"{'T' if t else 'C'}_{p}": f"{e[(t, p)][0]:.3f} (n={e[(t, p)][2]})" for t in (True, False) for p in ("pre", "post")},
                         T_change=round(dT, 3), C_change=round(dC, 3), DiD=round(dT - dC, 3), DiD_se_naive=round(se, 3)))
print("\nCOMBINED SIDE (pro-Russia = RU positive or UA negative; pro-Ukraine = RU negative or UA positive)")
print(pd.DataFrame(rows).to_string(index=False))
print("sentences with both pro-Russia and pro-Ukraine codes:", int((w.pro_ru & w.pro_ua).sum()))
