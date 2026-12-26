#define BLYNK_TEMPLATE_ID "TMPL6RcM74Nfu"
#define BLYNK_TEMPLATE_NAME "Disaster management "
#define BLYNK_AUTH_TOKEN "zzTLNeICkINv8jPC48CiyC9xeicgUCE3"

#define BLYNK_PRINT Serial

#include <WiFi.h>
#include <BlynkSimpleEsp32.h>
#include <DHT.h>
#include <HTTPClient.h>
#include <WiFiClient.h>

// ==========================================
// FLOODGUARD AI FLASK BACKEND
// ==========================================

const char* serverUrl = "http://172.16.16.119:5000";

// ==========================================
// WIFI CREDENTIALS
// ==========================================

char ssid[] = "Office_wifi";
char pass[] = "office123";

// ==========================================
// FLOOD SENSOR CONFIGURATION
// ==========================================

// Ultrasonic sensor
#define TRIG_PIN 5
#define ECHO_PIN 18

// DHT22
#define DHT_PIN 4
#define DHT_TYPE DHT22

DHT dht(DHT_PIN, DHT_TYPE);

// Flood LEDs
#define GREEN_LED 25
#define YELLOW_LED 26
#define RED_LED 27

// Buzzer
#define BUZZER_PIN 14

// ==========================================
// LANDSLIDE SOIL MOISTURE CONFIGURATION
// ==========================================

// Capacitive soil moisture sensor
#define SOIL_PIN 34

// Separate soil monitoring LEDs
#define SOIL_GREEN_LED 32
#define SOIL_RED_LED 33

// Calibration values - adjust after testing
const int SOIL_DRY = 3000;
const int SOIL_WET = 1400;

// High moisture warning threshold
const int SOIL_WARNING_LIMIT = 70;

// Latest soil readings
int latestSoilMoisture = 0;
int latestSoilRaw = 0;

// ==========================================
// BLYNK TIMER
// ==========================================

BlynkTimer timer;

// ==========================================
// LATEST FLOOD SENSOR READINGS
// ==========================================

float latestTemperature = 0;
float latestHumidity = 0;
float latestWaterLevel = 0;

bool validDHTReading = false;
bool validWaterReading = false;

// ==========================================
// WATER LEVEL CONFIGURATION
// ==========================================

const float tankHeight = 15.0;

const float safeLimit = 5.0;
const float dangerLimit = 10.0;

const float minDistance = 2.0;
const float maxDistance = 40.0;

// ==========================================
// GET WATER LEVEL
// ==========================================

float getWaterLevel()
{
    float readings[3];
    int validCount = 0;

    for (int i = 0; i < 3; i++)
    {
        digitalWrite(TRIG_PIN, LOW);
        delayMicroseconds(2);

        digitalWrite(TRIG_PIN, HIGH);
        delayMicroseconds(10);
        digitalWrite(TRIG_PIN, LOW);

        long duration = pulseIn(ECHO_PIN, HIGH, 25000);

        if (duration > 0)
        {
            float distance = duration * 0.0343 / 2;

            if (distance <= maxDistance)
            {
                distance = max(distance, minDistance);

                readings[validCount] = distance;
                validCount++;
            }
        }

        delay(20);
    }

    if (validCount < 2)
    {
        return -1;
    }

    // Sort readings
    for (int i = 0; i < validCount - 1; i++)
    {
        for (int j = i + 1; j < validCount; j++)
        {
            if (readings[i] > readings[j])
            {
                float temp = readings[i];
                readings[i] = readings[j];
                readings[j] = temp;
            }
        }
    }

    // Calculate median distance
    float medianDistance = readings[validCount / 2];

    // Calculate water level
    float waterLevel = tankHeight - medianDistance;

    waterLevel = constrain(waterLevel, 0.0, tankHeight);

    return waterLevel;
}

// ==========================================
// CONTROL FLOOD LEDs AND BUZZER
// ==========================================

void controlLEDs(float waterLevel)
{
    if (waterLevel <= safeLimit)
    {
        digitalWrite(GREEN_LED, HIGH);
        digitalWrite(YELLOW_LED, LOW);
        digitalWrite(RED_LED, LOW);
        digitalWrite(BUZZER_PIN, LOW);

        Serial.println("STATUS: SAFE");
        Serial.println("BUZZER: OFF");
    }
    else if (waterLevel <= dangerLimit)
    {
        digitalWrite(GREEN_LED, LOW);
        digitalWrite(YELLOW_LED, HIGH);
        digitalWrite(RED_LED, LOW);
        digitalWrite(BUZZER_PIN, LOW);

        Serial.println("STATUS: MODERATE");
        Serial.println("BUZZER: OFF");
    }
    else
    {
        digitalWrite(GREEN_LED, LOW);
        digitalWrite(YELLOW_LED, LOW);
        digitalWrite(RED_LED, HIGH);
        digitalWrite(BUZZER_PIN, HIGH);

        Serial.println("STATUS: DANGER!");
        Serial.println("BUZZER: ON");
    }
}

// ==========================================
// READ WATER SENSOR
// ==========================================

void readWaterSensor()
{
    float waterLevel = getWaterLevel();

    if (waterLevel >= 0)
    {
        latestWaterLevel = waterLevel;
        validWaterReading = true;

        controlLEDs(waterLevel);

        Blynk.virtualWrite(V0, waterLevel);

        Serial.print("Water Level: ");
        Serial.print(waterLevel);
        Serial.println(" cm");
    }
    else
    {
        validWaterReading = false;

        Serial.println("Ultrasonic reading error!");
    }

    Serial.println("------------------------");
}

// ==========================================
// READ TEMPERATURE AND HUMIDITY
// ==========================================

void readDHTSensor()
{
    float temperature = dht.readTemperature();
    float humidity = dht.readHumidity();

    if (!isnan(temperature) && !isnan(humidity))
    {
        latestTemperature = temperature;
        latestHumidity = humidity;

        validDHTReading = true;

        Blynk.virtualWrite(V3, temperature);
        Blynk.virtualWrite(V4, humidity);

        Serial.print("Temperature: ");
        Serial.print(temperature);
        Serial.println(" C");

        Serial.print("Humidity: ");
        Serial.print(humidity);
        Serial.println(" %");
    }
    else
    {
        validDHTReading = false;

        Serial.println("DHT22 reading error!");
    }
}

// ==========================================
// READ CAPACITIVE SOIL MOISTURE SENSOR
// ==========================================

void readSoilSensor()
{
    int soilRaw = analogRead(SOIL_PIN);

    // Convert raw reading to percentage
    int moisture = map(soilRaw, SOIL_DRY, SOIL_WET, 0, 100);

    moisture = constrain(moisture, 0, 100);

    latestSoilRaw = soilRaw;
    latestSoilMoisture = moisture;

    // Control soil monitoring LEDs
    if (moisture >= SOIL_WARNING_LIMIT)
    {
        digitalWrite(SOIL_GREEN_LED, LOW);
        digitalWrite(SOIL_RED_LED, HIGH);

        Blynk.virtualWrite(V7, "HIGH MOISTURE WARNING");

        Serial.println("SOIL STATUS: HIGH MOISTURE WARNING");
    }
    else
    {
        digitalWrite(SOIL_GREEN_LED, HIGH);
        digitalWrite(SOIL_RED_LED, LOW);

        Blynk.virtualWrite(V7, "NORMAL MOISTURE");

        Serial.println("SOIL STATUS: NORMAL MOISTURE");
    }

    // Send soil data to Blynk
    Blynk.virtualWrite(V5, moisture);
    Blynk.virtualWrite(V6, soilRaw);

    Serial.print("Soil Raw Value: ");
    Serial.println(soilRaw);

    Serial.print("Soil Moisture: ");
    Serial.print(moisture);
    Serial.println(" %");

    Serial.println("------------------------");
}

// ==========================================
// SEND SENSOR DATA TO FLASK
// ORIGINAL FLOOD AI PAYLOAD PRESERVED
// ==========================================

void sendSensorDataToFlask()
{
    Serial.println();
    Serial.println("Flask timer triggered!");

    if (WiFi.status() != WL_CONNECTED)
    {
        Serial.println("WiFi disconnected!");
        return;
    }

    Serial.println("WiFi connected.");

    if (!validDHTReading || !validWaterReading)
    {
        Serial.println("Waiting for valid sensor readings.");

        Serial.print("DHT22 valid: ");
        Serial.println(validDHTReading ? "YES" : "NO");

        Serial.print("Ultrasonic valid: ");
        Serial.println(validWaterReading ? "YES" : "NO");

        return;
    }

    HTTPClient http;

    String url = String(serverUrl) + "/sensor-data";

    Serial.print("Connecting to: ");
    Serial.println(url);

    http.begin(url);
    http.addHeader("Content-Type", "application/json");
    http.setTimeout(5000);

    // Original JSON data
    String jsonData = "{";

    jsonData += "\"device_id\":\"ESP32_BOARD_1\",";
    jsonData += "\"temperature_c\":" + String(latestTemperature, 2) + ",";
    jsonData += "\"humidity_pct\":" + String(latestHumidity, 2) + ",";
    jsonData += "\"water_level_cm\":" + String(latestWaterLevel, 2);

    jsonData += "}";

    Serial.println("Sending data to FloodGuard AI...");
    Serial.println(jsonData);

    int responseCode = http.POST(jsonData);

    Serial.print("Flask HTTP response: ");
    Serial.println(responseCode);

    if (responseCode > 0)
    {
        String response = http.getString();

        Serial.println("Flask response:");
        Serial.println(response);
    }
    else
    {
        Serial.println("Failed to connect to Flask backend.");
        Serial.println(http.errorToString(responseCode));
    }

    http.end();
}

// ==========================================
// SETUP
// ==========================================

void setup()
{
    Serial.begin(115200);

    // Ultrasonic sensor
    pinMode(TRIG_PIN, OUTPUT);
    pinMode(ECHO_PIN, INPUT);

    // Existing flood LEDs
    pinMode(GREEN_LED, OUTPUT);
    pinMode(YELLOW_LED, OUTPUT);
    pinMode(RED_LED, OUTPUT);

    // Buzzer
    pinMode(BUZZER_PIN, OUTPUT);

    digitalWrite(BUZZER_PIN, LOW);

    // Initial flood SAFE state
    digitalWrite(GREEN_LED, HIGH);
    digitalWrite(YELLOW_LED, LOW);
    digitalWrite(RED_LED, LOW);

    // Capacitive soil moisture sensor
    pinMode(SOIL_PIN, INPUT);

    // Soil monitoring LEDs
    pinMode(SOIL_GREEN_LED, OUTPUT);
    pinMode(SOIL_RED_LED, OUTPUT);

    digitalWrite(SOIL_GREEN_LED, HIGH);
    digitalWrite(SOIL_RED_LED, LOW);

    // Start DHT22
    dht.begin();

    // Connect to Blynk and WiFi
    Blynk.begin(BLYNK_AUTH_TOKEN, ssid, pass);

    Serial.println();
    Serial.println("================================");
    Serial.println("FloodGuard AI - ESP32 BOARD 1");
    Serial.println("================================");

    Serial.println("ESP32 connected to Blynk!");
    Serial.print("ESP32 IP address: ");
    Serial.println(WiFi.localIP());

    // Read water level every 1 second
    timer.setInterval(1000L, readWaterSensor);

    // Read temperature and humidity every 2 seconds
    timer.setInterval(2000L, readDHTSensor);

    // Read soil moisture every 2 seconds
    timer.setInterval(2000L, readSoilSensor);

    // Send readings to Flask every 30 seconds
    timer.setInterval(30000L, sendSensorDataToFlask);

    Serial.println("All sensor timers initialized.");
}

// ==========================================
// MAIN LOOP
// ==========================================

void loop()
{
    Blynk.run();
    timer.run();
}