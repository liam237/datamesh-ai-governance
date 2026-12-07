# Sources

Bibliographie tenue au fil du projet. Chaque source est rattachée à l'étape où elle a servi ; elle sera reprise dans la bibliographie du mémoire.

## Étape 2 : contrats de données

- Bitol (Linux Foundation). *Open Data Contract Standard (ODCS)*, version 3.1.0. Documentation : https://bitol-io.github.io/open-data-contract-standard/latest/home ; règles de qualité : https://bitol-io.github.io/open-data-contract-standard/latest/data-quality ; dépôt et schéma JSON : https://github.com/bitol-io/open-data-contract-standard
- OpenMetadata. *ODCS import and export* (versions et champs pris en charge par le catalogue) : https://docs.open-metadata.org/v2.0.x/how-to-guides/data-contracts/odcs.md
- Règlement (UE) 2016/679 du 27 avril 2016 (RGPD), article 5.1.c : principe de minimisation des données.
- Code de commerce, article L123-22 : conservation des documents comptables et pièces justificatives pendant dix ans.

## Étape 5 : mécanisme 1, détection d'anomalies

- Han, S., Hu, X., Huang, H., Jiang, M., Zhao, Y. *ADBench: Anomaly Detection Benchmark*. NeurIPS 2022, Datasets and Benchmarks. https://arxiv.org/abs/2206.09426 (aucune méthode non supervisée n'est meilleure en général ; 1 % d'étiquettes suffit aux méthodes semi-supervisées pour dépasser la meilleure non supervisée).
- Grinsztajn, L., Oyallon, E., Varoquaux, G. *Why do tree-based models still outperform deep learning on typical tabular data?* NeurIPS 2022. https://arxiv.org/abs/2207.08815
- Iglewicz, B., Hoaglin, D. *How to Detect and Handle Outliers*. ASQC Quality Press, 1993 (score z modifié, médiane et MAD).
- Rousseeuw, P. J., Van Driessen, K. *A fast algorithm for the minimum covariance determinant estimator*. Technometrics, 41(3), 1999.
- Liu, F. T., Ting, K. M., Zhou, Z.-H. *Isolation Forest*. IEEE ICDM 2008.
- Breunig, M. M., Kriegel, H.-P., Ng, R. T., Sander, J. *LOF: Identifying Density-Based Local Outliers*. ACM SIGMOD 2000.
- Schölkopf, B., Platt, J. C., Shawe-Taylor, J., Smola, A. J., Williamson, R. C. *Estimating the Support of a High-Dimensional Distribution*. Neural Computation, 13(7), 2001.
- Friedman, J. H. *Greedy Function Approximation: A Gradient Boosting Machine*. Annals of Statistics, 29(5), 2001.
- Chen, T., Guestrin, C. *XGBoost: A Scalable Tree Boosting System*. KDD 2016. https://arxiv.org/abs/1603.02754
- Saito, T., Rehmsmeier, M. *The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets*. PLOS ONE, 10(3), 2015.
- Wilcoxon, F. *Individual Comparisons by Ranking Methods*. Biometrics Bulletin, 1(6), 1945.
- Labovitz, G., Chang, Y. S., Rosansky, V. *Making Quality Work: A Leadership Guide for the Results-Driven Manager*. HarperBusiness, 1993. Origine couramment citée de la règle « 1-10-100 » (prévention 1, correction 10, défaillance 100), qui fonde le critère de coût du mécanisme 1. Présentation : https://martech.org/assessing-impact-poor-data-1-10-100-rule (référence du livre à vérifier sur un exemplaire avant le mémoire).

## Étape 5c : mécanisme 4, données personnelles

- Règlement (UE) 2016/679 (RGPD), article 4.1 (définition de la donnée personnelle) et article 5.1.c (minimisation).
- ISO 13616-1:2020 (structure de l'IBAN) et ISO/IEC 7064 (clé de contrôle modulo 97-10), utilisées par `iban_is_valid`.
- Clé de contrôle du numéro de sécurité sociale (NIR) : 97 − (numéro modulo 97), règle publiée par l'Insee et l'Assurance maladie, utilisée par `nir_is_valid`.
- Honnibal, M., Montani, I., Van Landeghem, S., Boyd, A. *spaCy: Industrial-strength Natural Language Processing in Python*. Zenodo, 2020. doi:10.5281/zenodo.1212303 (Explosion, Berlin ; bibliothèque sous licence MIT). Modèle `fr_core_news_md` 3.7.0 : licence et corpus d'entraînement indiqués sur sa fiche (https://spacy.io/models/fr).
- GLiNER (Zaratiana et al., NAACL 2024) : envisagé puis écarté, les poids hébergés sur Hugging Face étant inaccessibles depuis l'environnement de travail (journal, étape 5c).

## Étape 5d : mécanisme 9, doublons de clients

- Fellegi, I. P., Sunter, A. B. *A Theory for Record Linkage*. Journal of the American Statistical Association, 64(328), 1969.
- De Bruin, J. *Python Record Linkage Toolkit* (`recordlinkage` 0.16), Université d'Utrecht, licence BSD. https://github.com/J535D165/recordlinkage
- Institut Hasso Plattner (Potsdam), *CD Datasets* : 9 763 CD extraits de freeDB, 300 paires de doublons vérifiées (liste corrigée en 2018). https://hpi.de/en/database-group/projects/data-integration-projects/repeatability/datasets/cd-datasets/
- Steorts, R., Kaplan, A., Sunil, S. *cd: CD Data for Entity Resolution*, paquet R, CRAN, 2020, licence CC0. https://cran.r-project.org/web/packages/cd/refman/cd.html
- Copie utilisée : dépôt pyJedAI (AI-team-UoA, Université d'Athènes), licence Apache 2.0, commit eb44609, fichiers `data/der/cddb/cddb.csv` et `gt.csv` → `data_external/cddb/`. https://github.com/AI-team-UoA/pyjedai
- Draisbach, U., Naumann, F. *DuDe: The Duplicate Detection Toolkit*. Atelier QDB, VLDB 2010.
- Draisbach, U., Naumann, F. *On Choosing Thresholds for Duplicate Detection* (Research-in-Progress), 2013 (lieu de publication à vérifier ; PDF sur hpi.de).
- Panse, F., Naumann, F. *Evaluation of Duplicate Detection Algorithms: From Quality Measures to Test Data Generation*. ICDE 2021.

## Étape 6 : mécanismes 2, 3 et 6

- Page, E. S. *Continuous Inspection Schemes*. Biometrika, 41(1/2), 1954 (CUSUM).
- Kolmogorov, A. N. (1933) et Smirnov, N. (1948) : test de Kolmogorov-Smirnov à deux échantillons ; correction de Bonferroni pour les tests multiples.
- Indice de stabilité de population (PSI) : pratique du crédit scoring ; propriétés étudiées par Yurdakul, B. *Statistical Properties of Population Stability Index*, thèse, Western Michigan University, 2018 (référence à vérifier avant le mémoire).
- Virtanen, P. et al. *SciPy 1.0: Fundamental Algorithms for Scientific Computing in Python*. Nature Methods, 17, 261-272, 2020.
- Harris, C. R. et al. *Array programming with NumPy*. Nature, 585, 357-362, 2020.
- Chen, D. *Online Retail II*. UCI Machine Learning Repository, 2012, licence CC BY 4.0. doi:10.24432/C5CG6D. Fichier que j'ai téléchargé moi-même, non versionné (SHA-256 dans `data_external/online_retail_ii/README.md`).
- Ratcliff, J. W., Metzener, D. E. *Pattern Matching: The Gestalt Approach*. Dr. Dobb's Journal, 1988 : algorithme de `difflib` (bibliothèque standard Python), utilisé par le mécanisme 3 pour rapprocher une valeur d'un référentiel.
- Règlement (UE) 2024/1689 (règlement sur l'IA), annexe III, point 4 (emploi et gestion des travailleurs) et considérant 57 : la surveillance du comportement des salariés peut relever des systèmes à haut risque (mécanisme 6).
- Kent, A. D. *Comprehensive, Multi-Source Cyber-Security Events*. Los Alamos National Laboratory, 2015. doi:10.17021/1179829 : jeu de journaux d'accès réels, cité comme piste de validation externe du mécanisme 6, non utilisé (décision du 6c : on écarte les données réelles pour ce mécanisme).

## Étape 7 : mécanismes 5 et 8

- Règlement (UE) 2016/679 (RGPD), article 5.1.c (minimisation des données).
- *Open Data Contract Standard* v3.1.0, section `roles` (Bitol, Linux Foundation).
- Open Policy Agent (CNCF, licence Apache 2.0), cité comme outil de production pour la politique d'accès. https://www.openpolicyagent.org
- Spécification OpenLineage 2-0-2 et facettes `columnLineage` 1-2-0, `schema` 1-2-0, `sql` 1-1-0 (Linux Foundation, licence Apache 2.0). Schémas copiés dans `docs/schemas/openlineage/` depuis https://github.com/OpenLineage/OpenLineage (commit eb23133).
- Mao, T. et contributeurs, *sqlglot* 25.34.1 (licence MIT). https://github.com/tobymao/sqlglot

## Étape 7c : mécanisme 7, documentation par modèle de langage

- Mistral AI. *Introducing Mistral 3*, 2 décembre 2025 (famille Ministral 3 : 3B, 8B et 14B, licence Apache 2.0). https://mistral.ai/news/mistral-3
- Mistral AI, documentation : fiche du modèle Ministral 3 8B (nom d'API `ministral-8b-2512`, poids ouverts sous Apache 2.0). https://docs.mistral.ai/models/ministral-3-8b-25-12
- Mistral AI, collection Hugging Face « Ministral 3 », formats compressés GGUF publiés par Mistral (fichier utilisé : `mistralai/Ministral-3-8B-Instruct-2512-GGUF`, quantification Q4_K_M).
- ggml-org. *llama.cpp*, licence MIT, serveur `llama-server` compatible avec l'API OpenAI. https://github.com/ggml-org/llama.cpp
- Mistral AI, centre d'aide : plan gratuit « Experiment » et limites de l'API (option écartée après une erreur 402 « aucun budget API configuré », 07/12/2026).
- getsops. *SOPS: Secrets OPerationS*, licence MPL 2.0 (version 3.13.3 utilisée ; les clés age post-quantiques sont prises en charge à partir de la 3.12). https://github.com/getsops/sops
- Valsorda, F., Bowden, B. *age*, licence BSD-3 (clés hybrides post-quantiques ML-KEM-768 + X25519 depuis la version 1.3.0). https://github.com/FiloSottile/age

## Étape 7d et étape 8 : rangement des données et outils de déploiement

- Scaleway. *Tarifs du stockage objet* (Standard Multi-AZ, Standard One Zone, Glacier ; restauration depuis Glacier), consulté en décembre 2026. https://www.scaleway.com/fr/tarifs/storage/
- MinIO, Inc. Dépôt `minio/minio`, archivé par son propriétaire le 25 avril 2026 (lecture seule). https://github.com/minio/minio
- Deuxfleurs. *Garage*, stockage objet distribué compatible S3, licence AGPL v3. https://garagehq.deuxfleurs.fr
- Apache Software Foundation. *Apache Airflow*, licence Apache 2.0 (alternative présentée, non retenue pour le prototype). https://airflow.apache.org
- Open Policy Agent (CNCF, licence Apache 2.0), cité comme moteur de politique d'accès pour une mise en production. https://www.openpolicyagent.org
