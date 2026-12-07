# Reproduction de l’intégration CNN

Consulter [METHODE.md](METHODE.md) pour les dépendances et la première préparation. Les anciens lots de validation, de test et de démonstration y documentés ont été corrigés avant l’entraînement. Conserver les téléchargements, l’environnement Python et les lots NPZ hors du dépôt.

Dans un dossier de travail, copier les scripts de ce dossier, le dossier `results` et les données préparées sous `data`. Définir `ECGW` avec le chemin de ce dossier, puis exécuter `audit_separation_ecg.py` pour produire `data/prepared-audit`. Le script `train_cnn_ecg.py` documente l’entraînement réalisé et génère les exports sous `cnn-export`. Lancer `export_native.py`, puis `export_mean.py` pour exporter les tenseurs, générer les tables de quantification et produire `native-cnn/reference.bin`. Les dégradations sont sélectionnées parmi les variantes déjà générées sur les ECG de leurs ensembles respectifs.

Pour refaire la comparaison C++, compiler [test_concordance.cpp](../wokwi-cnn-native/test_concordance.cpp) avec les en-têtes natifs, puis exécuter le test depuis le dossier qui contient `reference.bin`. Le TFLite existant et les scénarios embarqués suffisent pour utiliser Wokwi.
