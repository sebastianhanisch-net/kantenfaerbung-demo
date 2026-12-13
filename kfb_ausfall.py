"""Ausfall: eine Lehrkraft kann in einem ihrer Fenster a nicht (Sperre); ihre Stunde dort muss woanders hin.

Reparatur per Kempe-Kette: ein Fenster b, in dem die Lehrkraft frei ist. Ist b auch bei der Klasse frei, wandert nur diese Stunde. Sonst
wird der Wechselpfad b/a ab der Klasse getauscht (b wird bei der Klasse frei); der Pfad erreicht die Lehrkraft nicht, weil sie weder a
(die Stunde ist herausgenommen) noch b hat, also bleibt die Sperre unberührt. „Kempe erste“ nimmt das kleinste b, „Kempe beste“
probiert jedes b und nimmt das mit den wenigsten verschobenen Stunden.
"""

from dataclasses import dataclass

from kfb_kempe import belegung, tausche, wechselpfad
from kfb_pruefer import verschobene_stunden


@dataclass(frozen=True)
class KempeVersuch:
    b: int
    fenster: tuple        # neuer Plan
    pfad: tuple           # umgefärbte Stunden (ohne die ausgefallene)
    verschoben: int       # verschobene Stunden gegenüber dem alten Plan (Paar-Ebene)


def freie_fenster_der_lehrkraft(stunden, fenster, lehrkraft: int, P: int, a: int) -> list[int]:
    """Fenster b != a, in denen die Lehrkraft keine Stunde hat."""
    belegt = {fenster[i] for i, (t, _c) in enumerate(stunden) if t == lehrkraft}
    return [b for b in range(P) if b not in belegt and b != a]


def kempe_reparatur(stunden, fenster, ausfall: int, b: int) -> KempeVersuch:
    """Die Stunde `ausfall` (Lehrkraft t in Fenster a) nach b legen, nötigenfalls nach einem Tausch b/a ab ihrer Klasse."""
    t, c = stunden[ausfall]
    a = fenster[ausfall]
    neu = list(fenster)
    bl, bk = belegung(stunden, neu, ohne=ausfall)
    bl.setdefault(t, {})
    bk.setdefault(c, {})
    if b in bl[t]:
        raise ValueError(f"Fenster {b} ist bei der Lehrkraft belegt")
    pfad = []
    if b in bk[c]:
        pfad = wechselpfad(stunden, bl, bk, c, b, a)
        tausche(stunden, neu, bl, bk, pfad, b, a)
    neu[ausfall] = b
    return KempeVersuch(b, tuple(neu), tuple(pfad), verschobene_stunden(stunden, fenster, neu))


def alle_kempe_reparaturen(stunden, fenster, ausfall: int, P: int) -> list[KempeVersuch]:
    """Eine Kempe-Reparatur je freiem Fenster b der Lehrkraft (aufsteigend nach b)."""
    t = stunden[ausfall][0]
    return [kempe_reparatur(stunden, fenster, ausfall, b) for b in freie_fenster_der_lehrkraft(stunden, fenster, t, P, fenster[ausfall])]
