"""Vérifie le mécanisme 8 (mechanisms/publication/lineage.py)."""

import inspect

from evaluation.demonstrate_lineage import validator_for
from mechanisms.publication import finance_reporting as FR
from mechanisms.publication import lineage as L

SCHEMA = {"ventes_transactions_validees": {c: "VARCHAR" for c in ["transaction_id", "date_transaction", "client_id",
                                                                   "type_transaction", "categorie", "montant",
                                                                   "pays", "devise", "segment"]},
          "service_client_clients_finance": {c: "VARCHAR" for c in ["client_id", "segment", "ville", "date_creation"]},
          "service_client_clients_interne": {c: "VARCHAR" for c in ["client_id", "prenom", "nom", "email", "segment",
                                                                     "ville", "date_creation"]}}
SCHEMAS = {"ventes.transactions": list(SCHEMA["ventes_transactions_validees"]) + ["quantite", "canal"],
           "service_client.clients_interne": list(SCHEMA["service_client_clients_interne"]),
           "service_client.tickets": ["ticket_id", "client_id", "transaction_id", "date_ticket", "motif", "commentaire"]}


def events(steps=None):
    return [L.event(s, L.column_lineage(s, SCHEMA), SCHEMAS) for s in (steps or FR.steps())]


def test_le_mecanisme_ne_lit_jamais_la_verite_terrain():
    for mod in (L, FR):
        assert "ground_truth" not in inspect.getsource(mod)


def test_lignage_deduit_du_sql():
    lin = L.sql_column_lineage(FR.REPORTING_SQL["finance.ca_mensuel"], ["ventes.transactions_validees"], SCHEMA)
    assert {c for _, c, _, _ in lin["ca_eur"]} == {"montant", "devise"}
    assert ("ventes.transactions_validees", "type_transaction", "FILTER") in lin["__indirect__"]


def test_evenements_conformes_a_openlineage():
    v = validator_for("OpenLineage.json", "#/$defs/RunEvent")
    for ev in events():
        assert not list(v.iter_errors(ev))


def test_minimisation_et_contre_epreuve():
    targets = {"service_client.clients_finance", "service_client.tickets_masques", *FR.REPORTING_SQL}
    g = L.ColumnGraph(events())
    assert not g.unmasked_paths("service_client.clients_interne", "email", targets)
    assert not g.unmasked_paths("service_client.tickets", "commentaire", targets)     # masqué
    bad = FR.steps()
    bad[1].sql = {"service_client.clients_finance": FR.MINIMISATION_SQL.replace("ville,", "ville, email,")}
    assert L.ColumnGraph(events(bad)).unmasked_paths("service_client.clients_interne", "email", targets)


def test_analyse_d_impact_et_couverture():
    g = L.ColumnGraph(events())
    assert ("finance.ca_mensuel", "ca_eur") in g.impact("ventes.transactions", "montant")
    assert not [x for x in g.impact("service_client.clients_interne", "email") if x[0].startswith("finance.")]
    for out in FR.REPORTING_SQL:
        for col in L.sql_column_lineage(FR.REPORTING_SQL[out], ["ventes.transactions_validees",
                                                                "service_client.clients_finance"], SCHEMA):
            if col != "__indirect__":
                assert g.sources(out, col), f"{out}.{col} sans origine"


def test_la_validation_declare_ses_filtres_et_le_referentiel_client():
    """Corrigé à l'étape 7b bis : la quarantaine dépend des colonnes lues par le contrat (dont le
    client connu du Service client), et le masquage dépend de l'annuaire des clients."""
    checked = FR.contract_checked_columns()
    assert ("ventes.transactions", "canal") in checked                       # règle « canal connu »
    assert ("service_client.clients_interne", "client_id") in checked       # règle « client connu »
    g = L.ColumnGraph(events())
    hit = g.impact("ventes.transactions", "canal")
    assert ("finance.ca_mensuel", "ca_eur") in hit                          # par les lignes retenues
    assert not [x for x in g.impact("ventes.transactions", "canal", direct_only=True) if x[0].startswith("finance.")]
    assert ("service_client.tickets_masques", "commentaire") in g.impact("service_client.clients_interne", "nom")
    steps = {s.job: s for s in FR.steps()}
    assert "service_client.clients_interne" in steps["ventes.validation"].inputs
    assert "service_client.clients_interne" in steps["service_client.masquage"].inputs


def test_la_publication_suit_le_contrat_actuel():
    import pandas as pd
    tx = pd.DataFrame({"transaction_id": ["T1"], "date_transaction": [pd.Timestamp("2025-03-01 22:00")],
                       "client_id": ["C1"], "type_transaction": ["vente"], "categorie": ["Maison"],
                       "montant": [10.0], "quantite": [1], "pays": ["FR"], "devise": ["EUR"],
                       "segment": ["Particulier"], "canal": ["Magasin"]})
    clients = pd.DataFrame({"client_id": ["C1"]})
    flags = FR.quarantine_flags(tx, clients)
    assert flags.loc["T1", "q-magasin-horaires"]                            # règle ajoutée en 1.1.0


def test_figure_modifiable_drawio(tmp_path):
    """La version draw.io de la figure 16 est un XML valide, une table par produit, des flèches
    attachées aux colonnes existantes."""
    import xml.etree.ElementTree as ET

    from evaluation import lineage_figure as LF
    from evaluation.demonstrate_lineage import PII, SOURCES
    schemas = {**SCHEMAS, "ventes.transactions_validees": SCHEMAS["ventes.transactions"],
               "service_client.clients_finance": list(SCHEMA["service_client_clients_finance"]),
               "service_client.tickets_masques": SCHEMAS["service_client.tickets"],
               "finance.ca_mensuel": ["mois", "pays", "categorie", "ca_eur", "nb_ventes"],
               "finance.clients_actifs": ["segment", "mois", "clients_actifs"],
               "finance.taux_remboursement": ["categorie", "taux"]}
    m = LF.model(events(), schemas, SOURCES, PII)
    LF.save_drawio(m, tmp_path / "f.drawio")
    cells = list(ET.parse(tmp_path / "f.drawio").getroot().iter("mxCell"))
    ids = {c.get("id") for c in cells}
    assert sum("swimlane" in (c.get("style") or "") for c in cells) == 11
    for c in cells:
        if c.get("source"):
            assert c.get("source") in ids and c.get("target") in ids
