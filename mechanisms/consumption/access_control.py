"""Mécanisme 5 : contrôle d'accès dérivé des contrats (« politique sous forme de code »).

Décidé à l'étape 7a (journal de bord). Le mécanisme :
1. traduit les contrats en règles d'accès (rôles déclarés dans la section `roles`) ;
2. compare les droits réellement accordés (annuaire des accès) à ces règles et
   liste les privilèges en trop ;
3. regarde l'usage réel et propose de retirer les droits inutilisés (moindre privilège) ;
4. ne retire rien tout seul : il PROPOSE, le propriétaire du produit ou le DPD décide,
   comme le prévoient les contrats (firstLevelApprovers, secondLevelApprovers).

Méthodes :
- A : contrat seul (ce que le contrat ne prévoit pas est refusé) ;
- B : usage seul (un droit inutilisé depuis 90 jours est retiré) ;
- C : contrat + usage (un usage hors contrat régulier, au moins 10 jours sur 90,
      est soumis au propriétaire, ici supposé accepté).

Hors contrat, règle simple et explicable : chaque équipe accède aux produits de son
domaine ; les ingénieurs data à tout ; le DPD aux données personnelles.
Ce module ne lit jamais la vérité terrain.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
PII_PRODUCTS = {"service_client.clients_interne", "service_client.tickets"}
DOMAIN_OF = {"ventes.transactions": "ventes", "catalogue.produits": "ventes", "finance.reporting": "finance",
             "service_client.clients_finance": "service_client", "service_client.clients_interne": "service_client",
             "service_client.tickets": "service_client"}
# Ce que chaque contrat publie, et le rôle de l'annuaire correspondant au rôle déclaré dans le contrat.
CONTRACT_PRODUCTS = {"ventes_vers_finance.yaml": ["ventes.transactions"],
                     "service_client_vers_finance.yaml": ["service_client.clients_finance"]}
CONTRACT_ROLE = {"finance_analyste": "finance"}
USAGE_DAYS = 90
REGULAR_DAYS = 10
METHODS = ["A_contrat", "B_usage", "C_contrat_usage"]
LABELS = {"A_contrat": "A · contrat seul", "B_usage": "B · usage seul (90 jours)",
          "C_contrat_usage": "C · contrat + usage régulier validé"}


def contract_rights() -> set[tuple[str, str]]:
    """(rôle, produit) autorisés : contrats, puis règle par domaine et rôles de plateforme."""
    rights = set()
    for name, products in CONTRACT_PRODUCTS.items():
        contract = yaml.safe_load((ROOT / "contracts" / name).read_text(encoding="utf-8"))
        for r in contract.get("roles", []):
            if r.get("access") in ("read", "write") and r["role"] in CONTRACT_ROLE:
                rights |= {(CONTRACT_ROLE[r["role"]], p) for p in products}
    for p, dom in DOMAIN_OF.items():
        rights.add((dom, p))
        rights.add(("data_engineer", p))
        if p in PII_PRODUCTS:
            rights.add(("dpd", p))
    return rights


def excess_privileges(grants: pd.DataFrame) -> pd.DataFrame:
    """Droits accordés dans l'annuaire mais non prévus par les contrats : à proposer au retrait."""
    ok = contract_rights()
    g = grants.copy()
    g["prevu"] = [(r, p) in ok for r, p in zip(g["role"], g["produit"])]
    g["donnees_personnelles"] = g["produit"].isin(PII_PRODUCTS)
    return g[~g["prevu"]].drop(columns="prevu")


@dataclass(frozen=True)
class Settings:
    method: str = "A_contrat"
    usage_days: int = USAGE_DAYS
    regular_days: int = REGULAR_DAYS


def _usage_days(logs: pd.DataFrame, window: int) -> pd.Series:
    """Pour chaque accès : nombre de jours distincts où la personne a utilisé ce produit
    (avec succès) pendant les `window` jours précédents."""
    l = logs[["utilisateur", "produit", "jour", "statut"]].copy()
    used = l[l["statut"] == "accorde"].drop_duplicates(["utilisateur", "produit", "jour"])
    out = pd.Series(0, index=logs.index, dtype=float)
    for (u, p), g in l.groupby(["utilisateur", "produit"]):
        days = np.sort(used.loc[(used["utilisateur"] == u) & (used["produit"] == p), "jour"].to_numpy())
        if not len(days):
            continue
        t = g["jour"].to_numpy()
        hi = np.searchsorted(days, t, side="left")                         # jours strictement avant
        lo = np.searchsorted(days, t - np.timedelta64(window, "D"), side="left")
        out.loc[g.index] = hi - lo
    return out


def decide(logs: pd.DataFrame, s: Settings) -> pd.Series:
    """Pour chaque accès des journaux : True s'il serait AUTORISÉ par la politique."""
    l = logs.copy()
    l["jour"] = pd.to_datetime(l["horodatage"]).dt.normalize()
    rights = contract_rights()
    by_contract = pd.Series([(r, p) in rights for r, p in zip(l["role"], l["produit"])], index=l.index)
    if s.method == "A_contrat":
        return by_contract
    used = _usage_days(l, s.usage_days)
    if s.method == "B_usage":
        return used > 0
    return by_contract | (used >= s.regular_days)
