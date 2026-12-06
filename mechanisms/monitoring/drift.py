"""Mécanisme 2 : surveiller les dérives des données publiées par les Ventes.

Une dérive est un changement d'ensemble qu'aucune règle ligne par ligne ne voit :
chaque vente paraît normale, mais quelque chose a bougé (un prix gonflé dans un
segment, une source qui n'envoie plus, des champs qui se vident, un canal qui
prend toute la place).

Chaque jour, pour chaque segment (catégorie × pays), on compare les 7 derniers
jours (la FENÊTRE) aux 28 jours qui les précèdent (la RÉFÉRENCE). Quatre
indicateurs sont suivis : le volume de ventes, le prix unitaire, le taux de
champs vides et la répartition par canal.

Trois méthodes (journal de bord, « Étape 6a ») :
- A, règles du contrat : volume à plus de X % de la référence, champs vides en hausse ;
- B, tests statistiques : PSI et test de Kolmogorov-Smirnov (prix), PSI (canal,
     champs vides), test de Poisson (volume) ;
- C, CUSUM (Page, 1954) : cumul des petits écarts quotidiens jusqu'à un seuil.
Option « calendrier » : ignorer les alertes pendant les périodes commerciales
connues (soldes, Black Friday, Noël), que le Data Steward connaît d'avance.

Ce module ne lit jamais la vérité terrain. Calculs : numpy ; scipy seulement pour
les lois de probabilité (Kolmogorov-Smirnov, Poisson).
"""

from dataclasses import dataclass
from datetime import timedelta

import numpy as np
import pandas as pd
from scipy import stats

from data_generation import config as C

CATEGORIES = [c.name for c in C.CATEGORIES]
COUNTRIES = list(C.COUNTRIES)
CHANNELS = ["Web", "Mobile", "Magasin"]
WINDOW, REFERENCE = 7, 28
EPS = 1e-4


def monitored_rows(tx: pd.DataFrame) -> pd.DataFrame:
    """Les ventes surveillées : une ligne par vente, avec son segment et ses indicateurs.

    Seules les valeurs conformes au référentiel du contrat forment un segment (les
    autres relèvent du mécanisme 1). Un champ vide (client ou montant) compte
    comme « vide » ; le prix unitaire est en euros (CHF convertis), en logarithme.
    """
    s = tx[(tx["type_transaction"] == "vente") & tx["categorie"].isin(CATEGORIES) & tx["pays"].isin(COUNTRIES)].copy()
    s["jour"] = pd.to_datetime(s["date_transaction"]).dt.normalize()
    s["segment"] = s["categorie"] + " · " + s["pays"]
    s["vide"] = s["client_id"].isna() | s["montant"].isna()
    eur = s["montant"] / np.where(s["devise"] == "CHF", C.EUR_TO_CHF, 1.0)
    unit = eur / s["quantite"].where(s["quantite"] > 0)
    s["log_prix"] = np.log10(unit.where(unit > 0))
    return s[["transaction_id", "jour", "segment", "vide", "log_prix", "canal"]]


def _psi(ref: np.ndarray, cur: np.ndarray) -> float:
    """Indice de stabilité : somme de (part actuelle − part de référence) × ln(rapport)."""
    ref, cur = ref + EPS, cur + EPS
    ref, cur = ref / ref.sum(), cur / cur.sum()
    return float(np.sum((cur - ref) * np.log(cur / ref)))


def _psi_numeric(ref_vals: np.ndarray, cur_vals: np.ndarray, bins: int = 10) -> float:
    edges = np.unique(np.quantile(ref_vals, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    return _psi(np.histogram(ref_vals, edges)[0].astype(float), np.histogram(cur_vals, edges)[0].astype(float))


@dataclass
class Settings:
    method: str = "A_regles"          # A_regles, B_tests, C_cusum
    calendar: bool = False
    volume_ratio: float = 0.30        # A : écart de volume toléré
    empty_rise: float = 0.05          # A : hausse tolérée du taux de champs vides (en points)
    psi: float = 0.25                 # B : seuil PSI (0,25 = « changement important », usage bancaire)
    alpha: float = 0.01               # B : risque des tests, divisé par le nombre de segments (Bonferroni)
    min_count: int = 10               # A et B : ventes minimales (fenêtre et référence) pour juger un segment
    cusum_k: float = 0.5              # C : écart toléré, en écarts-types (valeur classique)
    cusum_h: float = 5.0              # C : seuil d'alerte, en écarts-types cumulés (valeur classique)


def _windows(days: pd.DatetimeIndex):
    for d in days[REFERENCE + WINDOW - 1:]:
        cur = (d - timedelta(days=WINDOW - 1), d)
        ref = (d - timedelta(days=WINDOW + REFERENCE - 1), d - timedelta(days=WINDOW))
        yield d, cur, ref


def _between(df, span):
    return df[(df["jour"] >= span[0]) & (df["jour"] <= span[1])]


def window_stats(rows: pd.DataFrame, min_count: int = 10) -> pd.DataFrame:
    """Pour chaque segment et chaque jour : les statistiques fenêtre contre référence.

    Calculées une seule fois ; les méthodes A et B n'y appliquent ensuite que leurs seuils.
    """
    out = []
    days = pd.date_range(rows["jour"].min(), rows["jour"].max())
    for seg, g in rows.groupby("segment"):
        g = g.sort_values("jour")
        for d, cur, ref in _windows(days):
            w, r = _between(g, cur), _between(g, ref)
            expected = len(r) * WINDOW / REFERENCE
            rec = {"segment": seg, "jour": d, "n": len(w), "attendu": expected,
                   "ecart_volume": abs(len(w) / expected - 1) if expected > 0 else 0.0,
                   "p_volume": min(1.0, 2 * min(stats.poisson.cdf(len(w), expected),
                                                stats.poisson.sf(len(w) - 1, expected))) if expected > 0 else 1.0,
                   "hausse_vides": (w["vide"].mean() if len(w) else 0.0) - (r["vide"].mean() if len(r) else 0.0),
                   "psi_prix": 0.0, "p_ks_prix": 1.0, "psi_canal": 0.0, "psi_vides": 0.0}
            if len(w) >= min_count and len(r) >= min_count:
                pw, pr = w["log_prix"].dropna().to_numpy(), r["log_prix"].dropna().to_numpy()
                if len(pw) >= min_count and len(pr) >= min_count:
                    rec["psi_prix"] = _psi_numeric(pr, pw)
                    rec["p_ks_prix"] = float(stats.ks_2samp(pr, pw).pvalue)
                cw = w["canal"].value_counts().reindex(CHANNELS, fill_value=0).to_numpy(float)
                cr = r["canal"].value_counts().reindex(CHANNELS, fill_value=0).to_numpy(float)
                rec["psi_canal"] = _psi(cr, cw)
                vw = np.array([(~w["vide"]).sum(), w["vide"].sum()], float)
                vr = np.array([(~r["vide"]).sum(), r["vide"].sum()], float)
                rec["psi_vides"] = _psi(vr, vw) if rec["hausse_vides"] > 0 else 0.0
            out.append(rec)
    return pd.DataFrame(out)


def _alerts(ws: pd.DataFrame, masks: dict) -> list[dict]:
    out = []
    for ind, m in masks.items():
        out += [{"segment": a, "jour": b, "indicateur": ind} for a, b in ws.loc[m, ["segment", "jour"]].itertuples(index=False)]
    return out


def detect_rules(ws: pd.DataFrame, s: Settings) -> list[dict]:
    """A : les règles du contrat. Ni le prix ni la répartition par canal ne sont regardés."""
    big = ws["attendu"] >= s.min_count
    return _alerts(ws, {"volume": big & (ws["ecart_volume"] > s.volume_ratio),
                        "vides": big & (ws["n"] >= s.min_count) & (ws["hausse_vides"] > s.empty_rise)})


def detect_tests(ws: pd.DataFrame, s: Settings) -> list[dict]:
    """B : tests statistiques, avec correction de Bonferroni sur le nombre de segments."""
    alpha = s.alpha / ws["segment"].nunique()
    big = ws["attendu"] >= s.min_count
    both = big & (ws["n"] >= s.min_count)
    return _alerts(ws, {"volume": big & (ws["p_volume"] < alpha),
                        "prix": both & ((ws["psi_prix"] > s.psi) | (ws["p_ks_prix"] < alpha)),
                        "canal": both & (ws["psi_canal"] > s.psi),
                        "vides": both & (ws["psi_vides"] > s.psi)})


def _daily(rows: pd.DataFrame) -> pd.DataFrame:
    days = pd.date_range(rows["jour"].min(), rows["jour"].max())
    g = rows.groupby(["segment", "jour"])
    daily = pd.DataFrame({"volume": g.size(), "prix": g["log_prix"].median(), "vides": g["vide"].mean()})
    for c in CHANNELS:
        daily[f"canal_{c}"] = g["canal"].apply(lambda x, c=c: (x == c).mean())
    idx = pd.MultiIndex.from_product([sorted(rows["segment"].unique()), days], names=["segment", "jour"])
    daily = daily.reindex(idx)
    daily["volume"] = daily["volume"].fillna(0)
    return daily


def detect_cusum(rows: pd.DataFrame, s: Settings) -> list[dict]:
    """CUSUM dans les deux sens sur chaque indicateur quotidien, normalisé par la référence glissante."""
    out = []
    for seg, d in _daily(rows).groupby(level="segment"):
        d = d.droplevel(0)
        for col in d.columns:
            x = d[col]
            mu = x.shift(WINDOW).rolling(REFERENCE, min_periods=REFERENCE // 2).mean()
            sd = x.shift(WINDOW).rolling(REFERENCE, min_periods=REFERENCE // 2).std()
            z = ((x - mu) / sd.where(sd > 0)).to_numpy()
            hi = lo = 0.0
            for i, day in enumerate(d.index):
                if i < REFERENCE + WINDOW - 1 or np.isnan(z[i]):
                    continue
                hi, lo = max(0.0, hi + z[i] - s.cusum_k), max(0.0, lo - z[i] - s.cusum_k)
                if hi > s.cusum_h or lo > s.cusum_h:
                    ind = "canal" if col.startswith("canal_") else col
                    out.append({"segment": seg, "jour": day, "indicateur": ind})
                    hi = lo = 0.0
    return out


def in_commercial_period(day: pd.Timestamp) -> bool:
    """Périodes commerciales connues, plus les 7 jours qui suivent (la fenêtre les contient encore)."""
    return any(pd.Timestamp(p.start) <= day <= pd.Timestamp(p.end) + timedelta(days=WINDOW) for p in C.PERIODS)


def episodes(alerts: list[dict], gap: int = WINDOW) -> pd.DataFrame:
    """Regroupe les alertes d'un même segment et d'un même indicateur, espacées de moins de `gap`
    jours, en un seul épisode : c'est ce que le Data Steward reçoit."""
    if not alerts:
        return pd.DataFrame(columns=["segment", "indicateur", "debut", "fin"])
    a = pd.DataFrame(alerts).drop_duplicates().sort_values(["segment", "indicateur", "jour"])
    rows = []
    for (seg, ind), g in a.groupby(["segment", "indicateur"]):
        start = prev = None
        for day in g["jour"]:
            if start is None or (day - prev).days > gap:
                if start is not None:
                    rows.append({"segment": seg, "indicateur": ind, "debut": start, "fin": prev})
                start = day
            prev = day
        rows.append({"segment": seg, "indicateur": ind, "debut": start, "fin": prev})
    return pd.DataFrame(rows)


def raw_alerts(rows: pd.DataFrame, s: Settings, ws: pd.DataFrame | None = None) -> list[dict]:
    if s.method == "C_cusum":
        alerts = detect_cusum(rows, s)
    else:
        ws = window_stats(rows, s.min_count) if ws is None else ws
        alerts = (detect_rules if s.method == "A_regles" else detect_tests)(ws, s)
    if s.calendar:
        alerts = [a for a in alerts if not in_commercial_period(a["jour"])]
    return alerts


def detect(tx: pd.DataFrame, s: Settings) -> pd.DataFrame:
    """Les épisodes d'alerte envoyés au Data Steward."""
    return episodes(raw_alerts(monitored_rows(tx), s))
