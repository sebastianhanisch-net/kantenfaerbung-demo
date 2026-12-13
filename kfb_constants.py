"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Rechenbudget (gemessen ist nur die Größenordnung, nicht als Test): am Reglermaximum n = 16, H = 12 hat der Plan höchstens 192 Stunden;
Greedy und König sind O(Stunden · Fenster), DSATUR O(Stunden² · Fenster) mit numpy. HiGHS (Ausfall, Sperren) bekommt höchstens
16 · 12 Paare × P Fenster binäre Variablen und eine Zeitgrenze von ZEITLIMIT_HIGHS Sekunden.
"""

N_MIN, N_MAX, DEFAULT_N = 4, 16, 8                 # Lehrkräfte = Klassen
H_MIN, H_MAX, DEFAULT_H = 4, 12, 8                 # Stunden je Lehrkraft und Klasse im vollen Plan
SEED_MAX, DEFAULT_SEED = 8999, 1                   # Zufalls-Seeds der Oberfläche bleiben unter 9000 (Messreihen ab 100000)

# Plan-Art als ein Regler: Auslastung a in Prozent (50 bis 100 in Fünferschritten) oder FACH (eine Lehrkraft stark belastet).
FACH = 0
PLAN_ARTEN = tuple(range(50, 101, 5)) + (FACH,)
DEFAULT_PLAN_ART = 100

REIHENFOLGEN = ("zufällig", "klassenweise")
DEFAULT_REIHENFOLGE = "zufällig"

ZEITLIMIT_HIGHS = 4.0                              # Sekunden je HiGHS-Lauf in der App (Cloud-Rechenzeit nicht gemessen)
SCHWELLE_MEISTENS = 10                             # „meistens“: in mindestens 10 von 20 eingefrorenen Instanzen
RAUSCHEN = 3                                       # Unterschied unter 3 von 20 Instanzen: kein klarer Unterschied
EINGEFROREN_JE_ZELLE = 20

Q_STUFEN = (0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3)  # Sperrwahrscheinlichkeit im Reiter Sperrzeiten
PUFFER_MAX = 3

FARBE_GREEDY = "#c0504d"
FARBE_DSATUR = "#4c78a8"
FARBE_KOENIG = "#2F6B65"
FARBE_PFAD = "#f2a93b"


def plan_art_text(code: int) -> str:
    if code == FACH:
        return "fach (eine Lehrkraft stark belastet)"
    if code == 100:
        return "a = 1,00 (voll ausgelastet)"
    return f"a = {code / 100:.2f}".replace(".", ",")


PRESETS = {
    # Zufalls-Seeds der Presets nach der Regel in tools/kfb_preset_seeds.py (kleinster Seed ab 1, der zeigt, was die Hilfe sagt).
    "Voll ausgelastet (Voreinstellung)": {"n": DEFAULT_N, "H": DEFAULT_H, "art": 100, "reihenfolge": "zufällig", "seed": DEFAULT_SEED},
    "Klasse für Klasse, wie von Hand": {"n": 16, "H": 12, "art": 100, "reihenfolge": "klassenweise", "seed": DEFAULT_SEED},
    "Halb ausgelastet (a = 0,5)": {"n": DEFAULT_N, "H": DEFAULT_H, "art": 50, "reihenfolge": "zufällig", "seed": 2},
    "Eine Lehrkraft mit vielen Stunden (fach)": {"n": DEFAULT_N, "H": DEFAULT_H, "art": FACH, "reihenfolge": "zufällig", "seed": 2},
}
PRESET_HELP = {
    "Voll ausgelastet (Voreinstellung)": "8 Lehrkräfte, 8 Klassen, jede mit 8 Stunden: alle liegen genau auf Δ. Greedy braucht hier mehr als Δ Fenster.",
    "Klasse für Klasse, wie von Hand": "16 Lehrkräfte und Klassen mit je 12 Stunden, Greedy legt die Stunden Klasse für Klasse: der größte Aufschlag der vier Voreinstellungen.",
    "Halb ausgelastet (a = 0,5)": "Aus dem vollen Plan bleibt jede Stunde mit Wahrscheinlichkeit 0,5; in diesem Plan trifft Greedy Δ.",
    "Eine Lehrkraft mit vielen Stunden (fach)": "Δ kommt von einer stark belasteten Lehrkraft, alle Klassen liegen darunter; in diesem Plan trifft Greedy Δ.",
}
