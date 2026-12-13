#!/bin/bash
# Step 22, Roar part: extract the funded-post sampling frame (deterministic; no draw happens here).
# The draw itself runs in 22_draw_topup2.py on the Dropbox tree after the frame and its .sha256 are copied
# to coder_review/_admin/. Submit by hand once, from an up-to-date repo checkout ($C/tenet_media_repo).
#SBATCH --job-name=fp_frame
#SBATCH --output=/storage/group/LiberalArts/default/jfe4_collab/podcast/logs/fp_frame_%A.out
#SBATCH --error=/storage/group/LiberalArts/default/jfe4_collab/podcast/logs/fp_frame_%A.err
#SBATCH --time=1:00:00
#SBATCH --mem=32G
#SBATCH --cpus-per-task=2
#SBATCH --account=open
#SBATCH --partition=basic
set -euo pipefail
C=${COLLAB:-/storage/group/LiberalArts/default/jfe4_collab/podcast}
module load python/3.11.2
source $C/venv_analysis/bin/activate
export PYTHONUNBUFFERED=1
(cd $C/tenet_media_repo && git rev-parse HEAD)
python $C/tenet_media_repo/code/3_human_coding/admin/extract_funded_post_frame.py $C $C/data/label_sheets_fixed/one_sentence/funded_post_frame_v1.csv
echo DONE_FP_FRAME
