#!/bin/bash
#SBATCH --job-name=provenance
#SBATCH --account=open
#SBATCH --partition=open
#SBATCH --requeue
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=04:00:00
#SBATCH --output=/storage/group/LiberalArts/default/jfe4_collab/podcast/logs/provenance_%j.out
###############################################################################
# provenance_checksums.sbatch -- read-only replication record (Dec 3, 2026). Writes ONE new file:
#   $COLLAB/data/provenance/checksums_<date>.sha256   sha256 of every corpus / frame / sample /
#                                                      assignment file the human-coding sample depends on
# It never modifies, moves or deletes anything. Refuses to overwrite an existing output.
###############################################################################
set -euo pipefail
C=${COLLAB:-/storage/group/LiberalArts/default/jfe4_collab/podcast}
OUT=$C/data/provenance/checksums_$(date +%Y%m%d).sha256
mkdir -p "$C/data/provenance"
[ -e "$OUT" ] && { echo "exists: $OUT"; exit 1; }
cd "$C"
{
  echo "# provenance checksums, $(date -Iseconds), host $(hostname), COLLAB=$C"
  for p in data/windows/one_sentence/corpus.parquet data/windows/one_sentence/russia_corpus.parquet \
           data/windows/one_sentence/topic_labels.csv data/windows/one_sentence/topic_info.csv; do
    [ -f "$p" ] && sha256sum "$p" || echo "MISSING  $p"
  done
  find data/label_sheets_fixed -type f \( -name "*.csv" -o -name "*.parquet" -o -name "*.xlsx" \) -print0 | sort -z | xargs -0 -r sha256sum
} > "$OUT.partial"
mv -n "$OUT.partial" "$OUT"
wc -l "$OUT"; echo "DONE $OUT"
