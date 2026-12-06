"""Vérifie le mécanisme 4 (mechanisms/arrival/personal_data.py)."""

import inspect
import pathlib

import pandas as pd
import pytest

from mechanisms.arrival import personal_data as PD


def kinds(system, text, clients=None):
    return {h.kind for h in PD.detect(system, [text], clients)[0]}


def test_le_mecanisme_ne_lit_jamais_la_verite_terrain():
    src = inspect.getsource(PD)
    assert "ground_truth" not in src and "load_truth" not in src


@pytest.mark.parametrize("iban,ok", [("FR76 3000 6000 0112 3456 7890 189", True),
                                     ("FR76 3000 6000 0112 3456 7890 188", False),
                                     ("DE89 3704 0044 0532 0130 00", True)])
def test_cle_iban(iban, ok):
    assert PD.iban_is_valid(iban) is ok


def test_cle_nir_et_corse():
    body = "1850775123456"
    key = 97 - int(body) % 97
    assert PD.nir_is_valid(f"{body}{key:02d}") and not PD.nir_is_valid(f"{body}{(key + 1) % 97:02d}")
    corse = "185072A123456"
    k = 97 - int(corse.replace("2A", "19")) % 97
    assert PD.nir_is_valid(f"{corse}{k:02d}")


@pytest.mark.parametrize("text", ["rappeler au 06 11 48 88 50", "tél 0611488850", "joindre le 06.11.48.88.50",
                                  "numéro +33 6 11 48 88 50", "appeler le +33 (0)6 11 48 88 50"])
def test_telephones_sous_plusieurs_formes(text):
    assert "telephone" in kinds("B_regex_cles", text)


@pytest.mark.parametrize("text", ["Référence produit 0612-4457-8 en rupture.", "facture n° 2025-118-4473",
                                  "Commande TXN-00002881 de 5 articles", "Montant remboursé : 228,09 €."])
def test_les_pieges_numeriques_ne_sont_pas_signales(text):
    assert kinds("B_regex_cles", text) == set()


def test_adresse_et_ville_seule():
    assert "adresse" in kinds("B+D_spacy_filtre", "Livrer au 12 bis bd Victor Hugo, merci.")
    assert "adresse" not in kinds("B+D_spacy_filtre", "Colis remis au point relais de Rennes.")


def test_filtre_entreprise_sur_l_annuaire():
    clients = pd.DataFrame({"prenom": ["Karim"], "nom": ["Martin"]})
    assert kinds("B+C_annuaire", "Transféré au service Martin Logistique.", clients) == {"nom_personne"}
    assert kinds("B+C_annuaire_filtre", "Transféré au service Martin Logistique.", clients) == set()
    assert kinds("B+C_annuaire_filtre", "Rappeler Mme Martin demain.", clients) == {"nom_personne"}


def test_masquage():
    text = "Client joignable à anna.b@example.com ou au 06 11 48 88 50."
    hits = PD.detect("B_regex_cles", [text])[0]
    assert PD.mask(text, hits) == "Client joignable à [EMAIL] ou au [TELEPHONE]."


def test_les_examens_ne_sont_jamais_lances_automatiquement():
    root = pathlib.Path(__file__).resolve().parents[1]
    forbidden = "final_exam_" + "personal_data"      # découpé pour que ce test ne se détecte pas lui-même
    assert forbidden not in (root / "pipeline" / "run_all.py").read_text(encoding="utf-8")
