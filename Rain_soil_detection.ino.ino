#define BLYNK_TEMPLATE_ID "TMPL6RcM74Nfu"
#define BLYNK_TEMPLATE_NAME "Disaster management "
#define BLYNK_AUTH_TOKEN "zzTLNeICkINv8jPC48CiyC9xeicgUCE3"


#include <WiFi.h>
#include <BlynkSimpleEsp32.h>

char ssid[] = "Office_wifi";
char pass[] = "office123";

BlynkTimer timer;

// Sensor pins
#define SOIL_PIN 34
#define RAIN_PIN 35

// Soil wet threshold
#define SOIL_WET_THRESHOLD 2000

// Adjust after testing rain sensor readings
#define RAIN_WET_THRESHOLD 2500

// Previous states prevent repeated event notifications
bool previousRain = false;
bool previousSoil = false;

void readSensors() {

  // Read soil sensor
  int soilValue = analogRead(SOIL_PIN);

  // Read rain sensor
  int rainValue = analogRead(RAIN_PIN);

  // Determine sensor states
  bool soilWet = (soilValue < SOIL_WET_THRESHOLD);
  bool rainDetected = (rainValue < RAIN_WET_THRESHOLD);

  // Convert soil reading into percentage
  int soilPercent = map(soilValue, 4095, 0, 0, 100);
  soilPercent = constrain(soilPercent, 0, 100);

  // Send data to Blynk
  Blynk.virtualWrite(V1, rainDetected ? 1 : 0);
  Blynk.virtualWrite(V2, soilPercent);

  // Display readings in Serial Monitor
  Serial.println("----------------------");

  Serial.print("Rain Raw Value: ");
  Serial.println(rainValue);

  Serial.print("Rain Status: ");
  Serial.println(rainDetected ? "RAIN DETECTED" : "NO RAIN");

  Serial.print("Soil Raw Value: ");
  Serial.println(soilValue);

  Serial.print("Soil Moisture: ");
  Serial.print(soilPercent);
  Serial.println("%");

  Serial.print("Soil Status: ");
  Serial.println(soilWet ? "WET" : "DRY");

  // Rain event notification
  if (rainDetected && !previousRain) {
    Blynk.logEvent("rain_detected",
                   "Rain has been detected!");
  }

  // Soil event notification
  if (soilWet && !previousSoil) {
    Blynk.logEvent("soil_wet",
                   "Soil moisture is above wet threshold!");
  }

  // Update previous states
  previousRain = rainDetected;
  previousSoil = soilWet;
}

void setup() {

  Serial.begin(115200);

  analogReadResolution(12);

  pinMode(SOIL_PIN, INPUT);
  pinMode(RAIN_PIN, INPUT);

  Blynk.begin(BLYNK_AUTH_TOKEN, ssid, pass);

  timer.setInterval(2000L, readSensors);
}

void loop() {

  Blynk.run();
  timer.run();

}
