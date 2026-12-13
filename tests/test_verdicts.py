"""Verdikte als reine Funktionen: jede Art, jede Schwelle, jede Zahl im Text an handgesetzten Werten (DEMO-PLAYBOOK §12)."""

import kfb_evaluation as EV
import kfb_exakt as EX
from kfb_ausfall import KempeVersuch


def test_delta_greedy_darueber():
    art, text = EV.verdict_delta(12, 15, 13, 9, 32, "zufällig")
    assert art == "warning"
    assert "3 Fenster mehr als nötig (15 statt Δ = 12)" in text and "9 Wechselpfade" in text and "DSATUR braucht 13 (1 mehr)" in text


def test_delta_greedy_trifft():
    art, text = EV.verdict_delta(12, 12, 12, 0, 2, "zufällig")
    assert art == "success" and "trifft Δ = 12" in text and "2 Lehrkräfte und Klassen" in text and "ohne einen Wechselpfad" in text
    assert "DSATUR trifft Δ ebenfalls" in text
    assert "1 Lehrkraft oder Klasse hat" in EV.verdict_delta(5, 5, 6, 1, 1, "klassenweise")[1]
    assert "1 Wechselpfad." in EV.verdict_delta(5, 5, 5, 1, 1, "zufällig")[1]


def test_auslastung_alle_faelle_und_rauschregel():
    assert EV.verdict_auslastung(15, 19)[0] == "success" and "Beide" in EV.verdict_auslastung(15, 19)[1]
    art, text = EV.verdict_auslastung(3, 16)
    assert art == "info" and text.startswith("Nur DSATUR") and "kein klarer" not in text
    assert EV.verdict_auslastung(12, 8)[1].startswith("Nur Greedy")
    art, text = EV.verdict_auslastung(0, 2)
    assert art == "warning" and text.startswith("Keiner") and "Abstand (2) liegt unter 3" in text
    assert "kein klarer Unterschied" not in EV.verdict_auslastung(7, 10)[1]       # Abstand genau 3: kein Rauschen
    assert "kein klarer Unterschied" in EV.verdict_auslastung(9, 11)[1]           # Abstand 2 an der Schwelle „meistens“
    assert "Greedy in 9, DSATUR in 11 von 20" in EV.verdict_auslastung(9, 11)[1]
    assert EV.verdict_auslastung(10, 10)[0] == "success"                          # Schwelle inklusiv


def test_pfad():
    assert "Wechselpfad mit 1 Stunde:" in EV.verdict_pfad(1, 0, 3)[1]
    assert "Fenster 1 und 4" in EV.verdict_pfad(1, 0, 3)[1]
    assert "mit 5 Stunden" in EV.verdict_pfad(5, 2, 1)[1]


def _erg(status, kempe, minimum, neu=40, gesamt=96):
    v = tuple(KempeVersuch(b, (), (), k) for b, k in enumerate(kempe))
    return EV.AusfallErgebnis(0, 0, 9, False, v, EX.Ergebnis(status, {}, 0), minimum, neu, gesamt)


def test_ausfall_alle_faelle():
    art, text = EV.verdict_ausfall(EV.AusfallErgebnis(0, 0, 8, True), "Lehrkraft A")
    assert art == "error" and "Lehrkraft A hat in allen 8 Fenstern" in text
    art, text = EV.verdict_ausfall(_erg("optimal", [3, 2], 2), "Lehrkraft A")
    assert art == "success" and "trifft das Minimum: 2 verschobene Stunden" in text and "40 von 96" in text
    assert "1 verschobene Stunde." in EV.verdict_ausfall(_erg("optimal", [1], 1), "x")[1]
    art, text = EV.verdict_ausfall(_erg("optimal", [5, 7], 2), "x")
    assert art == "info" and "verschiebt 5 Stunden, das Minimum (HiGHS, bewiesen) ist 2: 3 mehr" in text
    text = EV.verdict_ausfall(_erg("zulässig", [5], 3), "x")[1]
    assert "Minimum" not in text and "besten Wert 3" in text
    text = EV.verdict_ausfall(_erg("offen", [5], None, neu=None), "x")[1]
    assert "keinen Vergleichswert" in text and "Neuplan" not in text


def test_sperren_alle_faelle():
    art, text = EV.verdict_sperren(EV.SperrErgebnis("lehrkraft", (3, 10, 9), "unlösbar (Zählung)", 5, 12), 8)
    assert art == "error" and "Lehrkraft D zeigt warum: 10 Stunden, aber nur 9 freie Fenster" in text
    art, text = EV.verdict_sperren(EV.SperrErgebnis("klasse", (5,), "unlösbar (Zählung)", 5, 12), 8)
    assert art == "error" and "Klasse 6b" in text
    art, text = EV.verdict_sperren(EV.SperrErgebnis("keiner", (), "lösbar", 7, 12), 8)
    assert art == "success" and "12 Fenstern trotz 7 gesperrter" in text
    assert EV.verdict_sperren(EV.SperrErgebnis("keiner", (), "unlösbar", 7, 12), 8)[0] == "warning"
    assert EV.verdict_sperren(EV.SperrErgebnis("keiner", (), "offen", 7, 12), 8)[0] == "info"


def test_namen():
    assert EV.lehrkraft_name(0) == "Lehrkraft A" and EV.klassen_name(2, 3) == "7c" and EV.klassen_name(15, 16) == "8d"
    assert EV.zahl(1600) == "1.600"
