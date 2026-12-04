#!/bin/bash
#SBATCH --job-name=repro0914
#SBATCH --account=jfe4_cr_default
#SBATCH --partition=basic
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=/storage/group/LiberalArts/default/jfe4_collab/podcast/logs/repro0914_%j.out
###############################################################################
# repro_check_09_14.sbatch -- re-run the sampling and assignment steps 09-14 into a NEW scratch folder
# and compare every output with the checksums recorded on Dec 3 (docs/provenance_checksums_20261203.sha256).
# Read-only for live data: scripts write only under $SCR (REPRO_OUT / --out-dir). Refuses if $SCR exists.
# Scripts are taken from origin/adjudication-icr with `git show` (the Roar checkout is not changed).
# REPRO_ASOF = original run time of each step (file mtimes on Roar), so exclusion lists match the original run:
#   10 ran 2026-08-13 ~14:16 (cutoff 12:00), 11 ran 2026-09-15 ~13:23 (cutoff 13:00).
###############################################################################
set -uo pipefail
C=${COLLAB:-/storage/group/LiberalArts/default/jfe4_collab/podcast}
SCR=$C/data/repro_check_$(date +%Y%m%d_%H%M)
[ -e "$SCR" ] && { echo "exists: $SCR"; exit 1; }
mkdir -p "$SCR/code" "$SCR/09" "$SCR/one_sentence"
cd "$C/tenet_media_repo" && git fetch -q origin adjudication-icr
for f in code/2_corpus/09_build_label_pools.py code/3_human_coding/10_draw_union_sample.py code/3_human_coding/11_draw_nonunion_sample.py \
         code/3_human_coding/12_build_disney_pool.py code/3_human_coding/13_assign_coders.py code/3_human_coding/14_assign_placebo.py \
         docs/provenance_checksums_20261203.sha256; do
  git show origin/adjudication-icr:$f > "$SCR/code/$(basename $f)"
done
git rev-parse origin/adjudication-icr > "$SCR/code/COMMIT"
cd "$C"
module load python/3.11.2
source $C/venv_analysis/bin/activate
export PYTHONUNBUFFERED=1
{ python --version; module list 2>&1; pip freeze; } > "$SCR/environment.txt" 2>&1

run() { echo "=== $1  $(date -Iseconds)"; shift; "$@" > "$SCR/log_$STEP.txt" 2>&1; echo "    exit $?"; }
STEP=09; if [ -f data/windows/one_sentence/topics.parquet ]; then
  run "09 label pools" python $SCR/code/09_build_label_pools.py --window-dir data/windows/one_sentence --out-dir $SCR/09
else echo "=== 09 skipped: topics.parquet not found"; fi
STEP=10; REPRO_OUT=$SCR/one_sentence REPRO_ASOF="2026-08-13 12:00" run "10 union draw" python $SCR/code/10_draw_union_sample.py
STEP=11; REPRO_OUT=$SCR/one_sentence REPRO_ASOF="2026-09-15 13:00" run "11 non-union draw" python $SCR/code/11_draw_nonunion_sample.py
STEP=12; REPRO_OUT=$SCR/one_sentence run "12 disney pool" python $SCR/code/12_build_disney_pool.py
# 13-14 on the LIVE inputs (isolates the assignment step from 10-12)
STEP=13; REPRO_OUT=$SCR REPRO_IN=$C/data/label_sheets_fixed/one_sentence run "13 coder assignment" python $SCR/code/13_assign_coders.py
STEP=14; REPRO_OUT=$SCR REPRO_IN=$C/data/label_sheets_fixed/one_sentence run "14 placebo assignment" python $SCR/code/14_assign_placebo.py

# ---- compare with the Dec 3 checksums ---------------------------------------------------------
echo "=== compare (MATCH / DIFF / MISSING)"
REF=$SCR/code/provenance_checksums_20261203.sha256
cmp1() {  # $1 = re-run file, $2 = live path recorded in the checksum file
  want=$(grep "  $2\$" "$REF" | cut -d' ' -f1)
  [ -f "$1" ] || { echo "MISSING  $2"; return; }
  got=$(sha256sum "$1" | cut -d' ' -f1)
  [ "$got" = "$want" ] && echo "MATCH    $2" || echo "DIFF     $2"
}
for t in russia ukraine supreme_court china big_tech; do cmp1 $SCR/09/label_$t.csv data/label_sheets_fixed/one_sentence/label_$t.csv; done
for f in recode_4000 nonunion_random_5000 hard_negatives_1000 practice_gold_100 label_disney; do cmp1 $SCR/one_sentence/$f.csv data/label_sheets_fixed/one_sentence/$f.csv; done
for f in assignment_master coder_A coder_B coder_C placebo_assignment_master placebo_coder_A placebo_coder_B placebo_coder_C; do
  cmp1 $SCR/assignments/$f.csv data/label_sheets_fixed/assignments/$f.csv; done
echo "scratch: $SCR"
echo DONE_REPRO
