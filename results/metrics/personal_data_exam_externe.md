# Mécanisme 4 : examen « externe »

| Système | Précision | Rappel | F1 | Tickets signalés |
|---|---|---|---|---|
| A · expressions simples (contrat) | 1.000 | 0.450 | 0.621 | 9 |
| B · expressions + clés de contrôle | 1.000 | 0.500 | 0.667 | 10 |
| B + C · annuaire des clients | 0.857 | 0.900 | 0.878 | 21 |
| B + D · spaCy | 0.905 | 0.950 | 0.927 | 21 |
| B + C · annuaire, filtre entreprises **(retenu)** | 0.947 | 0.900 | 0.923 | 19 |
| B + D · spaCy, filtres | 0.900 | 0.900 | 0.900 | 20 |
