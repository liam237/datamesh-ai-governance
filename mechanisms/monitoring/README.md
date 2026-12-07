# monitoring/ : dans la durée

| Fichier | Rôle |
|---|---|
| `drift.py` | **Mécanisme 2.** Dérives des données livrées : fenêtre de 7 jours comparée aux 28 jours précédents. Trois méthodes : A règles (volume, champs vides, PSI), B tests statistiques (KS, Poisson, correction de Bonferroni), C CUSUM. Deux niveaux d'alerte retenus : signal précoce (B) et alerte (A + calendrier commercial). |
| `storage_tiering.py` | **Mécanisme 10 (FinOps).** Le 1er de chaque mois, chaque table est rangée en stockage chaud, tiède ou froid (tarifs Scaleway réels). A : règle des 90 jours ; B : classifieur qui estime la probabilité qu'une table ne soit pas lue dans les 90 jours ; C : B + prudence calendaire, chaque passage en froid étant soumis au Data Owner. La simulation compte les économies, les frais de restauration et les erreurs graves (table froide relue). |

Mécanisme 10 : données de `data_generation/storage_usage.py` (40 tables, lectures 2024 à 2026), évaluation `evaluation/evaluate_storage.py` (figure 17), examen `--examen-2027`.

Évaluation : `evaluation/evaluate_drift.py` (dérives injectées), `final_exam_drift.py`, `online_retail_drift.py` (données réelles). Décisions et chiffres : journal de bord, étape 6a.
