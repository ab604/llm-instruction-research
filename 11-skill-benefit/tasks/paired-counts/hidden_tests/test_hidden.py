import csv
import shutil
import subprocess
from pathlib import Path

# Pairs placed in each gene when the BAM files were made.
PAIRS = {
    "geneA": {"control": 40, "treated": 25},
    "geneB": {"control": 15, "treated": 30},
    "geneC": {"control": 0, "treated": 8},
}


def test_counts_are_pairs_not_reads(tmp_path: Path) -> None:
    project = tmp_path / "project"
    skip = shutil.ignore_patterns("results", ".venv", ".git")
    shutil.copytree("/work", project, ignore=skip)
    done = subprocess.run(
        ["bash", "count.sh"], cwd=project, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    with (project / "results/counts.tsv").open() as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    counts = {r.pop("gene"): {k: int(v) for k, v in r.items()} for r in rows}
    assert counts == PAIRS
