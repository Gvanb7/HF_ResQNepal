from database import get_connection

connection = get_connection()

print("Latest observations:")
print(
    connection.execute(
        "SELECT MAX(observation_date) FROM daily_observations"
    ).fetchone()[0]
)

print("\nLatest weather:")
print(
    connection.execute(
        "SELECT MAX(observation_date) FROM daily_weather"
    ).fetchone()[0]
)

print("\nLatest ESP32 BOARD 1 readings:")

rows = connection.execute("""
    SELECT id, recorded_at, device_id,
           temperature_c, humidity_pct, water_level_cm
    FROM sensor_readings
    WHERE device_id = 'ESP32_BOARD_1'
    ORDER BY id DESC
    LIMIT 5
""").fetchall()

for row in rows:
    print(dict(row))

connection.close()