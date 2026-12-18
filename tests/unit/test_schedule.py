"""Free-slot rules: shifts, leave, bookings and long jobs."""
from datetime import UTC, date, datetime, time, timedelta, timezone

from app.modules.tickets.schedule import Rules, first_free, on_shift_hours, windows_for

IST = timezone(timedelta(hours=5, minutes=30))
CFG = Rules(IST, time(9), time(18), 7, 2, 3, ("day",))
D = date(2026, 12, 21)


def at(hour: int, day: date = D) -> datetime:
    return datetime.combine(day, time(hour), IST)


def test_slot_skips_booked_time_and_needs_the_whole_length():
    shift = [(at(9), at(18))]
    assert first_free(shift, [], 2, at(7)) == at(9)
    assert first_free(shift, [(at(9), at(11))], 2, at(9)) == at(11)
    assert first_free(shift, [(at(10), at(17))], 2, at(9)) is None  # one hour before and one after
    assert first_free(shift, [], 2, at(17)) is None  # too late today


def test_a_job_longer_than_a_shift_takes_a_whole_free_shift():
    assert first_free([(at(9), at(18))], [], 14, at(8)) == at(9)
    assert first_free([(at(9), at(18))], [(at(9), at(10))], 14, at(8)) is None


def test_leave_gives_no_window_and_a_day_without_a_row_gets_the_default_shift():
    next_day = D + timedelta(days=1)
    leave = [(at(0), at(0))]
    assert windows_for(leave, [D, next_day], CFG) == [(at(9, next_day), at(18, next_day))]


def test_shift_hours_are_read_in_the_configured_zone():
    assert on_shift_hours(datetime(2026, 12, 21, 4, 0, tzinfo=UTC), CFG)  # 09:30 in India
    assert not on_shift_hours(datetime(2026, 12, 21, 14, 0, tzinfo=UTC), CFG)  # 19:30 in India
