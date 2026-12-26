"""DSATUR-Variante (nach Brélaz 1979) auf dem Kantengraphen: als Nächstes die Stunde, an deren Lehrkraft und Klasse schon die meisten verschiedenen
Fenster belegt sind (Sättigung); Gleichstand: größerer Grad im ganzen Kantengraphen (Stunden desselben Paares zählen doppelt), dann Zufall. Sie
bekommt das kleinste freie Fenster. Die übliche Regel bricht Gleichstände nach dem Grad nur unter den ungefärbten Knoten (Lewis, arXiv 2602.18246,
Definition 4); deshalb „Variante“.

Der Kantengraph (Stunden sind Knoten, zwei Stunden sind benachbart, wenn sie Lehrkraft oder Klasse teilen) ist nicht bipartit:
DSATUR ist dort nicht garantiert optimal.
"""

import numpy as np


def naechste_stunde(offen_idx, saettigung, grad, zufall) -> int:
    """Position (in `offen_idx`) der Stunde mit größter Sättigung, dann größtem Grad, dann größtem Zufallswert."""
    return int(np.lexsort((zufall[offen_idx], grad[offen_idx], saettigung))[-1])


def dsatur(stunden, n: int, rng) -> list[int]:
    """Fenster je Stunde; `rng` liefert einen Zufallswert je Stunde für Gleichstände (in Listenreihenfolge gezogen)."""
    m = len(stunden)
    if m == 0:
        return []
    et = np.array([s[0] for s in stunden])
    ec = np.array([s[1] for s in stunden])
    gl = np.bincount(et, minlength=n)
    gk = np.bincount(ec, minlength=n)
    grad = gl[et] + gk[ec] - 2
    K = 2 * int(max(gl.max(), gk.max())) + 2          # Greedy braucht höchstens 2Δ - 1 Fenster
    belegt_l = np.zeros((n, K), bool)
    belegt_k = np.zeros((n, K), bool)
    fenster = np.full(m, -1)
    zufall = np.array([rng.random() for _ in range(m)])
    offen = np.ones(m, bool)
    for _ in range(m):
        idx = np.flatnonzero(offen)
        besetzt = belegt_l[et[idx]] | belegt_k[ec[idx]]
        pos = naechste_stunde(idx, besetzt.sum(1), grad, zufall)
        e = idx[pos]
        k = int(np.flatnonzero(~besetzt[pos])[0])
        fenster[e] = k
        belegt_l[et[e], k] = True
        belegt_k[ec[e], k] = True
        offen[e] = False
    return fenster.tolist()
