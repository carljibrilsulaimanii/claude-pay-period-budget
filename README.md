<!--
  README.md -- claude-pay-period-budget
  Author:  Jibril Sulaiman (with Claude Code)
  Date:    2026-12-26
  What:    A guide and Claude Code skill for working out the spending money in each
           paycheck after bills, living costs and savings.
  Why:     "What's left before the next check" swings by thousands when rent and loans
           land in the same half of the month. This gives one steady number per check.
-->

# Pay-period budget for Claude Code

Find out how much of each paycheck you can spend after bills, living costs and savings, for this check and the ones ahead. You keep one small file with your pay and bills. A Python script does the math, and a Claude Code skill gathers the numbers, runs it and charts the result.

It only reads and calculates. It never contacts a bank or moves money.

## Why it exists

Bank apps show your balance, and most budget apps work by the month. Neither answers "how much of this check can I spend?"

The obvious shortcut is the paycheck minus whatever is due before the next one. It fails when bills cluster. In the example here, one check has $435 due before the next payday and the following check has $1,995. The first looks rich and the second looks broke, so the money gets spent just before rent.

This does two things instead:

1. **Takes an even share of every bill from every check.** Rent due on the 3rd is half paid for by the 15th's check. Weekly and yearly bills are averaged over the year.
2. **Replays the bank balance day by day** with the real due dates, to prove the money is there when each bill hits. If it isn't, you get the date and the amount.

## How it works

```
paycheck
  − even share of every bill
  − living costs (groceries, gas, medical)
  − one-time costs in that pay period
  − savings
  = spending money
```

- A new bill is set aside one check early, so its first payment is covered.
- A loan with an end date stops counting when it ends, so your spending money goes up on the right check.
- A payday on a weekend or a listed holiday moves to the business day before.

## What's in this repo

| Path | What it is |
|---|---|
| [`pay-period-budget`](pay-period-budget) | The skill folder. Copy it into Claude Code |
| [`pay-period-budget/scripts`](pay-period-budget/scripts) | The calculator, its tests and the update check |
| [`pay-period-budget/examples`](pay-period-budget/examples) | A made-up budget to run and copy |

## Table of contents

- [Prerequisites and dependencies](#prerequisites-and-dependencies)
- [Step 1: Get the files and run the example](#step-1-get-the-files-and-run-the-example)
- [Step 2: Make your own budget file](#step-2-make-your-own-budget-file)
- [Step 3: Run it and read the result](#step-3-run-it-and-read-the-result)
- [Step 4: Test changes](#step-4-test-changes)
- [Step 5: Use it from Claude Code](#step-5-use-it-from-claude-code)
- [Troubleshooting](#troubleshooting)
- [Limits](#limits)
- [Security](#security)

## Prerequisites and dependencies

| What | Version or plan | Why | Check it's ready |
|---|---|---|---|
| Python | 3.8 or newer, no extra packages | Runs the calculator | `python --version` |
| Git | Any recent version | Downloads this repo. You can use **Code → Download ZIP** instead | `git --version` |
| Two months of bank transactions | Any bank | Source for your real pay and bills | You can see them in your bank's site or app |
| Claude Code | Optional | Gathers the numbers, runs the script and draws the chart. It can't pay or move anything | `claude --version` |
| A read-only bank connector | Optional | Lets Claude Code read transactions instead of you typing them. One option is [claude-code-to-plaid-connector](https://github.com/carljibrilsulaimanii/claude-code-to-plaid-connector) | Ask Claude Code for your checking balance |

Steps 1 to 4 work without Claude. There are no accounts, API keys or scopes. The commands below are for PowerShell on Windows; on macOS and Linux, use `python3` and forward slashes.

## Step 1: Get the files and run the example

About 5 minutes.

**1a. Download the repo.**

```powershell
git clone https://github.com/carljibrilsulaimanii/claude-pay-period-budget "$HOME\claude-pay-period-budget"
```

**1b. Go to the skill folder.** Every later command runs from here.

```powershell
cd "$HOME\claude-pay-period-budget\pay-period-budget"
```

**1c. Run the tests.**

```powershell
python scripts\test_budget.py
```

Runs [`scripts/test_budget.py`](pay-period-budget/scripts/test_budget.py). Success ends with `Ran 18 tests` and `OK`.

**1d. Run the example.**

```powershell
python scripts\budget.py examples\example-budget.json
```

Runs [`scripts/budget.py`](pay-period-budget/scripts/budget.py) on [`examples/example-budget.json`](pay-period-budget/examples/example-budget.json):

```
SPENDING MONEY: about $610 a check

A month: $4,800 take-home - $2,490 bills - $690 living costs - $400 savings

Payday          Check   Bills*   Living  One-time  Savings    SPEND   Due now  Low bal.
2030-01-15      2,400    1,233      345         0      200      622       435     3,067
2030-01-31      2,400    1,283      345        60      200      512     1,995     2,360
2030-02-15      2,400    1,283      345         0      200      572       440     3,253
2030-02-28      2,400    1,283      345         0      200      572     2,090     2,450
2030-03-15      2,400    1,283      345         0      200      572       535     3,226
2030-03-29      2,400    1,245      345         0      200      610     2,085     2,345
2030-04-15      2,400    1,245      345         0      200      610       460     3,136
2030-04-30      2,400    1,245      345         0      200      610     1,995     2,391

* An even share of every bill. 'Due now' is what is actually charged before the next check.
Lowest balance: $2,287 on 2030-01-14 (cushion $500).
OK: every check covers its share, and the balance stays above the cushion.
```

✅ **Check:** your output matches the table above.

## Step 2: Make your own budget file

About 30 minutes by hand, less with Claude Code.

**2a. Copy the example** to a private folder outside this repo.

```powershell
New-Item -ItemType Directory -Force "$HOME\Documents\finances"
```

```powershell
Copy-Item examples\example-budget.json "$HOME\Documents\finances\budget.json"
```

Copies [`examples/example-budget.json`](pay-period-budget/examples/example-budget.json). Open the copy in any text editor.

**2b. Set the starting point.**

| Field | What to enter |
|---|---|
| `as_of` | Today, as `YYYY-MM-DD` |
| `balance` | Your **available** checking balance, so pending charges aren't spent twice |
| `cushion` | The lowest you ever want the balance to go |
| `periods` | How many paychecks to project |
| `savings_per_check` | What you move to savings each payday |

**2c. Set your pay** under `pay`. Use the amount deposited, not your salary.

| You're paid | Enter |
|---|---|
| 15th and last day | `"every": "semimonthly", "days": [15, "last"]` |
| Every two weeks | `"every": "biweekly", "next": "2030-01-18"` (any one payday) |
| Weekly | `"every": "weekly", "next": "2030-01-18"` |
| Once a month | `"every": "monthly", "days": ["last"]` |

Add bank holidays that could land on a payday to `holidays`.

**2d. List your bills** under `bills`. Go through two full months of transactions and enter each one once.

| Kind | Example |
|---|---|
| Monthly | `{"name": "Rent", "amount": 1300, "day": 3}` |
| Weekly | `{"name": "Child care", "amount": 90, "every": "weekly", "weekday": "fri"}` |
| Yearly | `{"name": "Gym annual fee", "amount": 48, "every": "yearly", "month": 6, "day": 1}` |
| Starts later | add `"starts": "2030-02-20"` |
| Ends | add `"ends": "2030-03-25"` |

> ⚠️ **Don't enter a weekly bill as four a month.** There are about 4.35 weeks in a month. A $100 weekly bill is about $435 a month, not $400.

> ⚠️ **Look for new payment plans.** A single charge from a pay-later or dental financing company is usually the first of several. The confirmation email has the end date.

> ⚠️ **Don't count card spending twice.** If groceries on a card are in `living`, enter only the card's minimum payment as a bill.

**2e. Set living costs** under `living`: groceries, gas and medical, by the month. Start from your two-month average. Leave restaurants, shopping and entertainment out; those come from your spending money.

**2f. Add single costs** under `one_time`, each with a `date`. If you'll pay something from money already in the bank, such as a card payoff, put it under `cash_moves` instead. That changes the balance but not the spending money.

✅ **Check:** every repeating charge from the last two months is in the file once, or you've canceled it.

## Step 3: Run it and read the result

About 5 minutes.

```powershell
python scripts\budget.py "$HOME\Documents\finances\budget.json" --csv "$HOME\Documents\finances\budget.csv"
```

Runs [`scripts/budget.py`](pay-period-budget/scripts/budget.py) and saves the same numbers for a chart.

| Column | Meaning |
|---|---|
| Check | The paycheck |
| Bills* | An even share of every bill |
| Living | Half a month of living costs, for twice-a-month pay |
| One-time | Single costs dated in that pay period |
| Savings | Moved out on payday |
| **SPEND** | **Yours to spend until the next check** |
| Due now | What's actually charged before the next check |
| Low bal. | The lowest your balance gets in that period |

The last line gives the verdict:

| It says | Meaning |
|---|---|
| `OK` | Every check covers its share, and the balance stays above your cushion |
| `CASH GAP` | The shares add up, but bills land before the money does. Move a due date, delay savings or start with more cash |
| `OVER BUDGET` | Bills, living costs and savings are more than the check |

To chart it, open `budget.csv` in a spreadsheet and plot `spending_money` against `payday` as columns.

✅ **Check:** take the "A month" line, subtract as shown, and divide by the checks in a month. It should match a normal check's SPEND.

## Step 4: Test changes

About 5 minutes. This doesn't change your file.

```powershell
python scripts\budget.py "$HOME\Documents\finances\budget.json" --what-if "Groceries=650"
```

```powershell
python scripts\budget.py "$HOME\Documents\finances\budget.json" --what-if "Savings=0" --what-if "Paycheck=2600"
```

Both run [`scripts/budget.py`](pay-period-budget/scripts/budget.py). `Savings` and `Paycheck` always work. Any other name must match one in your file.

✅ **Check:** in the example file, raising groceries from $550 to $650 lowers each check's spending money by $50.

## Step 5: Use it from Claude Code

About 5 minutes. Optional.

**5a. Install the skill.**

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills"
```

```powershell
Copy-Item -Recurse "$HOME\claude-pay-period-budget\pay-period-budget" "$HOME\.claude\skills\"
```

Claude Code reads the steps in [`SKILL.md`](pay-period-budget/SKILL.md).

**5b. Start a new Claude Code session** and ask: *"How much can I spend this check after bills and savings? Chart the next six months."* Tell it where your `budget.json` is, or let it build one from your transactions.

**5c. Review what it found.** Claude can misread a transfer as a bill or miss a plan that hasn't started. Read the bill list before you trust the number.

✅ **Check:** Claude's number matches the `SPENDING MONEY` line from Step 3.

The skill checks this repo for updates once a day with [`scripts/check_updates.py`](pay-period-budget/scripts/check_updates.py), and asks before changing anything.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `Can't build the budget: ... is not a date` | A date isn't `YYYY-MM-DD` | Fix it in Step 2 |
| `Can't build the budget: Expecting ',' delimiter` | A comma or quote is missing | Check the line number shown |
| `no bill or living cost is named ...` | The `--what-if` name isn't in the file | Copy the name exactly (Step 4) |
| Spending money looks too high | A bill is missing, often a yearly or weekly one | Recheck Step 2d |
| Spending money looks too low | A card's full payoff is entered as a bill, or a canceled bill is still listed | Recheck Step 2d |
| Every payday is a day off | A holiday is missing, or your employer pays the business day after | Add the holiday. Paying the day after isn't supported |

## Limits

- Pay is one fixed amount. For irregular pay, use your lowest recent check.
- One checking account. It doesn't model interest, card balances or taxes.
- Living costs and spending money are assumed to go out evenly from day to day.
- The result is only as good as the bill list. It's a planning tool, not financial advice.

## Security

- Your budget file holds your income and bills. Keep it outside this repo. [`.gitignore`](.gitignore) blocks `budget.json` and `budget.csv` as a backstop.
- The calculator makes no network calls. Only the update check contacts GitHub, and it sends nothing from your budget.
- If you use Claude Code, the transactions and budget it reads are sent to Claude as part of the conversation.

Built by [Jibril Sulaiman](https://github.com/carljibrilsulaimanii).
