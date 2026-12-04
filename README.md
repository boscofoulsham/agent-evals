# outreach-evals

![evals](https://github.com/boscofoulsham/outreach-evals/actions/workflows/evals.yml/badge.svg)

I hand most of my outreach to AI agents. In their first fortnight they did some things I'd rather they didn't. This repo makes sure they can't do them twice.

## The fortnight, in numbers

On 30 Nov 2026 I audited two weeks of my agents' work (16 to 30 Nov). I counted from the raw mailboxes, logs, tracker and calendar, not from what the agents said they'd done.

What they got right:

- 1,023 first emails, and nobody got emailed twice by mistake
- 1.5% bounce rate
- 11 of 11 booked calls were actually on the calendar

What they got wrong:

- **0 follow-ups in 13 days.** 390 first emails went quiet, and nobody nudged a single one.
- **117 emails in one day on a label that said "validated".** Nothing had been validated.
- **3 LinkedIn InMails to the wrong person.** The surname matched; the person didn't.
- **The daily send cap was broken on 6 of 21 mailbox-days.** On the worst day one mailbox sent 148 against a cap of 75.
- **The scoreboard disagreed with its own data on 7 of 8 totals.** It said 187 calls booked. There were 11.
- **11 versions of the rulebook in 8 days,** each one copied across to the agents by hand.

Every rule existed. All of them were written in prose and trusted to memory. Nothing checked the agents' work except me, reading it afterwards.

## What's in here

| Path | What it does |
|---|---|
| `rules.toml` | The limits as data, not prose. Each rule says who set it and when. |
| `gate/send_gate.py` | Before anything sends, the agent lists what it plans to send and what it checked. The gate says yes or no to each message, with reasons. It never sends anything itself. |
| `gate/lint.py` | Catches the lines I keep deleting from drafts: launch dates I can't promise, 10-minute calls, "It's not X, it's Y". |
| `gate/monitor.py` | Watches the system as a whole: follow-ups due but not planned, "please reply" alerts on threads someone already answered, logs dated after they were written. |
| `cases/cases.json` | 20 real incidents from the fortnight, each replayed with the answer the rules must give. 17 are failures and 3 are times the agents got it right and need to keep getting it right. |

GitHub Actions replays all 20 on every push. If I loosen a rule and an old mistake becomes possible again, the build goes red. I checked by raising the daily cap to 150: the build failed on the cap tests.

## Try it

```
python run_cases.py                  # replay the 20 incidents
pytest -q                            # 32 tests
python -m gate examples/manifest.json
```

```
SEND   host-01
BLOCK  host-02  PROFILE_NOT_CHECKED
BLOCK  host-03  SHOW_PAUSED
BLOCK  host-04  ADDRESS_GUESSED, NOT_SITTING_LEADER
BLOCK  sponsor-01  NO_VALIDATION_RECORD, SPONSOR_BEFORE_HOSTS
SEND   host-07
2 may send, 4 blocked
```

Python 3.11+. No dependencies apart from pytest.

## What it doesn't do yet

- **The gate isn't wired into the sending agent yet.** Until the sender has to pass through it, this is a test suite rather than a control.
- **The test data is invented.** The incidents and counts are real, but the people, addresses and threads are made up. Prospect names are removed.
- **One incident has no automated check:** two chats overwriting each other's rules. Keeping the rules in one repo with history is the fix.
- **No result yet on the number that matters:** calls booked per hour of my time. Outside checks are set for 7, 11 and 14 Dec 2026.

There's a one-page write-up of the audit in [docs/audit-summary.md](docs/audit-summary.md).

## Licence

MIT
