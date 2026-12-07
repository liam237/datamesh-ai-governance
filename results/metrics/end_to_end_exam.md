# Étape 8 : chaîne de bout en bout, jeu examen

Généré par `python -m evaluation.end_to_end`. Ne pas modifier à la main.

Chiffre d'affaires de référence de l'année : 12 076 680 €

| Configuration | Écart moyen par case | Pire case | Cases fausses de plus de 1 % | Écart sur l'année |
|---|---|---|---|---|
| Sans contrôle | 566.65 € (1.97 %) | 9151.89 € (2025-05 / BE / Électronique) | 162 sur 344 | 144637.91 € (1.198 %) |
| Contrat seul | 593.95 € (1.873 %) | 19414.83 € (2025-06 / DE / Électronique) | 112 sur 300 | -36392.89 € (-0.301 %) |
| Chaîne complète, à la clôture | 420.35 € (1.299 %) | 19414.83 € (2025-06 / DE / Électronique) | 84 sur 300 | 1288.04 € (0.011 %) |
| Chaîne complète, après retour des équipes | 257.57 € (0.927 %) | 4916.46 € (2025-08 / FR / Électronique) | 63 sur 300 | 77272.36 € (0.64 %) |

D'où vient l'écart qui reste dans la chaîne complète (euros en trop, + ; en moins, −) :

| Famille | Euros | Ventes touchées |
|---|---|---|
| pic_client | +55728 | 104 |
| valeur_manquante | -39125 | 44 |
| montant_nul_ou_negatif | -18866 | 51 |
| rejeu_lot | +16114 | 47 |
| valeur_hors_referentiel | -9420 | 50 |
| prix_unitaire_aberrant | -8135 | 104 |
| rafale_achats | +4918 | 53 |
| doublon_approche | +74 | 2 |

Charge du responsable des données (chaîne complète) :

- lignes examinees : 1048
- lignes examinees par semaine : 19.8
- dont mises de cote par le contrat : 591
- dont envoyees par le mecanisme 1 : 457
- anomalies confirmees : 782
- corrigees automatiquement ou acceptees : 316
- renvoyees a l equipe productrice : 466
- relachees car justes : 0
- signalements du mecanisme 3 : 521
- propositions refusees par le responsable : 21

Charge des autres mécanismes (lue dans leurs résultats d'examen) :

- mecanisme 6 journees signalees par an : 56
- mecanisme 5 droits en trop a revoir : 47
- mecanisme 5 acces legitimes bloques par an : 250
- mecanisme 9 paires de doublons a confirmer : 57
- mecanisme 10 propositions par mois : 9.9
- mecanisme 7 notices a relire : 11

Temps de calcul : 43.0 s.
