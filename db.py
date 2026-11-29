import sqlite3
from config import DB_PATH


def _conn():
    return sqlite3.connect(DB_PATH)


def init():
    with _conn() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS samples (
            ts TEXT PRIMARY KEY,
            lifetime_kwh REAL,
            power_kw REAL,
            op_mode INTEGER)""")


def log_sample(ts, lifetime_kwh, power_kw, op_mode):
    with _conn() as con:
        con.execute("INSERT OR REPLACE INTO samples VALUES (?,?,?,?)",
                    (ts.isoformat(), lifetime_kwh, power_kw, op_mode))

def all_samples():
    with _conn() as con:
        return con.execute(
            "SELECT ts, lifetime_kwh, power_kw FROM samples ORDER BY ts").fetchall()