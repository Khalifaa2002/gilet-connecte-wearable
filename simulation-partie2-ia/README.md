# TRAIL-VEST – Partie 2 avec SVM embarqué

Variante de démonstration. Elle utilise le même montage ESP32, potentiomètre et DHT22 que la Partie 2. Le SVM linéaire entraîné lit une fenêtre glissante de cinq valeurs du pouls synthétique, échantillonnées toutes les deux secondes. Il utilise le plus grand écart positif entre deux lectures et la variation cumulée entre la première et la dernière lecture pour classer une hausse rapide. Le résultat est affiché dans le moniteur série et publié dans ai_pulse. Les règles d’alerte de l’ESP32 restent celles de la Partie 2, avec pouls > 140 bpm ou température ≥ 39 °C.

## Recréer la maquette

1. Créer une copie du projet Wokwi Partie 2 ou créer un nouveau projet pour ESP32 DevKit v1.
2. Copier sketch.ino et diagram.json dans les onglets correspondants. Ajouter un onglet modele_pouls.h et coller le contenu du fichier du même nom dans cet onglet.
3. Ajouter DHT sensor library for ESPx et PubSubClient via Library Manager si elles ne sont pas déjà présentes. Les noms figurent dans libraries.txt.
4. Dans HiveMQ Web, s’abonner avec QoS 0 à wearable/esprit/khalifa-demo-742/ia/telemetry. Le topic est distinct du projet publié.
5. Lancer la simulation et suivre les lectures dans le moniteur série puis dans HiveMQ.

## Résultats observés le 7 décembre 2026

| Essai Wokwi | Message reçu dans HiveMQ | Preuve |
|---|---|---|
| Pouls stable à 62 bpm | 32 °C, 50 % d’humidité, ai_pulse = sans_hausse_rapide, alarm = false, sensor_ok = true | [Capture](captures/pouls-stable-62-bpm.png) |
| Montée brusque à 111 bpm | 32 °C, 50 % d’humidité, ai_pulse = hausse_rapide, alarm = false, sensor_ok = true | [Capture](captures/hausse-rapide-111-bpm.png) |

## Procédure de démonstration

| Action | Résultat attendu |
|---|---|
| Démarrer avec le potentiomètre autour de 80 bpm et garder la température sous 39 °C | ai_pulse: initialisation pour les quatre premières mesures, puis sans_hausse_rapide à partir de la cinquième |
| Une fois le pouls stable, passer rapidement d’environ 80 à 105 bpm | ai_pulse: hausse_rapide et alarm: false si la température est sous 39 °C |
| Garder ensuite 105 bpm pendant au moins cinq lectures | ai_pulse revient à sans_hausse_rapide quand le saut sort de la fenêtre |
| Dépasser 140 bpm ou atteindre 39 °C | L’alarme classique s’active selon les seuils de la Partie 2 |

Les seuils, les caractéristiques d’entrée et les classes sont uniquement des conventions de démonstration. Une hausse rapide de pouls ne constitue pas un diagnostic d’arythmie. Le modèle ne prend pas la température en entrée et il est exécuté en virgule flottante.

## Entraînement et vérifications

- python -B train_modele.py reproduit les coefficients et l’évaluation. L’option --write régénère les coefficients dans modele_pouls.h.
- Entraînement sur 1 000 fenêtres synthétiques et évaluation sur 998 fenêtres distinctes générées de la même façon (998/998 correctement classées). Ce score caractérise uniquement les cas construits par le générateur.
- tests/test_modele.cpp a compilé sous MSVC et a réussi sur PC. Ce fichier et train_modele.py restent sur PC.
- La compilation locale du sketch ESP32 a été bloquée au lancement d’Xtensa par Windows (Illegal System DLL Relocation). L’exécution dans Wokwi et la réception MQTT ont été observées dans les deux cas ci-dessus.


## Démonstrateur IA

La [variante CNN INT8 native et SVM](wokwi-cnn-native/README.md) possède son propre montage Wokwi et publie ses résultats sur le topic CNN.
