import random
from datetime import date, timedelta

from database import get_connection


def generate_simulated_rainfall(start_date, end_date):
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if start > end:
        raise ValueError("Start date cannot be after end date.")

    connection = get_connection()

    try:
        current_date = start
        generated_count = 0

        while current_date <= end:
            # Simulated daily rainfall in millimetres
            rainfall = round(random.uniform(0, 40), 2)

            connection.execute("""
                INSERT INTO simulated_rainfall (
                    observation_date,
                    rainfall_mm,
                    data_source
                )
                VALUES (?, ?, 'SIMULATED')
                ON CONFLICT(observation_date) DO UPDATE SET
                    rainfall_mm = excluded.rainfall_mm,
                    data_source = 'SIMULATED',
                    created_at = CURRENT_TIMESTAMP
            """, (current_date.isoformat(), rainfall))

            generated_count += 1
            current_date += timedelta(days=1)

        connection.commit()
        print(f"Generated {generated_count} simulated rainfall records.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    generate_simulated_rainfall("2026-09-01", "2026-12-25")