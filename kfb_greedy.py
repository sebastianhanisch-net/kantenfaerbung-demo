"""Greedy: jede Stunde der Reihe nach ins kleinste Zeitfenster, das bei Lehrkraft und Klasse noch frei ist (First-Fit)."""


def erstes_freies_fenster(belegt_l: set, belegt_k: set) -> int:
    """Kleinstes Fenster, das weder die Lehrkraft (belegt_l) noch die Klasse (belegt_k) schon belegt."""
    k = 0
    while k in belegt_l or k in belegt_k:
        k += 1
    return k


def reihenfolge_zufall(m: int, rng) -> list[int]:
    """Zufällige Reihenfolge der Stunden 0..m-1 (Fisher-Yates mit dem übergebenen Generator)."""
    o = list(range(m))
    rng.shuffle(o)
    return o


def reihenfolge_klassenweise(stunden) -> list[int]:
    """Klasse für Klasse, darin Lehrkraft für Lehrkraft (wie ein Plan von Hand)."""
    return sorted(range(len(stunden)), key=lambda i: (stunden[i][1], stunden[i][0], i))


def greedy(stunden, reihenfolge) -> list[int]:
    """Fenster je Stunde (Index wie `stunden`), vergeben in der gegebenen Reihenfolge."""
    bl: dict[int, set] = {}
    bk: dict[int, set] = {}
    fenster = [-1] * len(stunden)
    for i in reihenfolge:
        t, c = stunden[i]
        a = bl.setdefault(t, set())
        b = bk.setdefault(c, set())
        k = erstes_freies_fenster(a, b)
        fenster[i] = k
        a.add(k)
        b.add(k)
    return fenster


def fensterzahl(fenster) -> int:
    """Benutzte Fenster = größtes Fenster + 1 (0 ohne Stunden)."""
    return max(fenster) + 1 if len(fenster) else 0
