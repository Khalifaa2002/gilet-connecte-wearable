# TRAIL-VEST — Phase 1 · Données ECG et architecture CNN

## Exécution reproductible

Utiliser Windows x64, Python 3.12.13 et le fichier requirements.txt de ce dossier. L’environnement isolé utilisé pour cette phase se trouve dans Documents/NGN-QoS-VoIP-Codex/trail-vest-ecg-phase1/.venv. Les données se trouvent dans le sous-dossier data de ce même dossier de travail, hors du dépôt.

Depuis simulation-partie2-ia/ecg-phase1, avec le Python de cet environnement :

    python -B download_ecg.py --data CHEMIN_DES_DONNEES
    python -B verifier_cnn.py --out cnn_model_summary.txt
    python -B prepare_ecg.py --data CHEMIN_DES_DONNEES --results results

Le résumé Keras vérifie les dimensions, 6 548 paramètres et 701 664 MAC hors moyenne globale et Softmax. Une entrée de contrôle parcourt le modèle à poids initiaux. Aucun entraînement ni conversion INT8 n’a été lancé.

## Sources et canaux

- [MIT-BIH Arrhythmia v1.0.0 — Moody et Mark](https://physionet.org/content/mitdb/1.0.0/), DOI 10.13026/C2F305. 360 Hz. On utilise le canal MLII et les annotations de rythme, de battements et de qualité du fichier .atr.
- [MIT-BIH Atrial Fibrillation v1.0.0](https://physionet.org/content/afdb/1.0.0/). 250 Hz. On utilise ECG1 et les épisodes de FA explicitement annotés dans .atr. Les enregistrements 00735 et 03665 sans signal ECG sont hors échantillon. Le code (N d’AFDB regroupe les autres rythmes. Les fichiers .qrs et .qrsc ne servent donc pas à créer les classes normal et ectopie.
- [MIT-BIH Noise Stress Test v1.0.0](https://physionet.org/content/nstdb/1.0.0/). 360 Hz. On utilise la première dérivation de bw, ma et em, respectivement dérive de ligne de base, bruit musculaire et artefact d’électrode. Les séries ECG NST créées à partir de 118 et 119 sont exclues. [Méthode NST de PhysioNet](https://physionet.org/physiotools/wag/nst-1.htm)

Les trois bases sont distribuées sous licence Open Data Commons Attribution v1.0. Le manifeste de téléchargement donne les URL, tailles et SHA-256 exacts. Le graphique utilise trois extraits de signaux enregistrés et un extrait réel mélangé à un bruit NST enregistré. Les données brutes et les lots NPZ restent hors du dépôt.

## Règles d’annotation

| Classe | Règle opérationnelle |
|---|---|
| 0 Normal | MITDB, rythme (N sur toute la fenêtre, au moins deux battements N et aucun autre type de battement |
| 1 Fibrillation auriculaire | Rythme (AFIB sur toute la fenêtre, avec exclusion des battements ectopiques explicitement annotés |
| 2 Ectopie | MITDB, rythme établi parmi N, B, T, SVTA, VT ou VFL. Au moins un battement A, a, J, S, V ou r, et les autres battements étiquetés N ou ectopiques |
| 3 Signal inexploitable | ECG réel mélangé à un artefact d’électrode NST em. SNR cible 0, 3 ou 6 dB, et inclusion uniquement si le SNR après filtrage est ≤ 2 dB et la corrélation avec l’ECG filtré sans ajout de bruit est ≤ 0,65 |

Les transitions, rythmes inconnus, mélanges ambigus, marques de qualité ~ ou d’artefact | et signaux non finis ou plats sont exclus de l’ensemble propre. La classe 3 est fondée sur un protocole de dégradation contrôlée. Ces seuils de qualité ne sont pas des critères cliniques. Les ajouts de bruit en classes 0–2 gardent le label rythmique seulement si le SNR filtré est ≥ 3 dB et la corrélation ≥ 0,75. Les cas intermédiaires sont écartés. Le SNR est calculé sur les puissances centrées sur la fenêtre, avant puis après filtrage. Les niveaux cibles pour les trois classes rythmiques sont 0, 6, 12, 18 et 24 dB. L’acceptation dépend du résultat après filtrage. Les cartes de provenance distinguent le SNR cible et le SNR obtenu.

## Prétraitement et portage

Le rééchantillonnage polyphasé anti-repliement est effectué à 256 Hz. Le notch causal à 50 Hz (Q = 30) précède le passe-bas FIR causal à 32 coefficients (Hamming, coupure nominale 40 Hz). L’ordre retenu ici fixe le pipeline de référence. Le rapport cite le FIR puis le notch. Ces deux filtres linéaires commutent en régime établi, mais pour garantir les mêmes transitoires et le même arrondi, le futur portage doit reprendre l’ordre, les coefficients et les états de ce script. Les coefficients sont exportés dans le résumé JSON. Le filtrage se fait avant le découpage sur le flux ECG continu. Les segments de bruit ont deux secondes d’amorçage avant les quatre secondes évaluées.

Chaque fenêtre comporte 1 024 points et avance de 512 points. Le recentrage par médiane retire l’offset, avec une échelle fixe de 1 mV, afin de conserver l’amplitude. Aucun ajustement statistique sur les jeux de validation ou de test. Le NLMS avec accéléromètre, la détection QRS, le SQI embarqué et la HRV ne sont pas implémentés. Des fenêtres ECG à 256 Hz peuvent être prétraitées hors ligne pour Wokwi. Un portage du filtrage dans le firmware devra être vérifié échantillon par échantillon.

## Séparation et évaluation

Les listes d’enregistrements sont fixées avant découpage et augmentation. Les enregistrements MITDB 201 et 202 restent ensemble. Aucun identifiant d’enregistrement, hachage de signal intégral ou hachage de fenêtre préparée n’est partagé entre ensembles. Un contrôle par empreintes échantillonnées sur les deux dérivations examine aussi les correspondances exactes entre enregistrements. Les quatre ensembles utilisent des portions temporelles disjointes des sources NST, avec marge aux frontières. Ces contrôles limitent les fuites observables. Les bases ne fournissent pas d’identifiant patient commun et le contrôle d’empreintes n’exclut pas une copie analogique décalée ou transformée.

L’ensemble demo est réservé avant inférence. Les triplets de fenêtres consécutives utilisent 512 échantillons de pas et proviennent uniquement d’enregistrements réservés. Les exemples du graphique sont choisis sans prédiction. Les captures ou mesures d’inférence embarquée ne font pas partie de cette phase.

Le même générateur de dégradation intervient dans les quatre ensembles, avec des portions NST distinctes. Les performances sur cette classe ne pourront pas être interprétées comme une validation sur des défauts de capteurs réels. Le test d’ectopie comprend peu de fenêtres originales et les fenêtres d’un même enregistrement se recouvrent. Rapporter plus tard les métriques par enregistrement et par provenance (original ou NST), en plus du résultat global. Le contraste MLII / ECG1 et l’enrichissement de l’AFDB en épisodes FA peuvent introduire un biais de base à vérifier.

## Ressources

Machine de 16 processeurs logiques et 7,7 Gio de RAM. Une mesure pendant la préparation a trouvé environ 0,61 Gio disponible. Avant un futur entraînement, remesurer la mémoire libre et privilégier les lectures par lots, sans mettre l’ensemble en cache dans TensorFlow. Aucun entraînement n’a été réalisé.

