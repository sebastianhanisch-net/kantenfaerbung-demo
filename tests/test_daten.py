"""Eingefrorene Daten: Prüfzähler ohne Fehler, Umfang wie im Messplan, und Stichproben werden mit dem Code der Demo neu gerechnet."""

import sys
from pathlib import Path

import pytest

import kfb_befunde as B
import kfb_constants as C

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))


@pytest.mark.parametrize("name, zeilen", [("kfb_messung_kern", 1620), ("kfb_messung_ausfall", 320), ("kfb_messung_sperren", 1600),
                                          ("kfb_messung_doppel", 960), ("kfb_messung_lueckenlos", 360)])
def test_messung_ohne_fehler_und_vollstaendig(name, zeilen):
    d = B.lade(name)
    assert d["fehler"] == 0 and d["pruefungen"] > zeilen and len(d["zeilen"]) == zeilen


def test_eingefrorene_tabelle_deckt_jede_reglerstellung():
    z = B.lade("kfb_eingefroren")["zellen"]
    assert len(z) == len(C.PLAN_ARTEN) * (C.N_MAX - C.N_MIN + 1) * (C.H_MAX - C.H_MIN + 1)
    assert all(0 <= v[0] <= 20 and 0 <= v[1] <= 20 for v in z.values())


@pytest.mark.parametrize("art, n, H", [(100, 8, 8), (50, 4, 4), (80, 16, 12), (C.FACH, 12, 6), (65, 9, 11)])
def test_stichprobe_der_eingefrorenen_tabelle_neu_gerechnet(art, n, H):
    import kfb_make_tables as T

    stufe = C.PLAN_ARTEN.index(art)
    assert T.zelle(art, stufe, n, H) == B.lade("kfb_eingefroren")["zellen"][f"{art}|{n}|{H}"]


def test_stichprobe_der_kernmessung_neu_gerechnet():
    import kfb_mess_basis
    import kfb_mess_kern as K

    rows = B.lade("kfb_messung_kern")["zeilen"]
    for r in rows[::97]:
        fam, a = ("voll", 1.0) if r["fam"] == "voll" else (("fach", 1.0) if r["fam"] == "fach" else ("aus", float(r["fam"][2:])))
        neu = K.instanz(fam, a, r["n"], r["H"], r["seed"], kfb_mess_basis.Checks())
        assert all(neu[k] == r[k] for k in neu), r["seed"]
