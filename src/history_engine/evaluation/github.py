"""The few GitHub fields the evaluation needs, many issues per request."""

import json
from typing import Any

from history_engine.ingestion.github import ORIGINAL_TEXT, post, token

BATCH = 25

FIELDS = """
  i{n}: issue(number: {issue}) {{ {text} }}
  p{n}: pullRequest(number: {pr}) {{
    mergeCommit {{ oid }}
    commits(first: 100) {{ nodes {{ commit {{ oid }} }} }}
  }}
"""


def fetch_details(
    full_name: str, pairs: list[dict[str, Any]]
) -> list[tuple[dict[str, Any], list[str]]]:
    """For each pair: the issue, and the commit SHAs of the fixing PR."""
    owner, name = full_name.split("/", 1)
    auth = token()
    details = []
    for first in range(0, len(pairs), BATCH):
        batch = pairs[first : first + BATCH]
        fields = "".join(
            FIELDS.format(n=n, issue=int(p["issue"]), pr=int(p["pr"]), text=ORIGINAL_TEXT)
            for n, p in enumerate(batch)
        )
        head = f"repository(owner: {json.dumps(owner)}, name: {json.dumps(name)})"
        repository = post(auth, f"{{ {head} {{ {fields} }} }}")["repository"]
        for n in range(len(batch)):
            pull = repository[f"p{n}"]
            commits = [node["commit"]["oid"] for node in pull["commits"]["nodes"]]
            if pull["mergeCommit"]:
                commits.append(pull["mergeCommit"]["oid"])
            details.append((repository[f"i{n}"], commits))
    return details
