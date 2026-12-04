import json
import pathlib
import sys
from datetime import date

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gate import load_rules  # noqa: E402
from gate.lint import lint_message  # noqa: E402
from gate.send_gate import check_send, followups_due, working_days_since  # noqa: E402
from run_cases import run_case  # noqa: E402

RULES = load_rules()
CASES = json.loads((ROOT / "cases" / "cases.json").read_text())
VALID = {"status": "valid", "source": "provider", "catch_all": False, "pattern_match": True}


def host(pid, mailbox="outreach-1", **extra):
    item = {
        "person_id": pid, "email": f"{pid}@example.org", "mailbox": mailbox, "touch": "first",
        "show": "Show A", "type": "host", "title": "Chief Executive Officer",
        "validation": dict(VALID),
    }
    item.update(extra)
    return item


@pytest.mark.parametrize("case", [c for c in CASES if c["check"] != "manual"], ids=lambda c: f"case-{c['id']}")
def test_regression_case(case):
    assert run_case(case, RULES) == sorted(case["expect"])


def test_twenty_cases_recorded():
    assert [c["id"] for c in CASES] == list(range(1, 21))


def test_clean_first_email_may_send():
    assert check_send([host("a")], {}, "2026-12-01", RULES)[0]["reasons"] == []


def test_cap_blocks_the_76th_email_on_a_mailbox():
    planned = [host(f"p{i}") for i in range(76)]
    results = check_send(planned, {}, "2026-12-01", RULES)
    assert [r["reasons"] for r in results[:75]] == [[]] * 75
    assert results[75]["reasons"] == ["CAP_EXCEEDED"]


def test_cap_counts_what_already_went_today():
    sent = [{"person_id": f"s{i}", "email": f"s{i}@example.org", "mailbox": "outreach-1",
             "touch": "first", "date": "2026-12-01"} for i in range(75)]
    assert check_send([host("new")], {"sent": sent}, "2026-12-01", RULES)[0]["reasons"] == ["CAP_EXCEEDED"]
    other_box = check_send([host("new", mailbox="outreach-2")], {"sent": sent}, "2026-12-01", RULES)
    assert other_box[0]["reasons"] == []


def test_paused_show_and_old_show_name():
    assert check_send([host("a", show="Show B")], {}, "2026-12-01", RULES)[0]["reasons"] == ["SHOW_PAUSED"]
    assert check_send([host("a", show="Show A (old name)")], {}, "2026-12-01", RULES)[0]["reasons"] == []


def test_sponsor_waits_for_hosts():
    sponsor = host("s", type="sponsor", title="VP Marketing")
    assert check_send([sponsor], {"hosts_remaining": 12}, "2026-12-01", RULES)[0]["reasons"] == ["SPONSOR_BEFORE_HOSTS"]
    assert check_send([sponsor], {"hosts_remaining": 0}, "2026-12-01", RULES)[0]["reasons"] == []


def test_former_leader_is_not_a_host():
    item = host("a", title="Former Chief Executive Officer")
    assert check_send([item], {}, "2026-12-01", RULES)[0]["reasons"] == ["NOT_SITTING_LEADER"]


def test_working_days_skip_weekend_and_holidays():
    holidays = RULES["email"]["holidays"]
    assert working_days_since(date(2026, 11, 18), date(2026, 11, 25), holidays) == 5
    assert working_days_since(date(2026, 11, 23), date(2026, 11, 30), holidays) == 3
    assert working_days_since(date(2026, 11, 23), date(2026, 12, 2), holidays) == 5


def test_followup_allowed_once_due_and_blocked_before():
    sent = [{"person_id": "a", "email": "a@example.org", "mailbox": "outreach-1", "touch": "first",
             "date": "2026-11-23", "show": "Show A"}]
    followup = host("a", touch="followup")
    early = check_send([followup], {"sent": sent}, "2026-11-30", RULES)[0]["reasons"]
    assert early == ["FOLLOWUP_TOO_EARLY"]
    assert check_send([followup], {"sent": sent}, "2026-12-02", RULES)[0]["reasons"] == []
    assert followups_due({"sent": sent}, "2026-11-30", RULES) == []
    assert followups_due({"sent": sent}, "2026-12-02", RULES) == ["a"]


def test_no_followup_to_someone_who_replied_or_has_a_call():
    sent = [{"person_id": "a", "email": "a@example.org", "mailbox": "outreach-1", "touch": "first",
             "date": "2026-11-18", "show": "Show A"}]
    followup = host("a", touch="followup")
    history = {"sent": sent, "replied": ["a"], "calls": ["a"]}
    assert check_send([followup], history, "2026-12-01", RULES)[0]["reasons"] == ["CALL_BOOKED", "REPLIED"]
    assert followups_due(history, "2026-12-01", RULES) == []


def test_approved_followup_text_is_clean():
    text = (
        "Hi Sam,\n\nI just wanted to check my note about hosting the podcast reached you. "
        "We're still putting the panel together and I'd love to talk you through it before it's set.\n\n"
        "Any chance you could spare 15 minutes in the next week or two? "
        "There are guest spots too if the panel's too much.\n\nBest,\nBosco"
    )
    assert lint_message(text, RULES) == []


def test_old_followup_text_fails_on_ten_minutes():
    text = "And if you'd still like to hear about hosting, just reply and I'll set up 10 minutes."
    assert lint_message(text, RULES) == ["TEN_MINUTE_CALL"]


def test_launch_date_is_caught():
    assert lint_message("We're aiming to launch early next year.", RULES) == ["LAUNCH_DATE"]
