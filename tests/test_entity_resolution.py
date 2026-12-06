"""Vérifie le mécanisme 9 (mechanisms/cleaning/entity_resolution.py)."""

import inspect
import pathlib

import pandas as pd

from mechanisms.cleaning import entity_resolution as ER


def toy():
    return pd.DataFrame({
        "client_id": ["C1", "C2", "C3", "C4", "C5"],
        "prenom": ["Camille", "Camille", "Paul", "Paul", "Inès"],
        "nom": ["Arnaud", "Arnuad", "Martin", "Martin", "Diallo"],
        "email": ["camille.arnaud@example.com", "camille.arnaud@example.com", "paul.m@example.com",
                  "pmartin@example.com", "ines.d@example.com"],
        "telephone": ["06 11 22 33 44", None, "07 00 00 00 01", "07 99 99 99 99", None],
        "ville": ["Nantes", "Nantes", "Lyon", "Lille", "Paris"]})


def test_le_mecanisme_ne_lit_jamais_la_verite_terrain():
    src = inspect.getsource(ER)
    assert "ground_truth" not in src and "load_truth" not in src


def test_normalisation():
    assert ER.normalize("  Inès   DIALLO ") == "ines diallo"
    assert ER.digits("06 11-22.33 44") == "0611223344"


def test_blocage_garde_le_vrai_doublon_et_regles():
    rec = ER.prepare(toy(), ER.CUSTOMERS)
    pairs = ER.candidate_pairs(rec, ER.CUSTOMERS)
    keys = {tuple(sorted(p)) for p in pairs}
    assert ("C1", "C2") in keys
    hit = ER.rules(rec, pairs, ER.CUSTOMERS)
    found = {tuple(sorted(p)) for p in pairs[hit.to_numpy()]}
    assert ("C1", "C2") in found            # même e-mail
    assert ("C3", "C4") in found            # homonymes : la règle les fusionne à tort (c'est attendu)


def test_comparaisons_entre_0_et_1():
    rec = ER.prepare(toy(), ER.CUSTOMERS)
    feats = ER.compare(rec, ER.candidate_pairs(rec, ER.CUSTOMERS), ER.CUSTOMERS)
    assert ((feats >= 0) & (feats <= 1)).all().all()


def test_les_examens_ne_sont_jamais_lances_automatiquement():
    root = pathlib.Path(__file__).resolve().parents[1]
    assert ("final_exam_" + "entity_resolution") not in (root / "pipeline" / "run_all.py").read_text(encoding="utf-8")
