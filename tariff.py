from datetime import datetime
import holidays
import config as c

_holidays = holidays.Norway()


def is_cheap(dt: datetime) -> bool:
    if dt.weekday() >= 5 or dt.date() in _holidays:
        return True
    return dt.hour >= 22 or dt.hour < 6


def energiledd(dt: datetime) -> float:
    return c.ENERGILEDD_NATT if is_cheap(dt) else c.ENERGILEDD_DAG


def price_per_kwh(dt: datetime) -> float:
    return c.NORGESPRIS + c.PAASLAG + energiledd(dt)