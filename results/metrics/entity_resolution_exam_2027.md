# Mécanisme 9 : examen « 2027 »

Généré automatiquement. Ne pas modifier à la main.

## 2027

Blocage : 388612 paires candidates (réduction 91.6968%), complétude 1.000.

| Méthode | Précision | Rappel | F1 | Paires proposées | Fausses fusions | Homonymes fusionnés | Temps (s) |
|---|---|---|---|---|---|---|---|
| A · règles d'expert | 0.600 | 1.000 | 0.750 | 100 | 40 | 40 / 40 | 1.0 |
| B · Fellegi-Sunter (sans étiquettes) **(retenue)** | 1.000 | 0.950 | 0.974 | 57 | 0 | 0 / 40 | 1.58 |
| C · supervisé (HistGradientBoosting) | 0.983 | 0.983 | 0.983 | 60 | 1 | 1 / 40 | 1.41 |

| Variation | A · règles d'expert | B · Fellegi-Sunter (sans étiquettes) | C · supervisé (HistGradientBoosting) |
|---|---|---|---|
| email_different | 1.00 | 0.80 | 1.00 |
| faute_de_frappe | 1.00 | 1.00 | 0.93 |
| initiale_prenom | 1.00 | 1.00 | 1.00 |
| sans_accents | 1.00 | 1.00 | 1.00 |

