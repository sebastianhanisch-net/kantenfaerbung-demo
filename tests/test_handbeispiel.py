"""Handbeispiel (Plan `handbeispiele_01.py`): jede Zahl der Mini-Schule mit den Modulen der Demo, Erwartung von Hand bzw. per Aufzählung.

Wahrheit ist die Aufzählung in `orakel.py` (Rückverfolgung, unabhängig vom Code der Demo)."""

import itertools

import pytest

import kfb_ausfall as AU
import kfb_greedy as G
import kfb_instanzen as I
import kfb_kempe as KE
import kfb_pruefer as PR
import kfb_zaehlung as Z
from conftest import MINI, MINI_STUNDEN_JE_PAAR
from orakel import alle_plaene, paarplaene

PLAN_A = [0, 1, 2, 3, 2, 3, 1, 0, 3, 0, 1, 2]      # Handbeispiel Teil B, Stunden in der Reihenfolge von MINI


def test_mini_schule_der_demo_ist_die_des_handbeispiels():
    assert list(I.MINI_SCHULE) == MINI
    assert I.delta(MINI) == 4 and len(MINI) == 12


def test_drei_fenster_reichen_nicht_vier_reichen_mit_36_plaenen():
    assert alle_plaene(MINI, 3) == []
    p4 = alle_plaene(MINI, 4)
    assert len(p4) % 8 == 0                        # 2!·2!·2!: die Doppelstunden-Paare sind austauschbar
    assert paarplaene(MINI_STUNDEN_JE_PAAR, 4) == len(p4) // 8 == 36


def test_greedy_klasse_fuer_klasse_braucht_fuenf_fenster():
    g = G.greedy(MINI, range(len(MINI)))
    assert g == [0, 1, 2, 3, 2, 0, 1, 4, 3, 4, 0, 1]
    assert G.reihenfolge_klassenweise(MINI) == list(range(12))   # die Liste steht schon Klasse für Klasse
    assert PR.pruefe_plan(MINI, g)[0] and G.fensterzahl(g) == 5
    assert MINI[7] == (2, 1) and g[7] == 4                       # der Engpass: (C, 7b)


def test_koenig_braucht_eine_reparatur_mit_pfad_aus_einer_stunde():
    f, rep = KE.koenig(MINI, range(len(MINI)), 4, protokoll=True)
    assert f == PLAN_A
    assert PR.pruefe_plan(MINI, f, P=4)[0]
    assert len(rep) == 1
    r = rep[0]
    assert (MINI[r.stunde], r.a, r.b) == ((2, 1), 0, 3)
    assert [MINI[i] for i in r.pfad] == [(1, 1)]                 # (B, 7b) wandert von 0 nach 3
    assert r.vorher[r.pfad[0]] == 0 and f[r.pfad[0]] == 3
    assert tuple(f) in set(alle_plaene(MINI, 4))


def test_bei_vier_fenstern_ist_jede_einzelsperre_unloesbar():
    v = I.vielfachheit(MINI)
    for t in range(3):
        for k in range(4):
            assert alle_plaene(MINI, 4, {(t, k)}) == []
            assert Z.lehrkraft_engpass(v, 3, 4, {(t, k)}) == (t, 4, 3)


def _plan_b():
    b = list(PLAN_A)
    b[MINI.index((2, 0))] = 4                       # (C, 7a) von 3 nach 4
    return b


def test_ausfall_kempe_drei_minimum_zwei():
    b = _plan_b()
    assert PR.pruefe_plan(MINI, b, P=5)[0]
    ausfall = next(i for i, s in enumerate(MINI) if s == (0, 0) and b[i] == 1)   # A fällt in Fenster 1 aus
    versuche = AU.alle_kempe_reparaturen(MINI, b, ausfall, 5)
    assert [v.b for v in versuche] == [4]
    k = versuche[0]
    assert PR.pruefe_plan(MINI, list(k.fenster), P=5, gesperrt={(0, 1)})[0]
    assert k.verschoben == 3
    assert [MINI[i] for i in k.pfad] == [(2, 0), (2, 2)]           # (C, 7a) 4 -> 1, (C, 7c) 1 -> 4
    alle = alle_plaene(MINI, 5, {(0, 1)})
    assert len(alle) == 9312
    assert len({tuple(tuple(PR.paar_fenster(MINI, f)[p]) for p in sorted(MINI_STUNDEN_JE_PAAR)) for f in alle}) == 1164
    assert min(PR.verschobene_stunden(MINI, b, f) for f in alle) == 2


def test_zwei_sperren_bei_a_unloesbar_je_eine_bei_a_und_b_loesbar():
    assert alle_plaene(MINI, 5, {(0, 0), (0, 1)}) == []
    assert Z.grund_unloesbar(I.vielfachheit(MINI), 3, 5, {(0, 0), (0, 1)})[0] == "lehrkraft"
    assert alle_plaene(MINI, 5, {(0, 0), (1, 1)})


def _doppel_lagen(P, tag, anzahl):
    z = 0
    for starts in itertools.combinations(range(P), anzahl):
        bel = [(0, j, s, 2) for j, s in enumerate(starts)]
        z += PR.pruefe_doppelstunden(bel, P, tag)[0]
    return z


def test_doppelstunden_tagesgrenze():
    assert _doppel_lagen(6, 3, 3) == 0           # 2 Tage zu 3 Fenstern: 3 Doppelstunden unmöglich, obwohl 6 Stunden = 6 Fenster
    assert _doppel_lagen(6, None, 3) == 1        # ohne Tagesgrenze genau eine Lage
    assert _doppel_lagen(8, 4, 4) == 1           # 2 Tage zu 4 Fenstern: 4 Doppelstunden passen


LUECKE = [(t, c) for t in range(2) for c in range(3)]   # A und B je eine Stunde in 7a, 7b, 7c (Δ = 3)


def _lueckenlos(f, nur_klassen):
    knoten = [("K", c) for c in range(3)] + ([] if nur_klassen else [("L", t) for t in range(2)])
    for art, v in knoten:
        ks = [k for (t, c), k in zip(LUECKE, f) if (c if art == "K" else t) == v]
        if PR.luecken(ks):
            return False
    return True


@pytest.mark.parametrize("nur_klassen", [False, True])
def test_lueckenlos_bei_delta_unmoeglich(nur_klassen):
    plaene = alle_plaene(LUECKE, 3)
    assert plaene and not any(_lueckenlos(f, nur_klassen) for f in plaene)


def test_lueckenlos_mit_vier_fenstern_zwoelf_plaene():
    assert sum(_lueckenlos(f, False) for f in alle_plaene(LUECKE, 4)) == 12
    assert _lueckenlos([0, 1, 2, 1, 2, 3], False)
