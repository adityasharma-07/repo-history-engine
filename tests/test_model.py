import io
import json
import urllib.error
import urllib.request
from typing import Any

import pytest

from history_engine.agent.model import ModelError, OllamaModel


def serve(monkeypatch: pytest.MonkeyPatch, *statuses: int) -> list[float]:
    """Answer requests with these statuses, recording each temperature."""
    remaining = list(statuses)
    temperatures: list[float] = []

    def urlopen(request: Any, timeout: float) -> io.BytesIO:
        temperatures.append(json.loads(request.data)["options"]["temperature"])
        status = remaining.pop(0)
        if status != 200:
            raise urllib.error.HTTPError("", status, "", None, io.BytesIO(b"bad"))  # type: ignore[arg-type]
        return io.BytesIO(json.dumps({"message": {"content": "hi"}}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return temperatures


def chat() -> str:
    return OllamaModel("m", "http://ollama.test", 100).chat([], []).text


def test_an_unparsable_tool_call_is_tried_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    temperatures = serve(monkeypatch, 500, 200)
    assert chat() == "hi"
    assert temperatures == [0.0, 0.4]


@pytest.mark.parametrize("statuses,attempts", [((500, 500, 500), 3), ((404,), 1)])
def test_it_gives_up(
    monkeypatch: pytest.MonkeyPatch, statuses: tuple[int, ...], attempts: int
) -> None:
    temperatures = serve(monkeypatch, *statuses)
    with pytest.raises(ModelError):
        chat()
    assert len(temperatures) == attempts
