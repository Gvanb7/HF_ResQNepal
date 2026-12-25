
import pandas as pd
from database import get_connection

CSV_PATH = "CORRECTED_2023_2026_NEPAL_FLOOD_WEATHER_KAGGLE (1).csv"


def import_historical_data():
    df = pd.read_csv(CSV_PATH)

    # Import only Khokana observations
    df = df[df["location"].str.strip().str.lower() == "khokana"].copy()

    print(f"Khokana records found: {len(df)}")

    connection = get_connection()

    try:
        for _, row in df.iterrows():

            connection.execute("""
                INSERT OR REPLACE INTO daily_observations
                (observation_date, rainfall_mm, river_discharge_m3s)
                VALUES (?, ?, ?)
            """, (
                row["date"],
                row["precipitation_mm"],
                row["river_discharge_m3s"]
            ))

            connection.execute("""
                INSERT OR REPLACE INTO daily_weather
                (
                    observation_date,
                    temperature_mean_c,
                    relative_humidity_mean_pct,
                    soil_moisture_0_100cm_m3m3,
                    wind_speed_max_kmh
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                row["date"],
                row["temperature_mean_c"],
                row["relative_humidity_mean_pct"],
                row["soil_moisture_0_100cm_m3m3"],
                row["wind_speed_max_kmh"]
            ))

        connection.commit()

        print("Historical Khokana data imported successfully.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    import_historical_data()
