"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def test_ansichten_der_experimente_ohne_fehler():
    at = _fresh_app()
    at.radio(key="schritt_quelle").set_value("Plan aus der Seitenleiste").run(timeout=TIMEOUT)
    assert not at.exception
    at.radio(key="schritt_quelle").set_value("Mini-Schule (3 Lehrkräfte, 3 Klassen)").run(timeout=TIMEOUT)
    assert not at.exception
    assert any("Wechselpfad mit 1 Stunde" in i.value for i in at.info)
    at.slider(key="ausfall_puffer").set_value(0).run(timeout=TIMEOUT)
    assert not at.exception
    assert any("Nach Zählung unlösbar" in e.value for e in at.error)          # s = 0 im voll ausgelasteten Plan: keine freie Stunde
    at.slider(key="ausfall_puffer").set_value(3).run(timeout=TIMEOUT)
    assert not at.exception
    for q in (0.0, 0.3):
        at.select_slider(key="sperr_q").set_value(q).run(timeout=TIMEOUT)
        assert not at.exception
    at.radio(key="sperr_modell").set_value("tage").run(timeout=TIMEOUT)
    at.slider(key="sperr_puffer").set_value(0).run(timeout=TIMEOUT)
    assert not at.exception


def test_jede_plan_art_und_reihenfolge_laeuft():
    at = _fresh_app()
    for art in (50, 75, 0):
        at.select_slider(key="art_slider").set_value(art).run(timeout=TIMEOUT)
        assert not at.exception, art
    at.radio(key="reihenfolge_radio").set_value("klassenweise").run(timeout=TIMEOUT)
    assert not at.exception


def test_groesster_plan_laeuft():
    at = _fresh_app()
    at.slider(key="n_slider").set_value(16).run(timeout=TIMEOUT)
    at.slider(key="h_slider").set_value(12).run(timeout=TIMEOUT)
    assert not at.exception
