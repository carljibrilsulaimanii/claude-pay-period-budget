#!/usr/bin/env python3
"""
budget.py -- how much of each paycheck is yours to spend, after bills and savings.
Author:  Jibril Sulaiman (with Claude Code)
Date:    2026-12-26
What:    Reads one budget file (JSON) and prints every coming paycheck with its spending
         money, what falls due before the next check, and the lowest the bank balance gets.
Why:     Big bills cluster in one half of the month. Looking only at what is due before the
         next check makes one check look broke and the next look rich. This sets aside an
         even share of every bill from every check, then replays the bank balance day by
         day to prove the plan never runs out of cash.

Usage (Python 3.8+, standard library only):
  python budget.py budget.json                table
  python budget.py budget.json --csv out.csv  also write the numbers for a chart
  python budget.py budget.json --json         machine-readable
  python budget.py budget.json --what-if "Groceries=1050" --what-if "Insurance=473"

It reads the file and prints. It never contacts a bank and never moves money.
"""
import argparse, calendar, csv, datetime as dt, json, sys

DAY = dt.timedelta(days=1)
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
CHECKS_A_YEAR = {"semimonthly": 24, "biweekly": 26, "weekly": 52, "monthly": 12}


class BudgetError(ValueError):
    pass


def day(s):
    try:
        return dt.date.fromisoformat(s)
    except (TypeError, ValueError):
        raise BudgetError(f"'{s}' is not a date like 2030-01-31")


def on_day(year, month, n):
    """Day n of a month, or its last day when the month is shorter (n = 31 or "last")."""
    last = calendar.monthrange(year, month)[1]
    return dt.date(year, month, last if n == "last" else min(int(n), last))


def next_month(year, month):
    return (year + 1, 1) if month == 12 else (year, month + 1)


def paydays(pay, start, count):
    """The next `count` paydays on or after `start`. Paydays on a weekend or a listed
    holiday move to the business day before."""
    freq = pay.get("every", "semimonthly")
    if freq not in CHECKS_A_YEAR:
        raise BudgetError(f"pay.every must be one of {', '.join(CHECKS_A_YEAR)}")
    holidays = {day(h) for h in pay.get("holidays", [])}

    def business(d):
        while d.weekday() >= 5 or d in holidays:
            d -= DAY
        return d

    out = []
    if freq in ("weekly", "biweekly"):
        if "next" not in pay:
            raise BudgetError("weekly and biweekly pay need pay.next, the date of one payday")
        step = dt.timedelta(days=7 if freq == "weekly" else 14)
        d = day(pay["next"])
        while business(d) < start:
            d += step
        while len(out) < count:
            out.append(business(d))
            d += step
    else:
        days = pay.get("days", [15, "last"] if freq == "semimonthly" else ["last"])
        y, m = start.year, start.month
        while len(out) < count:
            out += sorted(b for b in (business(on_day(y, m, n)) for n in days) if b >= start)
            y, m = next_month(y, m)
        out = out[:count]
    return out


def due_dates(item, start, end):
    """Every date an item falls due from start to end, both included."""
    first = day(item["starts"]) if item.get("starts") else dt.date.min
    last = day(item["ends"]) if item.get("ends") else dt.date.max
    lo, hi = max(start, first), min(end, last)
    if lo > hi:
        return []
    every = item.get("every", "monthly")
    if every == "monthly":
        out, y, m = [], lo.year, lo.month
        while dt.date(y, m, 1) <= hi:
            d = on_day(y, m, item.get("day", 1))
            if lo <= d <= hi:
                out.append(d)
            y, m = next_month(y, m)
        return out
    if every == "weekly":
        w = WEEKDAYS.index(str(item["weekday"])[:3].lower())
        d = lo + dt.timedelta(days=(w - lo.weekday()) % 7)
        return [d + dt.timedelta(days=7 * i) for i in range((hi - d).days // 7 + 1)] if d <= hi else []
    if every == "yearly":
        out = []
        for y in range(lo.year, hi.year + 1):
            d = on_day(y, int(item["month"]), item.get("day", 1))
            if lo <= d <= hi:
                out.append(d)
        return out
    raise BudgetError(f"{item.get('name')}: every must be monthly, weekly or yearly")


def per_check(item, checks):
    """An item's even share of one paycheck, averaged over a year."""
    times = {"monthly": 12, "weekly": 365.25 / 7, "yearly": 1}[item.get("every", "monthly")]
    return item["amount"] * times / checks


def funded(item, start, next_end):
    """Set money aside from a check when the item is running, or starts before the end of
    the following pay period, so the first bill is already covered."""
    first = day(item["starts"]) if item.get("starts") else dt.date.min
    last = day(item["ends"]) if item.get("ends") else dt.date.max
    return first <= next_end and last >= start


def plan(b):
    start = day(b["as_of"])
    n = int(b.get("periods", 12))
    if n < 1:
        raise BudgetError("periods must be at least 1")
    pay, checks = b["pay"], CHECKS_A_YEAR.get(b["pay"].get("every", "semimonthly"), 24)
    dates = paydays(pay, start, n + 2)
    bills, living = b.get("bills", []), b.get("living", [])
    once, moves = b.get("one_time", []), b.get("cash_moves", [])
    for x in bills + living + once + moves:
        if not isinstance(x.get("amount"), (int, float)) or x["amount"] < 0:
            raise BudgetError(f"{x.get('name', 'an item')}: amount must be a number, 0 or more")
    save = float(b.get("savings_per_check", 0))
    rows = []
    for i in range(n):
        s, e, nxt = dates[i], dates[i + 1] - DAY, dates[i + 2] - DAY
        amount = float(pay["amount"])
        bill_share = sum(per_check(x, checks) for x in bills if funded(x, s, nxt))
        live = sum(x["amount"] * 12 / checks for x in living)
        extra = sum(x["amount"] for x in once
                    if s <= day(x["date"]) <= e or (i == 0 and start <= day(x["date"]) < s))
        due = [(d, x["name"], x["amount"]) for x in bills for d in due_dates(x, s, e)]
        rows.append({
            "payday": s.isoformat(), "through": e.isoformat(), "paycheck": round(amount, 2),
            "bills_set_aside": round(bill_share, 2), "living": round(live, 2),
            "one_time": round(extra, 2), "savings": round(save, 2),
            "spending_money": round(amount - bill_share - live - extra - save, 2),
            "bills_due": round(sum(a for _, _, a in due), 2),
            "due_list": [[d.isoformat(), nm, a] for d, nm, a in sorted(due)],
        })
    # Replay the balance day by day. Spending money and living costs go out evenly.
    # On a payday the check arrives first; savings and that day's bills follow.
    bal, low, low_day = float(b["balance"]), None, None
    end = day(rows[-1]["through"])
    daily_living = sum(x["amount"] for x in living) * 12 / 365.25
    first_len = (day(rows[0]["through"]) - day(rows[0]["payday"])).days + 1
    d, cur = start, -1
    while d <= end:
        if cur + 1 < n and d == day(rows[cur + 1]["payday"]):
            cur += 1
            bal += rows[cur]["paycheck"] - save
            rows[cur]["low_balance"] = None
        r = rows[max(cur, 0)]
        length = (day(r["through"]) - day(r["payday"])).days + 1 if cur >= 0 else first_len
        bal -= max(r["spending_money"], 0) / length + daily_living
        bal -= sum(x["amount"] for x in bills if due_dates(x, d, d))
        bal -= sum(x["amount"] for x in once + moves if day(x["date"]) == d)
        if low is None or bal < low:
            low, low_day = bal, d
        if cur >= 0:
            prev = rows[cur]["low_balance"]
            rows[cur]["low_balance"] = round(bal if prev is None else min(prev, bal), 2)
        d += DAY
    cushion = float(b.get("cushion", 0))
    return {
        "as_of": b["as_of"], "rows": rows,
        "typical": sorted(r["spending_money"] for r in rows)[n // 2],
        "monthly": {"take_home": round(float(pay["amount"]) * checks / 12, 2),
                    "bills": round(sum(per_check(x, checks) for x in bills
                                       if funded(x, day(rows[-1]["payday"]), end)) * checks / 12, 2),
                    "living": round(sum(x["amount"] for x in living), 2),
                    "savings": round(save * checks / 12, 2)},
        "lowest_balance": round(low, 2), "lowest_on": low_day.isoformat(),
        "cushion": cushion, "ok": low >= cushion and all(r["spending_money"] >= 0 for r in rows),
    }


def what_if(b, changes):
    for c in changes:
        name, sep, value = c.rpartition("=")
        try:
            value = float(value)
        except ValueError:
            sep = ""
        if not sep:
            raise BudgetError(f'--what-if needs "Name=amount", got "{c}"')
        if name.lower() == "savings":
            b["savings_per_check"] = value
            continue
        if name.lower() == "paycheck":
            b["pay"]["amount"] = value
            continue
        hits = [x for x in b.get("bills", []) + b.get("living", []) if x["name"].lower() == name.lower()]
        if not hits:
            raise BudgetError(f'no bill or living cost is named "{name}"')
        for x in hits:
            x["amount"] = value
    return b


def table(p):
    m = p["monthly"]
    out = [f"SPENDING MONEY: about ${p['typical']:,.0f} a check", "",
           f"A month: ${m['take_home']:,.0f} take-home - ${m['bills']:,.0f} bills - "
           f"${m['living']:,.0f} living costs - ${m['savings']:,.0f} savings", "",
           f"{'Payday':<12}{'Check':>9}{'Bills*':>9}{'Living':>9}{'One-time':>10}{'Savings':>9}"
           f"{'SPEND':>9}{'Due now':>10}{'Low bal.':>10}"]
    for r in p["rows"]:
        out.append(f"{r['payday']:<12}{r['paycheck']:>9,.0f}{r['bills_set_aside']:>9,.0f}{r['living']:>9,.0f}"
                   f"{r['one_time']:>10,.0f}{r['savings']:>9,.0f}{r['spending_money']:>9,.0f}"
                   f"{r['bills_due']:>10,.0f}{r['low_balance']:>10,.0f}")
    out += ["", "* An even share of every bill. 'Due now' is what is actually charged before the next check.",
            f"Lowest balance: ${p['lowest_balance']:,.0f} on {p['lowest_on']} (cushion ${p['cushion']:,.0f})."]
    if any(r["spending_money"] < 0 for r in p["rows"]):
        out.append("OVER BUDGET: at least one check doesn't cover its bills, living costs and savings.")
    if p["lowest_balance"] < p["cushion"]:
        out.append("CASH GAP: the balance drops below the cushion. Move a due date, delay savings or cut a cost.")
    if p["ok"]:
        out.append("OK: every check covers its share, and the balance stays above the cushion.")
    return "\n".join(out)


def main(argv=None):
    a = argparse.ArgumentParser(description="Spending money per paycheck")
    a.add_argument("file")
    a.add_argument("--csv")
    a.add_argument("--json", action="store_true")
    a.add_argument("--what-if", action="append", default=[], metavar="NAME=AMOUNT")
    o = a.parse_args(argv)
    try:
        with open(o.file, encoding="utf-8-sig") as f:
            p = plan(what_if(json.load(f), o.what_if))
    except (OSError, json.JSONDecodeError, BudgetError, KeyError) as e:
        why = f"missing setting {e}" if isinstance(e, KeyError) else e
        print(f"Can't build the budget: {why}", file=sys.stderr)
        return 2
    if o.csv:
        keys = [k for k in p["rows"][0] if k != "due_list"]
        with open(o.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, keys, extrasaction="ignore")
            w.writeheader()
            w.writerows(p["rows"])
    print(json.dumps(p, indent=2) if o.json else table(p))
    return 0 if p["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
