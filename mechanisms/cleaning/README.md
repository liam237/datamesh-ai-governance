# cleaning/ : au nettoyage

| Fichier | Rôle |
|---|---|
| `auto_correction.py` | **Mécanisme 3.** Pour chaque ligne signalée : diagnostic, proposition de correction, statut (`corrige_provisoire`, `propose_au_data_steward`, `a_traiter_par_un_humain`). Seules les règles sûres (≥ 99 % d'exactitude) corrigent seules ; l'incident est signalé au Data Steward et au domaine producteur, et la valeur d'origine est gardée. |
| `entity_resolution.py` | **Mécanisme 9.** Doublons de clients : paires candidates (voisinage trié + blocs), comparaison champ par champ, puis trois méthodes : règles, Fellegi-Sunter (ECM), apprentissage supervisé. |

Décisions, chiffres et limites : journal de bord, étapes 5d et 6b. Évaluation : `evaluation/evaluate_auto_correction.py`, `evaluate_entity_resolution.py` et les examens `final_exam_*.py` (dont CDDB et Online Retail II).
