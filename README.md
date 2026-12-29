# Tenet Media / Foreign-Influence Podcast Analysis

Did Russian funding routed through **Tenet Media** change how three treated podcasts
(Benny Johnson, Dave Rubin, and Tim Pool — his three feeds pooled) discuss
Russia/Ukraine, relative to ~280 control conservative podcasts? The project transcribes
~230K episodes, models topics, classifies **stance** toward Russia/Ukraine, and uses
difference-in-differences / synthetic-control designs to measure shifts in stance,
agenda emphasis, and agenda divergence around the payment period.

**Treatment date:** `2023-10-01` — the first RT payment to Tenet (DOJ indictment: wires
Oct 2023–Aug 2024), ~1 month before Tenet's public Nov-2023 launch. Panel 2018-01 →
2024-08, truncated at the Sept 4 2024 indictment.

## Measurement (important — this is stance, not sentiment)

The analyses use **human + machine stance labeling on the Russia/Ukraine topics**, not an
off-the-shelf sentiment model:

1. **Topics.** BERTopic locates the Russia/Ukraine topics BY KEYWORD. Topic IDs change on every refit, so the old hardcoded {78, 79} no longer applies. Documents are built at 1, 3, and 5 sentences (main = 1-sentence; 3/5 = appendix).
2. **Human coding.** From 8,000 sampled one-sentence documents (union of Russia/Ukraine topic
   sentences, hard negatives, pre/post non-union draws, 1,000 placebo-entity sentences), the
   1,856 Week-1 sentences are the **gold set**: each double-coded (student pairs, or Jared + a
   student), adjudicated by Jared, codebook v2.6. Gold is split into 400 development and 1,456
   sealed rows (19). Design decisions and open issues: `docs/review_fable_design_dec03.md`.
   Other rows are on hold.
3. **Machine labeling (plan as of Dec 3, 2026).** An LLM reading codebook v2.6 codes the
   sentences (open-weight models preferred; Claude API as reference). It is tuned on the 400
   development rows only and validated once on the 1,456 sealed rows under a pre-registered
   accept rule. The corpus is then labeled by that LLM directly, or by a classifier that must
   pass the same accept rule (steps 30–33). Estimates use design-based supervised learning
   (DSL; Egami et al. 2023) with the sealed human gold as the random labeled sample. Contestable
   codebook rules (e.g., collusion, stop-aid) are switched on and off and the models re-estimated.
   Human-label error propagation (step 54) and permutation tests stay as robustness checks.

Outcomes per target: `score` = p_pos − p_neg, `pos` = positive rate, `net` = (pos − neg)
ordinal. **Combined** = Russia − Ukraine (anti-Ukraine ≈ pro-Russia). The earlier generic
**sentiment** pass is deprecated and not used anywhere in the current pipeline.

## Hypotheses
- **H1** — treated hosts were already more pro-Russia *before* the payments (selection).
- **H2** — the payments pushed them further pro-Russia / anti-Ukraine (treatment).
- **H3** — the payments changed the *agenda* (Russia's share of total discussion).
- **H4** — treated hosts ran a more *divergent overall agenda* (divisive non-Russia content).

## Pipeline

Every active script has a unique two-digit number (01–74) in run order; numbers within a stage leave gaps for new steps. Old → new names: `archive/RENAMES.md` (Nov 23 and Dec 12, 2026). Human-coding workflow, step by step: `docs/WORKFLOW_human_coding.md`. Stages are folders.
`code/slurm/` holds the Roar job files (named for the step they run). Superseded and
exploratory code is in `archive/` (see `archive/README.md`; old → new names in
`archive/RENAMES.md`). Status as of 2026-12-04: **done** = has run on Roar and its output
exists; **re-run** = built and run on the earlier labels, must re-run once step 34 exists;
**planned** = placeholder that raises an error.

Run order in 3_human_coding: 10 → 26 in number order. 10–16 built the design; 17–20 built and split the gold set (Dec 3);
21–23 add the top-ups; 24–25 re-run every time new codes arrive; 26 locks gold. Steps 10–14 accept `REPRO_OUT`, `REPRO_IN` and
`REPRO_ASOF` for the re-run check only (defaults unchanged).

| # | Script | Does | Status |
|---|--------|------|--------|
| **1_collect** | | | |
| 01 | `01_pull_data.py` | RSS feeds (`inputs/podcast_feeds.csv`) → episode metadata JSON | done |
| 02 | `02_download_audio.py` | Download episode MP3s | done |
| 03 | `03_create_key.py` | File key; flag missing transcripts | done |
| 04 | `04_transcribe.py` | Whisper ASR → transcripts | done |
| **2_corpus** | | | |
| 05 | `05_build_sentence_docs.py` | Within-episode W-sentence documents (W = 1/3/5), sharded | done |
| 06 | `06_merge_windows.py` | Merge shards → `data/windows/{W}/corpus.parquet` | done |
| 07 | `07_topic_model.py` | BERTopic fit per window | done |
| 08 | `08_identify_topics.py` | Keyword-match Russia/Ukraine + placebo topics → `topic_labels.csv`, `russia_corpus.parquet` | done |
| 09 | `09_build_label_pools.py` | Regex label pools (Russia/Ukraine + placebo entities) → `label_sheets_fixed/` (seed 123) | done Jul 7; re-run matches (Dec 4) |
| **3_human_coding** | | | |
| 10 | `10_draw_union_sample.py` | Draw 4,000 union-of-topics sentences (seed 123) | done Aug 13; re-run matches |
| 11 | `11_draw_nonunion_sample.py` | Draw non-union strata (pre/post) + hard negatives + practice set (seed 123) | done Sep 15; re-run matches |
| 12 | `12_build_disney_pool.py` | Disney placebo pool (seed 123) | done Sep 15; re-run matches |
| 13 | `13_assign_coders.py` | Original coder assignment: three pair-parts, each coder's workload shuffled (seed 123 + coder letter). Week-1 files = first 667 rows of each workload (verified) | done Sep 15; superseded by 15; re-run matches |
| 14 | `14_assign_placebo.py` | Placebo assignment | done Sep 16; superseded by 15; re-run matches |
| 15 | `15_rebuild_reduced_design.py` | Reduced 8,000-sentence design; every sentence = Jared + 1 student. Test: `tests/test_15_rebuild_reduced_design.py` | done (Nov 23); audited Nov 23 |
| 16 | `16_release_reduced_design.py` | One-time release of 15's files to coder Dropbox folders | done (Nov 30 schedule) |
| — | `admin/carryover_old_partial.py` | One-time admin step after 16: copies a student's codes from an old week_02 coded offline into their new files (rows still assigned to them), flags v2.6 rechecks; refuses if the student has started. Test: `tests/test_carryover_extra_pairs.py` | applied Nov 23 |
| 17 | `17_build_gold_second_coding.py` | Gold set = Week-1 rows. Gives each of the 1,555 single-coded batch-A rows Jared did not code to a different student (never the Week-1 coder or holder), balanced, files shuffled; writes master v3 + staged gold files with hints. Test: `tests/test_17_gold_second_coding.py` | done Dec 3; GPT audit E fixed; re-run reproduces released files exactly |
| 18 | `18_release_gold.py` | One-time release of 17's files (moves week_02-05 to `_on_hold/`); plan log, exclusive creates, `--resume`. Test: `tests/test_18_release_gold.py` | done Dec 3 |
| 19 | `19_lock_gold_split.py` | Locks 400 dev / 1,456 sealed rows of the 1,856 gold rows (stratum × period, seed 123); sealed = LLM test fold + DSL human sample; `p_sealed` per row. Checksum in `docs/gold_split_lock.md`. Test: `tests/test_19_lock_gold_split.py` | done Dec 3; re-run reproduces the split byte for byte |
| 20 | `20_ingest_josh_supp.py` | Josh's offline week_02 coding + 94 carried rows → 274-row supplementary development set (outside the split; never sealed or DSL); Jared's blind double-coding file. Test: `tests/test_20_ingest_josh_supp.py` | done Dec 3 |
| 21 | `21_draw_ua_topup.py` | Pro-Ukraine top-up (v2, Dec 9): 300 rows drawn at random (seed 123) from the 1,175 non-gold main design rows that name Ukraine (NAMED-UA rule), excluding the 274 supp_dev tuning rows and rows already coded in a student file (v1 of Dec 4 included 25 supp_dev rows; superseded, never released); known inclusion probability 300/1,175 for DSL; split 65 dev / 235 sealed by stratum × period. Writes `_admin/ua_topup_v2.csv`, `ua_topup_pool_v2.csv`, `.sha256`. Release to coders is a separate step. Test: `tests/test_21_draw_ua_topup.py` | v2 drawn Dec 9 |
| 22 | `22_draw_topup2.py` (+ Roar extract `admin/extract_funded_post_frame.py`, `slurm/22_extract_funded_post_frame.sbatch`) | Second top-up (decided Dec 11-12). Roar extracts the frame: every Russia/Ukraine-topic sentence (step 10's union frame) from the 6 funded feeds, Oct 1 2023-Aug 31 2024. 22 drops the 8,000 design rows and old-codebook rows, draws 80 by SRS (p = 80/pool), and adds every Week-1 row a student left blank (p = 1). Dev/sealed as steps 19 and 21. Seed 123; run once | built Dec 12; run pending |
| 23 | `23_build_round2_files.py` | Round-2 coder files into a STAGING folder (Dec 28: Pam left the project). Top-up: each of the 300 rows to the two coders other than its `student_new`, Jared in Pam's place (Emily 200, Josh 198, Jared 202). Pam's 518 blank gold rows: second coder must differ from the Week-1 coder; Josh 173, Emily 173, Jared 172 (seed 123). Hints on, shuffled. `assignment_master_v5.csv`. Release is a separate approved step; 24/25 must read v5 first. Test: `tests/test_23_build_round2_files.py` | staged Dec 28 (due 2027-01-15) |
| 24 | `24_build_adjudication.py` | Raw codes from every file (master v5 > v4 > v3 > v2, `_on_hold/`, gold files incl. a `_submission` copy, round-2 gold_02 / top-up files incl. Jared's, Josh offline, Jared SUPP); auto-accepts agreements; blind A/B adjudication sheet (dev rows first); set/fold per unit; Jon's blind 200-unit sample from all final gold units when complete (file keyed by an opaque `jon_id`; the `jon_id` -> `row_id` map is only in `_admin/jon_audit_key.csv`; `_admin/jon_audit_drawn.sha256` marks the draw, so it is never redrawn, and the key is checked against it on every re-run). Tests: `tests/test_24_25_adjudication_icr.py` (v2 layout), `tests/test_24_round2.py` (v5 round 2); v5 dry run on real data Dec 29 matched the old 24 on all units outside Pam's reassigned and top-up rows | updated Dec 29; GPT audit D pending |
| 25 | `25_icr_report.py` | Nominal Krippendorff's α from raw codes (bootstrap 95% CI), by target, stratum and pair; per-class agreement; gate α; gold and supp_dev reported separately | updated Dec 3; GPT audit D pending |
| — | `admin/coding_hints.py` | Deterministic keyword hints that name a codebook rule, never a code (used by 17 and 23). Reference list: `docs/coding_hints_reference.md` (v2 installed Dec 3) | done Dec 3 |
| — | `admin/naive_prepost_check.py` | Exploratory naive pre/post + DiD on gold labels, per target and combined side (writes nothing; unweighted, not an estimate) | Dec 4 |
| 26 | `26_lock_gold.py` | Freeze adjudicated gold set + confusion matrices | planned |
| **4_classify** | | | |
| 30 | `30_gate_train.py` | Train relevance gate on gold (seed 123) | planned |
| 31 | `31_gate_infer.py` | Gate over full one-sentence corpus | planned |
| 32 | `32_stance_train.py` | Train 4-class stance × 2 targets (twitter-roberta, seed 123) | planned |
| 33 | `33_stance_infer.py` | Stance over gate-passing sentences | planned |
| 34 | `34_merge_predictions.py` | Writes `data/windows/one_sentence/corpus_with_topics.parquet` (read by 40, 42, 43, 56, 61, 71) and the sentence-level label file for 40/56/71, keyed by a unique `uid`. Also repoints 42/43/61 to the windowed topic model and 71 to `uid`. Contract in the script header | planned |
| **5_analysis** | | | |
| 40 | `40_build_panels.py` | Show × month stance/volume panels + audience | re-run |
| 41 | `41_main_h1h3.R` | Main H1/H2/H3 (FE, matched FE, TWFE, SCM) | re-run |
| 42 | `42_h4_tfidf_clean.py` | H4 distinctive-topic TF-IDF | re-run |
| 43 | `43_h4_topic_model.py` | H4 agenda-divergence panel | re-run |
| 44 | `44_main_h4.R` | Main H4 (JSD/KL/cosine DiD) | re-run |
| **6_robustness** | | | |
| 50 | `50_grid_h1h2.R` | H1/H2 probability mass-transfer grid | re-run |
| 51 | `51_grid_summary.R` | Summarize 50 | re-run |
| 52 | `52_relabel_sweep.R` | Discrete relabel sweep | re-run |
| 53 | `53_label_noise.R` | Random-flip / recode label noise | re-run |
| 54 | `54_error_propagation.R` | Confusion-matrix MI of human-label error through H1/H2 | planned |
| 55 | `55_power_analysis.R` | MDE / power, post-payment | re-run |
| 56 | `56_loso_panel.py` | Per-feed panels (Tim split) | re-run |
| 57 | `57_loso_models.R` | Leave-one-show-out, H1–H4 | re-run |
| 58 | `58_h1_inference.R` | Randomization inference, H1 | re-run |
| 59 | `59_h1_altspecs.R` | Alternative H1 specs | re-run |
| 60 | `60_h1_appendix.R` | H1 appendix series | re-run |
| 61 | `61_h3_topic_dist.py` | Per-sentence topic probabilities for H3 | re-run |
| 62 | `62_h3_topic_grid.R` | H3 topic mass-transfer grid | re-run |
| 63 | `63_h4_divergence_grid.R` | H4 divergence grid | re-run |
| 64 | `64_min_mention_sweep.R` | Min-mentions threshold sweep | re-run |
| **7_outputs** | | | |
| 70 | `70_descriptives.R` | Descriptives table | re-run |
| 71 | `71_label_examples.py` | Coding-scheme exhibit | re-run |
| 72 | `72_figures.R` | Publication figures H1–H4 | re-run |
| 73 | `73_make_tables.R` | Manuscript tables (LaTeX) | re-run |
| 74 | `74_manuscript_tables.R` | Formatted Tables 1–3 | re-run |

Repo layout: `code/` (pipeline), `code/slurm/` (Roar jobs), `config/` (environments,
paths), `inputs/` (feed lists), `docs/` (audit prompts, notes), `tests/`, `archive/`.

## Reproducibility and provenance
Details in `docs/provenance.md`.
- **Frozen inputs.** sha256 of 29 corpus, topic, frame, sample and assignment files on Roar
  (`docs/provenance_checksums_20261203.sha256`; job `code/slurm/provenance_checksums.sbatch`).
  BERTopic topic IDs change on refit, so the frozen corpus and topic files are the replication point.
- **Seeded steps.** Every sampling and assignment step uses seed 123 (13–14: 123 + coder letter).
- **Re-run checks.** `code/slurm/repro_check_09_14.sbatch` re-ran 09–14 into a scratch folder on Dec 4:
  **all 18 outputs match the recorded checksums byte for byte**. It also recorded the Roar environment. Steps 10–11 exclude
  sentences already in earlier label sheets, so the re-run restricts that list to files that existed
  at each step's original run (`REPRO_ASOF`). Steps 15, 17 and 19 were re-run on copies of their
  inputs and reproduced the released files exactly; 20 is deterministic.
- **Verified by hand.** Week-1 files equal the first 667 rows of each step-13 workload (hash match).
- **Human choices** (not re-runnable; recorded): Week-1 blanks left by students, Josh's offline coding
  (positions, 2 skips; `coder_review/_admin/supp_dev_josh_v1.csv`), manual uploads (checksums in `_admin`).
- **Environments.** Human-coding steps pinned in `config/env_human_coding.txt`; the Roar environment
  for 09–14 is pinned in `config/env_roar_venv_analysis_20261204.txt` (python 3.11.2 + `venv_analysis`).

## Designs
OLS / Mahalanobis-matched level comparison (H1); TWFE (`fixest`) + synthetic control
(`quadprog` simplex weights, in-space placebo p-values) for H2/H3; Jensen-Shannon agenda
divergence vs. the contemporaneous control consensus for H4. Time-varying total-words and
month/host fixed effects as controls. Seed 123 throughout.

## Data (not in this repo)
Audio, transcripts, corpora, topic models, coder files and results live on Roar Collab
under `$COLLAB` (default `/storage/group/LiberalArts/default/jfe4_collab/podcast`) and, for
human coding, in Dropbox (`podcast_analysis/coder_materials`, `coder_review`). See
`config/README.md` and the Reproducibility section above. Data-access plan for replication: TBD.

## Running
`run_all.sh` prints every step in order (dry run). `./run_all.sh --stage 5 --run` runs one
local stage (5, 6 or 7). Cluster stages 1, 2 and 4 are always print-only. Submit those by hand
in order and wait for each job, because `sbatch` returns before a job finishes. Planned steps
are skipped. Every slurm file uses `$COLLAB` if it is set. The R layer runs with `module load r`
on Roar or locally. Seed 123 throughout. Tests (fake data, seconds to a few minutes each):
`for f in tests/test_*.py; do python3 $f || break; done`.

Known gaps
- Steps 40–74 cannot run until step 34 exists. The old `data/corpus_with_topics.parquet` is from
  the pre-windowing corpus, and the step that built it was deleted in July (commit 989f0a9).
  Step 40 skips its volume panel with a warning, rather than failing, if that file is missing.
- Many analysis scripts still hard-code `/storage/...` paths (to be moved to `$COLLAB`).
  `#SBATCH --output` log paths cannot use variables and stay hard-coded.
- 01/02 slurm logs point at `/scratch` from the 2025 collection run.
- Analysis environments (40–74) are listed in `config/` but not pinned. The human-coding steps
  (15–26, admin/) are pinned in `config/env_human_coding.txt`; 09–14 in `config/env_roar_venv_analysis_20261204.txt`.
- Gold labels in the funded shows after payment are thin (8 stance-bearing sentences per target);
  a top-up stratum is under consideration.

PI: Jared Edgerton (PSU).
