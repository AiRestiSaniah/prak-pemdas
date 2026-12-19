"""Logika ambang batas (perangkat lunak saja — tanpa LED/buzzer).

Peringatan ditampilkan sebagai indikator warna & banner di dashboard/aplikasi
serta dicatat sebagai event di basis data.
"""
import config

LEVELS = {"normal": 0, "warning": 1, "danger": 2}


def _grade(value, lo, hi, margin):
    if lo <= value <= hi:
        return "normal"
    off = (lo - value) if value < lo else (value - hi)
    return "danger" if off >= margin else "warning"


def evaluate(temp, hum):
    """Kembalikan (level_total, level_suhu, level_lembap, [pesan])."""
    lt = _grade(temp, config.TEMP_MIN, config.TEMP_MAX, config.TEMP_DANGER_MARGIN)
    lh = _grade(hum, config.HUM_MIN, config.HUM_MAX, config.HUM_DANGER_MARGIN)
    msgs = []
    if lt != "normal":
        arah = "terlalu panas" if temp > config.TEMP_MAX else "terlalu dingin"
        msgs.append(f"Suhu {temp:.1f}°C {arah} (ideal {config.TEMP_MIN:.0f}–{config.TEMP_MAX:.0f}°C)")
    if lh != "normal":
        arah = "terlalu lembap" if hum > config.HUM_MAX else "terlalu kering"
        msgs.append(f"Kelembapan {hum:.0f}% {arah} (ideal {config.HUM_MIN:.0f}–{config.HUM_MAX:.0f}%)")
    total = max(lt, lh, key=lambda x: LEVELS[x])
    return total, lt, lh, msgs
