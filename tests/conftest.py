"""Gemeinsame Fixtures: die Mini-Schule aus dem Handbeispiel, an der jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b).

Lehrkräfte A, B, C = 0, 1, 2; Klassen 7a, 7b, 7c = 0, 1, 2. Stunden je Paar: A: 7a 2, 7b 1, 7c 1; B: 7a 1, 7b 2, 7c 1; C: 7a 1, 7b 1, 7c 2.
Jede Lehrkraft und jede Klasse hat 4 Stunden (voll ausgelastet, Δ = 4), zusammen 12 Stunden. Die Stunden stehen Klasse für Klasse in der
Liste (erst 7a, dann 7b, dann 7c), so wie ein Plan von Hand entsteht.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

MINI_STUNDEN_JE_PAAR = {(0, 0): 2, (0, 1): 1, (0, 2): 1, (1, 0): 1, (1, 1): 2, (1, 2): 1, (2, 0): 1, (2, 1): 1, (2, 2): 2}
MINI = [(t, c) for c in range(3) for t in range(3) for _ in range(MINI_STUNDEN_JE_PAAR[t, c])]


@pytest.fixture
def mini():
    return list(MINI)
