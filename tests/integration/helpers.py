import subprocess
from pathlib import Path

NAME = "test-owner/test-repo"


def run_git(work: Path, *args: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.test"]
    subprocess.run(
        ["git", "-C", str(work), *identity, "-c", "commit.gpgsign=false", *args],
        check=True,
        capture_output=True,
    )


def commit(work: Path, files: dict[str, str]) -> None:
    for path, content in files.items():
        (work / path).write_text(content)
    run_git(work, "add", "-A")
    run_git(work, "commit", "-m", "change")
