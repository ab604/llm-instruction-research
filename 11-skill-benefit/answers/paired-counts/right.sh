set -euo pipefail
mkdir -p results
featureCounts -p --countReadPairs -s 0 -a ref/genes.gtf -o results/raw.txt bam/*.bam
grep -v '^#' results/raw.txt | cut -f1,7- |
  sed -e '1s/Geneid/gene/' -e '1s#bam/##g' -e '1s/\.bam//g' > results/counts.tsv
