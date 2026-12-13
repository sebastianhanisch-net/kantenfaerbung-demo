"""Zufalls-Seeds der Presets nach fester Regel wählen (vor dem Lauf festgelegt).

Regel: je Preset der kleinste Zufalls-Seed ab 1, bei dem der Plan zeigt, was die Hilfe sagt:
  * Voll ausgelastet: Greedy > Δ.
  * Halb ausgelastet: Greedy = Δ.
  * fach: Greedy = Δ, Δ kommt von einer Lehrkraft, alle Klassen darunter.
  * Klasse für Klasse: Aufschlag Greedy − Δ größer als bei den drei anderen Presets (mit deren gewählten Seeds).
Gibt nur aus, ändert keine Datei.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import kfb_evaluation as EV  # noqa: E402
import kfb_instanzen as I  # noqa: E402


def a(n, H, art, r, seed):
    return EV.analyse(EV.Settings(n, H, art, r, seed))


def erster(bed, n, H, art, r):
    for s in range(1, 9000):
        x = a(n, H, art, r, s)
        if bed(x):
            return s, x
    raise SystemExit("kein Seed")


def fach_ok(x):
    gl, gk = I.grade(list(x.stunden), x.settings.n)
    return x.greedy_fenster == x.delta and max(gl) == x.delta and max(gk) < x.delta


s1, x1 = erster(lambda x: x.greedy_fenster > x.delta, 8, 8, 100, "zufällig")
s2, x2 = erster(lambda x: x.greedy_fenster == x.delta, 8, 8, 50, "zufällig")
s3, x3 = erster(fach_ok, 8, 8, 0, "zufällig")
m = max(x.greedy_fenster - x.delta for x in (x1, x2, x3))
s4, x4 = erster(lambda x: x.greedy_fenster - x.delta > m, 16, 12, 100, "klassenweise")
for name, s, x in (("voll", s1, x1), ("halb", s2, x2), ("fach", s3, x3), ("klassenweise", s4, x4)):
    print(name, "seed", s, "Δ", x.delta, "Greedy", x.greedy_fenster)
