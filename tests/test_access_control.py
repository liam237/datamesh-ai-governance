"""Vérifie le mécanisme 5 (mechanisms/consumption/access_control.py)."""

import inspect
import pathlib

import pandas as pd

from mechanisms.consumption import access_control as AC


def test_le_mecanisme_ne_lit_jamais_la_verite_terrain():
    src = inspect.getsource(AC)
    assert "ground_truth" not in src and "acces_scenarios" not in src


def test_les_droits_viennent_des_contrats():
    rights = AC.contract_rights()
    assert ("finance", "ventes.transactions") in rights               # contrat Ventes vers Finance
    assert ("finance", "service_client.clients_finance") in rights    # référentiel pseudonymisé
    assert ("finance", "service_client.tickets") not in rights        # tickets bruts : non prévus
    assert ("dpd", "service_client.tickets") in rights


def test_privileges_en_trop():
    grants = pd.DataFrame({"utilisateur": ["U1", "U1"], "role": ["finance", "finance"],
                           "produit": ["ventes.transactions", "service_client.tickets"]})
    ex = AC.excess_privileges(grants)
    assert ex["produit"].tolist() == ["service_client.tickets"] and ex["donnees_personnelles"].all()


def test_usage_seul_bloque_un_produit_jamais_utilise():
    days = pd.date_range("2025-01-01", periods=100)
    logs = pd.DataFrame({"horodatage": list(days) + [days[-1]], "utilisateur": "U1", "role": "finance",
                         "produit": ["ventes.transactions"] * 100 + ["service_client.tickets"], "statut": "accorde"})
    allowed = AC.decide(logs, AC.Settings("B_usage"))
    assert bool(allowed.iloc[-2]) and not bool(allowed.iloc[-1])


def test_examen_jamais_lance_automatiquement():
    pipeline = (pathlib.Path(__file__).resolve().parents[1] / "pipeline" / "run_all.py").read_text(encoding="utf-8")
    assert "--examen-2027" not in pipeline
