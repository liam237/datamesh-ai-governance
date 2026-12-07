# Étape 8 : chaîne de bout en bout, jeu test

Généré par `python -m evaluation.end_to_end`. Ne pas modifier à la main.

Chiffre d'affaires de référence de l'année : 12 008 342 €

| Configuration | Écart moyen par case | Pire case | Cases fausses de plus de 1 % | Écart sur l'année |
|---|---|---|---|---|
| Sans contrôle | 620.91 € (1.973 %) | 64298.52 € (2025-09 / FR / Électronique) | 141 sur 340 | 34456.49 € (0.287 %) |
| Contrat seul | 499.92 € (1.614 %) | 32344.92 € (2025-09 / FR / Électronique) | 91 sur 300 | -33720.85 € (-0.281 %) |
| Chaîne complète, à la clôture | 275.9 € (1.178 %) | 5775.48 € (2025-11 / ES / Mode) | 64 sur 300 | 3078.38 € (0.026 %) |
| Chaîne complète, après retour des équipes | 194.67 € (0.77 %) | 2875.5 € (2025-01 / FR / Alimentation) | 47 sur 300 | 57438.48 € (0.478 %) |

D'où vient l'écart qui reste dans la chaîne complète (euros en trop, + ; en moins, −) :

| Famille | Euros | Ventes touchées |
|---|---|---|
| pic_client | +51884 | 101 |
| valeur_manquante | -15958 | 45 |
| montant_nul_ou_negatif | -14399 | 52 |
| valeur_hors_referentiel | -13826 | 53 |
| prix_unitaire_aberrant | -9711 | 101 |
| rafale_achats | +5087 | 51 |

Charge du responsable des données (chaîne complète) :

- lignes examinees : 1013
- lignes examinees par semaine : 19.1
- dont mises de cote par le contrat : 571
- dont envoyees par le mecanisme 1 : 442
- anomalies confirmees : 761
- corrigees automatiquement ou acceptees : 298
- renvoyees a l equipe productrice : 463
- relachees car justes : 0
- signalements du mecanisme 3 : 504
- propositions refusees par le responsable : 27

Temps de calcul : 10.8 s.
