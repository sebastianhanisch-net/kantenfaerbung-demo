"""Erfundene Stundenpläne als bipartiter Multigraph: eine Kante (Lehrkraft, Klasse) je Unterrichtsstunde.

Familien (alle mit SplitMix64 aus `kfb_rng.py`, damit gleiche Zufalls-Seeds auf jeder Plattform dieselben Pläne geben):
  * **voll**: n Lehrkräfte, n Klassen, H zufällige Zuordnungen (Permutationen): jede Lehrkraft und jede Klasse hat genau H Stunden.
  * **Auslastung a**: derselbe volle Plan, jede Stunde bleibt mit Wahrscheinlichkeit a (a = 1 ist „voll“).
  * **fach**: jede Klasse hat H Stunden in min(8, H) Fächern, jedes Fach bei einer zufälligen Lehrkraft; Δ kommt dann von wenigen stark
    belasteten Lehrkräften; Δ liegt im Mittel beim 1,5- bis 2,2-Fachen der Klassenlast.
Lehrkräfte und Klassen sind Zahlen 0..n-1; die Namen („Lehrkraft A“, „Klasse 7a“) vergibt nur die Anzeige.
"""

from collections import Counter

FAMILIE_VOLL = "voll"
FAMILIE_FACH = "fach"
FAECHER_MAX = 8

# Mini-Schule des Handbeispiels: Lehrkräfte A, B, C und Klassen 7a, 7b, 7c (je 0, 1, 2), jede mit 4 Stunden; Klasse für Klasse gelistet.
MINI_JE_PAAR = {(0, 0): 2, (0, 1): 1, (0, 2): 1, (1, 0): 1, (1, 1): 2, (1, 2): 1, (2, 0): 1, (2, 1): 1, (2, 2): 2}
MINI_SCHULE = tuple((t, c) for c in range(3) for t in range(3) for _ in range(MINI_JE_PAAR[t, c]))


def voller_plan(n: int, H: int, rng) -> list[tuple[int, int]]:
    """Jede Lehrkraft und jede Klasse genau H Stunden: H zufällige Permutationen Lehrkraft -> Klasse."""
    stunden = []
    for _ in range(H):
        p = list(range(n))
        rng.shuffle(p)
        stunden.extend((t, p[t]) for t in range(n))
    return stunden


def ausduennen(stunden: list[tuple[int, int]], a: float, rng) -> list[tuple[int, int]]:
    """Jede Stunde bleibt mit Wahrscheinlichkeit a (ein Zufallswert je Stunde, in Listenreihenfolge gezogen)."""
    return [s for s in stunden if rng.random() < a]


def fach_plan(n: int, H: int, rng) -> list[tuple[int, int]]:
    """Jede Klasse: H Stunden in min(8, H) Fächern (zufällige Schnitte), jedes Fach bei einer zufälligen Lehrkraft."""
    k = min(FAECHER_MAX, H)
    stunden = []
    for c in range(n):
        schnitte = list(range(1, H))
        rng.shuffle(schnitte)
        schnitte = sorted(schnitte[: k - 1])
        teile = [b - a for a, b in zip([0] + schnitte, schnitte + [H])]
        for h in teile:
            t = rng.below(n)
            stunden.extend([(t, c)] * h)
    return stunden


def erzeuge(familie: str, n: int, H: int, a: float, rng) -> list[tuple[int, int]]:
    """Plan der Familie `familie` ("voll" mit Auslastung a, oder "fach"; a wird bei "fach" nicht benutzt)."""
    if familie == FAMILIE_FACH:
        return fach_plan(n, H, rng)
    stunden = voller_plan(n, H, rng)
    if a < 1.0:
        stunden = ausduennen(stunden, a, rng)
    return stunden


def grade(stunden, n: int) -> tuple[list[int], list[int]]:
    """Stundenzahl je Lehrkraft und je Klasse."""
    gl, gk = [0] * n, [0] * n
    for t, c in stunden:
        gl[t] += 1
        gk[c] += 1
    return gl, gk


def delta(stunden) -> int:
    """Δ: größte Stundenzahl einer Lehrkraft oder Klasse (0 ohne Stunden)."""
    z = Counter()
    for t, c in stunden:
        z["L", t] += 1
        z["K", c] += 1
    return max(z.values()) if z else 0


def knoten_mit_grad_delta(stunden) -> int:
    """Wie viele Lehrkräfte und Klassen genau Δ Stunden haben."""
    z = Counter()
    for t, c in stunden:
        z["L", t] += 1
        z["K", c] += 1
    d = max(z.values()) if z else 0
    return sum(1 for v in z.values() if v == d)


def vielfachheit(stunden) -> dict[tuple[int, int], int]:
    """Stunden je Paar (Lehrkraft, Klasse)."""
    m: dict[tuple[int, int], int] = {}
    for s in stunden:
        m[s] = m.get(s, 0) + 1
    return m
