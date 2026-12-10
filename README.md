# Assistant visuel portable : simulation et prototype d'IA (S4)

Détecter un obstacle (escalier, mur/porte, personne) et prévenir une personne malvoyante
par un son et une vibration. Tout est simulé : aucun matériel n'est nécessaire.

## Installation (Python 3.10 ou plus)

    pip install -r requirements.txt

Le modèle est déjà entraîné (`resultats/modele_int8.npz`) : la démo se lance directement.

## Utilisation

| Commande | Ce qu'elle fait |
|---|---|
| `python simulation/simulateur.py` | démo interactive : caméra simulée, modèle int8, vote, alerte |
| `python simulation/simulateur.py --test` | les 6 scénarios, 50 essais chacun |
| `python simulation/latence.py` | l'objectif de 300 ms est-il tenable ? |
| `python ia/entrainer.py` | refait l'entraînement et toutes les mesures |
| `python ia/scenes.py` | planche d'exemples d'images |
| `python tests/test_regression.py` | les 9 tests de non-régression |
| `python ia/comparer.py` | compare 9 variantes du modèle (environ 20 minutes) |
| `python simulation/ablation.py` | mesure l'utilité de chaque élément |

Wokwi (carte ESP32) : ouvrir <https://wokwi.com/projects/new/esp32>, coller `wokwi/sketch.ino`
dans l'onglet *sketch.ino* et `wokwi/diagram.json` dans l'onglet *diagram.json*, puis lancer.

## Structure

    wokwi/       circuit et programme de l'ESP32
    ia/          images synthétiques, entraînement, passage en int8
    simulation/  logique de décision, simulateur de bout en bout, étude de latence
    tests/       tests de non-régression
    resultats/   modèle int8 et mesures (fichiers générés)
    cahier/      schéma d'architecture pour le cahier des charges

## Limite importante

Les images sont **synthétiques**. Les justesses mesurées ici ne valident pas l'objectif O1
(85 % sur données réelles). Pour tester sur de vraies photos, les ranger dans
`ia/photos/0_libre`, `1_escalier`, `2_mur`, `3_personne`, `4_autre`, puis relancer `ia/entrainer.py`.
