from datetime import datetime
from zoneinfo import ZoneInfo
from main import target_amps

TZ = ZoneInfo("Europe/Oslo")
def amps(*d):
    return target_amps(datetime(*d, tzinfo=TZ))
def test_weekday_daytime_is_paused():
    assert amps(2026, 11, 30, 10) == 0

def test_weekday_night_charges():
    assert amps(2026, 11, 30, 23) > 0
    assert amps(2026, 11, 30, 5) > 0

def test_holiday_charges():
    assert amps(2026, 12, 25, 12) > 0

def test_boundaries():
    assert amps(2026, 11, 30, 6) == 0
    assert amps(2026, 11, 30, 22) > 0
