import random
from datetime import date, timedelta

from database import get_connection


def generate_simulated_discharge(start_date, end_date):

    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if start > end:
        raise ValueError("Start date cannot be after end date.")

    connection = get_connection()

    try:
        current_date = start
        previous_discharge = 4.09
        generated_count = 0

        while current_date <= end:

            # Generate a gradual variation around previous discharge.
            change = random.uniform(-0.8, 1.2)

            discharge = max(
                0.5,
                min(15.0, previous_discharge + change)
            )

            discharge = round(discharge, 2)

            connection.execute("""
                INSERT INTO simulated_discharge (
                    observation_date,
                    river_discharge_m3s,
                    data_source
                )
                VALUES (?, ?, 'SIMULATED')
                ON CONFLICT(observation_date) DO UPDATE SET
                    river_discharge_m3s = excluded.river_discharge_m3s,
                    data_source = 'SIMULATED',
                    created_at = CURRENT_TIMESTAMP
            """, (
                current_date.isoformat(),
                discharge
            ))

            previous_discharge = discharge
            current_date += timedelta(days=1)
            generated_count += 1

        connection.commit()

        print(
            f"Generated {generated_count} simulated discharge records."
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    generate_simulated_discharge(
        "2026-09-01",
        "2026-12-25"
    )