"""Messung B3 (Plan Stück 1): eine Lehrkraft fällt in einer ihrer Stunden aus. Kempe-Kette gegen Minimum gegen Neuplan.

Raster wie Plan B3 (Zufalls-Seeds 160000 + 10000·Familie + 1000·n-Stufe + 100·H-Stufe + 50·s + Wiederholung): Familie voll und a = 0,9;
n = 8, 16; H = 6, 12; Puffer s = 0, 1 (P = Δ + s Fenster); je Zelle 20 Instanzen, zusammen 320.
Plan A = König mit P Fenstern in zufälliger Reihenfolge. Ausfall: zufällige Lehrkraft mit weniger als P Stunden („Luft“), zufällige ihrer
Stunden; gibt es keine solche Lehrkraft (voll, s = 0), zählt die Instanz als „nach Zählung unlösbar“ (Gegenprobe HiGHS).
Zähleinheit: verschobene Stunden (Stunde, deren altes Fenster im neuen Plan beim selben Paar fehlt; `kfb_pruefer.verschobene_stunden`).
Verfahren: Kempe erste (kleinstes freies b), Kempe beste (jedes b); Minimum per HiGHS (`kfb_exakt.loese` mit Ziel), Gegenprobe CP-SAT (ein Worker)
mit demselben Ziel; Neuplan = Plan ohne Blick auf den alten: HiGHS ohne Ziel (so rechnet die App) und CP-SAT ohne Ziel (so maß der Plan).

Vorab festgelegt (vor dem Lauf):
  * Satz: Hat die Lehrkraft Luft und keine weitere Sperre, findet Kempe immer eine gültige Reparatur (jede Ausnahme ist ein Fehler).
  * Kempe beste ist nie besser als das Minimum (sonst Fehler im Minimum); HiGHS und CP-SAT liefern dasselbe Minimum, wo beide optimal melden.
  * „Kempe findet das Minimum in k von 240“ und „Neuplan verschiebt x bis y %“ werden mit den neuen Zahlen geschrieben, für beide Neuplan-Löser.
Aufruf: python.exe -X utf8 -B tools/kfb_mess_ausfall.py < /dev/null   (Ausgabe daten/kfb_messung_ausfall.json und .txt)
"""

import time

from kfb_mess_basis import Checks, mean_se, schreibe

import kfb_ausfall as AU
import kfb_exakt as EX
import kfb_greedy as G
import kfb_instanzen as I
import kfb_kempe as KE
import kfb_pruefer as PR
from kfb_rng import SplitMix64


def cp_plan(vielfach, n, P, gesperrt, alt, ziel, seed):
    from ortools.sat.python import cp_model

    m = cp_model.CpModel()
    y = {}
    for (t, c), v in sorted(vielfach.items()):
        vs = []
        for p in range(P):
            if (t, p) not in gesperrt:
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
    if ziel:
        m.Maximize(sum(var for k, var in y.items() if k[2] in alt.get((k[0], k[1]), [])))
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_time_in_seconds = 20.0
    s.parameters.random_seed = seed
    st = s.Solve(m)
    if st == cp_model.INFEASIBLE:
        return "unlösbar", None
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return "offen", None
    plan = {}
    for k, var in y.items():
        if s.Value(var):
            plan.setdefault((k[0], k[1]), []).append(k[2])
    return ("optimal" if st == cp_model.OPTIMAL and ziel else "zulässig"), {p: sorted(v) for p, v in plan.items()}


def main():
    chk = Checks()
    t0 = time.time()
    rows = []
    for fi, fam in enumerate(["voll", "a=0.9"]):
        for ni, n in enumerate([8, 16]):
            for hi, H in enumerate([6, 12]):
                for s in (0, 1):
                    for r in range(20):
                        seed = 160000 + 10000 * fi + 1000 * ni + 100 * hi + r + 50 * s
                        rng = SplitMix64(seed)
                        st = I.erzeuge("voll", n, H, 1.0 if fam == "voll" else 0.9, rng)
                        D = I.delta(st)
                        P = D + s
                        o = G.reihenfolge_zufall(len(st), rng)
                        fen, _ = KE.koenig(st, o, P)
                        chk(PR.pruefe_plan(st, fen, P=P)[0], f"Plan A ungültig {seed}")
                        gl, _ = I.grade(st, n)
                        luft = [t for t in range(n) if 0 < gl[t] < P]
                        vf = I.vielfachheit(st)
                        alt = PR.paar_fenster(st, fen)
                        row = dict(fam=fam, n=n, H=H, s=s, seed=seed, m=len(st))
                        if not luft:
                            t = rng.below(n)
                            e_i = next(i for i, e in enumerate(st) if e[0] == t)
                            sp = {(t, fen[e_i])}
                            chk(EX.loese(vf, n, P, sp).status == "unlösbar", f"voll ohne Luft, aber HiGHS lösbar {seed}")
                            row["fall"] = "zaehlung"
                            rows.append(row)
                            continue
                        t = luft[rng.below(len(luft))]
                        mine = [i for i, e in enumerate(st) if e[0] == t]
                        e_i = mine[rng.below(len(mine))]
                        sp = {(t, fen[e_i])}
                        versuche = AU.alle_kempe_reparaturen(st, fen, e_i, P)
                        chk(len(versuche) > 0, f"keine freie Farbe trotz Luft {seed}")
                        for v in versuche:
                            chk(PR.pruefe_plan(st, list(v.fenster), P=P, gesperrt=sp)[0], f"Kempe-Plan ungültig {seed} b={v.b}")
                        ergH = EX.loese(vf, n, P, sp, alt=alt, zeitlimit=60.0)
                        chk(ergH.status == "optimal", f"HiGHS {ergH.status} {seed}")
                        fH = EX.als_fensterliste(st, ergH.plan)
                        chk(PR.pruefe_plan(st, fH, P=P, gesperrt=sp)[0], f"HiGHS-Plan ungültig {seed}")
                        mini = PR.verschobene_stunden(st, fen, fH)
                        chk(mini == len(st) - ergH.behalten, f"Zielwert HiGHS passt nicht zum Prüfer {seed}")
                        stC, planC = cp_plan(vf, n, P, sp, alt, True, seed)
                        if stC == "optimal":
                            chk(PR.verschobene_stunden(st, fen, EX.als_fensterliste(st, planC)) == mini, f"Minimum CP gegen HiGHS {seed}")
                        nH = EX.loese(vf, n, P, sp, zeitlimit=60.0)
                        fN = EX.als_fensterliste(st, nH.plan)
                        chk(PR.pruefe_plan(st, fN, P=P, gesperrt=sp)[0], f"Neuplan HiGHS ungültig {seed}")
                        stN, planN = cp_plan(vf, n, P, sp, alt, False, seed)
                        fC = EX.als_fensterliste(st, planN)
                        chk(PR.pruefe_plan(st, fC, P=P, gesperrt=sp)[0], f"Neuplan CP ungültig {seed}")
                        kb = min(v.verschoben for v in versuche)
                        chk(kb >= mini, f"Kempe unter Minimum {seed}")
                        row.update(fall="ok", k_erste=versuche[0].verschoben, k_beste=kb, mini=mini, cp=stC,
                                   neu_h=PR.verschobene_stunden(st, fen, fN), neu_cp=PR.verschobene_stunden(st, fen, fC),
                                   pfad=[len(v.pfad) for v in versuche])
                        rows.append(row)
        print(f"{fam} fertig nach {time.time() - t0:.0f} s", flush=True)

    L = ["kfb_mess_ausfall (je Zelle 20 Instanzen): verschobene Stunden",
         "fam;n;H;s;Stunden;nach Zählung unlösbar;Minimum (Mittel, max);Kempe beste (Mittel, max);Kempe beste = Minimum;Kempe erste (Mittel, max);"
         "Neuplan HiGHS (Mittel);Neuplan CP-SAT (Mittel);Minimum = 1"]
    for fam in ["voll", "a=0.9"]:
        for n in [8, 16]:
            for H in [6, 12]:
                for s in (0, 1):
                    c = [x for x in rows if x["fam"] == fam and x["n"] == n and x["H"] == H and x["s"] == s]
                    ok = [x for x in c if x["fall"] == "ok"]
                    if not ok:
                        L.append(f"{fam};{n};{H};{s};{c[0]['m']};{len(c)}/{len(c)};-;-;-;-;-;-;-")
                        continue
                    f = lambda k: f"{mean_se([x[k] for x in ok])[0]:.2f}, {max(x[k] for x in ok)}"  # noqa: E731
                    L.append(f"{fam};{n};{H};{s};{mean_se([x['m'] for x in c])[0]:.0f};{len(c) - len(ok)}/{len(c)};{f('mini')};{f('k_beste')};"
                             f"{sum(x['k_beste'] == x['mini'] for x in ok)}/{len(ok)};{f('k_erste')};{mean_se([x['neu_h'] for x in ok])[0]:.1f};"
                             f"{mean_se([x['neu_cp'] for x in ok])[0]:.1f};{sum(x['mini'] == 1 for x in ok)}/{len(ok)}")
    ok = [x for x in rows if x["fall"] == "ok"]
    d = [x["k_beste"] - x["mini"] for x in ok]
    L.append(f"Gesamt: reparierbar {len(ok)} von {len(rows)}; Kempe beste = Minimum {sum(v == 0 for v in d)}/{len(ok)}; "
             f"Kempe beste - Minimum {mean_se(d)[0]:.2f} ± {mean_se(d)[1]:.2f} (max {max(d)}); CP-SAT optimal {sum(x['cp'] == 'optimal' for x in ok)}/{len(ok)}")
    L.append(f"Laufzeit {time.time() - t0:.1f} s")
    L.append(chk.report())
    txt = "\n".join(L)
    schreibe("kfb_messung_ausfall", {"zeilen": rows, "pruefungen": chk.n, "fehler": chk.fail}, txt)
    print(txt)


if __name__ == "__main__":
    main()
