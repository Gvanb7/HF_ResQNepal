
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
    cursor = connection.cursor()

    # Store readings received from ESP32
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            temperature_c REAL,
            humidity_pct REAL,
            soil_moisture REAL,
            water_level_cm REAL
        )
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

    connection.commit()
    connection.close()

    print("FloodGuard AI database initialized successfully.")


if __name__ == "__main__":
    initialize_database()
