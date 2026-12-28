"""Command line entry point."""

import argparse
import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from history_engine.agent.loop import Step, answer
from history_engine.agent.model import ModelError, OllamaModel
from history_engine.agent.tools import Tools
from history_engine.config import Settings
from history_engine.embedding import FastEmbedder
from history_engine.evaluation import why
from history_engine.evaluation.build import build, save
from history_engine.evaluation.compare import compare
from history_engine.evaluation.run import (
    evaluate,
    index_snapshots,
    load_examples,
    save_run,
)
from history_engine.ingestion import git
from history_engine.ingestion.chunks import store_chunks
from history_engine.ingestion.embeddings import embed_chunks
from history_engine.ingestion.github import merged_pulls
from history_engine.ingestion.history import embed_history, store_pulls
from history_engine.ingestion.snapshot import record_snapshot
from history_engine.retrieval.files import Setup, rank_files
from history_engine.retrieval.search import (
    Mode,
    RepoNotIndexed,
    find_snapshot,
    search_code,
)


def repo_name(value: str) -> str:
    if not re.fullmatch(r"[\w-]+/(?!\.\.?$)[\w.-]+", value):
        raise argparse.ArgumentTypeError("expected owner/name")
    return value


def run_index(args: argparse.Namespace) -> None:
    clone = git.clone_path(args.repo)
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
            session, args.repo, [result.commit_sha], FastEmbedder(), report=print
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
                session,
                args.repo,
                args.query,
                FastEmbedder(),
                args.limit,
                mode=args.mode,
            )
        except RepoNotIndexed:
            raise SystemExit(f"{args.repo} is not indexed") from None
    for hit in results:
        where = f"{hit.path}:{hit.start_line}-{hit.end_line}"
        name = hit.symbol or f"({hit.kind})"
        print(f"{hit.score:.3f}  {printable(where)}  {printable(name)}")


def print_step(step: Step) -> None:
    arguments = ", ".join(f"{name}={value!r}" for name, value in step.arguments.items())
    outcome = step.error or f"{len(step.sources)} found"
    line = f"{step.tool}({arguments}) -> {outcome}, {step.seconds:.1f}s"
    print(printable(line), flush=True)


def run_ask(args: argparse.Namespace) -> None:
    settings = Settings()
    model = OllamaModel(
        settings.chat_model, settings.ollama_url, settings.chat_context_tokens
    )
    clone = git.clone_path(args.repo)
    with Session(create_engine(settings.database_url)) as session:
        try:
            tools = Tools(session, args.repo, clone, FastEmbedder())
            result = answer(args.question, tools, model, report=print_step)
        except RepoNotIndexed:
            raise SystemExit(f"{args.repo} is not indexed") from None
        except ModelError as error:
            raise SystemExit(printable(str(error))) from None

    print()
    for line in result.text.splitlines():
        print(printable(line))
    print()
    if result.cited:
        for source in result.cited:
            print(f"[{printable(source.id)}] {printable(source.url)}")
    else:
        print("No sources are cited.")
    if result.rejected:
        print(f"removed citations that were never retrieved: {len(result.rejected)}")
    if result.limit:
        print(f"stopped searching at the {result.limit} limit")
    print(
        f"{result.seconds:.0f}s, {result.prompt_tokens} prompt and "
        f"{result.output_tokens} output tokens"
    )


def run_fetch_history(args: argparse.Namespace) -> None:
    with Session(create_engine(Settings().database_url)) as session:
        added = store_pulls(session, args.repo, merged_pulls(args.repo), report=print)
        print(f"pull requests added: {added}")
        embedded = embed_history(session, args.repo, FastEmbedder(), report=print)
        print(f"embeddings added: {embedded}")


def run_files(args: argparse.Namespace) -> None:
    with Session(create_engine(Settings().database_url)) as session:
        try:
            paths = rank_files(
                session,
                args.repo,
                args.query,
                FastEmbedder(),
                args.setup,
                before=datetime.now(UTC),
            )
        except RepoNotIndexed:
            raise SystemExit(f"{args.repo} is not indexed") from None
    for path in paths[:10]:
        print(printable(path))


def run_eval_build(args: argparse.Namespace) -> None:
    clone = git.clone_path(args.repo)
    examples, rejected = build(args.repo, args.pairs, clone)
    text_file = Path("data/eval") / f"{args.repo.split('/')[1]}.jsonl"
    manifest = save(args.repo, examples, text_file)
    print(f"examples: {len(examples)} -> {manifest} (with text: {text_file})")
    for reason, number in rejected.most_common():
        print(f"rejected, {reason}: {number}")


def dev_text_file(repo: str) -> Path:
    return Path("data/eval") / f"{repo.split('/')[1]}.jsonl"


def run_eval_index(args: argparse.Namespace) -> None:
    clone = git.clone_path(args.repo)
    examples = load_examples(dev_text_file(args.repo), args.split)
    shas = sorted({e["snapshot_sha"] for e in examples})
    with Session(create_engine(Settings().database_url)) as session:
        index_snapshots(session, args.repo, clone, shas, report=print)
        if not args.no_embed:
            added = embed_chunks(session, args.repo, shas, FastEmbedder(), report=print)
            print(f"embeddings added: {added}")


def run_eval(args: argparse.Namespace) -> None:
    examples = load_examples(dev_text_file(args.repo), args.split)
    embedder = FastEmbedder()
    with Session(create_engine(Settings().database_url)) as session:
        result = evaluate(session, args.repo, examples, embedder, args.mode)
    command = (
        f"history-engine eval-run {args.repo} --split {args.split} --mode {args.mode}"
    )
    path = save_run(result, args.split, args.mode, embedder.model, command)
    print(json.dumps(result["metrics"], indent=2))
    print(f"p95 search seconds: {result['p95_search_seconds']:.2f}")
    print(f"saved: {path}")


def run_eval_compare(args: argparse.Namespace) -> None:
    for metric, (difference, low, high) in compare(args.baseline, args.other).items():
        print(f"{metric}: {difference:+.3f}  (95% interval {low:+.3f} to {high:+.3f})")


def run_why(args: argparse.Namespace) -> None:
    settings = Settings()
    model = OllamaModel(
        settings.chat_model, settings.ollama_url, settings.chat_context_tokens
    )
    questions = json.loads(why.QUESTIONS.read_text())
    with Session(create_engine(settings.database_url)) as session:
        tools = Tools(session, args.repo, git.clone_path(args.repo), FastEmbedder())
        result = why.run(questions, tools, model, report=print)
    print(f"saved: {result}")
    print(f"to grade: {why.write_sheet(result)}")


def run_why_score(args: argparse.Namespace) -> None:
    for line in why.score(args.results, why.SHEET.read_text()):
        print(line)


def run_mcp(args: argparse.Namespace) -> None:
    # Imported here so that other commands do not load the MCP SDK.
    from history_engine.mcp_server import create_server

    # An MCP client starts this from its own folder, and data/ and .env are
    # found relative to this project.
    os.chdir(Path(__file__).resolve().parents[2])
    engine = create_engine(Settings().database_url)
    with Session(engine) as session:
        try:
            find_snapshot(session, args.repo, None)
        except RepoNotIndexed:
            raise SystemExit(f"{args.repo} is not indexed") from None
    server = create_server(
        args.repo, git.clone_path(args.repo), lambda: Session(engine), FastEmbedder
    )
    server.run()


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
    search.add_argument("--mode", type=Mode, choices=list(Mode), default=Mode.VECTOR)
    search.set_defaults(run=run_search)

    ask = commands.add_parser("ask", help="answer a question, with sources")
    ask.add_argument("repo", type=repo_name, metavar="owner/name")
    ask.add_argument("question")
    ask.set_defaults(run=run_ask)

    mcp = commands.add_parser("mcp", help="serve the lookups over MCP on stdio")
    mcp.add_argument("repo", type=repo_name, metavar="owner/name")
    mcp.set_defaults(run=run_mcp)

    history = commands.add_parser("fetch-history", help="store merged pull requests")
    history.add_argument("repo", type=repo_name, metavar="owner/name")
    history.set_defaults(run=run_fetch_history)

    files = commands.add_parser("files", help="list the files likely to be relevant")
    files.add_argument("repo", type=repo_name, metavar="owner/name")
    files.add_argument("query")
    files.add_argument("--setup", type=Setup, choices=list(Setup), default=Setup.COMBINED)
    files.set_defaults(run=run_files)

    examples = commands.add_parser("eval-build", help="build evaluation examples")
    examples.add_argument("repo", type=repo_name, metavar="owner/name")
    examples.add_argument(
        "--pairs", type=Path, required=True, help="--out file of check_repos.py"
    )
    examples.set_defaults(run=run_eval_build)

    for name, handler, text in (
        ("eval-index", run_eval_index, "index the code behind the examples"),
        ("eval-run", run_eval, "score search on the examples"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("repo", type=repo_name, metavar="owner/name")
        command.add_argument("--split", choices=["dev", "test"], default="dev")
        command.set_defaults(run=handler)
        if name == "eval-index":
            command.add_argument("--no-embed", action="store_true")
        else:
            command.add_argument(
                "--mode", type=Setup, choices=list(Setup), default=Setup.VECTOR
            )

    difference = commands.add_parser("eval-compare", help="compare two saved runs")
    difference.add_argument("baseline", type=Path)
    difference.add_argument("other", type=Path)
    difference.set_defaults(run=run_eval_compare)

    questions = commands.add_parser("why-run", help="answer the why questions")
    questions.add_argument("repo", type=repo_name, metavar="owner/name")
    questions.set_defaults(run=run_why)

    scores = commands.add_parser("why-score", help="total the filled grading sheet")
    scores.add_argument("results", type=Path, help="file saved by why-run")
    scores.set_defaults(run=run_why_score)

    args = parser.parse_args()
    args.run(args)
