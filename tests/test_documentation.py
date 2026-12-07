"""Mécanisme 7 : fiche de faits, méthode A, vérificateur et méthode C."""

import pandas as pd

from mechanisms.publication import documentation as D

DF = pd.DataFrame({"commande_id": ["C1", "C2", "C3", "C4"], "pays": ["FR", "BE", "FR", None],
                   "montant": [10.0, -2.5, 30.0, 12.0], "email": ["a@x.fr", "b@x.fr", "c@x.fr", "d@x.fr"],
                   "jour": pd.to_datetime(["2025-01-02", "2025-01-03", "2025-02-01", "2025-03-31"])})
SHEET = D.fact_sheet("ventes.commandes", DF, step="Validation par le contrat 1.1.0 (mécanisme 3).",
                     personal=("email",), origins={"pays": ["ventes.brut.pays"]})
KNOWN = set(DF.columns) | {"pays_client"}


def test_la_fiche_ne_contient_aucune_valeur_personnelle():
    text = str(SHEET)
    assert "a@x.fr" not in text and "C1" not in text
    assert SHEET["colonnes"]["email"]["donnee_personnelle"]
    assert SHEET["colonnes"]["commande_id"]["identifiant_unique"]
    assert "identifiant_unique" not in SHEET["colonnes"]["montant"]          # des montants tous différents
    assert SHEET["colonnes"]["pays"]["valeurs"] == ["BE", "FR"]
    assert SHEET["colonnes"]["montant"]["minimum"] == -2.5


def test_la_methode_A_ne_contient_aucun_fait_absent():
    rep = D.check(D.template(SHEET), SHEET, KNOWN)
    assert rep["faits"] > 5 and rep["faits_absents"] == 0, rep["exemples_absents"]


def test_le_verificateur_repere_les_inventions():
    doc = {"table": "Commandes de 2025 et 2026, 4 lignes, du « Royaume-Uni ».",
           "colonnes": {"commande_id": "Numéro de commande.", "pays": "Pays, voir pays_client.",
                        "montant": "Montant, de -2,5 à 30, moyenne 12,4.", "email": "Adresse e-mail (personnelle).",
                        "jour": "Date de commande, du 02/01/2025 au 31/03/2026."}}
    rep = D.check(doc, SHEET, KNOWN)
    absents = {e.split(": ", 1)[1] for e in rep["exemples_absents"]}
    assert {"2026", "Royaume-Uni", "pays_client", "12,4", "31/03/2026"} <= absents
    assert not {"2025", "4", "-2,5", "30", "02/01/2025"} & absents
    assert set(rep["colonnes_avec_fait_absent"]) == {"pays", "montant", "jour"}


def test_la_methode_C_remplace_et_envoie_au_data_steward():
    doc = {"table": "Les commandes validées, une ligne par commande, avec leur pays et leur montant, "
                    "lues par la Finance pour suivre le chiffre d'affaires du trimestre écoulé et ses tendances.",
           "colonnes": {"commande_id": "Numéro unique de la commande.", "pays": "Pays, 7 valeurs.",
                        "montant": "Montant de la commande.", "email": "", "jour": "Jour de la commande."}}
    c = D.review(doc, SHEET, KNOWN)
    assert c["colonnes"]["pays"] == D.template(SHEET)["colonnes"]["pays"]
    assert set(c["a_valider_par_le_data_steward"]) == {"pays", "email"}
    assert c["table"] == doc["table"]
    assert D.check(c, SHEET, KNOWN)["faits_absents"] == 0


def test_fuite_et_lecture_de_reponse():
    assert D.leaks({"table": "Exemple : a@x.fr", "colonnes": {}}, {"a@x.fr"}) == ["a@x.fr"]
    assert D.parse("pas du json", SHEET)["colonnes"]["pays"] == ""
    assert D.parse('```json\n{"table": "T", "colonnes": {"pays": "P"}}\n```', SHEET)["colonnes"]["pays"] == "P"
    req = D.request(SHEET, "x")
    assert req["model"] == "ministral-8b-2512" and req["temperature"] == 0


def test_aucune_cle_mistral_en_clair_dans_le_depot():
    """La clé de l'API n'est versionnée que chiffrée (valeur ENC[...] produite par SOPS)."""
    import re
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    files = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True).stdout.split()
    files += [str(p.relative_to(root)) for p in root.glob(".env*") if p.name != ".env"] + [str(p.relative_to(root)) for p in root.glob("*.env")]
    pattern = re.compile(r"MISTRAL_API_KEY\s*[=:]\s*(\S+)")
    for f in set(files):
        p = root / f
        if p.suffix in {".png", ".xlsx", ".gz", ".pdf"} or not p.is_file():
            continue
        for value in pattern.findall(p.read_text(encoding="utf-8", errors="ignore")):
            assert value.startswith("ENC[") or value in {'""', "''"} or value.startswith(("$", "{")) \
                or not re.fullmatch(r"[A-Za-z0-9]{20,}", value), f"clé en clair dans {f}"
