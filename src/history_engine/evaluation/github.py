"""The few GitHub fields the evaluation needs, many issues per request."""

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from typing import Any

BATCH = 25
ATTEMPTS = 4

FIELDS = """
  i{n}: issue(number: {issue}) {{
    createdAt title body
    firstEdit: userContentEdits(last: 1) {{ nodes {{ diff }} }}
    renames: timelineItems(first: 1, itemTypes: [RENAMED_TITLE_EVENT]) {{
      nodes {{ ... on RenamedTitleEvent {{ previousTitle }} }}
    }}
  }}
  p{n}: pullRequest(number: {pr}) {{
    mergeCommit {{ oid }}
    commits(first: 100) {{ nodes {{ commit {{ oid }} }} }}
  }}
"""


def _token() -> str:
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    result = subprocess.run(
        ["gh", "auth", "token"], check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def _post(token: str, query: str) -> dict[str, Any]:
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"Bearer {token}"},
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


def fetch_details(
    full_name: str, pairs: list[dict[str, Any]]
) -> list[tuple[dict[str, Any], list[str]]]:
    """For each pair: the issue, and the commit SHAs of the fixing PR."""
    owner, name = full_name.split("/", 1)
    token = _token()
    details = []
    for first in range(0, len(pairs), BATCH):
        batch = pairs[first : first + BATCH]
        fields = "".join(
            FIELDS.format(n=n, issue=int(p["issue"]), pr=int(p["pr"]))
            for n, p in enumerate(batch)
        )
        head = f"repository(owner: {json.dumps(owner)}, name: {json.dumps(name)})"
        repository = _post(token, f"{{ {head} {{ {fields} }} }}")["repository"]
        for n in range(len(batch)):
            pull = repository[f"p{n}"]
            commits = [node["commit"]["oid"] for node in pull["commits"]["nodes"]]
            if pull["mergeCommit"]:
                commits.append(pull["mergeCommit"]["oid"])
            details.append((repository[f"i{n}"], commits))
    return details
