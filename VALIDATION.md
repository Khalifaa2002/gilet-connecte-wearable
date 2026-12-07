# Validation de TRAIL-VEST

Les preuves concernent la [Partie 1, alertes locales](simulation-partie1/README.md), la [Partie 2, télémétrie](simulation-partie2/README.md) et les calculs du [rapport final](rapport/Rapport_TRAIL_VEST.pdf). Les essais Wokwi ont été effectués par l’auteur sur des entrées synthétiques. Les temps de confirmation sont les délais du logiciel. Les captures fixes documentent les états observés.

## Projets Wokwi de référence

- [Partie 1 — Alertes locales et temporisations](https://wokwi.com/projects/480505323576424449)
- [Partie 2 — Acquisition locale et télémétrie MQTT](https://wokwi.com/projects/480500763758717953)

Les deux projets sont consultables sans compte. Les montages correspondent aux schémas locaux. Le sketch de la Partie 1 est identique. Celui de la Partie 2 présente des différences de commentaires et de mise en forme, dont les accolades de certains blocs à instruction unique. La comparaison du code et des montages a été effectuée en lecture seule.

## Essais Wokwi avec capture finale

| Partie | Scénario validé | Résultat documenté | Preuve |
|---|---|---|---|
| 1 | État normal | 33,3 °C, LED verte | [Capture](captures/partie1/etat-normal.png) |
| 1 | Chute simulée | Alerte après 30 s sans annulation, envoi BLE/SOS simulé dans le journal série | [Capture](captures/partie1/alerte-chute-confirmee.png) |
| 1 | Anomalie ECG simulée | Confirmation après 6 s, envoi BLE simulé dans le journal série | [Capture](captures/partie1/alerte-ecg.png) |
| 1 | Alerte thermique | 42 °C, confirmation après 120 s continues à 39 °C ou plus | [Capture](captures/partie1/alerte-thermique-confirmee.png) |
| 1 | Annulation | Retour à l’état normal, LED verte, message d’annulation | [Capture](captures/partie1/alerte-thermique-apres-annulation.png) |
| 2 | État normal | 86 bpm, 32 °C, LED verte, `alarm:false` | [Capture MQTT](captures/partie2/etat-normal-mqtt.png) |
| 2 | Pouls élevé seul | 180 bpm, 32 °C, LED jaune, buzzer, `alarm:true` | [Capture MQTT](captures/partie2/pouls-eleve-seul-mqtt.png) |
| 2 | Température élevée seule | 86 bpm, 40,70 °C, LED rouge, buzzer, `alarm:true` | [Capture MQTT](captures/partie2/temperature-elevee-seule-mqtt.png) |
| 2 | Reprise après restauration du SSID et redémarrage | 86 bpm, 44,30 °C, publication MQTT reprise, `alarm:true` | [Capture MQTT](captures/partie2/reprise-wifi-mqtt-apres-redemarrage.png) |

La télémétrie de ces quatre captures de Partie 2 contient `pulse`, `temperature`, `humidity`, `alarm` et `sensor_ok`. Dans les quatre scénarios, l’humidité est de 50 % et `sensor_ok:true`.

## Essais confirmés sans capture dédiée

| Partie | Scénario | Résultat et preuve |
|---|---|---|
| 1 | Interruption thermique en cours de temporisation | Une baisse sous 39 °C avant la confirmation réinitialise le délai. Résultat confirmé par l’auteur et couvert par le [test hôte C++](tests/test_partie1.cpp). |
| 2 | Démarrage sans Wi-Fi avec un SSID invalide | Avec 86 bpm et 44,30 °C simulés, le moniteur série indique l’alerte thermique. L’auteur confirme la LED rouge et le buzzer actifs et l’absence de réception MQTT. Le [journal de l’essai](captures/partie2/perte-wifi-et-reprise-apres-redemarrage.txt) détaille la procédure et la reprise après redémarrage. |

## Contrôles reproductibles sur PC

| Contrôle | Résultat vérifié |
|---|---|
| Compilation du [test C++](tests/test_partie1.cpp) avec MSVC x64 | Code de retour 0 |
| Exécution du test C++ | Code de retour 0 et résultat PASS |
| Exécution du [script Python](calculs/bilan_energetique.py) sur une copie temporaire | Code de retour 0, quatre scénarios régénérés |
| Comparaison au [CSV de référence](calculs/autonomie.csv) | Identité octet pour octet et même empreinte SHA-256 |

Le test C++ inclut le [sketch définitif de la Partie 1](simulation-partie1/sketch.ino). Les assertions couvrent l’initialisation thermique au démarrage, les confirmations à 30 s et 6 s, l’annulation, la confirmation thermique à 120 s et le redémarrage du délai après interruption.

```text
PASS : pente initiale, chute 30 s, ECG 6 s, annulation, thermique 120 s et interruption du delai.
```

Les [commandes de reproduction](README.md#reproduire-les-résultats-sur-pc) isolent les artefacts dans un dossier temporaire.

## Variante IA de la Partie 2

Le 7 décembre 2026, les essais Wokwi et HiveMQ ont vérifié le démarrage du SVM sur l’ESP32 simulé et la réception de `ai_pulse` sur le topic `wearable/esprit/khalifa-demo-742/ia/telemetry`.

| Scénario | Résultat observé | Preuve |
|---|---|---|
| Remplissage de la fenêtre | `initialisation` durant les quatre premières lectures, puis `sans_hausse_rapide` à la cinquième à 62 bpm | Journal série fourni pendant l’essai |
| Pouls stable | 62 bpm, `sans_hausse_rapide` | [Capture HiveMQ](simulation-partie2-ia/captures/pouls-stable-62-bpm.png) |
| Hausse brusque | 111 bpm, `hausse_rapide` | [Capture HiveMQ](simulation-partie2-ia/captures/hausse-rapide-111-bpm.png) |

Les captures affichent 32 °C, 50 % d’humidité, `sensor_ok:true` et `alarm:false`. Le retour à la classe stable après sortie du saut de la fenêtre a été vérifié dans le test C++ sur PC. La réception de cette transition dans HiveMQ reste à vérifier.

L’[entraînement reproductible](simulation-partie2-ia/train_modele.py) utilise 1 000 fenêtres synthétiques et classe correctement 998 fenêtres de test sur 998, générées par la même méthode. Le [test C++ du SVM](simulation-partie2-ia/tests/test_modele.cpp) a réussi. La compilation ESP32 locale a été bloquée par Xtensa sous Windows. L’essai Wokwi confirme le comportement sur données simulées. Les mesures et performances sur des données de sportifs restent à établir.

## Estimations énergétiques

| Scénario | Autonomie estimée |
|---|---:|
| S1 — Nominal | 268,94 h |
| S2 — Repli cellulaire | 205,25 h |
| S3 — BLE dégradé | 114,30 h |
| S4 — Repli dégradé | 87,23 h |

Capacité nominale minimale calculée de **82,54 mAh** pour la cible de 48 h en S4. Énergie nominale de **0,555 Wh** pour une cellule de 150 mAh à 3,7 V. Les valeurs sont issues du modèle analytique. Le PDF arrondit certaines valeurs dans ses tableaux.

## Limites de validation

| Élément | Statut |
|---|---|
| Compilation locale ESP32 | Bloquée au lancement de Xtensa sous Windows. Le test MSVC porte sur la logique de la Partie 1 sur PC. |
| Défaut DHT22 et `sensor_ok:false` | Comportement prévu dans le code, essai Wokwi restant à réaliser. |
| Reconnexion automatique Wi-Fi/MQTT après une coupure pendant l’exécution | Essai restant à réaliser. Le test documenté couvre la reprise après restauration du SSID et redémarrage. |
| Autonomie physique | Estimation analytique, mesure sur prototype à réaliser. |
| Mesures RF et DAS | Estimations de conception, caractérisation à réaliser. |
| Edge AI | Pipeline proposé. Entraînement, quantification effective, déploiement et mesure de la latence sur la cible restent à réaliser. |
| Monte Carlo historique | Résultats historiques non reproduits. Script, graine et données brutes d’origine indisponibles. |
| IP67 et lavabilité réelle | Essais sur prototype à réaliser. |
| Validation médicale | Aucune validation clinique réalisée. |

## Captures historiques

Les quatre images de [captures/historiques](captures/historiques) documentent la version initiale, dont l’essai combiné de dépassement du pouls et de la température. Elles sont conservées à titre d’archive. La matrice ci-dessus s’appuie sur les captures finales et le journal d’essai.


## Vérification de la variante CNN native

## CNN ECG et SVM sur ESP32

Le SVM linéaire, entraîné sur des données synthétiques, suit les cinq dernières mesures du pouls et détecte les hausses rapides. Le CNN ECG utilise quatre couches Conv1D (6 548 paramètres, 701 664 MAC). Il classe des fenêtres prétraitées de 1 024 points à 256 Hz (4 s, pas 512 points) en quatre catégories : normal, fibrillation auriculaire, ectopie, signal inexploitable.

Le CNN a été entraîné une fois avec arrêt anticipé, puis quantifié en INT8. Le portage C/C++ natif conserve les poids, les biais et les paramètres de quantification du modèle TFLite. Les quatre scores INT8 concordent exactement sur 3 026 fenêtres vérifiées (test et quatre scénarios de démonstration). La compilation ESP32 locale et le démarrage Wokwi Web ont réussi.

| Exactitude sur le test | FP32 | INT8 |
|---|---:|---:|
| ECG originaux | 51,55 % | 51,88 % |
| Dégradation contrôlée | 79,30 % | 78,03 % |
| Ensemble | 54,43 % | 54,60 % |

La classe « signal inexploitable » représente une dégradation contrôlée. Les ECG sources sont séparés entre ensembles et les portions de bruit NST sont disjointes. Sources PhysioNet sous licence ODC-By 1.0 : [MIT-BIH Arrhythmia](https://physionet.org/content/mitdb/1.0.0/), [AFDB](https://physionet.org/content/afdb/1.0.0/) et [NSTDB](https://physionet.org/content/nstdb/1.0.0/).

L’ESP32 exécute les deux modèles sur des entrées de démonstration. Le SVM de fatigue, le NLMS, le filtre de Kalman et le pipeline physiologique complet restent au stade de conception, ainsi que le portage vers nRF5340. Les estimations énergétiques et les latences Cortex-M33 restent des résultats de conception. La démonstration ne fournit aucune validation clinique.

Les [captures Wokwi et HiveMQ](simulation-partie2-ia/wokwi-cnn-native/README.md#captures-disponibles) documentent les scénarios FA et ectopie, le pouls rapide à 169 bpm, le retour du SVM à un état stable et la réception conjointe. Le démarrage et les quatre scénarios série ont été vérifiés par l’auteur. Le scénario normal est classé en FA.
