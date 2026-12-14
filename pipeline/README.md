# pipeline/

L'**enchaînement de bout en bout** : génération, contrôles à l'arrivée, nettoyage, publication, consommation, surveillance, puis évaluation.

- `run_all.py` : la commande unique (`make all`, ou `python -m pipeline.run_all`).
- `run_notebooks.py` : réexécute les notebooks et leurs figures (`make notebooks`).
- L'étape 8 (chaîne de bout en bout, `evaluation/end_to_end.py`) est lancée sur le jeu 2026 ; le jeu d'examen 2027 ne se lance jamais d'ici, seulement à la main, une fois.

J'avais prévu Apache Airflow pour enchaîner les étapes. Je l'ai remplacé par ce programme Python, plus léger pour un prototype ; en entreprise, chaque étape deviendrait une tâche Airflow. Le déploiement visé (PostgreSQL, Garage, modèle de langage local) est décrit par le schéma 19 (`results/figures/architecture/19_deploiement`).
