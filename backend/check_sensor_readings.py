from database import get_connection

connection = get_connection()

query = """
SELECT
    COUNT(*) AS total,
    SUM(CASE WHEN water_level_cm = 0 THEN 1 ELSE 0 END) AS zero_readings,
    SUM(CASE WHEN water_level_cm IS NULL THEN 1 ELSE 0 END) AS null_readings,
    MIN(water_level_cm) AS minimum,
    MAX(water_level_cm) AS maximum
FROM sensor_readings
WHERE device_id = 'ESP32_BOARD_1'
"""

result = connection.execute(query).fetchone()

print(dict(result))

connection.close()