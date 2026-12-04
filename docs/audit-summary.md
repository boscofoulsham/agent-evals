# Audit summary: two weeks of agent-run outreach, 16 to 30 Nov 2026

## Method

- Started from raw records, not from what the agents reported: sent and received mail in both outreach mailboxes, 103 action logs (3,024 rows), all 1,790 tracker rows, the calendar, and every prompt, skill and rulebook with its revision history.
- 60 agent runs sampled at random with a fixed seed and tagged for failures.
- 30 tracker rows sampled at random and checked against mail and calendar.
- A second agent that had not seen the working recomputed the figures. 41 of 45 matched. The 4 that differed were corrected before anything was reported.

## What held up

| Check | Result |
|---|---|
| First emails sent | 1,023 |
| Recipients emailed twice by mistake | 0 |
| Bounces | 15 (1.5%) |
| Sampled tracker rows that disagreed with the mailbox | 0 of 25 |
| Booked calls that matched the calendar | 11 of 11 |

## What did not

See the table in the README. In the sample of 60 runs, 5 of 43 failure instances were caught by anything other than me reading the output.

## Against the standard

| | Standard | Where it stood on 30 Nov |
|---|---|---|
| A | Agents execute; I design and handle exceptions | Sending, research and logging are agent-run. I was still relaying rule changes by hand. |
| B | Every human step is deliberate | Approving replies to prospects is deliberate (relationships). 11 hand-relayed rulebook versions were not. |
| C | Limits, and checks that catch failures | Limits existed in prose only. The daily cap was exceeded on 6 of 21 mailbox-days and nothing flagged it. |
| D | Evals exist and I can say what each measures | None before the audit. This repo is the first: 20 cases, each tied to a dated failure. |
| E | The system is the asset | A shared record and tracker carry over to a new show. 32 of 103 logs were off the agreed columns, so less carries over than it looked. |
| F | Keep re-testing assumptions | Two A/B tests ran. Both were too small to read. |
| G | Honest about the distance | I design and correct the system. It does not yet check itself. |

## One error of my own

The first version of the audit reported 402 LinkedIn requests sent. 27 of those cells said "not sent". The real figure is 375. It was caught when the scoreboard formulas were rebuilt, and corrected the same day.

Prospect names removed.
