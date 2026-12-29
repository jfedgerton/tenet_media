# Human-coding workflow (steps 10–26)

Last updated Dec 12, 2026. Steps run in number order. Seed 123 everywhere.
Old names (19a–19g, 17, 18) are mapped in `archive/RENAMES.md`.

## Where things run
- **Code**: this repo, `code/3_human_coding/`. Tests: `tests/`, synthetic data only.
- **Coder files**: Dropbox `podcast_analysis/coder_materials/<student>/` (students see these) and
  `coder_review/` (admin, adjudication, ICR). Steps 17–26 read and write there.
- Scripts never write inside `coder_materials` except the release steps (16, 18, and the top-up release).
  Build steps write to a staging folder first; release is a separate, approved step.
- **Locked** = ran once, output is final, the script refuses to run again.

## Flow

```mermaid
flowchart TD
  A[10-14 draw sample, assign coders] --> B[15 reduced 8,000 design] --> C[16 release to students]
  C --> D[17 gold second coding] --> E[18 release gold files] --> F[19 lock dev/sealed split]
  C --> G[20 Josh supp dev set]
  F --> H[21 Ukraine top-up draw] --> I[22 second top-up draw: funded-post + Week-1 blanks]
  I --> J[23 build top-up coder files, staged] --> K[release top-up]
  E --> L[24 adjudication: collect codes, auto-accept, blind sheet]
  K --> L
  G --> L
  L --> M[25 ICR report] --> N[26 lock gold]
  L -- Jared adjudicates by chat, re-run 24 --> L
```

## Steps

| # | Script | Reads | Writes | Status |
|---|---|---|---|---|
| 10–14 | draw union, non-union, Disney; assign coders and placebo | corpus, label pools (Roar) | samples, workloads | locked; re-run matches (Dec 4) |
| 15 | `15_rebuild_reduced_design.py` | 10–14 outputs | 8,000-row design, master v2 | locked |
| 16 | `16_release_reduced_design.py` | 15 outputs | student files | done |
| 17 | `17_build_gold_second_coding.py` | Week-1 files, master v2 | gold_01 files (staged), master v3 | locked (Dec 3) |
| 18 | `18_release_gold.py` | 17 staging | gold_01 files to students; week_02–05 to `_on_hold/` | done (Dec 3) |
| 19 | `19_lock_gold_split.py` | master v2, Week-1 files | `gold_split_v1.csv` (400 dev / 1,456 sealed) | locked (Dec 3) |
| 20 | `20_ingest_josh_supp.py` | Josh's offline file | `supp_dev_josh_v1.csv` (274 practice rows), Jared's SUPP file | locked (Dec 3) |
| 21 | `21_draw_ua_topup.py` | master v3, gold split, coded files | `ua_topup_v2.csv` (300 rows, 65 dev / 235 sealed) | locked (Dec 9) |
| 22 | Roar: `admin/extract_funded_post_frame.py` (job `slurm/22_extract_funded_post_frame.sbatch`); then `22_draw_topup2.py` | corpus (Roar); then frame + .sha256, master v3, gold split, top-up 1, supp, Week-1 files | `topup2_v1.csv` (80 funded-post rows, p = 80/pool; Week-1 blanks, p = 1), `topup2_fp_pool_v1.csv`, `topup2_v1.sha256` | built Dec 12; run pending |
| 23 | `23_build_round2_files.py` | master v3, 21 output, Pam's blank gold_01, on-hold week files | round-2 files for Emily, Josh, Jared (Pam's gold rows + top-up), master v5 | staged Dec 28; 22 rows to add in a later round |
| 24 | `24_build_adjudication.py` | every coder file (round 2: Emily/Josh `gold_02` + `topup_ua_01`, Jared `jared_gold_02` + `jared_topup_ua_01`; Emily's gold_01 `_submission` copy), master v5, split | `adjudication_sheet.xlsx`, `adjudicated_final.csv`, Jon's blind 200 (opaque `jon_id`; map in `_admin/jon_audit_key.csv`; draw marker `_admin/jon_audit_drawn.sha256`, never redrawn) | re-run whenever codes arrive |
| 25 | `25_icr_report.py` | 24 output | Krippendorff's α tables | re-run after 24 |
| 26 | `26_lock_gold.py` | 24 output | frozen gold labels | planned |

## Routine after new codes arrive
1. Copy the current scripts to `coder_review/_admin/scripts_run/` (from this repo).
2. Run 24, then 25 (`python3 24_build_adjudication.py <podcast_analysis>`, same for 25).
3. Jared adjudicates the new disagreements (by chat, blind A/B). Re-run 24 to record them.
4. When every gold and top-up unit is final, run 26.

## Next, in order
1. Build and test 22 on synthetic data; dry run on the real tree; Jared checks the counts.
2. Rebuild 23 for 21 + 22 (code-review items 1, 2, 6, 7); update 24/25 for master v5.
3. GPT audit of the whole bundle (renumbering + 22 + 23 + 24/25).
4. Release the top-up to students (due date set by Jared).
