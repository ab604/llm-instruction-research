from pathlib import Path

import pytest

from agentprobe.cli import main


@pytest.fixture
def logs(tmp_path: Path, user, assistant, bash) -> Path:
    folder = tmp_path / "logs"
    folder.mkdir()
    lines = [
        user("add a thing"),
        assistant(bash("python a.py")),
        user("no, use uv"),
        assistant(bash("uv run pytest"), id="m2", model="model-b"),
    ]
    (folder / "s1.jsonl").write_text("\n".join(lines))
    return folder


def test_audit_splits_by_model(logs: Path, tmp_path: Path, capsys) -> None:
    main(["audit", str(logs), "--out", str(tmp_path / "out")])
    header, *rows = capsys.readouterr().out.splitlines()
    table = {
        r.split(",")[0]: dict(zip(header.split(","), r.split(","), strict=True))
        for r in rows
    }
    assert table["model-a"]["python_bare"] == "1"
    assert table["model-a"]["correction_candidates"] == "0"
    assert table["model-b"]["python_uv_run"] == "1"
    assert table["model-b"]["correction_candidates"] == "1"


def test_summary_holds_no_session_text(logs: Path, tmp_path: Path, capsys) -> None:
    main(["audit", str(logs), "--out", str(tmp_path / "out")])
    assert "use uv" not in capsys.readouterr().out
    assert "use uv" in (tmp_path / "out/correction_candidates.csv").read_text()


def test_audit_needs_logs(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        main(["audit", str(tmp_path), "--out", str(tmp_path)])


def test_forked_history_counted_once(tmp_path: Path, user, capsys) -> None:
    line = user("hello", timestamp="2026-01-01T00:00:00Z")
    for name in ("a", "b"):
        (tmp_path / f"{name}.jsonl").write_text(line)
    main(["audit", str(tmp_path), "--out", str(tmp_path / "out")])
    assert (tmp_path / "out/sessions.csv").read_text().count("unknown") == 1
