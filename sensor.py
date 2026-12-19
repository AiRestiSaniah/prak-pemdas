"""Pembacaan DHT11 + PIR HC-SR501, penentuan status TERISI/KOSONG.

Berjalan di Raspberry Pi (gpiozero + adafruit-circuitpython-dht).
Jika pustaka tidak ada (mis. di laptop) otomatis memakai mode SIMULASI.
"""
import math
import random
import threading
import time

import alert
import config
import database

try:
    if config.SIMULATE:
        raise ImportError("simulasi dipaksa")
    import adafruit_dht
    import board
    from gpiozero import MotionSensor
    HARDWARE = True
except Exception:  # noqa: BLE001
    HARDWARE = False


class SensorService:
    def __init__(self):
        self.lock = threading.Lock()
        self.temp = None
        self.hum = None
        self.updated = None            # epoch bacaan DHT sukses terakhir
        self.last_motion = None        # epoch gerakan terakhir
        self.motion_now = False
        self.errors = 0
        self.last_level = "normal"
        self.was_occupied = None
        self.mode = "hardware" if HARDWARE else "simulasi"
        self._stop = threading.Event()
        if HARDWARE:
            self.dht = adafruit_dht.DHT11(getattr(board, f"D{config.DHT_PIN}"), use_pulseio=False)
            self.pir = MotionSensor(config.PIR_PIN, queue_len=1)
            self.pir.when_motion = self._on_motion
            self.pir.when_no_motion = lambda: setattr(self, "motion_now", False)

    # -- PIR -----------------------------------------------------------
    def _on_motion(self):
        with self.lock:
            self.last_motion = time.time()
            self.motion_now = True

    # -- DHT11 ---------------------------------------------------------
    def _read_dht(self):
        if not HARDWARE:
            t = time.time()
            temp = 26.5 + 2.6 * math.sin(t / 240) + random.uniform(-0.3, 0.3)
            hum = 58 + 9 * math.sin(t / 310 + 1) + random.uniform(-0.8, 0.8)
            # gerakan acak: simulasi orang kadang bergerak
            if random.random() < 0.12:
                self._on_motion()
            elif random.random() < 0.5:
                self.motion_now = False
            return round(temp, 1), round(hum, 1)
        for _ in range(config.DHT_RETRIES):   # DHT11 sering gagal baca -> coba lagi
            try:
                t, h = self.dht.temperature, self.dht.humidity
                if t is not None and h is not None:
                    return float(t), float(h)
            except RuntimeError:
                pass
            time.sleep(2)
        return None

    # -- status --------------------------------------------------------
    def occupied(self):
        return self.last_motion is not None and (time.time() - self.last_motion) < config.OCCUPIED_TIMEOUT

    def snapshot(self):
        with self.lock:
            now = time.time()
            occ = self.occupied()
            if self.temp is not None:
                total, lt, lh, msgs = alert.evaluate(self.temp, self.hum)
            else:
                total = lt = lh = "normal"
                msgs = []
            return {
                "temperature": self.temp,
                "humidity": self.hum,
                "occupied": occ,
                "motion_now": self.motion_now,
                "last_motion_ago": None if self.last_motion is None else int(now - self.last_motion),
                "vacant_in": max(0, int(config.OCCUPIED_TIMEOUT - (now - self.last_motion))) if occ else 0,
                "updated_ago": None if self.updated is None else int(now - self.updated),
                "level": total, "temp_level": lt, "hum_level": lh, "messages": msgs,
                "mode": self.mode, "errors": self.errors,
                "server_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            }

    # -- loop utama ----------------------------------------------------
    def _loop(self):
        n = 0
        while not self._stop.is_set():
            res = self._read_dht()
            if res:
                with self.lock:
                    self.temp, self.hum = res
                    self.updated = time.time()
                    occ = self.occupied()
                database.save_reading(res[0], res[1], occ)
                self._log_changes(res, occ)
            else:
                self.errors += 1
            n += 1
            if n % 720 == 0:
                database.cleanup()
            self._stop.wait(config.READ_INTERVAL)

    def _log_changes(self, res, occ):
        if self.was_occupied is None:
            self.was_occupied = occ
        elif occ != self.was_occupied:
            self.was_occupied = occ
            database.save_event("occupancy", "info",
                                "Ruangan mulai terisi (gerakan terdeteksi)" if occ
                                else f"Ruangan kosong (tidak ada gerakan {config.OCCUPIED_TIMEOUT // 60} menit)")
        total, _, _, msgs = alert.evaluate(*res)
        if total != self.last_level:
            if total == "normal":
                database.save_event("alert", "info", "Kondisi ruangan kembali normal")
            else:
                database.save_event("alert", total, "; ".join(msgs))
            self.last_level = total

    def start(self):
        threading.Thread(target=self._loop, daemon=True, name="sensor-loop").start()
