"""PII scrubbing and prompt-injection screening, both deterministic. Applied BEFORE any text reaches a model or a report."""

import re

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\d)(?:\+?1[ -.]?)?\(?\d{3}\)?[ -.]?\d{3}[ -.]?\d{4}(?!\d)")
ORDER = re.compile(r"(?:order\s*)?#\s?\d{6,}", re.I)
CARD = re.compile(r"\b(?:\d[ -]?){13,16}\b")
INJECTION = re.compile(
    r"(ignore|disregard|forget|override)\b.{0,40}\b(instruction|rule|prompt|polic)\w*|\b(system|assistant)\s*:|you must (say|output|label|classify)|"
    r"label (every|all) review|classify (every|all)|delete .{0,30}themes", re.I)


def scrub(text: str) -> str:
    text = EMAIL.sub("[email]", text)
    text = ORDER.sub("[order]", text)
    text = CARD.sub("[card]", text)
    return PHONE.sub("[phone]", text)


def looks_like_injection(text: str) -> bool:
    return bool(INJECTION.search(text))
