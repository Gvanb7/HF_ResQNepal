from datetime import datetime, timedelta

from database import get_connection


def get_historical_observations(observation_date):
    """
    Retrieve 7 consecutive days of rainfall and discharge
    observations, ending on the requested date.
    """

    end_date = datetime.strptime(observation_date, "%Y-%m-%d").date()
    start_date = end_date - timedelta(days=6)

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT
                observation_date,
                rainfall_mm,
                river_discharge_m3s
            FROM daily_observations
            WHERE observation_date BETWEEN ? AND ?
            ORDER BY observation_date ASC
        """, (start_date.isoformat(), end_date.isoformat())).fetchall()

    finally:
        connection.close()

    if len(rows) != 7:
        raise ValueError(
            "Seven consecutive days of observations are required. "
            f"Found {len(rows)} records."
        )

    return rows

def get_daily_weather(observation_date):
    """
    Retrieve daily weather features for the requested date.
    """

    connection = get_connection()

    try:
        row = connection.execute("""
            SELECT
                temperature_mean_c,
                relative_humidity_mean_pct,
                soil_moisture_0_100cm_m3m3,
                wind_speed_max_kmh
            FROM daily_weather
            WHERE observation_date = ?
        """, (observation_date,)).fetchone()

    finally:
        connection.close()

    if row is None:
        raise ValueError(
            f"No daily weather data found for {observation_date}."
        )

    if any(value is None for value in row):
        raise ValueError(
            f"Incomplete daily weather data for {observation_date}."
        )

    return row

def generate_features(observation_date):
    """
    Generate the 13 features required by the trained
    Khokana Random Forest model.
    """

    observations = get_historical_observations(observation_date)
    weather = get_daily_weather(observation_date)

    # Convert database rows into lists
    rainfall = [row["rainfall_mm"] for row in observations]
    discharge = [row["river_discharge_m3s"] for row in observations]

    # Current day's rainfall
    precipitation_mm = rainfall[-1]

    # Rolling rainfall totals
    rainfall_3d_sum = sum(rainfall[-3:])
    rainfall_7d_sum = sum(rainfall)

    # Discharge lag features
    discharge_lag_1d = discharge[-2]
    discharge_lag_2d = discharge[-3]
    discharge_lag_3d = discharge[-4]

    # Current and recent discharge
    discharge_3d_mean = sum(discharge[-3:]) / 3
    discharge_current = discharge[-1]

    # Calendar month
    month = datetime.strptime(observation_date, "%Y-%m-%d").month

    # Prepare features in the exact model training order
    features = {
        "precipitation_mm": precipitation_mm,
        "rainfall_3d_sum": rainfall_3d_sum,
        "rainfall_7d_sum": rainfall_7d_sum,
        "soil_moisture_0_100cm_m3m3": weather["soil_moisture_0_100cm_m3m3"],
        "temperature_mean_c": weather["temperature_mean_c"],
        "relative_humidity_mean_pct": weather["relative_humidity_mean_pct"],
        "wind_speed_max_kmh": weather["wind_speed_max_kmh"],
        "discharge_lag_1d": discharge_lag_1d,
        "discharge_lag_2d": discharge_lag_2d,
        "discharge_lag_3d": discharge_lag_3d,
        "discharge_3d_mean": discharge_3d_mean,
        "month": month,
        "discharge_current": discharge_current
    }

    return features