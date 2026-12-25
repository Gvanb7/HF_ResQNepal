
from flask import Flask, request, jsonify
import joblib
import pandas as pd
from pathlib import Path
from datetime import date

from database import initialize_database, get_connection


# --------------------------------------------------
# 1. APPLICATION CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "flood_guard_model"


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
        data = request.get_json()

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

        # Validate date
        observation_date = date.fromisoformat(
            data["observation_date"]
        ).isoformat()

        # Validate numerical values
        rainfall = float(data["rainfall_mm"])
        discharge = float(data["river_discharge_m3s"])

        if not pd.notna(rainfall) or not pd.notna(discharge):
            return jsonify({
                "error": "Values must be valid numbers"
            }), 400

        if rainfall < 0 or discharge < 0:
            return jsonify({
                "error": "Rainfall and discharge cannot be negative"
            }), 400

        connection = get_connection()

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

        rows = connection.execute("""
            SELECT
                observation_date,
                rainfall_mm,
                river_discharge_m3s
            FROM daily_observations
            ORDER BY observation_date DESC
        """).fetchall()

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
# 7. ML PREDICTION API
# --------------------------------------------------

@app.route("/predict", methods=["POST"])
def predict():

    try:
        data = request.get_json()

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

        # Maintain the exact training feature order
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

        prediction = float(
            model.predict(input_data)[0]
        )

        return jsonify({
            "location": "Khokana",
            "predicted_next_day_discharge_m3s": round(
                prediction, 4
            ),
            "unit": "m3/s",
            "forecast_horizon": "1 day",
            "model": "Random Forest Regressor"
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
# 8. RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        use_reloader=False
    )
