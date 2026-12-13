"""Messung B1 (Plan Stück 1): Greedy, DSATUR und König auf erfundenen Plänen, mit den Modulen der Demo neu gemessen.

Raster A (wie Plan B1, Zufalls-Seeds 110000 + 10000·Familie + 1000·n-Stufe + 100·H-Stufe + Wiederholung): Familien voll, a = 0,95, 0,9, 0,8,
fach; n = 8, 16, 32 (Lehrkräfte = Klassen); H = 6, 12, 24; je Zelle 20 Instanzen, je Familie 180.
Raster B (wie Plan „unter 80 %“, Zufalls-Seeds 200000 + 10000·a-Stufe + …): a = 0,5, 0,6, 0,7, 0,8; dasselbe n-H-Raster.
Ablauf je Instanz: Plan erzeugen, zufällige Reihenfolge ziehen, Greedy (zufällig und klassenweise), König mit Δ Fenstern in beiden
Reihenfolgen, DSATUR (Zufallswerte für Gleichstände aus demselben Generator). Jede Färbung prüft `kfb_pruefer.pruefe_plan`.
Zähleinheiten: Fenster über Δ; Instanzen mit Greedy = Δ (k von 180); Reparaturen (Stunden ohne gemeinsames freies Fenster) je 100 Stunden;
umgefärbte Stunden je Reparatur.

Vorab festgelegt (vor dem Lauf):
  * König liefert in jeder Instanz eine gültige Färbung mit genau Δ Fenstern; jede Abweichung ist ein Fehler.
  * Stimmen die Zählungen mit dem Plan überein (gleicher Erzeuger, gleiche Zufalls-Seeds), gelten die Planzahlen als bestätigt; weicht eine ab,
    gilt die neue Zahl und die Abweichung kommt in README und Bericht.
  * Kernbotschaft „Greedy fand Δ bei voll ausgelasteten Plänen in keinem von 180“ gilt nur, wenn hier 0 von 180 herauskommt; sonst k von 180.
  * Kipp-Regel für Greedy (Plan, an01): kleinstes a mit Greedy = Δ in mindestens 90 von 180.
Aufruf: python.exe -X utf8 -B tools/kfb_mess_kern.py < /dev/null   (Ausgabe daten/kfb_messung_kern.json und .txt)
"""

import time

from kfb_mess_basis import Checks, mean_se, schreibe

import kfb_dsatur as DS
import kfb_greedy as G
import kfb_instanzen as I
import kfb_kempe as KE
import kfb_pruefer as PR
from kfb_rng import SplitMix64

NS = [8, 16, 32]
HS = [6, 12, 24]
REPS = 20
RASTER_A = [("voll", 1.0), ("aus", 0.95), ("aus", 0.9), ("aus", 0.8), ("fach", 1.0)]
RASTER_B = [0.5, 0.6, 0.7, 0.8]


def familie_name(fam, a):
    return "voll" if fam == "voll" else ("fach" if fam == "fach" else f"a={a}")


def instanz(fam, a, n, H, seed, chk):
    rng = SplitMix64(seed)
    st = I.erzeuge("fach" if fam == "fach" else "voll", n, H, a if fam == "aus" else 1.0, rng)
    D = I.delta(st)
    m = len(st)
    zuf = G.reihenfolge_zufall(m, rng)
    kw = G.reihenfolge_klassenweise(st)
    row = dict(n=n, H=H, seed=seed, m=m, D=D, kd=I.knoten_mit_grad_delta(st))
    for name, order in (("z", zuf), ("k", kw)):
        g = G.greedy(st, order)
        ok, _ = PR.pruefe_plan(st, g)
        k = PR.benutzte_fenster(g)
        chk(ok and k >= D and k <= max(2 * D - 1, 0), f"Greedy {name} {seed}: gültig, Δ <= Fenster <= 2Δ - 1")
        row["g" + name] = k
        f, rep = KE.koenig(st, order, D)
        ok2, _ = PR.pruefe_plan(st, f, P=D)
        chk(ok2 and PR.benutzte_fenster(f) == D, f"König nicht Δ {seed} {name}")
        row["rep" + name] = len(rep)
        row["rec" + name] = sum(len(r.pfad) for r in rep)
    ds = DS.dsatur(st, n, rng)
    ok3, _ = PR.pruefe_plan(st, ds)
    chk(ok3 and PR.benutzte_fenster(ds) >= D, f"DSATUR {seed}")
    row["ds"] = PR.benutzte_fenster(ds)
    return row


def main():
    chk = Checks()
    t0 = time.time()
    rows = []
    for fi, (fam, a) in enumerate(RASTER_A):
        for ni, n in enumerate(NS):
            for hi, H in enumerate(HS):
                for r in range(REPS):
                    row = instanz(fam, a, n, H, 110000 + 10000 * fi + 1000 * ni + 100 * hi + r, chk)
                    row.update(raster="A", fam=familie_name(fam, a))
                    rows.append(row)
    for ai, a in enumerate(RASTER_B):
        for ni, n in enumerate(NS):
            for hi, H in enumerate(HS):
                for r in range(REPS):
                    row = instanz("aus", a, n, H, 200000 + 10000 * ai + 1000 * ni + 100 * hi + r, chk)
                    row.update(raster="B", fam=familie_name("aus", a))
                    rows.append(row)

    L = ["kfb_mess_kern (je Zelle 20 Instanzen; Aufschlag = Fenster - Δ, Mittel ± Standardfehler)",
         "raster;fam;n;H;Stunden;Δ;Knoten mit Grad Δ;Greedy zufällig;=Δ;klassenweise;DSATUR;=Δ;Reparaturen je 100 Stunden;umgefärbt je Reparatur"]
    fams = [("A", familie_name(f, a)) for f, a in RASTER_A] + [("B", familie_name("aus", a)) for a in RASTER_B]
    for ras, fam in fams:
        for n in NS:
            for H in HS:
                c = [x for x in rows if x["raster"] == ras and x["fam"] == fam and x["n"] == n and x["H"] == H]
                gz = [x["gz"] - x["D"] for x in c]
                gk = [x["gk"] - x["D"] for x in c]
                ds = [x["ds"] - x["D"] for x in c]
                rp = sum(x["repz"] for x in c)
                rc = sum(x["recz"] for x in c)
                p100 = mean_se([100 * x["repz"] / x["m"] for x in c])[0]
                L.append(f"{ras};{fam};{n};{H};{mean_se([x['m'] for x in c])[0]:.0f};{mean_se([x['D'] for x in c])[0]:.1f};"
                         f"{mean_se([x['kd'] for x in c])[0]:.1f};{mean_se(gz)[0]:.2f}±{mean_se(gz)[1]:.2f};{sum(v == 0 for v in gz)}/20;"
                         f"{mean_se(gk)[0]:.2f}±{mean_se(gk)[1]:.2f};{mean_se(ds)[0]:.2f}±{mean_se(ds)[1]:.2f};{sum(v == 0 for v in ds)}/20;"
                         f"{p100:.2f};{rc / max(rp, 1):.2f}")
    L.append("Je Familie (180 Instanzen):")
    for ras, fam in fams:
        fr = [x for x in rows if x["raster"] == ras and x["fam"] == fam]
        gz = [x["gz"] - x["D"] for x in fr]
        d = [x["gz"] - x["ds"] for x in fr]
        L.append(f"{ras} {fam}: Greedy = Δ {sum(v == 0 for v in gz)}/180, größter Aufschlag {max(gz)}; DSATUR = Δ "
                 f"{sum(x['ds'] == x['D'] for x in fr)}/180; Greedy - DSATUR {mean_se(d)[0]:.2f} ± {mean_se(d)[1]:.2f} "
                 f"(besser/gleich/schlechter {sum(v > 0 for v in d)}/{sum(v == 0 for v in d)}/{sum(v < 0 for v in d)}); "
                 f"mit Reparatur {sum(x['repz'] > 0 for x in fr)}/180")
    L.append(f"Laufzeit {time.time() - t0:.1f} s")
    L.append(chk.report())
    txt = "\n".join(L)
    schreibe("kfb_messung_kern", {"zeilen": rows, "pruefungen": chk.n, "fehler": chk.fail}, txt)
    print(txt)


if __name__ == "__main__":
    main()
