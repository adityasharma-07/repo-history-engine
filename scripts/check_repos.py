"""Count usable issue/PR pairs in candidate repos (Stage 0 repo choice).

A pair is usable when a merged PR
  - closes exactly one issue, in the same repo,
  - modified 1 to 5 existing, non-test Python files,
  - was not opened by a bot.
Each issue is counted once.

Usage:
    python3 scripts/check_repos.py pallets/click encode/httpx
    python3 scripts/check_repos.py --max-prs 200 pallets/click   # quick look

Token: $GITHUB_TOKEN, falling back to `gh auth token`.
Standard library only, so it runs before the project has any dependencies.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Iterator
from pathlib import PurePosixPath
from typing import Any

API_URL = "https://api.github.com/graphql"
PAGE_SIZE = 40
MAX_ATTEMPTS = 4

QUERY = """
query($owner: String!, $name: String!, $first: Int!, $after: String) {
  repository(owner: $owner, name: $name) {
    nameWithOwner
    licenseInfo { spdxId }
    defaultBranchRef { name }
    pullRequests(states: MERGED, first: $first, after: $after,
                 orderBy: {field: CREATED_AT, direction: DESC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        number
        mergedAt
        baseRefName
        author { __typename }
        mergeCommit { parents { totalCount } }
        closingIssuesReferences(first: 5) {
          totalCount
          nodes { number title body createdAt repository { nameWithOwner } }
        }
        files(first: 100) {
          totalCount
          nodes { path changeType }
        }
      }
    }
  }
}
"""


def is_test_file(path: str) -> bool:
    p = PurePosixPath(path)
    dirs = p.parts[:-1]
    if "tests" in dirs or "test" in dirs:
        return True
    # pytest keeps its tests in a top-level testing/ directory.
    if dirs[:1] == ("testing",):
        return True
    return (
        p.name == "conftest.py" or p.name.startswith("test_") or p.stem.endswith("_test")
    )


def gold_files(files: list[dict[str, str]]) -> list[str]:
    """Existing non-test Python files the PR modified (added files can't be found)."""
    return [
        f["path"]
        for f in files
        if f["changeType"] == "MODIFIED"
        and f["path"].endswith(".py")
        and not is_test_file(f["path"])
    ]


def names_a_gold_file(issue_text: str, paths: list[str]) -> bool:
    """Loose check: the issue mentions a correct file by path or file name."""
    for path in paths:
        name = PurePosixPath(path).name
        if path in issue_text or (name != "__init__.py" and name in issue_text):
            return True
    return False


def classify(pr: dict[str, Any], repo: str) -> str:
    """Return 'usable', or the first reason the PR is rejected."""
    author = pr["author"]
    if author and author["__typename"] == "Bot":
        return "bot author"
    refs = pr["closingIssuesReferences"]
    if refs["totalCount"] == 0:
        return "no linked issue"
    if refs["totalCount"] > 1:
        return "several linked issues"
    issue = refs["nodes"][0] if refs["nodes"] else None
    # The node is missing when the token cannot see the linked issue.
    if issue is None or issue["repository"]["nameWithOwner"].lower() != repo.lower():
        return "issue in another repo or hidden"
    if issue["createdAt"] >= pr["mergedAt"]:
        return "issue opened after merge"
    if pr["files"]["totalCount"] > len(pr["files"]["nodes"]):
        return "over 100 files"
    count = len(gold_files(pr["files"]["nodes"]))
    if count == 0:
        return "no modified non-test .py"
    if count > 5:
        return "over 5 modified non-test .py"
    return "usable"


def get_token() -> str:
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    result = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit("No token: set GITHUB_TOKEN or run `gh auth login`.")
    return result.stdout.strip()


def graphql(token: str, variables: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps({"query": QUERY, "variables": variables}).encode()
    request = urllib.request.Request(
        API_URL, data=body, headers={"Authorization": f"Bearer {token}"}
    )
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == MAX_ATTEMPTS:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == MAX_ATTEMPTS:
                raise
        else:
            if "errors" not in payload:
                data: dict[str, Any] = payload["data"]
                return data
            if attempt == MAX_ATTEMPTS:
                raise RuntimeError(payload["errors"])
        time.sleep(2**attempt)
    raise AssertionError("unreachable")


def merged_prs(
    token: str, repo: str, max_prs: int
) -> Iterator[tuple[dict[str, Any], dict[str, Any]]]:
    """Yield (repository info, PR), newest PR first. max_prs=0 means all."""
    owner, name = repo.split("/", 1)
    after = None
    seen = 0
    while True:
        data = graphql(
            token, {"owner": owner, "name": name, "first": PAGE_SIZE, "after": after}
        )
        info = data["repository"]
        page = info["pullRequests"]
        for pr in page["nodes"]:
            yield info, pr
            seen += 1
            if seen == max_prs:
                return
        print(f"  {repo}: {seen}/{page['totalCount']} PRs", file=sys.stderr)
        if not page["pageInfo"]["hasNextPage"]:
            return
        after = page["pageInfo"]["endCursor"]


def check_repo(token: str, repo: str, max_prs: int) -> dict[str, Any]:
    reasons: Counter[str] = Counter()
    pairs: dict[int, dict[str, Any]] = {}  # keyed by issue number
    info: dict[str, Any] = {}
    scanned = 0
    for info, pr in merged_prs(token, repo, max_prs):
        scanned += 1
        reason = classify(pr, info["nameWithOwner"])
        reasons[reason] += 1
        if reason != "usable":
            continue
        issue = pr["closingIssuesReferences"]["nodes"][0]
        paths = gold_files(pr["files"]["nodes"])
        previous = pairs.get(issue["number"])
        if previous and previous["merged_at"] <= pr["mergedAt"]:
            continue
        parents = pr["mergeCommit"]["parents"]["totalCount"] if pr["mergeCommit"] else 0
        pairs[issue["number"]] = {
            "issue": issue["number"],
            "pr": pr["number"],
            "merged_at": pr["mergedAt"],
            "gold_files": paths,
            "names_file": names_a_gold_file(f"{issue['title']}\n{issue['body']}", paths),
            "default_base": pr["baseRefName"] == info["defaultBranchRef"]["name"],
            "merge_commit_parents": parents,
        }
    found = list(pairs.values())
    dates = sorted(p["merged_at"][:10] for p in found)
    return {
        "repo": info.get("nameWithOwner", repo),
        "license": (info.get("licenseInfo") or {}).get("spdxId"),
        "merged_prs_scanned": scanned,
        "usable_pairs": len(found),
        "names_a_gold_file": sum(p["names_file"] for p in found),
        "non_default_base": sum(not p["default_base"] for p in found),
        "two_parent_merges": sum(p["merge_commit_parents"] == 2 for p in found),
        "usable_since_2022": sum(d >= "2022" for d in dates),
        "first_merged": dates[0] if dates else None,
        "last_merged": dates[-1] if dates else None,
        "rejected": {k: v for k, v in reasons.most_common() if k != "usable"},
        "pairs": found,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("repos", nargs="+", metavar="owner/name")
    parser.add_argument("--max-prs", type=int, default=0, help="newest N PRs only")
    parser.add_argument("--out", help="also write full results, with pairs, as JSON")
    args = parser.parse_args()

    token = get_token()
    results = [check_repo(token, repo, args.max_prs) for repo in args.repos]

    for result in results:
        summary = {k: v for k, v in result.items() if k != "pairs"}
        print(json.dumps(summary, indent=2))
    if args.out:
        with open(args.out, "w") as handle:
            json.dump({"max_prs": args.max_prs, "results": results}, handle, indent=2)


if __name__ == "__main__":
    main()
