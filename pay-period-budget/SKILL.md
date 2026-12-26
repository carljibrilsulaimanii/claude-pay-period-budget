---
name: pay-period-budget
description: Work out how much spending money each paycheck leaves after bills, living costs and savings, for this check and future pay periods, with a chart. Builds one budget file from the person's real deposits, bills, card minimums, payment plans and savings goal, spreads every bill evenly across checks, and replays the bank balance day by day to catch cash gaps. Use whenever someone asks "how much can I spend this check", "what's left after bills and savings", "make me a budget", "budget my paycheck", "can I afford this", wants spending money charted by pay period, or wants to test a change such as a new bill, a raise, a paid-off loan or a different savings amount. Reads only; never moves money. Not for business accounting, tax advice or investment advice.
---

# Pay-period budget

Answers one question: **how much of this paycheck is mine to spend?** Then the same number for every check ahead.

`scripts/budget.py` does the math. Never do it in your head or in prose.

## Check for updates first

Before the first use of this skill each day, run its update check from this skill's folder
(`py` or `python3` if `python` isn't found):

```
python scripts/check_updates.py
```

It compares this folder with its GitHub copy, [`carljibrilsulaimanii/claude-pay-period-budget`, folder `pay-period-budget`](https://github.com/carljibrilsulaimanii/claude-pay-period-budget/tree/main/pay-period-budget), at most once a day
(later runs repeat that day's result), and prints one line. Act on its first words:

| It says | Do |
|---|---|
| `UP TO DATE`, `CHECKED TODAY` | Carry on. |
| `UPDATE AVAILABLE` | Tell the person what changed. With their yes, run `python scripts/check_updates.py --update`. |
| `LOCAL CHANGES`, `DIFFERENT` | This copy has changes GitHub doesn't. Say so; if the person maintains the repo, offer to push them. |
| `CANNOT CHECK` | Say the skill may not be current, then carry on. |

## Hard rules

1. **Read only.** Never pay, transfer, cancel or change autopay.
2. **The person's budget file stays out of this folder** and out of any repo. Keep it in their own finances folder as `budget.json`.
3. **Never invent an amount.** Every line comes from a transaction, a bill, an email or the person. List each estimate as an estimate.
4. **Check what they already told you** (notes, memory, earlier plans) before asking. Ask only for what would change the number and can't be found.

## 1. Gather

If a `budget.json` exists, update it rather than starting over. Read at least two full months of transactions plus the current month, from a bank connector such as `plaid-connector`, or a CSV export.

| Need | Where | Watch for |
|---|---|---|
| Paycheck | Payroll deposits | Use the deposited amount, not salary. Two checks on nearby dates show the schedule and how weekends are handled |
| Balance | Checking account | Use **available**, not current, so pending charges aren't spent twice |
| Bills | Repeating charges | Use the newest amount. Weekly bills (child care, for example) are weekly, not "4 a month" |
| Card payments | Minimums | If purchases on a card are counted as living costs or spending, don't count paying them off as well |
| Payment plans | First-time loan charges (Affirm, Klarna, dental financing), tax plans | Find the end date in the confirmation email. Set `ends` |
| About to start or stop | Notes, emails | Set `starts` or `ends`. Leave out anything already canceled |
| Living costs | Groceries, gas, medical | Average two full months, then agree on a target |
| Savings | Their plan | Per check, not per month |

Leave out transfers between their own accounts. If a business account pays its own way over several months, leave it out entirely and say so.

**Spending money** is what's left: restaurants, shopping, entertainment, gifts. Work out what they spend on those now, so the number has something to compare with.

## 2. Build the file

Start from [`examples/example-budget.json`](examples/example-budget.json).

| Field | Meaning |
|---|---|
| `as_of`, `balance`, `cushion` | Date of the balance, available balance, and the lowest it should ever go |
| `periods` | Checks to project (12 is about six months) |
| `savings_per_check` | Moved out of checking on payday |
| `pay` | `amount`; `every`: `semimonthly` (default), `biweekly`, `weekly`, `monthly`; `days` such as `[15, "last"]`; `next` (a payday) for weekly and biweekly; `holidays` when banks close |
| `bills` | `name`, `amount`, `day` of the month. Weekly: `"every": "weekly", "weekday": "fri"`. Yearly: `"every": "yearly", "month": 6, "day": 1`. Optional `starts`, `ends` |
| `living` | Monthly targets |
| `one_time` | Known single costs, with a `date`. They come out of that check's spending money |
| `cash_moves` | Paid from cash on hand, such as a card payoff. Changes the balance, not the spending money |

## 3. Run

```
python scripts/budget.py PATH/budget.json --csv PATH/budget.csv
```

- `SPEND` is the answer: the check, less an even share of every bill, living costs, one-time costs and savings.
- `Due now` is what's charged before the next check. It swings widely and is **not** the answer.
- `CASH GAP` means the plan works on paper but the balance falls below the cushion on the date shown. Fix it before giving a number.
- `OVER BUDGET` means there's no spending money. Say so plainly and show which cost or savings change fixes it.

Check by hand once: take-home − bills − living − savings, divided by checks a month, should match a normal check.

Test what's uncertain, one change at a time:

```
python scripts/budget.py PATH/budget.json --what-if "Groceries=650"
python scripts/budget.py PATH/budget.json --what-if "Savings=0"
```

`Savings` and `Paycheck` are special names. Any other name must match a bill or living cost.

## 4. Answer

1. **The number first:** "About $610 a check." Then the next check's number if it differs, and why.
2. **The chart:** `spending_money` by `payday` from the CSV, as columns. Label the checks that differ.
3. **How it's made:** one short table, from paycheck to spending money.
4. **How it compares** with what they spend on those things now.
5. **What would change it:** the two or three biggest uncertain items, in dollars per check, from `--what-if`.
6. **What's not in it:** costs you know may come but have no amount for.

Don't present a target as what they already do. If the number depends on cutting groceries, say so next to the number.

## Update it

Rerun on payday, or when a bill, a paycheck or the savings goal changes. Update `as_of` and `balance` together, and remove one-time items that have passed.
