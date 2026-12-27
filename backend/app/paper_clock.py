"""Scoped timestamps for isolated historical paper sessions."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime

_clock = ContextVar("historical_paper_time", default=None)


def now(tz):
    stamp = _clock.get()
    return datetime.now(tz) if stamp is None else stamp.astimezone(tz)


@contextmanager
def at(stamp):
    if stamp.utcoffset() is None:
        raise ValueError("Replay time must include a timezone")
    token = _clock.set(stamp)
    try:
        yield
    finally:
        _clock.reset(token)
