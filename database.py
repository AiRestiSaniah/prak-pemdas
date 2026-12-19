"""Modul basis data SQLite: tabel readings (sesuai Tabel 3.4) dan events."""
import sqlite3
import threading
from datetime import datetime, timedelta

import config

_lock = threading.Lock()
FMT = "%Y-%m-%d %H:%M:%S"


def _conn():
    c = sqlite3.connect(config.DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with _lock, _conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS readings(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME NOT NULL,
                temperature REAL NOT NULL,
                humidity REAL NOT NULL,
                occupied INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_readings_ts ON readings(timestamp);
            CREATE TABLE IF NOT EXISTS events(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME NOT NULL,
                kind TEXT NOT NULL,       -- occupancy | alert
                level TEXT NOT NULL,      -- info | warning | danger
                message TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_events_ts ON events(timestamp);
            """
        )


def now():
    return datetime.now().strftime(FMT)


def save_reading(temp, hum, occupied):
    with _lock, _conn() as c:
        c.execute(
            "INSERT INTO readings(timestamp,temperature,humidity,occupied) VALUES(?,?,?,?)",
            (now(), temp, hum, 1 if occupied else 0),
        )


def save_event(kind, level, message):
    with _lock, _conn() as c:
        c.execute("INSERT INTO events(timestamp,kind,level,message) VALUES(?,?,?,?)",
                  (now(), kind, level, message))


def latest():
    with _lock, _conn() as c:
        r = c.execute("SELECT * FROM readings ORDER BY id DESC LIMIT 1").fetchone()
    return dict(r) if r else None


# rentang -> (lama, lebar bucket detik) supaya grafik tidak terlalu padat
RANGES = {"1h": (timedelta(hours=1), 0), "24h": (timedelta(hours=24), 300), "7d": (timedelta(days=7), 1800)}


def history(rng="1h"):
    span, bucket = RANGES.get(rng, RANGES["1h"])
    since = (datetime.now() - span).strftime(FMT)
    with _lock, _conn() as c:
        if bucket == 0:
            rows = c.execute(
                "SELECT timestamp,temperature,humidity,occupied FROM readings WHERE timestamp>=? ORDER BY id",
                (since,)).fetchall()
        else:
            rows = c.execute(
                f"""SELECT MIN(timestamp) AS timestamp,
                           ROUND(AVG(temperature),1) AS temperature,
                           ROUND(AVG(humidity),1) AS humidity,
                           MAX(occupied) AS occupied
                    FROM readings WHERE timestamp>=?
                    GROUP BY CAST(strftime('%s',timestamp) AS INTEGER)/{bucket}
                    ORDER BY 1""", (since,)).fetchall()
    return [dict(r) for r in rows]


def logs(limit=30):
    with _lock, _conn() as c:
        rows = c.execute("SELECT * FROM readings ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def events(limit=20):
    with _lock, _conn() as c:
        rows = c.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def summary(hours=24):
    since = (datetime.now() - timedelta(hours=hours)).strftime(FMT)
    with _lock, _conn() as c:
        r = c.execute(
            """SELECT COUNT(*) n, MIN(temperature) tmin, MAX(temperature) tmax, AVG(temperature) tavg,
                      MIN(humidity) hmin, MAX(humidity) hmax, AVG(humidity) havg,
                      AVG(occupied)*100 occ_pct
               FROM readings WHERE timestamp>=?""", (since,)).fetchone()
    return dict(r)


def export_rows():
    with _lock, _conn() as c:
        return c.execute("SELECT id,timestamp,temperature,humidity,occupied FROM readings ORDER BY id").fetchall()


def cleanup():
    cutoff = (datetime.now() - timedelta(days=config.KEEP_DAYS)).strftime(FMT)
    with _lock, _conn() as c:
        c.execute("DELETE FROM readings WHERE timestamp<?", (cutoff,))
        c.execute("DELETE FROM events WHERE timestamp<?", (cutoff,))
