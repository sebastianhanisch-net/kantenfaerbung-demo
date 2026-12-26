# Lehrkräfte × Klassen: Δ Zeitfenster reichen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kantenfaerbung-demo.streamlit.app/)**

Erstes Stück der Reihe „Stundenpläne“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Ein Stundenplan
ohne Sperren, Räume, Doppelstunden und Tagesgrenzen ist eine **Kantenfärbung** eines bipartiten Multigraphen (Lehrkräfte und Klassen als Knoten, eine Kante je
Unterrichtsstunde, Farbe = Zeitfenster). Nachfolger in der Reihe sind die Demos „Vorbelegung“ (Pläne mit festen Zellen) und „Klausurplan“ (Knoten- statt
Kantenfärbung, Konflikte aus gemeinsamen Studierenden). Rückverweise: `graph-coloring-demo` (Knotenfärbung, Greedy-Fallen, DSATUR auf bipartiten Graphen),
`augmenting-path-demo` (alternierende Pfade beim Matching), `round-robin-demo` (Kantenfärbung des vollständigen Graphen, nicht bipartit). Repository:
`github.com/sebastianhanisch-net/kantenfaerbung-demo`. Alle Pläne sind erfunden.

## Warum dieses Problem

**So viele Zeitfenster, wie die am stärksten belegte Lehrkraft oder Klasse Stunden hat (Δ), reichen immer, solange es keine Sperren, Räume, Doppelstunden oder
Tagesgrenzen gibt (Satz von König). Wer die Stunden einfach nacheinander ins erste freie Fenster legt (Greedy), fand diese Zahl bei voll ausgelasteten
Zufallsplänen (n = 8 bis 32, H = 6 bis 24) in 0 von 180, ein Tauschpfad zweier Fenster (Kempe-Kette) in allen. Fällt eine Lehrkraft, die noch ein freies
Fenster hat, eine Stunde aus, reichen in den gemessenen Plänen wenige Verschiebungen (die beste Kempe-Kette höchstens 22) statt eines Neuplans.**

Der Satz allein ist kein Befund. Gemessen ist, **wann** Greedy Δ verfehlt (es hängt daran, wie viele Lehrkräfte und Klassen nahe an Δ liegen), wie lang die
Wechselpfade werden, was ein Ausfall kostet und dass Sperrzeiten in den gemessenen Zufallsplänen nur unlösbar machten, was eine Zählung an einer Lehrkraft zeigt.

## Modell

* **Graph:** Knoten = Lehrkräfte und Klassen; eine Kante je Unterrichtsstunde (ein Paar mit 3 Stunden = 3 parallele Kanten). Ein Plan mit P Zeitfenstern ist eine
  Färbung der Kanten mit P Farben, an keinem Knoten zwei Kanten derselben Farbe. **Δ** = größte Stundenzahl einer Lehrkraft oder Klasse; weniger als Δ Fenster
  geht nie (Zählung), Δ reichen immer (König 1916, nach Schrijver, Satz 7.4; mit mehreren Stunden je Paar nach Schaerf, Abschnitt 2.1; nur bipartit,
  ohne Sperren, Räume, Doppelstunden, Tagesgrenzen).
* **Erzeuger** (`kfb_instanzen.py`, Zufallsgenerator SplitMix64 aus `kfb_rng.py`): **voll** (n Lehrkräfte, n Klassen, H zufällige Zuordnungen: jede Lehrkraft und
  jede Klasse genau H Stunden), **Auslastung a** (aus dem vollen Plan bleibt jede Stunde mit Wahrscheinlichkeit a), **fach** (jede Klasse H Stunden in min(8, H)
  Fächern, jedes Fach bei einer zufälligen Lehrkraft; Δ kommt dann von wenigen stark belasteten Lehrkräften).
* **Exaktes Modell** (Expander 📐 der App): binäre Variable je Paar und Fenster, Stundenzahl je Paar, höchstens eine Stunde je Lehrkraft bzw. Klasse und Fenster,
  gesperrte Zellen ohne Variable; beim Ausfall Ziel „möglichst viele alte Fenster behalten“. Gelöst mit HiGHS (ein Faden, `mip_rel_gap = 0`).

## Methodik

| Verfahren | Regel | Wo |
|---|---|---|
| Greedy (First-Fit) | jede Stunde ins kleinste Fenster, das bei Lehrkraft und Klasse frei ist; Reihenfolge zufällig oder Klasse für Klasse | `kfb_greedy.py` |
| DSATUR-Variante (nach Brélaz 1979) | auf dem Kantengraphen: zuerst die Stunde mit den meisten schon belegten verschiedenen Fenstern an ihren Enden, dann Grad im ganzen Kantengraphen (üblich: nur unter den ungefärbten), dann Zufall | `kfb_dsatur.py` |
| König mit Kempe-Kette | Greedy mit genau Δ Fenstern; ohne gemeinsames freies Fenster Wechselpfad a/b ab der Klasse tauschen | `kfb_kempe.py` |
| Ausfall per Kempe-Kette | freies Fenster b der Lehrkraft, nötigenfalls Wechselpfad b/a ab der Klasse; „erste“ = kleinstes b, „beste“ = jedes b probiert | `kfb_ausfall.py` |
| Zählung bei Sperren | Lehrkraft mit mehr Stunden als freien Fenstern; Klasse ohne Zuordnung ihrer Stunden zu freien Fenstern (erweiternde Pfade) | `kfb_zaehlung.py` |
| Exakt | HiGHS (App und Messung), CP-SAT nur in den Messskripten | `kfb_exakt.py`, `tools/` |

Zähleinheiten: **Fenster über Δ**; **Wechselpfade** (Reparaturen) und **umgefärbte Stunden**; **verschobene Stunden** (Stunde, deren altes Fenster im neuen Plan
beim selben Paar fehlt); **Pläne** (k von m). Sekunden kommen nur als Zeitgrenze vor, nie als Befund.

## Befunde (gemessen, keine Behauptungen)

Messskripte unter `tools/kfb_mess_*.py` (Entscheidungsregeln im Kopf jedes Skripts, vor dem Lauf geschrieben), Rohdaten und Berichte unter `daten/`. Jede Zahl
dieses Abschnitts prüft `tests/test_claims.py` gegen die Rohdaten (Spalte „Test“); die Rohdaten selbst sind eingefroren, nicht in der CI neu gerechnet.

| Frage | Befund | Test |
|---|---|---|
| Trifft Greedy Δ? (n = 8, 16, 32; H = 6, 12, 24; je 20 Pläne, 180 je Familie) | voll ausgelastet **0 von 180**, im Zellmittel 1,70 bis 4,10 Fenster über Δ (größter Einzelwert 5), Klasse für Klasse im Zellmittel bis 11,70; a = 0,95: 0 von 180; a = 0,9: 12 von 180; a = 0,8: 38 von 180; **fach: 166 von 180** | `test_greedy_je_familie` |
| Und DSATUR? | voll 17, a = 0,95 18, a = 0,9 66, a = 0,8 142, fach 177 von 180; gepaart bei voll in 141 Plänen besser als Greedy, in 36 gleich, in 3 schlechter | `test_dsatur_je_familie` |
| Unter 80 % Auslastung (zweite Messreihe, eigene Zufalls-Seeds, je a 180 Pläne) | Greedy = Δ bei a = 0,8 / 0,7 / 0,6 / 0,5 in 49 / 85 / 119 / 128 von 180, DSATUR in 148 / 167 / 176 / 178; Greedy trifft Δ also erst ab a = 0,6 in mindestens 90 von 180 (Hälfte; auf dem Raster 0,5 bis 0,8, feiner nicht gemessen); bei a = 0,8 schwankt es mit den Zufalls-Seeds (38 gegen 49) | `test_auslastung_unter_80` |
| König | in allen 1.620 Plänen beider Messreihen genau Δ Fenster, in beiden Reihenfolgen (Prüfer zählt neu) | `test_koenig_immer_delta` |
| Wechselpfade (voll ausgelastet, zufällige Reihenfolge) | 3,85 bis 14,04 Wechselpfade je 100 Stunden (Zellmittel), je Wechselpfad im Mittel 4,00 bis 13,05 umgefärbte Stunden, mehr bei größerem n | `test_wechselpfade` |
| Ausfall (voll und a = 0,9; n = 8, 16; H = 6, 12; Puffer s = 0, 1; 320 Pläne) | voll ohne Puffer **80 von 80** nach Zählung unlösbar (HiGHS bestätigt); in den 240 übrigen: Minimum im Zellmittel 1,35 bis 3,25 verschobene Stunden (größter Wert 8); die beste Kempe-Kette trifft es in **147 von 240**, sonst mehr (größter Wert 22, größter Abstand 18); ein Neuplan ohne Blick auf den alten verschiebt im Zellmittel 69 bis 88 % aller Stunden | `test_ausfall` |
| Sperrzeiten bei Lehrkräften (voll und fach, n = 8, 12, H = 10, s = 0, 2, einzelne Fenster oder ganze Tage, q = 0 bis 0,3; 1.600 Pläne) | ohne Sperren alle 320 lösbar; **1.029 von 1.600** unlösbar, **jeder** davon an einer einzigen Lehrkraft abzählbar (mehr Stunden als freie Fenster), auch die 519 mit ganzen gesperrten Tagen; die Klassen-Zuordnung war nie nötig, ohne Zählargument unlösbar: 0. 316 der unlösbaren sind voll ausgelastet ohne Puffer, wo jede Sperre nach Konstruktion unlösbar macht | `test_sperren` |
| CP-SAT bei Sperren (ein Worker, deterministische Zeitgrenze 5) | ohne die überflüssige Zeile „Summe der Stunden je Lehrkraft und je Klasse“ 169 offen, mit ihr 38 (132 erst mit der Zeile bewiesen, 1 erst mit ihr offen); alle offenen sind unlösbar, die Lehrkraft-Zählung entscheidet sie sofort | `test_cpsat_lastzeile` |
| Doppelstunden (voll ausgelastet, n = 4, 6; 5 Tage zu 4 oder 5 Fenstern; 480 Pläne je Fall) | mit Tagesgrenze **400 von 480** lösbar, alle 80 unlösbaren durch eine Zählung erklärt (Doppelstunden je Tag); ohne Tagesgrenze 479 von 480, die eine unlösbare erklärt keine einfache Zählung (ein Einzelfall, kein Härtebeleg) | `test_doppelstunden` |
| Lückenlos (ein Tag mit 5 oder 6 Fenstern, n = 4, 6, 8, je a 120 Pläne) | beidseitig lückenlos mit Δ Fenstern bei a = 0,7 in 118, bei a = 0,85 in 113 von 120, alle übrigen mit Δ + 1; nur Klassen lückenlos: 2 von 240 unlösbar, Springstunden der Lehrkräfte in 7 von 238 bewiesenen Fällen | `test_lueckenlos` |

**Gegenlage.** Ob Greedy Δ trifft, hängt daran, wie viele Lehrkräfte und Klassen nahe an Δ liegen: in der Familie fach erreichen im Mittel nur 1,0 bis 1,6
Lehrkräfte oder Klassen Δ, und Δ liegt beim 1,5- bis 2,2-Fachen der Klassenlast H (Zellmittel in `daten/kfb_messung_kern.txt`); Greedy trifft Δ in 166 von 180 Plänen; wie weit Greedy sonst danebenliegt, wächst bei voll ausgelasteten Plänen mit n und H (bei a = 0,9 und 0,8 nicht durchgehend). Das „weil“ ist eine Deutung der Zählungen, nicht
gemessen.

## Befunde und Korrekturen gegenüber dem Plan

* **Neu gemessen mit den Modulen dieser Demo** (gleicher Erzeuger, gleiche Zufalls-Seeds wie die Vormessung): Greedy, DSATUR, König, Ausfall, Doppelstunden und
  lückenlos ergeben dieselben Zählungen wie der Plan.
* **Neuplan:** Der Plan maß ihn mit CP-SAT ohne Ziel; die App rechnet mit HiGHS ohne Ziel. Beide sind in `daten/kfb_messung_ausfall.txt`;
  CP-SAT ohne Ziel kommt hier auf 71 bis 88 %, HiGHS ohne Ziel auf 69 bis 88 % (Zellmittel). In allen 240 Fällen verschob der Neuplan mehr Stunden als die beste Kempe-Kette.
* **CP-SAT bei Sperren:** Der Plan maß mit einer Wanduhr-Grenze. Weil hier vier Bauagenten parallel rechneten, misst die Demo mit einer
  deterministischen Zeitgrenze (wiederholbar bei gleicher OR-Tools-Version); die Zahlen weichen deshalb ab (siehe Tabelle).
* **Nicht neu gemessen:** die Suche nach schlechten Greedy-Reihenfolgen (Plan B2); sie steht deshalb nicht in dieser README.

## Ehrliche Grenzen

* Zufallspläne bis n = 32, H = 24, keine echten Schulpläne und keine schlimmsten Fälle. „Sperrzeiten machten nur unlösbar, was eine Zählung zeigt“ gilt für diese
  Zufallspläne; im schlimmsten Fall ist das Problem NP-vollständig, schon mit drei Fenstern und Sperren nur bei Lehrkräften (Even,
  Itai, Shamir 1975, zitiert nach Liang u. a. 2024, Anhang B.5.3).
* Nur Sperren bei Lehrkräften; Klassensperren und Räume sind nicht gemessen. Mehrere gleichzeitige Ausfälle sind nicht gemessen.
* Die Kurven der Auslastung in der App stehen auf je 20 Plänen je Reglerstellung; Unterschiede unter 3 von 20 nennt die App „kein klarer Unterschied“.
* CP-SAT-Zahlen hängen an Zeitgrenze und OR-Tools-Version; CP-SAT läuft nicht in der App.
* König (1916), Even, Itai und Shamir sowie Brélaz wurden nicht selbst gelesen; ihre Aussagen sind nach den unter „Literatur“ genannten Arbeiten zitiert.

## Literatur

* A. Schrijver, „[A Course in Combinatorial Optimization](https://homepages.cwi.nl/~lex/files/dict.pdf)“ (Skript, 23.03.2017), Satz 7.4: Kantenfärbungssatz von König (1916).
* A. Schaerf, „[A survey of automated timetabling](https://ir.cwi.nl/pub/4935/4935D.pdf)“, CWI-Report CS-R9567, 1995, Abschnitt 2: Stundenplanproblem als Kantenfärbung (2.1) und NP-Vollständigkeit mit Verfügbarkeiten (2.2), nach Even, Itai und Shamir (1976).
* P. P. Liang u. a., „[Multimodal learning without labeled multimodal data](https://arxiv.org/abs/2306.04539)“, ICLR 2024, Anhang B.5.3: das eingeschränkte Stundenplanproblem (drei Fenster) von Even, Itai und Shamir (1975).
* R. Lewis, „[Graph colouring: a visual tour](https://arxiv.org/abs/2602.18246)“, 2026, Definition 4: die DSATUR-Auswahlregel von Brélaz (1979).

## Verifikation

- **Handbeispiel** (`tests/test_handbeispiel.py`): Mini-Schule mit 3 Lehrkräften und 3 Klassen; mit 3 Fenstern kein Plan, mit 4 Fenstern 36 verschiedene (zwei
  Zählwege); Greedy Klasse für Klasse 5 Fenster; König 1 Wechselpfad mit 1 Stunde; Ausfall: Kempe 3 gegen Minimum 2 (Aufzählung über 9.312 Pläne); Doppelstunden
  und lückenlos wie im Abschnitt der App.
- **Einheiten und Eigenschaften** (`tests/test_einheiten.py`): König = Δ auf 200 Zufallsplänen, Kempe-Tausch erhält die Gültigkeit, Δ ≤ Greedy ≤ 2Δ − 1,
  Prüfer lehnt jede Verletzung ab.
- **Orakel** (`tests/test_oracle_kantenfaerbung.py`): kleinste Fensterzahl per Aufzählung = Δ; Minimum der verschobenen Stunden per HiGHS gegen Aufzählung und gegen
  CP-SAT; Lösbarkeit mit Sperren gegen Aufzählung; Klassen-Zuordnung gegen networkx-Fluss.
- **Randfälle, Verdikte, Presets, Oberfläche, Layout, Footer, Laufzeit-Importe, Kopie der Zufallsquelle** (Kopier-Test gegen eingefrorene Werte).
- **Eingefrorene Tabelle:** `tools/kfb_make_tables.py --check` rechnet `daten/kfb_eingefroren.json` neu; die Tests rechnen eine Stichprobe von Zellen nach.

## Tests

119 Tests (`pytest tests/`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `kfb_rng.py` | Zufallsgenerator SplitMix64 (Kopie von `rr_rng.py`, plattformfest) |
| `kfb_instanzen.py` | Erzeuger (voll, Auslastung, fach), Δ, Mini-Schule |
| `kfb_greedy.py`, `kfb_dsatur.py`, `kfb_kempe.py` | Greedy, DSATUR, König mit Kempe-Kette |
| `kfb_ausfall.py` | Ausfall per Kempe-Kette |
| `kfb_zaehlung.py` | Lehrkraft-Zählung und Klassen-Zuordnung bei Sperren |
| `kfb_pruefer.py` | unabhängige Prüfer (Plan, verschobene Stunden, Lücken, Doppelstunden) |
| `kfb_exakt.py` | HiGHS-Modell (Lösbarkeit, Minimum der verschobenen Stunden) |
| `kfb_evaluation.py` | Auswertung je Einstellung, Verdikte |
| `kfb_befunde.py` | gemessene Zahlen aus `daten/` für App, README und Tests |
| `kfb_visualization.py` | Plotly-Figuren (Achsen fest) |
| `kfb_constants.py`, `kfb_presets.py`, `kfb_layout.py` | Grenzen, Presets, Permalink, fester Kopf |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tools/kfb_mess_*.py`, `tools/kfb_make_tables.py` | Messskripte und Erzeuger der eingefrorenen Tabelle |
| `daten/` | Rohdaten und Berichte der Messungen |
| `tests/` | Handbeispiel, Einheiten, Orakel, Randfälle, Verdikte, Presets, Befunde, App, Layout, Footer |

## Bewusst nicht umgesetzt

* Räume, Klassensperren, Tagesgrenzen im Hauptmodell, mehrere gleichzeitige Ausfälle.
* Ein Experiment zur Greedy-Falle auf der Krone (steht in `graph-coloring-demo`).
* CP-SAT in der App (hält die Abhängigkeiten knapp; die Zahlen stehen eingefroren da).

## Urheberschaft

Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; geprüft wird automatisiert (Tests, Orakel) und mit Stichproben.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und HiGHS (highspy).

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
