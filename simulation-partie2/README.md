# Partie 2 — Alertes locales et télémétrie MQTT dans Wokwi

[Ouvrir la simulation Partie 2 dans Wokwi](https://wokwi.com/projects/480500763758717953)

Cette maquette ESP32 utilise un potentiomètre pour simuler un pouls de 40 à 180 bpm et un DHT22 pour simuler la température ambiante et l’humidité. Recréer le projet avec le [sketch](sketch.ino), le [diagramme](diagram.json) et les [bibliothèques](libraries.txt), selon le [guide de lancement](../README.md). Ajouter **DHT sensor library for ESPx** et **PubSubClient**.

## Câblage

| Composant | GPIO | Rôle |
|---|---:|---|
| Potentiomètre | 34 | Pouls simulé |
| DHT22 | 15 | Température et humidité simulées |
| LED verte | 26 | Acquisition valide sans alarme |
| LED jaune | 25 | Pouls supérieur à 140 bpm |
| LED rouge | 33 | Température supérieure ou égale à 39 °C |
| Buzzer | 27 | Alarme locale |

Le potentiomètre et le DHT22 sont alimentés en 3,3 V. Les trois LEDs ont chacune une résistance de 220 Ω.

## Acquisition et réseau

La boucle d’acquisition lit les entrées toutes les 2 s et pilote les LEDs et le buzzer à partir de cette lecture. Le buzzer émet à 2 200 Hz si le pouls dépasse 140 bpm ou si la température atteint 39 °C. L’alarme thermique de cette maquette s’active à la première lecture au seuil. La temporisation de 120 s appartient à la Partie 1.

FreeRTOS exécute les opérations réseau dans la tâche `networkTask()`. La boucle d’acquisition dépose la télémétrie dans une file de longueur 1 avec `xQueueOverwrite()`. Si plusieurs mesures sont produites avant lecture par la tâche réseau, seule la plus récente reste en attente. Le code tente de rétablir le Wi-Fi au plus une fois toutes les 15 s. Lorsque le Wi-Fi est connecté, les tentatives MQTT sont espacées d’au moins 5 s après la première.

| Paramètre | Valeur |
|---|---|
| Wi-Fi | `Wokwi-GUEST`, canal 6, sans mot de passe |
| Broker | `broker.hivemq.com`, port TCP 1883 |
| Topic | `wearable/esprit/khalifa-demo-742/telemetry` |
| Publication | MQTT QoS 0 |

## Recevoir les données

1. Dans un client MQTT compatible TCP, sélectionner `broker.hivemq.com`, le port `1883` et une connexion sans TLS. Dans le [client Web HiveMQ](https://www.hivemq.com/demos/websocket-client/), utiliser le même hôte avec le port `8884` et **SSL** activé. [Ports du broker public HiveMQ](https://www.mqtt-dashboard.com/)
2. Se connecter puis s’abonner, avec QoS 0, au topic `wearable/esprit/khalifa-demo-742/telemetry`.
3. Démarrer Wokwi et comparer le JSON du moniteur série avec le message reçu par le client MQTT.

Exemple conforme à la capture de l’état normal.

```json
{
  "pulse": 86,
  "temperature": 32.00,
  "humidity": 50.00,
  "alarm": false,
  "sensor_ok": true
}
```

`pulse` est en bpm, `temperature` en °C et `humidity` en %. `alarm` signale que l’un des seuils d’alerte est atteint. `sensor_ok:true` signifie que le DHT22 simulé a fourni une température et une humidité numériques finies. D’après le code, une lecture invalide produit `sensor_ok:false`, des valeurs `null` pour la température et l’humidité et une LED verte éteinte. Un bip bref à 1 100 Hz signale ce cas en l’absence d’une alarme de pouls. Cet essai reste à réaliser dans Wokwi.

Le broker est public. La liaison du sketch sur TCP 1883 est sans chiffrement. Seules des données synthétiques sont transmises.

## Essais validés

| Scénario | Pouls | Température | Résultat | Preuve |
|---|---:|---:|---|---|
| État normal | 86 bpm | 32 °C | LED verte, `alarm:false` | [Capture MQTT](../captures/partie2/etat-normal-mqtt.png) |
| Pouls élevé seul | 180 bpm | 32 °C | LED jaune, buzzer, `alarm:true` | [Capture MQTT](../captures/partie2/pouls-eleve-seul-mqtt.png) |
| Température élevée seule | 86 bpm | 40,70 °C | LED rouge, buzzer, `alarm:true` | [Capture MQTT](../captures/partie2/temperature-elevee-seule-mqtt.png) |
| Hors Wi-Fi | 86 bpm | 44,30 °C | Alerte locale maintenue, aucune publication reçue | [Journal de l’essai](../captures/partie2/perte-wifi-et-reprise-apres-redemarrage.txt) |
| Reprise après redémarrage | 86 bpm | 44,30 °C | Publications MQTT reprises, `alarm:true` | [Capture MQTT](../captures/partie2/reprise-wifi-mqtt-apres-redemarrage.png) |

Les quatre captures MQTT montrent une humidité de 50 % et `sensor_ok:true`. Pour l’essai hors réseau, l’auteur a démarré la simulation avec un SSID invalide, puis a restauré `Wokwi-GUEST` et redémarré. La reprise a été observée après ce redémarrage. Le test de reconnexion automatique pendant une même exécution reste à faire. Voir la [matrice de validation](../VALIDATION.md).


## Démonstrateur IA

La [variante CNN INT8 native et SVM](../simulation-partie2-ia/wokwi-cnn-native/README.md) possède son propre montage Wokwi et publie ses résultats sur le topic CNN.
