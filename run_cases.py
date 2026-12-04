"""Replay the regression set against the current rules.

    python run_cases.py

Exit code 1 if any case gives a different answer from the one recorded.
"""
import json
import pathlib
import sys

from gate import load_rules
from gate.lint import lint_message
from gate.monitor import check_log, followups_not_planned, needs_reply_flags, prereply, reconcile
from gate.send_gate import check_send

CASES = pathlib.Path(__file__).resolve().parent / "cases" / "cases.json"


def run_case(case, rules):
    """Return the reason codes the current rules give for one case."""
    check, data = case["check"], case["input"]
    if check == "send":
        results = check_send(data["planned"], data["history"], data["today"], rules)
        return sorted({reason for r in results for reason in r["reasons"]})
    if check == "lint":
        return lint_message(data["text"], rules)
    if check == "prereply":
        return sorted(prereply(data["evidence"], rules))
    if check == "needs_reply":
        return needs_reply_flags(data["flagged"], data["threads"])
    if check == "followups_not_planned":
        return followups_not_planned(data["planned"], data["history"], data["today"], rules)
    if check == "reconcile":
        return sorted(reconcile(data["mail_replies"], data["tracker_rows"], rules))
    if check == "log":
        return sorted(check_log(data["filename"], data["header"], data["rows"], rules))
    raise ValueError(f"unknown check: {check}")


def main():
    rules = load_rules()
    cases = json.loads(CASES.read_text())
    automated = wrong = manual = 0
    for case in cases:
        if case["check"] == "manual":
            manual += 1
            print(f"{case['id']:>2}  MANUAL   {case['title']}")
            continue
        automated += 1
        got = run_case(case, rules)
        ok = got == sorted(case["expect"])
        wrong += not ok
        label = "ok" if ok else "CHANGED"
        print(f"{case['id']:>2}  {label:<8} {case['title']}")
        if not ok:
            print(f"      expected {sorted(case['expect'])}, got {got}")
    print(f"\n{automated - wrong} of {automated} automated cases as recorded, {manual} manual")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
