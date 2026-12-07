# Partie 1 — Alertes locales simulées dans Wokwi

[Ouvrir la simulation Partie 1 dans Wokwi](https://wokwi.com/projects/480505323576424449)

Cette maquette utilise un ESP32 DevKit, deux potentiomètres, trois boutons, trois LEDs avec résistances et un buzzer. Le [sketch](sketch.ino), le [diagramme](diagram.json) et la [liste des bibliothèques](libraries.txt) permettent de la recréer en suivant le [guide du projet](../README.md). Aucune bibliothèque externe n’est requise.

## Câblage

| Composant | GPIO | Rôle |
|---|---:|---|
| Potentiomètre Élongation | 34 | Élongation thoracique simulée, affichée de 0 à 100 % |
| Potentiomètre Température | 35 | Température simulée de 30 à 42 °C |
| Bouton Choc | 18 | Déclenche un impact simulé |
| Bouton ECG | 19 | Déclenche un épisode ECG simulé |
| Bouton Annuler | 23 | Efface les alertes et réinitialise la référence thermique |
| LED verte | 26 | État normal |
| LED jaune | 25 | Pré-alerte |
| LED rouge | 33 | Alerte confirmée |
| Buzzer | 27 | Signal sonore à 2 200 Hz lors d’une alerte confirmée |

Les deux potentiomètres sont alimentés en 3,3 V. Les boutons activent l’entrée à l’état bas avec résistance de tirage interne (`INPUT_PULLUP`). Les LEDs ont chacune leur résistance de 220 Ω.

## Logique des alertes

- **Chute** — Appuyer sur **Choc** lance la pré-alerte et le délai de 30 s. Sans annulation, le programme allume la LED rouge, active le buzzer et affiche la confirmation BLE/SOS simulée.
- **ECG** — Appuyer sur **ECG** lance la pré-alerte. La confirmation et le signal sonore interviennent après 6 s.
- **Thermique** — Au démarrage, la première lecture initialise la référence. Le programme calcule la pente sur une fenêtre de 30 s et déclenche la pré-alerte si la hausse dépasse 0,1 °C/min. Il confirme l’alerte après 120 s continues à 39 °C ou plus. Une baisse sous 39 °C remet le délai à zéro avant confirmation. Après confirmation, l’alerte thermique reste mémorisée jusqu’à **Annuler**.
- **Annulation** — Le bouton **Annuler** efface les alertes, repart de la température courante pour le calcul de pente et affiche `Alertes annulees.`. La LED verte se rallume et le buzzer s’arrête. Si la température reste à 39 °C ou plus, un nouveau délai thermique démarre.

Les boutons représentent le choc et l’anomalie ECG. La maquette ne mesure ni l’ECG ni l’immobilité par IMU. Les envois BLE/SOS apparaissent sous forme de messages série. Les valeurs affichées sont synthétiques.

## Essais validés

| Scénario | Résultat | Preuve |
|---|---|---|
| État normal à 33,3 °C | LED verte et relevés simulés | [Capture](../captures/partie1/etat-normal.png) |
| Chute simulée | Alerte confirmée après 30 s sans annulation | [Capture](../captures/partie1/alerte-chute-confirmee.png) |
| Anomalie ECG simulée | Alerte confirmée après 6 s | [Capture](../captures/partie1/alerte-ecg.png) |
| Température simulée à 42 °C | Alerte confirmée après 120 s continues à 39 °C ou plus | [Capture](../captures/partie1/alerte-thermique-confirmee.png) |
| Annulation | LED verte, arrêt du buzzer et message d’annulation | [Capture](../captures/partie1/alerte-thermique-apres-annulation.png) |
| Interruption avant 120 s | Sous 39 °C, le délai repart de zéro à la remontée de température | Confirmation de l’auteur et [test C++](../tests/test_partie1.cpp), sans capture Wokwi dédiée |

Consulter la [matrice de validation](../VALIDATION.md) pour les preuves et la portée des essais.


## Démonstrateur IA

La [variante CNN INT8 native et SVM](../simulation-partie2-ia/wokwi-cnn-native/README.md) possède son propre montage Wokwi et publie ses résultats sur le topic CNN.
