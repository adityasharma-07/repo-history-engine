"""Reciprocal Rank Fusion."""

from collections.abc import Hashable, Sequence

# The usual starting value. A larger k flattens the gap between neighbouring ranks.
RRF_K = 60


def rrf[Key: Hashable](
    rankings: Sequence[Sequence[Key]], k: int = RRF_K
) -> list[tuple[Key, float]]:
    """Each list adds 1 / (k + rank) to the items in it, with ranks from 1.

    Only ranks are used, because the lists' own scores are on different scales.
    Ties keep the order in which items were first seen.
    """
    scores: dict[Key, float] = {}
    for ranking in rankings:
        for rank, key in enumerate(ranking, start=1):
            scores[key] = scores.get(key, 0.0) + 1 / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)
