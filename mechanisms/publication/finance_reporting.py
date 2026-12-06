"""Le produit de données Finance, et les étapes qui y mènent (support du mécanisme 8).

Chaque étape est décrite par ses entrées, ses sorties et, quand c'est du SQL, sa
requête : c'est ce que le mécanisme 8 (lignage) lit pour reconstituer le parcours.

Étapes :
1. ventes.validation : les ventes publiées passent les règles du contrat ; les
   lignes en quarantaine que le mécanisme 3 sait corriger sans risque reviennent,
   corrigées (statut provisoire), les autres restent écartées ;
2. service_client.minimisation : la Finance ne reçoit que client_id, segment,
   ville et date de création (RGPD, article 5.1.c) ;
3. service_client.masquage : les tickets sont publiés avec un commentaire masqué
   (mécanisme 4) ;
4. finance.reporting : trois indicateurs calculés en SQL avec DuckDB.
"""

from dataclasses import dataclass, field

import duckdb
import pandas as pd

from baselines.rules import run as run_rules
from data_generation import config as C
from mechanisms.arrival import personal_data as PD
from mechanisms.cleaning import auto_correction as AC

NAMESPACE = "datamesh-ai-governance"
AUTO_RULES = {"doublon_copie", "devise_selon_pays", "montant_valeur_absolue"}   # fixées au mécanisme 3

MINIMISATION_SQL = """
SELECT client_id, segment, ville, date_creation
FROM service_client_clients_interne
"""

REPORTING_SQL = {
    "finance.ca_mensuel": f"""
SELECT date_trunc('month', t.date_transaction) AS mois, t.pays, t.categorie,
       SUM(CASE WHEN t.devise = 'CHF' THEN t.montant / {C.EUR_TO_CHF} ELSE t.montant END) AS ca_eur,
       COUNT(*) AS nb_ventes
FROM ventes_transactions_validees AS t
WHERE t.type_transaction = 'vente'
GROUP BY 1, 2, 3
""",
    "finance.clients_actifs": """
SELECT c.segment, date_trunc('month', t.date_transaction) AS mois, COUNT(DISTINCT t.client_id) AS clients_actifs
FROM ventes_transactions_validees AS t
JOIN service_client_clients_finance AS c ON t.client_id = c.client_id
GROUP BY 1, 2
""",
    "finance.taux_remboursement": """
SELECT t.categorie,
       SUM(CASE WHEN t.type_transaction = 'remboursement' THEN 1 ELSE 0 END) * 1.0
       / SUM(CASE WHEN t.type_transaction = 'vente' THEN 1 ELSE 0 END) AS taux
FROM ventes_transactions_validees AS t
GROUP BY t.categorie
""",
}


def table_name(dataset: str) -> str:
    return dataset.replace(".", "_")


@dataclass
class Step:
    job: str
    inputs: list[str]
    outputs: list[str]
    sql: dict = field(default_factory=dict)        # sortie -> requête (lignage déduit par sqlglot)
    columns: dict = field(default_factory=dict)    # sortie -> {colonne: [(entrée, colonne, sous-type, masquage)]}
    description: str = ""


def validate_sales(tx: pd.DataFrame, clients: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Étape 1 : renvoie (ventes validées, lignes écartées, journal des corrections)."""
    flags = run_rules("contrat", tx, clients)
    quarantined = flags.index[flags["quarantaine"]].tolist()
    inc = AC.diagnose(tx, quarantined, "A_regles")
    corrected, inc = AC.apply(tx, inc, AUTO_RULES)
    fixed_all = inc.groupby("transaction_id")["statut"].apply(lambda s: (s == "corrige_provisoire").all())
    released = set(fixed_all.index[fixed_all])
    excluded_ids = set(quarantined) - released
    validated = corrected[~corrected["transaction_id"].isin(excluded_ids)].copy()
    excluded = tx[tx["transaction_id"].isin(excluded_ids)].copy()
    excluded["motifs"] = excluded["transaction_id"].map(flags["motifs"])
    return validated, excluded, inc


def mask_tickets(tickets: pd.DataFrame, clients: pd.DataFrame) -> pd.DataFrame:
    texts = tickets["commentaire"].fillna("").tolist()
    hits = PD.detect("B+C_annuaire_filtre", texts, clients)
    out = tickets.copy()
    out["commentaire"] = [PD.mask(t, h) for t, h in zip(texts, hits)]
    return out


def steps() -> list[Step]:
    identity = ["transaction_id", "date_transaction", "client_id", "type_transaction", "categorie", "quantite",
                "pays", "segment", "canal"]
    cols = {c: [("ventes.transactions", c, "IDENTITY", False)] for c in identity}
    cols["montant"] = [("ventes.transactions", "montant", "TRANSFORMATION", False)]
    cols["devise"] = [("ventes.transactions", "devise", "TRANSFORMATION", False),
                      ("ventes.transactions", "pays", "TRANSFORMATION", False)]
    ticket_cols = {c: [("service_client.tickets", c, "IDENTITY", False)]
                   for c in ["ticket_id", "client_id", "transaction_id", "date_ticket", "motif"]}
    ticket_cols["commentaire"] = [("service_client.tickets", "commentaire", "TRANSFORMATION", True)]
    return [
        Step("ventes.validation", ["ventes.transactions"], ["ventes.transactions_validees"],
             columns={"ventes.transactions_validees": cols},
             description="Règles du contrat (quarantaine) puis corrections automatiques sûres du mécanisme 3 "
                         "(devise d'après le pays, valeur absolue, copie de doublon supprimée)."),
        Step("service_client.minimisation", ["service_client.clients_interne"], ["service_client.clients_finance"],
             sql={"service_client.clients_finance": MINIMISATION_SQL},
             description="Minimisation RGPD : seules les colonnes prévues au contrat partent vers la Finance."),
        Step("service_client.masquage", ["service_client.tickets"], ["service_client.tickets_masques"],
             columns={"service_client.tickets_masques": ticket_cols},
             description="Masquage des données personnelles du commentaire (mécanisme 4)."),
        Step("finance.reporting", ["ventes.transactions_validees", "service_client.clients_finance"],
             list(REPORTING_SQL), sql=dict(REPORTING_SQL), description="Indicateurs du reporting Finance."),
    ]


def build(tx: pd.DataFrame, clients: pd.DataFrame, tickets: pd.DataFrame) -> dict:
    """Exécute toutes les étapes ; renvoie les tables produites et les journaux utiles à l'explication."""
    validated, excluded, inc = validate_sales(tx, clients)
    con = duckdb.connect()
    con.register("service_client_clients_interne", clients)
    clients_finance = con.execute(MINIMISATION_SQL).df()
    con.register("service_client_clients_finance", clients_finance)
    v = validated.copy()
    v["date_transaction"] = pd.to_datetime(v["date_transaction"])
    con.register("ventes_transactions_validees", v)
    reports = {name: con.execute(sql).df() for name, sql in REPORTING_SQL.items()}
    return {"ventes.transactions_validees": validated, "ecartees": excluded, "corrections": inc,
            "service_client.clients_finance": clients_finance,
            "service_client.tickets_masques": mask_tickets(tickets, clients), **reports}
