# Mécanisme 10 : rangement chaud / tiède / froid (FinOps)

Généré par `python -m evaluation.evaluate_storage`. Ne pas modifier à la main.

## Conception (AUC « aucune lecture en 90 j » : B 0.983, naïve 0.92 ; MAE de la prévision naïve du nombre de lectures : 26.26)

| Méthode | Réglage | Économie €/mois | Économie | Restaurations € | Erreurs graves | Plafond | Propositions/mois |
|---|---|---|---|---|---|---|---|
| R |  | 0.0 | 0.0 % | 0.0 | 0  | oui |  |
| A | 90/30 j | 23.42 | 23.3 % | 3.32 | 14 {'annuel': 8, 'rare': 4, 'relance': 2} | non |  |
| B | p_zero=0.5 | 23.65 | 23.5 % | 2.35 | 6 {'rare': 5, 'relance': 1} | oui |  |
| B | p_zero=0.6 | 23.62 | 23.5 % | 2.35 | 6 {'rare': 5, 'relance': 1} | oui |  |
| B | p_zero=0.7 | 23.6 | 23.4 % | 2.35 | 6 {'rare': 5, 'relance': 1} | oui |  |
| B | p_zero=0.8 | 23.57 | 23.4 % | 2.35 | 6 {'rare': 5, 'relance': 1} | oui |  |
| B | p_zero=0.85 | 23.48 | 23.3 % | 2.35 | 6 {'rare': 5, 'relance': 1} | oui |  |
| B | p_zero=0.9 | 23.37 | 23.2 % | 2.35 | 6 {'rare': 5, 'relance': 1} | oui |  |
| B | p_zero=0.95 | 23.0 | 22.9 % | 1.41 | 4 {'rare': 3, 'relance': 1} | oui |  |
| B | p_zero=0.97 | 22.29 | 22.1 % | 1.41 | 4 {'rare': 3, 'relance': 1} | oui |  |
| B | p_zero=0.99 | 22.05 | 21.9 % | 1.41 | 4 {'rare': 3, 'relance': 1} | oui |  |
| C | p_zero=0.5 | 21.87 | 21.7 % | 0.47 | 1 {'rare': 1} | oui | 8.6 |
| C | p_zero=0.6 | 21.87 | 21.7 % | 0.47 | 1 {'rare': 1} | oui | 8.5 |
| C | p_zero=0.7 | 21.85 | 21.7 % | 0.47 | 1 {'rare': 1} | oui | 8.5 |
| C | p_zero=0.8 | 21.85 | 21.7 % | 0.47 | 1 {'rare': 1} | oui | 8.3 |
| C | p_zero=0.85 | 21.81 | 21.7 % | 0.47 | 1 {'rare': 1} | oui | 8.2 |
| C | p_zero=0.9 | 21.77 | 21.6 % | 0.47 | 1 {'rare': 1} | oui | 7.9 |
| C | p_zero=0.95 | 21.73 | 21.6 % | 0.0 | 0  | oui | 7.1 |
| C | p_zero=0.97 | 21.43 | 21.3 % | 0.0 | 0  | oui | 6.2 |
| C | p_zero=0.99 | 21.39 | 21.3 % | 0.0 | 0  | oui | 5.7 |

Réglages retenus : {'B': {'cold_days': 90, 'warm_days': 30, 'p_zero': 0.5}, 'C': {'cold_days': 90, 'warm_days': 30, 'p_zero': 0.5}}

## Jeu 2026 (réglages figés ; AUC B 0.971, naïve 0.902)

| Méthode | Réglage | Économie €/mois | Économie | Restaurations € | Erreurs graves | Plafond | Propositions/mois |
|---|---|---|---|---|---|---|---|
| R |  | 0.0 | 0.0 % | 0.0 | 0  | oui |  |
| A | 90/30 j | 16.52 | 24.9 % | 21.26 | 15 {'annuel': 8, 'rare': 4, 'relance': 3} | non |  |
| B | p_zero=0.5 | 19.07 | 28.8 % | 36.7 | 19 {'rare': 13, 'annuel': 5, 'relance': 1} | non |  |
| C | p_zero=0.5 | 16.69 | 25.2 % | 11.45 | 6 {'rare': 6} | oui | 9.2 |
