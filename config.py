"""Konfigurasi SmartClass. Semua nilai bisa diubah lewat environment variable."""
import os

# --- Pin GPIO (skema BCM) -------------------------------------------------
# DHT11 DATA -> GPIO4  (pin fisik 7)
# PIR   OUT  -> GPIO17 (pin fisik 11)
DHT_PIN = int(os.getenv("SC_DHT_PIN", 4))
PIR_PIN = int(os.getenv("SC_PIR_PIN", 17))

# --- Pembacaan sensor -----------------------------------------------------
READ_INTERVAL = int(os.getenv("SC_READ_INTERVAL", 5))      # detik, DHT11 dibaca tiap 5 dtk
OCCUPIED_TIMEOUT = int(os.getenv("SC_OCCUPIED_TIMEOUT", 300))  # 5 menit tanpa gerak => KOSONG
DHT_RETRIES = 5

# --- Ambang batas kenyamanan (Bab 2.2 proposal) ---------------------------
TEMP_MIN = float(os.getenv("SC_TEMP_MIN", 23))
TEMP_MAX = float(os.getenv("SC_TEMP_MAX", 27))
HUM_MIN = float(os.getenv("SC_HUM_MIN", 40))
HUM_MAX = float(os.getenv("SC_HUM_MAX", 70))
# Selisih dari batas yang dianggap "bahaya" (merah); di bawahnya "waspada" (kuning)
TEMP_DANGER_MARGIN = 3.0
HUM_DANGER_MARGIN = 10.0

# --- Server & data --------------------------------------------------------
HOST = os.getenv("SC_HOST", "0.0.0.0")
PORT = int(os.getenv("SC_PORT", 5000))
DB_PATH = os.getenv("SC_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "smartclass.db"))
KEEP_DAYS = int(os.getenv("SC_KEEP_DAYS", 30))     # data lebih lama dari ini dihapus otomatis

# Paksa mode simulasi (data palsu, untuk uji tanpa Raspberry Pi): SC_SIMULATE=1
SIMULATE = os.getenv("SC_SIMULATE", "").lower() in ("1", "true", "yes")
