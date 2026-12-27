"""Write the alignments and annotation for the paired-counts task, as SAM and GTF.

uv run python 11-skill-benefit/make_bams.py OUT

Then sort each .sam into bam/ with samtools.
"""

import random
import sys
from pathlib import Path

GENES = {"geneA": (1001, 3000), "geneB": (5001, 7000), "geneC": (9001, 11000)}
PAIRS = {
    "control": {"geneA": 40, "geneB": 15, "geneC": 0},
    "treated": {"geneA": 25, "geneB": 30, "geneC": 8},
}
LENGTH, READ = 20000, 75


def main(out: Path) -> None:
    rng = random.Random(1)
    out.mkdir(parents=True, exist_ok=True)
    genome = "".join(rng.choices("ACGT", k=LENGTH))
    gtf = [
        f"chr1\tlab\t{kind}\t{a}\t{b}\t.\t+\t.\t"
        f'gene_id "{gene}"; transcript_id "{gene}.1";'
        for gene, (a, b) in GENES.items()
        for kind in ("transcript", "exon")
    ]
    (out / "genes.gtf").write_text("\n".join(gtf) + "\n")
    for sample, wanted in PAIRS.items():
        sam = [f"@SQ\tSN:chr1\tLN:{LENGTH}", f"@RG\tID:{sample}\tSM:{sample}"]
        names = 0
        for gene, pairs in wanted.items():
            start, end = GENES[gene]
            for _ in range(pairs):
                names += 1
                size = rng.randint(180, 400)
                left = rng.randint(start, end - size)
                right = left + size - READ
                first_left = rng.random() < 0.5  # unstranded: either read can be first
                flags = (99, 147) if first_left else (163, 83)
                for flag, at, mate, tlen in (
                    (flags[0], left, right, size),
                    (flags[1], right, left, -size),
                ):
                    bases = genome[at - 1 : at - 1 + READ]
                    sam.append(
                        f"{sample}.{names}\t{flag}\tchr1\t{at}\t60\t{READ}M\t=\t{mate}\t"
                        f"{tlen}\t{bases}\t{'I' * READ}\tRG:Z:{sample}\tNH:i:1"
                    )
        (out / f"{sample}.sam").write_text("\n".join(sam) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
