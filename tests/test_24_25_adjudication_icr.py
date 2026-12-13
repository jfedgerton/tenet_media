# test_24_25_adjudication_icr.py -- end-to-end test of 24_build_adjudication.py and
# 25_icr_report.py on a full-size FAKE tree.        python3 tests/test_24_25_adjudication_icr.py [parent_dir]
#
# 1. Build the fake tree with tests/test_15 (fresh, test-owned folder), then "release" step 15's
#    output the way step 16 did (student weeks into coder_materials, Jared batches and the
#    assignment master into coder_review).
# 2. Fill every coded file with synthetic codes: a hidden true label per (row, target), each coder
#    reports it with probability 0.85, otherwise a different random stance. Week-1 blanks stay blank
#    and come back filled in week_02; the A1 row (uncodable in Week-1) gets a different code in week_02.
# 3. Check 24 independently: unit counts, disagreements, Week-1-first rule, blind sheet and key,
#    decisions kept on re-run, raw-code change clears a decision, rule required, Jon sample drawn once.
# 4. Check 25: alpha for every family and the gate equals the published `krippendorff` package
#    computed straight from the coded files; CI brackets alpha.
# 5. Negative tests: a code from an unassigned coder and a missing file must make 24 fail.
import sys, os, subprocess, tempfile, glob, shutil, hashlib
import numpy as np, pandas as pd, openpyxl, krippendorff

HERE = os.path.dirname(os.path.abspath(__file__))
S24 = os.path.join(HERE, "..", "code", "3_human_coding", "24_build_adjudication.py")
S25 = os.path.join(HERE, "..", "code", "3_human_coding", "25_icr_report.py")
PARENT = sys.argv[1] if len(sys.argv) > 1 else None
if PARENT: os.makedirs(PARENT, exist_ok=True)
W = tempfile.mkdtemp(prefix="test2425_", dir=PARENT)
print("workdir", W)

# ---- 1. fake tree + release --------------------------------------------------------
p = subprocess.run([sys.executable, os.path.join(HERE, "test_15_rebuild_reduced_design.py"), W], capture_output=True, text=True)
assert p.returncode == 0, p.stdout[-1500:] + p.stderr[-1500:]
T15 = glob.glob(os.path.join(W, "test15_*"))[0]
R, O = os.path.join(T15, "fake"), os.path.join(T15, "out1")
DONE = {"Emily": "week_01_SUBMITTED_by_Emily (1).xlsx", "Josh": "week_01_due_2026-10-02-2.xlsx", "Pam": "week_01_due_2026-10-02.xlsx"}
for s in ["Emily", "Josh", "Pam"]:                      # as step 16: originals out, staged weeks in
    sup = f"{R}/coder_materials/_superseded/old_schedule_nov30/{s}"; os.makedirs(sup)
    for f in glob.glob(f"{R}/coder_materials/{s}/week_*.xlsx"):
        if os.path.basename(f) != DONE[s]: shutil.move(f, sup)
    for f in glob.glob(f"{O}/{s}/*.xlsx"): shutil.copy(f, f"{R}/coder_materials/{s}/")
for f in glob.glob(f"{O}/Jared/*.xlsx"): shutil.copy(f, f"{R}/coder_review/Jared/")
os.makedirs(f"{R}/coder_review/_admin", exist_ok=True)
shutil.copy(f"{O}/_admin/assignment_master_v2.csv", f"{R}/coder_review/_admin/")
M = pd.read_csv(f"{R}/coder_review/_admin/assignment_master_v2.csv").set_index("row_id")
print("[1] fake tree released")

# ---- 2. synthetic codes ----------------------------------------------------------------
rng = np.random.default_rng(123)
ST = ["positive", "neutral", "negative", "unmentioned"]
truth = {}
for r, blk, grp in zip(M.index, M.block, M.grp):
    for t in (["russia", "ukraine"] if blk == "main" else [grp]):
        truth[(r, t)] = ST[rng.choice(4, p=[.15, .15, .1, .6])]
def report(r, t):
    v = truth[(r, t)]
    return v if rng.random() < .85 else rng.choice([x for x in ST if x != v])
W1 = {"Emily": "Emily/week_01_SUBMITTED_by_Emily (1).xlsx", "Josh": "Josh/week_01_due_2026-10-02-2.xlsx", "Pam": "Pam/week_01_due_2026-10-02.xlsx"}
files = [(s, f"coder_materials/{W1[s]}", "main") for s in W1]
for s in ["Emily", "Josh", "Pam"]:
    files += [(s, f, "placebo" if "week_05" in f else "main") for f in
              sorted(os.path.relpath(x, R) for x in glob.glob(f"{R}/coder_materials/{s}/week_0[2-5]_*.xlsx"))]
files += [("Jared", os.path.relpath(x, R), "placebo" if "_D_" in x else "main") for x in sorted(glob.glob(f"{R}/coder_review/Jared/*.xlsx"))]
expected = {}                               # (coder, row, target) -> code that 24 must use
a1_row = None
for coder, rel, sheet in files:
    d = pd.read_excel(f"{R}/{rel}", sheet_name=sheet)
    if sheet == "main":                                     # every 3rd main row names a target (keyword rule), same in every file
        d["sentence"] = [("Putin and Kyiv " + str(x)) if int(str(r)[-4:]) % 3 == 0 else str(x) for r, x in zip(d.row_id, d.sentence)]
    for c in ("stance_russia", "stance_ukraine", "stance"):
        if c in d.columns: d[c] = d[c].astype(object)
    for i, r in enumerate(d.row_id):
        if sheet == "main":
            if "week_01" in rel:
                if pd.isna(d.at[i, "stance_russia"]):
                    if str(d.at[i, "uncodable"]).strip() in ("1", "1.0"):   # A1 row: Week-1 uncodable wins
                        a1_row = r
                        for t in ("russia", "ukraine"): expected[(coder, r, t)] = "uncodable"
                    continue                                                # blank: filled later in week_02
            for t, col in (("russia", "stance_russia"), ("ukraine", "stance_ukraine")):
                v = report(r, t); d.at[i, col] = v
                expected.setdefault((coder, r, t), v)
        else:
            t = M.at[r, "grp"]; v = report(r, t); d.at[i, "stance"] = v; expected.setdefault((coder, r, t), v)
    d.to_excel(f"{R}/{rel}", sheet_name=sheet, index=False)
assert a1_row is not None
print(f"[2] synthetic codes written to {len(files)} files; A1 row {a1_row}")

def run(script):
    return subprocess.run([sys.executable, script, R], capture_output=True, text=True)

# ---- 3. 24 checks ------------------------------------------------------------------------
p = run(S24); assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-3000:]
U = pd.read_csv(f"{R}/coder_review/adjudication/adjudicated_final.csv")
assert len(U) == 2 * (M.block == "main").sum() + (M.block == "placebo").sum() == 15000, len(U)
assert (U.status != "incomplete").all(), U.status.value_counts()
exp_dis = 0
for r, t, c1, c2, a, b in zip(U.row_id, U.target, U.coder1, U.coder2, U.code_1, U.code_2):
    assert a == expected[(c1, r, t)] and b == expected[(c2, r, t)], (r, t, a, b)
    exp_dis += expected[(c1, r, t)] != expected[(c2, r, t)]
assert (U.status == "disagree").sum() == exp_dis
assert set(U.loc[U.row_id == a1_row, "code_1"].tolist() + U.loc[U.row_id == a1_row, "code_2"].tolist()) & {"uncodable"}
print(f"[3a] 15,000 units complete; {exp_dis} disagreements match the files; Week-1-first rule holds (A1 row uncodable)")

SH = f"{R}/coder_review/adjudication/adjudication_sheet.xlsx"
key = pd.read_csv(f"{R}/coder_review/_admin/adjudication_key.csv").set_index(["row_id", "target"])
sheets = {sh: pd.read_excel(SH, sheet_name=sh) for sh in ("main", "placebo")}
assert sum(len(x) for x in sheets.values()) == exp_dis
for sh, x in sheets.items():
    blob = " ".join(str(v) for v in x.values.ravel())
    assert not any(n in blob for n in ["Emily", "Josh", "Pam", "Jared"]), "coder name visible in the blind sheet"
    for r, t, a, b in zip(x.row_id, x.target, x.code_A, x.code_B):
        k = key.loc[(r, t)]
        assert a == expected[(k.coder_A, r, t)] and b == expected[(k.coder_B, r, t)]
p2 = run(S24); assert p2.returncode == 0
assert pd.read_csv(f"{R}/coder_review/_admin/adjudication_key.csv").equals(key.reset_index()), "A/B order changed between runs"
print("[3b] blind sheet has no coder names; key matches; A/B order stable across runs")

def fill(n, with_rule=True):
    wb = openpyxl.load_workbook(SH); ws = wb["main"]
    hdr = [c.value for c in ws[1]]; fi, ri = hdr.index("final_code") + 1, hdr.index("rule") + 1
    for i in range(2, 2 + n):
        ws.cell(row=i, column=fi, value=ws.cell(row=i, column=hdr.index("code_A") + 1).value)
        if with_rule: ws.cell(row=i, column=ri, value="Plain reading (no special rule)")
    wb.save(SH)
fill(10); assert run(S24).returncode == 0
U = pd.read_csv(f"{R}/coder_review/adjudication/adjudicated_final.csv")
assert (U.final_status == "adjudicated").sum() == 10, U.final_status.value_counts()
x = pd.read_excel(SH, sheet_name="main")
r0, t0 = x.row_id[0], x.target[0]
k = key.loc[(r0, t0)]
rel = [f for c, f, s in files if c == k.coder_A and s == "main" and r0 in set(pd.read_excel(f"{R}/{f}", sheet_name="main").row_id)][-1]
d = pd.read_excel(f"{R}/{rel}", sheet_name="main"); col = "stance_russia" if t0 == "russia" else "stance_ukraine"
d[col] = d[col].astype(object)
old = d.loc[d.row_id == r0, col].iloc[0]
d.loc[d.row_id == r0, col] = [v for v in ST if v not in (old, x.code_B[0])][0]
d.to_excel(f"{R}/{rel}", sheet_name="main", index=False)
assert run(S24).returncode == 0
x = pd.read_excel(SH, sheet_name="main").set_index(["row_id", "target"])
assert pd.isna(x.loc[(r0, t0), "final_code"]) and x.loc[(r0, t0), "changed_since_adjudicated"] == 1 \
       and x.loc[(r0, t0), "previous_final_code"] == old
U = pd.read_csv(f"{R}/coder_review/adjudication/adjudicated_final.csv")
assert (U.final_status == "adjudicated").sum() == 9
pr = pd.read_csv(f"{R}/coder_review/adjudication/problems.csv")
assert "raw_code_changed_after_adjudication" in set(pr.kind)
print("[3c] decisions kept on re-run; a raw-code change clears the decision, flags it, keeps the old one")

# rule required: fill everything but leave one final without a rule
wb = openpyxl.load_workbook(SH)
for sh in ("main", "placebo"):
    ws = wb[sh]; hdr = [c.value for c in ws[1]]
    fi, ri, ai = hdr.index("final_code") + 1, hdr.index("rule") + 1, hdr.index("code_A") + 1
    for i in range(2, ws.max_row + 1):
        if ws.cell(row=i, column=fi).value is None: ws.cell(row=i, column=fi, value=ws.cell(row=i, column=ai).value)
        if ws.cell(row=i, column=ri).value is None: ws.cell(row=i, column=ri, value="Other (see notes)")
ws = wb["main"]; ws.cell(row=2, column=[c.value for c in ws[1]].index("rule") + 1).value = None   # cell(value=None) is a no-op
wb.save(SH)
assert run(S24).returncode == 0
U = pd.read_csv(f"{R}/coder_review/adjudication/adjudicated_final.csv")
assert (U.final_status == "pending").sum() == 1
assert "final_code_without_rule" in set(pd.read_csv(f"{R}/coder_review/adjudication/problems.csv").kind)
JON = f"{R}/coder_review/adjudication/jon_audit_sample.xlsx"
assert not os.path.exists(JON), "Jon sample drawn while a row was pending"
wb = openpyxl.load_workbook(SH); ws = wb["main"]; ws.cell(row=2, column=[c.value for c in ws[1]].index("rule") + 1, value="Other (see notes)"); wb.save(SH)
# review round 2 (R1-N1): a copy of 24 that builds Jon's text from the wrong rows must stop before writing either Jon file
JONFILES = [JON, f"{R}/coder_review/_admin/jon_audit_key.csv", f"{R}/coder_review/_admin/jon_audit_drawn.sha256"]
MUT = f"{W}/mut24_misaligned"; shutil.copytree(os.path.dirname(os.path.abspath(S24)), MUT)
src_ = open(f"{MUT}/24_build_adjudication.py").read(); old_ = "        J[k2] = [ctx[r][k2] for r in S.row_id]"
assert src_.count(old_) == 1, "R1-N1 test: the line that builds Jon's text was not found once in 24"
open(f"{MUT}/24_build_adjudication.py", "w").write(src_.replace(old_, "        J[k2] = [ctx[r][k2] for r in S.row_id.tolist()[1:] + S.row_id.tolist()[:1]]"))
p_ = run(f"{MUT}/24_build_adjudication.py")
assert p_.returncode != 0 and "does not show the text of key row" in p_.stderr, p_.stderr[-800:]
assert not any(os.path.exists(f) for f in JONFILES), f"a failed alignment check left Jon files on disk: {[f for f in JONFILES if os.path.exists(f)]}"
# review round 2 (R1-N3): 24's own re-read guard (F1). The shipped 24 runs with a to_excel that rotates the sentence column of
# Jon's file as it is written, so the in-memory check passes but the file on disk is wrong: 24 must stop before the marker and
# say to delete key + sample by hand. Then delete them as told; the real draw below must work.
WRAP = f"{W}/run24_bad_write.py"
open(WRAP, "w").write(f"""import sys, runpy, pandas as pd
_orig = pd.DataFrame.to_excel
def _bad(self, *a, **k):
    if "jon_id" in self.columns:
        self = self.copy(); self["sentence"] = self.sentence.tolist()[1:] + self.sentence.tolist()[:1]
    return _orig(self, *a, **k)
pd.DataFrame.to_excel = _bad
sys.argv = [{os.path.abspath(S24)!r}, {R!r}]
runpy.run_path({os.path.abspath(S24)!r}, run_name="__main__")
""")
p_ = subprocess.run([sys.executable, WRAP], capture_output=True, text=True)
assert p_.returncode != 0 and "after writing; no marker written" in p_.stderr and "by hand" in p_.stderr, p_.stderr[-800:]
assert os.path.exists(JONFILES[0]) and os.path.exists(JONFILES[1]) and not os.path.exists(JONFILES[2]), "24's re-read guard must stop before the marker"
os.remove(JONFILES[0]); os.remove(JONFILES[1])
assert run(S24).returncode == 0
J = pd.read_excel(JON, sheet_name="main")
assert J.jon_id.is_unique and len(J) == 200, len(J)
assert list(J.jon_id) == [f"jon_{i:03d}" for i in range(1, 201)], "jon ids must be opaque and sequential"
assert not set(J.columns) & {"row_id", "code_A", "code_B", "final_code", "rule", "hints", "kw_stratum", "p_incl"}, "Jon's file is not blind"
assert J[["stance_russia", "stance_ukraine"]].isna().all().all() and "sentence" in J.columns
JK = pd.read_csv(f"{R}/coder_review/_admin/jon_audit_key.csv")
assert list(JK.jon_id) == list(J.jon_id) and JK.row_id.is_unique, "key must map jon_id -> row_id in file order"
J["row_id"] = J.jon_id.map(JK.set_index("jon_id").row_id)
assert (M.loc[J.row_id, "block"] == "main").all(), "placebo row in Jon's sample"
# review Dec 12 (F1): each Jon row shows the show, date and sentence of the key's row_id, read straight from the coded files
txt = {}
for c_, rel_, sh_ in files:
    if sh_ != "main": continue
    d_ = pd.read_excel(f"{R}/{rel_}", sheet_name="main")
    for r_, s_, w_, t_ in zip(d_.row_id, d_.show, d_.date, d_.sentence):
        txt.setdefault(r_, set()).add((str(s_), str(w_)[:10], str(t_)))
assert all(len(v) == 1 for v in txt.values()), "coded files disagree on a row's text"
for jid, r_, s_, w_, t_ in zip(J.jon_id, J.row_id, J.show, J.date, J.sentence):
    assert (str(s_), str(w_)[:10], str(t_)) == next(iter(txt[r_])), f"Jon row {jid} does not show the text of key row {r_}"
assert JK[["final_russia", "final_ukraine"]].notna().all().all()
U = pd.read_csv(f"{R}/coder_review/adjudication/adjudicated_final.csv")
named = J.sentence.str.contains("Putin and Kyiv")
assert named.sum() == 150 and (~named).sum() == 50, named.sum()
assert named.iloc[:150].nunique() == 2, "jon_001-150 are all one stratum: jon_id order leaks the stratum (file not shuffled)"   # review Dec 12 (F2)
assert (JK.set_index("row_id").loc[J.row_id[named], "kw_stratum"] == "named").all()
mainrows = sorted(U.loc[U.block == "main", "row_id"].unique())          # all complete in this test
n_named = sum(int(r[-4:]) % 3 == 0 for r in mainrows)
pk = JK.set_index("kw_stratum").p_incl.groupby(level=0).first()
assert abs(pk["named"] - 150 / n_named) < 1e-12 and abs(pk["not_named"] - 50 / (len(mainrows) - n_named)) < 1e-12, pk.to_dict()
for r in JK.row_id[:20]:
    fr = U[(U.row_id == r)].set_index("target").final_code
    assert JK.set_index("row_id").at[r, "final_russia"] == fr["russia"] and JK.set_index("row_id").at[r, "final_ukraine"] == fr["ukraine"]
got = JK.kw_stratum.value_counts()
MARK = f"{R}/coder_review/_admin/jon_audit_drawn.sha256"
assert os.path.exists(MARK), "Jon draw marker missing"
h = hashlib.sha256(open(JON, "rb").read()).hexdigest()
assert run(S24).returncode == 0 and hashlib.sha256(open(JON, "rb").read()).hexdigest() == h, "Jon sample redrawn"
# review Dec 12 (F4): deleting only the marker stops 24; a key that differs from the marker's hash stops 24
mb_ = open(MARK, "rb").read(); os.remove(MARK)
p_ = run(S24); open(MARK, "wb").write(mb_)
assert p_.returncode != 0 and "never redraw" in p_.stderr, "missing Jon draw marker must stop 24"
KP = f"{R}/coder_review/_admin/jon_audit_key.csv"
kb_ = open(KP, "rb").read(); k_ = pd.read_csv(KP); k_.loc[[0, 1], "row_id"] = k_.loc[[1, 0], "row_id"].values; k_.to_csv(KP, index=False)
p_ = run(S24); open(KP, "wb").write(kb_)
assert p_.returncode != 0 and "jon_audit_drawn.sha256" in p_.stderr, "an edited Jon key must stop 24"
assert run(S24).returncode == 0, "restored key and marker must pass"
# end F4
# review round 2 (R1-N2): a marker line that is not "<64 hex chars>  <name>" stops 24 with its own message;
# CRLF line ends and an upper-case hash pass the format check (the upper-case hash then stops at the hash comparison, as before)
for bad_ in [mb_.replace(b"  ", b" "), mb_.replace(b"  ", b"\t"), mb_ + b"\n"]:
    open(MARK, "wb").write(bad_); p_ = run(S24); open(MARK, "wb").write(mb_)
    assert p_.returncode != 0 and "malformed line" in p_.stderr, p_.stderr[-800:]
open(MARK, "wb").write(mb_.replace(b"\n", b"\r\n")); p_ = run(S24); open(MARK, "wb").write(mb_)
assert p_.returncode == 0, "a marker with CRLF line ends must pass: " + p_.stderr[-800:]
up_ = b"".join(l[:64].upper() + l[64:] for l in mb_.splitlines(keepends=True))
open(MARK, "wb").write(up_); p_ = run(S24); open(MARK, "wb").write(mb_)
assert p_.returncode != 0 and "malformed line" not in p_.stderr and "differs from the sha256" in p_.stderr, p_.stderr[-800:]
# review round 2 (R1-N3): Jon codes in his workbook in place; 24 must still run and must leave his file as he saved it
jb0 = open(JON, "rb").read()
wb = openpyxl.load_workbook(JON); ws = wb["main"]; hdr = [c.value for c in ws[1]]
for i in range(2, 12):
    ws.cell(row=i, column=hdr.index("stance_russia") + 1, value="neutral"); ws.cell(row=i, column=hdr.index("stance_ukraine") + 1, value="unmentioned")
ws.cell(row=2, column=hdr.index("notes") + 1, value="coded by Jon"); wb.save(JON)
jb1 = open(JON, "rb").read(); assert jb1 != jb0, "test did not change Jon's workbook"
p_ = run(S24); jb2 = open(JON, "rb").read(); open(JON, "wb").write(jb0)
assert p_.returncode == 0, "Jon coding in his workbook in place must not stop 24: " + p_.stderr[-800:]
assert jb2 == jb1, "24 changed Jon's workbook"
kb = open(f"{R}/coder_review/_admin/jon_audit_key.csv").read(); os.remove(f"{R}/coder_review/_admin/jon_audit_key.csv")
p_ = run(S24); assert p_.returncode != 0 and "never redraw" in p_.stderr, "missing Jon key must stop 24"
open(f"{R}/coder_review/_admin/jon_audit_key.csv", "w").write(kb)
jb = open(JON, "rb").read(); os.remove(JON); os.remove(f"{R}/coder_review/_admin/jon_audit_key.csv")   # review item 9
p_ = run(S24); assert p_.returncode != 0 and "never redraw" in p_.stderr, "deleting both Jon files must not trigger a redraw"
open(JON, "wb").write(jb); open(f"{R}/coder_review/_admin/jon_audit_key.csv", "w").write(kb)
assert run(S24).returncode == 0
print(f"[3d] rule required; Jon sample waits for completion, then 200 sentences {got.to_dict()} drawn once (keyword strata, blind, no hints)")

# ---- 4. 25 checks: alpha vs the krippendorff package, straight from the files ----------------
p = run(S25); assert p.returncode == 0, p.stdout[-2000:] + p.stderr[-3000:]
rep = pd.read_csv(f"{R}/coder_review/icr/icr_report.csv")
num = {c: i for i, c in enumerate(["positive", "neutral", "negative", "unmentioned", "uncodable"])}
U = pd.read_csv(f"{R}/coder_review/adjudication/adjudicated_final.csv")
for f in ["russia", "ukraine", "placebo"]:
    sub = U[(np.where(U.block == "placebo", "placebo", U.target)) == f]
    data = np.array([[num[a] for a in sub.code_1], [num[b] for b in sub.code_2]], dtype=float)
    ref = krippendorff.alpha(reliability_data=data, level_of_measurement="nominal", value_domain=list(range(5)))
    ours = rep[(rep.scope == "overall") & (rep.target == f)].iloc[0]
    assert abs(ours.alpha - ref) < 1e-9, (f, ours.alpha, ref)
    assert ours.ci_lo <= ours.alpha <= ours.ci_hi
    assert ours.n_units == len(sub)
# raw codes in adjudicated_final must equal the file codes (the edited one included)
chg = {(r0, t0)}
for r, t, c1, c2, a, b in zip(U.row_id, U.target, U.coder1, U.coder2, U.code_1, U.code_2):
    if (r, t) in chg: continue
    assert a == expected[(c1, r, t)] and b == expected[(c2, r, t)]
g = rep[rep.scope == "gate"].iloc[0]
mm = U[U.block == "main"]
def gl(x, y): return None if "uncodable" in (x, y) else (0 if (x in ST[:3] or y in ST[:3]) else 1)
g1, g2 = [], []
for r, sub in mm.groupby("row_id"):
    s = sub.set_index("target")
    a, b = gl(s.at["russia", "code_1"], s.at["ukraine", "code_1"]), gl(s.at["russia", "code_2"], s.at["ukraine", "code_2"])
    if a is not None and b is not None: g1.append(a); g2.append(b)
ref = krippendorff.alpha(reliability_data=np.array([g1, g2], dtype=float), level_of_measurement="nominal")
assert abs(g.alpha - ref) < 1e-9 and g.n_units == len(g1), (g.alpha, ref, g.n_units, len(g1))
assert os.path.exists(f"{R}/coder_review/icr/icr_summary.md")
print(f"[4] 25 alpha equals the krippendorff package for russia, ukraine, placebo and the gate "
      f"(russia {rep[(rep.scope=='overall')&(rep.target=='russia')].alpha.iloc[0]:.3f}); CIs bracket alpha")

# ---- 4b. review Dec 12 (F3): 25's own RNG per breakdown, literal "NA" read, blank grp stops 25 ----------
def run25(tag, df, *flags):
    root = f"{W}/r25_{tag}"; os.makedirs(f"{root}/coder_review/adjudication")
    df.to_csv(f"{root}/coder_review/adjudication/adjudicated_final.csv", index=False)
    p = subprocess.run([sys.executable, *flags, S25, root], capture_output=True, text=True)
    rp = pd.read_csv(f"{root}/coder_review/icr/icr_report.csv", keep_default_na=False, na_values=[""]) if p.returncode == 0 else None
    return p, rp
U0 = pd.read_csv(f"{R}/coder_review/adjudication/adjudicated_final.csv", keep_default_na=False, na_values=[""])
rep0 = pd.read_csv(f"{R}/coder_review/icr/icr_report.csv", keep_default_na=False, na_values=[""])
HEAD = ["overall", "placebo_entity", "stratum", "pair", "gate", "gate_stratum", "gate_pair"]
# (a) adding supp_dev and top-up units (new row_ids) must leave every headline and gate row unchanged
ext = U0[(U0.block == "main") & U0.status.isin(["agreed", "disagree"])].head(120).copy()
ext["row_id"] = ["x_" + r for r in ext.row_id]; ext["set"] = ["supp_dev"] * 60 + ["topup"] * 60
p_, rx = run25("supp_topup", pd.concat([U0, ext], ignore_index=True)); assert p_.returncode == 0, p_.stderr[-1500:]
assert {"supp_dev", "topup"} <= set(rx.scope), "supp_dev / top-up scopes not reported"
a_ = rep0[rep0.scope.isin(HEAD)].reset_index(drop=True); b_ = rx[rx.scope.isin(HEAD)].reset_index(drop=True)
assert a_[["scope", "group", "target"]].equals(b_[["scope", "group", "target"]]), "headline rows differ in labels"
for c_ in ["n_units", "alpha", "ci_lo", "ci_hi"]:
    assert ((a_[c_] == b_[c_]) | (a_[c_].isna() & b_[c_].isna())).all(), f"headline/gate {c_} changed when supp_dev / top-up units were added"
# (b) a main stratum literally named "NA" stays a stratum (not read as missing)
unc = set(U0.row_id[(U0.code_1 == "uncodable") | (U0.code_2 == "uncodable")])
one = [r for r in U0.loc[U0.block == "main", "row_id"] if r not in unc][0]
Un = U0.copy(); Un.loc[Un.row_id == one, "grp"] = "NA"
p_, rn = run25("grp_NA", Un); assert p_.returncode == 0, p_.stderr[-1500:]
assert "NA" in set(rn.loc[rn.scope == "stratum", "group"]) and "NA" in set(rn.loc[rn.scope == "gate_stratum", "group"]), "stratum 'NA' lost"
assert rn.loc[rn.scope == "gate", "n_units"].iloc[0] == rep0.loc[rep0.scope == "gate", "n_units"].iloc[0], "gate lost the 'NA' sentence"
# (c) a blank grp on a main unit stops 25
Ub = U0.copy(); Ub.loc[Ub.row_id == one, "grp"] = ""
p_, _ = run25("grp_blank", Ub); assert p_.returncode != 0 and "blank grp" in p_.stderr, p_.stderr[-800:]
print("[4b] headline and gate rows unchanged with supp_dev / top-up units; stratum 'NA' kept; blank grp stops 25")
# review Dec 12 (F7): 25 refuses python -O (its safety checks are asserts)
p_ = subprocess.run([sys.executable, "-O", S25, R], capture_output=True, text=True)
assert p_.returncode != 0 and "without -O" in p_.stderr, "25 must refuse python -O"
print("[4c] 25 refuses python -O")
# review Dec 12 (F8): a complete unit with a blank or unknown set stops 25 (it would drop out of every scope)
Us = U0.copy(); Us.loc[Us.row_id == one, "set"] = ""
p_, _ = run25("set_blank", Us); assert p_.returncode != 0 and "unknown set" in p_.stderr, p_.stderr[-800:]
print("[4d] blank set stops 25")

# ---- 5. negative tests ----------------------------------------------------------------------------
rel = f"coder_materials/Emily/week_02_due_2026-12-04.xlsx"
keep = open(f"{R}/{rel}", "rb").read()
d = pd.read_excel(f"{R}/{rel}", sheet_name="main")
foreign = [r for r in M.index if M.at[r, "block"] == "main" and "Emily" not in (M.at[r, "coder1"], M.at[r, "coder2"])][0]
d.loc[len(d)] = d.iloc[0]; d.at[len(d) - 1, "row_id"] = foreign
d.to_excel(f"{R}/{rel}", sheet_name="main", index=False)
p = run(S24); open(f"{R}/{rel}", "wb").write(keep)
assert p.returncode != 0 and "is not assigned to it" in p.stderr, p.stderr[-800:]
os.rename(f"{R}/{rel}", f"{R}/{rel}.moved")
p = run(S24); os.rename(f"{R}/{rel}.moved", f"{R}/{rel}")
assert p.returncode != 0 and "missing coded file" in p.stderr, p.stderr[-800:]
print("[5] negative tests fail for the right reason: unassigned coder; missing file")
print("ALL TESTS PASSED")
