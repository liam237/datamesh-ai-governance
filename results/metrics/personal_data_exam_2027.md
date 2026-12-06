# Mécanisme 4 : examen « 2027 »

| Système | Précision | Rappel | F1 | Tickets signalés |
|---|---|---|---|---|
| A · expressions simples (contrat) | 1.000 | 0.594 | 0.745 | 282 |
| B · expressions + clés de contrôle | 1.000 | 0.594 | 0.745 | 282 |
| B + C · annuaire des clients | 0.880 | 1.000 | 0.936 | 540 |
| B + D · spaCy | 0.499 | 0.992 | 0.664 | 944 |
| B + C · annuaire, filtre entreprises **(retenu)** | 1.000 | 1.000 | 1.000 | 475 |
| B + D · spaCy, filtres | 1.000 | 0.973 | 0.986 | 462 |
