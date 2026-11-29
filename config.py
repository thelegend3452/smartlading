import os
from dotenv import load_dotenv

load_dotenv()

EASEE_USER = os.environ["EASEE_USER"]
EASEE_PASSWORD = os.environ["EASEE_PASSWORD"]
CHARGER_ID = os.environ["EASEE_CHARGER_ID"]

TZ = "Europe/Oslo"

ENERGILEDD_DAG = float(os.getenv("ENERGILEDD_DAG", 46.40))
ENERGILEDD_NATT = float(os.getenv("ENERGILEDD_NATT", 31.40))
NORGESPRIS = float(os.getenv("NORGESPRIS", 50.0))
PAASLAG = float(os.getenv("PAASLAG", 0.0))

MAX_HOUSE_KW = float(os.getenv("MAX_HOUSE_KW", 10))
BASE_LOAD_KW = float(os.getenv("BASE_LOAD_KW", 3))
VOLTAGE = float(os.getenv("VOLTAGE", 230))
PHASES = int(os.getenv("PHASES", 3))
MIN_AMPS = 6
MAX_AMPS = int(os.getenv("MAX_AMPS", 16))

POLL_SECONDS = 300
DB_PATH = "smartlad.db"