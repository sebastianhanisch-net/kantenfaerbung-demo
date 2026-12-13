"""Gemeinsames der Messskripte unter tools/: Pfade, Prüfzähler, Mittel ± Standardfehler. Nicht Teil der App."""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DATEN = ROOT / "daten"


class Checks:
    def __init__(self):
        self.n = 0
        self.fail = 0
        self.msgs = []

    def __call__(self, cond, msg):
        self.n += 1
        if not cond:
            self.fail += 1
            if len(self.msgs) < 30:
                self.msgs.append(msg)

    def report(self):
        return "\n".join([f"FEHLER: {m}" for m in self.msgs] + [f"GESAMT: {self.n} Prüfungen, {self.fail} Fehler"])


def mean_se(a):
    a = [float(x) for x in a]
    if not a:
        return float("nan"), float("nan")
    m = sum(a) / len(a)
    if len(a) < 2:
        return m, float("nan")
    var = sum((x - m) ** 2 for x in a) / (len(a) - 1)
    return m, (var / len(a)) ** 0.5


def schreibe(name: str, daten: dict, text: str) -> None:
    """Rohdaten als JSON nach daten/<name>.json, Bericht als daten/<name>.txt."""
    DATEN.mkdir(exist_ok=True)
    (DATEN / f"{name}.json").write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (DATEN / f"{name}.txt").write_text(text + "\n", encoding="utf-8")
