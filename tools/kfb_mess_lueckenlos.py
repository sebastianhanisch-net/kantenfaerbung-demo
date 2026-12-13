"""Messung B6 (Plan Stück 1): ein Schultag ohne Springstunden (lückenlos), mit den Erzeugern der Demo.

Raster wie Plan B6 (Zufalls-Seeds 190000 + 1000·a-Stufe + 100·n-Stufe + 50·k-Stufe + Wiederholung): ein Tag mit k Fenstern, voller Tag
(jede Lehrkraft, jede Klasse k Stunden), jede Stunde bleibt mit Wahrscheinlichkeit a; a = 0,7; 0,85; 1,0; n = 4, 6, 8; k = 5, 6; je Zelle 20.
Gemessen: (1) beidseitig lückenlos (Lehrkräfte und Klassen) bei T = Δ, Δ + 1, Δ + 2; (2) nur Klassen lückenlos bei T = Δ: lösbar? kleinste
Zahl Springstunden der Lehrkräfte. Verfahren A: CP-SAT (ein Worker, deterministische Zeitgrenze 10); Verfahren B (andere Formulierung, anderer
Löser): HiGHS mit binärer Farbe je Stunde und Startvariable je Knoten, auf Instanzen mit höchstens 30 Stunden. Eigener Prüfer (`kfb_pruefer`).

Vorab festgelegt (vor dem Lauf): a = 1,0 ist der Kontrollfall (jeder Knoten hat Grad Δ = T, lückenlos ist dann automatisch; jede Abweichung ist
ein Fehler). Die Zahlen „beidseitig lückenlos bei T = Δ in k von 120“ je a werden so geschrieben, wie sie hier herauskommen.
Aufruf: python.exe -X utf8 -B tools/kfb_mess_lueckenlos.py < /dev/null   (Ausgabe daten/kfb_messung_lueckenlos.json und .txt)
"""

import time

import numpy as np
from kfb_mess_basis import Checks, schreibe

import kfb_instanzen as I
import kfb_pruefer as PR
from kfb_rng import SplitMix64


def knoten(st, n):
    out = []
    for seite, art in ((0, "l"), (1, "k")):
        for v in range(n):
            es = [i for i, e in enumerate(st) if e[seite] == v]
            if es:
                out.append((art, v, es))
    return out


def cp_plan(st, n, T, modus, seed):
    from ortools.sat.python import cp_model

    m = cp_model.CpModel()
    c = [m.NewIntVar(0, T - 1, "") for _ in st]
    gaps = []
    for art, _v, es in knoten(st, n):
        d = len(es)
        m.AddAllDifferent([c[i] for i in es])
        if art == "k" or modus == "beid":
            s = m.NewIntVar(0, max(T - d, 0), "")
            for i in es:
                m.Add(c[i] >= s)
                m.Add(c[i] <= s + d - 1)
        else:
            lo = m.NewIntVar(0, T - 1, "")
            hi = m.NewIntVar(0, T - 1, "")
            m.AddMinEquality(lo, [c[i] for i in es])
            m.AddMaxEquality(hi, [c[i] for i in es])
            g = m.NewIntVar(0, T, "")
            m.Add(g == hi - lo + 1 - d)
            gaps.append(g)
    if modus == "klasse":
        m.Minimize(sum(gaps))
    sv = cp_model.CpSolver()
    sv.parameters.num_workers = 1
    sv.parameters.max_deterministic_time = 10.0
    sv.parameters.random_seed = seed
    r = sv.Solve(m)
    if r in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        val = [sv.Value(x) for x in c]
        if modus == "beid":
            return "ja", val
        return ("opt" if r == cp_model.OPTIMAL else "zul"), val
    return ("nein" if r == cp_model.INFEASIBLE else "offen"), None


def highs_beid(st, n, T):
    import highspy

    kn = knoten(st, n)
    E = len(st)
    zidx = {}
    for j, (_a, _v, es) in enumerate(kn):
        if T - len(es) + 1 <= 0:
            return "nein"
        for a in range(T - len(es) + 1):
            zidx[j, a] = E * T + len(zidx)
    nv = E * T + len(zidx)
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("time_limit", 60.0)
    h.addVars(nv, np.zeros(nv), np.ones(nv))
    h.changeColsIntegrality(nv, np.arange(nv, dtype=np.int32), np.array([highspy.HighsVarType.kInteger] * nv))

    def row(cols, vals, lo, hi):
        h.addRow(lo, hi, len(cols), np.array(cols, dtype=np.int32), np.array(vals, dtype=float))

    for e in range(E):
        row([e * T + col for col in range(T)], [1] * T, 1, 1)
    for j, (_a, _v, es) in enumerate(kn):
        d = len(es)
        row([zidx[j, a] for a in range(T - d + 1)], [1] * (T - d + 1), 1, 1)
        for col in range(T):
            erlaubt = [zidx[j, a] for a in range(T - d + 1) if a <= col <= a + d - 1]
            row([i * T + col for i in es] + erlaubt, [1] * len(es) + [-1] * len(erlaubt), -highspy.kHighsInf, 0)
    h.run()
    s = h.getModelStatus()
    return {highspy.HighsModelStatus.kOptimal: "ja", highspy.HighsModelStatus.kInfeasible: "nein"}.get(s, "offen")


def pruefe(st, n, col, beid):
    ok, _ = PR.pruefe_plan(st, col)
    f = 0 if ok else 1
    spr = 0
    for art, _v, es in knoten(st, n):
        g = PR.luecken([col[i] for i in es])
        if art == "k" or beid:
            f += g > 0
        else:
            spr += g
    return f, spr


def main():
    chk = Checks()
    t0 = time.time()
    rows = []
    for ai, a in enumerate([0.7, 0.85, 1.0]):
        for ni, n in enumerate([4, 6, 8]):
            for ki, k in enumerate([5, 6]):
                for rep in range(20):
                    seed = 190000 + 1000 * ai + 100 * ni + 50 * ki + rep
                    st = I.erzeuge("voll", n, k, a, SplitMix64(seed))
                    D = I.delta(st)
                    res = {}
                    for extra in (0, 1, 2):
                        T = D + extra
                        s_, col = cp_plan(st, n, T, "beid", seed)
                        if col:
                            chk(pruefe(st, n, col, True)[0] == 0, f"beid-Plan ungültig {seed}")
                        if len(st) <= 30 and s_ in ("ja", "nein"):
                            hb = highs_beid(st, n, T)
                            if hb != "offen":
                                chk(hb == s_, f"HiGHS {hb} gegen CP {s_} {seed} T={T}")
                        res[extra] = s_
                        if s_ == "ja":
                            break
                    if a == 1.0:
                        chk(res.get(0) == "ja", f"Kontrollfall voll nicht lückenlos {seed}")
                    stk, colk = cp_plan(st, n, D, "klasse", seed)
                    spr = None
                    if colk:
                        f_, spr = pruefe(st, n, colk, False)
                        chk(f_ == 0, f"Klassenplan ungültig {seed}")
                        if res.get(0) == "ja":
                            chk(spr == 0, f"beidseitig lückenlos möglich, aber Springstunden {spr} {seed}")
                    rows.append(dict(a=a, n=n, k=k, m=len(st), D=D, res={str(e): v for e, v in res.items()}, stk=stk, spr=spr, seed=seed))

    L = ["kfb_mess_lueckenlos: je Zeile 20 Instanzen (ein Tag)",
         "a;n;k;Stunden;Δ;beidseitig bei Δ;erst Δ+1;erst Δ+2;nicht bis Δ+2;offen;nur Klassen bei Δ unlösbar;bewiesen;Springstunden>0"]
    for a in [0.7, 0.85, 1.0]:
        for n in [4, 6, 8]:
            for k in [5, 6]:
                c = [x for x in rows if (x["a"], x["n"], x["k"]) == (a, n, k)]
                a0, a1, a2 = (sum(x["res"].get(str(e)) == "ja" for x in c) for e in (0, 1, 2))
                nn = sum(all(x["res"].get(str(e)) == "nein" for e in (0, 1, 2)) for x in c)
                kl = [x for x in c if x["stk"] == "opt"]
                L.append(f"{a};{n};{k};{sum(x['m'] for x in c) / 20:.1f};{sum(x['D'] for x in c) / 20:.2f};{a0}/20;{a1};{a2};{nn};"
                         f"{20 - a0 - a1 - a2 - nn};{sum(x['stk'] == 'nein' for x in c)};{len(kl)};{sum(x['spr'] > 0 for x in kl)}")
    for a in [0.7, 0.85]:
        c = [x for x in rows if x["a"] == a]
        kl = [x for x in c if x["stk"] == "opt"]
        L.append(f"a={a}: beidseitig bei Δ {sum(x['res'].get('0') == 'ja' for x in c)}/{len(c)}, erst Δ+1 {sum(x['res'].get('1') == 'ja' for x in c)}, "
                 f"erst Δ+2 {sum(x['res'].get('2') == 'ja' for x in c)}; nur Klassen bei Δ unlösbar {sum(x['stk'] == 'nein' for x in c)}, "
                 f"Springstunden der Lehrkräfte > 0 in {sum(x['spr'] > 0 for x in kl)}/{len(kl)} bewiesenen")
    L.append(f"Laufzeit {time.time() - t0:.1f} s")
    L.append(chk.report())
    txt = "\n".join(L)
    schreibe("kfb_messung_lueckenlos", {"zeilen": rows, "pruefungen": chk.n, "fehler": chk.fail}, txt)
    print(txt)


if __name__ == "__main__":
    main()
