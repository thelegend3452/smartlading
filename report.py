import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import config as c
import db
from tariff import is_cheap, price_per_kwh

TZ = ZoneInfo(c.TZ)


def month_report(year: int, month: int):
    start = datetime(year, month, 1, tzinfo=TZ)
    end = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=TZ)
    rows = [(datetime.fromisoformat(t), e, p) for t, e, p in db.all_samples()]
    rows = [r for r in rows if start <= r[0] < end]

    cheap = dear = cost = peak = 0.0
    for (t0, e0, p0), (_, e1, _) in zip(rows, rows[1:]):
        kwh = max(e1 - e0, 0)
        if is_cheap(t0):
            cheap += kwh
        else:
            dear += kwh
        cost += kwh * price_per_kwh(t0) / 100
        peak = max(peak, p0 or 0)

    saved = cheap * (c.ENERGILEDD_DAG - c.ENERGILEDD_NATT) / 100
    total = cheap + dear
    print(f"--- {start:%B %Y} ---")
    print(f"Charged:       {total:.1f} kWh ({cheap:.1f} cheap / {dear:.1f} expensive)")
    print(f"Cost:          {cost:.0f} kr")
    print(f"Saved on energiledd vs daytime: {saved:.0f} kr")
    print(f"Charger peak:  {peak:.1f} kW")


if __name__ == "__main__":
    now = datetime.now(TZ)
    y, m = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (now.year, now.month)
    month_report(y, m)