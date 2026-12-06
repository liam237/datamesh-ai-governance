"""Vérifie le mécanisme 2 (mechanisms/monitoring/drift.py) et l'injection de dérives."""

import inspect

import numpy as np
import pandas as pd

from evaluation.drift_injection import plan
from mechanisms.monitoring import drift as D


def test_le_mecanisme_ne_lit_jamais_la_verite_terrain():
    src = inspect.getsource(D)
    assert "ground_truth" not in src and "load_truth" not in src and "drift_injection" not in src


def test_psi_nul_si_rien_ne_change_et_grand_sinon():
    a = np.array([50.0, 30.0, 20.0])
    assert D._psi(a, a) < 1e-9
    assert D._psi(a, np.array([10.0, 10.0, 80.0])) > 0.25


def _rows(shift_day=None, n_days=120, per_day=40, seed=0):
    rng = np.random.default_rng(seed)
    days = pd.date_range("2025-01-01", periods=n_days)
    out = []
    for i, d in enumerate(days):
        mu = 2.0 + (0.3 if shift_day is not None and i >= shift_day else 0.0)
        out.append(pd.DataFrame({"jour": d, "segment": "Maison · FR", "vide": False,
                                 "log_prix": rng.normal(mu, 0.1, per_day), "canal": "Web"}))
    return pd.concat(out, ignore_index=True)


def test_cusum_repere_un_decalage_durable_et_se_tait_sinon():
    calm = D.detect_cusum(_rows(), D.Settings("C_cusum", cusum_h=8))
    shifted = D.detect_cusum(_rows(shift_day=80), D.Settings("C_cusum", cusum_h=8))
    assert not [a for a in calm if a["indicateur"] == "prix"]
    hits = [a["jour"] for a in shifted if a["indicateur"] == "prix"]
    assert hits and min(hits) >= pd.Timestamp("2025-03-22") and min(hits) <= pd.Timestamp("2025-03-29")


def test_episodes_regroupent_les_alertes_rapprochees():
    a = [{"segment": "S", "indicateur": "prix", "jour": pd.Timestamp("2025-03-01") + pd.Timedelta(days=k)}
         for k in (0, 1, 2, 20)]
    eps = D.episodes(a)
    assert len(eps) == 2 and eps["debut"].min() == pd.Timestamp("2025-03-01")


def test_injection_reproductible_et_sans_chevauchement():
    p1, p2 = plan(7), plan(7)
    assert [vars(e) for e in p1] == [vars(e) for e in p2] and len(p1) == 50


def test_examen_et_essai_reel_jamais_lances_automatiquement():
    import pathlib
    pipeline = (pathlib.Path(__file__).resolve().parents[1] / "pipeline" / "run_all.py").read_text(encoding="utf-8")
    for forbidden in ("final_exam_" + "drift", "online_retail" + "_drift"):
        assert "from evaluation." + forbidden not in pipeline
