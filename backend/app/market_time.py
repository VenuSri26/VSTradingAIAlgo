from datetime import date, datetime, time, timedelta, timezone


IST = timezone(timedelta(hours=5, minutes=30))
NSE_REGULAR_OPEN = time(9, 15)
NSE_INDEX_CLOSE = time(15, 30)
NSE_THREE_MINUTE_BARS = 125


def previous_session(day, is_session):
    for days_back in range(1, 32):
        candidate = day - timedelta(days=days_back)
        if is_session(candidate):
            return candidate
    return None


def nse_index_session_bounds(day: date) -> tuple[datetime, datetime]:
    return datetime.combine(day, NSE_REGULAR_OPEN, IST), datetime.combine(day, NSE_INDEX_CLOSE, IST)

# NSE F&O circulars 71777 and 78112, including the January 2026 amendment 72262.
_NSE_FO_HOLIDAYS = {
    2026: frozenset(date.fromisoformat(value) for value in (
        "2026-01-15", "2026-01-26", "2026-03-03", "2026-03-26", "2026-03-31",
        "2026-04-03", "2026-04-14", "2026-05-01", "2026-05-28", "2026-06-26",
        "2026-09-14", "2026-10-02", "2026-10-20", "2026-11-10", "2026-11-24",
        "2026-12-25",
    )),
    2027: frozenset(date.fromisoformat(value) for value in (
        "2027-01-26", "2027-03-10", "2027-03-22", "2027-03-26", "2027-04-14",
        "2027-04-15", "2027-04-19", "2027-05-17", "2027-06-16", "2027-10-29",
    )),
}


def is_regular_nse_fo_day(day: date) -> bool:
    holidays = _NSE_FO_HOLIDAYS.get(day.year)
    return holidays is not None and day.weekday() < 5 and day not in holidays
