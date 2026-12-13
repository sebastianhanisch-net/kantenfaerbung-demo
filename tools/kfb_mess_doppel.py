"""Messung B5 (Plan Stück 1): Doppelstunden (zwei Fenster am Stück) in voll ausgelasteten Plänen, mit und ohne Tagesgrenze.

Raster wie Plan B5 (Zufalls-Seeds 180000 + 10000·n-Stufe + 1000·k-Stufe + 100·r-Stufe + 50·s + Wiederholung): voller Plan mit H = P - s
Stunden je Knoten, 5 Tage zu k Fenstern (P = 5k); jedes Paar mit m >= 2 Stunden bekommt floor(m/2)-mal mit Wahrscheinlichkeit r eine
Doppelstunde statt zweier Einzelstunden. n = 4, 6; k = 4, 5; r = 0,25; 0,5; 1,0; s = 0, 1; Tagesgrenze ja/nein; je Zelle 20, zusammen 960.
Zählung je Knoten: Doppelstunden d <= Tage · floor(k/2) und 2d + Einzelstunden <= P (ohne Tagesgrenze: d <= floor(P/2)).
Exakt: CP-SAT (ein Worker, deterministische Zeitgrenze 10); HiGHS-Gegenprobe bei „Zählung unauffällig, aber unlösbar“, bei offenen Fällen
und auf einer 10-%-Stichprobe. Jeder gefundene Plan geht durch `kfb_pruefer.pruefe_doppelstunden`.

Vorab festgelegt (vor dem Lauf): Ist jede unlösbare Instanz durch die Zählung erklärt, heißt der Absatz „Doppelstunden kosten in vollen Plänen
nur, was eine Zählung zeigt“ (mit Bedingung k, Tagesgrenze). Gibt es Instanzen ohne Zählargument, werden sie mit k von m und Zelle genannt;
ein Einzelfall ist kein Härtebeleg.
Aufruf: python.exe -X utf8 -B tools/kfb_mess_doppel.py < /dev/null   (Ausgabe daten/kfb_messung_doppel.json und .txt)
"""

import time

import numpy as np
from kfb_mess_basis import Checks, schreibe

import kfb_instanzen as I
import kfb_pruefer as PR
from kfb_rng import SplitMix64


def bauen(n, H, r, rng):
    st = I.erzeuge("voll", n, H, 1.0, rng)
    vf = I.vielfachheit(st)
    doppel, einzel = {}, {}
    for e in sorted(vf):
        m = vf[e]
        d = sum(1 for _ in range(m // 2) if rng.random() < r)
        doppel[e] = d
        einzel[e] = m - 2 * d
    return doppel, einzel


def starts(P, k, tag):
    return [p for p in range(P) if p % k <= k - 2] if tag else list(range(P - 1))


def zaehlung_ok(doppel, einzel, n, P, k, tag):
    tage = P // k if tag else 1
    pro_tag = (k // 2) if tag else (P // 2)
    for seite in (0, 1):
        for x in range(n):
            d = sum(v for e, v in doppel.items() if e[seite] == x)
            s = sum(v for e, v in einzel.items() if e[seite] == x)
            if d > tage * pro_tag or 2 * d + s > P:
                return False
    return True


def cpsat(doppel, einzel, n, P, k, tag, seed):
    from ortools.sat.python import cp_model

    m = cp_model.CpModel()
    x, y, occ = {}, {}, {}
    for e, d in sorted(doppel.items()):
        if d:
            vs = []
            for p in starts(P, k, tag):
                x[e, p] = m.NewBoolVar("")
                vs.append(x[e, p])
                for q in (p, p + 1):
                    occ.setdefault(("L", e[0], q), []).append(x[e, p])
                    occ.setdefault(("K", e[1], q), []).append(x[e, p])
            m.Add(sum(vs) == d)
    for e, s in sorted(einzel.items()):
        if s:
            vs = []
            for p in range(P):
                y[e, p] = m.NewBoolVar("")
                vs.append(y[e, p])
                occ.setdefault(("L", e[0], p), []).append(y[e, p])
                occ.setdefault(("K", e[1], p), []).append(y[e, p])
            m.Add(sum(vs) == s)
    for vs in occ.values():
        if len(vs) > 1:
            m.AddAtMostOne(vs)
    so = cp_model.CpSolver()
    so.parameters.num_workers = 1
    so.parameters.max_deterministic_time = 10.0
    so.parameters.random_seed = seed
    r = so.Solve(m)
    if r in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        bel = [(e[0], e[1], p, 2) for (e, p), v in x.items() if so.Value(v)] + [(e[0], e[1], p, 1) for (e, p), v in y.items() if so.Value(v)]
        return "lösbar", bel
    return ("unlösbar" if r == cp_model.INFEASIBLE else "offen"), None


def highs(doppel, einzel, n, P, k, tag):
    import highspy

    cols = [("D", e, p) for e, d in sorted(doppel.items()) if d for p in starts(P, k, tag)]
    cols += [("E", e, p) for e, s in sorted(einzel.items()) if s for p in range(P)]
    idx = {c: i for i, c in enumerate(cols)}
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("time_limit", 60.0)
    nv = len(cols)
    h.addVars(nv, np.zeros(nv), np.ones(nv))
    h.changeColsIntegrality(nv, np.arange(nv, dtype=np.int32), np.array([highspy.HighsVarType.kInteger] * nv))
    for typ, menge, rng_p in (("D", doppel, starts(P, k, tag)), ("E", einzel, list(range(P)))):
        for e, v in sorted(menge.items()):
            if v:
                c = [idx[typ, e, p] for p in rng_p]
                h.addRow(v, v, len(c), np.array(c, dtype=np.int32), np.ones(len(c)))
    gruppen = {}
    for (typ, e, p), i in idx.items():
        for q in ((p, p + 1) if typ == "D" else (p,)):
            gruppen.setdefault(("L", e[0], q), []).append(i)
            gruppen.setdefault(("K", e[1], q), []).append(i)
    for c in gruppen.values():
        if len(c) > 1:
            h.addRow(0, 1, len(c), np.array(c, dtype=np.int32), np.ones(len(c)))
    h.run()
    s = h.getModelStatus()
    return {highspy.HighsModelStatus.kOptimal: "lösbar", highspy.HighsModelStatus.kInfeasible: "unlösbar"}.get(s, "offen")


def main():
    chk = Checks()
    t0 = time.time()
    rows = []
    audit = SplitMix64(4242)
    for ni, n in enumerate([4, 6]):
        for ki, k in enumerate([4, 5]):
            for ri, r in enumerate([0.25, 0.5, 1.0]):
                for s in (0, 1):
                    for tag in (True, False):
                        for rep in range(20):
                            seed = 180000 + 10000 * ni + 1000 * ki + 100 * ri + 50 * s + rep
                            P = 5 * k
                            doppel, einzel = bauen(n, P - s, r, SplitMix64(seed))
                            loc = zaehlung_ok(doppel, einzel, n, P, k, tag)
                            res, bel = cpsat(doppel, einzel, n, P, k, tag, seed)
                            if bel is not None:
                                ok, _ = PR.pruefe_doppelstunden(bel, P, k if tag else None)
                                zahl_d = {}
                                for t_, c_, p_, lang in bel:
                                    zahl_d[(t_, c_, lang)] = zahl_d.get((t_, c_, lang), 0) + 1
                                soll = {(e[0], e[1], 2): v for e, v in doppel.items() if v}
                                soll.update({(e[0], e[1], 1): v for e, v in einzel.items() if v})
                                chk(ok and zahl_d == soll, f"Plan ungültig {seed}")
                            if not loc:
                                chk(res != "lösbar", f"Zählung verletzt, aber lösbar {seed}")
                            hi = ""
                            if (loc and res == "unlösbar") or res == "offen" or audit.random() < 0.10:
                                hi = highs(doppel, einzel, n, P, k, tag)
                                if res != "offen" and hi != "offen":
                                    chk(hi == res, f"HiGHS {hi} gegen CP-SAT {res} {seed}")
                            wahr = res if res != "offen" else (hi or "offen")
                            rows.append(dict(n=n, k=k, r=r, s=s, tag=tag, loc=loc, res=res, wahr=wahr, hi=hi, seed=seed,
                                             anteil=2 * sum(doppel.values()) / (n * (P - s))))
            print(f"n={n} k={k} fertig nach {time.time() - t0:.0f} s", flush=True)

    L = ["kfb_mess_doppel: je Zeile 20 Instanzen (voll ausgelastet, 5 Tage zu k Fenstern)",
         "n;k;r;s;Tagesgrenze;Anteil Stunden in Doppelstunden;lösbar;Zählung verletzt;Zählung ok aber unlösbar;offen"]
    for n in [4, 6]:
        for k in [4, 5]:
            for r in [0.25, 0.5, 1.0]:
                for s in (0, 1):
                    for tag in (True, False):
                        c = [x for x in rows if (x["n"], x["k"], x["r"], x["s"], x["tag"]) == (n, k, r, s, tag)]
                        L.append(f"{n};{k};{r};{s};{'ja' if tag else 'nein'};{sum(x['anteil'] for x in c) / len(c):.2f};"
                                 f"{sum(x['wahr'] == 'lösbar' for x in c)}/20;{sum(not x['loc'] for x in c)};"
                                 f"{sum(x['loc'] and x['wahr'] == 'unlösbar' for x in c)};{sum(x['wahr'] == 'offen' for x in c)}")
    for tag in (True, False):
        c = [x for x in rows if x["tag"] == tag]
        L.append(f"Tagesgrenze {'ja' if tag else 'nein'}: lösbar {sum(x['wahr'] == 'lösbar' for x in c)}/{len(c)}, Zählung verletzt "
                 f"{sum(not x['loc'] for x in c)}, Zählung ok aber unlösbar {sum(x['loc'] and x['wahr'] == 'unlösbar' for x in c)}, "
                 f"offen {sum(x['wahr'] == 'offen' for x in c)}")
    L.append(f"HiGHS-Gegenproben: {sum(1 for x in rows if x['hi'])}")
    L.append(f"Laufzeit {time.time() - t0:.1f} s")
    L.append(chk.report())
    txt = "\n".join(L)
    schreibe("kfb_messung_doppel", {"zeilen": rows, "pruefungen": chk.n, "fehler": chk.fail}, txt)
    print(txt)


if __name__ == "__main__":
    main()
