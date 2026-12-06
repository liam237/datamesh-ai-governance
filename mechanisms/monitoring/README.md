# monitoring/ : dans la durée

| Fichier | Rôle |
|---|---|
| `drift.py` | **Mécanisme 2.** Dérives des données livrées : fenêtre de 7 jours comparée aux 28 jours précédents. Trois méthodes : A règles (volume, champs vides, PSI), B tests statistiques (KS, Poisson, correction de Bonferroni), C CUSUM. Deux niveaux d'alerte retenus : signal précoce (B) et alerte (A + calendrier commercial). |

Le **mécanisme 10** (FinOps) viendra ici.

Évaluation : `evaluation/evaluate_drift.py` (dérives injectées), `final_exam_drift.py`, `online_retail_drift.py` (données réelles). Décisions et chiffres : journal de bord, étape 6a.
