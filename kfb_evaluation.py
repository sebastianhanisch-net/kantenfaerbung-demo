"""Auswertung: Instanz aus den Einstellungen, alle Verfahren auf ihr, und die Verdikte als reine Funktionen (Art, Text).

Jedes Verdikt gibt (Art, Text) zurück; die App ruft `getattr(st, Art)(Text)`. Zahlen im Text kommen aus den Argumenten.
"""

from dataclasses import dataclass, field

import kfb_ausfall as AU
import kfb_constants as C
import kfb_dsatur as DS
import kfb_exakt as EX
import kfb_greedy as G
import kfb_instanzen as I
import kfb_kempe as KE
import kfb_pruefer as PR
import kfb_zaehlung as Z
from kfb_rng import SplitMix64

BUCHSTABEN = "ABCDEFGHIJKLMNOP"


def lehrkraft_name(t: int) -> str:
    return f"Lehrkraft {BUCHSTABEN[t]}"


def klassen_name(c: int, n: int) -> str:
    """Bis 4 Klassen: 7a, 7b, …; mehr: Jahrgänge 5 bis 8 mit a bis d."""
    if n <= 4:
        return f"7{'abcd'[c]}"
    return f"{5 + c // 4}{'abcd'[c % 4]}"


def zahl(x: int) -> str:
    """Ganze Zahl mit Punkt als Tausendertrenner (1.600)."""
    return f"{x:,}".replace(",", ".")


@dataclass(frozen=True)
class Settings:
    n: int = C.DEFAULT_N
    H: int = C.DEFAULT_H
    art: int = C.DEFAULT_PLAN_ART
    reihenfolge: str = C.DEFAULT_REIHENFOLGE
    seed: int = C.DEFAULT_SEED


@dataclass(frozen=True)
class Analyse:
    settings: Settings
    stunden: tuple
    delta: int
    knoten_delta: int
    reihenfolge: tuple
    greedy: tuple
    greedy_fenster: int
    dsatur: tuple
    dsatur_fenster: int
    koenig: tuple
    reparaturen: tuple = field(repr=False)


def erzeuge_stunden(s: Settings, rng) -> list:
    familie = I.FAMILIE_FACH if s.art == C.FACH else I.FAMILIE_VOLL
    return I.erzeuge(familie, s.n, s.H, 1.0 if s.art == C.FACH else s.art / 100, rng)


def analyse(s: Settings) -> Analyse:
    """Plan erzeugen, Reihenfolge ziehen, Greedy, DSATUR, König; jede Färbung durch den unabhängigen Prüfer."""
    rng = SplitMix64(s.seed)
    st = erzeuge_stunden(s, rng)
    zuf = G.reihenfolge_zufall(len(st), rng)                  # immer gezogen: DSATUR bekommt so dieselben Zufallswerte
    order = zuf if s.reihenfolge == "zufällig" else G.reihenfolge_klassenweise(st)
    g = G.greedy(st, order)
    ds = DS.dsatur(st, s.n, rng)
    D = I.delta(st)
    k, rep = KE.koenig(st, order, D, protokoll=True)
    for f, P in ((g, None), (ds, None), (k, D)):
        ok, grund = PR.pruefe_plan(st, f, P=P)
        if not ok:
            raise AssertionError(f"Prüfer lehnt eine Färbung ab: {grund}")
    return Analyse(s, tuple(st), D, I.knoten_mit_grad_delta(st), tuple(order), tuple(g), PR.benutzte_fenster(g), tuple(ds),
                   PR.benutzte_fenster(ds), tuple(k), tuple(rep))


# ------------------------------------------------------------------------------------------------ Verdikte


def verdict_delta(D: int, greedy: int, dsatur: int, reparaturen: int, knoten_delta: int, reihenfolge: str) -> tuple[str, str]:
    """Experiment 1: trifft Greedy Δ? König kommt immer mit Δ aus (Satz), die Zahl der Wechselpfade kommt aus der Rechnung."""
    pfade = "ohne einen Wechselpfad" if reparaturen == 0 else f"und brauchte dafür {reparaturen} Wechselpfad{'e' if reparaturen > 1 else ''}"
    ds = "DSATUR trifft Δ ebenfalls." if dsatur == D else f"DSATUR braucht {dsatur} ({dsatur - D} mehr)."
    if D == 0:
        return "info", "Der Plan hat keine Stunden."
    if greedy > D:
        mehr = greedy - D
        return "warning", (f"Greedy ({reihenfolge}) braucht {mehr} Fenster mehr als nötig ({greedy} statt Δ = {D}); König kommt mit Δ = {D} aus "
                           f"{pfade}. {ds}")
    wer = "Lehrkraft oder Klasse hat" if knoten_delta == 1 else "Lehrkräfte und Klassen haben"
    return "success", (f"Greedy ({reihenfolge}) trifft Δ = {D}; {knoten_delta} {wer} genau Δ Stunden. König kommt ebenfalls mit Δ aus "
                       f"{pfade}. {ds}")


def verdict_auslastung(greedy_treffer: int, dsatur_treffer: int, von: int = C.EINGEFROREN_JE_ZELLE) -> tuple[str, str]:
    """Experiment 2: wer trifft Δ „meistens“ (mindestens SCHWELLE_MEISTENS von `von`)? Rauschregel: Abstand unter RAUSCHEN."""
    g_m = greedy_treffer >= C.SCHWELLE_MEISTENS
    d_m = dsatur_treffer >= C.SCHWELLE_MEISTENS
    zahlen = f"Greedy in {greedy_treffer}, DSATUR in {dsatur_treffer} von {von} Plänen"
    abstand = abs(dsatur_treffer - greedy_treffer)
    rauschen = f" Der Abstand ({abstand}) liegt unter {C.RAUSCHEN} von {von}: kein klarer Unterschied bei {von} Plänen." if abstand < C.RAUSCHEN else ""
    if g_m and d_m:
        return "success", f"Beide treffen Δ meistens: {zahlen}.{rauschen}"
    if d_m:
        return "info", f"Nur DSATUR trifft Δ meistens: {zahlen}.{rauschen}"
    if g_m:
        return "info", f"Nur Greedy trifft Δ meistens: {zahlen}.{rauschen}"
    return "warning", f"Keiner trifft Δ meistens: {zahlen}.{rauschen}"


def verdict_pfad(pfadlaenge: int, a: int, b: int) -> tuple[str, str]:
    """Experiment 3: Länge des Wechselpfads aus der Rechnung."""
    wort = "Stunde" if pfadlaenge == 1 else "Stunden"
    return "info", (f"Wechselpfad mit {pfadlaenge} {wort}: auf ihm tauschen die Fenster {a + 1} und {b + 1}, danach ist Fenster {a + 1} "
                    f"bei Lehrkraft und Klasse frei.")


@dataclass(frozen=True)
class AusfallErgebnis:
    lehrkraft: int
    ausfall: int                 # Index der ausgefallenen Stunde
    P: int
    zaehlung_unloesbar: bool     # Lehrkraft hat keine freie Stunde (so viele Stunden wie Fenster)
    kempe: tuple = ()            # KempeVersuch je freiem b
    minimum: EX.Ergebnis | None = None
    min_verschoben: int | None = None
    neuplan_verschoben: int | None = None
    stunden_gesamt: int = 0


def ausfall_rechnen(stunden, fenster, ausfall: int, P: int, n: int, zeitlimit: float = C.ZEITLIMIT_HIGHS) -> AusfallErgebnis:
    """Kempe (jedes freie Fenster), Minimum per HiGHS und Neuplan (HiGHS ohne Ziel) für den Ausfall der Stunde `ausfall`."""
    t = stunden[ausfall][0]
    sperre = {(t, fenster[ausfall])}
    frei = AU.freie_fenster_der_lehrkraft(stunden, fenster, t, P, fenster[ausfall])
    if not frei:
        return AusfallErgebnis(t, ausfall, P, True, stunden_gesamt=len(stunden))
    versuche = tuple(AU.alle_kempe_reparaturen(stunden, fenster, ausfall, P))
    for v in versuche:
        ok, grund = PR.pruefe_plan(stunden, list(v.fenster), P=P, gesperrt=sperre)
        if not ok:
            raise AssertionError(f"Kempe-Reparatur ungültig: {grund}")
    vf = I.vielfachheit(stunden)
    alt = PR.paar_fenster(stunden, fenster)
    erg = EX.loese(vf, n, P, sperre, alt=alt, zeitlimit=zeitlimit)
    mv = None
    if erg.plan is not None:
        f = EX.als_fensterliste(stunden, erg.plan)
        if not PR.pruefe_plan(stunden, f, P=P, gesperrt=sperre)[0]:
            raise AssertionError("HiGHS-Plan ungültig")
        mv = PR.verschobene_stunden(stunden, fenster, f)
    neu = EX.loese(vf, n, P, sperre, zeitlimit=zeitlimit)
    nv = None
    if neu.plan is not None:
        nv = PR.verschobene_stunden(stunden, fenster, EX.als_fensterliste(stunden, neu.plan))
    return AusfallErgebnis(t, ausfall, P, False, versuche, erg, mv, nv, len(stunden))


def verdict_ausfall(e: AusfallErgebnis, name: str) -> tuple[str, str]:
    """Experiment 4: „Minimum“ nur bei bewiesenem Optimum, sonst „bester gefundener Wert“."""
    if e.zaehlung_unloesbar:
        return "error", (f"Nach Zählung unlösbar: {name} hat in allen {e.P} Fenstern Unterricht, also keine freie Stunde, in die die "
                         f"ausgefallene wandern könnte. Mehr Fenster (Puffer) helfen.")
    kb = min(v.verschoben for v in e.kempe)
    neu = (f" Ein Neuplan ohne Blick auf den alten verschiebt {e.neuplan_verschoben} von {e.stunden_gesamt} Stunden."
           if e.neuplan_verschoben is not None else "")
    st = e.minimum.status if e.minimum is not None else "offen"
    if st == "optimal":
        if kb == e.min_verschoben:
            return "success", f"Die beste Kempe-Kette trifft das Minimum: {kb} verschobene Stunde{'n' if kb != 1 else ''}.{neu}"
        return "info", (f"Die beste Kempe-Kette verschiebt {kb} Stunden, das Minimum (HiGHS, bewiesen) ist {e.min_verschoben}: "
                        f"{kb - e.min_verschoben} mehr.{neu}")
    if st == "zulässig":
        return "info", (f"Die beste Kempe-Kette verschiebt {kb} Stunden; HiGHS fand in der Zeitgrenze als besten Wert {e.min_verschoben}, "
                        f"ohne Beweis, dass es weniger nicht geht.{neu}")
    return "info", f"Die beste Kempe-Kette verschiebt {kb} Stunden; HiGHS fand in der Zeitgrenze keinen Vergleichswert.{neu}"


@dataclass(frozen=True)
class SperrErgebnis:
    grund: str            # "lehrkraft", "klasse", "keiner"
    details: tuple
    status: str           # "unlösbar (Zählung)", "lösbar", "unlösbar", "offen"
    gesperrt: int
    P: int


def sperren_ziehen(n: int, P: int, q: float, modell: str, seed: int) -> set:
    """Gesperrte Zellen (Lehrkraft, Fenster): einzeln mit Wahrscheinlichkeit q oder ganze Tage (5 Tage, Fenster p an Tag p·5 // P)."""
    rng = SplitMix64(seed + 7 + (31 if modell == "tage" else 0))
    if modell == "einzeln":
        u = {(t, p): rng.random() for t in range(n) for p in range(P)}
    else:
        ud = {(t, d): rng.random() for t in range(n) for d in range(5)}
        u = {(t, p): ud[t, p * 5 // P] for t in range(n) for p in range(P)}
    return {k for k, v in u.items() if v < q}


def sperren_rechnen(stunden, n: int, P: int, gesperrt: set, zeitlimit: float = C.ZEITLIMIT_HIGHS) -> SperrErgebnis:
    """Erst die Zählung (sofort), nur wenn sie nichts ausschließt HiGHS mit Zeitgrenze."""
    vf = I.vielfachheit(stunden)
    grund, det = Z.grund_unloesbar(vf, n, P, gesperrt)
    if grund != "keiner":
        return SperrErgebnis(grund, det, "unlösbar (Zählung)", len(gesperrt), P)
    erg = EX.loese(vf, n, P, gesperrt, zeitlimit=zeitlimit)
    status = {"zulässig": "lösbar", "optimal": "lösbar"}.get(erg.status, erg.status)
    if erg.plan is not None and not PR.pruefe_plan(stunden, EX.als_fensterliste(stunden, erg.plan), P=P, gesperrt=gesperrt)[0]:
        raise AssertionError("HiGHS-Plan verletzt eine Sperre")
    return SperrErgebnis(grund, det, status, len(gesperrt), P)


def verdict_sperren(e: SperrErgebnis, n: int) -> tuple[str, str]:
    """Experiment 5: lösbar, und wenn nicht, welches Zählargument es zeigt."""
    if e.grund == "lehrkraft":
        t, stunden, frei = e.details
        return "error", f"Unlösbar, und {lehrkraft_name(t)} zeigt warum: {stunden} Stunden, aber nur {frei} freie Fenster."
    if e.grund == "klasse":
        return "error", (f"Unlösbar: Klasse {klassen_name(e.details[0], n)} kann ihre Stunden nicht auf verschiedene Fenster legen, in denen "
                         f"ihre Lehrkräfte frei sind.")
    if e.status == "lösbar":
        return "success", f"Lösbar: HiGHS findet einen Plan mit {e.P} Fenstern trotz {e.gesperrt} gesperrter Zellen."
    if e.status == "unlösbar":
        return "warning", ("Unlösbar, ohne dass eine einzelne Lehrkraft oder Klasse es zeigt: ein Fall, den keine Zählung erklärt. "
                           "In den gemessenen Zufallsplänen kam er nicht vor.")
    return "info", "Keine Zählung schließt den Plan aus; HiGHS hat in der Zeitgrenze weder einen Plan gefunden noch die Unlösbarkeit bewiesen."
