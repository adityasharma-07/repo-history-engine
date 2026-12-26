"""Build the examples for a repo from the pairs found by scripts/check_repos.py."""

import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from history_engine.evaluation.examples import Example, Rejected, build_example
from history_engine.evaluation.github import fetch_details
from history_engine.ingestion import git

# Issue text stays in data/. The committed manifest holds only facts about each
# example, so results can be traced without copying other people's writing.
MANIFEST_DIR = Path("eval")
TEXT_FIELDS = ("title", "body")


def build(
    full_name: str, pairs_file: Path, clone: Path
) -> tuple[list[Example], Counter[str]]:
    results = json.loads(pairs_file.read_text())["results"]
    [repo] = [r for r in results if r["repo"] == full_name]
    branch = git.default_branch(clone)

    examples: list[Example] = []
    rejected: Counter[str] = Counter()
    details = fetch_details(full_name, repo["pairs"])
    for pair, (issue, commits) in zip(repo["pairs"], details, strict=True):
        try:
            examples.append(build_example(pair, issue, commits, clone, branch))
        except Rejected as reason:
            rejected[str(reason)] += 1
    examples.sort(key=lambda e: (e.created_at, e.issue))
    return examples, rejected


def with_split(examples: list[Example]) -> list[dict[str, object]]:
    """Older half is dev, newer half is test. Examples must be sorted by date."""
    half = len(examples) // 2
    return [
        asdict(e) | {"split": "dev" if position < half else "test"}
        for position, e in enumerate(examples)
    ]


def save(full_name: str, examples: list[Example], text_file: Path) -> Path:
    records = with_split(examples)
    text_file.parent.mkdir(parents=True, exist_ok=True)
    text_file.write_text("".join(json.dumps(r) + "\n" for r in records))

    MANIFEST_DIR.mkdir(exist_ok=True)
    manifest = MANIFEST_DIR / f"{full_name.split('/')[1]}.jsonl"
    manifest.write_text(
        "".join(
            json.dumps({k: v for k, v in r.items() if k not in TEXT_FIELDS}) + "\n"
            for r in records
        )
    )
    return manifest
