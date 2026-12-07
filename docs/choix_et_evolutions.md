# Choix de départ et évolutions

Ce document rassemble, pour tout le projet, ce qui avait été prévu au départ, ce qui s'est
passé, ce qui a été fait finalement, et pourquoi. Il sert à montrer les obstacles rencontrés et
la façon dont la méthode s'est ajustée. Le détail de chaque décision est daté dans le journal de
bord (Claude Doc « Version novembre 2026 — Notes de travail ») ; les sources sont dans
`docs/sources.md`.

Règle suivie tout au long du projet : quand un choix change, l'ancien est gardé ici avec sa
raison, et les résultats déjà obtenus ne sont pas réécrits.

## Méthode générale

| Prévu au départ | Ce qui s'est passé | Choix final | Pourquoi |
|---|---|---|---|
| Deux jeux de données : conception et test. | Les réglages choisis sur le jeu de test commençaient à être « vus » à force de vérifications. | Trois jeux : conception (réglages), développement (vérification), examen 2027 scellé, passé une seule fois, avec une famille d'anomalies inconnue. | Mesurer honnêtement ce que vaut un réglage sur des données jamais vues. |
| Évaluer les mécanismes sur les seules données simulées. | Le but est de montrer que ça marchera sur des données d'entreprise. | Chaque fois que possible, un essai sur des données réelles ou externes : 50 tickets écrits par l'auteur, CDDB, Online Retail II. | Une étude de faisabilité doit se confronter au réel. |

## Mécanismes

| Mécanisme | Prévu au départ | Ce qui s'est passé | Choix final | Pourquoi |
|---|---|---|---|---|
| 1. Anomalies | Isolation Forest seul. | Choix non justifié : aucun autre modèle n'avait été comparé. Le critère fixé d'avance (AUC-PR globale) s'est révélé mal posé. | Comparaison de 7 modèles (dont XGBoost), puis une boucle en trois couches : règles, modèle supervisé appris des décisions du Data Steward, filet non supervisé. | Justifier chaque outil, et apprendre de l'humain plutôt que de le remplacer. |
| 4. Données personnelles | Modèle neuronal GLiNER. | Ses poids sont hébergés sur Hugging Face, inaccessible depuis l'environnement de travail. | Expressions régulières avec clé de contrôle + annuaire des clients ; spaCy en comparaison. | Plus simple, explicable, et suffisant sur l'examen. Le critère « par ticket » s'est révélé trompeur sur les tickets externes : on mesure par valeur. |
| 6. Comportements d'accès | Validation possible sur un vrai jeu de journaux (Los Alamos, 2015). | La question a été posée : « pourquoi se passer des données réelles ? ». | Journaux simulés seulement. | Décision de l'auteur d'écarter les données réelles pour ce mécanisme ; limite déclarée. |
| 7. Documentation par modèle de langage | Mistral en local. | Téléchargement de 5 Go jugé trop lourd ; passage à l'API gratuite de Mistral (clé chiffrée avec SOPS et age) ; l'API refuse (erreur 402, aucun budget). | Retour au local : Ministral 3 8B avec llama.cpp sur le PC de l'auteur. | Aucune dépendance à un compte, rien ne sort du PC. La relecture humaine à l'aveugle n'a pas été faite faute de temps : la grille reste un modèle non validé. |
| 8. Lignage | Lignage table par table. | Le schéma ne montrait pas tout, et l'examen a révélé trois trous réels (ancien contrat appliqué, dépendances indirectes absentes, sorties vers le Data Steward absentes). | Lignage colonne par colonne, dépendances directes et indirectes, figure épurée et version draw.io modifiable. | Un lignage incomplet donne une analyse d'impact fausse. |
| 10. FinOps | Prévoir le nombre de lectures de chaque table. | La prévision par modèle était moins bonne que la prévision naïve. | Un classifieur répond à la vraie question : « la table sera-t-elle lue dans 90 jours ? » ; le Data Owner valide chaque passage en froid. | C'est la question qui décide ; l'humain connaît les calendriers que le modèle ne voit pas. |

## Déploiement (étape 8)

| Élément | Prévu au départ | Choix final | Pourquoi |
|---|---|---|---|
| Orchestrateur | Apache Airflow. | Le lanceur Python du projet (`pipeline/run_all.py`). | Airflow 3 était un bon choix : projet de la fondation Apache, sans propriétaire unique, standard du marché. Mais il est lourd (plusieurs services à installer et à faire tourner). Pour un POC, l'auteur a préféré limiter le nombre de technologies. Airflow reste l'alternative naturelle pour passer en production : les étapes du lanceur deviendraient des tâches d'un DAG. |
| Stockage objet | MinIO. | Garage (Deuxfleurs, France, licence AGPL v3). | MinIO a abandonné sa version libre : plus de binaires en octobre 2025, maintenance en décembre 2025, dépôt archivé le 25 avril 2026. |
| Catalogue | OpenMetadata. | Optionnel. | Lourd (moteur de recherche embarqué) ; le lignage et les fiches sont déjà produits aux formats standard (OpenLineage, ODCS). |
| Base de données | PostgreSQL. | PostgreSQL. | Inchangé. |
