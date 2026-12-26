"""Lehrkräfte × Klassen: Δ Zeitfenster reichen (Kantenfärbung) - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Stundenplan ohne Sperren, Räume, Doppelstunden und Tagesgrenzen ist eine Kantenfärbung eines bipartiten Multigraphen. Δ Zeitfenster
reichen immer (Satz von König); die Demo zeigt, wann Greedy sie verfehlt, wie ein Wechselpfad (Kempe-Kette) repariert, was ein Ausfall
kostet und was Sperrzeiten ändern. Alle Pläne sind erfunden.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import kfb_befunde as B
import kfb_constants as C
import kfb_evaluation as EV
import kfb_instanzen as I
import kfb_kempe as KE
import kfb_visualization as V
from kfb_layout import dunkles_design, kopf_css
from kfb_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Kantenfärbung – Sebastian Hanisch", layout="wide")


def komma(x: float, nd: int = 1) -> str:
    return f"{x:.{nd}f}".replace(".", ",")


def prozent(x: float) -> str:
    return f"{100 * x:.0f} %"


@st.cache_data(show_spinner=False)
def _analyse(settings):
    return EV.analyse(settings)


@st.cache_data(show_spinner=False)
def _ausfall(settings, s_puffer, ausfall_index):
    a = EV.analyse(settings)
    P = a.delta + s_puffer
    fenster, _ = KE.koenig(list(a.stunden), list(a.reihenfolge), P)
    return fenster, EV.ausfall_rechnen(list(a.stunden), fenster, ausfall_index, P, settings.n)


@st.cache_data(show_spinner=False)
def _sperren(settings, s_puffer, q, modell):
    a = EV.analyse(settings)
    P = a.delta + s_puffer
    gesperrt = EV.sperren_ziehen(settings.n, P, q, modell, settings.seed)
    return gesperrt, EV.sperren_rechnen(list(a.stunden), settings.n, P, gesperrt)


st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🗓️ Lehrkräfte × Klassen: Δ Zeitfenster reichen")

K1 = B.kern_familie("voll")
AU = B.ausfall()
SP = B.sperren()

st.markdown(
    f"""
Ein Stundenplan legt jede Unterrichtsstunde (Lehrkraft, Klasse) in ein **Zeitfenster**, ohne dass eine Lehrkraft oder eine Klasse zweimal im
selben Fenster sitzt. **Δ** ist die größte Stundenzahl einer Lehrkraft oder Klasse; weniger Fenster gehen nie.

**So viele Zeitfenster, wie die am stärksten belegte Lehrkraft oder Klasse Stunden hat (Δ), reichen immer, solange es keine Sperren, Räume,
Doppelstunden oder Tagesgrenzen gibt (Satz von König). Wer die Stunden einfach nacheinander ins erste freie Fenster legt (Greedy), fand diese
Zahl bei voll ausgelasteten Zufallsplänen (n = 8 bis 32, H = 6 bis 24) in {K1['greedy_delta']} von {K1['instanzen']}, ein Tauschpfad zweier
Fenster (Kempe-Kette) in allen. Fällt eine Lehrkraft, die noch ein freies Fenster hat, eine Stunde aus, reichen in den gemessenen Plänen
wenige Verschiebungen (die beste Kempe-Kette höchstens {AU['kempe_max']}) statt eines Neuplans.**

Weiter unten: die Abschnitte **🔬 Auslastung**, **🔬 Schritt für Schritt**, **🔬 Ausfall**, **🔬 Sperrzeiten**, **🔬 Doppelstunden und
lückenlose Tage**, **🚧 Wo die Annahmen enden** und die Expander **⚠️ Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische
Formulierung**. Alle Pläne sind erfunden.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/stundenplan-zeitfenster-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Stundenplan legt jede Unterrichtsstunde in ein **Zeitfenster**, ohne dass eine Lehrkraft oder eine Klasse zur selben Zeit zwei Stunden hat. Wer die meisten Stunden hat, Lehrkraft oder Klasse, braucht für jede ein eigenes Fenster. Weniger Fenster als diese größte Stundenzahl gehen also nicht. Der **Satz von König** sagt: Ohne Sperrzeiten, Räume, Doppelstunden und Tagesgrenzen reicht genau diese Zahl auch.

Wer die Stunden einfach der Reihe nach ins erste freie Fenster legt, findet diese Zahl nicht in jedem Fall. Dann hilft ein **Tausch zweier Fenster entlang einer Kette** (Kempe-Kette): Er macht ein Fenster frei, ohne woanders einen Zusammenstoß zu erzeugen. Die Demo zeigt diesen Tausch Schritt für Schritt.

Mit Sperrzeiten gilt der Satz nicht mehr, und im schlimmsten Fall ist schon die Frage „gibt es einen Plan?“ schwer. In den erfundenen Plänen der Demo genügte trotzdem eine einfache Zählung an einer Lehrkraft, um jeden unmöglichen Plan zu erkennen. Fällt eine Lehrkraft aus, repariert eine kurze Kette den alten Plan, statt ihn neu zu würfeln.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/stundenplan-zeitfenster-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Kantenfärbung", expanded=True):
    st.markdown(
        """
1. **Modell:** Lehrkräfte und Klassen sind Knoten, jede Unterrichtsstunde ist eine Kante zwischen ihrer Lehrkraft und ihrer Klasse
   (drei Stunden Mathe in der 7a sind drei parallele Kanten). Der Graph ist **bipartit** (Kanten gehen nur zwischen Lehrkräften und
   Klassen) und ein **Multigraph** (Kanten dürfen sich wiederholen). Ein Plan ist eine **Kantenfärbung**: Farbe = Zeitfenster, an keinem
   Knoten zwei Kanten derselben Farbe.
2. **Greedy (First-Fit):** Stunde für Stunde ins kleinste Fenster, das bei Lehrkraft und Klasse frei ist. Je nach Reihenfolge braucht
   das mehr als Δ Fenster, höchstens aber 2Δ − 1.
3. **DSATUR** (Variante nach Brélaz 1979): als Nächstes die Stunde, an deren Lehrkraft und Klasse schon die meisten verschiedenen Fenster belegt sind.
   Bei Gleichstand zählt hier der Grad im ganzen Kantengraphen, dann der Zufall (die übliche Regel zählt nur die noch ungefärbten Nachbarn).
   Hier läuft es auf dem Kantengraphen (Stunden als Knoten); der ist nicht bipartit, DSATUR ist dort nicht garantiert optimal.
4. **König mit Kempe-Kette:** Greedy mit genau Δ Fenstern. Findet eine Stunde kein gemeinsames freies Fenster, gibt es ein Fenster a,
   das bei der Lehrkraft frei ist, und ein Fenster b, das bei der Klasse frei ist. Der **Wechselpfad** (Kempe-Kette) beginnt bei der
   Klasse mit ihrer Stunde in a, geht zu deren Lehrkraft und dort mit ihrer Stunde in b weiter, dann wieder a … Tauscht man auf dem Pfad
   a und b, wird a bei der Klasse frei.
5. **Warum das immer geht:** Weil der Graph bipartit ist, kann der Pfad nicht bei der Lehrkraft der neuen Stunde ankommen; a bleibt
   dort frei. So kommt jede Stunde in eines der Δ Fenster (Satz von König, 1916).
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Plan**")
    n = st.slider("Lehrkräfte = Klassen n", *bounds("n_slider"), key="n_slider", help="Gleich viele Lehrkräfte wie Klassen.")
    H = st.slider("Stunden je Klasse H", *bounds("h_slider"), key="h_slider",
                  help="Im voll ausgelasteten Plan hat jede Lehrkraft und jede Klasse genau H Stunden.")
    art = st.select_slider(
        "Auslastung a (oder Familie fach)", options=list(C.PLAN_ARTEN), key="art_slider", format_func=C.plan_art_text,
        help="Aus dem voll ausgelasteten Plan bleibt jede Stunde mit Wahrscheinlichkeit a. „fach“: jede Klasse hat H Stunden in bis zu 8 "
             "Fächern, jedes Fach bei einer zufälligen Lehrkraft; Δ kommt dann von wenigen stark belasteten Lehrkräften.",
    )
    st.markdown("**Greedy**")
    reihenfolge = st.radio("Reihenfolge der Stunden", list(C.REIHENFOLGEN), key="reihenfolge_radio",
                           help="zufällig, oder Klasse für Klasse wie ein Plan von Hand. König benutzt dieselbe Reihenfolge.")
    seed = st.number_input("Zufalls-Seed des Plans", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neuen Plan generieren", width="stretch", on_click=randomize_seed)

sync_query_params({"n_slider": int(n), "h_slider": int(H), "art_slider": int(art), "reihenfolge_radio": reihenfolge, "seed_input": int(seed)})

settings = EV.Settings(int(n), int(H), int(art), reihenfolge, int(seed))
a = _analyse(settings)
n = settings.n

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: Wie viele Zeitfenster braucht der Plan?")
m0, m1, m2, m3 = st.columns(4)
m0.metric("Δ (untere Schranke)", a.delta, help="Größte Stundenzahl einer Lehrkraft oder Klasse; weniger Fenster gehen nie.")
# Delta immer als „mein Wert minus Referenz“; die Farbe regelt delta_color="inverse" (Vorzeichen-Falle, DEMO-PLAYBOOK §2).
m1.metric(f"Greedy ({reihenfolge})", a.greedy_fenster, delta=f"{a.greedy_fenster - a.delta:+d} gegen Δ", delta_color="inverse")
m2.metric("DSATUR", a.dsatur_fenster, delta=f"{a.dsatur_fenster - a.delta:+d} gegen Δ", delta_color="inverse")
m3.metric("König (Kempe-Ketten)", a.delta, delta=f"{len(a.reparaturen)} Wechselpfade", delta_color="off")
st.caption(f"{len(a.stunden)} Stunden, {n} Lehrkräfte, {n} Klassen; {a.knoten_delta} Lehrkräfte und Klassen haben genau Δ = {a.delta} Stunden.")

t_g, t_k, t_d = st.tabs(["Greedy", "König", "DSATUR"])
spalten = max(a.greedy_fenster, a.dsatur_fenster, a.delta)
with t_g:
    st.plotly_chart(V.build_raster(a.stunden, a.greedy, n, spalten, a.delta), width="stretch", key="raster_greedy")
with t_k:
    st.plotly_chart(V.build_raster(a.stunden, a.koenig, n, spalten, a.delta), width="stretch", key="raster_koenig")
with t_d:
    st.plotly_chart(V.build_raster(a.stunden, a.dsatur, n, spalten, a.delta), width="stretch", key="raster_dsatur")
st.caption("Zeile = Lehrkraft, Spalte = Zeitfenster, Text = Klasse. Rot: Stunden in Fenstern jenseits von Δ (die gestrichelte Linie).")

st.markdown("## ❓ Kernfrage: Reichen Δ Zeitfenster, und findet Greedy sie?")
kind, text = EV.verdict_delta(a.delta, a.greedy_fenster, a.dsatur_fenster, len(a.reparaturen), a.knoten_delta, reihenfolge)
getattr(st, kind)(text)

st.markdown("---")

# --- Experiment: Auslastung ---------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Auslastung: Greedy gegen DSATUR")
st.markdown(
    f"""
Ob Greedy Δ trifft, hängt daran, wie viele Lehrkräfte und Klassen nahe an Δ liegen. Die Kurven zeigen für **n = {n}, H = {H}** je
Auslastung {C.EINGEFROREN_JE_ZELLE} eingefrorene Zufallspläne (eigene Zufalls-Seeds, nicht der Plan oben): in wie vielen trifft
Greedy (zufällige Reihenfolge) bzw. DSATUR genau Δ?
"""
)
kurve = B.auslastung_kurve(n, H)
st.plotly_chart(V.build_auslastung(kurve, None if art == C.FACH else art / 100, C.EINGEFROREN_JE_ZELLE), width="stretch", key="auslastung")
g_t, d_t = B.auslastung_zelle(art, n, H)
st.markdown(f"**Bei {C.plan_art_text(art)}:**")
kind, text = EV.verdict_auslastung(g_t, d_t)
getattr(st, kind)(text)

zeilen = []
for fam, label in (("voll", "voll ausgelastet"), ("a=0.95", "a = 0,95"), ("a=0.9", "a = 0,9"), ("a=0.8", "a = 0,8"), ("fach", "fach")):
    k = B.kern_familie(fam)
    zeilen.append(f"| {label} | {k['greedy_delta']} von {k['instanzen']} | {k['dsatur_delta']} von {k['instanzen']} | {k['mit_reparatur']} von {k['instanzen']} |")
for a_ in ("a=0.7", "a=0.6", "a=0.5"):
    k = B.kern_familie(a_, "B")
    zeilen.append(f"| {a_.replace('a=', 'a = ').replace('.', ',')} | {k['greedy_delta']} von {k['instanzen']} | {k['dsatur_delta']} von {k['instanzen']} | {k['mit_reparatur']} von {k['instanzen']} |")
with st.expander("Messung über größere Pläne (n = 8, 16, 32; H = 6, 12, 24; je 20 Pläne)"):
    st.markdown("| Plan | Greedy = Δ | DSATUR = Δ | König brauchte einen Wechselpfad |\n|---|---|---|---|\n" + "\n".join(zeilen))
    st.caption("a = 0,5 bis 0,7 aus einer zweiten Messreihe mit eigenen Zufalls-Seeds; dort liegt a = 0,8 bei "
               f"{B.kern_familie('a=0.8', 'B')['greedy_delta']} statt {B.kern_familie('a=0.8')['greedy_delta']} von 180 (Schwankung der Zufalls-Seeds).")

st.markdown("---")

# --- Experiment: Schritt für Schritt ------------------------------------------------------------------------------------------------------

st.subheader("🔬 Schritt für Schritt: ein Engpass und sein Wechselpfad")
quelle = st.radio("Plan", ["Mini-Schule (3 Lehrkräfte, 3 Klassen)", "Plan aus der Seitenleiste"], horizontal=True, key="schritt_quelle")
if quelle.startswith("Mini"):
    st_list = list(I.MINI_SCHULE)
    n_s = 3
    D_s = I.delta(st_list)
    _, reps = KE.koenig(st_list, range(len(st_list)), D_s, protokoll=True)
    st.caption("Mini-Schule: Lehrkraft A unterrichtet 7a zweimal, 7b und 7c je einmal; B hat 7b doppelt, C 7c doppelt; alle haben 4 Stunden. "
               "Die Stunden kommen Klasse für Klasse dran.")
else:
    st_list = list(a.stunden)
    n_s = n
    D_s = a.delta
    reps = list(a.reparaturen)
if not reps:
    st.success(f"König kommt hier ohne einen einzigen Wechselpfad aus: jede Stunde fand in der gewählten Reihenfolge ein gemeinsames freies "
               f"Fenster unter den Δ = {D_s}.")
else:
    nr = 1
    if len(reps) > 1:
        nr = st.slider("Wechselpfad Nr.", 1, len(reps), 1, key=f"schritt_nr_{quelle[:4]}_{len(reps)}_{settings}")
    r = reps[nr - 1]
    t_e, c_e = st_list[r.stunde]
    vorher = list(r.vorher)
    nachher = list(vorher)
    for i in r.pfad:
        nachher[i] = r.b if vorher[i] == r.a else r.a
    nachher[r.stunde] = r.a
    st.markdown(
        f"Stunde **{EV.lehrkraft_name(t_e)} – Klasse {EV.klassen_name(c_e, n_s)}** findet kein gemeinsames freies Fenster: "
        f"Fenster {r.a + 1} ist bei der Lehrkraft frei, aber bei der Klasse belegt; Fenster {r.b + 1} ist bei der Klasse frei, aber bei der "
        f"Lehrkraft belegt. Orange: die Stunden des Wechselpfads (Wechselpfad {nr} von {len(reps)})."
    )
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(V.build_raster(st_list, vorher, n_s, D_s, D_s, hervor=r.pfad, titel="vorher"), width="stretch", key="schritt_vorher")
    with c2:
        st.plotly_chart(V.build_raster(st_list, nachher, n_s, D_s, D_s, hervor=list(r.pfad) + [r.stunde], titel="nach dem Tausch"),
                        width="stretch", key="schritt_nachher")
    kind, text = EV.verdict_pfad(len(r.pfad), r.a, r.b)
    getattr(st, kind)(text)
    zl = B.kern_zellen("voll")
    st.caption(f"Bei voll ausgelasteten Plänen mit n = 8 bis 32 und H = 6 bis 24 färbte ein Wechselpfad im Mittel "
               f"{komma(min(z['umgefaerbt_je_rep'] for z in zl), 2)} bis {komma(max(z['umgefaerbt_je_rep'] for z in zl), 2)} Stunden um "
               f"(Mittel je Zelle, 20 Pläne je Zelle), mehr bei größerem n.")

st.markdown("---")

# --- Experiment: Ausfall -------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Ausfall: eine Stunde muss woanders hin")
st.markdown(
    f"""
Plan A ist der König-Plan mit **P = Δ + s** Fenstern (s = Puffer). Eine Lehrkraft kann in einem ihrer Fenster nicht (Sperre); ihre Stunde dort
muss verlegt werden. Gezählt werden **verschobene Stunden**: Stunden, deren altes Fenster im neuen Plan beim selben Paar Lehrkraft–Klasse fehlt.
Verglichen werden die **Kempe-Kette** (ein freies Fenster b der Lehrkraft, nötigenfalls Tausch b/a ab der Klasse; jedes b probiert), das
**Minimum** (HiGHS, Zeitgrenze {komma(C.ZEITLIMIT_HIGHS, 0)} s) und ein **Neuplan**, der den alten Plan nicht beachtet (HiGHS ohne Ziel).
"""
)
ca, cb, cc = st.columns(3)
with ca:
    lehrkraft = st.selectbox("Lehrkraft", list(range(n)), format_func=EV.lehrkraft_name, key=f"ausfall_lehrkraft_{n}")
with cc:
    s_puffer = st.slider("Puffer s (Fenster über Δ)", 0, C.PUFFER_MAX, 1, key="ausfall_puffer")
P_a = a.delta + s_puffer
plan_a, _ = KE.koenig(list(a.stunden), list(a.reihenfolge), P_a)
ihre = sorted((plan_a[i], i) for i, (t, _c) in enumerate(a.stunden) if t == lehrkraft)
if not ihre:
    st.info(f"{EV.lehrkraft_name(lehrkraft)} hat in diesem Plan keine Stunde.")
else:
    with cb:
        wahl = st.selectbox("Ausfall im Fenster", [i for _k, i in ihre], key=f"ausfall_stunde_{lehrkraft}_{n}_{settings.H}_{settings.art}_{settings.reihenfolge}_{settings.seed}_{s_puffer}",
                            format_func=lambda i: f"{plan_a[i] + 1} (Klasse {EV.klassen_name(a.stunden[i][1], n)})")
    with st.spinner("Kempe-Ketten, Minimum und Neuplan werden gerechnet (höchstens etwa 10 s) …"):
        plan_a2, erg = _ausfall(settings, s_puffer, wahl)
    if not erg.zaehlung_unloesbar:
        m_1, m_2, m_3, m_4 = st.columns(4)
        m_1.metric("Kempe erste (kleinstes b)", erg.kempe[0].verschoben)
        m_2.metric("Kempe beste (jedes b)", min(v.verschoben for v in erg.kempe))
        st_txt = {"optimal": "Minimum (bewiesen)", "zulässig": "HiGHS, bester gefundener Wert"}.get(erg.minimum.status, "HiGHS: kein Wert")
        m_3.metric(st_txt, erg.min_verschoben if erg.min_verschoben is not None else "–")
        m_4.metric("Neuplan ohne Blick auf den alten", erg.neuplan_verschoben if erg.neuplan_verschoben is not None else "–",
                   help=f"von {erg.stunden_gesamt} Stunden")
        beste = min(erg.kempe, key=lambda v: (v.verschoben, v.b))
        geaendert = [i for i in range(len(a.stunden)) if beste.fenster[i] != plan_a2[i]]
        st.plotly_chart(V.build_raster(a.stunden, list(beste.fenster), n, P_a, P_a, hervor=geaendert,
                                       gesperrt={(lehrkraft, plan_a2[wahl])}, titel="nach der besten Kempe-Reparatur"),
                        width="stretch", key="ausfall_raster")
        st.caption("Orange: Stunden, die ihr Fenster gewechselt haben; grau mit ✕: die gesperrte Zelle.")
    kind, text = EV.verdict_ausfall(erg, EV.lehrkraft_name(lehrkraft))
    getattr(st, kind)(text)
lo_h, hi_h = AU["neuplan_anteil_highs"]
st.caption(
    f"Messung ({AU['instanzen']} Pläne: voll und a = 0,9; n = 8, 16; H = 6, 12; s = 0, 1): {AU['voll_s0_unloesbar']} von {AU['voll_s0']} voll "
    f"ausgelasteten Plänen ohne Puffer nach Zählung unlösbar; in den {AU['reparierbar']} übrigen Minimum im Zellmittel "
    f"{komma(AU['min_zellmittel'][0], 2)} bis {komma(AU['min_zellmittel'][1], 2)} verschobene Stunden (größter Wert {AU['min_max']}); die beste "
    f"Kempe-Kette trifft es in {AU['kempe_gleich_min']} von {AU['reparierbar']} (größter Wert {AU['kempe_max']}); der Neuplan (HiGHS ohne Ziel) "
    f"verschiebt im Zellmittel {prozent(lo_h)} bis {prozent(hi_h)} aller Stunden."
)

st.markdown("---")

# --- Experiment: Sperrzeiten -----------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Sperrzeiten bei Lehrkräften: schwer im schlimmsten Fall, leicht im Zufall")
st.markdown(
    f"""
Mit **Sperrzeiten** (eine Lehrkraft kann in bestimmten Fenstern nicht) gilt der Satz von König nicht mehr. Im schlimmsten Fall ist die Frage
„gibt es einen Plan?“ dann NP-vollständig, schon mit drei Fenstern und Sperren nur bei Lehrkräften (Even, Itai, Shamir 1975, zitiert nach
[Liang u. a. 2024](https://arxiv.org/abs/2306.04539), Anhang B.5.3): Niemand kennt ein Verfahren, das jede Instanz schnell entscheidet.
Für die Zufallspläne hier zählt die Demo zuerst zwei Dinge: Hat eine Lehrkraft mehr Stunden als freie Fenster? Kann eine Klasse ihre Stunden
auf verschiedene Fenster legen, in denen ihre Lehrkräfte frei sind? Nur wenn keins von beiden den Plan ausschließt, rechnet HiGHS (Zeitgrenze {komma(C.ZEITLIMIT_HIGHS, 0)} s).
"""
)
sa, sb, sc = st.columns(3)
with sa:
    q = st.select_slider("Sperrwahrscheinlichkeit q", options=list(C.Q_STUFEN), value=0.1, key="sperr_q", format_func=lambda x: komma(x, 2))
with sb:
    modell = st.radio("Sperren", ["einzeln", "tage"], key="sperr_modell", horizontal=True,
                      format_func=lambda m: "einzelne Fenster" if m == "einzeln" else "ganze Tage (5 Tage)")
with sc:
    s_sperr = st.slider("Puffer s (Fenster über Δ)", 0, C.PUFFER_MAX, 2, key="sperr_puffer")
with st.spinner(f"Zählung, nötigenfalls HiGHS (höchstens etwa {komma(C.ZEITLIMIT_HIGHS, 0)} s) …"):
    gesperrt, se = _sperren(settings, s_sperr, q, modell)
st.plotly_chart(V.build_raster([], [], n, a.delta + s_sperr, a.delta, gesperrt=gesperrt, titel="gesperrte Zellen (Lehrkraft × Fenster)"),
                width="stretch", key="sperr_raster")
kind, text = EV.verdict_sperren(se, n)
getattr(st, kind)(text)
st.markdown(
    f"""
**Messung** ({EV.zahl(SP['instanzen'])} Zufallspläne: voll und fach, n = 8, 12, H = 10, s = 0, 2, Sperren einzeln oder ganze Tage, q = 0 bis 0,3):
{EV.zahl(SP['unloesbar'])} waren unlösbar, und **jeder** davon war an einer einzigen Lehrkraft abzählbar (mehr Stunden als freie Fenster), auch die
{SP['tage_unloesbar']} mit ganzen gesperrten Tagen; die Klassen-Zählung brauchte es nie, ohne Zählargument unlösbar: {SP['ohne_zaehlung']}.
{SP['voll_s0_unloesbar']} der unlösbaren sind voll ausgelastet ohne Puffer, wo jede Sperre nach Konstruktion unlösbar macht. Das ist ein Befund
über diese Zufallspläne, keine Aussage über das Problem: Im schlimmsten Fall bleibt es schwer.

**Modellierungs-Lehre (eingefroren, nicht live):** CP-SAT (ein Worker, deterministische Zeitgrenze {komma(SP['det_limit'], 0)}) ließ
{SP['offen_ohne_zeile']} der unlösbaren Instanzen offen; mit einer zusätzlichen, mathematisch überflüssigen Zeile „Summe der Stunden je Lehrkraft
und je Klasse“ waren es {SP['offen_mit_zeile']} ({SP['erst_mit_zeile_bewiesen']} der {SP['offen_ohne_zeile']} bewiesen, aber
{SP['nur_mit_zeile_offen']} andere wurden erst mit der Zeile offen). Die Lehrkraft-Zählung entscheidet jede dieser Instanzen sofort.
"""
)

st.markdown("---")

# --- Doppelstunden und lückenlos --------------------------------------------------------------------------------------------------------------

DP = B.doppel()
LL = B.lueckenlos()
st.subheader("🔬 Doppelstunden und lückenlose Tage")
st.markdown(
    f"""
**Doppelstunden** (zwei Fenster am Stück, am selben Tag): Eine Lehrkraft mit 3 Doppelstunden passt nicht in 2 Tage zu je 3 Fenstern, obwohl
6 Stunden = 6 Fenster: Ein Tag mit 3 Fenstern fasst nur eine Doppelstunde. Ohne Tagesgrenze gibt es genau eine Lage (1–2, 3–4, 5–6), bei 2 Tagen
zu 4 Fenstern passen sogar 4 Doppelstunden. **Messung** (voll ausgelastet, n = 4, 6; 5 Tage zu 4 oder 5 Fenstern; Puffer 0 oder 1; Anteil der
Stunden in Doppelstunden {prozent(DP['anteil'][0])} bis {prozent(DP['anteil'][1])}): **mit Tagesgrenze** {DP['mit']['loesbar']} von
{DP['mit']['instanzen']} lösbar, jede der {DP['mit']['unloesbar']} unlösbaren durch eine Zählung erklärt (Doppelstunden je Tag);
**ohne Tagesgrenze** {DP['ohne']['loesbar']} von {DP['ohne']['instanzen']} lösbar; von den {DP['ohne']['unloesbar']} unlösbaren erklärt
{DP['ohne']['ohne_zaehlung']} keine einfache Zählung (HiGHS bestätigt die Unlösbarkeit). Ein Einzelfall ist kein Härtebeleg.

**Lückenlos** (keine Springstunden, also keine freien Fenster zwischen zwei Stunden): Zwei Lehrkräfte geben je eine Stunde in 7a, 7b, 7c (Δ = 3).
Mit 3 Fenstern gibt es Pläne, aber keinen ohne Lücke, nicht einmal nur für die Klassen; mit 4 Fenstern 12 lückenlose. **Messung** (ein Tag mit
5 oder 6 Fenstern, n = 4, 6, 8, je Zeile 120 Pläne): beidseitig lückenlos mit Δ Fenstern bei a = 0,7 in {LL[0.7]['bei_delta']} von
{LL[0.7]['instanzen']}, bei a = 0,85 in {LL[0.85]['bei_delta']} von {LL[0.85]['instanzen']}, alle übrigen mit Δ + 1; bei a = 1,0 automatisch
({LL[1.0]['bei_delta']} von {LL[1.0]['instanzen']}).
"""
)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Keine Sperren** | Der Satz von König gilt nicht mehr; im schlimmsten Fall NP-vollständig. In den Zufallsplänen hier erklärte eine Lehrkraft-Zählung jeden der {EV.zahl(SP['unloesbar'])} unlösbaren. | Abschnitt Sperrzeiten |
| **Keine festen Zellen** | Feste Zellen können einen Plan unergänzbar machen, obwohl Δ Fenster da sind (im n × n-Plan schon mit n festen Stunden, mit einer einzigen nicht). | Demo „Vorbelegung“ dieser Reihe |
| **Keine Doppelstunden und Tagesgrenzen** | Mit Tagesgrenze {DP['mit']['unloesbar']} von {DP['mit']['instanzen']} gemessenen vollen Plänen unlösbar, alle mit ungerader Tageslänge und fast nur Doppelstunden (Zählung). | Abschnitt Doppelstunden |
| **Klassen statt Studierender** | Konflikte kommen bei Klausuren aus gemeinsamen Studierenden: Knoten- statt Kantenfärbung. | Demo „Klausurplan“ dieser Reihe |
| **Keine Räume** | Räume sind eine dritte Ressource; der Plan bleibt dann keine Kantenfärbung. | nicht in dieser Demo |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen.** Alle Pläne sind erfunden (Zufallsgenerator SplitMix64 mit festen Zufalls-Seeds). Gleich viele Lehrkräfte wie Klassen. Eine Stunde
ist eine Kante; Fächer zählen nur in der Familie „fach“ (sie bestimmen, welche Lehrkraft eine Klasse unterrichtet). Sperren gibt es nur bei
Lehrkräften, Klassensperren sind nicht gemessen.

**Grenzen.** Gemessen sind Zufallspläne bis n = 32 und H = 24, keine echten Schulpläne und keine schlimmsten Fälle. Die Kurven der Auslastung
stehen auf je 20 Plänen; Unterschiede unter 3 von 20 gelten als Rauschen. „Minimum“ steht nur da, wo HiGHS die Optimalität bewiesen hat. Die
CP-SAT-Zahlen hängen an der Zeitgrenze und der Version von OR-Tools; sie sind eingefroren, CP-SAT läuft in der App nicht.

**Bekannte Probleme und Unsicherheiten.** König (1916), Even, Itai und Shamir sowie Brélaz wurden nicht selbst gelesen; ihre Aussagen sind nach den
Arbeiten im 📐-Expander zitiert. Die Rechenzeit in der Cloud ist nicht gemessen; bei Zeitgrenze sagt die App „bester
gefundener Wert“ statt „Minimum“. Die Ansicht ist nur mit AppTest geprüft; die Sichtprüfung im Browser steht aus.
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/stundenplan-zeitfenster-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Lehrkräfte $L$, Klassen $K$, die Stundenzahl $m_{tc}$ jedes Paares und $P$ Zeitfenster; gesucht ist eine Belegung $x_{tcp}$, in der jede Lehrkraft und jede Klasse je Fenster höchstens eine Stunde hat.

| Symbol | Bedeutung |
|---|---|
| $L$, $K$ | Menge der Lehrkräfte bzw. der Klassen |
| $t$, $c$ | eine Lehrkraft bzw. eine Klasse; $(t, c)$ ist ein Paar |
| $m_{tc}$ | Stunden der Lehrkraft $t$ in der Klasse $c$ |
| $P$, $p$ | Zahl der Zeitfenster bzw. ein einzelnes Fenster |
| $x_{tcp}$ | 1, wenn das Paar $(t, c)$ eine Stunde in Fenster $p$ hat, sonst 0 |
| $\Delta$ | größte Stundenzahl einer Lehrkraft oder Klasse |
| $S$ | gesperrte Zellen $(t, p)$: Lehrkraft $t$ kann in Fenster $p$ nicht |
| $\bar f_{tc}$ | Fenster des Paares im alten Plan (Ausfall) |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/stundenplan-zeitfenster-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben** Lehrkräfte $L$, Klassen $K$, Stundenzahlen $m_{tc} \ge 0$ je Paar $(t, c)$ und $P$ Zeitfenster. **Gesucht** $x_{tcp} \in \{0, 1\}$
(Paar $(t, c)$ hat eine Stunde in Fenster $p$).

| Symbol | Bedeutung |
|---|---|
| $m_{tc}$ | Stunden der Lehrkraft $t$ in der Klasse $c$ |
| $\Delta$ | größte Stundenzahl einer Lehrkraft oder Klasse |
| $S$ | gesperrte Zellen $(t, p)$ |
| $\bar f_{tc}$ | Fenster des Paares im alten Plan (Ausfall) |

Ein Plan ist zulässig, wenn
"""
    )
    st.markdown(r"$$\sum_{p=1}^{P} x_{tcp} = m_{tc} \quad \text{für alle } (t, c)$$")
    st.markdown(r"$$\sum_{c \in K} x_{tcp} \le 1 \quad \text{für alle } t \in L,\ p, \qquad \sum_{t \in L} x_{tcp} \le 1 \quad \text{für alle } c \in K,\ p$$")
    st.markdown(r"$$x_{tcp} = 0 \quad \text{für alle } (t, p) \in S$$")
    st.markdown(
        r"""
**Schranke und Satz.** $P \ge \Delta = \max\bigl(\max_t \sum_c m_{tc},\ \max_c \sum_t m_{tc}\bigr)$ ist nötig; ohne Sperren ($S = \emptyset$)
ist $P = \Delta$ auch hinreichend, weil der Graph bipartit ist (König 1916; der Beweis ist der Wechselpfad oben).

**Ausfall.** Ziel: möglichst viele alte Fenster behalten,
"""
    )
    st.markdown(r"$$\max \sum_{(t, c)} \sum_{p \in \bar f_{tc}} x_{tcp}$$")
    st.markdown(
        r"""
die verschobenen Stunden sind $\sum_{t,c} m_{tc}$ minus dieser Wert. Die App löst das Modell mit HiGHS (ein Faden, `mip_rel_gap = 0`).

**Literatur:** D. König (1916), Kantenfärbungssatz für bipartite Graphen, nach [A. Schrijver, *A Course in Combinatorial Optimization*](https://homepages.cwi.nl/~lex/files/dict.pdf),
Satz 7.4; S. Even, A. Itai, A. Shamir (1976), Stundenplanproblem und NP-Vollständigkeit mit Verfügbarkeiten, nach
[A. Schaerf, *A survey of automated timetabling*](https://ir.cwi.nl/pub/4935/4935D.pdf), Abschnitt 2; D. Brélaz (1979), DSATUR, nach
[R. Lewis, *Graph colouring: a visual tour*](https://arxiv.org/abs/2602.18246), Definition 4.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
