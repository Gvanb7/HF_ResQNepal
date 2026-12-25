#define BLYNK_TEMPLATE_ID "TMPL6RcM74Nfu"
#define BLYNK_TEMPLATE_NAME "Disaster management "
#define BLYNK_AUTH_TOKEN "zzTLNeICkINv8jPC48CiyC9xeicgUCE3"

#include <WiFi.h>
#include <BlynkSimpleEsp32.h>

char ssid[] = "Office_wifi";
char pass[] = "office123";

#define SMOKE_PIN 34

BlynkTimer timer;

void sendSmokeData()
{
  int smokeValue = analogRead(SMOKE_PIN);

  Serial.print("Smoke Sensor Value: ");
  Serial.println(smokeValue);

  // Send smoke reading to Blynk V5
  Blynk.virtualWrite(V5, smokeValue);
}

void setup()
{
  Serial.begin(115200);

  pinMode(SMOKE_PIN, INPUT);

  analogReadResolution(12);

  Blynk.begin(BLYNK_AUTH_TOKEN, ssid, pass);

  timer.setInterval(1000L, sendSmokeData);
}

void loop()
{
  Blynk.run();
  timer.run();
}
