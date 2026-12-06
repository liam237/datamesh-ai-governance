# publication/ : à la publication

| Fichier | Rôle |
|---|---|
| `finance_reporting.py` | Le produit de données Finance et les étapes qui y mènent : validation des ventes (règles du contrat 1.1.0, puis corrections sûres du mécanisme 3 ; les lignes écartées et le journal des corrections partent au Data Steward), minimisation RGPD des clients, masquage des tickets (mécanisme 4), trois indicateurs en SQL (DuckDB). |
| `lineage.py` | **Mécanisme 8.** Un événement OpenLineage 2-0-2 par étape, avec le lignage colonne par colonne (déduit du SQL par sqlglot, ou déclaré par l'étape) ; graphe des colonnes pour remonter à l'origine d'un chiffre, mesurer l'impact d'un changement (valeur recalculée ou seulement lignes retenues) et prouver la minimisation. |

Le **mécanisme 7** (documentation générée par un modèle de langage) viendra ici.

Démonstrations : `python -m evaluation.demonstrate_lineage [--jeu conception|test|examen]`, `results/metrics/lineage*.md`.

Figure 16, en deux versions tirées des mêmes événements OpenLineage :
- `results/figures/lignage/16_lignage.png` : l'image pour le mémoire ;
- `results/figures/lignage/16_lignage.drawio` : la version **modifiable**. À ouvrir avec draw.io
  (diagrams.net, open source, licence Apache 2.0) : application de bureau hors ligne
  (https://github.com/jgraph/drawio-desktop/releases) ou https://app.diagrams.net. Les flèches restent
  attachées aux colonnes quand on déplace un cadre. Relancer la démonstration écrase ce fichier :
  enregistrer sa version retouchée sous un autre nom (par exemple dans `docs/figures/`).
