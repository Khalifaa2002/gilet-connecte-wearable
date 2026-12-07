# TRAIL-VEST — Gilet connecté pour l’ultra-trail

**Mini-projet Wearable Technology — Smart Textile, Edge AI & Télécoms RF**

**Étudiant :** Khalifa Bnouni · **Enseignant :** Anis Kammoun  
ESPRIM Monastir · 5e année Génie Électronique Embarqué et Télécommunications · 2026–2027

**Profil A :** sport d’endurance extrême (ultra-trail).  
**Axe d’innovation 1 :** antenne textile BLE et influence de la sueur et de la courbure du torse.

## Accès rapide

| Livrable | Lien |
|---|---|
| Rapport de conception (12 pages) | [Consulter le PDF](rapport/Rapport_TRAIL_VEST.pdf) |
| Simulation 1 — Alertes locales | [Ouvrir Wokwi](https://wokwi.com/projects/480505323576424449) |
| Simulation 2 — ESP32 et MQTT | [Ouvrir Wokwi](https://wokwi.com/projects/480500763758717953) |
| Résultats, preuves et limites | [Matrice de validation](VALIDATION.md) |
| Variante IA — SVM embarqué | [Essais, code et captures](simulation-partie2-ia/README.md) |
| Simulation 3 — CNN INT8 natif et SVM | [Ouvrir Wokwi](https://wokwi.com/projects/482768998573986817) · [Guide et captures](simulation-partie2-ia/wokwi-cnn-native/README.md) |
| Dépôt du projet | [GitHub](https://github.com/Khalifaa2002/gilet-connecte-wearable) |

## 1. Description du projet

### Contexte et problématique

Un coureur d’ultra-trail peut évoluer pendant de nombreuses heures dans des zones isolées. Une chute, une anomalie du rythme cardiaque ou une chaleur excessive peuvent survenir alors que la couverture réseau est intermittente. Comment surveiller l’effort du sportif et lui signaler un risque sans dépendre en permanence d’une connexion ?

### Objectif et solution proposée

TRAIL-VEST propose un gilet instrumenté capable d’acquérir des données physiologiques (activité cardiaque, respiration et température cutanée) et biomécaniques (mouvements et chocs), de les analyser localement et d’avertir le porteur. Une antenne textile BLE transmet les informations au smartphone. Un modem cellulaire est prévu pour le repli et les SOS lorsque le réseau correspondant est disponible.

Le textile contient les électrodes, la bande d’élongation thoracique, l’antenne et les pistes conductrices. Le pod électronique, placé au sternum, regroupe l’acquisition, le traitement, les capteurs intégrés, la communication et la batterie. Il est amovible pour permettre le lavage du textile sans exposer l’électronique.

> **Périmètre réel.** Le rapport décrit une architecture cible nRF5340. Trois maquettes ESP32 démontrent les alertes locales, la communication MQTT et l’exécution embarquée du CNN et du SVM.

## 2. Cahier des charges

| Exigence | Objectif de conception |
|---|---|
| Autonomie | Au moins 48 h |
| Masse du pod | Moins de 60 g (objectif interne : moins de 45 g) |
| Étanchéité | IP67 à vérifier sur le pod |
| Calcul Edge AI | Moins de 100 ms par cycle de 2 s |
| Sécurité RF | DAS inférieur à 2 W/kg sur 10 g, à vérifier |
| Lavabilité | Pod amovible, 30 cycles de lavage textile à 30 °C visés |

Les exigences détaillées, leurs critères d’acceptation et le plan d’essais figurent dans le [rapport](rapport/Rapport_TRAIL_VEST.pdf), p. 1–2 et 11.

## 3. Étapes du travail réalisé

| Étape | Travail effectué | Résultat / preuve |
|---|---|---|
| 1. Spécifications | Choix du profil ultra-trail, des risques et des exigences | Rapport p. 1–2 |
| 2. Instrumentation | Sélection des capteurs, conditionnement et intégration textile | Rapport p. 3–4 |
| 3. Architecture | Choix du nRF5340, des interfaces et du pod amovible | Rapport p. 2–4 |
| 4. Edge AI | Conception du pipeline, modèles légers et budget temporel | Rapport p. 5–6 ; non déployé |
| 5. Télécoms et innovation | Étude BLE, repli cellulaire et désaccord de l’antenne textile | Rapport p. 6–10 ; résultats analytiques |
| 6. Énergie | Dimensionnement de la batterie et quatre scénarios de consommation | [Script Python](calculs/bilan_energetique.py) · [CSV](calculs/autonomie.csv) |
| 7. Simulation locale | Maquette ESP32 : pré-alertes, confirmation, annulation | [Wokwi Partie 1](https://wokwi.com/projects/480505323576424449) |
| 8. Simulation IoT | Acquisition, alertes, tâche réseau FreeRTOS et MQTT | [Wokwi Partie 2](https://wokwi.com/projects/480500763758717953) |
| 9. Validation | Captures, journal Wi-Fi, test C++ et reproduction du CSV | [VALIDATION.md](VALIDATION.md) |
| 10. Documentation | Rapport final, guides des simulations et versionnage Git | Dépôt GitHub |

## 4. Architecture du gilet cible

```mermaid
flowchart LR
    A[Électrodes ECG et BioZ] --> B[MAX30001]
    C[Bande thoracique] --> D[Pont et amplification]
    E[IMU et TMP117] --> F[nRF5340]
    B --> F
    D --> F
    F --> G[Alerte haptique locale]
    F --> H[Antenne textile BLE]
    H --> I[Smartphone]
    F --> J[nRF9161 LTE-M / NB-IoT + GNSS]
    K[Li-Po 150 mAh et nPM1300] --> F
```

*Schéma fonctionnel simplifié de la conception cible ; voir le schéma complet et les alimentations dans le rapport, p. 2–3.*

| Élément | Fonction | Intégration proposée |
|---|---|---|
| Électrodes sèches Ag-nylon + MAX30001 | Acquisition ECG et bioimpédance respiratoire | Électrodes au bas du sternum ; AFE dans le pod |
| Bande d’élongation thoracique | Suivi complémentaire de la respiration | Textile au niveau du thorax |
| LSM6DSV16X (IMU 6 axes) | Mouvements, cadence et chocs | Pod au sternum |
| TMP117 | Température cutanée locale | Face interne du pod, au contact de la peau |
| nRF5340 | Acquisition, calcul embarqué et BLE | Pod amovible |
| Antenne patch textile 2,45 GHz | Liaison BLE | Textile au-dessus du pod |
| nRF9161 | Repli LTE-M / NB-IoT et GNSS | Pod, antenne cellulaire FPC séparée |
| Li-Po 150 mAh + nPM1300 | Alimentation et recharge | Pod ; recharge hors du gilet |

Interfaces retenues : SPI (AFE et IMU), I²C (température, haptique et PMIC), UART (modem), QSPI (flash), signaux analogiques pour les électrodes et la bande thoracique. Le rail 3 V alimente notamment le MCU, l’IMU et la flash ; le rail 1,8 V alimente l’AFE et le TMP117 ; le modem est alimenté sur VBAT. L’I²S n’est pas utilisé dans cette architecture (aucune chaîne audio prévue).

### Traitement Edge AI proposé

1. Acquérir et synchroniser les signaux (fenêtre de 4 s, pas de 2 s).
2. Filtrer le bruit et les artefacts de mouvement.
3. Extraire les caractéristiques ECG et IMU (QRS, intervalles RR, cadence, etc.).
4. Analyser : CNN 1D pour le rythme ECG, SVM pour la fatigue, filtre de Kalman pour l’estimation indirecte de la température centrale.
5. Appliquer les règles de confirmation et déclencher l’alerte locale ; transmettre si la liaison est disponible.

La variante ESP32 intègre un CNN quantifié INT8. Le déploiement et la mesure de latence sur nRF5340 restent à réaliser.

### Innovation personnelle : antenne textile

L’eau absorbée par le feutre modifie sa permittivité et augmente les pertes. Dans le modèle analytique, la fréquence de résonance passe de 2,450 GHz à sec à 2,365 GHz pour 2 % d’eau, en dehors de la bande BLE (2,402–2,480 GHz). La courbure tend à déplacer la résonance vers les fréquences plus élevées.

Le feutre hydrophobe scellé est retenu comme compromis proposé entre souplesse et limitation de l’humidité. Les résultats Monte Carlo historiques indiquent une indisponibilité de 59 % pour le feutre nu, 4,3 % pour le feutre scellé et 2,1 % pour la mousse à cellules fermées. Le script, la graine et les données brutes d’origine ne sont pas disponibles : ces valeurs restent à reproduire et ne constituent pas une validation RF. Voir le rapport, p. 8–10.

## 5. Simulations Wokwi : réalisation pratique

Les deux maquettes utilisent un ESP32 pour vérifier la logique fonctionnelle sans matériel physique. Elles ne reproduisent pas le matériel nRF5340/nRF9161 ni les signaux physiologiques réels du gilet cible.

### Partie 1 — Alertes locales et temporisations

[Ouvrir la simulation](https://wokwi.com/projects/480505323576424449) · [Guide](simulation-partie1/README.md) · [Code](simulation-partie1/sketch.ino) · [Montage](simulation-partie1/diagram.json) · [Bibliothèques](simulation-partie1/libraries.txt)

- Deux potentiomètres simulent l’élongation et la température.
- Trois boutons représentent un choc, une anomalie ECG et l’annulation.
- Les LEDs verte, jaune et rouge représentent l’état normal, la pré-alerte et l’alerte confirmée ; le buzzer représente l’alerte locale.

| Scénario testé | Résultat observé / vérifié | Preuve |
|---|---|---|
| État normal | 33,3 °C ; LED verte | [Capture](captures/partie1/etat-normal.png) |
| Chute simulée | Confirmation après 30 s | [Capture](captures/partie1/alerte-chute-confirmee.png) |
| Anomalie ECG simulée | Confirmation après 6 s | [Capture](captures/partie1/alerte-ecg.png) |
| Température élevée | 42 °C ; confirmation après 120 s continues à ≥ 39 °C | [Capture](captures/partie1/alerte-thermique-confirmee.png) |
| Annulation | Message « Alertes annulees. » ; 35,6 °C ; retour à l’état normal | [Capture](captures/partie1/alerte-thermique-apres-annulation.png) |
| Interruption thermique | Le délai repart de zéro si la température repasse sous 39 °C avant confirmation | [Test C++](tests/test_partie1.cpp) ; aucune capture dédiée |

Le test C++ sur PC inclut le sketch final et simule les entrées et l’horloge Arduino. Résultat : **PASS**. Les temporisations Wokwi sont distinctes des latences estimées de la chaîne physiologique complète (par exemple, environ 8 s pour l’alerte ECG du système cible contre 6 s dans la maquette).

### Partie 2 — Acquisition et télémétrie MQTT

[Ouvrir la simulation](https://wokwi.com/projects/480500763758717953) · [Guide](simulation-partie2/README.md) · [Code](simulation-partie2/sketch.ino) · [Montage](simulation-partie2/diagram.json) · [Bibliothèques](simulation-partie2/libraries.txt)

Le potentiomètre simule le pouls et le DHT22 fournit une température ambiante et une humidité simulées. Toutes les 2 s, l’ESP32 acquiert les données et décide localement si une alerte doit être activée. Une tâche réseau FreeRTOS séparée gère le Wi-Fi et MQTT ; une file de longueur 1 transmet le dernier échantillon. Les seuils de la maquette sont un pouls > 140 bpm ou une température ≥ 39 °C.

| Scénario testé | Résultat | Preuve |
|---|---|---|
| État normal | 86 bpm, 32 °C, `alarm:false` | [Capture](captures/partie2/etat-normal-mqtt.png) |
| Pouls élevé seul | 180 bpm, 32 °C, `alarm:true` | [Capture](captures/partie2/pouls-eleve-seul-mqtt.png) |
| Température élevée seule | 86 bpm, 40,70 °C, `alarm:true` | [Capture](captures/partie2/temperature-elevee-seule-mqtt.png) |
| Absence de Wi-Fi | SSID inexistant ; alerte locale maintenue à 44,30 °C ; aucun message MQTT reçu | [Journal](captures/partie2/perte-wifi-et-reprise-apres-redemarrage.txt) |
| Reprise MQTT | SSID restauré puis redémarrage ; télémétrie reçue à 86 bpm, 44,30 °C | [Capture](captures/partie2/reprise-wifi-mqtt-apres-redemarrage.png) |

**Configuration MQTT de démonstration :**

- Broker public : `broker.hivemq.com:1883` ; QoS 0 ; pas de TLS.
- Topic : `wearable/esprit/khalifa-demo-742/telemetry`.
- Champs JSON : `pulse`, `temperature`, `humidity`, `alarm`, `sensor_ok`.
- Données synthétiques uniquement ; ne pas transmettre de données personnelles ou médicales sur ce broker public.

L’essai de reprise a été réalisé après restauration du SSID et redémarrage. La reconnexion automatique sans redémarrage et le cas `sensor_ok:false` restent à tester.

### Partie 2 avec IA embarquée

Le SVM linéaire tourne sur l’ESP32 simulé. Toutes les 2 s, il analyse les cinq dernières lectures du pouls. Il utilise le plus grand saut entre deux lectures et la variation entre le début et la fin de la fenêtre. L’ESP32 publie le résultat dans le champ `ai_pulse`, sur le topic `wearable/esprit/khalifa-demo-742/ia/telemetry`.

| Essai du 7 décembre 2026 | Pouls simulé | Résultat reçu dans HiveMQ | Preuve |
|---|---:|---|---|
| Pouls stable | 62 bpm | `ai_pulse: sans_hausse_rapide` | [Capture HiveMQ](simulation-partie2-ia/captures/pouls-stable-62-bpm.png) |
| Hausse brusque | 111 bpm | `ai_pulse: hausse_rapide` | [Capture HiveMQ](simulation-partie2-ia/captures/hausse-rapide-111-bpm.png) |

Les deux messages indiquent **32 °C**, **50 % d’humidité**, `sensor_ok:true` et `alarm:false`. L’alarme classique fonctionne séparément avec les seuils de la Partie 2. Le passage à `sans_hausse_rapide` après cinq lectures a aussi été observé dans le moniteur série au démarrage.

Le modèle a été entraîné sur **1 000 fenêtres synthétiques**. Il a classé correctement **998 fenêtres de test sur 998**, distinctes des fenêtres d’entraînement et produites par le même générateur. Le test C++ sur PC a réussi. Ces résultats concernent le pouls simulé. Le pipeline physiologique décrit dans le rapport reste au stade de la conception.

[Code, procédure Wokwi et fichiers de test](simulation-partie2-ia/README.md) · [Résultats et limites de validation](VALIDATION.md#variante-ia-de-la-partie-2)

### Comment lancer la démonstration

1. Ouvrir le lien Wokwi de la partie souhaitée, puis cliquer sur **Start simulation**.
2. Partie 1 : observer l’état normal, simuler un choc ou une anomalie ECG, attendre la confirmation, puis annuler. Pour la chaleur, maintenir la température au-dessus du seuil pendant le délai prévu.
3. Partie 2 : observer le moniteur série ; utiliser un client MQTT abonné au topic indiqué pour visualiser les messages du broker. Modifier le pouls ou la température et observer les LEDs, le buzzer et `alarm`.
4. Comparer les résultats aux captures finales et à la [matrice de validation](VALIDATION.md).

Pour recréer les maquettes, créer deux projets ESP32 Arduino distincts sur [Wokwi](https://wokwi.com/), copier les fichiers `sketch.ino` et `diagram.json` correspondants et ajouter les bibliothèques de la Partie 2 indiquées dans `libraries.txt` via **Library Manager**. [Documentation Wokwi sur les bibliothèques](https://docs.wokwi.com/guides/libraries).

## 6. Bilan énergétique et résultats

| Scénario | Autonomie estimée |
|---|---:|
| S1 — Nominal | 268,94 h |
| S2 — Repli cellulaire | 205,25 h |
| S3 — BLE dégradé | 114,30 h |
| S4 — Repli dégradé | 87,23 h |

Le scénario S4 cumule le repli cellulaire, le froid, le vieillissement et une marge de courant. Le calcul de capacité minimale pour 48 h donne 82,54 mAh. Une cellule Li-Po de 150 mAh est retenue. Le CSV de référence a été reproduit octet pour octet lors de la validation du script Python.

| Indicateur | Résultat | Nature |
|---|---:|---|
| Autonomie cible | 48 h | Exigence |
| Autonomie S4 | 87,23 h | Estimation analytique |
| Capacité minimale S4 | 82,54 mAh | Calcul sous hypothèses |
| Batterie retenue | 150 mAh | Choix de conception |
| Masse du pod | 26,4 g | Estimation |
| Latence Edge AI, surcoûts inclus | ≈ 45 ms | Estimation |
| Test C++ Partie 1 | PASS | Test logiciel sur PC |
| Télémétrie MQTT | Reçue, y compris après redémarrage | Simulation |

## 7. Organisation du dépôt

```text
gilet-connecte-wearable/
├── .gitignore
├── README.md
├── VALIDATION.md
├── calculs/
│   ├── autonomie.csv
│   └── bilan_energetique.py
├── captures/
│   ├── historiques/
│   │   ├── alerte-combinee-version-initiale.png
│   │   ├── pouls-eleve-167-bpm-version-initiale.png
│   │   ├── reception-mqtt-sensor-ok-version-initiale.png
│   │   └── temperature-40-10-c-version-initiale.png
│   ├── partie1/
│   │   ├── alerte-chute-confirmee.png
│   │   ├── alerte-ecg.png
│   │   ├── alerte-thermique-apres-annulation.png
│   │   ├── alerte-thermique-confirmee.png
│   │   └── etat-normal.png
│   └── partie2/
│       ├── etat-normal-mqtt.png
│       ├── perte-wifi-et-reprise-apres-redemarrage.txt
│       ├── pouls-eleve-seul-mqtt.png
│       ├── reprise-wifi-mqtt-apres-redemarrage.png
│       └── temperature-elevee-seule-mqtt.png
├── rapport/
│   └── Rapport_Gilet_Connecte_Wearable.pdf
├── simulation-partie1/
│   ├── diagram.json
│   ├── libraries.txt
│   ├── README.md
│   └── sketch.ino
├── simulation-partie2/
│   ├── diagram.json
│   ├── libraries.txt
│   ├── README.md
│   └── sketch.ino
├── simulation-partie2-ia/   # SVM, maquette, entraînement, tests et captures
└── tests/
    └── test_partie1.cpp
```

Les captures finales sont réparties par maquette. Le dossier [captures/historiques](captures/historiques) conserve les quatre images de la version initiale. Les essais de la version finale et leurs preuves figurent dans la [matrice de validation](VALIDATION.md).

## 8. Reproduire les résultats sur PC

Exécuter les commandes PowerShell depuis la racine du projet. Les vérifications utilisent Python et le compilateur MSVC x64 déjà installés.

### Bilan énergétique

Le [script Python](calculs/bilan_energetique.py) régénère `autonomie.csv` à côté de lui. Exécuter une copie temporaire permet de consulter le résultat et de le comparer au [CSV de référence](calculs/autonomie.csv).

```powershell
$projet = (Get-Location).ProviderPath
$calcul = Join-Path ([IO.Path]::GetTempPath()) ("trail-energie-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $calcul -ErrorAction Stop | Out-Null
$script = Join-Path $calcul 'bilan_energetique.py'
$csv = Join-Path $calcul 'autonomie.csv'
try {
    Copy-Item -LiteralPath (Join-Path $projet 'calculs\bilan_energetique.py') -Destination $script -ErrorAction Stop
    python -B $script
    if ($LASTEXITCODE -ne 0) { throw 'Le calcul Python a échoué.' }
    Import-Csv -LiteralPath $csv | Format-Table scenario, Ibat_mA, capacite_utilisable_mAh, autonomie_h
    $reference = Join-Path $projet 'calculs\autonomie.csv'
    if ((Get-FileHash -LiteralPath $csv).Hash -ne (Get-FileHash -LiteralPath $reference).Hash) {
        throw 'Le CSV généré diffère du CSV de référence.'
    }
    'CSV SHA-256 identique.'
} finally {
    foreach ($fichier in $script, $csv) {
        if (Test-Path -LiteralPath $fichier) { Remove-Item -LiteralPath $fichier }
    }
    if (-not (Get-ChildItem -LiteralPath $calcul -Force)) { Remove-Item -LiteralPath $calcul }
}
```

### Test C++ de la Partie 1

Le [test hôte](tests/test_partie1.cpp) inclut le sketch définitif et simule les fonctions Arduino. Initialiser MSVC x64 avec `vcvars64.bat`. Adapter le chemin à l’installation de Visual Studio si nécessaire.

```powershell
$projet = (Get-Location).ProviderPath
$vcvars = 'C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat'
if (-not (Test-Path -LiteralPath $vcvars -PathType Leaf)) { throw 'Adapter le chemin de vcvars64.bat.' }
$test = Join-Path $projet 'tests\test_partie1.cpp'
$travail = Join-Path ([IO.Path]::GetTempPath()) ("trail-test-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $travail -ErrorAction Stop | Out-Null
Push-Location -LiteralPath $travail
try {
    $commande = 'call "{0}" && cl.exe /nologo /std:c++17 /EHsc /utf-8 /Fotest_partie1.obj /Fetest_partie1.exe "{1}"' -f $vcvars, $test
    cmd.exe /d /s /c $commande
    if ($LASTEXITCODE -ne 0) { throw 'La compilation MSVC a échoué.' }
    .\test_partie1.exe
    if ($LASTEXITCODE -ne 0) { throw 'Le test C++ a échoué.' }
} finally {
    Pop-Location
    foreach ($nom in 'test_partie1.obj', 'test_partie1.exe') {
        $fichier = Join-Path $travail $nom
        if (Test-Path -LiteralPath $fichier) { Remove-Item -LiteralPath $fichier }
    }
    if (-not (Get-ChildItem -LiteralPath $travail -Force)) { Remove-Item -LiteralPath $travail }
}
```

## 9. Limites et perspectives

- Les capteurs réels, le conditionnement analogique, la synchronisation et la qualité des signaux doivent être vérifiés sur banc et sur prototype porté.
- L’entraînement, la quantification INT8 effective et le déploiement Edge AI restent à réaliser. L’indice d’asymétrie de foulée reste exploratoire.
- L’autonomie, la masse, la latence, les performances RF, le DAS, l’IP67 et la lavabilité ne sont pas des mesures expérimentales. Les essais de consommation, de radio et de lavage restent à effectuer.
- Les résultats Monte Carlo historiques doivent être reproduits avant de conclure sur la disponibilité de l’antenne.
- La compilation ESP32 locale a été bloquée par le lancement du compilateur Xtensa sous Windows. Les scénarios Wokwi ont été exécutés ; le test C++ hôte a réussi.
- La reconnexion MQTT automatique en cours d’exécution et le défaut `sensor_ok:false` ne sont pas encore validés.

Le plan d’essais complet est disponible dans le [rapport](rapport/Rapport_TRAIL_VEST.pdf) et la [matrice de validation](VALIDATION.md).

## 10. Conclusion

TRAIL-VEST combine une proposition de gilet instrumenté, une étude de traitement local, un dimensionnement énergétique et une étude d’antenne textile. Les deux maquettes Wokwi démontrent la logique d’alerte et la télémétrie MQTT sur données simulées. La prochaine étape est la réalisation d’un prototype physique et la validation expérimentale des performances de conception.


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

[Guide Wokwi et HiveMQ](simulation-partie2-ia/wokwi-cnn-native/README.md) · [Reproduction](simulation-partie2-ia/ecg-phase1/REPRODUCTION.md) · [Matrices de confusion](simulation-partie2-ia/wokwi-cnn/confusion.png)

![Réception CNN et SVM dans HiveMQ](simulation-partie2-ia/wokwi-cnn-native/captures/cnn-svm-hivemq.png)

Les sources de la variante finale sont dans `simulation-partie2-ia/wokwi-cnn-native/`. Les scripts et manifestes ECG sont dans `simulation-partie2-ia/ecg-phase1/`. Les deux simulations historiques restent dans `simulation-partie1/` et `simulation-partie2/`.
