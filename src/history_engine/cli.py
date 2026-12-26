"""Command line entry point."""

import argparse
import re
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from history_engine.config import Settings
from history_engine.ingestion import git
from history_engine.ingestion.chunks import store_chunks
from history_engine.ingestion.snapshot import record_snapshot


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


def main() -> None:
    parser = argparse.ArgumentParser(prog="history-engine")
    commands = parser.add_subparsers(required=True)
    index = commands.add_parser("index", help="record a snapshot of a GitHub repo")
    index.add_argument("repo", type=repo_name, metavar="owner/name")
    index.add_argument("--commit", help="index this commit instead of the latest")
    index.set_defaults(run=run_index)

    args = parser.parse_args()
    args.run(args)
