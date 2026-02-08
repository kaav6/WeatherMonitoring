import time
import os
import logging
import requests
import psycopg2

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DB_HOST = os.environ.get("DB_HOST", "postgres")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "weatherdb")
DB_USER = os.environ.get("DB_USER", "weatheruser")
DB_PASS = os.environ.get("DB_PASS", "weatherpass")

CITIES = {
    "Moscow":            {"lat": 55.7558, "lon": 37.6173},
    "Saint Petersburg":  {"lat": 59.9343, "lon": 30.3351},
    "Novosibirsk":       {"lat": 55.0084, "lon": 82.9357},
    "Yekaterinburg":     {"lat": 56.8389, "lon": 60.6057},
    "Kazan":             {"lat": 55.7887, "lon": 49.1221},
}

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

INTERVAL = int(os.environ.get("COLLECT_INTERVAL", "60"))


def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT,
        dbname=DB_NAME, user=DB_USER, password=DB_PASS,
    )


def wait_for_db(max_retries=30, delay=2):
    for attempt in range(1, max_retries + 1):
        try:
            conn = get_db_connection()
            conn.close()
            logger.info("Database connection established")
            return
        except psycopg2.OperationalError:
            logger.warning("Database not ready (attempt %d/%d), retrying in %ds...", attempt, max_retries, delay)
            time.sleep(delay)
    raise RuntimeError("Could not connect to database")


def fetch_weather(city, coords):
    params = {
        "latitude": coords["lat"],
        "longitude": coords["lon"],
        "current_weather": True,
        "hourly": "relativehumidity_2m,surface_pressure",
        "timezone": "auto",
        "forecast_days": 1,
    }
    resp = requests.get(OPEN_METEO_URL, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    current = data["current_weather"]
    temperature = current["temperature"]
    wind_speed = current["windspeed"]
    weather_code = current["weathercode"]

    hourly = data.get("hourly", {})
    humidity_list = hourly.get("relativehumidity_2m", [])
    pressure_list = hourly.get("surface_pressure", [])

    humidity = humidity_list[0] if humidity_list else None
    pressure = pressure_list[0] if pressure_list else None

    return {
        "city": city,
        "temperature": temperature,
        "humidity": humidity,
        "wind_speed": wind_speed,
        "pressure": pressure,
        "weather_code": weather_code,
    }


def save_weather(conn, weather):
    with conn.cursor() as cur:
        cur.execute(
            """INSERT INTO weather_data (city, temperature, humidity, wind_speed, pressure, weather_code)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (weather["city"], weather["temperature"], weather["humidity"],
             weather["wind_speed"], weather["pressure"], weather["weather_code"]),
        )
    conn.commit()


def collect_all():
    conn = get_db_connection()
    try:
        for city, coords in CITIES.items():
            try:
                weather = fetch_weather(city, coords)
                save_weather(conn, weather)
                logger.info("Saved: %s — %.1f°C, humidity=%.0f%%, wind=%.1f m/s",
                            city, weather["temperature"],
                            weather["humidity"] or 0, weather["wind_speed"])
            except Exception as e:
                logger.error("Error collecting data for %s: %s", city, e)
    finally:
        conn.close()


def main():
    wait_for_db()
    logger.info("Collector started. Interval: %ds. Cities: %d", INTERVAL, len(CITIES))
    while True:
        try:
            collect_all()
        except Exception as e:
            logger.error("Collection cycle error: %s", e)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
