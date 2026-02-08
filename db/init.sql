CREATE TABLE IF NOT EXISTS weather_data (
    id SERIAL PRIMARY KEY,
    city VARCHAR(100) NOT NULL,
    temperature REAL,
    humidity REAL,
    wind_speed REAL,
    pressure REAL,
    weather_code INTEGER,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_weather_city ON weather_data (city);
CREATE INDEX IF NOT EXISTS idx_weather_recorded_at ON weather_data (recorded_at);
