#define BLYNK_TEMPLATE_ID "TMPL6RcM74Nfu"
#define BLYNK_TEMPLATE_NAME "Disaster management "
#define BLYNK_AUTH_TOKEN "zzTLNeICkINv8jPC48CiyC9xeicgUCE3"


#include <WiFi.h>
#include <BlynkSimpleEsp32.h>

#include <WiFi.h>
#include <BlynkSimpleEsp32.h>

char ssid[] = "Office_wifi";
char pass[] = "office123";

BlynkTimer timer;



#define FIRE_AO 32
#define BUZZER_PIN 4

// Temporary threshold; calibrate using your sensor readings
#define FIRE_THRESHOLD 3000

bool previousFire = false;

void readFire() {

  int fireValue = analogRead(FIRE_AO);

  // Lower analog value means fire detected
  bool fireDetected = (fireValue < FIRE_THRESHOLD);

  // Control buzzer
  digitalWrite(BUZZER_PIN, fireDetected ? HIGH : LOW);

  Serial.println("------------------------");

  Serial.print("Fire Analog: ");
  Serial.println(fireValue);

  Serial.print("Fire Status: ");
  Serial.println(fireDetected ? "FIRE DETECTED" : "NO FIRE");

  Serial.print("Buzzer: ");
  Serial.println(fireDetected ? "ON" : "OFF");

  if (Blynk.connected()) {

    // Update Blynk dashboard
    Blynk.virtualWrite(V13, fireDetected ? 1 : 0);

    // Send event only when fire is first detected
    if (fireDetected && !previousFire) {

      Blynk.logEvent(
        "fire_detected",
        "WARNING! Fire has been detected!"
      );

      Serial.println("Blynk Fire Alert Sent!");
    }
  }

  previousFire = fireDetected;
}

void setup() {

  Serial.begin(115200);

  analogReadResolution(12);

  pinMode(FIRE_AO, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  digitalWrite(BUZZER_PIN, LOW);

  Blynk.begin(BLYNK_AUTH_TOKEN, ssid, pass);

  timer.setInterval(1000L, readFire);
}

void loop() {

  Blynk.run();
  timer.run();
}