"""Answer the hand-graded questions two ways, and total the grades."""

import json
import random
import re
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any

from history_engine.agent.loop import Answer, answer, answer_once
from history_engine.agent.model import ChatModel, ModelError
from history_engine.agent.tools import Tools
from history_engine.evaluation.compare import bootstrap_interval
from history_engine.evaluation.run import RESULTS_DIR, git_output

QUESTIONS = Path("eval/why_questions.json")
SHEET = Path("eval/why_sheet.md")
SYSTEMS: dict[str, Callable[[str, Tools, ChatModel], Answer]] = {
    "loop": answer,
    "single search": answer_once,
}
GRADES = ("yes", "partly", "no")


def order(question_id: int) -> list[str]:
    """Which system is shown as A and which as B. Fixed, so it needs no key file."""
    names = list(SYSTEMS)
    random.Random(question_id).shuffle(names)
    return names


def run(
    questions: list[dict[str, Any]],
    tools: Tools,
    model: ChatModel,
    report: Callable[[str], None] = lambda message: None,
    directory: Path = RESULTS_DIR,
) -> Path:
    now = datetime.now(UTC)
    path = directory / f"{now:%Y%m%dT%H%M%SZ}-why.json"
    record: dict[str, Any] = {
        "created_at": now.isoformat(timespec="seconds"),
        "command": f"history-engine why-run {tools.full_name}",
        "git_commit": git_output("rev-parse", "HEAD"),
        # The blob of each source file, which pins down uncommitted code too.
        "code": {
            str(file): git_output("hash-object", str(file))
            for file in sorted(Path("src").rglob("*.py"))
        },
        "model": getattr(model, "name", None),
        "context_tokens": model.context_tokens,
        "snapshot": tools.commit_sha,
        "answers": [],
    }
    directory.mkdir(parents=True, exist_ok=True)
    for item in questions:
        for system, ask in SYSTEMS.items():
            entry: dict[str, Any] = {"id": item["id"], "system": system}
            try:
                result = ask(item["question"], tools, model)
                entry |= asdict(result)
                report(f"{item['id']}/{len(questions)} {system}: {result.seconds:.0f}s")
            except ModelError as error:
                entry["error"] = str(error)
                report(f"{item['id']}/{len(questions)} {system}: {error}")
            record["answers"].append(entry)
            # Saved as it goes, so an interrupted run keeps what it has.
            path.write_text(json.dumps(record, indent=1) + "\n")
    return path


def write_sheet(results: Path, sheet: Path = SHEET) -> Path:
    if sheet.exists():
        raise SystemExit(f"{sheet} exists; move it first so no grades are lost")
    answers = {
        (a["id"], a["system"]): a for a in json.loads(results.read_text())["answers"]
    }
    lines = [
        "# Grading",
        "",
        "After each colon write yes, partly or no.",
        "",
        "- correct: does it agree with the reference? Where the repository cannot",
        "  answer, yes means it said so and did not invent a reason.",
        "- supported: do the linked sources show what the answer claims? Write no",
        "  if it claims something and cites nothing.",
        "",
    ]
    for item in json.loads(QUESTIONS.read_text()):
        lines += [f"## {item['id']}. {item['question']}", ""]
        if item["answerable"]:
            lines += [f"Reference: {item['reference']} ({item['source']})", ""]
        else:
            lines += ["Reference: the repository does not answer this.", ""]
        for letter, system in zip("AB", order(item["id"]), strict=True):
            entry = answers[item["id"], system]
            text = entry.get("text", f"(failed: {entry.get('error')})")
            # Fenced, so model output cannot load images or restyle the sheet.
            lines += [f"### {letter}", "", "~~~~text", text, "~~~~", ""]
            lines += [f"- {s['id']}: <{s['url']}>" for s in entry.get("cited", [])]
            lines += ["", f"{item['id']}{letter} correct: "]
            lines += [f"{item['id']}{letter} supported: ", ""]
    sheet.write_text("\n".join(lines))
    return sheet


GRADE_LINE = re.compile(r"^(\d+)([AB]) (correct|supported):[ \t]*(\w*)[ \t]*$", re.M)


def score(results: Path, sheet: str) -> list[str]:
    questions = {item["id"]: item for item in json.loads(QUESTIONS.read_text())}
    answers = json.loads(results.read_text())["answers"]
    totals: dict[tuple[str, str], Counter[str]] = {}
    fenced = re.sub(r"^~~~~text$.*?^~~~~$", "", sheet, flags=re.M | re.S)
    right: dict[str, dict[int, bool]] = {name: {} for name in SYSTEMS}
    graded = 0
    for number, letter, what, grade in GRADE_LINE.findall(fenced):
        if not grade:
            continue
        if grade.lower() not in GRADES:
            raise SystemExit(f"{number}{letter} {what}: write yes, partly or no")
        item = questions[int(number)]
        system = order(item["id"])["AB".index(letter)]
        if what == "correct":
            what = "correct" if item["answerable"] else "declined"
        if what == "correct":
            right[system][item["id"]] = grade.lower() == "yes"
        totals.setdefault((system, what), Counter())[grade.lower()] += 1
        graded += 1
    if graded != 4 * len(questions):
        raise SystemExit(f"{graded} of {4 * len(questions)} grades are filled in")

    lines = []
    for (system, what), counts in sorted(totals.items()):
        shares = ", ".join(f"{g} {counts[g]}" for g in GRADES)
        lines.append(f"{system}, {what}: {shares} (of {sum(counts.values())})")
    loop, single = (right[name] for name in SYSTEMS)
    differences = [single[i] - loop[i] for i in sorted(loop)]
    low, high = bootstrap_interval(differences)
    lines.append(
        f"single search minus loop, share correct: {mean(differences):+.2f} "
        f"(95% interval {low:+.2f} to {high:+.2f})"
    )
    for system in SYSTEMS:
        mine = [a for a in answers if a["system"] == system and "error" not in a]
        seconds = sum(a["seconds"] for a in mine) / len(mine)
        tokens = sum(a["prompt_tokens"] + a["output_tokens"] for a in mine) / len(mine)
        lines.append(f"{system}: {seconds:.0f}s and {tokens:.0f} tokens per question")
    return lines
