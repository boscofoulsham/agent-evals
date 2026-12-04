"""Pre-send gate: for each planned message, say whether it may go and why not.

The sender writes a manifest (who, which address or profile, what it checked).
This module judges the manifest against rules.toml and the send history.
It never sends anything itself.
"""
from datetime import date, timedelta

LINKEDIN = {"linkedin", "inmail"}
STOP_FLAGS = (
    ("REPLIED", "replied"),
    ("BOUNCED", "bounced"),
    ("CALL_BOOKED", "calls"),
    ("NEVER_RETRY", "never_retry"),
)


def _day(value):
    return value if isinstance(value, date) else date.fromisoformat(value[:10])


def canonical_show(show, rules):
    return rules["scope"].get("show_aliases", {}).get(show, show)


def working_days_since(start, end, holidays=()):
    """Mon-Fri days after `start`, up to and including `end`, minus holidays."""
    day, count = start, 0
    while day < end:
        day += timedelta(days=1)
        if day.weekday() < 5 and day.isoformat() not in holidays:
            count += 1
    return count


def _validation(record, rules):
    email_rules = rules["email"]
    if not record or record.get("status") != "valid":
        return ["NO_VALIDATION_RECORD"]
    reasons = []
    if record.get("source") in email_rules["blocked_address_sources"]:
        reasons.append("ADDRESS_GUESSED")
    if email_rules.get("block_catch_all") and record.get("catch_all"):
        reasons.append("CATCH_ALL_DOMAIN")
    if email_rules.get("require_pattern_match") and record.get("pattern_match") is False:
        reasons.append("ADDRESS_PATTERN_MISMATCH")
    return reasons


def _identity(item, rules):
    li = rules["linkedin"]
    checks = item.get("profile_checks") or {}
    if item.get("source") in li["blocked_sources"] or not checks:
        return ["PROFILE_NOT_CHECKED"]
    if not all(checks.get(key) is True for key in li["required_profile_checks"]):
        return ["IDENTITY_MISMATCH"]
    return []


def _check_one(item, sent, flags, on_other_list, history, today, rules):
    reasons = []
    pid = item["person_id"]
    channel = item.get("channel", "email")
    touch = item.get("touch", "first")

    if canonical_show(item.get("show", ""), rules) not in rules["scope"]["live_shows"]:
        reasons.append("SHOW_PAUSED")
    if item.get("type") == "sponsor" and history.get("hosts_remaining", 0) > 0:
        reasons.append("SPONSOR_BEFORE_HOSTS")
    title = item.get("title", "").lower()
    if item.get("type") == "host" and any(w in title for w in rules["host"]["excluded_title_words"]):
        reasons.append("NOT_SITTING_LEADER")
    for code, key in STOP_FLAGS:
        if pid in flags[key]:
            reasons.append(code)
    if pid in on_other_list:
        reasons.append("ON_COLLEAGUE_LIST")

    email = item.get("email", "").lower()
    prior = [
        s for s in sent
        if s.get("channel", "email") == channel
        and (s["person_id"] == pid or (email and s.get("email", "").lower() == email))
    ]
    if touch == "first":
        if prior:
            reasons.append("DUPLICATE_FIRST")
    else:
        firsts = [s for s in prior if s.get("touch", "first") == "first"]
        if not firsts:
            reasons.append("NO_FIRST_TOUCH")
        if len(prior) > len(firsts):
            reasons.append("SECOND_TOUCH_EXISTS")
        if firsts and channel == "email":
            e = rules["email"]
            waited = working_days_since(_day(firsts[0]["date"]), today, e.get("holidays", []))
            if waited < e["followup_after_working_days"]:
                reasons.append("FOLLOWUP_TOO_EARLY")

    if channel == "email" and touch == "first":
        reasons += _validation(item.get("validation"), rules)
    if channel in LINKEDIN:
        reasons += _identity(item, rules)
    return reasons


def check_send(planned, history, today, rules):
    """Return one {"person_id", "reasons"} per planned item. No reasons = may send."""
    today = _day(today)
    sent = history.get("sent", [])
    cap = rules["email"]["daily_cap_per_mailbox"]
    used = {}
    for s in sent:
        if s.get("channel", "email") == "email" and _day(s["date"]) == today:
            used[s["mailbox"]] = used.get(s["mailbox"], 0) + 1
    flags = {key: set(history.get(key, [])) for _, key in STOP_FLAGS}
    on_other_list = {p for ids in history.get("colleague_lists", {}).values() for p in ids}

    results = []
    for item in planned:
        reasons = _check_one(item, sent, flags, on_other_list, history, today, rules)
        if not reasons and item.get("channel", "email") == "email":
            box = item["mailbox"]
            if used.get(box, 0) >= cap:
                reasons.append("CAP_EXCEEDED")
            else:
                used[box] = used.get(box, 0) + 1
        results.append({"person_id": item["person_id"], "reasons": sorted(set(reasons))})
    return results


def followups_due(history, today, rules):
    """People whose one email went out long enough ago and who have heard nothing since."""
    today = _day(today)
    e = rules["email"]
    stop = set()
    for _, key in STOP_FLAGS:
        stop |= set(history.get(key, []))
    by_person = {}
    for s in history.get("sent", []):
        if s.get("channel", "email") == "email":
            by_person.setdefault(s["person_id"], []).append(s)
    due = []
    for pid, touches in by_person.items():
        if pid in stop or len(touches) != 1:
            continue
        first = touches[0]
        if canonical_show(first.get("show", ""), rules) not in rules["scope"]["live_shows"]:
            continue
        waited = working_days_since(_day(first["date"]), today, e.get("holidays", []))
        if waited >= e["followup_after_working_days"]:
            due.append(pid)
    return sorted(due)
