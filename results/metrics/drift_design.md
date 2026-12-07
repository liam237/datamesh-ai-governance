# Mécanisme 2 : détection des dérives, deux niveaux d'alerte

Généré par `python -m evaluation.evaluate_drift`. Ne pas modifier à la main.

Dérives à trouver : 51 en conception, 51 en 2026 (50 injectées + la dérive native de prix). Détection comptée si l'alerte porte sur le bon segment et le bon indicateur, dans les 7 jours.

## Niveau 1 · signal « à surveiller » (≤ 52 fausses alarmes / an)

### Jeu de conception (réglage)

| Variante | Réglage | Dérives détectées en 7 j | Délai médian (j) | Fausses alarmes / an | Sous le plafond | Temps (s) |
|---|---|---|---|---|---|---|
| A · règles du contrat | volume ±80%, vides +10%, ≥ 10 ventes | 8 / 51 (16%) | 6.5 | 39 | oui | 15.4 |
| A · règles du contrat + calendrier | volume ±80%, vides +5%, ≥ 10 ventes | 8 / 51 (16%) | 6.0 | 24 | oui | 15.4 |
| B · tests (PSI, KS, Poisson) **(retenue)** | PSI > 0.5, α = 0.01, ≥ 30 ventes | 9 / 51 (18%) | 4.0 | 50 | oui | 15.4 |
| B · tests (PSI, KS, Poisson) + calendrier | PSI > 0.5, α = 0.01, ≥ 30 ventes | 9 / 51 (18%) | 4.0 | 29 | oui | 15.4 |
| C · CUSUM | h = 12.0 | 9 / 51 (18%) | 6.0 | 45 | oui | 1.6 |
| C · CUSUM + calendrier | h = 12.0 | 8 / 51 (16%) | 5.0 | 18 | oui | 1.6 |

Choix : **B · tests (PSI, KS, Poisson)** (le plus de dérives détectées en 7 jours parmi les variantes à au plus 52 fausses alarmes par an).

### Jeu 2026 (vérification, réglages figés)

| Variante | Réglage | Dérives détectées en 7 j | Délai médian (j) | Fausses alarmes / an | Sous le plafond | Temps (s) |
|---|---|---|---|---|---|---|
| A · règles du contrat | volume ±80%, vides +10%, ≥ 10 ventes | 20 / 51 (39%) | 7.0 | 30 | oui | 16.1 |
| A · règles du contrat + calendrier | volume ±80%, vides +5%, ≥ 10 ventes | 16 / 51 (31%) | 4.0 | 24 | oui | 16.1 |
| B · tests (PSI, KS, Poisson) **(retenue)** | PSI > 0.5, α = 0.01, ≥ 30 ventes | 4 / 51 (8%) | 3.0 | 47 | oui | 16.1 |
| B · tests (PSI, KS, Poisson) + calendrier | PSI > 0.5, α = 0.01, ≥ 30 ventes | 4 / 51 (8%) | 3.0 | 28 | oui | 16.1 |
| C · CUSUM | h = 12.0 | 13 / 51 (25%) | 6.0 | 31 | oui | 1.4 |
| C · CUSUM + calendrier | h = 12.0 | 11 / 51 (22%) | 5.0 | 9 | oui | 1.4 |

Détection en 7 jours par type de dérive (jeu 2026) :

| Variante | canal | prix | vides | volume_baisse | volume_hausse |
|---|---|---|---|---|---|
| A · règles du contrat | 0% | 0% | 80% | 22% | 53% |
| A · règles du contrat + calendrier | 0% | 0% | 80% | 11% | 37% |
| B · tests (PSI, KS, Poisson) | 0% | 0% | 20% | 0% | 10% |
| B · tests (PSI, KS, Poisson) + calendrier | 0% | 0% | 20% | 0% | 10% |
| C · CUSUM | 33% | 0% | 30% | 0% | 42% |
| C · CUSUM + calendrier | 33% | 0% | 30% | 0% | 32% |

## Niveau 2 · alerte confirmée (≤ 12 fausses alarmes / an)

### Jeu de conception (réglage)

| Variante | Réglage | Dérives détectées en 7 j | Délai médian (j) | Fausses alarmes / an | Sous le plafond | Temps (s) |
|---|---|---|---|---|---|---|
| A · règles du contrat | volume ±50%, vides +5%, ≥ 30 ventes | 3 / 51 (6%) | 0.0 | 9 | oui | 15.4 |
| A · règles du contrat + calendrier **(retenue)** | volume ±120%, vides +5%, ≥ 10 ventes | 6 / 51 (12%) | 6.0 | 12 | oui | 15.4 |
| B · tests (PSI, KS, Poisson) | PSI > 2.0, α = 0.0001, ≥ 30 ventes | 2 / 51 (4%) | 4.5 | 15 | non | 15.4 |
| B · tests (PSI, KS, Poisson) + calendrier | PSI > 2.0, α = 0.0001, ≥ 30 ventes | 1 / 51 (2%) | 5.0 | 4 | oui | 15.4 |
| C · CUSUM | h = 20.0 | 6 / 51 (12%) | 6.0 | 12 | oui | 1.4 |
| C · CUSUM + calendrier | h = 20.0 | 6 / 51 (12%) | 6.0 | 3 | oui | 1.4 |

Choix : **A · règles du contrat + calendrier** (le plus de dérives détectées en 7 jours parmi les variantes à au plus 12 fausses alarmes par an).

### Jeu 2026 (vérification, réglages figés)

| Variante | Réglage | Dérives détectées en 7 j | Délai médian (j) | Fausses alarmes / an | Sous le plafond | Temps (s) |
|---|---|---|---|---|---|---|
| A · règles du contrat | volume ±50%, vides +5%, ≥ 30 ventes | 4 / 51 (8%) | 1.0 | 10 | oui | 18.0 |
| A · règles du contrat + calendrier **(retenue)** | volume ±120%, vides +5%, ≥ 10 ventes | 11 / 51 (22%) | 4.0 | 13 | non | 18.0 |
| B · tests (PSI, KS, Poisson) | PSI > 2.0, α = 0.0001, ≥ 30 ventes | 2 / 51 (4%) | 5.0 | 14 | non | 18.0 |
| B · tests (PSI, KS, Poisson) + calendrier | PSI > 2.0, α = 0.0001, ≥ 30 ventes | 2 / 51 (4%) | 5.0 | 3 | oui | 18.0 |
| C · CUSUM | h = 20.0 | 4 / 51 (8%) | 7.0 | 5 | oui | 1.9 |
| C · CUSUM + calendrier | h = 20.0 | 2 / 51 (4%) | 5.0 | 0 | oui | 1.9 |

Détection en 7 jours par type de dérive (jeu 2026) :

| Variante | canal | prix | vides | volume_baisse | volume_hausse |
|---|---|---|---|---|---|
| A · règles du contrat | 0% | 0% | 20% | 0% | 10% |
| A · règles du contrat + calendrier | 0% | 0% | 80% | 0% | 16% |
| B · tests (PSI, KS, Poisson) | 0% | 0% | 0% | 0% | 10% |
| B · tests (PSI, KS, Poisson) + calendrier | 0% | 0% | 0% | 0% | 10% |
| C · CUSUM | 0% | 0% | 20% | 0% | 10% |
| C · CUSUM + calendrier | 0% | 0% | 20% | 0% | 0% |

