"""Mécanisme 10 : variables causales, décisions, simulation des coûts et des erreurs graves."""

import numpy as np
import pandas as pd

from mechanisms.monitoring import storage_tiering as S

TABLES = pd.DataFrame({"table": ["chaude", "annuelle", "morte"], "taille_go": [10.0, 100.0, 1000.0]})


def reads_of() -> pd.DataFrame:
    days = pd.date_range("2024-01-01", "2026-12-31", freq="D")
    rows = [(d, "chaude", 3) for d in days if d.weekday() < 5]
    rows += [(d, "annuelle", 2) for d in days if d.month == 4 and 10 <= d.day <= 14]
    rows += [(d, "morte", 1) for d in days if d < pd.Timestamp("2024-03-01")]
    return pd.DataFrame(rows, columns=["date", "table", "nb_lectures"])


def test_les_variables_ne_regardent_que_le_passe():
    r = reads_of()
    when = pd.Timestamp("2025-04-01")
    X = S.features(r, TABLES, when).set_index("table")
    future_only = r[r["date"] >= when]
    X2 = S.features(pd.concat([r[r["date"] < when], future_only.assign(nb_lectures=999)]), TABLES, when)
    assert X.reset_index().equals(X2)                                # le futur ne change rien
    assert X.loc["annuelle", "lectures_saison_an_1"] == 10           # avril 2024 : 5 jours x 2
    assert X.loc["morte", "jours_depuis_derniere"] > 365
    assert list(S.label(r, TABLES, when)) == [r[(r.date >= when) & (r.date < when + pd.Timedelta(days=90)) &
                                                 (r.table == t)].nb_lectures.sum() for t in TABLES.table]


def test_la_regle_A_envoie_l_annuelle_au_froid_et_C_la_protege():
    r = reads_of()
    X = S.features(r, TABLES, pd.Timestamp("2025-03-01"))
    tier_a, _ = S.decide(X, S.Settings("A"))
    assert list(tier_a) == ["chaud", "froid", "froid"]
    p0 = np.array([0.0, 0.99, 0.99])
    tier_c, proposed = S.decide(X, S.Settings("C", p_zero=0.9), p0)
    assert list(tier_c) == ["chaud", "tiede", "froid"]                # prudence calendaire sur l'annuelle
    assert list(proposed) == [False, True, True]                      # les deux propositions vont au Data Owner


def test_simulation_cout_et_erreur_grave():
    r = reads_of()
    plan = {pd.Timestamp("2025-04-01"): {"chaude": "chaud", "annuelle": "froid", "morte": "froid"}}
    sim = S.simulate(r, TABLES, plan, "2025-04-01", "2025-04-30")
    assert [e["table"] for e in sim["erreurs_graves"]] == ["annuelle"]          # lue le 10 avril
    assert abs(sim["restauration"] - 100 * S.RESTORE) < 1e-9
    # avril : chaude en chaud, morte en froid ; annuelle froide du 1er au 10 (jour de la lecture compris) puis chaude 20 jours
    expected = 10 * S.PRICE["chaud"] + 1000 * S.PRICE["froid"] + 100 * (10 * S.PRICE["froid"] + 20 * S.PRICE["chaud"]) / 30
    assert abs(sim["stockage"] - expected) < 1e-6
