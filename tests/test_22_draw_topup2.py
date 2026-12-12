# test_22_draw_topup2.py -- 22_draw_topup2.py is a planned step: the placeholder must exist and refuse to run.
# Replace this test when 22 is built.                python3 tests/test_22_draw_topup2.py
import sys, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
S22 = os.path.join(HERE, "..", "code", "3_human_coding", "22_draw_topup2.py")
assert os.path.exists(S22), "22_draw_topup2.py placeholder is missing"
p = subprocess.run([sys.executable, S22], capture_output=True, text=True)
assert p.returncode != 0 and "planned step" in p.stderr, (p.returncode, p.stderr[-500:])
print("[1] 22 placeholder exists and refuses to run")
# review Dec 12 (F10): the placeholder records the requirement that 22 reads the "main" sheet by name and asserts it exists
doc = open(S22).read().split('"""')[1]
assert 'assert "main"' in doc and "sheet 0" in doc, "22 docstring lacks the 'main' sheet requirement"
print("[2] 22 docstring records the 'main' sheet requirement")
print("ALL TESTS PASSED")
