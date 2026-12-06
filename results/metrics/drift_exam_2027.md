# Mécanisme 2 : examen unique sur le jeu 2027

64 dérives à trouver (50 injectées, la dérive native de prix, les lots rejoués).

## Niveau 1 · signal « à surveiller » (≤ 52 fausses alarmes / an)

| Variante | Réglage | Dérives détectées en 7 j | Délai médian (j) | Fausses alarmes / an | Sous le plafond | Temps (s) |
|---|---|---|---|---|---|---|
| A · règles du contrat | volume ±80%, vides +10%, ≥ 10 ventes | 10 / 64 (16%) | 6.5 | 39 | oui | 17.0 |
| A · règles du contrat + calendrier | volume ±80%, vides +5%, ≥ 10 ventes | 5 / 64 (8%) | 10.0 | 16 | oui | 17.0 |
| B · tests (PSI, KS, Poisson) **(retenue)** | PSI > 0.5, α = 0.01, ≥ 30 ventes | 8 / 64 (12%) | 5.0 | 39 | oui | 17.0 |
| B · tests (PSI, KS, Poisson) + calendrier | PSI > 0.5, α = 0.01, ≥ 30 ventes | 7 / 64 (11%) | 5.0 | 22 | oui | 17.0 |
| C · CUSUM | h = 12.0 | 8 / 64 (12%) | 8.0 | 34 | oui | 1.3 |
| C · CUSUM + calendrier | h = 12.0 | 6 / 64 (9%) | 7.0 | 14 | oui | 1.3 |

Retenue (B · tests (PSI, KS, Poisson)), détection en 7 jours par type : canal 30%, prix 0%, vides 0%, volume_baisse 20%, volume_hausse 11%

## Niveau 2 · alerte confirmée (≤ 12 fausses alarmes / an)

| Variante | Réglage | Dérives détectées en 7 j | Délai médian (j) | Fausses alarmes / an | Sous le plafond | Temps (s) |
|---|---|---|---|---|---|---|
| A · règles du contrat | volume ±50%, vides +5%, ≥ 30 ventes | 5 / 64 (8%) | 6.0 | 11 | oui | 14.5 |
| A · règles du contrat + calendrier **(retenue)** | volume ±120%, vides +5%, ≥ 10 ventes | 4 / 64 (6%) | 6.0 | 8 | oui | 14.5 |
| B · tests (PSI, KS, Poisson) | PSI > 2.0, α = 0.0001, ≥ 30 ventes | 4 / 64 (6%) | 6.0 | 17 | non | 14.5 |
| B · tests (PSI, KS, Poisson) + calendrier | PSI > 2.0, α = 0.0001, ≥ 30 ventes | 3 / 64 (5%) | 8.0 | 4 | oui | 14.5 |
| C · CUSUM | h = 20.0 | 6 / 64 (9%) | 6.0 | 12 | oui | 1.4 |
| C · CUSUM + calendrier | h = 20.0 | 2 / 64 (3%) | 9.0 | 3 | oui | 1.4 |

Retenue (A · règles du contrat + calendrier), détection en 7 jours par type : canal 0%, prix 0%, vides 50%, volume_baisse 0%, volume_hausse 4%

