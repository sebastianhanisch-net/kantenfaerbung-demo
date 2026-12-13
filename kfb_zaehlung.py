"""Zählargumente für Pläne mit Sperrzeiten (Sperre = Zelle Lehrkraft × Fenster, in der die Lehrkraft nicht unterrichten kann).

* **Lehrkraft-Zählung:** Hat eine Lehrkraft mehr Stunden als freie (nicht gesperrte) Fenster, ist jeder Plan unmöglich.
* **Klassen-Fluss:** Eine Klasse braucht für jede Stunde ein eigenes Fenster, in dem ihre Lehrkraft frei ist. Ob das geht, ist ein
  Zuordnungsproblem (Stunden der Klasse → Fenster); hier per erweiterndem Pfad (Kuhn) gelöst. Geht es nicht, ist der Plan unmöglich.
Beide Prüfungen sehen nur eine Lehrkraft bzw. eine Klasse; ein Plan, den keine von beiden ausschließt, kann trotzdem unmöglich sein.
"""


def lehrkraft_engpass(vielfach: dict, n: int, P: int, gesperrt) -> tuple[int, int, int] | None:
    """Erste Lehrkraft mit mehr Stunden als freien Fenstern als (Lehrkraft, Stunden, freie Fenster), sonst None."""
    last = [0] * n
    for (t, _c), v in vielfach.items():
        last[t] += v
    for t in range(n):
        frei = P - sum(1 for p in range(P) if (t, p) in gesperrt)
        if last[t] > frei:
            return t, last[t], frei
    return None


def klasse_zuordenbar(vielfach: dict, klasse: int, P: int, gesperrt) -> bool:
    """Lassen sich alle Stunden der Klasse auf verschiedene Fenster legen, in denen ihre jeweilige Lehrkraft frei ist?"""
    kopien = [t for (t, c), v in sorted(vielfach.items()) if c == klasse for _ in range(v)]
    if len(kopien) > P:
        return False
    fenster_von: list[int | None] = [None] * P

    def erweitere(i: int, besucht: set) -> bool:
        for p in range(P):
            if (kopien[i], p) in gesperrt or p in besucht:
                continue
            besucht.add(p)
            if fenster_von[p] is None or erweitere(fenster_von[p], besucht):
                fenster_von[p] = i
                return True
        return False

    return all(erweitere(i, set()) for i in range(len(kopien)))


def grund_unloesbar(vielfach: dict, n: int, P: int, gesperrt) -> tuple[str, tuple]:
    """("lehrkraft", (t, Stunden, frei)), ("klasse", (c,)) oder ("keiner", ()): welches Zählargument den Plan ausschließt."""
    eng = lehrkraft_engpass(vielfach, n, P, gesperrt)
    if eng is not None:
        return "lehrkraft", eng
    for c in range(n):
        if not klasse_zuordenbar(vielfach, c, P, gesperrt):
            return "klasse", (c,)
    return "keiner", ()
