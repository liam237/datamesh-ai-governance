"""Vérifie le mécanisme 3 (mechanisms/cleaning/auto_correction.py)."""

import inspect
import pathlib

import pandas as pd

from mechanisms.cleaning import auto_correction as AC


def test_le_mecanisme_ne_lit_jamais_la_verite_terrain():
    src = inspect.getsource(AC)
    assert "ground_truth" not in src and "load_truth" not in src


def test_devise_selon_le_pays():
    assert AC.expected_currency("CH") == "CHF" and AC.expected_currency("FR") == "EUR"
    assert AC.expected_currency("FRA") is None


def test_rapprochement_du_referentiel():
    assert AC.match_referential("canal", "web", allow_nearest=False) == ("Web", "referentiel_normalisation")
    assert AC.match_referential("categorie", "Électroniques", allow_nearest=True) == ("Électronique", "referentiel_plus_proche")
    assert AC.match_referential("canal", "Téléphone", allow_nearest=True) == (None, None)


def _tx():
    return pd.DataFrame({
        "transaction_id": ["T1", "T2", "T3", "T4"], "client_id": ["C1", "C1", "C2", "C3"],
        "date_transaction": ["2025-01-01 10:00"] * 2 + ["2025-01-02 11:00", "2025-01-03 12:00"],
        "type_transaction": "vente", "categorie": ["Mode", "Mode", "Maison", "Sport"],
        "montant": [40.0, 40.0, -12.5, 30.0], "quantite": 1, "pays": ["FR", "FR", "CH", "FR"],
        "devise": ["EUR", "EUR", "EUR", "EUR"], "segment": "Particulier", "canal": ["Web", "Web", "web", "Web"]})


def test_signaler_puis_corriger_sans_rien_faire_en_silence():
    tx = _tx()
    inc = AC.diagnose(tx, ["T2", "T3"], "B_referentiel")
    assert set(inc["regle"]) == {"doublon_copie", "devise_selon_pays", "montant_valeur_absolue",
                                 "referentiel_normalisation"}
    out, inc = AC.apply(tx, inc, auto_rules={"doublon_copie", "devise_selon_pays", "montant_valeur_absolue"})
    assert (inc["destinataires"] == AC.RECIPIENTS).all()            # tout est signalé
    assert "T2" not in set(out["transaction_id"])                     # copie supprimée
    t3 = out.set_index("transaction_id").loc["T3"]
    assert t3["devise"] == "CHF" and t3["montant"] == 12.5 and t3["canal"] == "web"   # canal seulement proposé
    assert set(inc["statut"]) == {"corrige_provisoire", "propose_au_data_steward"}
    assert inc.loc[inc["regle"] == "montant_valeur_absolue", "valeur_origine"].item() == -12.5   # audit


def test_examen_jamais_lance_automatiquement():
    pipeline = (pathlib.Path(__file__).resolve().parents[1] / "pipeline" / "run_all.py").read_text(encoding="utf-8")
    assert "from evaluation." + "final_exam_" + "auto_correction" not in pipeline
