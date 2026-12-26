#!/usr/bin/env python3
"""
test_budget.py -- offline checks for budget.py. Run: python scripts/test_budget.py
Author:  Jibril Sulaiman (with Claude Code), 2026-12-26
Every name, date and amount here is made up.
"""
import copy, datetime as dt, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import budget as B

EXAMPLE = os.path.join(HERE, "..", "examples", "example-budget.json")
D = dt.date


def base(**kw):
    b = {"as_of": "2030-01-10", "balance": 1000, "periods": 4,
         "pay": {"amount": 1000, "every": "semimonthly", "days": [15, "last"]}}
    b.update(kw)
    return b


class Paydays(unittest.TestCase):
    def test_weekend_moves_back(self):
        # June 15, 2030 is a Saturday and June 30 a Sunday
        self.assertEqual(B.paydays({"days": [15, "last"]}, D(2030, 6, 1), 2), [D(2030, 6, 14), D(2030, 6, 28)])

    def test_holiday_moves_back(self):
        pay = {"days": [15, "last"], "holidays": ["2030-01-15"]}
        self.assertEqual(B.paydays(pay, D(2030, 1, 10), 1), [D(2030, 1, 14)])

    def test_payday_today_counts(self):
        self.assertEqual(B.paydays({}, D(2030, 1, 15), 1), [D(2030, 1, 15)])

    def test_biweekly(self):
        got = B.paydays({"every": "biweekly", "next": "2030-01-04"}, D(2030, 1, 10), 3)
        self.assertEqual(got, [D(2030, 1, 18), D(2030, 2, 1), D(2030, 2, 15)])


class Due(unittest.TestCase):
    def test_day_31_uses_month_end(self):
        got = B.due_dates({"amount": 1, "day": 31}, D(2030, 2, 1), D(2030, 3, 31))
        self.assertEqual(got, [D(2030, 2, 28), D(2030, 3, 31)])

    def test_weekly_and_limits(self):
        item = {"every": "weekly", "weekday": "Friday", "starts": "2030-01-10", "ends": "2030-01-20"}
        self.assertEqual(B.due_dates(item, D(2030, 1, 1), D(2030, 1, 31)), [D(2030, 1, 11), D(2030, 1, 18)])

    def test_yearly(self):
        self.assertEqual(B.due_dates({"every": "yearly", "month": 6, "day": 1}, D(2030, 1, 1), D(2031, 12, 31)),
                         [D(2030, 6, 1), D(2031, 6, 1)])


class Plan(unittest.TestCase):
    def test_even_share(self):
        p = B.plan(base(bills=[{"name": "Rent", "amount": 600, "day": 3}],
                        living=[{"name": "Food", "amount": 200}], savings_per_check=50))
        self.assertEqual([r["spending_money"] for r in p["rows"]], [550.0] * 4)

    def test_new_bill_is_funded_one_check_early(self):
        p = B.plan(base(bills=[{"name": "Plan", "amount": 100, "day": 20, "starts": "2030-02-20"}]))
        # paydays Jan 15, Jan 31, Feb 15, Feb 28
        self.assertEqual([r["bills_set_aside"] for r in p["rows"]], [0, 50, 50, 50])

    def test_ended_bill_frees_money(self):
        p = B.plan(base(bills=[{"name": "Loan", "amount": 100, "day": 20, "ends": "2030-02-20"}]))
        self.assertEqual([r["spending_money"] for r in p["rows"]], [950, 950, 950, 1000])

    def test_one_time_hits_its_period(self):
        p = B.plan(base(one_time=[{"name": "Fee", "amount": 40, "date": "2030-02-05"}]))
        self.assertEqual([r["spending_money"] for r in p["rows"]], [1000, 960, 1000, 1000])

    def test_one_time_before_first_check_is_not_lost(self):
        p = B.plan(base(one_time=[{"name": "Fee", "amount": 40, "date": "2030-01-11"}]))
        self.assertEqual(p["rows"][0]["spending_money"], 960)

    def test_cash_gap_is_reported(self):
        p = B.plan(base(balance=0, bills=[{"name": "Rent", "amount": 1900, "day": 16}]))
        self.assertLess(p["lowest_balance"], 0)
        self.assertFalse(p["ok"])

    def test_cash_moves_change_balance_not_spending(self):
        a = B.plan(base())
        b = B.plan(base(cash_moves=[{"name": "Pay card", "amount": 300, "date": "2030-01-10"}]))
        self.assertEqual([r["spending_money"] for r in a["rows"]], [r["spending_money"] for r in b["rows"]])
        self.assertAlmostEqual(a["rows"][-1]["low_balance"] - b["rows"][-1]["low_balance"], 300, places=2)

    def test_negative_amount_refused(self):
        with self.assertRaises(B.BudgetError):
            B.plan(base(bills=[{"name": "Bad", "amount": -5}]))


class CommandLine(unittest.TestCase):
    def run_it(self, *args):
        return subprocess.run([sys.executable, os.path.join(HERE, "budget.py"), *args], capture_output=True, text=True)

    def test_example_runs_and_writes_csv(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "x.csv")
            r = self.run_it(EXAMPLE, "--csv", out)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(len(f.readlines()), 9)

    def test_what_if(self):
        with open(EXAMPLE, encoding="utf-8") as f:
            b = json.load(f)
        a = B.plan(copy.deepcopy(b))["typical"]
        c = B.plan(B.what_if(copy.deepcopy(b), ["groceries=650"]))["typical"]
        self.assertAlmostEqual(a - c, 50, places=2)

    def test_unknown_name_and_missing_file(self):
        self.assertEqual(self.run_it(EXAMPLE, "--what-if", "Nope=1").returncode, 2)
        self.assertEqual(self.run_it("missing.json").returncode, 2)


if __name__ == "__main__":
    unittest.main()
