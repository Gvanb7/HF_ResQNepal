import os 
import requests
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file
BLYNK_AUTH_TOKEN = os.getenv("BLYNK_AUTH_TOKEN")
BLYNK_SERVER = os.getenv("BLYNK_SERVER", "https://blynk.cloud")

from database import (
    initialize_database,
    get_connection,
    update_board1_daily_summary
)

from flask import Flask, request, jsonify
import joblib
import pandas as pd
import math

from pathlib import Path
from datetime import date, timedelta

from feature_engineering import (
    generate_features,
    generate_simulated_features
)


# --------------------------------------------------
# 1. APPLICATION CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "flood_guard_model"

# --------------------------------------------------
# BLYNK CLOUD INTEGRATION
# --------------------------------------------------

def update_blynk_virtual_pin(pin, value):

    if not BLYNK_AUTH_TOKEN:
        app.logger.error("Blynk authentication token is missing.")
        return False

    url = f"{BLYNK_SERVER}/external/api/update"

    params = {
        "token": BLYNK_AUTH_TOKEN,
        pin: value
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=10
        )

        if response.status_code == 200:
            app.logger.info(
                f"Blynk updated successfully: {pin} = {value}"
            )
            return True

        app.logger.error(
            f"Blynk update failed: {response.status_code} "
            f"{response.text}"
        )

        return False

    except requests.RequestException:
        app.logger.exception("Could not connect to Blynk.")
        return False    
    # --------------------------------------------------
# RIVER DISCHARGE STATUS CLASSIFICATION
# --------------------------------------------------

def classify_discharge(predicted_discharge):

    if predicted_discharge >= 6.663:
        return "VERY HIGH DISCHARGE"

    elif predicted_discharge >= 4.94:
        return "HIGH DISCHARGE"

    else:
        return "NORMAL RANGE"

# --------------------------------------------------
# 2. LOAD TRAINED ML MODEL
# --------------------------------------------------

model = joblib.load(MODEL_DIR / "final_rf_khokana.pkl")
feature_list = joblib.load(MODEL_DIR / "feature_list.pkl")

print("FloodGuard AI ML model loaded successfully.")
print(f"Expected input features: {len(feature_list)}")



# --------------------------------------------------
# 3. INITIALIZE DATABASE
# --------------------------------------------------

initialize_database()


# --------------------------------------------------
# 4. HOME / HEALTH CHECK API
# --------------------------------------------------

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "project": "FloodGuard AI",
        "status": "Backend running",
        "model": "Random Forest Regressor",
        "location": "Khokana",
        "forecast": "Next-day river discharge"
    })


# --------------------------------------------------
# 5. MANUAL RAINFALL AND DISCHARGE ENTRY API
# --------------------------------------------------

@app.route("/observations", methods=["POST"])
def add_observation():

    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "Send a valid JSON object"
            }), 400

        required_fields = [
            "observation_date",
            "rainfall_mm",
            "river_discharge_m3s"
        ]

        missing_fields = [
            field for field in required_fields
            if field not in data
        ]

        if missing_fields:
            return jsonify({
                "error": "Missing required fields",
                "missing_fields": missing_fields
            }), 400

        observation_date = date.fromisoformat(
            data["observation_date"]
        ).isoformat()

        rainfall = float(data["rainfall_mm"])
        discharge = float(data["river_discharge_m3s"])

        if not math.isfinite(rainfall) or not math.isfinite(discharge):
            return jsonify({
                "error": "Values must be valid finite numbers"
            }), 400

        if rainfall < 0 or discharge < 0:
            return jsonify({
                "error": "Rainfall and discharge cannot be negative"
            }), 400

        connection = get_connection()

        try:
            connection.execute("""
                INSERT INTO daily_observations (
                    observation_date,
                    rainfall_mm,
                    river_discharge_m3s
                )
                VALUES (?, ?, ?)
                ON CONFLICT(observation_date)
                DO UPDATE SET
                    rainfall_mm = excluded.rainfall_mm,
                    river_discharge_m3s = excluded.river_discharge_m3s
            """, (
                observation_date,
                rainfall,
                discharge
            ))

            connection.commit()

        finally:
            connection.close()

        return jsonify({
            "message": "Daily observation saved successfully",
            "observation_date": observation_date,
            "rainfall_mm": rainfall,
            "river_discharge_m3s": discharge
        }), 201

    except (ValueError, TypeError) as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception("Observation storage failed")

        return jsonify({
            "error": "Failed to save observation"
        }), 500


# --------------------------------------------------
# 6. GET STORED DAILY OBSERVATIONS API
# --------------------------------------------------

@app.route("/observations", methods=["GET"])
def get_observations():

    try:
        connection = get_connection()

        try:
            rows = connection.execute("""
                SELECT
                    observation_date,
                    rainfall_mm,
                    river_discharge_m3s
                FROM daily_observations
                ORDER BY observation_date DESC
            """).fetchall()

        finally:
            connection.close()

        observations = [
            dict(row) for row in rows
        ]

        return jsonify({
            "count": len(observations),
            "observations": observations
        })

    except Exception:

        app.logger.exception("Failed to retrieve observations")

        return jsonify({
            "error": "Could not retrieve observations"
        }), 500


# --------------------------------------------------
# 7. ESP32 SENSOR DATA API
# --------------------------------------------------

@app.route("/sensor-data", methods=["POST"])
def receive_sensor_data():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "error": "Invalid or missing JSON data"
        }), 400

    device_id = data.get("device_id")

    if device_id not in ["ESP32_BOARD_1", "ESP32_BOARD_2"]:
        return jsonify({
            "error": "Invalid or missing device_id"
        }), 400

    if device_id == "ESP32_BOARD_1":
        required_fields = [
            "temperature_c",
            "humidity_pct",
            "water_level_cm"
        ]
    else:
        required_fields = [
            "soil_moisture",
            "rain_detected"
        ]

    missing_fields = [
        field for field in required_fields
        if field not in data or data[field] is None
    ]

    if missing_fields:
        return jsonify({
            "error": "Missing required fields",
            "missing_fields": missing_fields
        }), 400

    try:
        temperature = (
            float(data["temperature_c"])
            if "temperature_c" in data else None
        )

        humidity = (
            float(data["humidity_pct"])
            if "humidity_pct" in data else None
        )

        soil_moisture = (
            float(data["soil_moisture"])
            if "soil_moisture" in data else None
        )

        water_level = (
            float(data["water_level_cm"])
            if "water_level_cm" in data else None
        )

        rain_detected = (
            int(bool(data["rain_detected"]))
            if "rain_detected" in data else None
        )

        if temperature is not None and not -50 <= temperature <= 80:
            raise ValueError("Temperature is outside the valid range.")

        if humidity is not None and not 0 <= humidity <= 100:
            raise ValueError("Humidity must be between 0 and 100.")

        if soil_moisture is not None and not 0 <= soil_moisture <= 100:
            raise ValueError("Soil moisture must be between 0 and 100.")

        if water_level is not None and water_level < 0:
            raise ValueError("Water level cannot be negative.")

    except (TypeError, ValueError) as error:
        return jsonify({
            "error": str(error)
        }), 400

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO sensor_readings (
                device_id,
                temperature_c,
                humidity_pct,
                soil_moisture,
                water_level_cm,
                rain_detected
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            device_id,
            temperature,
            humidity,
            soil_moisture,
            water_level,
            rain_detected
        ))

        # Use the exact ID of the inserted reading.
        reading_id = cursor.lastrowid

        summary_date = None

        if device_id == "ESP32_BOARD_1":

            recorded_at = connection.execute("""
                SELECT recorded_at
                FROM sensor_readings
                WHERE id = ?
            """, (reading_id,)).fetchone()["recorded_at"]

            summary_date = connection.execute("""
                SELECT DATE(
                    DATETIME(?, '+5 hours', '+45 minutes')
                )
            """, (recorded_at,)).fetchone()[0]

            update_board1_daily_summary(
                connection,
                summary_date
            )

        connection.commit()

    except Exception:

        connection.rollback()

        app.logger.exception(
            "Sensor data storage or daily summary update failed"
        )

        return jsonify({
            "error": "Failed to save sensor data or update daily summary"
        }), 500

    finally:
        connection.close()

    response = {
        "message": "Sensor readings saved successfully",
        "device_id": device_id,
        "reading_id": reading_id
    }

    if summary_date is not None:
        response["daily_summary_updated"] = True
        response["observation_date"] = summary_date

    return jsonify(response), 201


# --------------------------------------------------
# 8. GET STORED SENSOR READINGS API
# --------------------------------------------------

@app.route("/sensor-data", methods=["GET"])
def get_sensor_data():

    try:
        connection = get_connection()

        try:
            rows = connection.execute("""
                SELECT
                    id,
                    recorded_at,
                    device_id,
                    temperature_c,
                    humidity_pct,
                    soil_moisture,
                    water_level_cm,
                    rain_detected
                FROM sensor_readings
                ORDER BY id DESC
                LIMIT 50
            """).fetchall()

        finally:
            connection.close()

        readings = [
            dict(row) for row in rows
        ]

        return jsonify({
            "count": len(readings),
            "sensor_readings": readings
        })

    except Exception:

        app.logger.exception(
            "Failed to retrieve sensor readings"
        )

        return jsonify({
            "error": "Could not retrieve sensor readings"
        }), 500


# --------------------------------------------------
# 8.1 SENSOR DAILY SUMMARY API
# --------------------------------------------------

@app.route("/sensor-summary", methods=["GET"])
def get_sensor_summary():

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT
                observation_date,
                temperature_mean_c,
                relative_humidity_mean_pct,
                reading_count,
                water_level_min_cm,
                water_level_max_cm,
                updated_at
            FROM sensor_daily_summaries
            ORDER BY observation_date DESC
            LIMIT 7
        """).fetchall()

        summaries = [dict(row) for row in rows]

        return jsonify({
            "status": "success",
            "count": len(summaries),
            "summaries": summaries
        }), 200

    except Exception:
        app.logger.exception("Failed to retrieve sensor summaries")

        return jsonify({
            "status": "error",
            "message": "Failed to retrieve sensor summaries"
        }), 500

    finally:
        connection.close()


# --------------------------------------------------
# 8.2 LATEST SENSOR READING API
# --------------------------------------------------

@app.route("/sensor-latest", methods=["GET"])
def get_latest_sensor_reading():

    connection = get_connection()

    try:
        row = connection.execute("""
            SELECT
                id,
                recorded_at,
                device_id,
                temperature_c,
                humidity_pct,
                water_level_cm
            FROM sensor_readings
            WHERE device_id = 'ESP32_BOARD_1'
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        if row is None:
            return jsonify({
                "status": "success",
                "message": "No sensor readings available yet",
                "reading": None
            }), 200

        return jsonify({
            "status": "success",
            "reading": dict(row)
        }), 200

    except Exception:
        app.logger.exception("Failed to retrieve latest sensor reading")

        return jsonify({
            "status": "error",
            "message": "Failed to retrieve latest sensor reading"
        }), 500

    
# --------------------------------------------------
# 8.3 DAILY SENSOR ANALYTICS API
# --------------------------------------------------

@app.route("/sensor-analytics", methods=["GET"])
def get_sensor_analytics():

    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT
                COUNT(*) AS total_days,
                SUM(reading_count) AS total_sensor_readings,
                ROUND(AVG(temperature_mean_c), 2)
                    AS average_temperature_c,
                ROUND(AVG(relative_humidity_mean_pct), 2)
                    AS average_humidity_pct,
                ROUND(MIN(water_level_min_cm), 2)
                    AS minimum_water_level_cm,
                ROUND(MAX(water_level_max_cm), 2)
                    AS maximum_water_level_cm
            FROM sensor_daily_summaries
        """).fetchone()

        latest = connection.execute("""
            SELECT
                observation_date,
                temperature_mean_c,
                relative_humidity_mean_pct,
                reading_count,
                water_level_min_cm,
                water_level_max_cm,
                updated_at
            FROM sensor_daily_summaries
            ORDER BY observation_date DESC
            LIMIT 1
        """).fetchone()
        # ------------------------------------------
        # UPDATE BLYNK SENSOR ANALYTICS
        # ------------------------------------------

        if rows["average_temperature_c"] is not None:
            update_blynk_virtual_pin(
                "V16", rows["average_temperature_c"]
            )

        if rows["average_humidity_pct"] is not None:
            update_blynk_virtual_pin(
                "V17", rows["average_humidity_pct"]
            )

        if rows["maximum_water_level_cm"] is not None:
            update_blynk_virtual_pin(
                "V18", rows["maximum_water_level_cm"]
            )

        if rows["minimum_water_level_cm"] is not None:
            update_blynk_virtual_pin(
                "V19", rows["minimum_water_level_cm"]
            )

        update_blynk_virtual_pin(
            "V20", rows["total_sensor_readings"] or 0
        )

        return jsonify({
            "status": "success",
            "analytics": {
                "total_days": rows["total_days"],
                "total_sensor_readings": rows["total_sensor_readings"] or 0,
                "average_temperature_c": rows["average_temperature_c"],
                "average_humidity_pct": rows["average_humidity_pct"],
                "minimum_water_level_cm": rows["minimum_water_level_cm"],
                "maximum_water_level_cm": rows["maximum_water_level_cm"],
                "latest_daily_summary": dict(latest) if latest else None
            }
        }), 200

    except Exception:

        app.logger.exception(
            "Failed to generate sensor analytics"
        )

        return jsonify({
            "status": "error",
            "message": "Could not generate sensor analytics"
        }), 500

    finally:
        connection.close()


# --------------------------------------------------
# 9. MANUAL ML PREDICTION API
# --------------------------------------------------

@app.route("/predict", methods=["POST"])
def predict():

    try:
        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            return jsonify({
                "error": "Send a valid JSON object"
            }), 400

        missing_features = [
            feature for feature in feature_list
            if feature not in data
        ]

        if missing_features:
            return jsonify({
                "error": "Missing required features",
                "missing_features": missing_features
            }), 400

        # Maintain exact training feature order.
        input_data = pd.DataFrame(
            [[data[feature] for feature in feature_list]],
            columns=feature_list
        )

        input_data = input_data.apply(
            pd.to_numeric,
            errors="raise"
        )

        if input_data.isna().any().any():
            return jsonify({
                "error": "Feature values cannot be null"
            }), 400

        if not all(
            math.isfinite(float(value))
            for value in input_data.to_numpy().flatten()
        ):
            return jsonify({
                "error": "Feature values must be finite numbers"
            }), 400

        prediction = float(
            model.predict(input_data)[0]
        )

        discharge_status = classify_discharge(prediction)

        return jsonify({
            "location": "Khokana",
            "predicted_next_day_discharge_m3s": round(
                prediction, 4
            ),
            "unit": "m3/s",
            "forecast_horizon": "1 day",
            "model": "Random Forest Regressor",
            "discharge_status": discharge_status
        })

    except (TypeError, ValueError) as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception("Prediction failed")

        return jsonify({
            "error": "Internal prediction error"
        }), 500


# --------------------------------------------------
# 10. AUTOMATIC ML PREDICTION API
# --------------------------------------------------

@app.route("/predict/latest", methods=["POST"])
def predict_latest():

    try:
        data = request.get_json(silent=True) or {}

        if not isinstance(data, dict):
            return jsonify({
                "error": "Send a valid JSON object"
            }), 400

        # Use requested date or latest available date.
        observation_date = data.get("observation_date")

        if observation_date:

            observation_date = date.fromisoformat(
                observation_date
            ).isoformat()

        else:

            connection = get_connection()

            try:
                row = connection.execute("""
                    SELECT MAX(observation_date) AS latest_date
                    FROM daily_observations
                """).fetchone()

            finally:
                connection.close()

            observation_date = row["latest_date"]

            if observation_date is None:
                return jsonify({
                    "error": "No daily observations found."
                }), 400

        # Generate 13 model features automatically.
        features = generate_features(observation_date)

        # Maintain exact training feature order.
        input_data = pd.DataFrame(
            [[features[feature] for feature in feature_list]],
            columns=feature_list
        )

        input_data = input_data.apply(
            pd.to_numeric,
            errors="raise"
        )

        if input_data.isna().any().any():
            return jsonify({
                "error": "Generated features contain missing values"
            }), 400

        if not all(
            math.isfinite(float(value))
            for value in input_data.to_numpy().flatten()
        ):
            return jsonify({
                "error": "Generated features must be finite numbers"
            }), 400

        # Predict next-day river discharge.
        prediction = float(
            model.predict(input_data)[0]
        )
        discharge_status = classify_discharge(prediction)

        target_date = (
            date.fromisoformat(observation_date)
            + timedelta(days=1)
        ).isoformat()

        # ------------------------------------------
        # SAVE HISTORICAL PREDICTION TO HISTORY
        # ------------------------------------------

        connection = get_connection()

        try:
            connection.execute("""
                INSERT INTO prediction_history (
                    input_observation_date,
                    forecast_date,
                    predicted_discharge_m3s,
                    data_source,
                    model_name
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                observation_date,
                target_date,
                prediction,
                "HISTORICAL",
                "Random Forest Regressor"
            ))

            connection.commit()

        finally:
            connection.close()

                    # ------------------------------------------
        # UPDATE BLYNK DASHBOARD
        # ------------------------------------------

        update_blynk_virtual_pin(
            "V14",
            round(prediction, 4)
        )

        update_blynk_virtual_pin(
            "V15",
            target_date
        )

        update_blynk_virtual_pin(
            "V21",
            discharge_status
        )

        return jsonify({
            "message": "Automatic prediction generated successfully",
            "location": "Khokana",
            "input_observation_date": observation_date,
            "forecast_date": target_date,
            "predicted_next_day_discharge_m3s": round(
                prediction, 4
            ),
            "unit": "m3/s",
            "forecast_horizon": "1 day",
            "model": "Random Forest Regressor",
            "features_used": features,
            "history_saved": True,  
            "discharge_status": discharge_status
        }), 200

    except (TypeError, ValueError) as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception(
            "Automatic prediction failed"
        )

        return jsonify({
            "error": "Internal automatic prediction error"
        }), 500


# --------------------------------------------------
# 11. SIMULATED / EXPERIMENTAL ML PREDICTION API
# --------------------------------------------------

@app.route("/predict/simulated", methods=["POST"])
def predict_simulated():

    try:
        data = request.get_json(silent=True) or {}

        if not isinstance(data, dict):
            return jsonify({
                "error": "Send a valid JSON object"
            }), 400

        observation_date = data.get("observation_date")

        if observation_date:

            observation_date = date.fromisoformat(
                observation_date
            ).isoformat()

        else:
            # Find the latest date available in all three
            # simulated datasets.
            connection = get_connection()

            try:
                row = connection.execute("""
                    SELECT MAX(r.observation_date) AS latest_date
                    FROM simulated_rainfall r
                    INNER JOIN simulated_discharge d
                        ON r.observation_date = d.observation_date
                    INNER JOIN simulated_weather w
                        ON r.observation_date = w.observation_date
                """).fetchone()

            finally:
                connection.close()

            observation_date = row["latest_date"]

            if observation_date is None:
                return jsonify({
                    "error": "No matching simulated data found."
                }), 400

        # Generate features exclusively from simulated datasets.
        features = generate_simulated_features(
            observation_date
        )

        # Check that all model features are available.
        missing_features = [
            feature for feature in feature_list
            if feature not in features
        ]

        if missing_features:
            return jsonify({
                "error": "Missing generated model features",
                "missing_features": missing_features
            }), 400

        # Maintain exact training feature order.
        input_data = pd.DataFrame(
            [[features[feature] for feature in feature_list]],
            columns=feature_list
        )

        input_data = input_data.apply(
            pd.to_numeric,
            errors="raise"
        )

        if input_data.isna().any().any():
            return jsonify({
                "error": "Generated features contain missing values"
            }), 400

        if not all(
            math.isfinite(float(value))
            for value in input_data.to_numpy().flatten()
        ):
            return jsonify({
                "error": "Generated features must be finite numbers"
            }), 400

        # Generate experimental next-day discharge prediction.
        prediction = float(
            model.predict(input_data)[0]
        )

        # Calculate forecast date.
        target_date = (
            date.fromisoformat(observation_date)
            + timedelta(days=1)
        ).isoformat()

        # ------------------------------------------
        # SAVE SIMULATED PREDICTION TO HISTORY
        # ------------------------------------------

        connection = get_connection()

        try:
            connection.execute("""
                INSERT INTO prediction_history (
                    input_observation_date,
                    forecast_date,
                    predicted_discharge_m3s,
                    data_source,
                    model_name
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                observation_date,
                target_date,
                prediction,
                "SIMULATED",
                "Random Forest Regressor"
            ))

            connection.commit()

        finally:
            connection.close()

        # ------------------------------------------
        # CLASSIFY DISCHARGE AND UPDATE BLYNK DASHBOARD
        # ------------------------------------------

        discharge_status = classify_discharge(prediction)

        update_blynk_virtual_pin(
            "V14",
            round(prediction, 4)
        )

        update_blynk_virtual_pin(
            "V15",
            target_date
        )

        update_blynk_virtual_pin(
            "V21",
            discharge_status
        )

        # ------------------------------------------
        # RETURN API RESPONSE
        # ------------------------------------------

        return jsonify({
            "message": "Experimental simulated prediction generated successfully",
            "status": discharge_status,
            "data_source": "SIMULATED",
            "location": "Khokana",
            "input_observation_date": observation_date,
            "forecast_date": target_date,
            "predicted_next_day_discharge_m3s": round(
                prediction, 4
            ),
            "unit": "m3/s",
            "forecast_horizon": "1 day",
            "model": "Random Forest Regressor",
            "features_used": features,
            "history_saved": True,
            "disclaimer": (
                "This is an experimental model output based on "
                "synthetic input data. It is not a validated "
                "real-world river discharge forecast or flood warning."
            )
        }), 200

    except (TypeError, ValueError) as error:

        return jsonify({
            "error": str(error)
        }), 400

    except Exception:

        app.logger.exception(
            "Simulated prediction failed"
        )

        return jsonify({
            "error": "Internal simulated prediction error"
        }), 500
    
# --------------------------------------------------
# 12. GET PREDICTION HISTORY API
# --------------------------------------------------

@app.route("/prediction-history", methods=["GET"])
def get_prediction_history():

    try:
        source = request.args.get("source")

        connection = get_connection()

        try:
            if source:
                source = source.strip().upper()

                if source not in ["SIMULATED", "HISTORICAL"]:
                    return jsonify({
                        "status": "error",
                        "message": "Invalid source. Use SIMULATED or HISTORICAL."
                    }), 400

                rows = connection.execute("""
                    SELECT
                        id,
                        input_observation_date,
                        forecast_date,
                        predicted_discharge_m3s,
                        data_source,
                        model_name,
                        created_at
                    FROM prediction_history
                    WHERE data_source = ?
                    ORDER BY id DESC
                """, (source,)).fetchall()

            else:
                rows = connection.execute("""
                    SELECT
                        id,
                        input_observation_date,
                        forecast_date,
                        predicted_discharge_m3s,
                        data_source,
                        model_name,
                        created_at
                    FROM prediction_history
                    ORDER BY id DESC
                """).fetchall()

        finally:
            connection.close()

        predictions = [
            dict(row) for row in rows
        ]

        return jsonify({
            "status": "success",
            "source_filter": source,
            "count": len(predictions),
            "predictions": predictions
        }), 200

    except Exception:

        app.logger.exception(
            "Failed to retrieve prediction history"
        )

        return jsonify({
            "status": "error",
            "message": "Could not retrieve prediction history"
        }), 500


# --------------------------------------------------
# 13. PREDICTION SUMMARY API
# --------------------------------------------------

@app.route("/prediction-summary", methods=["GET"])
def get_prediction_summary():

    connection = get_connection()

    try:
        # 1. Overall prediction statistics
        summary = connection.execute("""
            SELECT
                COUNT(*) AS total_predictions,

                SUM(
                    CASE WHEN data_source = 'HISTORICAL'
                    THEN 1 ELSE 0 END
                ) AS historical_predictions,

                SUM(
                    CASE WHEN data_source = 'SIMULATED'
                    THEN 1 ELSE 0 END
                ) AS simulated_predictions,

                AVG(predicted_discharge_m3s)
                    AS average_predicted_discharge_m3s

            FROM prediction_history
        """).fetchone()

        # 2. Most recently executed prediction
        latest_prediction = connection.execute("""
            SELECT
                input_observation_date,
                forecast_date,
                predicted_discharge_m3s,
                data_source,
                model_name,
                created_at
            FROM prediction_history
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

        # 3. Prediction with the latest forecast date
        latest_forecast = connection.execute("""
            SELECT
                input_observation_date,
                forecast_date,
                predicted_discharge_m3s,
                data_source,
                model_name,
                created_at
            FROM prediction_history
            ORDER BY forecast_date DESC, id DESC
            LIMIT 1
        """).fetchone()

        # 4. Latest observation date used by any prediction
        latest_observation = connection.execute("""
            SELECT
                MAX(input_observation_date)
                    AS latest_observation_date
            FROM prediction_history
        """).fetchone()

        return jsonify({
            "status": "success",

            "summary": {
                "total_predictions": summary["total_predictions"] or 0,

                "historical_predictions":
                    summary["historical_predictions"] or 0,

                "simulated_predictions":
                    summary["simulated_predictions"] or 0,

                "average_predicted_discharge_m3s": (
                    round(
                        summary["average_predicted_discharge_m3s"], 4
                    )
                    if summary["average_predicted_discharge_m3s"] is not None
                    else None
                ),

                "latest_prediction": (
                    dict(latest_prediction)
                    if latest_prediction else None
                ),

                "latest_forecast": (
                    dict(latest_forecast)
                    if latest_forecast else None
                ),

                "latest_observation_date": (
                    latest_observation["latest_observation_date"]
                    if latest_observation else None
                )
            }
        }), 200

    except Exception:

        app.logger.exception(
            "Failed to generate prediction summary"
        )

        return jsonify({
            "status": "error",
            "message": "Could not generate prediction summary"
        }), 500

    finally:
        connection.close()



# --------------------------------------------------
# 14. RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        use_reloader=False
    )
