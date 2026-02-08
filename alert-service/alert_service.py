import time
import os
import logging
import psycopg2
import psycopg2.extras

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

DB_HOST = os.environ.get("DB_HOST", "postgres")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "weatherdb")
DB_USER = os.environ.get("DB_USER", "weatheruser")
DB_PASS = os.environ.get("DB_PASS", "weatherpass")

INTERVAL = int(os.environ.get("ALERT_INTERVAL", "120"))

TEMP_HIGH = float(os.environ.get("TEMP_HIGH", "35"))
TEMP_LOW = float(os.environ.get("TEMP_LOW", "-30"))
WIND_MAX = float(os.environ.get("WIND_MAX", "20"))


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


def check_alerts():
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT DISTINCT ON (city)
                    city, temperature, wind_speed, recorded_at
                FROM weather_data
                ORDER BY city, recorded_at DESC
            """)
            rows = cur.fetchall()

        if not rows:
            logger.info("No weather data available yet")
            return

        alert_count = 0
        for row in rows:
            city = row["city"]
            temp = row["temperature"]
            wind = row["wind_speed"]

            if temp > TEMP_HIGH:
                logger.warning("ALERT: %s — temperature %.1f°C exceeds %.0f°C!", city, temp, TEMP_HIGH)
                alert_count += 1

            if temp < TEMP_LOW:
                logger.warning("ALERT: %s — temperature %.1f°C below %.0f°C!", city, temp, TEMP_LOW)
                alert_count += 1

            if wind > WIND_MAX:
                logger.warning("ALERT: %s — wind speed %.1f m/s exceeds %.0f m/s!", city, wind, WIND_MAX)
                alert_count += 1

        if alert_count == 0:
            logger.info("All cities within normal thresholds (%d cities checked)", len(rows))
        else:
            logger.warning("Total alerts: %d", alert_count)

    finally:
        conn.close()


def main():
    wait_for_db()
    logger.info("Alert service started. Interval: %ds. Thresholds: temp [%.0f, %.0f]°C, wind %.0f m/s",
                INTERVAL, TEMP_LOW, TEMP_HIGH, WIND_MAX)
    while True:
        try:
            check_alerts()
        except Exception as e:
            logger.error("Alert check error: %s", e)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
