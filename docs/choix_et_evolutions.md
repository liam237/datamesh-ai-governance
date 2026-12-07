# Mes choix de départ et leurs évolutions

Dans ce document, je raconte, pour tout le projet, ce que j'avais prévu au départ, ce qui s'est
passé, ce que j'ai fait finalement, et pourquoi. Il montre les obstacles que j'ai rencontrés et la
façon dont j'ai ajusté ma méthode. Les mots techniques sont expliqués dans `docs/lexique.md` ; le
détail de chaque décision est daté dans mon journal de bord, et les sources sont dans
`docs/sources.md`.

Ma règle : quand je change d'avis, je garde ici l'ancien choix et sa raison, et je ne réécris pas
les résultats déjà obtenus.

## Ma méthode générale

| Ce que j'avais prévu | Ce qui s'est passé | Ce que j'ai fait | Pourquoi |
|---|---|---|---|
| Deux jeux de données : un pour régler, un pour tester. | À force de vérifier sur le même jeu de test, mes réglages finissaient par s'y adapter, comme un élève qui connaît déjà les questions. | Trois jeux : un pour régler, un pour vérifier, et un examen final de 2027, gardé sous scellé et passé une seule fois, avec un type d'erreur que je n'avais jamais montré. | Savoir honnêtement ce que vaut un réglage sur des données jamais vues. |
| Tester seulement sur des données que j'ai fabriquées. | Mon but est de montrer que ça marchera dans une vraie entreprise. | Dès que possible, un essai sur des données que je n'ai pas fabriquées : 50 messages clients écrits à la main, une vraie liste de disques (CDDB), les vraies ventes d'un commerce anglais (Online Retail II). | Une étude de faisabilité doit se confronter au réel. |

## Les mécanismes

| Mécanisme | Ce que j'avais prévu | Ce qui s'est passé | Ce que j'ai fait | Pourquoi |
|---|---|---|---|---|
| 1. Repérer les ventes bizarres | Un seul modèle d'IA, Isolation Forest. | Je ne l'avais comparé à aucun autre, et la note que j'avais choisie pour juger s'est révélée mal adaptée. | J'ai comparé 7 modèles, puis construit un dispositif en trois couches : des règles, une IA qui apprend des décisions du responsable des données, et un filet pour les cas jamais vus. | Justifier chaque outil, et apprendre de l'humain plutôt que de le remplacer. |
| 4. Cacher les informations personnelles | Une IA spécialisée, GLiNER. | Elle se télécharge depuis un site qui m'était inaccessible. | Des règles qui reconnaissent les numéros (avec leur clé de contrôle) et les noms de la liste des clients ; une autre IA, spaCy, en comparaison. | Plus simple, plus facile à expliquer, et suffisant à l'examen. J'ai aussi appris qu'il faut compter les informations cachées une par une, et non message par message. |
| 6. Repérer les comportements inhabituels | Un test possible sur de vrais journaux de connexion (Los Alamos, 2015). | Je me suis demandé s'il fallait se passer des données réelles. | Uniquement des journaux fabriqués. | J'ai choisi d'écarter les données réelles pour ce mécanisme ; c'est une limite que j'assume. |
| 7. Écrire les notices des tableaux | Une IA de Mistral sur mon ordinateur. | Le téléchargement de 5 Go m'a d'abord paru trop lourd ; je suis passé par le service en ligne gratuit de Mistral, qui a refusé (pas de budget sur mon compte). | Je suis revenu à l'IA sur mon ordinateur (Ministral 3, avec llama.cpp). | Aucun compte nécessaire, rien ne sort de mon ordinateur. Je n'ai pas eu le temps de faire la relecture humaine prévue : la grille reste un modèle, pas encore utilisé. |
| 8. Garder la trace de chaque chiffre | Une trace tableau par tableau. | Mon schéma ne montrait pas tout, et en le reprenant j'ai trouvé trois vrais oublis (une ancienne version du contrat utilisée, des liens entre colonnes absents, des données envoyées au responsable non tracées). | Une trace colonne par colonne, un schéma épuré et modifiable. | Une trace incomplète donne de fausses réponses quand on se demande ce qu'un changement va casser. |
| 10. Ranger les données pour payer moins | Prévoir combien de fois chaque tableau serait lu. | Mon IA prévoyait moins bien que la méthode la plus simple : « autant que les trois derniers mois ». | Une IA qui répond seulement à la vraie question : « ce tableau sera-t-il lu dans les trois prochains mois, oui ou non ? » ; le propriétaire valide avant tout rangement « à la cave ». | C'est cette question qui décide ; et le propriétaire connaît des rendez-vous (audits, contrôles) que l'IA ne voit pas. |

## Les outils pour tout faire tourner (étape 8)

| Rôle | Ce que j'avais prévu | Ce que j'ai fait | Pourquoi |
|---|---|---|---|
| Lancer les étapes dans l'ordre | Un « chef d'orchestre » professionnel, Apache Airflow. | Mon propre programme principal en Python. | Airflow est un bon choix : gratuit, sans entreprise propriétaire, très utilisé. Mais il est lourd à installer et à faire tourner. Pour un prototype, j'ai préféré me simplifier la vie avec peu d'outils. Il reste la bonne option pour passer en entreprise : chaque étape de mon programme y deviendrait une tâche. |
| Ranger les fichiers | L'entrepôt de fichiers MinIO. | Garage, un logiciel français gratuit. | Les créateurs de MinIO ont abandonné sa version gratuite (projet fermé le 25 avril 2026). |
| Catalogue en ligne des données | OpenMetadata. | Pas installé (option). | Il est lourd, et mes notices et mes traces existent déjà dans des formats reconnus. |
| Base de données | PostgreSQL. | PostgreSQL. | Inchangé. |
