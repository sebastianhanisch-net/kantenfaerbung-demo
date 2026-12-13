"""Unabhängige Prüfer: zählen aus der Definition neu und benutzen keine Funktion der Verfahren.

Ein Plan ist gültig, wenn jede Stunde ein Fenster hat, keine Lehrkraft und keine Klasse zwei Stunden im selben Fenster hat, (optional)
jedes Fenster kleiner als P ist und keine Stunde in einer gesperrten Zelle (Lehrkraft, Fenster) liegt.
"""

from collections import Counter


def pruefe_plan(stunden, fenster, P=None, gesperrt=None) -> tuple[bool, str]:
    """(gültig, Grund). Der Grund nennt die erste verletzte Regel, sonst "ok"."""
    if len(fenster) != len(stunden):
        return False, "Zahl der Fenster passt nicht zur Zahl der Stunden"
    z = Counter()
    for (t, c), k in zip(stunden, fenster):
        if k is None or k < 0:
            return False, f"Stunde ({t}, {c}) ohne Fenster"
        if P is not None and k >= P:
            return False, f"Stunde ({t}, {c}) in Fenster {k}, erlaubt sind nur 0 bis {P - 1}"
        if gesperrt and (t, k) in gesperrt:
            return False, f"Stunde ({t}, {c}) liegt in einer gesperrten Zelle"
        z["L", t, k] += 1
        z["K", c, k] += 1
    for (art, v, k), anzahl in sorted(z.items()):
        if anzahl > 1:
            wer = "Lehrkraft" if art == "L" else "Klasse"
            return False, f"{wer} {v} hat {anzahl} Stunden in Fenster {k}"
    return True, "ok"


def benutzte_fenster(fenster) -> int:
    """Größtes Fenster + 1 (aus der Liste neu gezählt)."""
    return max(fenster) + 1 if len(fenster) else 0


def paar_fenster(stunden, fenster) -> dict:
    """Fenster je Paar (Lehrkraft, Klasse) als sortierte Liste: der Plan auf Paar-Ebene (gleiche Stunden eines Paares sind austauschbar)."""
    out: dict = {}
    for s, k in zip(stunden, fenster):
        out.setdefault(s, []).append(k)
    return {s: sorted(v) for s, v in out.items()}


def verschobene_stunden(stunden, alt, neu) -> int:
    """Stunden, deren altes Fenster im neuen Plan beim selben Paar fehlt (Paar-Ebene; Mehrfachstunden zählen je Stunde)."""
    a, b = paar_fenster(stunden, alt), paar_fenster(stunden, neu)
    z = 0
    for p, ks in a.items():
        rest = list(b.get(p, []))
        for k in ks:
            if k in rest:
                rest.remove(k)
            else:
                z += 1
    return z


def luecken(fenster_eines_knotens) -> int:
    """Springstunden: Fenster zwischen erster und letzter Stunde, die frei bleiben."""
    ks = sorted(fenster_eines_knotens)
    if not ks:
        return 0
    return ks[-1] - ks[0] + 1 - len(ks)


def pruefe_doppelstunden(belegung, P: int, tag_laenge=None) -> tuple[bool, str]:
    """`belegung`: Liste (Lehrkraft, Klasse, Startfenster, Länge 1 oder 2). Gültig, wenn alles in 0..P-1 liegt, keine Doppelstunde über
    eine Tagesgrenze geht (Tage zu `tag_laenge` Fenstern, None = keine Grenze) und niemand doppelt belegt ist."""
    belegt = set()
    for t, c, p, lang in belegung:
        if p < 0 or p + lang > P:
            return False, "außerhalb der Fenster"
        if lang == 2 and tag_laenge is not None and p // tag_laenge != (p + 1) // tag_laenge:
            return False, f"Doppelstunde ({t}, {c}) über die Tagesgrenze"
        for q in range(p, p + lang):
            for key in (("L", t, q), ("K", c, q)):
                if key in belegt:
                    return False, f"{key} doppelt belegt"
                belegt.add(key)
    return True, "ok"
