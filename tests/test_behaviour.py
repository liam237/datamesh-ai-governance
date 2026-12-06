"""Vérifie le mécanisme 6 (mechanisms/consumption/behaviour.py) et ses journaux d'accès."""

import inspect
import pathlib

import pandas as pd

from data_generation import access_logs as AL
from mechanisms.consumption import behaviour as B


def test_le_mecanisme_ne_lit_jamais_la_verite_terrain():
    src = inspect.getsource(B)
    assert "ground_truth" not in src and "acces_scenarios" not in src


def test_cloture_mensuelle_et_astreinte():
    from datetime import date
    assert AL.month_end(date(2025, 1, 31)) and AL.month_end(date(2025, 2, 3)) and not AL.month_end(date(2025, 1, 15))
    assert sum(AL.on_call(r, date(2025, 3, 3)) for r in range(4)) == 1


def _logs():
    rows = []
    for day in pd.date_range("2025-01-01", periods=60):
        for k in range(5):
            rows.append({"horodatage": day + pd.Timedelta(hours=10 + k), "utilisateur": "U001",
                         "produit": "ventes.transactions", "action": "lecture", "lignes": 1000, "statut": "accorde"})
    last = pd.Timestamp("2025-03-01")
    rows += [{"horodatage": last + pd.Timedelta(hours=3), "utilisateur": "U001", "produit": "service_client.tickets",
              "action": "export", "lignes": 2_000_000, "statut": "accorde"}]
    rows += [{"horodatage": last + pd.Timedelta(hours=11), "utilisateur": "U001", "produit": "admin.droits",
              "action": "lecture", "lignes": 1, "statut": "refuse"}] * 4
    return pd.DataFrame(rows)


def test_les_trois_methodes_signalent_la_journee_anormale():
    d = B.daily(_logs())
    target = ("U001", pd.Timestamp("2025-03-01"))
    assert target in B.detect(d, B.Settings("A_regles", hors_heures=1, export_lignes=1e6, refus=3))
    assert target in B.detect(d, B.Settings("B_profil", z=5))
    assert target in B.detect(d, B.Settings("C_isolation", part=0.02))


def test_journaux_reproductibles():
    a, sa = AL.generate("conception")
    b, sb = AL.generate("conception")
    pd.testing.assert_frame_equal(a.head(1000), b.head(1000))
    pd.testing.assert_frame_equal(sa, sb)
    assert len(sa) == AL.N_SCENARIOS


def test_examen_jamais_lance_automatiquement():
    pipeline = (pathlib.Path(__file__).resolve().parents[1] / "pipeline" / "run_all.py").read_text(encoding="utf-8")
    assert "from evaluation." + "final_exam_" + "behaviour" not in pipeline
