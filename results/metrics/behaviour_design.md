# Mécanisme 6 : comportements d'accès

Généré par `python -m evaluation.evaluate_behaviour`. Ne pas modifier à la main.

## Jeu de conception (réglage)

| Méthode | Réglage | Scénarios détectés en 1 j | Détectés au total | Fausses alarmes / semaine | Sous le plafond |
|---|---|---|---|---|---|
| A · règles fixes **(retenue)** | hors heures ≥ 6, export ≥ 1e+06 lignes, refus ≥ 3 | 13 / 30 (43%) | 21 | 0.35 | oui |
| B · profil de chaque personne | score z > 20.0 | 9 / 30 (30%) | 11 | 2.03 | oui |
| C · Isolation Forest | 2.0% des journées | 13 / 30 (43%) | 24 | 4.68 | oui |

Retenue : **A · règles fixes**.

## Jeu 2026 (vérification, réglages figés)

| Méthode | Réglage | Scénarios détectés en 1 j | Détectés au total | Fausses alarmes / semaine | Sous le plafond |
|---|---|---|---|---|---|
| A · règles fixes **(retenue)** | hors heures ≥ 6, export ≥ 1e+06 lignes, refus ≥ 3 | 18 / 30 (60%) | 25 | 0.35 | oui |
| B · profil de chaque personne | score z > 20.0 | 7 / 30 (23%) | 8 | 1.32 | oui |
| C · Isolation Forest | 2.0% des journées | 13 / 30 (43%) | 19 | 4.66 | oui |

Détection en 1 jour par scénario (jeu 2026) :

| Méthode | derive_lente | export_massif | horaires_inhabituels | produit_hors_habitudes | refus_repetes |
|---|---|---|---|---|---|
| A · règles fixes | 0% | 29% | 50% | 100% | 100% |
| B · profil de chaque personne | 0% | 43% | 0% | 0% | 67% |
| C · Isolation Forest | 0% | 0% | 0% | 88% | 100% |
