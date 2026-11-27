from datetime import date

from . import deadlines


def add_working_days(start: date, days: int, holidays=()) -> date:
    """Kept for existing code: the logic now lives in repairs/deadlines.py.

    Without `holidays` it behaves exactly as before (skips weekends only).
    """
    return deadlines.add_working_days(start, days, holidays)
