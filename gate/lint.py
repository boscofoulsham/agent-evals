"""Text checks on a message before it goes to a person for approval."""
import re

NEGATIVE_OPENER = re.compile(
    r"^(we don'?t have|we do not have|there isn'?t|there is no|there aren'?t|we haven'?t|we can'?t)\b",
    re.I,
)
CONTRAST = re.compile(
    r"\b(?:it|this|that)(?:'s|’s| is) not\b[^.!?]*?,\s*(?:it|this|that)(?:'s|’s| is)\b"
    r"|\bless \w+, more \w+",
    re.I,
)
TEN_MINUTES = re.compile(r"\b(?:10|ten)[ -]?min(?:ute)?s?\b", re.I)


def lint_message(text, rules):
    t = rules["text"]
    lower = text.lower()
    reasons = []
    if any(phrase in lower for phrase in t["banned_phrases"]):
        reasons.append("BANNED_PHRASE")
    if any(re.search(rf"\b{re.escape(word)}\b", lower) for word in t["banned_words"]):
        reasons.append("BANNED_WORD")
    if CONTRAST.search(text):
        reasons.append("CONTRAST_CONSTRUCTION")
    if TEN_MINUTES.search(text):
        reasons.append("TEN_MINUTE_CALL")
    if any(re.search(pattern, lower) for pattern in t["launch_date_patterns"]):
        reasons.append("LAUNCH_DATE")
    if "—" in text:
        reasons.append("EM_DASH")
    run = longest = 0
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        run = run + 1 if NEGATIVE_OPENER.match(sentence) else 0
        longest = max(longest, run)
    if longest > t["max_negative_run"]:
        reasons.append("NEGATIVE_RUN")
    return sorted(reasons)
