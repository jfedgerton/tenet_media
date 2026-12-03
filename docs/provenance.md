# Provenance record for the human-coding sample (Dec 3, 2026)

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
