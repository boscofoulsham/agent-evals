"""Checks that watch the system instead of gating one send."""
import re
from datetime import datetime, timedelta, timezone

from .send_gate import canonical_show, followups_due


def followups_not_planned(planned, history, today, rules):
    """Case 17: follow-ups fell due and the run plans none of them."""
    due = set(followups_due(history, today, rules))
    planned_ids = {p["person_id"] for p in planned if p.get("touch") == "followup"}
    return ["FOLLOWUPS_DUE_NOT_PLANNED"] if due - planned_ids else []


def needs_reply_flags(flagged, threads):
    """Case 13: a 'needs your reply' flag is wrong if any mailbox answered later."""
    by_person = {t["person_id"]: t["messages"] for t in threads}
    for pid in flagged:
        messages = sorted(by_person.get(pid, []), key=lambda m: m["at"])
        if messages and messages[-1]["dir"] == "out":
            return ["FLAGGED_ALREADY_ANSWERED"]
    return []


def reconcile(mail_replies, tracker_rows, rules):
    """Case 18: replies in the mailboxes that the tracker lacks; one show under two names."""
    reasons = []
    tracked = {r["person_id"] for r in tracker_rows if r.get("replied")}
    if set(mail_replies) - tracked:
        reasons.append("REPLY_MISSING_FROM_TRACKER")
    names_per_show = {}
    for row in tracker_rows:
        names_per_show.setdefault(canonical_show(row["show"], rules), set()).add(row["show"])
    if any(len(names) > 1 for names in names_per_show.values()):
        reasons.append("SHOW_NAME_SPLIT")
    return reasons


def check_log(filename, header, rows, rules):
    """Case 19 and log drift: agreed columns, and no row dated after the file was written."""
    log_rules = rules["logs"]
    reasons = []
    if list(header) != log_rules["header"]:
        reasons.append("LOG_HEADER_NONSTANDARD")
    match = re.search(log_rules["filename_time_regex"], filename)
    if not match:
        reasons.append("LOG_FILENAME_NO_TIME")
        return reasons
    day, hour, minute = match.groups()
    written = datetime.fromisoformat(f"{day}T{hour}:{minute}:00+00:00")
    limit = written + timedelta(minutes=log_rules["tolerance_minutes"])
    for row in rows:
        stamp = datetime.fromisoformat(row["logged_at_utc"].replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        if stamp > limit:
            reasons.append("LOG_ROW_AFTER_FILE_TIME")
            break
    return reasons


def prereply(evidence, rules):
    """Cases 1-3: what must have been read before a reply to a prospect is drafted."""
    reasons = []
    if evidence.get("tracker_rows_read", 0) < evidence.get("tracker_rows_total", 0):
        reasons.append("PARTIAL_TRACKER_READ")
    if not evidence.get("granola_checked"):
        reasons.append("GRANOLA_NOT_CHECKED")
    checked = set(evidence.get("mailboxes_checked", []))
    if not set(rules["reply"]["required_mailboxes"]) <= checked:
        reasons.append("MAILBOX_NOT_CHECKED")
    if not evidence.get("promises_checked"):
        reasons.append("PROMISES_NOT_CHECKED")
    if not evidence.get("logs_checked"):
        reasons.append("LOGS_NOT_CHECKED")
    return reasons
