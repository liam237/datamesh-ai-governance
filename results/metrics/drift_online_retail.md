# Mécanisme 2 : essai sur Online Retail II (données réelles)

1011572 lignes vendues, 5 pays (EIRE, France, Germany, Netherlands, United Kingdom), 2.0 ans, 30 dérives injectées.

| Prix suivi | Méthode et réglage | Détectées en 7 j | Dont prix | Fausses alarmes / an |
|---|---|---|---|---|
| brut | A · volume ±80%, vides +10%, ≥ 10 | 12 / 30 (40%) | 0% | 42.6 |
| brut | A · volume ±80%, vides +5%, ≥ 10 | 12 / 30 (40%) | 0% | 43.6 |
| brut | A · volume ±50%, vides +5%, ≥ 30 | 8 / 30 (27%) | 0% | 36.6 |
| brut | A · volume ±120%, vides +5%, ≥ 10 | 10 / 30 (33%) | 0% | 31.2 |
| brut | B · PSI > 0.5, α = 0.01, ≥ 30 | 6 / 30 (20%) | 29% | 49.0 |
| brut | B · PSI > 2.0, α = 0.0001, ≥ 30 | 5 / 30 (17%) | 29% | 38.1 |
| brut | C · h = 12.0 | 2 / 30 (7%) | 0% | 4.0 |
| brut | C · h = 20.0 | 1 / 30 (3%) | 0% | 1.5 |
| par produit | A · volume ±80%, vides +10%, ≥ 10 | 12 / 30 (40%) | 0% | 42.6 |
| par produit | A · volume ±80%, vides +5%, ≥ 10 | 12 / 30 (40%) | 0% | 43.6 |
| par produit | A · volume ±50%, vides +5%, ≥ 30 | 8 / 30 (27%) | 0% | 36.6 |
| par produit | A · volume ±120%, vides +5%, ≥ 10 | 10 / 30 (33%) | 0% | 31.2 |
| par produit | B · PSI > 0.5, α = 0.01, ≥ 30 | 9 / 30 (30%) | 71% | 31.7 |
| par produit | B · PSI > 2.0, α = 0.0001, ≥ 30 | 8 / 30 (27%) | 71% | 35.6 |
| par produit | C · h = 12.0 | 3 / 30 (10%) | 14% | 3.5 |
| par produit | C · h = 20.0 | 1 / 30 (3%) | 0% | 1.5 |
