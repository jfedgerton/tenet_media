# Test for 19b_release_gold.py on a synthetic tree. Run: python3 tests/test_19b_release_gold.py
import os, sys, subprocess, tempfile, shutil, glob, hashlib
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.abspath(os.path.join(HERE, "..", "code", "3_human_coding", "19b_release_gold.py"))
S = ["Emily", "Josh", "Pam"]
GOLD = "gold_01_due_2026-12-14.xlsx"
HOLD = ["week_02_due_2026-12-04.xlsx", "week_03_due_2026-12-11.xlsx", "week_04_due_2026-12-18.xlsx", "week_05_due_2027-01-08.xlsx"]
CODE = ["stance_russia", "stance_ukraine", "historical", "uncodable", "confidence", "notes"]
def md5(p): return hashlib.md5(open(p, "rb").read()).hexdigest()

def build(dup=False):
    R = tempfile.mkdtemp(); ST = os.path.join(R, "coder_review/_staging")
    rows = []
    for k, s in enumerate(S):
        os.makedirs(f"{R}/coder_materials/{s}"); os.makedirs(f"{ST}/{s}", exist_ok=True)
        for j, f in enumerate(HOLD):
            d = pd.DataFrame({"row_id": [f"w{k}{j}_{i}" for i in range(5)], "stance_russia": ["neutral", None, None, None, None],
                              "stance_ukraine": [None, "neutral", None, None, None]})
            d.to_excel(f"{R}/coder_materials/{s}/{f}", index=False)
        ids = [f"g{k}_{i}" for i in range(6)]
        g = pd.DataFrame({"row_id": ids, **{c: [None] * 6 for c in CODE}})
        if dup and s == "Josh": g = pd.concat([g, g.iloc[[0]]])
        g.to_excel(f"{ST}/{s}/{GOLD}", sheet_name="main", index=False)
        rows += [dict(row_id=i, status="SS_gold", coder2=s) for i in ids]
    for f in ["coding_hints_reference.md", "coding_hints_reference.docx", "coding_hints_reference.pdf"]:
        open(f"{ST}/{f}", "w").write("ref " + f)
    os.makedirs(f"{ST}/_admin"); os.makedirs(f"{R}/coder_review/_admin", exist_ok=True)
    pd.DataFrame(rows + [dict(row_id="x1", status="SJ_new", coder2="Jared")]).to_csv(f"{ST}/_admin/assignment_master_v3.csv", index=False)
    return R, ST

def run(R, ST, *a): return subprocess.run([sys.executable, SCRIPT, R, ST, *a], capture_output=True, text=True)
def tree(R): return {os.path.relpath(p, R): md5(p) for p in glob.glob(f"{R}/**/*", recursive=True) if os.path.isfile(p)}
LOG = "coder_review/_admin/release_log_gold_dec.txt"

# 1. dry run changes nothing
R, ST = build(); before = tree(R)
p = run(R, ST); assert p.returncode == 0 and "DRY RUN" in p.stdout, p.stderr; assert tree(R) == before
assert "(1 coded rows kept)" in p.stdout.replace("  ", " ") or "coded rows kept" in p.stdout   # counts either target
# 2. real run: everything moved/copied with identical bytes, log complete
p = run(R, ST, "--go"); assert p.returncode == 0, p.stderr
after = tree(R)
for s in S:
    for f in HOLD:
        assert f"coder_materials/{s}/{f}" not in after and after[f"coder_materials/{s}/_on_hold/{f}"] == before[f"coder_materials/{s}/{f}"]
    assert after[f"coder_materials/{s}/{GOLD}"] == before[f"coder_review/_staging/{s}/{GOLD}"]
log = open(f"{R}/{LOG}").read()
assert log.count("PLAN ") == 19 and sum(l.startswith(("MOVE", "COPY")) for l in log.splitlines()) == 19 and "ALL ACTIONS OK" in log
assert "n=2" in log                                                            # 2 coded rows (one per target) counted
# 3. a second --go is refused (log exists); --resume verifies and does nothing
p = run(R, ST, "--go"); assert p.returncode != 0 and "--resume" in p.stderr
p = run(R, ST, "--go", "--resume"); assert p.returncode == 0 and tree(R) == {**after, LOG: md5(f"{R}/{LOG}")}, p.stderr
# 4. resume refuses if a done file was changed afterwards
open(f"{R}/coder_materials/coding_hints_reference.md", "a").write("edit")
p = run(R, ST, "--resume"); assert p.returncode != 0 and "changed or missing" in p.stderr
shutil.rmtree(R)

# 5. destination already exists -> refused before anything changes
R, ST = build(); open(f"{R}/coder_materials/coding_hints_reference.pdf", "w").write("old"); before = tree(R)
p = run(R, ST, "--go"); assert p.returncode != 0 and "destination exists" in p.stderr and tree(R) == before
shutil.rmtree(R)

# 6. duplicate row in a staged gold file -> refused
R, ST = build(dup=True); before = tree(R)
p = run(R, ST, "--go"); assert p.returncode != 0 and "duplicate" in p.stderr and tree(R) == before
shutil.rmtree(R)

# 7. failure midway (2nd copy raises) -> partial state is logged; --resume finishes it
R, ST = build()
inject = ("import shutil, runpy, sys\n_c = shutil.copyfileobj; n = [0]\n"
          "def boom(a, b, *k):\n    n[0] += 1\n    if n[0] == 2: raise OSError('injected')\n    return _c(a, b, *k)\n"
          f"shutil.copyfileobj = boom\nsys.argv = ['19b', {R!r}, {ST!r}, '--go']\nrunpy.run_path({SCRIPT!r}, run_name='__main__')\n")
p = subprocess.run([sys.executable, "-c", inject], capture_output=True, text=True); assert p.returncode != 0 and "injected" in p.stderr
log = open(f"{R}/{LOG}").read(); assert log.count("PLAN ") == 19 and "ALL ACTIONS OK" not in log
ndone = sum(l.startswith(("MOVE", "COPY")) for l in log.splitlines()); assert 0 < ndone < 19, ndone
# the failed copy left an empty partial destination; resume must refuse until it is removed (never overwrite)
partial = f"{R}/coder_materials/Josh/{GOLD}"
p = run(R, ST, "--go", "--resume"); assert p.returncode != 0 and "destination exists" in p.stderr
os.remove(partial)
p = run(R, ST, "--go", "--resume"); assert p.returncode == 0, p.stderr
assert "ALL ACTIONS OK" in open(f"{R}/{LOG}").read()
shutil.rmtree(R)

# 8. -O refused
R, ST = build()
p = subprocess.run([sys.executable, "-O", SCRIPT, R, ST, "--go"], capture_output=True, text=True); assert p.returncode != 0 and "without -O" in p.stderr + p.stdout
shutil.rmtree(R)
print("ALL OK")
