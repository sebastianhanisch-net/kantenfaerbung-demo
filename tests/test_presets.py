"""Presets: Vollständigkeit, gültige Werte, und jedes Preset zeigt, was sein Name und seine Hilfe sagen (an seinem Plan nachgerechnet)."""

import kfb_constants as C
import kfb_evaluation as EV
import kfb_presets as P


def _a(name):
    return EV.analyse(EV.Settings(**{k: v for k, v in C.PRESETS[name].items()}))


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_valid():
    for preset in C.PRESETS.values():
        assert C.N_MIN <= preset["n"] <= C.N_MAX and C.H_MIN <= preset["H"] <= C.H_MAX and 0 <= preset["seed"] <= C.SEED_MAX
        assert preset["art"] in C.PLAN_ARTEN and preset["reihenfolge"] in C.REIHENFOLGEN


def test_default_preset_equals_the_default_settings():
    assert EV.Settings(**C.PRESETS["Voll ausgelastet (Voreinstellung)"]) == EV.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_voll_ausgelastet_alle_auf_delta_greedy_darueber():
    a = _a("Voll ausgelastet (Voreinstellung)")
    assert a.delta == 8 and a.knoten_delta == 16 and a.greedy_fenster > a.delta
    assert EV.verdict_delta(a.delta, a.greedy_fenster, a.dsatur_fenster, len(a.reparaturen), a.knoten_delta, "zufällig")[0] == "warning"


def test_klasse_fuer_klasse_hat_den_groessten_aufschlag_der_presets():
    auf = {name: _a(name).greedy_fenster - _a(name).delta for name in C.PRESETS}
    k = auf.pop("Klasse für Klasse, wie von Hand")
    assert k > max(auf.values())
    a = _a("Klasse für Klasse, wie von Hand")
    assert (a.settings.n, a.settings.H, a.delta) == (16, 12, 12)


def test_halb_ausgelastet_und_fach_greedy_trifft_delta():
    for name in ("Halb ausgelastet (a = 0,5)", "Eine Lehrkraft mit vielen Stunden (fach)"):
        a = _a(name)
        assert a.greedy_fenster == a.delta, name
        assert EV.verdict_delta(a.delta, a.greedy_fenster, a.dsatur_fenster, len(a.reparaturen), a.knoten_delta, "zufällig")[0] == "success"
    a = _a("Eine Lehrkraft mit vielen Stunden (fach)")
    gl, gk = __import__("kfb_instanzen").grade(list(a.stunden), a.settings.n)
    assert max(gl) == a.delta and max(gk) < a.delta          # Δ kommt von einer Lehrkraft, alle Klassen liegen darunter
