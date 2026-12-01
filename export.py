import json
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import config as c
from easee import Easee
from tariff import is_cheap, price_per_kwh

TZ = ZoneInfo(c.TZ)
DAYS_BACK = 60
ACTIVE_SINCE = date.fromisoformat(os.getenv("ACTIVE_SINCE", "2026-11-29"))
FLAG_KWH = 3.0
OUT = Path("docs/data.json")


def to_local(row: dict) -> datetime:
    dt = datetime.fromisoformat(row["date"].replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(TZ)


def is_workday(d: date) -> bool:
    return not is_cheap(datetime(d.year, d.month, d.day, 12, tzinfo=TZ))


def fetch(easee: Easee, start: datetime, end: datetime) -> dict[datetime, float]:
    hours: dict[datetime, float] = {}
    cur = start
    while cur < end:
        nxt = min(cur + timedelta(days=7), end)
        for row in easee.hourly_energy(cur, nxt):
            hours[to_local(row)] = float(row["consumption"] or 0)
        cur = nxt
    return hours


def summarize(days: list[dict]) -> dict:
    cheap = sum(d["cheap"] for d in days)
    dear = sum(d["dear"] for d in days)
    total = cheap + dear
    return {
        "kwh": round(total, 1),
        "cheap_kwh": round(cheap, 1),
        "dear_kwh": round(dear, 1),
        "cheap_share": round(cheap / total, 3) if total else None,
        "cost": round(sum(d["cost"] for d in days), 2),
        "saved": round(sum(d["saved"] for d in days), 2),
        "days": len(days),
    }


def build(hours: dict[datetime, float], today: date) -> dict:
    by_day: dict[date, dict] = defaultdict(lambda: {"cheap": 0.0, "dear": 0.0, "cost": 0.0})
    profile = [0.0] * 24
    for dt, kwh in hours.items():
        d = by_day[dt.date()]
        d["cheap" if is_cheap(dt) else "dear"] += kwh
        d["cost"] += kwh * price_per_kwh(dt) / 100
        if dt.date() >= ACTIVE_SINCE and is_workday(dt.date()):
            profile[dt.hour] += kwh

    diff = (c.ENERGILEDD_DAG - c.ENERGILEDD_NATT) / 100
    first = today - timedelta(days=DAYS_BACK - 1)
    days = []
    for i in range(DAYS_BACK):
        d = first + timedelta(days=i)
        v = by_day.get(d, {"cheap": 0.0, "dear": 0.0, "cost": 0.0})
        days.append({
            "date": d.isoformat(),
            "workday": is_workday(d),
            "active": d >= ACTIVE_SINCE,
            "cheap": round(v["cheap"], 2),
            "dear": round(v["dear"], 2),
            "cost": round(v["cost"], 2),
            "saved": round(v["cheap"] * diff, 2) if d >= ACTIVE_SINCE else 0.0,
        })

    after = [d for d in days if d["active"]]
    before = [d for d in days if not d["active"]]
    workdays_after = sum(1 for d in after if d["workday"]) or 1

    return {
        "updated": datetime.now(TZ).isoformat(timespec="minutes"),
        "active_since": ACTIVE_SINCE.isoformat(),
        "rates": {
            "energiledd_dag": c.ENERGILEDD_DAG,
            "energiledd_natt": c.ENERGILEDD_NATT,
            "norgespris": c.NORGESPRIS,
            "paaslag": c.PAASLAG,
        },
        "flag_kwh": FLAG_KWH,
        "days": days,
        "after": summarize(after),
        "before": summarize(before),
        "workday_profile": [round(v / workdays_after, 2) for v in profile],
        "flagged": [d["date"] for d in after if d["dear"] > FLAG_KWH],
    }


def main():
    easee = Easee(c.EASEE_USER, c.EASEE_PASSWORD, c.CHARGER_ID)
    now = datetime.now(TZ)
    today = now.date()
    start = datetime(today.year, today.month, today.day, tzinfo=TZ) - timedelta(days=DAYS_BACK - 1)
    hours = fetch(easee, start.astimezone(timezone.utc), now.astimezone(timezone.utc))

    if "--debug" in sys.argv:
        for dt, kwh in sorted(hours.items()):
            if kwh > 0:
                print(f"{dt:%a %Y-%m-%d %H:00}  {kwh:6.2f} kWh  {'cheap' if is_cheap(dt) else 'EXPENSIVE'}")
        return

    data = build(hours, today)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    a = data["after"]
    print(f"Wrote {OUT}: {a['kwh']} kWh since {data['active_since']}, saved {a['saved']} kr, "
          f"flagged days: {data['flagged'] or 'none'}")


if __name__ == "__main__":
    main()