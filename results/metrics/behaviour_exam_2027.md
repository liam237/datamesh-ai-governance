# Mécanisme 6 : examen unique sur le jeu 2027

| Méthode | Réglage | Scénarios détectés en 1 j | Détectés au total | Fausses alarmes / semaine | Sous le plafond |
|---|---|---|---|---|---|
| A · règles fixes **(retenue)** | hors heures ≥ 6, export ≥ 1e+06 lignes, refus ≥ 3 | 18 / 30 (60%) | 26 | 0.29 | oui |
| B · profil de chaque personne | score z > 20.0 | 4 / 30 (13%) | 4 | 1.52 | oui |
| C · Isolation Forest | 2.0% des journées | 14 / 30 (47%) | 19 | 4.78 | oui |

| Méthode | derive_lente | export_massif | horaires_inhabituels | produit_hors_habitudes | refus_repetes |
|---|---|---|---|---|---|
| A_regles | 20% | 0% | 50% | 80% | 100% |
| B_profil | 0% | 100% | 0% | 10% | 50% |
| C_isolation | 0% | 0% | 10% | 100% | 75% |
