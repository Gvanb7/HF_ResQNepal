import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "floodguard.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Store readings received from both ESP32 boards
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                device_id TEXT,
                temperature_c REAL,
                humidity_pct REAL,
                soil_moisture REAL,
                water_level_cm REAL,
                rain_detected INTEGER
            )
        """)

        # Migrate existing databases safely
        existing_columns = {
            row["name"]
            for row in cursor.execute(
                "PRAGMA table_info(sensor_readings)"
            ).fetchall()
        }

        if "device_id" not in existing_columns:
            cursor.execute("""
                ALTER TABLE sensor_readings
                ADD COLUMN device_id TEXT
            """)

        if "rain_detected" not in existing_columns:
            cursor.execute("""
                ALTER TABLE sensor_readings
                ADD COLUMN rain_detected INTEGER
            """)

        # Store daily manually entered observations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_observations (
                observation_date TEXT PRIMARY KEY,
                rainfall_mm REAL NOT NULL,
                river_discharge_m3s REAL NOT NULL
            )
        """)

        # Store daily weather values for ML feature generation
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_weather (
                observation_date TEXT PRIMARY KEY,
                temperature_mean_c REAL,
                relative_humidity_mean_pct REAL,
                soil_moisture_0_100cm_m3m3 REAL,
                wind_speed_max_kmh REAL
            )
        """)

        # Store daily sensor summaries
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensor_daily_summaries (
                observation_date TEXT PRIMARY KEY,
                temperature_mean_c REAL,
                relative_humidity_mean_pct REAL,
                reading_count INTEGER NOT NULL DEFAULT 0,
                water_level_min_cm REAL,
                water_level_max_cm REAL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Store simulated rainfall separately from historical observations
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS simulated_rainfall (
                observation_date TEXT PRIMARY KEY,
                rainfall_mm REAL NOT NULL,
                data_source TEXT NOT NULL DEFAULT 'SIMULATED',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS simulated_weather (
                observation_date TEXT PRIMARY KEY,
                temperature_mean_c REAL NOT NULL,
                relative_humidity_mean_pct REAL NOT NULL,
                soil_moisture_0_100cm_m3m3 REAL NOT NULL,
                wind_speed_max_kmh REAL NOT NULL,
                data_source TEXT NOT NULL DEFAULT 'SIMULATED',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Store simulated weather separately from historical weather
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS simulated_weather (
                observation_date TEXT PRIMARY KEY,
                temperature_mean_c REAL NOT NULL,
                relative_humidity_mean_pct REAL NOT NULL,
                soil_moisture_0_100cm_m3m3 REAL NOT NULL,
                wind_speed_max_kmh REAL NOT NULL,
                data_source TEXT NOT NULL DEFAULT 'SIMULATED',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

                # Store historical and simulated ML predictions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS prediction_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                input_observation_date TEXT NOT NULL,
                forecast_date TEXT NOT NULL,
                predicted_discharge_m3s REAL NOT NULL,
                data_source TEXT NOT NULL,
                model_name TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()

    finally:
        connection.close()

    print("FloodGuard AI database initialized successfully.")


def update_board1_daily_summary(connection, observation_date):
    connection.execute("""
        INSERT INTO sensor_daily_summaries (
            observation_date,
            temperature_mean_c,
            relative_humidity_mean_pct,
            reading_count,
            water_level_min_cm,
            water_level_max_cm,
            updated_at
        )
        SELECT
            ?,
            AVG(temperature_c),
            AVG(humidity_pct),
            COUNT(*),
            MIN(water_level_cm),
            MAX(water_level_cm),
            CURRENT_TIMESTAMP
        FROM sensor_readings
        WHERE device_id = 'ESP32_BOARD_1'
          AND DATE(
              DATETIME(recorded_at, '+5 hours', '+45 minutes')
          ) = ?
        ON CONFLICT(observation_date) DO UPDATE SET
            temperature_mean_c = excluded.temperature_mean_c,
            relative_humidity_mean_pct = excluded.relative_humidity_mean_pct,
            reading_count = excluded.reading_count,
            water_level_min_cm = excluded.water_level_min_cm,
            water_level_max_cm = excluded.water_level_max_cm,
            updated_at = CURRENT_TIMESTAMP
    """, (observation_date, observation_date))


if __name__ == "__main__":
    initialize_database()