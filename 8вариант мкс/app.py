"""Проект №2, вариант 8: текущее положение Международной космической станции."""
from datetime import datetime, timezone
from time import time

import requests
from flask import Flask, jsonify, render_template

app = Flask(__name__)

# Основной API соответствует методичке. Второй API используется только как резерв.
OPEN_NOTIFY_URL = "http://api.open-notify.org/iss-now.json"
FALLBACK_URL = "https://api.wheretheiss.at/v1/satellites/25544"
CACHE_TTL = 60
_cache = {"saved_at": 0.0, "data": None}


def normalize_position(latitude, longitude, timestamp, source):
    latitude = float(latitude)
    longitude = float(longitude)
    timestamp = int(timestamp)
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError("API вернул координаты вне допустимого диапазона.")
    map_url = (
        "https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=4/{lat}/{lon}"
        .format(lat=latitude, lon=longitude)
    )
    return {
        "latitude": latitude,
        "longitude": longitude,
        "timestamp": timestamp,
        "time_utc": datetime.fromtimestamp(timestamp, timezone.utc).strftime("%d.%m.%Y %H:%M:%S UTC"),
        "map_url": map_url,
        "source": source,
    }


def request_position():
    """Сначала запрашивает Open Notify, при сбое пробует резервный API."""
    errors = []
    try:
        response = requests.get(OPEN_NOTIFY_URL, timeout=8)
        response.raise_for_status()
        payload = response.json()
        if payload.get("message") != "success":
            raise ValueError("Open Notify вернул статус, отличный от success.")
        pos = payload["iss_position"]
        return normalize_position(pos["latitude"], pos["longitude"], payload["timestamp"], "Open Notify")
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        errors.append("Open Notify: " + str(exc))

    try:
        response = requests.get(FALLBACK_URL, timeout=8)
        response.raise_for_status()
        payload = response.json()
        return normalize_position(payload["latitude"], payload["longitude"], payload["timestamp"], "Where the ISS at?")
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        errors.append("Резервный API: " + str(exc))

    raise RuntimeError("Не удалось получить координаты. " + " | ".join(errors))


def get_iss_position():
    now = time()
    if _cache["data"] is not None and now - _cache["saved_at"] < CACHE_TTL:
        result = dict(_cache["data"])
        result["cached"] = True
        return result
    data = request_position()
    _cache["saved_at"] = now
    _cache["data"] = data
    result = dict(data)
    result["cached"] = False
    return result


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/iss")
def iss():
    try:
        return jsonify(get_iss_position())
    except Exception as exc:
        app.logger.exception("Не удалось получить положение МКС")
        return jsonify({"error": "Сейчас не удалось получить координаты МКС. Проверь подключение к интернету и нажми «Обновить» ещё раз.", "details": str(exc)}), 502


@app.route("/health")
def health():
    return jsonify({"status": "ok", "message": "Flask-сервер запущен"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
