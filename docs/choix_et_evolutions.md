# Mes choix de départ et leurs évolutions

Dans ce document, je rassemble, pour tout le projet, ce que j'avais prévu au départ, ce qui s'est
passé, ce que j'ai fait finalement, et pourquoi. Il montre les obstacles que j'ai rencontrés et
la façon dont j'ai ajusté ma méthode. Le détail de chaque décision est daté dans mon journal de
bord ; les sources sont dans `docs/sources.md`.

La règle que j'ai suivie : quand un choix change, je garde l'ancien ici avec sa raison, et je ne
réécris pas les résultats déjà obtenus.

## Méthode générale

| Ce que j'avais prévu | Ce qui s'est passé | Ce que j'ai fait | Pourquoi |
|---|---|---|---|
| Deux jeux de données : conception et test. | À force de vérifications, les réglages choisis finissaient par « voir » le jeu de test. | Trois jeux : conception (réglages), développement (vérification), et un examen 2027 scellé, passé une seule fois, avec une famille d'anomalies inconnue. | Mesurer honnêtement ce que vaut un réglage sur des données jamais vues. |
| Évaluer les mécanismes sur les seules données simulées. | Mon but est de montrer que la démarche marchera sur des données d'entreprise. | Chaque fois que c'était possible, un essai sur des données réelles ou externes : 50 tickets que j'ai écrits moi-même, CDDB, Online Retail II. | Une étude de faisabilité doit se confronter au réel. |

## Mécanismes

| Mécanisme | Ce que j'avais prévu | Ce qui s'est passé | Ce que j'ai fait | Pourquoi |
|---|---|---|---|---|
| 1. Anomalies | Isolation Forest seul. | Je n'avais pas justifié ce choix : aucun autre modèle n'avait été comparé. Le critère que j'avais fixé d'avance (AUC-PR globale) s'est révélé mal posé. | J'ai comparé 7 modèles (dont XGBoost), puis construit une boucle en trois couches : règles, modèle supervisé appris des décisions du Data Steward, filet non supervisé. | Justifier chaque outil, et apprendre de l'humain plutôt que de le remplacer. |
| 4. Données personnelles | Le modèle neuronal GLiNER. | Ses poids sont hébergés sur Hugging Face, inaccessible depuis mon environnement de travail. | Expressions régulières avec clé de contrôle + annuaire des clients ; spaCy en comparaison. | Plus simple, explicable, et suffisant à l'examen. Mon critère « par ticket » s'est révélé trompeur sur les tickets externes : je mesure désormais par valeur. |
| 6. Comportements d'accès | Une validation possible sur un vrai jeu de journaux (Los Alamos, 2015). | Je me suis posé la question : « pourquoi se passer des données réelles ? ». | Journaux simulés seulement. | J'ai choisi d'écarter les données réelles pour ce mécanisme ; c'est une limite que je déclare. |
| 7. Documentation par modèle de langage | Mistral en local. | J'ai d'abord jugé le téléchargement de 5 Go trop lourd et je suis passé à l'API gratuite de Mistral (clé chiffrée avec SOPS et age) ; l'API a refusé (erreur 402, aucun budget). | Je suis revenu au local : Ministral 3 8B avec llama.cpp sur mon PC. | Aucune dépendance à un compte, rien ne sort de mon PC. Je n'ai pas eu le temps de faire la relecture humaine à l'aveugle : la grille reste un modèle de fiche, pas encore validé. |
| 8. Lignage | Un lignage table par table. | Mon schéma ne montrait pas tout, et en le reprenant j'ai trouvé trois trous réels (ancien contrat appliqué, dépendances indirectes absentes, sorties vers le Data Steward absentes). | Lignage colonne par colonne, dépendances directes et indirectes, figure épurée et version draw.io modifiable. | Un lignage incomplet donne une analyse d'impact fausse. |
| 10. FinOps | Prévoir le nombre de lectures de chaque table. | Ma prévision par modèle était moins bonne que la prévision naïve. | Un classifieur qui répond à la vraie question : « la table sera-t-elle lue dans 90 jours ? » ; le Data Owner valide chaque passage en froid. | C'est cette question qui décide ; l'humain connaît des calendriers que le modèle ne voit pas. |

## Déploiement (étape 8)

| Élément | Ce que j'avais prévu | Ce que j'ai fait | Pourquoi |
|---|---|---|---|
| Orchestrateur | Apache Airflow. | Mon lanceur Python (`pipeline/run_all.py`). | Airflow 3 était un bon choix : un projet de la fondation Apache, sans propriétaire unique, le standard du marché. Mais il est lourd (plusieurs services à installer et à faire tourner), et pour un POC j'ai préféré me simplifier la vie en limitant le nombre de technologies. Il reste l'alternative naturelle pour passer en production : chaque étape de mon lanceur deviendrait une tâche d'un DAG. |
| Stockage objet | MinIO. | Garage (Deuxfleurs, France, licence AGPL v3). | MinIO a abandonné sa version libre : plus de binaires en octobre 2025, maintenance en décembre 2025, dépôt archivé le 25 avril 2026. |
| Catalogue | OpenMetadata. | Optionnel. | Il est lourd (moteur de recherche embarqué), et je produis déjà le lignage et les fiches aux formats standard (OpenLineage, ODCS). |
| Base de données | PostgreSQL. | PostgreSQL. | Inchangé. |
