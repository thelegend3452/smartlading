import time
import requests
from datetime import datetime, timezone

API = "https://api.easee.com/api"
STATE = "https://api.easee.com/state"

OBS = {
    "chargerOpMode": 109,
    "totalPower": 120,
    "sessionEnergy": 121,
    "lifetimeEnergy": 124,
    "outputCurrent": 114,
    "dynamicChargerCurrent": 48,
}

def _utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")

class Easee:
    def __init__(self, user: str, password: str, charger_id: str):
        self.user, self.password, self.charger_id = user, password, charger_id
        self._token = self._refresh = None
        self._expires = 0.0

    def _store(self, data: dict):
        self._token = data["accessToken"]
        self._refresh = data["refreshToken"]
        self._expires = time.time() + data["expiresIn"] - 60

    def _login(self):
        r = requests.post(f"{API}/accounts/login",
                          json={"userName": self.user, "password": self.password},
                          timeout=15)
        r.raise_for_status()
        self._store(r.json())

    def _refresh_token(self):
        r = requests.post(f"{API}/accounts/refresh_token",
                          json={"accessToken": self._token, "refreshToken": self._refresh},
                          timeout=15)
        self._store(r.json()) if r.ok else self._login()

    def _headers(self) -> dict:
        if not self._token:
            self._login()
        elif time.time() > self._expires:
            self._refresh_token()
        return {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}

    def chargers(self) -> list:
        r = requests.get(f"{API}/chargers", headers=self._headers(), timeout=15)
        r.raise_for_status()
        return r.json()

    def observations(self, ids: list[int]) -> dict[int, object]:
        r = requests.get(f"{STATE}/{self.charger_id}/observations",
                         params={"ids": ",".join(map(str, ids))},
                         headers=self._headers(), timeout=15)
        r.raise_for_status()
        return {o["id"]: o["value"] for o in r.json()["observations"]}

    def state(self) -> dict:
        raw = self.observations(list(OBS.values()))
        return {name: raw.get(oid) for name, oid in OBS.items()}

    def set_current(self, amps: int, minutes: int = 40):
        r = requests.post(f"{API}/chargers/{self.charger_id}/commands/set_dynamic_charger_current",
                          json={"amps": amps, "minutes": minutes},
                          headers=self._headers(), timeout=15)
        r.raise_for_status()

    def hourly_energy(self, start: datetime, end: datetime) -> list[dict]:
        r = requests.get(f"{API}/chargers/lifetime-energy/{self.charger_id}/hourly",
                         params={"from": _utc(start), "to": _utc(end), "tz": "Europe/Oslo"},
                         headers=self._headers(), timeout=30)
        r.raise_for_status()
        return r.json()