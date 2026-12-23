import json
from collections.abc import Callable
from typing import Any

import pytest

Row = dict[str, Any]


@pytest.fixture
def user() -> Callable[..., str]:
    def make(text: Any, **extra: Any) -> str:
        row = {
            "type": "user",
            "origin": {"kind": "human"},
            "message": {"content": text},
        }
        return json.dumps(row | extra)

    return make


@pytest.fixture
def assistant() -> Callable[..., str]:
    def make(
        *blocks: Row, id: str = "m1", model: str = "model-a", out: int = 5, **extra: Any
    ) -> str:
        message = {
            "id": id,
            "model": model,
            "content": list(blocks),
            "usage": {"output_tokens": out},
        }
        return json.dumps({"type": "assistant", "message": message} | extra)

    return make


@pytest.fixture
def bash() -> Callable[[str], Row]:
    return lambda command: {
        "type": "tool_use",
        "name": "Bash",
        "input": {"command": command},
    }
