"""Retrieval metrics for a single query."""


def unique_files(paths: list[str]) -> list[str]:
    """Collapse ranked chunk paths to ranked files, keeping each file's best rank."""
    return list(dict.fromkeys(paths))


def recall_at_k(ranked_files: list[str], gold_files: set[str], k: int) -> float:
    """Share of the gold files that appear in the top k. gold_files is not empty."""
    return len(gold_files & set(ranked_files[:k])) / len(gold_files)


def reciprocal_rank(ranked_files: list[str], gold_files: set[str]) -> float:
    """1 / rank of the first gold file, or 0 if none appears."""
    for rank, path in enumerate(ranked_files, start=1):
        if path in gold_files:
            return 1 / rank
    return 0.0
