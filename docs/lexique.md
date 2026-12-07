# Lexique : les mots de mon projet, expliqués simplement

J'ai écrit ce lexique pour qu'on puisse suivre mon travail sans rien connaître aux données.
Chaque mot technique y est expliqué en une ou deux phrases, souvent avec une image du quotidien.

## L'organisation des données

| Mot | En clair |
|---|---|
| **Donnée** | Une information enregistrée : une vente, un nom de client, une date. |
| **Data Mesh** (maillage de données) | Une façon d'organiser une entreprise : chaque équipe (les Ventes, le Service client…) est responsable de ses propres données et les met à disposition des autres, comme chaque rayon d'un supermarché gère ses produits. |
| **Domaine** | Une équipe métier qui produit des données : ici les Ventes et le Service client. |
| **Produit de données** | Des données préparées et vérifiées par une équipe pour que d'autres puissent s'en servir, comme un plat préparé prêt à être servi. |
| **Gouvernance** | L'ensemble des règles qui disent qui a le droit de faire quoi avec les données, et comment on s'assure qu'elles sont justes. |
| **Gouvernance fédérée** | Des règles communes à toute l'entreprise, mais appliquées par chaque équipe chez elle, comme les règles du code de la route appliquées dans chaque ville. |
| **Contrat de données** (format ODCS) | Un document écrit entre l'équipe qui fournit des données et celle qui les utilise : ce qui est livré, quand, avec quelles règles de qualité. ODCS est le nom d'un format standard pour l'écrire. |
| **Mécanisme** | Un des dix contrôles automatiques de mon projet. Chacun surveille un risque précis. |

## Les personnes

| Mot | En clair |
|---|---|
| **Responsable des données** (Data Steward) | La personne qui veille à la qualité des données d'une équipe : elle vérifie les cas douteux et décide. |
| **Propriétaire de la donnée** (Data Owner) | La personne qui décide de ce qu'on fait d'une donnée : qui peut la lire, où on la range. |
| **Délégué à la protection des données** (DPD) | La personne qui veille au respect de la loi sur les données personnelles. |
| **Humain dans la boucle** | Le principe de mon projet : la machine propose, une personne décide. |

## La loi

| Mot | En clair |
|---|---|
| **Donnée personnelle** | Toute information qui permet de reconnaître quelqu'un : nom, téléphone, e-mail, numéro de compte. |
| **RGPD** | La loi européenne qui protège les données personnelles. |
| **Minimisation** | Une règle du RGPD : ne transmettre que les informations vraiment nécessaires. La Finance n'a pas besoin du nom des clients, elle ne le reçoit pas. |
| **Masquer** | Remplacer une information personnelle par des étoiles ou une étiquette, pour qu'on ne puisse plus la lire. |
| **Règlement européen sur l'IA** (AI Act) | La loi européenne qui encadre l'usage de l'intelligence artificielle, plus sévère quand elle concerne des personnes (par exemple surveiller des salariés). |

## Les contrôles et leurs résultats

| Mot | En clair |
|---|---|
| **Anomalie** | Une donnée bizarre ou fausse : une vente à un prix absurde, un montant vide, une vente enregistrée deux fois. |
| **Quarantaine** | L'endroit où l'on met de côté les lignes douteuses, le temps qu'une personne les vérifie. |
| **Doublon** (résolution d'entités) | Une même personne enregistrée deux fois sous des formes un peu différentes, par exemple avec une faute de frappe. |
| **Dérive** | Un changement anormal qui s'installe dans le temps : les prix qui montent d'un coup dans un rayon, des champs qui se vident. |
| **Traçabilité** (lignage) | Savoir d'où vient chaque chiffre et par où il est passé, comme la traçabilité d'un produit alimentaire. OpenLineage est un format standard pour l'écrire. |
| **Notice** (fiche de catalogue) | Un petit texte qui explique ce que contient un tableau de données et à quoi il sert. |
| **FinOps** | Surveiller et réduire ce que coûte l'informatique quand on la paie à l'usage, comme surveiller sa facture d'électricité. |
| **Rangement rapide, moyen, lent** (stockage chaud, tiède, froid) | Les données lues souvent sont rangées là où l'on y accède vite, mais c'est cher ; celles qu'on ne lit presque plus vont dans un rangement lent et bon marché, comme une cave. |
| **Fausse alerte** | La machine signale un problème qui n'en est pas un. |
| **Erreur grave** (mécanisme 10) | Une table rangée « à la cave » alors que quelqu'un en avait encore besoin. |

## L'intelligence artificielle

| Mot | En clair |
|---|---|
| **IA, modèle** | Un programme qui a appris à partir d'exemples, au lieu de suivre seulement des règles écrites à la main. |
| **Apprentissage supervisé** | Le modèle apprend à partir d'exemples dont on connaît la bonne réponse (« ceci est une anomalie, ceci ne l'est pas »). |
| **Apprentissage non supervisé** | Le modèle repère ce qui est inhabituel sans qu'on lui ait montré de bonnes réponses. |
| **Isolation Forest, XGBoost, HistGradientBoosting** | Des noms de modèles d'IA que j'ai comparés pour repérer les anomalies. |
| **Modèle de langage** | Une IA qui sait lire et écrire du texte, comme celles des assistants conversationnels. |
| **Ministral 3** | Un petit modèle de langage français (entreprise Mistral AI), libre et gratuit, que je fais tourner sur mon ordinateur. |
| **llama.cpp** | Le logiciel gratuit qui fait tourner ce modèle sur un ordinateur ordinaire. |
| **Invention** (hallucination) | Quand une IA écrit quelque chose de faux avec assurance, par exemple un chiffre qui n'existe pas. |

## Mesurer et vérifier

| Mot | En clair |
|---|---|
| **Jeu de données** | Un ensemble de données sur lequel on teste. J'en ai trois, comme pour un étudiant : un pour apprendre (conception), un pour s'entraîner (développement), un examen final passé une seule fois (2027). |
| **Données simulées** | Des données fabriquées par un programme qui imite une vraie entreprise. Avantage : on connaît toutes les bonnes réponses. |
| **Vérité terrain** | La liste des bonnes réponses, cachée aux mécanismes, qui sert à les noter. |
| **Données réelles ou externes** | Des données que je n'ai pas fabriquées : de vraies ventes d'un commerce anglais (Online Retail II), une liste réelle de disques (CDDB), des messages clients que j'ai écrits moi-même. |
| **Précision** | Sur ce que la machine signale, la part qui était vraiment un problème. |
| **Rappel** | Sur tous les vrais problèmes, la part que la machine a trouvée. |
| **AUC** | Une note entre 0,5 (la machine répond au hasard) et 1 (elle ne se trompe jamais) qui dit si elle sait distinguer le normal de l'anormal. |
| **MAE** | L'erreur moyenne d'une prévision : de combien on se trompe en moyenne. |
| **Seuil** | Le réglage qui décide à partir de quand la machine donne l'alerte. |
| **POC** (preuve de concept) | Un prototype qui montre qu'une idée est faisable, avant de la construire en vrai. |
| **Pilote** | L'étape suivante : essayer en vrai, dans une entreprise, à petite échelle. |

## Les outils techniques

| Mot | En clair |
|---|---|
| **Python** | Le langage de programmation dans lequel j'ai écrit tout le projet. |
| **Programme principal** (lanceur) | Mon programme qui lance les dix mécanismes dans l'ordre, en une seule commande. |
| **Orchestrateur** (Apache Airflow) | Un logiciel de « chef d'orchestre » qui lance des tâches dans l'ordre et à l'heure. Très utilisé en entreprise ; trop lourd pour mon prototype. |
| **Base de données** (PostgreSQL) | Un logiciel qui range des informations en tableaux et les retrouve vite. |
| **Entrepôt de fichiers** (stockage objet : Garage, MinIO, Scaleway) | Un grand espace de rangement pour des fichiers. Garage est un logiciel français gratuit ; Scaleway est un hébergeur français. |
| **Docker Compose** | Un outil qui démarre plusieurs logiciels d'un coup, toujours de la même façon, sur n'importe quel ordinateur. |
| **GitHub, dépôt** | Le site où est rangé tout mon code, avec l'historique de chaque modification. |
| **Tests** | De petits programmes qui vérifient automatiquement que le reste fonctionne toujours. |
| **Chiffrer** (SOPS, age) | Rendre un fichier illisible sans la bonne clé, comme un coffre-fort. |
| **Logiciel libre, open source** | Un logiciel dont le code est public, gratuit, et que chacun peut vérifier. |
| **Souveraineté numérique** | Choisir des outils qui ne rendent pas dépendant d'entreprises étrangères (américaines, chinoises, russes), de préférence européens. |
| **draw.io** | Le logiciel gratuit avec lequel on peut ouvrir et modifier mes schémas. |
