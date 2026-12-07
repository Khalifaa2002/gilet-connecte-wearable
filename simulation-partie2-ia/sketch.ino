#include <DHTesp.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <math.h>
#include "modele_pouls.h"
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <freertos/queue.h>

// Partie 2 : surveillance simulee et telemetrie MQTT.
// Les entrees sont des simulateurs Wokwi, pas des capteurs medicaux.
constexpr int PIN_PULSE = 34;  // potentiometre : pouls simule, 40 a 180 bpm
constexpr int PIN_DHT = 15;    // DHT22 : temperature ambiante et humidite simulees
constexpr int PIN_BUZZER = 27;
constexpr int LED_NORMAL = 26;
constexpr int LED_PULSE = 25;  // jaune : pouls eleve
constexpr int LED_TEMP = 33;   // rouge : temperature elevee
constexpr float SEUIL_PULSE_BPM = 140.0f;
constexpr float SEUIL_TEMP_C = 39.0f;  // seuil de demonstration, a valider

const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_PASSWORD = "";
const char* MQTT_HOST = "broker.hivemq.com";
constexpr uint16_t MQTT_PORT = 1883;
const char* MQTT_TOPIC = "wearable/esprit/khalifa-demo-742/ia/telemetry";

DHTesp dht;
WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);
unsigned long lastSampleMs = 0;
unsigned long lastMqttAttemptMs = 0;
constexpr unsigned long SAMPLE_PERIOD_MS = 2000;
constexpr unsigned long MQTT_RETRY_MS = 5000;

// Une seule tâche possède WiFiClient et PubSubClient.
// Les alertes locales restent indépendantes de la connexion réseau.
PulseModel pulseModel;

struct Telemetry {
  int pulse;
  float temperature;
  float humidity;
  bool sensorOk;
  bool alarm;
  PulseClass aiPulse;
};
QueueHandle_t telemetryQueue = nullptr;

void publishTelemetry(int pulseBpm, float temperatureC, float humidityPct,
                      bool sensorOk, bool alarm, PulseClass aiPulse) {
  if (!mqtt.connected()) {
    Serial.println("MQTT non connecte : mesure non publiee.");
    return;
  }

  char tempText[16];
  char humidityText[16];
  if (sensorOk) {
    snprintf(tempText, sizeof(tempText), "%.2f", temperatureC);
    snprintf(humidityText, sizeof(humidityText), "%.2f", humidityPct);
  } else {
    strcpy(tempText, "null");
    strcpy(humidityText, "null");
  }

  char payload[200];
  snprintf(payload, sizeof(payload),
           "{\"pulse\":%d,\"temperature\":%s,\"humidity\":%s,\"alarm\":%s,\"sensor_ok\":%s,\"ai_pulse\":\"%s\"}",
           pulseBpm, tempText, humidityText,
           alarm ? "true" : "false", sensorOk ? "true" : "false",
           pulseClassName(aiPulse));

  if (mqtt.publish(MQTT_TOPIC, payload)) {
    Serial.print("MQTT publie sur ");
    Serial.print(MQTT_TOPIC);
    Serial.print(" : ");
    Serial.println(payload);
  } else {
    Serial.println("Echec de publication MQTT.");
  }
}

void networkTask(void*) {
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setBufferSize(256);
  mqtt.setSocketTimeout(2);

  unsigned long lastWifi = millis();
  bool wifiWasConnected = false;

  for (;;) {
    const unsigned long now = millis();

    if (WiFi.status() != WL_CONNECTED) {
      wifiWasConnected = false;

      if (now - lastWifi >= 15000) {
        lastWifi = now;
        Serial.printf("Statut Wi-Fi : %d\n", WiFi.status());
        Serial.println("Tentative de reconnexion Wi-Fi...");
        WiFi.reconnect();
      }
    } else {
      if (!wifiWasConnected) {
        wifiWasConnected = true;
        Serial.println("Wi-Fi connecte.");
        Serial.print("Adresse IP : ");
        Serial.println(WiFi.localIP());
      }

      if (!mqtt.connected() &&
          (lastMqttAttemptMs == 0 ||
           now - lastMqttAttemptMs >= MQTT_RETRY_MS)) {
        lastMqttAttemptMs = now;
        String clientId = "wokwi-gilet-" +
                          String((uint32_t)ESP.getEfuseMac(), HEX);

        if (mqtt.connect(clientId.c_str())) {
          Serial.println("MQTT connecte.");
        } else {
          Serial.printf("MQTT indisponible, code %d\n", mqtt.state());
        }
      }

      if (mqtt.connected()) {
        mqtt.loop();

        Telemetry sample;
        if (xQueueReceive(telemetryQueue, &sample, 0) == pdTRUE) {
          publishTelemetry(sample.pulse, sample.temperature,
                           sample.humidity, sample.sensorOk, sample.alarm,
                           sample.aiPulse);
        }
      }
    }

    vTaskDelay(pdMS_TO_TICKS(50));
  }
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  dht.setup(PIN_DHT, DHTesp::DHT22);

  pinMode(LED_NORMAL, OUTPUT);
  pinMode(LED_PULSE, OUTPUT);
  pinMode(LED_TEMP, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  Serial.println("Smart Vest - Partie 2 avec SVM embarque");

  // Demarrage initial du Wi-Fi ; la tache reseau gere ensuite la reconnexion.
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD, 6);
  WiFi.setAutoReconnect(true);
  Serial.println("Connexion au reseau Wokwi-GUEST...");

  telemetryQueue = xQueueCreate(1, sizeof(Telemetry));

  if (!telemetryQueue ||
      xTaskCreatePinnedToCore(networkTask, "mqtt", 6144, nullptr, 1,
                              nullptr, 0) != pdPASS) {
    Serial.println("Tache reseau indisponible; alertes locales maintenues.");
    if (telemetryQueue) {
      vQueueDelete(telemetryQueue);
      telemetryQueue = nullptr;
    }
  }
}

void loop() {
  const unsigned long now = millis();
  if (now - lastSampleMs < SAMPLE_PERIOD_MS) {
    delay(10);
    return;
  }
  lastSampleMs = now;

  const int rawPulse = analogRead(PIN_PULSE);
  const int pulseBpm = 40 + (int)lroundf((rawPulse / 4095.0f) * 140.0f);
  const PulseClass aiPulse = pulseModel.add(pulseBpm);
  const TempAndHumidity reading = dht.getTempAndHumidity();

  const bool sensorOk = isfinite(reading.temperature) &&
                        isfinite(reading.humidity);
  const bool pulseHigh = pulseBpm > SEUIL_PULSE_BPM;
  const bool temperatureHigh = sensorOk &&
                               reading.temperature >= SEUIL_TEMP_C;
  const bool alarm = pulseHigh || temperatureHigh;

  digitalWrite(LED_PULSE, pulseHigh ? HIGH : LOW);
  digitalWrite(LED_TEMP, temperatureHigh ? HIGH : LOW);
  digitalWrite(LED_NORMAL, (!alarm && sensorOk) ? HIGH : LOW);

  if (alarm) {
    tone(PIN_BUZZER, 2200);
  } else if (!sensorOk) {
    tone(PIN_BUZZER, 1100, 150);  // signal distinct de defaut capteur
  } else {
    noTone(PIN_BUZZER);
  }

  Serial.printf("Pouls simule : %d bpm | Temperature : ", pulseBpm);
  if (sensorOk) {
    Serial.printf("%.2f C | Humidite : %.2f %%\n",
                  reading.temperature, reading.humidity);
  } else {
    Serial.println("indisponible (verifier le DHT22)");
  }

  if (pulseHigh) {
    Serial.println("ALERTE : pouls superieur a 140 bpm");
  }
  if (temperatureHigh) {
    Serial.println("ALERTE : temperature anormale");
  }

  Serial.printf("IA pouls : %s\n", pulseClassName(aiPulse));

  if (telemetryQueue) {
    const Telemetry sample{pulseBpm, reading.temperature,
                           reading.humidity, sensorOk, alarm, aiPulse};
    xQueueOverwrite(telemetryQueue, &sample);  // garder la mesure la plus recente
  }
}
