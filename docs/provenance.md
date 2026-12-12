# Provenance record for the human-coding sample (Dec 3, 2026)

Step names below are the names at the time (19a-19g, 17, 18). They were renumbered on Dec 12, 2026 (19a->17, 19b->18, 19c->19, 19d->20, 19f->21, 19g->23, 17->24, 18->25, 19e->26); see `archive/RENAMES.md`.

## Week-1 files = first 667 rows of each shuffled workload (verified)
Step 13 writes each coder's full workload, shuffled with seed 123 + ord(letter), to
`$COLLAB/data/label_sheets_fixed/assignments/coder_{A,B,C}.csv` (dated 2026-09-15; A = Emily, B = Josh, C = Pam).
The Week-1 files were cut by hand, outside the repo. On Dec 3 the sha256 of the ordered list of the first
667 row_ids of each coder file matched the ordered row_ids of the Week-1 file exactly:

| Coder | Workload rows | First-667 ordered hash = Week-1 hash | Set hash |
|---|---|---|---|
| A (Emily) | 6,667 | 68df4673182549df | 7a5d8371f9d6575d |
| B (Josh)  | 6,668 | 9010cfcda7118dd6 | 0b6bc630389974d8 |
| C (Pam)   | 6,665 | 9a61a20118eaf5cc | a11c82fa49a4fc78 |

So Week-1 = rows 0-666, in order, of each seeded shuffle. Week-1 membership is a seeded random subset
within each coder's workload (not a human choice). Remaining non-random step: rows students left blank
in Week 1 (about 50 slots) are excluded from gold; document them for DSL inclusion probabilities.
Path note: step 13's header writes `one_sentence/assignments`; the files now sit in `label_sheets_fixed/assignments`.

## Frozen checksums of corpus, frames, samples and assignments
`code/slurm/provenance_checksums.sbatch` (read-only) submitted Dec 3 as Roar job 58146551 (account `open`,
partition `basic`); completed 17:59 ET. Output: `$COLLAB/data/provenance/checksums_20261203.sha256` (29 files, none missing). A copy is in this repo: `docs/provenance_checksums_20261203.sha256`. Verify on Roar with `cd $COLLAB && sha256sum -c` against that copy.

## Human choices that cannot be re-run (recorded instead)
- Week-1 blanks left by students; Josh's offline coding positions and 2 skipped rows (step 19d manifest).
- Manual uploads (e.g. `week_02_OFFLINE.xlsx.xlsx`); checksums in `coder_review/_admin/josh_supp_inputs_v1.sha256`.

## Re-run check of steps 09-14: all 18 outputs MATCH (Dec 4, 2026)
`code/slurm/repro_check_09_14.sbatch`, Roar job 58227620 (`jfe4_cr_default`, basic), 11:54-13:13 ET, scripts from
origin/adjudication-icr (commit in `$COLLAB/data/repro_check_20261204_1154/code/COMMIT`). Every re-run output equals the
Dec 3 checksum byte for byte:
- 09: label_russia, label_ukraine, label_supreme_court, label_china, label_big_tech
- 10: recode_4000 (with REPRO_ASOF 2026-08-13 12:00)
- 11: nonunion_random_5000, hard_negatives_1000, practice_gold_100 (with REPRO_ASOF 2026-09-15 13:00)
- 12: label_disney
- 13: assignment_master, coder_A, coder_B, coder_C
- 14: placebo_assignment_master, placebo_coder_A/B/C
Environment: python 3.11.2 + `$COLLAB/venv_analysis` (full freeze in `config/env_roar_venv_analysis_20261204.txt`).
Conclusion: from the frozen corpus and topic files, steps 09-19d regenerate every coder file with seed 123; the only
non-re-runnable inputs are the recorded human choices above.

## 19f v2 pool inputs not covered by ua_topup_v2.sha256 (code review Dec 11, item 5)
The v2 checksum file is exclusive-create, so these lines record the other files that defined the pool.
Hashed Dec 11, 2026 on the Dropbox tree. Every file's mtime predates the v2 draw (ua_topup_v2.csv, Dec 10 00:50).
```
70f73172475e802a0129a63662a45c2613a146cf84e6e36ee11b9d342c799be5  coder_review/_admin/supp_dev_josh_v1.csv
f9b2156dc0a0e3d96165d6db76fa207cf9f0ebcba5d66aed7c9f71d32d0b9cf5  coder_materials/Josh/_on_hold/week_02_OFFLINE.xlsx.xlsx
c101e4df3511316dc7a9fb8383b46f7f0c282d6466ba4a60cc1b8ae3211eae0b  coder_materials/Josh/week_02_OLD_partial.xlsx
5d61231bdd5c4cfa304a39f944b58996cde0187349a1bdc379397feadbbde084  code/3_human_coding/admin/coding_hints.py (identical to the run copy in _admin/scripts_run)
```
