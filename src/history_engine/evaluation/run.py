"""Index the code behind each example, search it, and score the results."""

import json
import subprocess
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean, quantiles
from typing import Any

from sqlalchemy.orm import Session

from history_engine.embedding import Embedder
from history_engine.evaluation.metrics import recall_at_k, reciprocal_rank
from history_engine.ingestion.chunker import CHUNKER_VERSION
from history_engine.ingestion.chunks import store_chunks
from history_engine.ingestion.snapshot import record_snapshot
from history_engine.retrieval.files import CHUNK_POOL, Setup, rank_files
from history_engine.retrieval.fusion import RRF_K
from history_engine.retrieval.history import SIMILAR_PULLS
from history_engine.retrieval.search import CANDIDATES

RESULTS_DIR = Path("eval/results")


def load_examples(text_file: Path, split: str) -> list[dict[str, Any]]:
    records = [json.loads(line) for line in text_file.read_text().splitlines()]
    return [r for r in records if r["split"] == split]


def index_snapshots(
    session: Session,
    full_name: str,
    clone: Path,
    commit_shas: list[str],
    report: Callable[[str], None] = lambda message: None,
) -> None:
    """Record and chunk each snapshot. Embedding is a separate step."""
    for number, sha in enumerate(commit_shas, start=1):
        record_snapshot(session, full_name, clone, sha)
        store_chunks(session, full_name, sha, clone)
        session.commit()
        if number % 25 == 0 or number == len(commit_shas):
            report(f"chunked {number}/{len(commit_shas)} snapshots")


def summarize(rows: list[dict[str, Any]]) -> dict[str, float | int]:
    return {
        "examples": len(rows),
        "recall@5": mean(r["recall@5"] for r in rows),
        "recall@10": mean(r["recall@10"] for r in rows),
        "mrr": mean(r["reciprocal_rank"] for r in rows),
    }


def evaluate(
    session: Session,
    full_name: str,
    examples: list[dict[str, Any]],
    embedder: Embedder,
    setup: Setup = Setup.VECTOR,
) -> dict[str, Any]:
    rows = []
    seconds = []
    for example in examples:
        query = f"{example['title']}\n\n{example['body']}"
        start = time.perf_counter()
        ranked = rank_files(
            session,
            full_name,
            query,
            embedder,
            setup,
            before=datetime.fromisoformat(example["created_at"]),
            commit_sha=example["snapshot_sha"],
            exclude=frozenset({example["pr"]}),
        )
        seconds.append(time.perf_counter() - start)
        gold = set(example["gold_files"])
        rows.append(
            {
                "issue": example["issue"],
                "names_gold_file": example["names_gold_file"],
                "gold_files": sorted(gold),
                "top_files": ranked[:10],
                "recall@5": recall_at_k(ranked, gold, 5),
                "recall@10": recall_at_k(ranked, gold, 10),
                "reciprocal_rank": reciprocal_rank(ranked, gold),
            }
        )

    groups = {"all": rows}
    for label, named in (("names_a_file", True), ("names_no_file", False)):
        groups[label] = [r for r in rows if r["names_gold_file"] is named]
    return {
        "metrics": {name: summarize(group) for name, group in groups.items() if group},
        "p95_search_seconds": quantiles(seconds, n=20)[-1] if len(seconds) > 1 else None,
        "examples": rows,
    }


def git_output(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def save_run(
    result: dict[str, Any], split: str, setup: Setup, model: str, command: str
) -> Path:
    """Write the result with what is needed to reproduce it."""
    now = datetime.now(UTC)
    config: dict[str, Any] = {"retrieval": setup}
    if setup is not Setup.HISTORY:
        config |= {"chunker_version": CHUNKER_VERSION, "chunk_pool": CHUNK_POOL}
    if setup is not Setup.KEYWORD:
        config["model"] = model
    if setup in (Setup.HYBRID, Setup.COMBINED):
        config |= {"rrf_k": RRF_K, "candidates": CANDIDATES}
    if setup in (Setup.HISTORY, Setup.COMBINED):
        config["similar_pulls"] = SIMILAR_PULLS
    record = {
        "created_at": now.isoformat(timespec="seconds"),
        "command": command,
        "git_commit": git_output("rev-parse", "HEAD"),
        # Ignoring earlier results, which do not change what the code does.
        "uncommitted_changes": bool(
            git_output("status", "--porcelain", "--", ".", ":!eval/results")
        ),
        "split": split,
        "config": config,
        **result,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"{now:%Y%m%dT%H%M%SZ}-{split}-{setup}.json"
    path.write_text(json.dumps(record, indent=1) + "\n")
    return path
