"""Plotly-Figuren (alle Achsen fest, fixedrange): Plan als Raster Lehrkraft × Fenster, Kurven der eingefrorenen Auslastungsreihe."""

import plotly.graph_objects as go

import kfb_constants as C
from kfb_evaluation import BUCHSTABEN, klassen_name

# Zellwerte im Raster: 0 frei, 1 belegt, 2 hervorgehoben (Wechselpfad, verschobene Stunde), 3 belegt jenseits von Δ, 4 gesperrt
_FARBSKALA = [
    [0.0, "rgba(0,0,0,0)"], [0.199, "rgba(0,0,0,0)"],
    [0.2, "#cfe3e0"], [0.399, "#cfe3e0"],
    [0.4, C.FARBE_PFAD], [0.599, C.FARBE_PFAD],
    [0.6, "#e8a3a1"], [0.799, "#e8a3a1"],
    [0.8, "#9a9a9a"], [1.0, "#9a9a9a"],
]


def build_raster(stunden, fenster, n: int, spalten: int, delta: int, hervor=(), gesperrt=(), titel: str = "") -> go.Figure:
    """Raster: Zeile = Lehrkraft, Spalte = Zeitfenster, Text = Klasse. Fenster ab Δ rot, `hervor` orange, `gesperrt` grau."""
    z = [[0] * spalten for _ in range(n)]
    text = [[""] * spalten for _ in range(n)]
    hervor = set(hervor)
    for (t, p) in gesperrt:
        if p < spalten:
            z[t][p] = 4
            text[t][p] = "✕"
    for i, ((t, c), k) in enumerate(zip(stunden, fenster)):
        if k < 0 or k >= spalten:
            continue
        z[t][k] = 2 if i in hervor else (3 if k >= delta else 1)
        text[t][k] = klassen_name(c, n)
    fig = go.Figure(go.Heatmap(
        z=z, text=text, texttemplate="%{text}", textfont={"size": 11 if spalten <= 16 else 9},
        x=[str(p + 1) for p in range(spalten)], y=[f"Lehrkraft {BUCHSTABEN[t]}" for t in range(n)],
        colorscale=_FARBSKALA, zmin=0, zmax=4, showscale=False, xgap=2, ygap=2,
        hovertemplate="%{y}, Fenster %{x}: %{text}<extra></extra>",
    ))
    fig.update_layout(
        title=titel, height=max(220, 34 * n + 90), margin={"l": 10, "r": 10, "t": 40 if titel else 10, "b": 40},
        xaxis={"title": "Zeitfenster", "fixedrange": True, "side": "bottom"},
        yaxis={"fixedrange": True, "autorange": "reversed"},
    )
    if 0 < delta < spalten:
        fig.add_vline(x=delta - 0.5, line={"color": C.FARBE_GREEDY, "dash": "dash"})
        fig.add_annotation(x=delta - 0.5, y=1.02, yref="paper", text=f"Δ = {delta}", showarrow=False, font={"color": C.FARBE_GREEDY})
    return fig


def build_auslastung(zeilen, aktuell_a: float | None, je_zelle: int) -> go.Figure:
    """Greedy = Δ und DSATUR = Δ (k von je_zelle) über die Auslastung a; gestrichelt die Schwelle „meistens“."""
    xs = [r["a"] for r in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=[r["greedy"] for r in zeilen], mode="lines+markers", name="Greedy (zufällige Reihenfolge)",
                             line={"color": C.FARBE_GREEDY}))
    fig.add_trace(go.Scatter(x=xs, y=[r["dsatur"] for r in zeilen], mode="lines+markers", name="DSATUR", line={"color": C.FARBE_DSATUR}))
    fig.add_hline(y=C.SCHWELLE_MEISTENS - 0.5, line={"color": "gray", "dash": "dot"})
    fig.add_annotation(x=0.5, y=C.SCHWELLE_MEISTENS - 0.5, text="meistens (ab 10 von 20)", showarrow=False, yshift=10, xanchor="left",
                       font={"color": "gray"})
    if aktuell_a is not None:
        fig.add_vline(x=aktuell_a, line={"color": "gray"})
    fig.update_layout(
        height=340, margin={"l": 10, "r": 10, "t": 10, "b": 40}, legend={"orientation": "h", "y": -0.25},
        xaxis={"title": "Auslastung a", "range": [0.48, 1.02], "fixedrange": True, "dtick": 0.1},
        yaxis={"title": f"Pläne mit genau Δ Fenstern (von {je_zelle})", "range": [-0.5, je_zelle + 0.5], "fixedrange": True},
    )
    return fig
