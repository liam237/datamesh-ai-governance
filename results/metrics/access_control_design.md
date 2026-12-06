# Mécanisme 5 : contrôle d'accès dérivé des contrats

Généré par `python -m evaluation.evaluate_access_control`. Ne pas modifier à la main.

Privilèges en trop dans l'annuaire : 47 sur 149 droits accordés, dont 10 sur des données personnelles (finance → catalogue.produits, finance → service_client.tickets, ventes → finance.reporting, service_client → ventes.transactions, dpd → catalogue.produits, dpd → finance.reporting, dpd → service_client.clients_finance, dpd → ventes.transactions).

## Jeu de conception

| Méthode | Accès légitimes bloqués à tort | Accès des scénarios bloqués | Dont bloqués en plus de l'annuaire actuel |
|---|---|---|---|
| A · contrat seul **(retenue)** | 257 / 121085 (0.21%) | 384 / 531 (72%) | 120 |
| B · usage seul (90 jours) | 42 / 121085 (0.03%) | 333 / 531 (63%) | 5 |
| C · contrat + usage régulier validé | 247 / 121085 (0.20%) | 339 / 531 (64%) | 75 |

| Méthode | derive_lente | export_massif | horaires_inhabituels | produit_hors_habitudes | refus_repetes |
|---|---|---|---|---|---|
| A · contrat seul | 87% | 0% | 0% | 90% | 84% |
| B · usage seul (90 jours) | 57% | 0% | 0% | 60% | 100% |
| C · contrat + usage régulier validé | 70% | 0% | 0% | 90% | 84% |

## Jeu 2026 (vérification)

| Méthode | Accès légitimes bloqués à tort | Accès des scénarios bloqués | Dont bloqués en plus de l'annuaire actuel |
|---|---|---|---|
| A · contrat seul **(retenue)** | 252 / 121317 (0.21%) | 322 / 450 (72%) | 120 |
| B · usage seul (90 jours) | 36 / 121317 (0.03%) | 247 / 450 (55%) | 0 |
| C · contrat + usage régulier validé | 245 / 121317 (0.20%) | 276 / 450 (61%) | 74 |

| Méthode | derive_lente | export_massif | horaires_inhabituels | produit_hors_habitudes | refus_repetes |
|---|---|---|---|---|---|
| A · contrat seul | 86% | 0% | 0% | 89% | 91% |
| B · usage seul (90 jours) | 54% | 0% | 0% | 79% | 100% |
| C · contrat + usage régulier validé | 66% | 0% | 0% | 89% | 91% |
