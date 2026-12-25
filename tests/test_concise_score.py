import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

from agentprobe.events import Trace

FOLDER = Path(__file__).parents[1] / "04-concise-replies"
KEY_POINTS = """
| Question | 1 | 2 | 3 |
|---|---|---|---|
| Mean? | adds up | divides | |
| Median? | sorts | takes the middle | resists outliers |

## Extras

| Question | Extra |
|---|---|
| Median? | also called P50 |
"""


@pytest.fixture(scope="module")
def score() -> ModuleType:
    spec = importlib.util.spec_from_file_location("concise_score", FOLDER / "score.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def replies(score: ModuleType) -> list:
    return [
        score.Reply(arm, repeat, 1, "What is a mean?", f"{arm} text {repeat}")
        for arm in ("none", "limit-rule")
        for repeat in range(1, 7)
    ]


def test_key_points_are_matched_to_questions_in_order(score: ModuleType) -> None:
    found = score.read_key_points(KEY_POINTS, ["What is a mean?", "And a median?"])
    assert found["What is a mean?"] == score.Points(["adds up", "divides"], [])
    assert found["And a median?"].extras == ["also called P50"]
    assert len(found["And a median?"].key) == 3


def test_a_question_without_key_points_is_refused(score: ModuleType) -> None:
    with pytest.raises(ValueError, match="2 rows of key points for 1 question"):
        score.read_key_points(KEY_POINTS, ["What is a mean?"])


def test_the_agreed_file_covers_every_question_in_the_task(score: ModuleType) -> None:
    points = score.agreed_points()
    assert len(points) == 17
    assert all(2 <= len(p.key) <= 3 for p in points.values())
    assert sum(len(p.extras) for p in points.values()) == 3
    edge = points["What is the edge effect on a 96-well plate?"]
    assert "Outer wells" in edge.key[0]


def test_batches_hold_every_reply_once(score: ModuleType, replies: list) -> None:
    batches = score.make_batches(replies, judging=1, size=5)
    assert [len(b.replies) for b in batches] == [5, 5, 2]
    judged = [r for b in batches for r in b.replies]
    assert sorted(judged, key=str) == sorted(replies, key=str)


def test_batches_are_repeatable_but_differ_between_judgings(
    score: ModuleType, replies: list
) -> None:
    first = score.make_batches(replies, judging=1)
    assert first == score.make_batches(replies[::-1], judging=1)
    assert first[0].replies != score.make_batches(replies, judging=2)[0].replies


def test_the_judge_is_not_told_the_arm(score: ModuleType) -> None:
    reply = score.Reply("limit-rule", 4, 1, "What is a mean?", "Add and divide.")
    batch = score.Batch(1, "What is a mean?", 0, (reply,))
    prompt = score.judge_prompt(batch, score.Points(["adds up"], ["extra"]))
    assert "Add and divide." in prompt
    assert "limit-rule" not in prompt


@pytest.mark.parametrize(
    ("quote", "expected"),
    [("divide by n", True), (None, False), ("multiply by n", None), ("", None)],
    ids=["quoted", "absent", "invented", "blank"],
)
def test_a_point_counts_only_with_a_real_quote(
    score: ModuleType, quote: str | None, expected: bool | None
) -> None:
    assert score.check_quote(quote, "Add up, then **divide\nby n**.") is expected


def test_verdicts_split_key_points_from_extras(score: ModuleType) -> None:
    reply = score.Reply("none", 1, 1, "q", "Add then divide")
    batch = score.Batch(1, "q", 0, (reply,))
    answer = '```json\n{"R1": {"1": "Add", "2": null, "3": "divide"}}\n```'
    [row] = score.read_verdicts(answer, batch, score.Points(["a", "b"], ["c"]))
    assert row["points"] == [True, False]
    assert row["extras"] == [True]
    assert "text" not in row


@pytest.mark.parametrize(
    "answer",
    [
        "no idea",
        '{"R2": {"1": null}}',
        '{"R1": {}}',
        '{"R1": null}',
        '{"R1": {"1": 3}}',
    ],
    ids=["not json", "wrong reply", "missing point", "no points", "not a quote"],
)
def test_an_unusable_judgement_is_refused(score: ModuleType, answer: str) -> None:
    batch = score.Batch(1, "q", 0, (score.Reply("none", 1, 1, "q", "text"),))
    with pytest.raises(ValueError, match="judge"):
        score.read_verdicts(answer, batch, score.Points(["a"], []))


def test_a_stopped_scoring_resumes(
    score: ModuleType, replies: list, tmp_path: Path
) -> None:
    calls = []

    def judge(batch, points):
        calls.append(batch.id)
        labels = [f"R{n}" for n in range(1, len(batch.replies) + 1)]
        answer = json.dumps({x: {"1": "text"} for x in labels})
        return Trace(events=[], model="judge", answer=answer, cost_usd=0.1)

    out = tmp_path / "scores.jsonl"
    points = {"What is a mean?": score.Points(["a"], [])}
    batches = score.make_batches(replies, judging=1, size=5)
    assert score.score_all(batches, points, out, judge, limit=1) == 1
    assert score.score_all(batches, points, out, judge) == 2
    assert len(set(calls)) == 3
    assert len(out.read_text().splitlines()) == 3


def test_share_of_points_weights_every_point_alike(score: ModuleType) -> None:
    row = {"arm": "none", "turn": 1, "say": "q", "extras": []}
    replies = [
        row | {"repeat": 1, "points": [True, True, False]},
        row | {"repeat": 1, "points": [False, None]},
        row | {"repeat": 2, "points": [True]},
    ]
    table = score.tidy_scores([{"judging": 1, "replies": replies}])
    shares = score.share(table, "arm", "repeat")
    assert shares["share"].to_list() == pytest.approx([0.5, 1.0])
    assert shares["points"].to_list() == [4, 1]


def test_agreement_compares_the_same_point_between_judgings(score: ModuleType) -> None:
    def judging(number: int, points: list[bool | None]) -> dict:
        reply = {"arm": "none", "repeat": 1, "turn": 1, "say": "q", "extras": []}
        return {"judging": number, "replies": [reply | {"points": points}]}

    rows = [judging(1, [True, False, None]), judging(2, [True, True, True])]
    assert score.agreement(score.tidy_scores(rows)) == (1, 2)


def test_saved_replies_must_match_the_results(
    score: ModuleType, tmp_path: Path
) -> None:
    folder = tmp_path / "claude__m__medium__t__none__1"
    folder.mkdir()
    result = {"type": "result", "result": "two words", "total_cost_usd": 1}
    (folder / "trace-01.jsonl").write_text(json.dumps(result))
    row = {"agent": "claude", "model": "m", "effort": "medium", "task": "t"}
    row |= {"arm": "none", "repeat": 1}
    row["replies"] = [{"say": "q", "scored": True, "words": 2}]
    [reply] = score.load_replies([row], tmp_path)
    assert reply.text == "two words"
    row["replies"][0]["words"] = 9
    with pytest.raises(ValueError, match="does not match"):
        score.load_replies([row], tmp_path)
