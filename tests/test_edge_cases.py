"""Randfälle: eine Stunde, Lehrkraft ohne Stunde, alle Stunden bei einem Paar, P = Δ mit Sperre, leerer Plan."""

import kfb_dsatur as DS
import kfb_evaluation as EV
import kfb_exakt as EX
import kfb_greedy as G
import kfb_instanzen as I
import kfb_kempe as KE
import kfb_pruefer as PR
import kfb_zaehlung as Z
from kfb_rng import SplitMix64


def test_eine_stunde():
    st = [(0, 0)]
    assert I.delta(st) == 1 and G.greedy(st, [0]) == [0] and KE.koenig(st, [0], 1)[0] == [0]
    assert DS.dsatur(st, 1, SplitMix64(1)) == [0]


def test_lehrkraft_ohne_stunde():
    st = [(0, 0), (0, 1)]
    f, rep = KE.koenig(st, [0, 1], 2)
    assert PR.pruefe_plan(st, f, P=2)[0] and rep == []
    assert Z.lehrkraft_engpass(I.vielfachheit(st), 3, 2, {(2, 0), (2, 1)}) is None   # Lehrkraft 2 hat keine Stunde: Sperre egal


def test_alle_stunden_bei_einem_paar():
    st = [(1, 1)] * 5
    assert I.delta(st) == 5 and G.fensterzahl(G.greedy(st, range(5))) == 5
    f, _ = KE.koenig(st, range(5), 5)
    assert sorted(f) == [0, 1, 2, 3, 4]


def test_p_gleich_delta_mit_sperre_unloesbar_gegenprobe_zum_satz():
    """„Δ reichen immer“ gilt nur ohne Sperren: mit P = Δ und einer Sperre bei einer Lehrkraft mit Δ Stunden geht es nicht."""
    st = I.erzeuge("voll", 4, 4, 1.0, SplitMix64(9001))
    vf = I.vielfachheit(st)
    assert Z.grund_unloesbar(vf, 4, 4, {(0, 2)})[0] == "lehrkraft"
    assert EX.loese(vf, 4, 4, {(0, 2)}).status == "unlösbar"
    assert EX.loese(vf, 4, 4).status in ("zulässig", "optimal")


def test_leerer_plan():
    assert I.delta([]) == 0 and G.fensterzahl([]) == 0 and DS.dsatur([], 3, SplitMix64(1)) == []
    assert EX.loese({}, 3, 2).status == "optimal"
    assert EV.verdict_delta(0, 0, 0, 0, 0, "zufällig")[0] == "info"


def test_kleinste_reglerwerte_der_app():
    a = EV.analyse(EV.Settings(4, 4, 50, "zufällig", 0))
    assert a.greedy_fenster >= a.delta and PR.benutzte_fenster(a.koenig) == a.delta
