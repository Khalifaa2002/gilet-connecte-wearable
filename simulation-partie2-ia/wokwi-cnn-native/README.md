# TRAIL-VEST CNN INT8 Native

Variante recommandée pour Wokwi Web. Le CNN est exécuté en C/C++ sans bibliothèque TensorFlow Lite embarquée.

## Démonstration Wokwi et HiveMQ

1. Ouvrir [TRAIL-VEST CNN INT8 Native](https://wokwi.com/projects/482768998573986817) et démarrer la simulation.
2. Saisir `0` (normal), `1` (fibrillation auriculaire), `2` (ectopie) ou `3` (signal inexploitable) dans le moniteur série. Le cas normal a été classé à tort en fibrillation auriculaire. Les cas 1, 2 et 3 ont été correctement classés lors des essais rapportés par l’auteur.
3. Dans [HiveMQ Web](https://www.hivemq.com/demos/websocket-client/), s’abonner à `wearable/esprit/khalifa-demo-742/cnn/telemetry`. Comparer `ecg_case`, `cnn_ecg` et `ai_pulse`. Tourner rapidement le potentiomètre pour observer `hausse_rapide`, puis stabiliser le pouls. Le seuil classique au-delà de 140 bpm commande l’alarme séparément.

Pour reproduire le montage dans une copie Wokwi ESP32, placer le sketch et tous les en-têtes de cette variante au même niveau dans l’éditeur, puis ajouter `diagram.json` et `libraries.txt`. Les quatre entrées ECG prétraitées sont embarquées dans `cnn_ecg_data.h`. Les messages MQTT contiennent les résultats et les valeurs simulées du montage.

## Captures disponibles

- [Fibrillation auriculaire](captures/test-1-fibrillation-auriculaire.png)
- [Ectopie](captures/cnn-ectopie.png)
- [CNN et SVM simultanés à 169 bpm](captures/cnn-svm-alerte-simultanee.png)
- [Réception HiveMQ du CNN et du SVM](captures/cnn-svm-hivemq.png)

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

[Modèle TFLite de référence](../wokwi-cnn/cnn_int8.tflite) · [Métriques détaillées](../wokwi-cnn/metrics.json) · [Matrices de confusion](../wokwi-cnn/confusion.png) · [Préparation et reproduction](../ecg-phase1/REPRODUCTION.md)
