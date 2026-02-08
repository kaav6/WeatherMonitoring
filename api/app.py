import os
import time
import logging
from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
import psycopg2.extras

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

DB_HOST = os.environ.get("DB_HOST", "postgres")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "weatherdb")
DB_USER = os.environ.get("DB_USER", "weatheruser")
DB_PASS = os.environ.get("DB_PASS", "weatherpass")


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


@app.route("/api/current")
def current_weather():
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT DISTINCT ON (city)
                    id, city, temperature, humidity, wind_speed, pressure, weather_code,
                    recorded_at
                FROM weather_data
                ORDER BY city, recorded_at DESC
            """)
            rows = cur.fetchall()
            for row in rows:
                row["recorded_at"] = row["recorded_at"].isoformat()
            return jsonify(rows)
    finally:
        conn.close()


@app.route("/api/history")
def history():
    city = request.args.get("city", "Moscow")
    hours = int(request.args.get("hours", "24"))
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT id, city, temperature, humidity, wind_speed, pressure, weather_code,
                       recorded_at
                FROM weather_data
                WHERE city = %s AND recorded_at >= NOW() - INTERVAL '%s hours'
                ORDER BY recorded_at ASC
            """, (city, hours))
            rows = cur.fetchall()
            for row in rows:
                row["recorded_at"] = row["recorded_at"].isoformat()
            return jsonify(rows)
    finally:
        conn.close()


if __name__ == "__main__":
    wait_for_db()
    logger.info("API server starting on port 5000")
    app.run(host="0.0.0.0", port=5000)
