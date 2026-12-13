"""Gemessene Befunde aus den Dateien unter daten/ (erzeugt von tools/kfb_mess_*.py und tools/kfb_make_tables.py).

App und README zeigen nur Zahlen, die hier aus den Rohdaten gerechnet werden; tests/test_claims.py vergleicht README-Sätze damit.
"""

import json
from functools import lru_cache
from pathlib import Path

import kfb_constants as C

DATEN = Path(__file__).resolve().parent / "daten"


@lru_cache(maxsize=None)
def lade(name: str) -> dict:
    return json.loads((DATEN / f"{name}.json").read_text(encoding="utf-8"))


def _mittel(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


# ------------------------------------------------------------------------------------------------ Experiment 2 (eingefroren)


def auslastung_kurve(n: int, H: int) -> list[dict]:
    """Je Auslastung a (0,50 bis 1,00) die eingefrorenen Treffer von Greedy und DSATUR bei n, H."""
    z = lade("kfb_eingefroren")["zellen"]
    return [{"a": art / 100, "art": art, "greedy": z[f"{art}|{n}|{H}"][0], "dsatur": z[f"{art}|{n}|{H}"][1]}
            for art in C.PLAN_ARTEN if art != C.FACH]


def auslastung_zelle(art: int, n: int, H: int) -> tuple[int, int]:
    z = lade("kfb_eingefroren")["zellen"][f"{art}|{n}|{H}"]
    return z[0], z[1]


# ------------------------------------------------------------------------------------------------ B1 (Kern)


def kern_familie(fam: str, raster: str = "A") -> dict:
    """Zählungen einer Familie über ihre 180 Instanzen (n = 8, 16, 32; H = 6, 12, 24; je 20)."""
    rows = [r for r in lade("kfb_messung_kern")["zeilen"] if r["raster"] == raster and r["fam"] == fam]
    diff = [r["gz"] - r["ds"] for r in rows]
    return {
        "instanzen": len(rows),
        "greedy_delta": sum(r["gz"] == r["D"] for r in rows),
        "dsatur_delta": sum(r["ds"] == r["D"] for r in rows),
        "greedy_max_aufschlag": max(r["gz"] - r["D"] for r in rows),
        "dsatur_besser": sum(d > 0 for d in diff), "gleich": sum(d == 0 for d in diff), "dsatur_schlechter": sum(d < 0 for d in diff),
        "mit_reparatur": sum(r["repz"] > 0 for r in rows),
        "koenig_ok": len(rows),
    }


def kern_zellen(fam: str, raster: str = "A") -> list[dict]:
    """Je Zelle (n, H): mittlerer Aufschlag Greedy zufällig und klassenweise, Reparaturen je 100 Stunden, umgefärbte je Reparatur."""
    rows = [r for r in lade("kfb_messung_kern")["zeilen"] if r["raster"] == raster and r["fam"] == fam]
    out = []
    for n in (8, 16, 32):
        for H in (6, 12, 24):
            c = [r for r in rows if r["n"] == n and r["H"] == H]
            rep = sum(r["repz"] for r in c)
            out.append({"n": n, "H": H,
                        "aufschlag_zufall": _mittel(r["gz"] - r["D"] for r in c),
                        "aufschlag_klassenweise": _mittel(r["gk"] - r["D"] for r in c),
                        "rep_je_100": _mittel(100 * r["repz"] / r["m"] for r in c),
                        "umgefaerbt_je_rep": sum(r["recz"] for r in c) / rep if rep else 0.0})
    return out


# ------------------------------------------------------------------------------------------------ B3 (Ausfall)


def ausfall() -> dict:
    rows = lade("kfb_messung_ausfall")["zeilen"]
    ok = [r for r in rows if r["fall"] == "ok"]
    zellen = {}
    for r in ok:
        zellen.setdefault((r["fam"], r["n"], r["H"], r["s"]), []).append(r)
    zm_min = [_mittel(x["mini"] for x in c) for c in zellen.values()]
    zm_k = [_mittel(x["k_beste"] for x in c) for c in zellen.values()]
    anteil_h = [_mittel(x["neu_h"] for x in c) / _mittel(x["m"] for x in c) for c in zellen.values()]
    anteil_cp = [_mittel(x["neu_cp"] for x in c) / _mittel(x["m"] for x in c) for c in zellen.values()]
    voll_s0 = [r for r in rows if r["fam"] == "voll" and r["s"] == 0]
    return {
        "instanzen": len(rows), "reparierbar": len(ok),
        "zaehlung_unloesbar": sum(r["fall"] == "zaehlung" for r in rows), "voll_s0": len(voll_s0),
        "voll_s0_unloesbar": sum(r["fall"] == "zaehlung" for r in voll_s0),
        "min_zellmittel": (min(zm_min), max(zm_min)), "min_max": max(r["mini"] for r in ok),
        "kempe_zellmittel": (min(zm_k), max(zm_k)), "kempe_max": max(r["k_beste"] for r in ok),
        "kempe_gleich_min": sum(r["k_beste"] == r["mini"] for r in ok),
        "kempe_abstand_max": max(r["k_beste"] - r["mini"] for r in ok),
        "neuplan_anteil_highs": (min(anteil_h), max(anteil_h)), "neuplan_anteil_cpsat": (min(anteil_cp), max(anteil_cp)),
        "neuplan_mehr_als_kempe": sum(min(r["neu_h"], r["neu_cp"]) > r["k_beste"] for r in ok),
        "cpsat_optimal": sum(r["cp"] == "optimal" for r in ok),
    }


# ------------------------------------------------------------------------------------------------ B4 (Sperren)


def sperren() -> dict:
    d = lade("kfb_messung_sperren")
    rows = d["zeilen"]
    unl = [r for r in rows if r["wahr"] == "unlösbar"]
    oa = [r for r in rows if r["a"] == "offen"]
    return {
        "instanzen": len(rows), "unloesbar": len(unl),
        "lehrkraft": sum(r["grund"] == "lehrkraft" for r in unl), "klasse": sum(r["grund"] == "klasse" for r in unl),
        "ohne_zaehlung": sum(r["grund"] == "keiner" for r in unl),
        "tage_unloesbar": sum(r["modell"] == "tage" for r in unl),
        "tage_lehrkraft": sum(r["modell"] == "tage" and r["grund"] == "lehrkraft" for r in unl),
        "voll_s0_unloesbar": sum(r["fam"] == "voll" and r["s"] == 0 for r in unl),
        "q0_loesbar": sum(r["q"] == 0.0 and r["wahr"] == "lösbar" for r in rows), "q0": sum(r["q"] == 0.0 for r in rows),
        "ungeklaert": sum(r["wahr"] == "offen" for r in rows),
        "offen_ohne_zeile": len(oa), "offen_mit_zeile": sum(r["b"] == "offen" for r in rows),
        "erst_mit_zeile_bewiesen": sum(r["b"] != "offen" for r in oa),
        "nur_mit_zeile_offen": sum(r["b"] == "offen" and r["a"] != "offen" for r in rows),
        "offen_alle_lehrkraft": all(r["grund"] == "lehrkraft" for r in rows if "offen" in (r["a"], r["b"])),
        "det_limit": d["det_limit"],
    }


# ------------------------------------------------------------------------------------------------ B5, B6


def doppel() -> dict:
    rows = lade("kfb_messung_doppel")["zeilen"]
    out = {}
    for tag in (True, False):
        c = [r for r in rows if r["tag"] == tag]
        unl = [r for r in c if r["wahr"] == "unlösbar"]
        out["mit" if tag else "ohne"] = {
            "instanzen": len(c), "loesbar": sum(r["wahr"] == "lösbar" for r in c), "unloesbar": len(unl),
            "zaehlung": sum(not r["loc"] for r in unl), "ohne_zaehlung": sum(r["loc"] for r in unl),
            "offen": sum(r["wahr"] == "offen" for r in c),
            "unloesbar_zellen": sorted({(r["n"], r["k"], r["r"], r["s"]) for r in unl}),
        }
    out["anteil"] = (min(r["anteil"] for r in rows), max(r["anteil"] for r in rows))
    return out


def lueckenlos() -> dict:
    rows = lade("kfb_messung_lueckenlos")["zeilen"]
    out = {}
    for a in (0.7, 0.85, 1.0):
        c = [r for r in rows if r["a"] == a]
        out[a] = {"instanzen": len(c), "bei_delta": sum(r["res"].get("0") == "ja" for r in c),
                  "erst_plus1": sum(r["res"].get("1") == "ja" for r in c)}
    teil = [r for r in rows if r["a"] < 1.0]
    bew = [r for r in teil if r["stk"] == "opt"]
    out["nur_klassen_unloesbar"] = sum(r["stk"] == "nein" for r in teil)
    out["nur_klassen_instanzen"] = len(teil)
    out["springstunden_faelle"] = sum(r["spr"] > 0 for r in bew)
    out["bewiesen"] = len(bew)
    return out
