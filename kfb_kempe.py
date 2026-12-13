"""König mit genau K Fenstern: Greedy, und wo Lehrkraft und Klasse kein gemeinsames freies Fenster haben, ein Kempe-Tausch.

Engpass bei Stunde (t, c): a = kleinstes Fenster, das bei der Lehrkraft t frei ist, b = kleinstes, das bei der Klasse c frei ist (a ist
bei c belegt, b bei t). Der **Wechselpfad** (Kempe-Kette) beginnt bei der Klasse c mit ihrer Stunde in Fenster a, geht zur Lehrkraft
dieser Stunde, dort weiter mit ihrer Stunde in Fenster b, dann wieder a … bis ein Knoten die gesuchte Farbe nicht hat. Tauscht man auf
dem Pfad a und b, wird a bei c frei; weil der Graph bipartit ist, endet der Pfad nie bei t (Satz von König), also bleibt a bei t frei.
Danach bekommt (t, c) das Fenster a.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Reparatur:
    stunde: int            # Index der Stunde, die kein gemeinsames freies Fenster fand
    a: int                 # frei bei der Lehrkraft, belegt bei der Klasse
    b: int                 # frei bei der Klasse, belegt bei der Lehrkraft
    pfad: tuple            # Indizes der umgefärbten Stunden, in Pfadreihenfolge
    vorher: tuple          # Fenster aller Stunden vor dem Tausch (-1 = noch ohne Fenster)


def belegung(stunden, fenster, ohne=None) -> tuple[dict, dict]:
    """Je Lehrkraft und je Klasse: {Fenster: Stunde}; Stunden ohne Fenster (-1) und `ohne` bleiben draußen."""
    bl: dict[int, dict] = {}
    bk: dict[int, dict] = {}
    for i, (t, c) in enumerate(stunden):
        if fenster[i] < 0 or i == ohne:
            continue
        bl.setdefault(t, {})[fenster[i]] = i
        bk.setdefault(c, {})[fenster[i]] = i
    return bl, bk


def wechselpfad(stunden, bl, bk, start_klasse: int, a: int, b: int) -> list[int]:
    """Stunden des Wechselpfads ab der Klasse `start_klasse`: zuerst Fenster a, dann b, a, … (endet, wo die Farbe fehlt)."""
    pfad = []
    seite, v, farbe = "k", start_klasse, a
    while True:
        belegt = bk.get(v, {}) if seite == "k" else bl.get(v, {})
        e = belegt.get(farbe)
        if e is None:
            return pfad
        pfad.append(e)
        t, c = stunden[e]
        seite, v = ("l", t) if seite == "k" else ("k", c)
        farbe = b if farbe == a else a


def tausche(stunden, fenster, bl, bk, pfad, a: int, b: int) -> None:
    """Auf dem Pfad a und b vertauschen (ändert `fenster`, `bl` und `bk` an Ort und Stelle)."""
    for e in pfad:
        t, c = stunden[e]
        del bl[t][fenster[e]]
        del bk[c][fenster[e]]
    for e in pfad:
        t, c = stunden[e]
        fenster[e] = b if fenster[e] == a else a
        bl[t][fenster[e]] = e
        bk[c][fenster[e]] = e


def koenig(stunden, reihenfolge, K: int, protokoll: bool = False) -> tuple[list[int], list[Reparatur]]:
    """Färbung mit genau K Fenstern (K >= Δ), dazu die Reparaturen (mit `protokoll=True` samt Stand vor jedem Tausch)."""
    bl: dict[int, dict] = {}
    bk: dict[int, dict] = {}
    fenster = [-1] * len(stunden)
    reparaturen = []
    for i in reihenfolge:
        t, c = stunden[i]
        ml = bl.setdefault(t, {})
        mk = bk.setdefault(c, {})
        frei = next((k for k in range(K) if k not in ml and k not in mk), None)
        if frei is None:
            a = next((k for k in range(K) if k not in ml), None)
            b = next((k for k in range(K) if k not in mk), None)
            if a is None or b is None:
                raise ValueError(f"K = {K} ist kleiner als Δ: Lehrkraft {t} oder Klasse {c} hat kein freies Fenster")
            vorher = tuple(fenster) if protokoll else ()
            pfad = wechselpfad(stunden, bl, bk, c, a, b)
            tausche(stunden, fenster, bl, bk, pfad, a, b)
            reparaturen.append(Reparatur(i, a, b, tuple(pfad), vorher))
            frei = a
        fenster[i] = frei
        ml[frei] = i
        mk[frei] = i
    return fenster, reparaturen
