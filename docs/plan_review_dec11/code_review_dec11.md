# Code review, Dec 11 2026 (code-reviewer agent). Top-up (19f v2, 19g), step 17 v4/top-up/Jon sample, step 18 top-up scope

Branch `adjudication-icr` (HEAD 82aa0f7). Read only code, docs and synthetic data. Nothing committed, no project file edited.
Env: Python 3.13.18, pandas 3.0.5, numpy 2.5.3, openpyxl 3.1.5. Seed 123 everywhere.

## Executive summary
- The core logic does what the decisions say. p_drawn = 300 / pool for every pool row. Gold and supp_dev rows cannot enter the draw. In v4, top-up units get set `topup` and the right fold, and they stay out of Jon's sample and out of every headline/gate/pair row in 18. Master v4 leaves 17's non-top-up units and adjudication key unchanged (byte-identical), and 18's report rows are identical to v3. Jon's p_incl is exact.
- No silent wrong-output bug was found. The one real gap is that a top-up row that **Jared** coded in his old on-hold batch files (TG_B / WB_C1 / WB_C2) is not excluded or checked anywhere, and 17 then hard-fails after the students have coded. 19g also never looks at Week-1 files (17 fails loudly there too).
- The shipped tests miss a lot. The v4/top-up path of 17 and 18 has no test at all, so mutants that put top-up units into gold, into the headline ICR or into Jon's sample all pass. The 19f exclusion paths for uncodable-only, stance_ukraine-only and OLD_partial are untested. 19g never checks that hints line up with their rows.
- Verdict: **trust after fixes** (add the Jared-batch and Week-1 guard to 19g before release; add a v4 synthetic test for 17/18).

## Findings

| # | Severity | Script:line | Issue | Evidence (command plus output) | Confirmed or Suspected | Suggested fix |
|---|---|---|---|---|---|---|
| 1 | Moderate | 19f:55-65, 19g:51-61 | Every SJ_new row also sits in one of Jared's batch files (15:185, jared_batch B/C). The pool excludes only rows coded in **student** files (decision 1). If Jared coded any drawn row before Dec 3, v4 makes him unassigned. 17:179-183 then asserts after the students finish, and Jared's code is orphaned. 19g does not check Jared's files. | `h17_v4.py` run [F], with one top-up row coded in `jared_TG_B_union_new.xlsx`. Output was `returncode 1 / AssertionError: Jared has m_2130 in coder_review/Jared/jared_TG_B_union_new.xlsx but is not assigned to it`. Blank copies were ignored correctly (log `ignored 5 blank rows held by Jared`). | Confirmed (synthetic). The real-tree dry run on Dec 9 passed, so the real overlap is probably 0, but nothing guards it. | 19f must not be redrawn, so add an assert in 19g §3. No top-up row may carry a stance/uncodable code in `coder_review/Jared/jared_{TG_B,WB_C1,WB_C2}*.xlsx` or `jared_SUPP*`. Run that check on the real tree before release. |
| 2 | Moderate | tests/test_17_18_adjudication_icr.py (whole); 17:150-159; 18:84-118 | The 17/18 test builds only a v2 tree (`set_of` returns `design` before any top-up code runs), so no top-up line in 17 or 18 runs under test (already noted as a "known gap" in audit F). Mutants that send top-up units into the headline ICR or Jon's sample pass. | I ran the shipped test against mutants of 17 (`phase=="topup"` returns `"gold"`) and 18 (`C.set.isin([...,"topup"])` plus top-up on the shared `rng`). Output was `ALL TESTS PASSED`. | Confirmed | Add a synthetic v4 test. `h17_v4.py` (scratch, see below) already checks set/fold, sheet order, Jon exclusion, v3-vs-v4 identity and 18 invariance in ~30 s and could be adapted. |
| 3 | Low | 19f:59-63; tests/test_19f | The exclusion of already-coded rows is tested only through `stance_russia` in Josh's OFFLINE file. Mutants that drop the uncodable branch, use only `stance_russia`, or drop the OLD_partial glob all pass, so any of these regressions would silently leave coded rows in the pool. | `t_m19f_unc.py`, `t_m19f_ru.py` and `t_m19f_old.py` all printed `ALL OK`. | Confirmed | Add to the test (a) a row coded only `stance_ukraine`, (b) a row with only `uncodable=1` and (c) a coded `coder_materials/<s>/week_02_OLD_partial.xlsx`, each of which must leave the pool. |
| 4 | Low | 19f:46-47, 60 | The EXTRA files are found by glob with no count assert or log. A misnamed or moved OLD_partial or OFFLINE file is silently skipped. 19f also reads `sheet_name=0`, while 17 reads `"main"` by name (17:95, 237). If a student's offline copy has another sheet first, 19f checks the wrong sheet. | Read only. 17 hard-codes `_on_hold/week_02_OFFLINE.xlsx.xlsx` and 19f globs `week_02_OFFLINE*.xlsx`, so both match today. | Suspected | Print the EXTRA list and its count. Read `"main"` when present, as 17 does. This matters only for a future re-run. The v2 draw is fixed, so here it is an audit item. |
| 5 | Low | 19f:120 | The checksum file covers master, split, the 9 TEXT files and the outputs. It does not cover `supp_dev_josh_v1.csv`, the EXTRA files or `coding_hints.py` (the UA regex), which together define the pool. The pool cannot be re-verified once those files change. | Read 19f:120. The loop is `[MASTER, SPLIT] + TEXT + [OUT, POOL_OUT] + [here]`. | Confirmed (reading) | Record sha256 of SUPP, EXTRA and coding_hints.py now (append a separate provenance line in docs, since the v2 .sha256 is exclusive-create). |
| 6 | Low | 19g:132, 145-153; tests/test_19g | The re-read check does not verify that `hints` match their row. The test's sentences all give the same hint (`Kyiv ...`), so a misaligned hints column (e.g. hints computed before the shuffle) would reach coders. | Mutant `zip(d.prev_sentence[::-1], d.sentence[::-1], d.next_sentence[::-1])` printed `ALL OK` in `t_m19g_hints.py`. | Confirmed | In §6, recompute `hints()` from the re-read row and assert equality. Give the test varied sentences. |
| 7 | Low | 19g:76-81 | The "already coded" check runs after `drop_duplicates` (first copy only) and looks only at the stance columns of the weeks 02-04 files. It ignores uncodable, OFFLINE, OLD_partial and Week-1. 19g also never checks whether a pair student holds the row in any other file (for example a Week-1 blank). These cases fail later in 17, after coding. | `h17_w1.py` [H] put a top-up row blank in a pair student's Week-1 file. Output was `rc 1 / AssertionError: unexpected duplicate rows across files ... ('Josh','m_2130')`. | Confirmed (loud downstream) | In 19g, assert that each pair student holds none of their top-up rows in any file 17 reads (Week-1, weeks 02-05, gold_01, OFFLINE). Check uncodable too, before dropping duplicates. |
| 8 | Low | 17:444-446 | Jon's "blind" file includes `row_id`. Its prefix encodes the sampling stratum (`rc_` union, `nr_` nonunion_random, `hn_` hard_negative; 10:50, 11:109-110), and the file also carries `show`. The decision says no stratum. If that means the sampling stratum too, this leaks it. | Read only. The assert at 17:451 checks only `kw_stratum`/`p_incl`. | Suspected (design call) | Use an opaque id in Jon's file (`jon_001`...) and put the map in `jon_audit_key.csv`. |
| 9 | Low | 17:412-414, 440-443 | "Never redrawn" holds only while at least one of the two files exists. If both are deleted, 17 silently redraws. The redraw reproduces the same sample when the gold set is unchanged, so it is harmless today. The key also stores final codes as of the draw, which go stale if a raw code later changes. | `h17_v4.py` [G]. Output was `both Jon files deleted -> rerun returncode 0, redrawn: True, key identical: True`. | Confirmed | Optional. Add a third marker (a sha line in `_admin`) and assert. Downstream should compare Jon to the current `adjudicated_final.csv`, not to the key's codes. |
| 10 | Low | 18:77, 141-143 | 18 reads `adjudicated_final.csv` with default NA handling. A main row whose `grp` is blank or `"NA"` becomes NaN, and `pivot_table` drops it silently from the gate. If every main row is blank, 18 crashes. Real `grp` is the stratum (15:196), so this is not triggered today. | My first harness run (grp `""`) gave `KeyError: ('code_1', 'russia')` at 18:147. | Confirmed (synthetic) | `read_csv(IN, keep_default_na=False)` or `assert C.grp.notna().all()`. |
| 11 | Low | 18:112-137, 153 | The top-up scope uses its own RNG, as intended (verified). But supp_dev and the supplementary pairs still draw from the shared `rng` before the gate, so the headline gate CI moves whenever the supp_dev or OLD_partial counts change (pre-existing). The two top-up targets also reuse identical bootstrap streams. | Read 18:95-155. In `h17_v4.py` [D], changing only the top-up codes changed 0 of 21 non-top-up rows. | Confirmed (reading) | Compute the headline and gate before any supplementary scope, or give each scope its own `default_rng(SEED)`. |

## Concrete mutations the tests miss (one per script; all run, all passed the shipped tests)
- **19f**: delete line 62 (`if "uncodable" in d.columns: filled |= d.uncodable.notna()`). Rows a student marked uncodable stay in the pool. Result `ALL OK`.
- **19g**: compute hints on the reversed frame at line 132. Every coder's hints are misaligned. Result `ALL OK`.
- **17**: line 158 `return "topup"` changed to `return "gold"`. Top-up units become gold, enter the headline ICR, and enter Jon's frame (Jon draw would also wait for them). The shipped test passed.
- **18**: line 87 `isin(["gold","design"])` changed to `isin(["gold","design","topup"])`. Top-up units enter the headline alpha. The shipped test passed.

## Verified correct (synthetic data)
- 19f pool rule, `p_drawn = 300/len(pool)`, 65/235 allocation, no gold or supp_dev in the pool, reproducible, refuses re-draw. Shipped test passes, and I re-checked the code line by line. The gold guard is double (status SJ_new plus an assert against the split).
- 19g gives each top-up row to exactly the two non-student_new students. Master v4 equals v3 outside the top-up (all columns are strings because of `dtype=str, keep_default_na=False`, so `==` is NaN-safe). No fold, pair or p_drawn columns appear in coder files, and files are shuffled.
- 17 with v4 (`h17_v4.py`):
  - 600/600 top-up units get set `topup` with folds equal to `ua_topup_v2.csv`, and no other unit gets `topup`.
  - student_new's blank copies are ignored (`ignored 100 blank rows` ×3).
  - The sheet lists dev first.
  - Jon draws once gold is complete even while top-up is pending: 0 top-up and 0 non-gold rows, strata 150/50.
  - p_incl named 150/619 = 0.242326 and not_named 50/1237 = 0.040420 match exactly.
  - v3 and v4 views give identical non-top-up units and adjudication key (`True`, `True`).
- 18: overall n_units 1856 per target (gold only), top-up 300 per target. All 21 non-top-up rows are identical between the v3 and v4 views, and 0 rows changed when only top-up codes changed.

## Row-count ledger (synthetic v4 harness; real-data counts from audit F, not re-checked here)
| Stage | N in | N out | Expected |
|---|---|---|---|
| 17 §1 master v4 | 8000 rows | SJ_new 5844 / SS_gold 1856 / SS_topup 300 | yes |
| 17 §3 units | 8000 rows | 15000 units (gold 3712, supp_dev 548, topup 600, on_hold 10140) | yes |
| 17 §4 disagreements on sheet | 1149 non-on-hold disagreements | 1149 rows (45 top-up) | yes |
| 17 §8 Jon frame / sample | 1856 gold sentences (619 named / 1237 not) | 200 (150/50) | yes |
| 18 headline | 15000 units | 1856 russia + 1856 ukraine; top-up 300 + 300 separate | yes |

## Merge audit (no pandas merges; key lookups)
| Lookup | Keys | Left unique | Right unique | Relationship | Unmatched |
|---|---|---|---|---|---|
| 19f `W.loc[sorted(cand)]` | row_id (str both sides) | yes | yes after drop_duplicates (conflicts asserted) | 1:1 | asserted 0 |
| 19g `MI.loc[T.row_id]` | row_id | yes | yes | 1:1 | KeyError if any |
| 19g `W.loc[mine]` | row_id | yes | yes | 1:1 | asserted set equality |
| 17 `fold_of.update(TU)` | row_id | yes | yes | disjoint from gold split and supp (asserted 17:153) | n/a |
| 17 `TU` vs master v4 phase topup | row_id | yes | yes | set-equal (asserted 17:152) | 0 |

## Model N audit
Not applicable (no models). ICR N per scope is in the ledger above.

## Test harness files created (scratch only, not in the repo)
- `/tmp/claude-0/-home-claude/c23fa97c-e9c2-5d41-bf42-ace7f39a4022/scratchpad/h17_v4.py` (v4 tree for 17/18; runs A-G)
- `/tmp/claude-0/-home-claude/c23fa97c-e9c2-5d41-bf42-ace7f39a4022/scratchpad/h17_w1.py` (Week-1 holding case)
- `/tmp/claude-0/-home-claude/c23fa97c-e9c2-5d41-bf42-ace7f39a4022/scratchpad/h18_v3v4.py` (18 v3 vs v4)
- `/tmp/claude-0/-home-claude/c23fa97c-e9c2-5d41-bf42-ace7f39a4022/scratchpad/mut/` (mutants and test copies)
- Shipped tests run: test_19f `ALL OK`, test_19g `ALL OK`, test_17_18 `ALL TESTS PASSED` (87 s).

## Out of scope / for red-team
- p_drawn is the right conditional SRS probability. Excluded Ukraine-named rows (supp_dev and already coded) have top-up probability 0. Whether that is acceptable for DSL positivity over the 8,000-row frame is a design question, not a code bug.
- 19g's info sheet says "Extra gold coding (Ukraine sentences)". Every row's hint already shows NAMED-UA, so it adds little, but it does name the selection rule.

GPT audit: this is a release step and audit packet F exists. Run it after fixes 1, 2 and 6 land, before release to coders.
