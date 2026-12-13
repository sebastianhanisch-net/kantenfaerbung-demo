"""Messung B4 (Plan Stück 1): Sperrzeiten nur bei Lehrkräften; erklärt eine Zählung jeden unlösbaren Plan? CP-SAT mit und ohne Lastzeile.

Raster wie Plan B4 (Zufalls-Seeds 170000 + 10000·Familie + 1000·n-Stufe + 100·s + Wiederholung; Sperr-Zufallszahlen aus Zufalls-Seed + 7, bei
ganzen Tagen + 38): Familie voll und fach (H = 10); n = 8, 12; P = Δ + s, s = 0, 2; Sperren „einzeln“ (jede Zelle Lehrkraft × Fenster mit
Wahrscheinlichkeit q) oder „tage“ (5 Tage, Fenster p an Tag p·5 // P, jede Lehrkraft fehlt an einem Tag mit Wahrscheinlichkeit q);
q = 0; 0,05; 0,1; 0,2; 0,3, gekoppelt (größeres q sperrt eine Obermenge); je Zelle 20 Instanzen, zusammen 1.600.
Zählung (`kfb_zaehlung.grund_unloesbar`): Lehrkraft mit mehr Stunden als freien Fenstern, sonst Klassen-Zuordnung (Gegenprobe networkx-Fluss).
Exakt: CP-SAT, ein Worker, **deterministische Zeitgrenze 5** (statt 5 s Wanduhr wie im Plan: unter Last mit vier parallelen Bauagenten wäre
eine Wanduhr-Grenze nicht wiederholbar), ohne und mit redundanter Lastzeile je Lehrkraft und Klasse; HiGHS-Gegenprobe (`kfb_exakt.loese`,
60 s) bei „Zählung unauffällig, aber unlösbar“, bei jedem offenen Fall und auf einer 10-%-Stichprobe.

Vorab festgelegt (vor dem Lauf):
  * Gibt es keine unlösbare Instanz ohne Zählargument, bleibt der Reiter „eine Zählung erklärte jeden gemessenen unlösbaren Plan“ (mit Bedingung).
    Gibt es eine, wird sie als Gegenbeispiel gezeigt und der Satz entfällt.
  * Offene CP-SAT-Fälle ohne Zeile, die mit Zeile bewiesen werden: „Modellierungs-Lehre“ mit k von m; gibt es keine offenen, nur ein Absatz ohne Zahl.
  * q = 0 muss immer lösbar sein (König); jede Ausnahme ist ein Fehler.
Aufruf: python.exe -X utf8 -B tools/kfb_mess_sperren.py < /dev/null   (Ausgabe daten/kfb_messung_sperren.json und .txt)
"""

import time

import networkx as nx
from kfb_mess_basis import Checks, schreibe

import kfb_exakt as EX
import kfb_instanzen as I
import kfb_zaehlung as Z
from kfb_rng import SplitMix64

DET_LIMIT = 5.0
QS = [0.0, 0.05, 0.1, 0.2, 0.3]


def fluss_ok(vf, n, P, gesp, c):
    G = nx.DiGraph()
    need = 0
    for (t, cc), v in vf.items():
        if cc != c:
            continue
        need += v
        G.add_edge("s", ("t", t), capacity=v)
        for p in range(P):
            if (t, p) not in gesp:
                G.add_edge(("t", t), ("p", p), capacity=1)
    for p in range(P):
        G.add_edge(("p", p), "z", capacity=1)
    return need == 0 or nx.maximum_flow_value(G, "s", "z") >= need


def cpsat(vf, n, P, gesp, zeile, seed):
    from ortools.sat.python import cp_model

    m = cp_model.CpModel()
    y = {}
    for (t, c), v in sorted(vf.items()):
        vs = []
        for p in range(P):
            if (t, p) not in gesp:
                y[t, c, p] = m.NewBoolVar("")
                vs.append(y[t, c, p])
        m.Add(sum(vs) == v)
    for seite in (0, 1):
        gr = {}
        for k, var in y.items():
            gr.setdefault((k[seite], k[2]), []).append(var)
        for vs in gr.values():
            if len(vs) > 1:
                m.AddAtMostOne(vs)
    if zeile:
        for seite in (0, 1):
            last = {}
            for (t, c), v in vf.items():
                last[(t, c)[seite]] = last.get((t, c)[seite], 0) + v
            for x, v in last.items():
                m.Add(sum(var for k, var in y.items() if k[seite] == x) == v)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_deterministic_time = DET_LIMIT
    s.parameters.random_seed = seed
    st = s.Solve(m)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        plan = [k for k, var in y.items() if s.Value(var)]
        return "lösbar", plan
    return ("unlösbar" if st == cp_model.INFEASIBLE else "offen"), None


def pruefe(vf, P, gesp, plan):
    got = {}
    belegt = set()
    for t, c, p in plan:
        if p >= P or (t, p) in gesp or ("L", t, p) in belegt or ("K", c, p) in belegt:
            return False
        belegt.add(("L", t, p))
        belegt.add(("K", c, p))
        got[t, c] = got.get((t, c), 0) + 1
    return got == vf


def main():
    chk = Checks()
    t0 = time.time()
    rows = []
    audit = SplitMix64(999)
    for fi, fam in enumerate(["voll", "fach"]):
        for ni, n in enumerate([8, 12]):
            for s in (0, 2):
                for modell in ("einzeln", "tage"):
                    for r in range(20):
                        seed = 170000 + 10000 * fi + 1000 * ni + 100 * s + r
                        st = I.erzeuge(fam, n, 10, 1.0, SplitMix64(seed))
                        vf = I.vielfachheit(st)
                        P = I.delta(st) + s
                        ur = SplitMix64(seed + 7 + (31 if modell == "tage" else 0))
                        if modell == "einzeln":
                            u = {(t, p): ur.random() for t in range(n) for p in range(P)}
                        else:
                            ud = {(t, d): ur.random() for t in range(n) for d in range(5)}
                            u = {(t, p): ud[t, p * 5 // P] for t in range(n) for p in range(P)}
                        for q in QS:
                            gesp = {k for k, v in u.items() if v < q}
                            grund, _ = Z.grund_unloesbar(vf, n, P, gesp)
                            if grund != "lehrkraft":
                                fl = all(fluss_ok(vf, n, P, gesp, c) for c in range(n))
                                chk(fl == (grund == "keiner"), f"Klassen-Zuordnung gegen networkx {seed} q={q}")
                            a, sa = cpsat(vf, n, P, gesp, False, seed)
                            b, sb = cpsat(vf, n, P, gesp, True, seed)
                            for x in (sa, sb):
                                if x is not None:
                                    chk(pruefe(vf, P, gesp, x), f"Lösung ungültig {seed} q={q}")
                            chk({a, b} != {"lösbar", "unlösbar"}, f"Formulierungen widersprechen {seed} q={q}")
                            if grund != "keiner":
                                chk("lösbar" not in (a, b), f"Zählung sagt unlösbar, CP-SAT lösbar {seed} q={q}")
                            if q == 0.0:
                                chk(a == "lösbar" or b == "lösbar", f"ohne Sperren nicht gelöst {seed}")
                            wahr = a if a != "offen" else b
                            hi = ""
                            if (grund == "keiner" and wahr == "unlösbar") or "offen" in (a, b) or audit.random() < 0.10:
                                e = EX.loese(vf, n, P, gesp, zeitlimit=60.0)
                                hi = {"zulässig": "lösbar", "optimal": "lösbar"}.get(e.status, e.status)
                                if wahr != "offen" and hi != "offen":
                                    chk(hi == wahr, f"HiGHS {hi} gegen CP-SAT {wahr} {seed} q={q}")
                                if wahr == "offen":
                                    wahr = hi
                            rows.append(dict(fam=fam, n=n, s=s, modell=modell, q=q, grund=grund, a=a, b=b, wahr=wahr, hi=hi,
                                             anteil=len(gesp) / (n * P)))
                print(f"{fam} n={n} s={s} fertig nach {time.time() - t0:.0f} s", flush=True)

    L = ["kfb_mess_sperren: je Zeile 20 Instanzen",
         "fam;n;s;modell;q;Anteil gesperrter Zellen;lösbar;Lehrkraft-Zählung;nur Klassen-Zuordnung;ohne Zählargument unlösbar;offen ohne Zeile;offen mit Zeile"]
    for fam in ["voll", "fach"]:
        for n in [8, 12]:
            for s in (0, 2):
                for modell in ("einzeln", "tage"):
                    for q in QS:
                        c = [x for x in rows if (x["fam"], x["n"], x["s"], x["modell"], x["q"]) == (fam, n, s, modell, q)]
                        L.append(f"{fam};{n};{s};{modell};{q};{sum(x['anteil'] for x in c) / len(c):.3f};{sum(x['wahr'] == 'lösbar' for x in c)}/20;"
                                 f"{sum(x['grund'] == 'lehrkraft' for x in c)};{sum(x['grund'] == 'klasse' for x in c)};"
                                 f"{sum(x['grund'] == 'keiner' and x['wahr'] == 'unlösbar' for x in c)};{sum(x['a'] == 'offen' for x in c)};"
                                 f"{sum(x['b'] == 'offen' for x in c)}")
    unl = [x for x in rows if x["wahr"] == "unlösbar"]
    L.append(f"Gesamt: {len(rows)} Instanzen, unlösbar {len(unl)}, Lehrkraft-Zählung {sum(x['grund'] == 'lehrkraft' for x in unl)}, "
             f"nur Klassen-Zuordnung {sum(x['grund'] == 'klasse' for x in unl)}, ohne Zählargument {sum(x['grund'] == 'keiner' for x in unl)}; "
             f"ungeklärt {sum(x['wahr'] == 'offen' for x in rows)}")
    oa = [x for x in rows if x["a"] == "offen"]
    L.append(f"CP-SAT offen ohne Zeile {len(oa)}, mit Zeile {sum(x['b'] == 'offen' for x in rows)}; ohne Zeile offen, mit Zeile bewiesen "
             f"{sum(x['b'] != 'offen' for x in oa)}; nur mit Zeile offen {sum(x['b'] == 'offen' and x['a'] != 'offen' for x in rows)}")
    L.append(f"HiGHS-Gegenproben: {sum(1 for x in rows if x['hi'])}")
    L.append(f"Laufzeit {time.time() - t0:.1f} s")
    L.append(chk.report())
    txt = "\n".join(L)
    schreibe("kfb_messung_sperren", {"zeilen": rows, "pruefungen": chk.n, "fehler": chk.fail, "det_limit": DET_LIMIT}, txt)
    print(txt)


if __name__ == "__main__":
    main()
