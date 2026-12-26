# 🌊 ResQNepal: A Disaster Management System

ResQNepal is an experimental Internet of Things (IoT) and Machine Learning-based flood monitoring and river discharge prediction prototype developed with a focus on the Bagmati River at Khokana, Lalitpur, Nepal.

The project integrates ESP32-based environmental monitoring, a Flask backend, historical hydrological and weather datasets, and a Random Forest machine learning model to estimate next-day river discharge.

It also uses Blynk Cloud to visualize sensor readings, environmental analytics, and experimental prediction results.

---

## 📌 1. Project Overview

ResQNepal aims to explore how IoT and Artificial Intelligence can support environmental hazards monitoring, river discharge forecasting, and future flood-risk assessment.

The system combines:

- **IoT Monitoring:** ESP32-based devices collect humidity, temperature, water-level readings,etc.
- **Backend Processing:** Flask receives and processes sensor data through REST APIs.
- **Database Management:** SQLite stores sensor readings, historical observations, and prediction records.
- **Machine Learning:** A Random Forest Regressor estimates next-day river discharge.
- **Dashboard Visualization:** Blynk Cloud displays live sensor information, analytics, and prediction results.

The project is currently an experimental prototype and is intended for educational, research, and demonstration purposes.

---

## 🎯 2. Project Objectives

- Monitor environmental conditions using ESP32-based IoT devices.
- Collect and store sensor readings for historical analysis.
- Monitor local water-level changes.
- Integrate historical rainfall, weather, and river discharge data.
- Develop a machine learning model for next-day river discharge prediction.
- Visualize sensor readings and prediction results through Blynk.
- Establish a foundation for future flood-risk monitoring and disaster preparedness.

---

## 🏗️ 3. System Architecture

```text
       ESP32 IoT DEVICES
              |
              v
     Environmental Sensors
     - Water Level
     - Temperature
     - Humidity
     - Soil Moisture
     - Rain Detection
              |
              v
        Flask REST API
              |
       +------+------+
       |             |
       v             v
    SQLite DB    Blynk Cloud
       |             |
       |          Dashboard
       |
       v
  Data Processing
       |
       v
 Feature Engineering
       |
       v
 Random Forest Model
       |
       v
 Next-Day River
 Discharge Prediction
       |
       v
 Prediction History
```

### Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | Flask |
| Machine Learning | Scikit-learn |
| ML Algorithm | Random Forest Regressor |
| Data Processing | Pandas, NumPy |
| Database | SQLite |
| IoT Controller | ESP32 |
| IoT Communication | Wi-Fi |
| Dashboard | Blynk IoT |
| Sensor Programming | Arduino IDE / C++ |
| API Communication | REST API / HTTP |
| Version Control | Git and GitHub |

---

## 📡 4. IoT Monitoring

ResQNepal uses ESP32-based IoT devices to collect environmental information.

### Monitored Parameters

| Parameter | Description |
|---|---|
| Water Level | Local water-level measurement using an ultrasonic sensor |
| Temperature | Environmental temperature |
| Humidity | Relative humidity |
| Soil Moisture | Soil moisture measurement at the sensor location |
| Rain Detection | Detection of rain or wet conditions |
| Smoke Detection | Existing disaster-monitoring feature |
| Ground Movement | Existing disaster-monitoring feature |
| Ground Vibration | Existing disaster-monitoring feature |

Sensor readings are transmitted through Wi-Fi to the Flask backend and Blynk Cloud.

The Flask backend stores incoming sensor readings in SQLite and generates daily sensor summaries and analytics.

**Note:** Sensor measurements require calibration and validation before they can be used as reliable hydrological inputs.

---

## ☁️ 5. Blynk Dashboard Integration

FloodGuard AI integrates with Blynk Cloud for real-time IoT visualization and backend-generated analytics.

Flask communicates with Blynk through its External HTTP API.

### Blynk Datastream Configuration

| Virtual Pin | Datastream | Description |
|---|---|---|
| V0–V13 | Existing IoT datastreams | Sensor and disaster-monitoring information |
| V14 | Predicted Discharge | ML-predicted river discharge (m³/s) |
| V15 | Forecast Date | Date of the next-day prediction |
| V16 | Average Temperature | Average recorded temperature (°C) |
| V17 | Average Humidity | Average recorded humidity (%) |
| V18 | Maximum Water Level | Maximum recorded water level (cm) |
| V19 | Minimum Water Level | Minimum recorded water level (cm) |
| V20 | Total Sensor Readings | Total number of stored sensor readings |
| V21 | Prediction Status | Historical or experimental prediction status |

### Blynk Configuration

Create a `.env` file inside the `backend` directory:

```env
BLYNK_AUTH_TOKEN=YOUR_BLYNK_AUTH_TOKEN
BLYNK_SERVER=https://blynk.cloud
```

Replace the placeholder with your actual Blynk device authentication token.

**Security:** Never upload `.env` files or authentication tokens to GitHub.

---

## 🤖 6. Machine Learning Model

ResQNepal uses a Random Forest Regressor to estimate next-day river discharge for initial model development.

### Model Configuration

| Property | Value |
|---|---|
| Algorithm | Random Forest Regressor |
| Location | Khokana, Bagmati River |
| Prediction Target | Next-day river discharge |
| Output Unit | Cubic metres per second (m³/s) |
| Number of Features | 13 |
| Number of Trees | 500 |
| Maximum Tree Depth | 10 |
| Minimum Samples per Leaf | 2 |
| Random State | 42 |

### Input Features

The model uses 13 engineered features:

1. Daily precipitation (mm)
2. Three-day accumulated rainfall (mm)
3. Seven-day accumulated rainfall (mm)
4. Soil moisture (0–100 cm)
5. Mean temperature (°C)
6. Mean relative humidity (%)
7. Maximum wind speed (km/h)
8. Previous day's river discharge
9. River discharge two days earlier
10. River discharge three days earlier
11. Three-day average river discharge
12. Month
13. Current river discharge

### Model Output

The model produces an estimated next-day river discharge value.

Example:

```json
{
    "location": "Khokana",
    "forecast_date": "2026-12-26",
    "predicted_next_day_discharge_m3s": 9.1986,
    "unit": "m3/s",
    "model": "Random Forest Regressor",
    "status": "Very High Discharge, High Discharge and Normal",
}
```

This example represents an experimental prediction generated using synthetic input data.

The model predicts river discharge, that could result in flood occurrence.

---

## 📊 7. Dataset

The project uses the following Kaggle dataset:

**Nepal Flood and Weather Dataset (2023–2026)**

[View Dataset on Kaggle](https://www.kaggle.com/datasets/tejal5kunjir/nepal-flood-and-weather-dataset-2023-2026)

### Dataset Information

| Property | Description |
|---|---|
| Total Records | 13,390 |
| Locations | 10 |
| Date Range | 2023–2026 |
| Selected Location | Khokana |
| Selected Records | 1,339 |
| Target Variable | River Discharge (m³/s) |

The dataset includes:

- Rainfall and precipitation
- Soil moisture
- Temperature
- Relative humidity
- Wind speed and direction
- River discharge
- Geographical and station information

Historical records for Khokana are imported into SQLite for model feature generation and analysis.

### Data Sources

| Data Category | Source |
|---|---|
| Historical weather | Kaggle dataset |
| Historical river discharge | Kaggle dataset |
| Live environmental readings | ESP32 IoT sensors |
| Experimental future inputs | Generated synthetic datasets |

---

## 🧪 8. Simulated Data

ResQNepal includes a simulated data pipeline for testing the machine learning prediction process when complete real-world environmental inputs are unavailable.

The backend contains:

- `generate_simulated_rainfall.py`
- `generate_simulated_weather.py`
- `generate_simulated_discharge.py`

These scripts generate synthetic rainfall, weather, and discharge records.

Simulated datasets are stored separately from historical observations and live sensor readings.

This separation allows the prediction pipeline to be tested without presenting synthetic values as actual environmental measurements.

**Important:** Predictions generated using synthetic inputs are experimental and must not be treated as validated real-world forecasts.

---

## 🗄️ 9. Database Management

ResQNepal uses SQLite for persistent data storage.

### Main Database Tables

| Table | Purpose |
|---|---|
| `sensor_readings` | Individual IoT sensor readings |
| `daily_observations` | Historical rainfall and river discharge |
| `daily_weather` | Historical weather information |
| `sensor_daily_summaries` | Daily aggregated sensor analytics |
| `simulated_rainfall` | Synthetic rainfall records |
| `simulated_weather` | Synthetic weather records |
| `simulated_discharge` | Synthetic discharge records |
| `prediction_history` | Historical and simulated prediction records |

Separate tables help distinguish historical observations, live sensor readings, simulated inputs, and model predictions.

---

## 🔌 10. Backend API Endpoints

The Flask backend provides REST APIs for sensor ingestion, analytics, and machine learning predictions.

### Sensor APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/observations` | Add an observation |
| GET | `/observations` | Retrieve observations |
| POST | `/sensor-data` | Receive IoT sensor data |
| GET | `/sensor-data` | Retrieve sensor readings |
| GET | `/sensor-summary` | Retrieve daily sensor summaries |
| GET | `/sensor-analytics` | Retrieve aggregated sensor analytics |
| GET | `/sensor-latest` | Retrieve the latest sensor readings |

### Machine Learning APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/predict` | Predict using manually supplied features |
| POST | `/predict/latest` | Predict using available historical inputs |
| POST | `/predict/simulated` | Predict using simulated inputs |
| GET | `/prediction-history` | Retrieve prediction history |
| GET | `/prediction-summary` | Retrieve prediction statistics |

### Example API Requests

**Generate an experimental prediction:**

```powershell
$body = @{} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "http://127.0.0.1:5000/predict/simulated" `
    -Method POST `
    -ContentType "application/json" `
    -Body $body
```

**Retrieve sensor analytics:**

```powershell
Invoke-RestMethod `
    -Uri "http://127.0.0.1:5000/sensor-analytics" `
    -Method GET
```

---

## ⚙️ 11. Installation and Setup

### Prerequisites

- Python 3.10 or later (use a version compatible with the installed dependencies).
- Git
- Arduino IDE
- ESP32 board support
- Blynk account and device
- Kaggle dataset

### Step 1: Clone the Repository

```bash
git clone https://github.com/Gvanb7/HF_ResQNepal.git
cd HF_ResQNepal
```

### Step 2: Create a Virtual Environment

```powershell
python -m venv backend/venv
```

Activate it:

```powershell
.\backend\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```powershell
cd backend
pip install -r requirements.txt
```

### Step 4: Configure Blynk

Create `backend/.env`:

```env
BLYNK_AUTH_TOKEN=YOUR_BLYNK_AUTH_TOKEN
BLYNK_SERVER=https://blynk.cloud
```

### Step 5: Prepare the Dataset

Download the Kaggle dataset and place the corrected CSV file inside the `backend` directory.

Expected filename:

```text
CORRECTED_2023_2026_NEPAL_FLOOD_WEATHER_KAGGLE.csv
```

### Step 6: Import Historical Data

```powershell
python import_historical_data.py
```

### Step 7: Run the Flask Backend

```powershell
python app.py
```

The Flask application initializes the database and loads the trained machine learning model.

The local development server is available at:

```text
http://127.0.0.1:5000
```

---

## 📁 12. Project Structure

```text
HF_ResQNepal/
│
├── backend/
│   ├── app.py
│   ├── database.py
│   ├── feature_engineering.py
│   ├── import_historical_data.py
│   ├── generate_simulated_rainfall.py
│   ├── generate_simulated_discharge.py
│   ├── generate_simulated_weather.py
│   ├── requirements.txt
│   ├── .env
│   └── floodguard.db
│
├── flood_guard_model/
│   ├── final_rf_khokana.pkl
│   ├── feature_list.pkl
│   └── metadata.json
│
├── iot_device/
│   └── sensor/
│       ├── smoke_detection.ino
│       └── Rain_soil_detection.ino
│
├── docs/
│
├── .gitignore
└── README.md
```

---

## 🚀 13. Future Improvements

Planned improvements include:

- Integration of reliable real-time rainfall and hydrological data from the Department of Hydrology and Meteorology (DHM), Nepal.
- Improved IoT sensor calibration and validation.
- Integration of additional environmental monitoring devices.
- Development of a dedicated FloodGuard AI web dashboard.
- Real-time historical and predicted discharge visualization.
- Improved model evaluation using independent temporal test datasets.
- Better prediction performance during high-discharge conditions.
- Development of scientifically validated flood-risk indicators.
- Automated notifications and alerts based on validated conditions.
- Deployment to a reliable cloud hosting environment.

---

## ⚠️ 14. Limitations and Disclaimer

ResQNepal is an experimental prototype developed for educational, research, and demonstration purposes.

Current limitations include:

- The model predicts river discharge, not flood probability.
- Higher predicted discharge does not automatically indicate flooding.
- Reliable predictions require complete, accurate, and temporally consistent input features.
- Some experimental predictions use synthetic rainfall, weather, and discharge inputs.
- ESP32 ultrasonic readings represent local water level and are not equivalent to official river gauge measurements.
- Soil moisture measurements require calibration before being treated as equivalent to historical volumetric soil moisture.
- Sensor readings may contain errors and require validation.
- No official flood-danger thresholds or validated flood classifications have been established for this prototype.

The system is not a certified flood-warning service and must not replace official hydrological monitoring, government warnings, or emergency response guidance.

---

## 👥 15. Project Information

| Property | Details |
|---|---|
| Project Name | FloodGuard AI |
| Project Domain | Artificial Intelligence and Internet of Things |
| Application | Flood Monitoring and River Discharge Prediction |
| Study Location | Khokana, Bagmati River, Lalitpur, Nepal |
| Repository | [HF_ResQNepal](https://github.com/Gvanb7/HF_ResQNepal) |

---

### 🌊 ResQNepal
**Towards Smarter Flood Monitoring and Disaster Preparedness.**
