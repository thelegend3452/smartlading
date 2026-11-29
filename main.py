import json
import logging
import math
import signal
import sys
import time
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import config as c
import db
from easee import Easee
from tariff import is_cheap

TZ = ZoneInfo(c.TZ)
FORCE_FILE = Path("force_until")
REASSERT = timedelta(minutes=30)
log = logging.getLogger("smartlad")


def kw_to_amps(kw: float) -> float:
    watts_per_amp = math.sqrt(3) * c.VOLTAGE if c.PHASES == 3 else c.VOLTAGE
    return kw * 1000 / watts_per_amp


def forced(now: datetime) -> bool:
    env = os.getenv("FORCE_UNTIL")
    if env:
        try:
            until = datetime.fromisoformat(env)
            if until.tzinfo is None:
                until = until.replace(tzinfo=TZ)
            if now < until:
                return True
        except ValueError:
            log.warning("Invalid FORCE_UNTIL: %s", env)

    if not FORCE_FILE.exists():
        return False
    if now < datetime.fromisoformat(FORCE_FILE.read_text().strip()):
        return True
    FORCE_FILE.unlink()
    return False

def once():
        easee = Easee(c.EASEE_USER, c.EASEE_PASSWORD, c.CHARGER_ID)
        now = datetime.now(TZ)
        amps = target_amps(now)
        easee.set_current(amps, minutes=0)
        log.info("Set %s A (cheap=%s, forced=%s)", amps, is_cheap(now), forced(now))

def target_amps(now: datetime) -> int:
    if forced(now):
        return c.MAX_AMPS
    if not is_cheap(now):
        return 0
    amps = int(kw_to_amps(c.MAX_HOUSE_KW - c.BASE_LOAD_KW))
    if amps < c.MIN_AMPS:
        log.warning("Headroom under 6 A, charging at minimum anyway")
        return c.MIN_AMPS
    return min(amps, c.MAX_AMPS)


def run():
    easee = Easee(c.EASEE_USER, c.EASEE_PASSWORD, c.CHARGER_ID)
    db.init()
    last_amps, last_sent = None, datetime.min.replace(tzinfo=TZ)

    def shutdown(*_):
        log.info("Stopping, restoring full current")
        easee.set_current(c.MAX_AMPS)
        sys.exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    while True:
        now = datetime.now(TZ)
        try:
            s = easee.state()
            db.log_sample(now, s["lifetimeEnergy"], s.get("totalPower", 0), s.get("chargerOpMode"))
            amps = target_amps(now)
            if amps != last_amps or now - last_sent > REASSERT:
                easee.set_current(amps)
                log.info("Set %s A (cheap=%s, mode=%s, power=%.1f kW)",
                         amps, is_cheap(now), s.get("chargerOpMode"), s.get("totalPower", 0))
                last_amps, last_sent = amps, now
        except Exception:
            log.exception("Loop failed, retrying next round")
        time.sleep(c.POLL_SECONDS)


def force(hours: float):
    until = datetime.now(TZ) + timedelta(hours=hours)
    FORCE_FILE.write_text(until.isoformat())
    print(f"Full power until {until:%H:%M} (applies within {c.POLL_SECONDS // 60} min)")


def show_state():
    s = Easee(c.EASEE_USER, c.EASEE_PASSWORD, c.CHARGER_ID).state()
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    args = sys.argv[1:]
    if args[:1] == ["force"] and len(args) == 2:
        force(float(args[1]))
    elif args[:1] == ["state"]:
        show_state()
    elif args[:1] == ["chargers"]:
        e = Easee(c.EASEE_USER, c.EASEE_PASSWORD, c.CHARGER_ID)
        print(json.dumps(e.chargers(), indent=2))
    elif args[:1] == ["once"]:
        once()
    else:
        run()