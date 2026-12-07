"""Étape 8 : la référence du chiffre d'affaires et la mesure case par case."""

import pandas as pd

from data_generation import config as C
from evaluation import end_to_end as E


def tx_and_truth():
    tx = pd.DataFrame({
        "transaction_id": ["T1", "T2", "T3", "T4", "T5", "T6"],
        "date_transaction": pd.to_datetime(["2025-01-05"] * 5 + ["2025-02-03"]),
        "type_transaction": ["vente"] * 6, "pays": ["FR", "FR", "IT", "FR", "FR", "CH"],
        "categorie": ["Mode"] * 6, "devise": ["EUR"] * 5 + ["CHF"],
        "montant": [100.0, 100.0, 50.0, -30.0, 400.0, C.EUR_TO_CHF * 10]})
    truth = pd.DataFrame({
        "famille": [None, "doublon_exact", "valeur_hors_referentiel", "montant_nul_ou_negatif", "magasin_hors_horaires", None],
        "description": [None, "copie de T1", "pays « IT » hors référentiel (attendu FR)", "vente à -30.0 au lieu de 30.0",
                        "vente en magasin à 2 h", None],
        "est_anomalie": [False, True, True, True, True, False]}, index=tx["transaction_id"])
    return tx, truth


def test_la_reference_retire_corrige_et_remet_la_bonne_etiquette():
    tx, truth = tx_and_truth()
    ref = E.reference(tx, truth).set_index("transaction_id")
    assert list(ref.index) == ["T1", "T3", "T4", "T6"]           # copie et vente de nuit retirées
    assert ref.loc["T3", "pays"] == "FR" and ref.loc["T4", "montant"] == 30.0
    cells = E.ca_cells(ref.reset_index())
    assert cells[("2025-01", "FR", "Mode")] == 180.0
    assert abs(cells[("2025-02", "CH", "Mode")] - 10.0) < 1e-9   # francs suisses convertis en euros


def test_la_mesure_compte_les_cases_fausses_et_l_origine_de_l_ecart():
    tx, truth = tx_and_truth()
    ref_tx = E.reference(tx, truth)
    m = E.compare(E.ca_cells(tx), E.ca_cells(ref_tx))
    assert m["cases"] == 3 and m["cases_fausses_plus_de_1_pct"] == 2   # FR faux, IT n'existe pas en vrai
    fam = E.residual_by_family(tx, ref_tx, truth)
    assert fam["magasin_hors_horaires"]["euros_en_trop"] == 400 and fam["montant_nul_ou_negatif"]["euros_en_trop"] == -60
    assert "valeur_hors_referentiel" not in fam                   # mauvaise étiquette : même montant


def test_le_retour_des_equipes_remet_la_bonne_valeur():
    tx, truth = tx_and_truth()
    ref_tx = E.reference(tx, truth)
    held = {"T4", "T5"}
    out = E.after_return(tx[~tx["transaction_id"].isin(held)], ref_tx, held)
    assert set(out["transaction_id"]) == {"T1", "T2", "T3", "T4", "T6"}   # T5 n'aurait jamais dû exister
    assert out.set_index("transaction_id").loc["T4", "montant"] == 30.0
    assert E.correct_value(truth.loc["T3"]) == {"pays": "FR"}
