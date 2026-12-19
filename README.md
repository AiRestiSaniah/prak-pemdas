# SmartClass — Monitoring Ruang Kelas Berbasis IoT

Raspberry Pi 4B + **DHT11** (suhu & kelembapan) + **PIR HC-SR501** (gerakan).
Versi *downgrade*: **tanpa LED dan buzzer** — peringatan ditampilkan di dashboard web / aplikasi Android.

## 1. Pin yang disambungkan ke Raspberry Pi (skema BCM)

| Komponen | Pin komponen | GPIO (BCM) | Pin fisik | Kabel |
|---|---|---|---|---|
| DHT11 | VCC / `+` | 3,3 V | **1** | merah |
| DHT11 | DATA / `OUT` | **GPIO4** | **7** | kuning |
| DHT11 | GND / `-` | GND | **9** | hitam |
| PIR HC-SR501 | VCC | 5 V | **2** | merah |
| PIR HC-SR501 | OUT | **GPIO17** | **11** | kuning |
| PIR HC-SR501 | GND | GND | **6** | hitam |

```
 Header Raspberry Pi (tampak atas, pin 1 di pojok kiri atas SD-card)
      3V3  (1) o o (2)  5V   <- PIR VCC
 GPIO2/SDA (3) o o (4)  5V
 GPIO3/SCL (5) o o (6)  GND  <- PIR GND
  DHT DATA (7) o o (8)       <- GPIO4 = pin 7
       GND (9) o o (10)
  PIR OUT (11) o o (12)      <- GPIO17 = pin 11
```
(DHT11: pin 1 = 3V3, pin 7 = DATA, pin 9 = GND)

Catatan perakitan:
- Bila DHT11 berupa **sensor 3 kaki (modul)**, resistor pull-up sudah ada. Bila **4 kaki** (telanjang), pasang resistor **10 kΩ** antara DATA dan 3,3 V.
- PIR HC-SR501 memakai 5 V tetapi output-nya 3,3 V (aman untuk GPIO). Beri waktu pemanasan ±30–60 detik saat pertama dinyalakan.
- Putar potensiometer PIR: *Sensitivity* (jarak) dan *Time delay* (set pendek, mis. 2–3 dtk).
- Pasang PIR ±2 m di sudut menghadap area duduk; DHT11 jauh dari proyektor/jendela.
- LED, resistor 220 Ω, buzzer, GPIO22/23/27 **tidak dipakai** lagi.

## 2. Instalasi di Raspberry Pi
```bash
# salin folder smartclass/ ke Pi (mis. dengan scp / flashdisk), lalu:
cd smartclass
bash install.sh
```
Selesai — layanan `smartclass` langsung berjalan dan otomatis aktif tiap Pi menyala (systemd).
Buka dari HP/laptop (Wi-Fi yang sama): `http://<IP-Raspberry>:5000` (cek IP: `hostname -I`, atau `http://raspberrypi.local:5000`).

Uji manual: `python3 app.py` · Uji tanpa perangkat keras: `SC_SIMULATE=1 python3 app.py`
Log layanan: `journalctl -u smartclass -f`

## 3. Struktur file
| File | Fungsi |
|---|---|
| `sensor.py` | Baca DHT11 (retry) & PIR, status TERISI/KOSONG (timeout 5 mnt), mode simulasi otomatis |
| `database.py` | SQLite: tabel `readings` (Tabel 3.4) + `events` |
| `alert.py` | Logika ambang batas (perangkat lunak saja, tanpa LED/buzzer) |
| `app.py` | Flask: dashboard + `/api/latest`, `/api/history?range=1h\|24h\|7d`, `/api/logs`, `/api/events`, `/api/summary`, `/api/export.csv` |
| `config.py` | Pin, ambang batas, interval (bisa diubah via env `SC_*`) |
| `templates/index.html` | Dashboard (gauge, status ruangan, grafik, log, CSV, tema gelap/terang) |

Ubah ambang batas contoh: `SC_TEMP_MAX=28 python3 app.py` atau tambahkan `Environment=SC_TEMP_MAX=28` di `smartclass.service`.

## 4. Aplikasi Android (APK)
Folder `android/` berisi proyek Android Studio. Aplikasi membungkus dashboard dan menyimpan alamat Raspberry Pi
(layar pengaturan muncul saat pertama dibuka; ketuk ikon ⚙ untuk mengubah). Cara membuat APK:

**A. Android Studio** — *File > Open* folder `android/` → *Build > Build APK(s)* → `app/build/outputs/apk/debug/app-debug.apk`.

**B. Tanpa install apa pun (GitHub Actions)** — upload seluruh isi folder ini ke repo GitHub → tab *Actions* →
*Build APK* → unduh artifact `SmartClass-APK`.

**C. Tanpa APK** — buka dashboard di Chrome HP → menu ⋮ → *Tambahkan ke layar utama* (PWA, tampil seperti aplikasi).

## 5. Keamanan (sesuai proposal)
Ganti kata sandi bawaan Pi, batasi SSH, jangan buka port 5000 ke internet. Sistem tidak merekam gambar/suara.
