"""Commande unique du projet : `make all` ou `python -m pipeline.run_all`.

Elle enchaîne les étapes du parcours d'une donnée, puis l'évaluation. Chaque
étape est branchée ici au fur et à mesure de son implémentation.
"""


def _generate_data() -> None:
    from data_generation import config as C
    from data_generation.generate import build, write

    write(build())                                          # jeu de conception
    write(build(test=True), root=C.PATHS.test_root,         # jeu de développement (ex-test)
          summary_path="results/metrics/generation_summary_test.json", seed=C.TEST_SEED)
    write(build(exam=True), root=C.PATHS.exam_root,         # jeu d'examen, sous scellé
          summary_path="results/metrics/generation_summary_exam.json", seed=C.EXAM_SEED)


def _evaluate_baselines() -> None:
    from evaluation.evaluate_baselines import main

    main()


def _compare_anomaly_models() -> None:
    from evaluation.compare_anomaly_models import main

    main()


def _design_mechanism1() -> None:
    from evaluation.simulate_steward import main

    main()


def _design_mechanism4() -> None:
    from evaluation.evaluate_personal_data import main

    main()


def _design_mechanism9() -> None:
    from evaluation.evaluate_entity_resolution import main

    main()


def _design_mechanism2() -> None:
    from evaluation.evaluate_drift import main

    main()


def _design_mechanism3() -> None:
    from evaluation.evaluate_auto_correction import main

    main()


def _design_mechanism6() -> None:
    from evaluation.evaluate_behaviour import main

    main()


def _design_mechanism5() -> None:
    from evaluation.evaluate_access_control import main

    main()


def _demonstrate_mechanism8() -> None:
    from evaluation.demonstrate_lineage import main

    main([])


def _design_mechanism10() -> None:
    from evaluation.evaluate_storage import main

    main([])


# Les examens (mécanismes 1 à 6, 9 et 10) et les essais sur Online Retail II, fichiers evaluation/final_exam_*.py) ne sont PAS ici :
# chacun ne doit s'exécuter qu'une fois, à la main.
# L'examen du mécanisme 1 (evaluation/final_exam_mechanism1.py) n'est PAS ici :
# il ne doit s'exécuter qu'une fois, à la main.
def _chain_end_to_end() -> None:
    """Étape 8 : la chaîne entière sur le jeu 2026 (le jeu 2027 se lance à la main, une seule fois)."""
    from evaluation import end_to_end, end_to_end_figure
    end_to_end.main(["--jeu", "test"])
    end_to_end_figure.main([])


STEPS = [
    ("Génération des données simulées (conception, développement, examen)", _generate_data),
    ("1. À l'arrivée : anomalies, données personnelles", None),
    ("2. Au nettoyage : auto-correction, résolution d'entités", None),
    ("3. À la publication : documentation, lignage", None),
    ("4. À la consommation : contrôle d'accès, analyse comportementale", None),
    ("5. Dans la durée : dérives, FinOps", None),
    ("Évaluation des références simples (contrat, expert)", _evaluate_baselines),
    ("Mécanisme 1 : comparaison des méthodes de détection d'anomalies", _compare_anomaly_models),
    ("Mécanisme 1 : boucle avec le Data Steward, réglage et vérification", _design_mechanism1),
    ("Mécanisme 4 : données personnelles, comparaison et vérification", _design_mechanism4),
    ("Mécanisme 9 : doublons de clients, comparaison et vérification", _design_mechanism9),
    ("Mécanisme 2 : dérives, réglage des deux niveaux d'alerte et vérification", _design_mechanism2),
    ("Mécanisme 3 : auto-correction, règles autorisées et vérification", _design_mechanism3),
    ("Mécanisme 6 : comportements d'accès, réglage et vérification", _design_mechanism6),
    ("Mécanisme 5 : contrôle d'accès dérivé des contrats", _design_mechanism5),
    ("Mécanisme 8 : lignage, événements OpenLineage et démonstrations", _demonstrate_mechanism8),
    ("Mécanisme 10 : rangement chaud / tiède / froid (FinOps), réglage et vérification", _design_mechanism10),
    ("Étape 8 : chaîne de bout en bout et justesse du chiffre d'affaires", _chain_end_to_end),
    ("Évaluation des autres mécanismes : métriques et figures", None),
]


def main() -> int:
    for name, step in STEPS:
        if step is None:
            print(f"[à venir] {name}")
        else:
            print(f"[en cours] {name}", flush=True)
            step()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
