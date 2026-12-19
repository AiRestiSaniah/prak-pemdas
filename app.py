"""SmartClass — server Flask: dashboard + API JSON."""
import csv
import io

from flask import Flask, Response, jsonify, render_template, request, send_from_directory

import config
import database
from sensor import SensorService

app = Flask(__name__)
database.init_db()
service = SensorService()


@app.after_request
def no_cache_api(resp):
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/sw.js")
def sw():
    return send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")


@app.route("/api/latest")
def api_latest():
    return jsonify(service.snapshot())


@app.route("/api/history")
def api_history():
    return jsonify(database.history(request.args.get("range", "1h")))


@app.route("/api/logs")
def api_logs():
    return jsonify(database.logs(min(int(request.args.get("limit", 30)), 500)))


@app.route("/api/events")
def api_events():
    return jsonify(database.events(int(request.args.get("limit", 15))))


@app.route("/api/summary")
def api_summary():
    return jsonify(database.summary(24))


@app.route("/api/config")
def api_config():
    return jsonify({
        "temp_min": config.TEMP_MIN, "temp_max": config.TEMP_MAX,
        "hum_min": config.HUM_MIN, "hum_max": config.HUM_MAX,
        "occupied_timeout": config.OCCUPIED_TIMEOUT, "read_interval": config.READ_INTERVAL,
        "dht_pin": config.DHT_PIN, "pir_pin": config.PIR_PIN,
    })


@app.route("/api/export.csv")
def export_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "timestamp", "temperature_c", "humidity_pct", "occupied"])
    for r in database.export_rows():
        w.writerow(list(r))
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=smartclass_data.csv"})


if __name__ == "__main__":
    service.start()
    print(f"SmartClass berjalan — mode sensor: {service.mode} — http://0.0.0.0:{config.PORT}")
    app.run(host=config.HOST, port=config.PORT, threaded=True)
