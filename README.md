# TRAIL-VEST — Gilet connecté ECG / IMU / RF pour ultra-trail

**Khalifa Bnouni** · Enseignant Anis Kammoun · ESPRIM Monastir  
5e année Génie Électronique Embarqué et Télécommunications · Wearable Technology · 2026-2027

**Profil A** — Endurance extrême, ultra-trail.  
**Axe 1** — Antenne textile BLE, influence de la sueur et de la courbure.

En ultra-trail, le sportif peut rester éloigné des secours et traverser des zones à couverture intermittente. TRAIL-VEST vise à suivre des indicateurs d’effort, à alerter le porteur même en l’absence de réseau et à transmettre les alertes lorsque la liaison est disponible.

[Rapport d’ingénierie final, 12 pages](rapport/Rapport_Gilet_Connecte_Wearable.pdf) · [Matrice de validation](VALIDATION.md) · [Dépôt GitHub du projet](https://github.com/Khalifaa2002/gilet-connecte-wearable)

## Architecture proposée

| Fonction | Choix de conception |
|---|---|
| Calcul embarqué | nRF5340 pour l’acquisition, le traitement et la liaison BLE |
| Instrumentation | MAX30001 pour l’ECG et la bioimpédance (BioZ), LSM6DSV16X pour les mouvements, TMP117 au contact de la peau |
| Télécommunications | Antenne textile BLE et modem nRF9161 pour le repli cellulaire |
| Alimentation | Batterie Li-Po de 150 mAh et circuit de gestion d’alimentation nPM1300 |
| Edge AI | Synchronisation, prétraitement et fenêtrage des signaux, extraction de caractéristiques et inférence locale. Le rapport étudie des modèles légers CNN/SVM et une quantification INT8. |

Cette architecture reste au stade de la conception. Les deux maquettes Wokwi utilisent un ESP32 et des entrées synthétiques pour démontrer les alertes locales et la télémétrie MQTT. La réalisation du prototype physique ainsi que l’entraînement et le déploiement du modèle Edge AI restent à faire.

## Résultats principaux

| Indicateur | Résultat | Nature |
|---|---:|---|
| Autonomie cible | 48 h | Exigence |
| Autonomie S4, repli dégradé | 87,23 h | Estimation analytique |
| Capacité minimale | 82,54 mAh | Calcul sous les hypothèses S4 |
| Batterie retenue | 150 mAh | Choix de conception |
| Masse du pod | 26,4 g | Estimation |
| Latence Edge AI, surcoûts inclus | ≈ 45 ms | Estimation |
| Test C++ Partie 1 | PASS | Test logiciel sur PC |

## Organisation du dépôt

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
└── tests/
    └── test_partie1.cpp
```

Les captures finales sont réparties par maquette. Le dossier [captures/historiques](captures/historiques) conserve les quatre images de la version initiale. Les essais de la version finale et leurs preuves figurent dans la [matrice de validation](VALIDATION.md).

## Simulations Wokwi

| Maquette | Rôle | Mode d’emploi et fichiers |
|---|---|---|
| Partie 1 | Pré-alertes, délais de confirmation et annulation | [Guide](simulation-partie1/README.md) · [Sketch](simulation-partie1/sketch.ino) · [Schéma](simulation-partie1/diagram.json) · [Bibliothèques](simulation-partie1/libraries.txt) |
| Partie 2 | Alertes locales, Wi-Fi et publication MQTT | [Guide](simulation-partie2/README.md) · [Sketch](simulation-partie2/sketch.ino) · [Schéma](simulation-partie2/diagram.json) · [Bibliothèques](simulation-partie2/libraries.txt) |

Dans [Wokwi](https://wokwi.com/), créer un projet ESP32 Arduino distinct pour chaque partie. Copier le sketch et le diagramme de la ligne correspondante dans les onglets `sketch.ino` et `diagram.json`. La Partie 1 utilise les bibliothèques intégrées. Pour la Partie 2, ajouter les deux bibliothèques indiquées dans `libraries.txt` via **Library Manager** et vérifier le fichier généré. Cliquer sur **Start simulation** et ouvrir le moniteur série. [Documentation Wokwi sur les bibliothèques](https://docs.wokwi.com/guides/libraries)

### Liens de partage Wokwi

- [Partie 1 — Alertes locales et temporisations](https://wokwi.com/projects/480505323576424449)
- [Partie 2 — Acquisition locale et télémétrie MQTT](https://wokwi.com/projects/480500763758717953)

## Reproduire les résultats sur PC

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

## Limites et perspectives

Les scénarios Wokwi vérifient les décisions du logiciel à partir de données synthétiques. Sur un prototype porté, il reste à caractériser l’acquisition des signaux, la consommation réelle, l’antenne sous sueur et courbure, le DAS, l’étanchéité et la lavabilité. Il reste aussi à entraîner et quantifier le modèle Edge AI, puis à mesurer sa latence embarquée. L’indice d’asymétrie de foulée reste une piste exploratoire. Les résultats Monte Carlo historiques sont à reproduire à partir des sources de calcul. Les limites de validation des deux maquettes sont détaillées dans la [matrice de validation](VALIDATION.md).
