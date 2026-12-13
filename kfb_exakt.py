"""Exakte Rechnung mit HiGHS (highspy, ein Faden, mip_rel_gap = 0): Variable x[t, c, p] = 1, wenn das Paar (t, c) eine Stunde in Fenster p hat.

Nebenbedingungen je Familie (eine Funktion je Familie, DEMO-PLAYBOOK §1b): Stundenzahl je Paar, höchstens eine Stunde je Lehrkraft und
Fenster, höchstens eine je Klasse und Fenster; gesperrte Zellen bekommen gar keine Variable. Ziel (nur beim Umplanen): möglichst viele
alte Fenster behalten, also möglichst wenige verschobene Stunden.

Status: "optimal" (bewiesen), "zulässig" (Lösung ohne Ziel oder bei Zeitgrenze, nicht als Minimum bewiesen), "unlösbar" (bewiesen),
"offen" (Zeitgrenze ohne Lösung: Lösbarkeit offen).
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Ergebnis:
    status: str
    plan: dict | None          # Paar -> sortierte Fensterliste
    behalten: int | None       # alte Fenster, die bleiben (nur mit Ziel)


def variablen(vielfach: dict, P: int, gesperrt) -> dict:
    """Index je (t, c, p); gesperrte Zellen der Lehrkraft fehlen."""
    keys = [(t, c, p) for (t, c) in sorted(vielfach) for p in range(P) if (t, p) not in gesperrt]
    return {k: i for i, k in enumerate(keys)}


def add_stundenzahl(h, vielfach, idx, P) -> bool:
    """Je Paar genau so viele Stunden wie verlangt; False, wenn ein Paar gar keine freie Zelle hat (dann unlösbar)."""
    for (t, c), v in sorted(vielfach.items()):
        cols = [idx[t, c, p] for p in range(P) if (t, c, p) in idx]
        if len(cols) < v:
            return False
        h.addRow(v, v, len(cols), np.array(cols, dtype=np.int32), np.ones(len(cols)))
    return True


def add_hoechstens_eine(h, idx, seite: int) -> None:
    """Je Lehrkraft (seite 0) bzw. Klasse (seite 1) und Fenster höchstens eine Stunde."""
    gruppen: dict = {}
    for k, i in idx.items():
        gruppen.setdefault((k[seite], k[2]), []).append(i)
    for _key, cols in sorted(gruppen.items()):
        if len(cols) > 1:
            h.addRow(0, 1, len(cols), np.array(cols, dtype=np.int32), np.ones(len(cols)))


def add_ziel_behalten(h, idx, alt: dict) -> None:
    """Ziel: Summe der x über die alten Fenster jedes Paares maximieren (HiGHS minimiert, also Kosten -1)."""
    kosten = np.array([-1.0 if k[2] in alt.get((k[0], k[1]), []) else 0.0 for k in idx], dtype=float)
    h.changeColsCost(len(idx), np.arange(len(idx), dtype=np.int32), kosten)


def loese(vielfach: dict, n: int, P: int, gesperrt=frozenset(), alt: dict | None = None, zeitlimit: float = 5.0) -> Ergebnis:
    """Plan mit P Fenstern und Sperren; mit `alt` (Paar -> alte Fenster) das Minimum der verschobenen Stunden."""
    import highspy

    idx = variablen(vielfach, P, gesperrt)
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("threads", 1)
    h.setOptionValue("mip_rel_gap", 0.0)
    h.setOptionValue("time_limit", float(zeitlimit))
    nv = len(idx)
    if nv == 0:
        return Ergebnis("optimal" if not vielfach else "unlösbar", {} if not vielfach else None, 0 if not vielfach else None)
    h.addVars(nv, np.zeros(nv), np.ones(nv))
    h.changeColsIntegrality(nv, np.arange(nv, dtype=np.int32), np.array([highspy.HighsVarType.kInteger] * nv))
    if not add_stundenzahl(h, vielfach, idx, P):
        return Ergebnis("unlösbar", None, None)
    add_hoechstens_eine(h, idx, 0)
    add_hoechstens_eine(h, idx, 1)
    if alt is not None:
        add_ziel_behalten(h, idx, alt)
    h.run()
    st = h.getModelStatus()
    if st == highspy.HighsModelStatus.kInfeasible:
        return Ergebnis("unlösbar", None, None)
    info = h.getInfo()
    hat_loesung = info.primal_solution_status == 2   # kSolutionStatusFeasible
    if not hat_loesung:
        return Ergebnis("offen", None, None)
    x = h.getSolution().col_value
    plan: dict = {}
    for k, i in idx.items():
        if x[i] > 0.5:
            plan.setdefault((k[0], k[1]), []).append(k[2])
    plan = {p: sorted(v) for p, v in plan.items()}
    behalten = None
    if alt is not None:
        behalten = sum(1 for p, ks in plan.items() for k in ks if k in alt.get(p, []))
    if st == highspy.HighsModelStatus.kOptimal and alt is not None:
        return Ergebnis("optimal", plan, behalten)
    return Ergebnis("zulässig", plan, behalten)


def als_fensterliste(stunden, plan: dict) -> list[int]:
    """Plan auf Paar-Ebene in eine Fensterliste je Stunde zurückschreiben (für den Prüfer)."""
    vorrat = {p: list(ks) for p, ks in plan.items()}
    return [vorrat[s].pop() for s in stunden]
