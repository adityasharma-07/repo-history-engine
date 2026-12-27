"""Turn a question into a full-text query."""

import re

# Without these, an issue written in English matches nearly every chunk.
STOP_WORDS = frozenset(
    """
    a about after all also am an and any are as at be because been but by can could
    do does doing for from had has have how however i if in into is it its just me
    my no not of on once only or our out should so some such than that the their
    them then there these they this those to too up use using very was we were what
    when where which while who why will with would you your
    """.split()
)


def query_words(text: str) -> list[str]:
    """The words to search for, split the same way as the indexed code."""
    words: dict[str, None] = {}
    for word in re.findall(r"[A-Za-z0-9]+", text):
        parts = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", word)
        parts = re.sub(r"([A-Z])([A-Z][a-z])", r"\1 \2", parts)
        for candidate in (word, *parts.split()):
            lowered = candidate.lower()
            if len(lowered) > 1 and lowered not in STOP_WORDS:
                words[lowered] = None
    return list(words)


def or_query(text: str) -> str:
    """A to_tsquery string matching any of the words. Empty if there are none."""
    return " | ".join(query_words(text))
