"""Orakel ohne Code der Demo: Aufzählung aller Pläne (Rückverfolgung) und Zählung auf Paar-Ebene (zweiter Weg)."""

import itertools


def alle_plaene(stunden, P, gesperrt=()):
    """Alle gültigen Fensterlisten (Stunden einzeln unterschieden) mit P Fenstern und gesperrten Zellen (Lehrkraft, Fenster)."""
    out = []
    belegt = set()
    f = [None] * len(stunden)
    gesperrt = set(gesperrt)

    def rek(i):
        if i == len(stunden):
            out.append(tuple(f))
            return
        t, c = stunden[i]
        for k in range(P):
            if ("L", t, k) in belegt or ("K", c, k) in belegt or (t, k) in gesperrt:
                continue
            belegt.add(("L", t, k))
            belegt.add(("K", c, k))
            f[i] = k
            rek(i + 1)
            belegt.discard(("L", t, k))
            belegt.discard(("K", c, k))
        f[i] = None

    rek(0)
    return out


def paarplaene(je_paar, P):
    """Zweiter Zählweg: je Paar eine Fenstermenge passender Größe, alle Kombinationen, Konflikte prüfen."""
    paare = sorted(je_paar)
    wahl = [list(itertools.combinations(range(P), je_paar[p])) for p in paare]
    z = 0
    for kombi in itertools.product(*wahl):
        seen = set()
        ok = True
        for (t, c), ks in zip(paare, kombi):
            for k in ks:
                if ("L", t, k) in seen or ("K", c, k) in seen:
                    ok = False
                    break
                seen.add(("L", t, k))
                seen.add(("K", c, k))
            if not ok:
                break
        z += ok
    return z


def kleinste_fensterzahl(stunden):
    """Kleinstes P mit einem gültigen Plan (Aufzählung; nur für sehr kleine Instanzen)."""
    P = 0
    while True:
        if stunden == [] or _gibt_es(stunden, P):
            return P
        P += 1


def _gibt_es(stunden, P):
    belegt = set()

    def rek(i):
        if i == len(stunden):
            return True
        t, c = stunden[i]
        for k in range(P):
            if ("L", t, k) in belegt or ("K", c, k) in belegt:
                continue
            belegt.add(("L", t, k))
            belegt.add(("K", c, k))
            if rek(i + 1):
                return True
            belegt.discard(("L", t, k))
            belegt.discard(("K", c, k))
        return False

    return rek(0)


def min_verschoben(stunden, alt, P, gesperrt):
    """Minimum der verschobenen Stunden über alle Pläne (Aufzählung), Paar-Ebene neu gezählt; None, wenn kein Plan existiert."""
    def paar(f):
        d = {}
        for s, k in zip(stunden, f):
            d.setdefault(s, []).append(k)
        return d

    a = paar(alt)
    best = None
    for f in alle_plaene(stunden, P, gesperrt):
        b = paar(f)
        z = sum(1 for p, ks in a.items() for k in ks if k not in b[p])
        best = z if best is None else min(best, z)
    return best
