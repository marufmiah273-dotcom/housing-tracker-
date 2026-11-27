"""Unit tests for repairs/deadlines.py.

These tests use plain unittest and do not touch the database, so they also
run without Django:  python -m pytest repairs/test_deadlines.py
"""
import unittest
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from repairs import deadlines as d

UK = ZoneInfo('Europe/London')

# A few real non-working days copied from https://www.gov.uk/bank-holidays.json
ENGLAND_2026 = {
    date(2026, 4, 3),    # Good Friday
    date(2026, 4, 6),    # Easter Monday
    date(2026, 12, 25),  # Christmas Day
    date(2026, 12, 28),  # Boxing Day (substitute day)
    date(2027, 1, 1),    # New Year's Day
}
SCOTLAND_2026 = {
    date(2026, 4, 3),    # Good Friday (no Easter Monday in Scotland)
    date(2026, 11, 30),  # St Andrew's Day
    date(2026, 12, 24),  # Christmas Eve (SSI 2002/316 non-working day)
    date(2026, 12, 25),
    date(2026, 12, 28),
}


def uk(year, month, day, hour=0, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=UK)


class HourlyDeadlineTest(unittest.TestCase):
    def test_24_hours_includes_weekend(self):
        # Friday 3pm + 24 hours = Saturday 3pm (weekends count for hourly rules)
        due = d.calculate_deadline(uk(2026, 11, 27, 15), d.HOURS, 24)
        self.assertEqual(due, uk(2026, 11, 28, 15))

    def test_bank_holidays_ignored_for_hours(self):
        due = d.calculate_deadline(uk(2026, 12, 24, 9), d.HOURS, 24, ENGLAND_2026)
        self.assertEqual(due, uk(2026, 12, 25, 9))

    def test_24_real_hours_when_clocks_go_forward(self):
        # Clocks went forward at 1am on 29 March 2026: 24 real hours after
        # 23:30 GMT on 28 March is 00:30 BST on 30 March.
        due = d.calculate_deadline(uk(2026, 3, 28, 23, 30), d.HOURS, 24)
        self.assertEqual(due - uk(2026, 3, 28, 23, 30), timedelta(hours=24))
        self.assertEqual(due.astimezone(UK), uk(2026, 3, 30, 0, 30))

    def test_naive_datetime_rejected(self):
        with self.assertRaises(ValueError):
            d.calculate_deadline(datetime(2026, 11, 27, 15), d.HOURS, 24)

    def test_unknown_unit_rejected(self):
        with self.assertRaises(ValueError):
            d.calculate_deadline(uk(2026, 11, 27), 'weeks', 1)


class WorkingDayTest(unittest.TestCase):
    def test_friday_plus_one_is_monday(self):
        self.assertEqual(d.add_working_days(date(2026, 11, 6), 1), date(2026, 11, 9))

    def test_ten_working_days_is_two_weeks(self):
        self.assertEqual(d.add_working_days(date(2026, 11, 2), 10), date(2026, 11, 16))

    def test_zero_days_is_same_day(self):
        self.assertEqual(d.add_working_days(date(2026, 11, 2), 0), date(2026, 11, 2))

    def test_deadline_is_end_of_last_working_day(self):
        due = d.calculate_deadline(uk(2026, 11, 2, 10), d.WORKING_DAYS, 10)
        self.assertEqual(due, uk(2026, 11, 16, 23, 59).replace(second=59))

    def test_report_on_saturday_counts_from_monday(self):
        self.assertEqual(d.add_working_days(date(2026, 11, 7), 1), date(2026, 11, 9))

    def test_working_days_between(self):
        # Fri 6 Nov to Wed 11 Nov 2026: Mon, Tue, Wed = 3 working days
        self.assertEqual(d.working_days_between(date(2026, 11, 6), date(2026, 11, 11)), 3)
        self.assertEqual(d.working_days_between(date(2026, 11, 11), date(2026, 11, 6)), 0)

    def test_uses_uk_date_not_utc_date(self):
        # 23:30 UK time on 1 July 2026 is 22:30 UTC: the UK date (1 July,
        # a Wednesday) is the start date, so 1 working day = Thursday 2 July.
        reported = uk(2026, 7, 1, 23, 30).astimezone(timezone.utc)
        due = d.calculate_deadline(reported, d.WORKING_DAYS, 1)
        self.assertEqual(d.local_date(due), date(2026, 7, 2))


class BankHolidayTest(unittest.TestCase):
    def test_england_christmas(self):
        # Thu 24 Dec + 1: Fri 25 and Mon 28 are holidays -> Tue 29 Dec
        self.assertEqual(d.add_working_days(date(2026, 12, 24), 1, ENGLAND_2026), date(2026, 12, 29))

    def test_scotland_christmas_eve_is_not_a_working_day(self):
        # Wed 23 Dec + 1 in Scotland: 24, 25 and 28 are non-working -> Tue 29 Dec
        self.assertEqual(d.add_working_days(date(2026, 12, 23), 1, SCOTLAND_2026), date(2026, 12, 29))
        # ...but in England Christmas Eve is a working day
        self.assertEqual(d.add_working_days(date(2026, 12, 23), 1, ENGLAND_2026), date(2026, 12, 24))

    def test_easter_monday_england_only(self):
        # Thu 2 Apr 2026 + 1: Good Friday everywhere, Easter Monday only in England
        self.assertEqual(d.add_working_days(date(2026, 4, 2), 1, ENGLAND_2026), date(2026, 4, 7))
        self.assertEqual(d.add_working_days(date(2026, 4, 2), 1, SCOTLAND_2026), date(2026, 4, 6))

    def test_st_andrews_day_scotland_only(self):
        self.assertEqual(d.add_working_days(date(2026, 11, 27), 1, SCOTLAND_2026), date(2026, 12, 1))
        self.assertEqual(d.add_working_days(date(2026, 11, 27), 1, ENGLAND_2026), date(2026, 11, 30))

    def test_ten_days_over_new_year(self):
        # Mon 21 Dec 2026 + 10 working days in England -> Thu 7 Jan 2027
        self.assertEqual(d.add_working_days(date(2026, 12, 21), 10, ENGLAND_2026), date(2027, 1, 7))

    def test_is_working_day(self):
        self.assertFalse(d.is_working_day(date(2026, 12, 25), ENGLAND_2026))
        self.assertFalse(d.is_working_day(date(2026, 11, 28)))   # Saturday
        self.assertTrue(d.is_working_day(date(2026, 11, 27)))


class DeadlineStateTest(unittest.TestCase):
    def setUp(self):
        self.now = uk(2026, 11, 25, 12)   # Wednesday noon

    def state(self, deadline_at, unit=d.WORKING_DAYS, **kwargs):
        return d.deadline_state(deadline_at, unit, self.now, **kwargs)

    def test_no_deadline(self):
        self.assertEqual(self.state(None), d.NO_DEADLINE)

    def test_overdue(self):
        self.assertEqual(self.state(self.now - timedelta(minutes=1)), d.OVERDUE)

    def test_working_day_at_risk_within_two_working_days(self):
        # Friday 27 Nov is 2 working days after Wednesday 25 Nov
        self.assertEqual(self.state(d.end_of_day(date(2026, 11, 27))), d.AT_RISK)

    def test_working_day_on_track(self):
        # Monday 30 Nov is 3 working days away
        self.assertEqual(self.state(d.end_of_day(date(2026, 11, 30))), d.ON_TRACK)

    def test_bank_holiday_makes_case_at_risk_sooner(self):
        # A deadline on Mon 30 Nov is 3 working days away (on track)...
        monday = d.end_of_day(date(2026, 11, 30))
        self.assertEqual(self.state(monday), d.ON_TRACK)
        # ...but if Thu 26 Nov were a holiday it is only 2 working days away.
        self.assertEqual(self.state(monday, holidays={date(2026, 11, 26)}), d.AT_RISK)

    def test_hourly_at_risk_and_on_track(self):
        self.assertEqual(self.state(self.now + timedelta(hours=5), d.HOURS), d.AT_RISK)
        self.assertEqual(self.state(self.now + timedelta(hours=6), d.HOURS), d.AT_RISK)
        self.assertEqual(self.state(self.now + timedelta(hours=7), d.HOURS), d.ON_TRACK)

    def test_custom_at_risk_threshold(self):
        self.assertEqual(self.state(self.now + timedelta(hours=7), d.HOURS, at_risk_hours=8), d.AT_RISK)

    def test_completed_on_time_and_late(self):
        deadline = self.now - timedelta(hours=1)
        on_time = self.state(deadline, is_completed=True, completed_at=deadline - timedelta(hours=2))
        late = self.state(deadline, is_completed=True, completed_at=deadline + timedelta(minutes=1))
        self.assertEqual(on_time, d.MET)
        self.assertEqual(late, d.MISSED)

    def test_completed_exactly_at_deadline_is_met(self):
        deadline = self.now
        self.assertEqual(self.state(deadline, is_completed=True, completed_at=deadline), d.MET)

    def test_completed_without_time(self):
        self.assertEqual(self.state(self.now, is_completed=True), d.COMPLETED)

    def test_every_state_has_a_label(self):
        for state in (d.NO_DEADLINE, d.ON_TRACK, d.AT_RISK, d.OVERDUE, d.MET, d.MISSED, d.COMPLETED):
            self.assertIn(state, d.STATE_LABELS)

    def test_describe_rule(self):
        self.assertEqual(d.describe_rule(d.HOURS, 24), '24 hours')
        self.assertEqual(d.describe_rule(d.WORKING_DAYS, 1), '1 working day')
        self.assertEqual(d.describe_rule(d.WORKING_DAYS, 10), '10 working days')


if __name__ == '__main__':
    unittest.main()
