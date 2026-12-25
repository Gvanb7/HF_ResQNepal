import random
from datetime import date, timedelta
from database import get_connection


def generate_simulated_weather(start_date, end_date):
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if start > end:
        raise ValueError("Start date cannot be after end date.")

    random.seed(42)

    connection = get_connection()

    try:
        current_date = start
        generated_count = 0

        while current_date <= end:
            temperature = round(random.uniform(8.3, 25.8), 1)
            humidity = round(random.uniform(22.0, 97.0), 1)
            soil_moisture = round(random.uniform(0.195, 0.429), 3)
            wind_speed = round(random.uniform(2.7, 18.8), 1)

            connection.execute("""
                INSERT INTO simulated_weather (
                    observation_date,
                    temperature_mean_c,
                    relative_humidity_mean_pct,
                    soil_moisture_0_100cm_m3m3,
                    wind_speed_max_kmh,
                    data_source
                )
                VALUES (?, ?, ?, ?, ?, 'SIMULATED')
                ON CONFLICT(observation_date) DO UPDATE SET
                    temperature_mean_c = excluded.temperature_mean_c,
                    relative_humidity_mean_pct = excluded.relative_humidity_mean_pct,
                    soil_moisture_0_100cm_m3m3 =
                        excluded.soil_moisture_0_100cm_m3m3,
                    wind_speed_max_kmh = excluded.wind_speed_max_kmh,
                    data_source = 'SIMULATED',
                    created_at = CURRENT_TIMESTAMP
            """, (
                current_date.isoformat(),
                temperature,
                humidity,
                soil_moisture,
                wind_speed
            ))

            generated_count += 1
            current_date += timedelta(days=1)

        connection.commit()
        print(f"Generated {generated_count} simulated weather records.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    generate_simulated_weather("2026-09-01", "2026-12-25")