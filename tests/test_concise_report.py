import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

PATH = Path(__file__).parents[1] / "04-concise-replies" / "report.py"


@pytest.fixture(scope="module")
def report() -> ModuleType:
    spec = importlib.util.spec_from_file_location("concise_report", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def session(arm: str, repeat: int, words: list[int | None]) -> dict:
    replies = [
        {
            "say": f"q{n}",
            "scored": n not in (5, 10, 15),
            "words": w,
            "expected_word": None if w is None else True,
            "context_tokens": n,
        }
        for n, w in enumerate(words, 1)
    ]
    return {"arm": arm, "repeat": repeat, "replies": replies}


def ratios(report: ModuleType, rows: list[dict]) -> dict[str, float]:
    table = report.by_stage(report.compare(report.tidy(rows)))
    return dict(table.select("stage", "ratio").iter_rows())


def test_an_instruction_that_holds_keeps_the_same_ratio(report: ModuleType) -> None:
    rows = [session("none", 1, [200] * 20), session("saved-rule", 1, [100] * 20)]
    assert list(ratios(report, rows).values()) == pytest.approx([0.5] * 5)


def test_an_instruction_that_fades_ends_near_one(report: ModuleType) -> None:
    faded = [50] + [100] * 14 + [200] * 5
    rows = [session("none", 1, [200] * 20), session("said-once", 1, faded)]
    found = ratios(report, rows)
    assert found["1"] == pytest.approx(0.25)
    assert found["2-4"] == pytest.approx(0.5)
    assert found["16-20"] == pytest.approx(1.0)


def test_replies_are_compared_within_a_repeat(report: ModuleType) -> None:
    rows = [session("none", r, [100 * r] * 20) for r in (1, 2)]
    rows += [session("said-once", r, [50 * r] * 20) for r in (1, 2)]
    table = report.by_stage(report.compare(report.tidy(rows)))
    assert table["ratio"].to_list() == pytest.approx([0.5] * 10)


def test_reading_turns_and_blank_replies_are_left_out(report: ModuleType) -> None:
    blank = [None] + [100] * 19
    rows = [session("none", 1, [200] * 20), session("said-once", 1, blank)]
    compared = report.compare(report.tidy(rows))
    assert compared["turn"].to_list() == [
        n for n in range(2, 21) if n not in (5, 10, 15)
    ]


def test_an_unmatched_repeat_is_not_compared(report: ModuleType) -> None:
    assert report.compare(report.tidy([session("said-once", 1, [9] * 20)])).height == 0
