"""Einheiten des Kerns an Mini-Instanzen und Eigenschaften auf Zufallsplänen (DEMO-PLAYBOOK §1b)."""

import pytest

import kfb_ausfall as AU
import kfb_dsatur as DS
import kfb_greedy as G
import kfb_instanzen as I
import kfb_kempe as KE
import kfb_pruefer as PR
import kfb_zaehlung as Z
from kfb_rng import SplitMix64


def zufallsplaene(anzahl, start=9000):
    """Abstimm-/Test-Zufalls-Seeds ab 9000 (getrennt von den Messreihen ab 100000)."""
    out = []
    for i in range(anzahl):
        rng = SplitMix64(start + i)
        fam = ("voll", "aus", "fach")[i % 3]
        n, H = 3 + i % 6, 2 + i % 7
        st = I.erzeuge("fach" if fam == "fach" else "voll", n, H, 0.7 if fam == "aus" else 1.0, rng)
        out.append((st, n, rng))
    return out


# --------------------------------------------------------------------------- Erzeuger


def test_voller_plan_hat_genau_h_stunden_je_knoten():
    st = I.erzeuge("voll", 6, 5, 1.0, SplitMix64(3))
    gl, gk = I.grade(st, 6)
    assert gl == [5] * 6 and gk == [5] * 6 and I.delta(st) == 5 and I.knoten_mit_grad_delta(st) == 12


def test_fach_plan_jede_klasse_h_stunden_in_hoechstens_acht_faechern():
    st = I.erzeuge("fach", 8, 12, 1.0, SplitMix64(5))
    _, gk = I.grade(st, 8)
    assert gk == [12] * 8
    for c in range(8):
        assert len({t for t, cc in st if cc == c}) <= 8


def test_auslastung_duennt_aus_und_ist_wiederholbar():
    a = I.erzeuge("voll", 8, 8, 0.5, SplitMix64(11))
    assert a == I.erzeuge("voll", 8, 8, 0.5, SplitMix64(11))
    assert 0 < len(a) < 64


# --------------------------------------------------------------------------- Greedy


def test_erstes_freies_fenster():
    assert G.erstes_freies_fenster({0, 1}, {2}) == 3
    assert G.erstes_freies_fenster(set(), set()) == 0
    assert G.erstes_freies_fenster({1}, {0}) == 2


def test_greedy_zwischen_delta_und_2delta_minus_1():
    for st, _n, rng in zufallsplaene(120):
        D = I.delta(st)
        for order in (G.reihenfolge_zufall(len(st), rng), G.reihenfolge_klassenweise(st)):
            f = G.greedy(st, order)
            assert PR.pruefe_plan(st, f)[0]
            assert D <= G.fensterzahl(f) <= 2 * D - 1


# --------------------------------------------------------------------------- König und Kempe


def test_koenig_braucht_genau_delta_auf_200_plaenen():
    for st, _n, rng in zufallsplaene(200, 9500):
        D = I.delta(st)
        f, rep = KE.koenig(st, G.reihenfolge_zufall(len(st), rng), D)
        assert PR.pruefe_plan(st, f, P=D)[0] and PR.benutzte_fenster(f) == D


def test_kempe_tausch_erhaelt_gueltigkeit():
    for st, _n, rng in zufallsplaene(60, 9800):
        P = I.delta(st) + 1                 # mit einem Fenster mehr fehlt jeder Klasse eine Farbe b: Pfad statt Kreis (Vorbedingung)
        f, _ = KE.koenig(st, range(len(st)), P)
        bl, bk = KE.belegung(st, f)
        c = st[0][1]
        a = f[0]
        b = next(k for k in range(P) if k not in bk[c])
        pfad = KE.wechselpfad(st, bl, bk, c, a, b)
        assert pfad and pfad[0] == bk[c][a] and len(pfad) <= len(st)
        KE.tausche(st, f, bl, bk, pfad, a, b)
        assert PR.pruefe_plan(st, f, P=P)[0]


def test_koenig_mit_weniger_als_delta_bricht_ab():
    st = [(0, 0), (0, 1), (0, 2)]
    with pytest.raises(ValueError):
        KE.koenig(st, range(3), 2)


# --------------------------------------------------------------------------- DSATUR


def test_dsatur_gueltig_und_mindestens_delta():
    for st, n, rng in zufallsplaene(80, 9200):
        f = DS.dsatur(st, n, rng)
        assert PR.pruefe_plan(st, f)[0] and PR.benutzte_fenster(f) >= I.delta(st)


def test_dsatur_waehlt_groesste_saettigung():
    import numpy as np

    assert DS.naechste_stunde(np.array([0, 1, 2]), np.array([1, 3, 2]), np.array([5, 0, 9]), np.array([0.1, 0.2, 0.3])) == 1
    # Gleichstand in der Sättigung: größerer Grad gewinnt
    assert DS.naechste_stunde(np.array([0, 1]), np.array([2, 2]), np.array([1, 4]), np.array([0.9, 0.1])) == 1


# --------------------------------------------------------------------------- Prüfer


def test_pruefer_lehnt_jede_verletzung_ab():
    st = [(0, 0), (0, 1), (1, 0)]
    assert PR.pruefe_plan(st, [0, 1, 1])[0]
    assert not PR.pruefe_plan(st, [0, 0, 1])[0]          # Lehrkraft 0 doppelt
    assert not PR.pruefe_plan(st, [0, 1, 0])[0]          # Klasse 0 doppelt
    assert not PR.pruefe_plan(st, [0, 1, 2], P=2)[0]     # Fenster 2 bei P = 2
    assert not PR.pruefe_plan(st, [0, 1, 1], gesperrt={(1, 1)})[0]
    assert not PR.pruefe_plan(st, [0, -1, 1])[0]


def test_verschobene_stunden_paar_ebene():
    st = [(0, 0), (0, 0), (1, 1)]
    assert PR.verschobene_stunden(st, [0, 1, 0], [1, 0, 0]) == 0    # gleiche Stunden eines Paares sind austauschbar
    assert PR.verschobene_stunden(st, [0, 1, 0], [2, 0, 3]) == 2


def test_luecken():
    assert PR.luecken([0, 1, 2]) == 0 and PR.luecken([0, 2]) == 1 and PR.luecken([]) == 0


# --------------------------------------------------------------------------- Zählung


def test_lehrkraft_engpass_und_klassen_zuordnung():
    vf = {(0, 0): 2, (1, 0): 1}
    assert Z.lehrkraft_engpass(vf, 2, 3, {(0, 0), (0, 1)}) == (0, 2, 1)
    assert Z.lehrkraft_engpass(vf, 2, 3, {(0, 0)}) is None
    # Klasse 0 braucht 3 Fenster; Lehrkraft 0 nur in 1, 2 frei, Lehrkraft 1 nur in 1 frei: 3 Stunden auf 2 Fenster
    assert not Z.klasse_zuordenbar(vf, 0, 3, {(0, 0), (1, 0), (1, 2)})
    assert Z.grund_unloesbar(vf, 2, 3, {(0, 0), (1, 0), (1, 2)})[0] == "klasse"
    assert Z.klasse_zuordenbar(vf, 0, 3, set())


# --------------------------------------------------------------------------- Ausfall


def test_kempe_reparatur_ist_gueltig_auf_zufallsplaenen():
    for st, n, rng in zufallsplaene(60, 9300):
        D = I.delta(st)
        P = D + 1
        f, _ = KE.koenig(st, range(len(st)), P)
        i = rng.below(len(st))
        t = st[i][0]
        versuche = AU.alle_kempe_reparaturen(st, f, i, P)
        assert versuche, "mit Puffer hat jede Lehrkraft ein freies Fenster"
        for v in versuche:
            assert PR.pruefe_plan(st, list(v.fenster), P=P, gesperrt={(t, f[i])})[0]
            assert v.verschoben == PR.verschobene_stunden(st, f, list(v.fenster)) >= 1
            assert v.verschoben <= len(v.pfad) + 1


def test_kempe_reparatur_auf_belegtes_fenster_bricht_ab():
    st = [(0, 0), (0, 1)]
    with pytest.raises(ValueError):
        AU.kempe_reparatur(st, [0, 1], 0, 1)
