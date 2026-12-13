"""Jede Zahl der README (Abschnitt „Befunde“ und Kernbotschaft) gegen die Rohdaten unter daten/, über dieselben Funktionen wie die App (kfb_befunde).

Die Rohdaten sind eingefroren (Messskripte unter tools/); test_daten.py prüft ihre innere Stimmigkeit und rechnet Stichproben neu."""

import re
from pathlib import Path

import kfb_befunde as B

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
TEXT = " ".join(README.split())          # Zeilenumbrüche egal


def komma(x, nd):
    return f"{x:.{nd}f}".replace(".", ",")


def tz(x):
    return f"{x:,}".replace(",", ".")


def steht(s):
    assert " ".join(s.split()) in TEXT, s


def test_greedy_je_familie():
    k = {f: B.kern_familie(f) for f in ("voll", "a=0.95", "a=0.9", "a=0.8", "fach")}
    assert all(v["instanzen"] == 180 for v in k.values())
    steht(f"voll ausgelastet **{k['voll']['greedy_delta']} von 180**")
    steht(f"(größter Einzelwert {k['voll']['greedy_max_aufschlag']})")
    steht(f"a = 0,95: {k['a=0.95']['greedy_delta']} von 180; a = 0,9: {k['a=0.9']['greedy_delta']} von 180; a = 0,8: {k['a=0.8']['greedy_delta']} von 180")
    steht(f"**fach: {k['fach']['greedy_delta']} von 180**")
    z = B.kern_zellen("voll")
    steht(f"im Zellmittel {komma(min(c['aufschlag_zufall'] for c in z), 2)} bis {komma(max(c['aufschlag_zufall'] for c in z), 2)} Fenster über Δ")
    steht(f"Klasse für Klasse im Zellmittel bis {komma(max(c['aufschlag_klassenweise'] for c in z), 2)}")
    # Kernbotschaft
    steht(f"fand diese Zahl bei voll ausgelasteten Zufallsplänen (n = 8 bis 32, H = 6 bis 24) in {k['voll']['greedy_delta']} von 180,")
    steht(f"Greedy trifft Δ in {k['fach']['greedy_delta']} von 180 Plänen")


def test_dsatur_je_familie():
    k = {f: B.kern_familie(f) for f in ("voll", "a=0.95", "a=0.9", "a=0.8", "fach")}
    steht(f"voll {k['voll']['dsatur_delta']}, a = 0,95 {k['a=0.95']['dsatur_delta']}, a = 0,9 {k['a=0.9']['dsatur_delta']}, "
          f"a = 0,8 {k['a=0.8']['dsatur_delta']}, fach {k['fach']['dsatur_delta']} von 180")
    v = k["voll"]
    steht(f"in {v['dsatur_besser']} Plänen besser als Greedy, in {v['gleich']} gleich, in {v['dsatur_schlechter']} schlechter")


def test_auslastung_unter_80():
    b = [B.kern_familie(f"a={a}", "B") for a in (0.8, 0.7, 0.6, 0.5)]
    steht("in " + " / ".join(str(x["greedy_delta"]) for x in b) + " von 180, DSATUR in " + " / ".join(str(x["dsatur_delta"]) for x in b))
    erste = max(a for a, x in zip((0.8, 0.7, 0.6, 0.5), b) if x["greedy_delta"] >= 90)
    assert all(x["greedy_delta"] >= 90 for a, x in zip((0.8, 0.7, 0.6, 0.5), b) if a <= erste)
    assert not any(x["greedy_delta"] >= 90 for a, x in zip((0.8, 0.7, 0.6, 0.5), b) if a > erste)
    steht(f"Greedy trifft Δ also erst ab a = {komma(erste, 1)} in mindestens 90 von 180")
    steht(f"({B.kern_familie('a=0.8')['greedy_delta']} gegen {b[0]['greedy_delta']})")


def test_koenig_immer_delta():
    d = B.lade("kfb_messung_kern")
    assert d["fehler"] == 0 and len(d["zeilen"]) == 1620
    steht(f"in allen {tz(len(d['zeilen']))} Plänen beider Messreihen genau Δ Fenster")
    # Kernbotschaft „ein Tauschpfad … in allen“: König ist Satz und Prüfung zugleich
    steht("ein Tauschpfad zweier Fenster (Kempe-Kette) in allen")


def test_wechselpfade():
    z = B.kern_zellen("voll")
    steht(f"{komma(min(c['rep_je_100'] for c in z), 2)} bis {komma(max(c['rep_je_100'] for c in z), 2)} Wechselpfade je 100 Stunden")
    steht(f"im Mittel {komma(min(c['umgefaerbt_je_rep'] for c in z), 2)} bis {komma(max(c['umgefaerbt_je_rep'] for c in z), 2)} umgefärbte Stunden")
    for H in (6, 12, 24):                                      # „mehr bei größerem n“: je H steigend in n
        werte = [c["umgefaerbt_je_rep"] for c in z if c["H"] == H]
        assert werte == sorted(werte), H


def test_ausfall():
    a = B.ausfall()
    assert a["instanzen"] == 320 and a["cpsat_optimal"] == a["reparierbar"]
    steht(f"voll ohne Puffer **{a['voll_s0_unloesbar']} von {a['voll_s0']}** nach Zählung unlösbar")
    steht(f"in den {a['reparierbar']} übrigen: Minimum im Zellmittel {komma(a['min_zellmittel'][0], 2)} bis {komma(a['min_zellmittel'][1], 2)} "
          f"verschobene Stunden (größter Wert {a['min_max']})")
    steht(f"trifft es in **{a['kempe_gleich_min']} von {a['reparierbar']}**, sonst mehr (größter Wert {a['kempe_max']}, größter Abstand {a['kempe_abstand_max']})")
    # Kernbotschaft „wenige Verschiebungen“
    steht(f"reichen in den gemessenen Plänen wenige Verschiebungen (die beste Kempe-Kette höchstens {a['kempe_max']}) statt eines Neuplans")
    lo, hi = a["neuplan_anteil_highs"]
    steht(f"verschiebt im Zellmittel {lo * 100:.0f} bis {hi * 100:.0f} % aller Stunden")


def test_neuplan_vergleich():
    a = B.ausfall()
    lo, hi = a["neuplan_anteil_cpsat"]
    lh, hh = a["neuplan_anteil_highs"]
    steht(f"CP-SAT ohne Ziel kommt hier auf {lo * 100:.0f} bis {hi * 100:.0f} %, HiGHS ohne Ziel auf {lh * 100:.0f} bis {hh * 100:.0f} %")
    assert a["neuplan_mehr_als_kempe"] == a["reparierbar"]
    steht(f"In allen {a['reparierbar']} Fällen verschob der Neuplan mehr Stunden als die beste Kempe-Kette")


def test_sperren():
    s = B.sperren()
    assert s["klasse"] == 0 and s["ohne_zaehlung"] == 0 and s["ungeklaert"] == 0 and s["lehrkraft"] == s["unloesbar"]
    assert s["tage_lehrkraft"] == s["tage_unloesbar"] and s["q0_loesbar"] == s["q0"]
    steht(f"ohne Sperren alle {s['q0']} lösbar; **{tz(s['unloesbar'])} von {tz(s['instanzen'])}** unlösbar, **jeder** davon an einer einzigen Lehrkraft")
    steht(f"auch die {s['tage_unloesbar']} mit ganzen gesperrten Tagen")
    steht(f"{s['voll_s0_unloesbar']} der unlösbaren sind voll ausgelastet ohne Puffer")


def test_cpsat_lastzeile():
    s = B.sperren()
    rows = B.lade("kfb_messung_sperren")["zeilen"]
    assert all(r["wahr"] == "unlösbar" for r in rows if "offen" in (r["a"], r["b"]))      # „alle offenen sind unlösbar“
    assert s["offen_alle_lehrkraft"]
    steht(f"deterministische Zeitgrenze {komma(s['det_limit'], 0)})")
    steht(f"Klasse“ {s['offen_ohne_zeile']} offen, mit ihr {s['offen_mit_zeile']} ({s['erst_mit_zeile_bewiesen']} erst mit der Zeile bewiesen, "
          f"{s['nur_mit_zeile_offen']} erst mit ihr offen)")


def test_doppelstunden():
    d = B.doppel()
    steht(f"mit Tagesgrenze **{d['mit']['loesbar']} von {d['mit']['instanzen']}** lösbar, alle {d['mit']['unloesbar']} unlösbaren durch eine Zählung erklärt")
    assert d["mit"]["zaehlung"] == d["mit"]["unloesbar"] and d["mit"]["offen"] == 0
    assert all(k == 5 for (_n, k, _r, _s) in d["mit"]["unloesbar_zellen"])          # nur ungerade Tageslänge
    steht(f"ohne Tagesgrenze {d['ohne']['loesbar']} von {d['ohne']['instanzen']}, die eine unlösbare erklärt keine einfache Zählung")
    assert d["ohne"]["ohne_zaehlung"] == d["ohne"]["unloesbar"] == 1


def test_lueckenlos():
    ll = B.lueckenlos()
    steht(f"bei a = 0,7 in {ll[0.7]['bei_delta']}, bei a = 0,85 in {ll[0.85]['bei_delta']} von 120, alle übrigen mit Δ + 1")
    assert ll[0.7]["bei_delta"] + ll[0.7]["erst_plus1"] == 120 and ll[0.85]["bei_delta"] + ll[0.85]["erst_plus1"] == 120
    assert ll[1.0]["bei_delta"] == 120
    steht(f"nur Klassen lückenlos: {ll['nur_klassen_unloesbar']} von {ll['nur_klassen_instanzen']} unlösbar, Springstunden der Lehrkräfte in "
          f"{ll['springstunden_faelle']} von {ll['bewiesen']} bewiesenen Fällen")


def test_testzahl_in_der_readme():
    import subprocess
    import sys

    m = re.search(r"(\d+) Tests \(`pytest tests/`\)", README)
    assert m, "Testzahl fehlt"
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", str(Path(__file__).parent)], capture_output=True, text=True,
                         stdin=subprocess.DEVNULL, cwd=str(Path(__file__).resolve().parent.parent))
    gesammelt = re.search(r"(\d+) tests? collected", out.stdout)
    assert gesammelt and int(gesammelt.group(1)) == int(m.group(1)), out.stdout[-300:]
