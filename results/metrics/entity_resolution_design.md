# Mécanisme 9 : doublons de clients

Généré automatiquement. Ne pas modifier à la main.

## Jeu de conception (réglage, C en validation croisée)

Blocage : 392411 paires candidates (réduction 91.6156%), complétude 1.000.

| Méthode | Précision | Rappel | F1 | Paires proposées | Fausses fusions | Homonymes fusionnés | Temps (s) |
|---|---|---|---|---|---|---|---|
| A · règles d'expert | 0.600 | 1.000 | 0.750 | 100 | 40 | 40 / 40 | 1.18 |
| B · Fellegi-Sunter (sans étiquettes) **(retenue)** | 1.000 | 0.933 | 0.966 | 56 | 0 | 0 / 40 | 1.79 |
| C · supervisé (HistGradientBoosting) | 0.725 | 0.967 | 0.829 | 80 | 22 | 1 / 40 | 6.21 |

| Variation | A · règles d'expert | B · Fellegi-Sunter (sans étiquettes) | C · supervisé (HistGradientBoosting) |
|---|---|---|---|
| email_different | 1.00 | 0.73 | 1.00 |
| faute_de_frappe | 1.00 | 1.00 | 1.00 |
| initiale_prenom | 1.00 | 1.00 | 0.87 |
| sans_accents | 1.00 | 1.00 | 1.00 |

## Jeu 2026 (vérification)

Blocage : 400524 paires candidates (réduction 91.4423%), complétude 1.000.

| Méthode | Précision | Rappel | F1 | Paires proposées | Fausses fusions | Homonymes fusionnés | Temps (s) |
|---|---|---|---|---|---|---|---|
| A · règles d'expert | 0.594 | 1.000 | 0.745 | 101 | 41 | 40 / 40 | 1.15 |
| B · Fellegi-Sunter (sans étiquettes) **(retenue)** | 1.000 | 0.917 | 0.957 | 55 | 0 | 0 / 40 | 1.71 |
| C · supervisé (HistGradientBoosting) | 0.921 | 0.967 | 0.943 | 63 | 5 | 5 / 40 | 1.71 |

| Variation | A · règles d'expert | B · Fellegi-Sunter (sans étiquettes) | C · supervisé (HistGradientBoosting) |
|---|---|---|---|
| email_different | 1.00 | 0.67 | 1.00 |
| faute_de_frappe | 1.00 | 1.00 | 0.87 |
| initiale_prenom | 1.00 | 1.00 | 1.00 |
| sans_accents | 1.00 | 1.00 | 1.00 |


## Choix (règle fixée à l'avance)

- Gagnant : **B · Fellegi-Sunter (sans étiquettes)** (meilleur rappel parmi les méthodes à au moins 95 % de précision).
