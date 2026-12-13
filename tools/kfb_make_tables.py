"""Erzeugt bzw. prüft daten/kfb_eingefroren.json: Experiment 2 „Auslastung: Greedy gegen DSATUR“ für jede Reglerstellung n, H der App.

Je n = 4..16, H = 4..12 und Plan-Art (a = 0,50 bis 1,00 in Fünferschritten, fach): 20 Instanzen mit den Zufalls-Seeds
1.000.000 + 100.000·Art-Stufe + 1.000·n + 20·H + Wiederholung (getrennt von Oberfläche und übrigen Messreihen); Ablauf wie in der App
(`kfb_evaluation.analyse` mit zufälliger Reihenfolge). Gespeichert je Zelle: Greedy = Δ, DSATUR = Δ (k von 20) und die Summen der Aufschläge.
Aufruf: python.exe -X utf8 -B tools/kfb_make_tables.py [--check] < /dev/null
"""

import json
import sys
import time

from kfb_mess_basis import DATEN

import kfb_constants as C
import kfb_evaluation as EV

DATEI = DATEN / "kfb_eingefroren.json"


def seed_von(stufe: int, n: int, H: int, r: int) -> int:
    return 1_000_000 + 100_000 * stufe + 1_000 * n + 20 * H + r


def zelle(art: int, stufe: int, n: int, H: int) -> list[int]:
    g = d = sg = sd = 0
    for r in range(C.EINGEFROREN_JE_ZELLE):
        a = EV.analyse(EV.Settings(n, H, art, "zufällig", seed_von(stufe, n, H, r)))
        g += a.greedy_fenster == a.delta
        d += a.dsatur_fenster == a.delta
        sg += a.greedy_fenster - a.delta
        sd += a.dsatur_fenster - a.delta
    return [g, d, sg, sd]


def berechne() -> dict:
    zellen = {}
    for stufe, art in enumerate(C.PLAN_ARTEN):
        for n in range(C.N_MIN, C.N_MAX + 1):
            for H in range(C.H_MIN, C.H_MAX + 1):
                zellen[f"{art}|{n}|{H}"] = zelle(art, stufe, n, H)
    return {"je_zelle": C.EINGEFROREN_JE_ZELLE, "spalten": ["greedy_gleich_delta", "dsatur_gleich_delta", "summe_aufschlag_greedy",
                                                             "summe_aufschlag_dsatur"], "zellen": zellen}


if __name__ == "__main__":
    t0 = time.time()
    neu = berechne()
    if "--check" in sys.argv:
        alt = json.loads(DATEI.read_text(encoding="utf-8"))
        assert alt == neu, "daten/kfb_eingefroren.json weicht von der Neuberechnung ab"
        print(f"GESAMT: {len(neu['zellen'])} Zellen geprüft, 0 Abweichungen ({time.time() - t0:.0f} s)")
    else:
        DATEN.mkdir(exist_ok=True)
        DATEI.write_text(json.dumps(neu, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"GESAMT: {len(neu['zellen'])} Zellen geschrieben ({time.time() - t0:.0f} s)")
