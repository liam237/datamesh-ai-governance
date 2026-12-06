# consumption/ : à la consommation

| Fichier | Rôle |
|---|---|
| `access_control.py` | **Mécanisme 5.** Les droits sont lus dans la section `roles` des contrats ODCS ; comparaison avec les droits IAM réels (privilèges en trop) et décision d'accès : A contrat, B usage, C contrat + usage. Version retenue : A. |
| `behaviour.py` | **Mécanisme 6.** Analyse des comportements d'accès (UEBA) jour par jour : A règles, B profil de l'utilisateur, C Isolation Forest. Version retenue : A. Sujet sensible : la surveillance des salariés peut relever du haut risque au sens du règlement européen sur l'IA. |

Données : journaux d'accès simulés par `data_generation/access_logs.py`. Décisions et chiffres : journal de bord, étapes 6c et 7a.
