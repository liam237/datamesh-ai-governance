# arrival/ : à l'arrivée des données

| Fichier | Rôle |
|---|---|
| `features.py` | Variables calculées pour chaque transaction (écart à l'habitude du client, rareté heure × canal, achats de l'heure précédente…). Liste figée le 22 novembre 2026, avant l'examen (étiquette git `variables-gelees`). |
| `anomaly_detection.py` | **Mécanisme 1.** Les modèles comparés : Z-score robuste, Mahalanobis robuste, Isolation Forest, LOF, One-Class SVM (non supervisés) ; HistGradientBoosting, XGBoost (supervisés). |
| `steward_loop.py` | **Mécanisme 1, version retenue.** La boucle avec le Data Steward : un modèle supervisé apprend de ses décisions, un « filet » non supervisé garde une part du budget de revue pour les anomalies inconnues. |
| `personal_data.py` | **Mécanisme 4.** Repérage des données personnelles dans les commentaires libres : expressions régulières avec clé de contrôle (IBAN, NIR), annuaire des clients filtré, spaCy en comparaison ; puis masquage. |

Décisions, chiffres et limites : journal de bord, étapes 5 à 5c. Évaluation : `evaluation/compare_anomaly_models.py`, `simulate_steward.py`, `evaluate_personal_data.py`, et les examens `final_exam_*.py`.
