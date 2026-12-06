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
