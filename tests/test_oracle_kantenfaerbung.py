"""Orakel gegen die Definition (DEMO-PLAYBOOK §12): Aufzählung, zweiter Löser, networkx-Fluss. Kein Vergleich der Demo mit sich selbst."""

import pytest

import kfb_ausfall as AU
import kfb_exakt as EX
import kfb_greedy as G
import kfb_instanzen as I
import kfb_kempe as KE
import kfb_pruefer as PR
import kfb_zaehlung as Z
from kfb_rng import SplitMix64
from orakel import alle_plaene, kleinste_fensterzahl, min_verschoben


def kleine_plaene(anzahl, start):
    out = []
    for i in range(anzahl):
        rng = SplitMix64(start + i)
        n = 2 + i % 2
        st = [(rng.below(n), rng.below(n)) for _ in range(3 + i % 4)]
        out.append((st, n, rng))
    return out


def test_kleinste_fensterzahl_ist_delta_laut_aufzaehlung():
    """König behauptet: Δ Fenster reichen. Die Aufzählung findet das Minimum ohne jeden Code der Demo."""
    for st, _n, _rng in kleine_plaene(60, 9100):
        D = max(sum(1 for t, _c in st if t == v) for v in range(3))
        D = max(D, max(sum(1 for _t, c in st if c == v) for v in range(3)))
        assert kleinste_fensterzahl(st) == D == I.delta(st)


def test_minimum_highs_gegen_aufzaehlung():
    geprueft = 0
    for st, n, rng in kleine_plaene(40, 9150):
        D = I.delta(st)
        P = D + 1
        f, _ = KE.koenig(st, range(len(st)), P)
        i = rng.below(len(st))
        sperre = {(st[i][0], f[i])}
        wahr = min_verschoben(st, f, P, sperre)
        erg = EX.loese(I.vielfachheit(st), n, P, sperre, alt=PR.paar_fenster(st, f), zeitlimit=30)
        assert erg.status == "optimal"
        assert PR.verschobene_stunden(st, f, EX.als_fensterliste(st, erg.plan)) == wahr
        kempe = min(v.verschoben for v in AU.alle_kempe_reparaturen(st, f, i, P))
        assert kempe >= wahr
        geprueft += 1
    assert geprueft == 40


def test_loesbarkeit_mit_sperren_highs_und_zaehlung_gegen_aufzaehlung():
    for st, n, rng in kleine_plaene(60, 9250):
        P = I.delta(st) + rng.below(2)
        gesperrt = {(t, p) for t in range(n) for p in range(P) if rng.random() < 0.25}
        wahr = bool(alle_plaene(st, P, gesperrt))
        erg = EX.loese(I.vielfachheit(st), n, P, gesperrt, zeitlimit=30)
        assert (erg.status in ("zulässig", "optimal")) == wahr
        grund, _ = Z.grund_unloesbar(I.vielfachheit(st), n, P, gesperrt)
        if grund != "keiner":
            assert not wahr                       # eine Zählung schließt nur aus, was wirklich unlösbar ist


def test_klassen_zuordnung_gegen_networkx_fluss():
    nx = pytest.importorskip("networkx")
    for i in range(80):
        rng = SplitMix64(9400 + i)
        n, P = 4, 3 + rng.below(3)
        vf = {}
        for _ in range(2 + rng.below(5)):
            p = (rng.below(n), 0)
            vf[p] = vf.get(p, 0) + 1
        gesperrt = {(t, p) for t in range(n) for p in range(P) if rng.random() < 0.4}
        G_ = nx.DiGraph()
        need = 0
        for (t, _c), v in vf.items():
            need += v
            G_.add_edge("s", t, capacity=v)
            for p in range(P):
                if (t, p) not in gesperrt:
                    G_.add_edge(t, ("p", p), capacity=1)
        for p in range(P):
            G_.add_edge(("p", p), "z", capacity=1)
        assert Z.klasse_zuordenbar(vf, 0, P, gesperrt) == (nx.maximum_flow_value(G_, "s", "z") >= need)


def test_minimum_highs_gegen_cpsat():
    cp_model = pytest.importorskip("ortools.sat.python.cp_model")
    for i in range(12):
        rng = SplitMix64(9600 + i)
        st = I.erzeuge("voll", 5, 4, 0.9, rng)
        D = I.delta(st)
        P = D + 1
        f, _ = KE.koenig(st, G.reihenfolge_zufall(len(st), rng), P)
        e = rng.below(len(st))
        sperre = {(st[e][0], f[e])}
        alt = PR.paar_fenster(st, f)
        vf = I.vielfachheit(st)
        erg = EX.loese(vf, 5, P, sperre, alt=alt, zeitlimit=30)
        m = cp_model.CpModel()
        y = {(t, c, p): m.NewBoolVar("") for (t, c) in vf for p in range(P) if (t, p) not in sperre}
        for (t, c), v in vf.items():
            m.Add(sum(y[k] for k in y if k[:2] == (t, c)) == v)
        for seite in (0, 1):
            for x in range(5):
                for p in range(P):
                    vs = [y[k] for k in y if k[seite] == x and k[2] == p]
                    if len(vs) > 1:
                        m.AddAtMostOne(vs)
        m.Maximize(sum(y[k] for k in y if k[2] in alt[k[:2]]))
        s = cp_model.CpSolver()
        s.parameters.num_workers = 1
        assert s.Solve(m) == cp_model.OPTIMAL
        assert erg.status == "optimal" and erg.behalten == round(s.ObjectiveValue())
