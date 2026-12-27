"""GitHub's GraphQL API, and merged pull requests read through it."""

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

ATTEMPTS = 4
PAGE = 25

# The first edit and first rename hold the text as originally written.
ORIGINAL_TEXT = """
    createdAt title body
    firstEdit: userContentEdits(last: 1) { nodes { diff } }
    renames: timelineItems(first: 1, itemTypes: [RENAMED_TITLE_EVENT]) {
      nodes { ... on RenamedTitleEvent { previousTitle } }
    }
"""

PULLS_QUERY = """
query($owner: String!, $name: String!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(states: MERGED, first: PAGE_SIZE, after: $after) {
      pageInfo { hasNextPage endCursor }
      nodes { number url mergedAt files(first: 100) { nodes { path } } ORIGINAL_TEXT }
    }
  }
}
""".replace("PAGE_SIZE", str(PAGE)).replace("ORIGINAL_TEXT", ORIGINAL_TEXT)


def token() -> str:
    value = os.environ.get("GITHUB_TOKEN")
    if value:
        return value
    result = subprocess.run(
        ["gh", "auth", "token"], check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def post(
    auth: str, query: str, variables: dict[str, Any] | None = None
) -> dict[str, Any]:
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"Bearer {auth}"},
    )
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.load(response)
            if "errors" not in payload:
                data: dict[str, Any] = payload["data"]
                return data
            error: Exception = RuntimeError(payload["errors"])
        except urllib.error.HTTPError as http_error:
            if http_error.code < 500:
                raise
            error = http_error
        except (urllib.error.URLError, TimeoutError) as network_error:
            error = network_error
        if attempt == ATTEMPTS:
            raise error
        time.sleep(2**attempt)
    raise AssertionError("unreachable")


def original_title(item: dict[str, Any]) -> str:
    renames = item["renames"]["nodes"]  # oldest first
    title: str = renames[0]["previousTitle"] if renames else item["title"]
    return title


def original_body(item: dict[str, Any]) -> str | None:
    """The body as first written, or None if that version was deleted."""
    edits = item["firstEdit"]["nodes"]  # newest first, so last:1 is the oldest
    if not edits:
        return str(item["body"])  # never edited
    diff = edits[0]["diff"]
    return None if diff is None else str(diff)


def merged_pulls(full_name: str) -> Iterator[list[dict[str, Any]]]:
    """Every merged pull request, a page at a time."""
    owner, name = full_name.split("/", 1)
    auth = token()
    after = None
    while True:
        variables = {"owner": owner, "name": name, "after": after}
        pulls = post(auth, PULLS_QUERY, variables)["repository"]["pullRequests"]
        yield pulls["nodes"]
        if not pulls["pageInfo"]["hasNextPage"]:
            return
        after = pulls["pageInfo"]["endCursor"]
