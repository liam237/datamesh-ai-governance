# Mécanisme 4 : repérage des données personnelles

Généré par `python -m evaluation.evaluate_personal_data`. Ne pas modifier à la main.

## Jeu de conception (réglage)

| Système | Précision | Rappel | F1 | Tickets signalés | Pièges signalés | Temps (s) |
|---|---|---|---|---|---|---|
| A · expressions simples (contrat) | 1.000 | 0.592 | 0.744 | 276 | 0 / 366 | 0.02 |
| B · expressions + clés de contrôle | 1.000 | 0.592 | 0.744 | 276 | 0 / 366 | 0.02 |
| B + C · annuaire des clients | 0.894 | 1.000 | 0.944 | 521 | 55 / 366 | 0.04 |
| B + D · spaCy | 0.504 | 0.987 | 0.668 | 912 | 102 / 366 | 3.43 |
| B + C · annuaire, filtre entreprises | 1.000 | 1.000 | 1.000 | 466 | 0 / 366 | 0.04 |
| B + D · spaCy, filtres | 1.000 | 0.976 | 0.988 | 455 | 0 / 366 | 3.49 |

| Type | A · expressions simples (contrat) | B · expressions + clés de contrôle | B + C · annuaire des clients | B + D · spaCy | B + C · annuaire, filtre entreprises | B + D · spaCy, filtres |
|---|---|---|---|---|---|---|
| email | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| telephone | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| iban | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| numero_securite_sociale | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| nom_personne | 0.00 | 0.00 | 1.00 | 0.96 | 1.00 | 0.93 |
| adresse | 0.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Jeu 2026 (vérification)

| Système | Précision | Rappel | F1 | Tickets signalés | Pièges signalés | Temps (s) |
|---|---|---|---|---|---|---|
| A · expressions simples (contrat) | 1.000 | 0.559 | 0.718 | 254 | 0 / 315 | 0.01 |
| B · expressions + clés de contrôle | 1.000 | 0.559 | 0.718 | 254 | 0 / 315 | 0.02 |
| B + C · annuaire des clients | 0.910 | 1.000 | 0.953 | 499 | 45 / 315 | 0.04 |
| B + D · spaCy | 0.520 | 0.993 | 0.683 | 867 | 87 / 315 | 3.15 |
| B + C · annuaire, filtre entreprises | 1.000 | 1.000 | 1.000 | 454 | 0 / 315 | 0.04 |
| B + D · spaCy, filtres | 1.000 | 0.980 | 0.990 | 445 | 0 / 315 | 3.53 |

| Type | A · expressions simples (contrat) | B · expressions + clés de contrôle | B + C · annuaire des clients | B + D · spaCy | B + C · annuaire, filtre entreprises | B + D · spaCy, filtres |
|---|---|---|---|---|---|---|
| email | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| telephone | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| iban | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| numero_securite_sociale | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| nom_personne | 0.00 | 0.00 | 1.00 | 0.98 | 1.00 | 0.94 |
| adresse | 0.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Choix (règle fixée à l'avance)

- Gagnant : **B + C · annuaire, filtre entreprises** (meilleur rappel parmi les systèmes à au moins 90 % de précision).
