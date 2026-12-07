# Étape 9 : mon bilan de faisabilité

Ce bilan répond à la problématique de mon mémoire, sans la modifier : il montre, mécanisme par
mécanisme, ce que mon prototype prouve et ce qu'il ne prouve pas encore.

Tous les chiffres viennent du jeu 2027, que j'ai gardé fermé jusqu'à la fin et lancé une seule
fois, avec des réglages figés avant. Les détails sont dans `results/metrics/*_exam*.md`.

## Ma grille, mécanisme par mécanisme

Verdict : **Oui** = l'IA fait le gros du travail, l'humain valide peu ; **Oui, avec un humain** =
utile seulement si une personne tranche ; **Limité** = le résultat ne suffit pas encore.

| Mécanisme | Ce qu'il fait | Résultat à l'examen 2027 | Verdict |
|---|---|---|---|
| 1 · Repérer les ventes bizarres | règles + IA qui apprend des décisions du responsable + filet | anomalies trouvées : 79 % contre 71 % pour l'expert seul ; 1 048 lignes à regarder dans l'année (environ 20 par semaine) ; les « pics client » passent presque tous | Oui, avec un humain |
| 2 · Voir les données changer (dérives) | tests statistiques, deux niveaux d'alerte | 8 dérives sur 64 vues en 7 jours au niveau « à surveiller » ; 4 sur 64 en alerte confirmée | Limité |
| 3 · Corriger tout seul ce qui est sûr | règles sûres uniquement | 57 % des erreurs corrigées, 0 correction fausse | Oui |
| 4 · Trouver les données personnelles | expressions + annuaire des clients | précision 1,00, rappel 1,00 sur les tickets simulés ; sur mes 50 messages écrits à la main, 19 valeurs sur 25 masquées (des prénoms absents de l'annuaire passent) | Oui, avec relecture |
| 5 · Donner les bons droits d'accès | droits tirés des contrats | 47 droits en trop repérés ; 0,21 % d'accès légitimes bloqués | Oui, avec un humain |
| 6 · Repérer les accès suspects | règles fixes | 60 % des scénarios vus en 1 jour ; 0,29 fausse alarme par semaine ; les exports massifs passent | Oui, avec un humain |
| 7 · Écrire les notices des tables | petite IA locale + vérificateur de faits + relecture | 1 erreur sur 47 sans vérificateur, 0 avec ; relecture humaine à l'aveugle non faite (faute de temps) | Oui, avec un humain |
| 8 · Suivre le chemin des données (lignage) | lecture automatique du SQL, format OpenLineage | chiffres recalculés à l'euro près ; analyse d'impact sur deux niveaux | Oui |
| 9 · Fusionner les clients en double | méthode Fellegi-Sunter, sans étiquettes | précision 1,00, rappel 0,95 ; 0 homonyme fusionné ; mais sur la vraie base de disques CDDB, précision de 5 % seulement | Oui sur des fiches propres, limité ailleurs |
| 10 · Ranger les fichiers peu lus (FinOps) | classifieur + prudence calendrier + propriétaire | 19,2 % d'économie de stockage, 1 erreur grave en deux ans | Oui, avec un humain |

## Tous ensemble (étape 8)

| Façon de publier | Cases du chiffre d'affaires fausses de plus de 1 % |
|---|---|
| Sans contrôle | 47 % |
| Contrat seul | 37 % |
| Chaîne complète, à la clôture | 28 % (40 % de cases fausses en moins) |
| Chaîne complète, après retour des équipes | 21 % |

## Ma réponse

**Oui, c'est faisable, mais pas sans humain et pas partout.**
- **9 mécanismes sur 10 atteignent un niveau exploitable sur mes données simulées, dont 6 seulement avec un humain qui valide.** Les essais sur des données réelles montrent qu'un réglage ne se transpose pas tout seul d'un domaine à l'autre (mécanismes 4 et 9). La charge humaine reste raisonnable : environ 20 lignes par semaine, plus quelques revues ponctuelles. Pour les mécanismes 4, 5 et 6, ce sont des règles explicites qui ont été retenues, pas un modèle d'IA.
- **La chaîne complète réduit nettement les erreurs : 40 % de cases fausses en moins le jour de la clôture, plus de la moitié une fois les corrections revenues.** Il reste quand même une case fausse sur cinq dans le tableau de la Finance.
- **Les limites que j'assume :**
  - les dérives lentes sont mal vues (mécanisme 2) ;
  - les erreurs « plausibles » passent : pics client, lots envoyés deux fois ;
  - toutes mes données sont simulées, à part deux jeux publics (Online Retail II et CDDB) ;
  - la relecture humaine des notices n'a pas été faite.
- **La suite logique :** essayer la chaîne sur de vraies données d'une équipe, avec de vrais responsables.
