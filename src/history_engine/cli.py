"""Command line entry point."""

import argparse
import re
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from history_engine.config import Settings
from history_engine.embedding import FastEmbedder
from history_engine.evaluation.build import build, save
from history_engine.ingestion import git
from history_engine.ingestion.chunks import store_chunks
from history_engine.ingestion.embeddings import embed_chunks
from history_engine.ingestion.snapshot import record_snapshot
from history_engine.retrieval.search import RepoNotIndexed, search_code


def repo_name(value: str) -> str:
    if not re.fullmatch(r"[\w-]+/(?!\.\.?$)[\w.-]+", value):
        raise argparse.ArgumentTypeError("expected owner/name")
    return value


def run_index(args: argparse.Namespace) -> None:
    clone = Path("data/repos") / f"{args.repo}.git"
    git.clone_or_fetch(f"https://github.com/{args.repo}.git", clone)

    engine = create_engine(Settings().database_url)
    with Session(engine) as session, session.begin():
        result = record_snapshot(session, args.repo, clone, args.commit)
        added = store_chunks(session, args.repo, result.commit_sha, clone)
    state = "recorded" if result.created else "already recorded"
    print(f"{args.repo} @ {result.commit_sha[:10]}: {state}, {result.file_count} files")
    print(f"chunks added: {added}")

    with Session(engine) as session:
        embedded = embed_chunks(
            session, args.repo, result.commit_sha, FastEmbedder(), report=print
        )
    print(f"embeddings added: {embedded}")


def printable(value: str) -> str:
    """Repo text is untrusted: keep control characters out of the terminal."""
    return "".join(c if c.isprintable() else "?" for c in value)


def run_search(args: argparse.Namespace) -> None:
    engine = create_engine(Settings().database_url)
    with Session(engine) as session:
        try:
            results = search_code(
                session, args.repo, args.query, FastEmbedder(), args.limit
            )
        except RepoNotIndexed:
            raise SystemExit(f"{args.repo} is not indexed") from None
    for hit in results:
        where = f"{hit.path}:{hit.start_line}-{hit.end_line}"
        name = hit.symbol or f"({hit.kind})"
        print(f"{hit.distance:.3f}  {printable(where)}  {printable(name)}")


def run_eval_build(args: argparse.Namespace) -> None:
    clone = Path("data/repos") / f"{args.repo}.git"
    examples, rejected = build(args.repo, args.pairs, clone)
    text_file = Path("data/eval") / f"{args.repo.split('/')[1]}.jsonl"
    manifest = save(args.repo, examples, text_file)
    print(f"examples: {len(examples)} -> {manifest} (with text: {text_file})")
    for reason, number in rejected.most_common():
        print(f"rejected, {reason}: {number}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="history-engine")
    commands = parser.add_subparsers(required=True)
    index = commands.add_parser("index", help="record a snapshot of a GitHub repo")
    index.add_argument("repo", type=repo_name, metavar="owner/name")
    index.add_argument("--commit", help="index this commit instead of the latest")
    index.set_defaults(run=run_index)

    search = commands.add_parser("search", help="search an indexed repo's code")
    search.add_argument("repo", type=repo_name, metavar="owner/name")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10, choices=range(1, 51))
    search.set_defaults(run=run_search)

    examples = commands.add_parser("eval-build", help="build evaluation examples")
    examples.add_argument("repo", type=repo_name, metavar="owner/name")
    examples.add_argument(
        "--pairs", type=Path, required=True, help="--out file of check_repos.py"
    )
    examples.set_defaults(run=run_eval_build)

    args = parser.parse_args()
    args.run(args)
