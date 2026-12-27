import pytest

from history_engine.retrieval.fusion import rrf
from history_engine.retrieval.words import or_query, query_words


def test_rrf_adds_reciprocal_ranks() -> None:
    fused = rrf([["a", "b"], ["b", "c"]])
    assert [key for key, _ in fused] == ["b", "a", "c"]
    assert dict(fused)["b"] == pytest.approx(1 / 62 + 1 / 61)


def test_query_words() -> None:
    words = query_words("The getUserName of HTTPServer is in key_ctrl_i")
    assert words == [
        "getusername",
        "get",
        "user",
        "name",
        "httpserver",
        "http",
        "server",
        "key",
        "ctrl",
    ]
    assert or_query("!& |") == ""
