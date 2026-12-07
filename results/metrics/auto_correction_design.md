# Mécanisme 3 : auto-correction

Généré par `python -m evaluation.evaluate_auto_correction`. Ne pas modifier à la main.

## Justesse de chaque règle (jeu de conception)

| Règle | Incidents | Mesurés | Justes | Justesse | Automatique ? |
|---|---|---|---|---|---|
| doublon_copie | 137 | 137 | 137 | 100.0% | oui |
| devise_selon_pays | 103 | 103 | 103 | 100.0% | oui |
| montant_valeur_absolue | 56 | 56 | 56 | 100.0% | oui |
| referentiel_normalisation | 25 | 25 | 14 | 56.0% | non |
| referentiel_plus_proche | 16 | 16 | 5 | 31.2% | non |
| montant_estime | 109 | 47 | 1 | 2.1% | non |
| aucune_proposition | 69 | 0 | 0 | - | non |

## Jeu de conception : ce que devient chaque anomalie

| Méthode | Anomalies | Corrigées juste (auto) | Corrigées faux (auto) | Proposées au Data Steward | Laissées à un humain |
|---|---|---|---|---|---|
| A · règles sûres **(retenue)** | 515 | 296 (57%) | 0 | 0 | 219 |
| B · A + référentiel | 515 | 296 (57%) | 0 | 41 | 178 |
| C · B + estimation des montants | 515 | 296 (57%) | 0 | 150 | 69 |

Montants estimés (méthode C, 47 montants à zéro mesurables) : modèle MAE 158.94 €, RMSE 612.87 €, erreur relative médiane 43% ; référence médiane MAE 310.26 €, RMSE 1218.66 €.

## Jeu 2026 (vérification) : ce que devient chaque anomalie

| Méthode | Anomalies | Corrigées juste (auto) | Corrigées faux (auto) | Proposées au Data Steward | Laissées à un humain |
|---|---|---|---|---|---|
| A · règles sûres **(retenue)** | 504 | 284 (56%) | 0 | 0 | 220 |
| B · A + référentiel | 504 | 284 (56%) | 0 | 41 | 179 |
| C · B + estimation des montants | 504 | 284 (56%) | 0 | 149 | 71 |

Montants estimés (méthode C, 52 montants à zéro mesurables) : modèle MAE 77.26 €, RMSE 185.64 €, erreur relative médiane 39% ; référence médiane MAE 221.03 €, RMSE 832.35 €.
