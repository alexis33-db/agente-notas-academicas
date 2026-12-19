"""Gráficos de notas para el agente y el panel (matplotlib, sin ventanas).
Un solo color para las barras, el valor al final de cada barra y líneas punteadas para la nota mínima y la meta."""
import re
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AZUL, TINTA, TENUE, REJILLA, EJE = "#2350C8", "#17233B", "#5B6476", "#E8EAEF", "#C2C7D0"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10.5,
                     "axes.edgecolor": EJE, "xtick.color": TENUE, "ytick.color": TINTA})


def _lienzo(filas, titulo, subtitulo):
    alto = 1.6 + 0.62 * max(filas, 1)
    fig, ax = plt.subplots(figsize=(8.4, alto), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(0, 10.9)
    ax.set_xticks(range(0, 11, 2))
    ax.set_ylim(-0.6, filas - 0.4)
    ax.xaxis.grid(True, color=REJILLA, linewidth=1)
    ax.set_axisbelow(True)
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color(EJE)
    ax.tick_params(axis="y", length=0, labelsize=10.5)
    ax.tick_params(axis="x", length=0, labelsize=9.5)
    fig.text(0.012, 1 - 0.18 / alto, titulo, ha="left", va="top", fontsize=13, fontweight="bold", color=TINTA)
    fig.text(0.012, 1 - 0.50 / alto, subtitulo, ha="left", va="top", fontsize=10, color=TENUE)
    return fig, ax, alto


def _cerrar(fig, alto):
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.85 / alto))
    return fig


def _referencias(ax, lineas, filas):
    """Líneas punteadas verticales (mínima, meta) con su nombre y número arriba del gráfico."""
    lineas = sorted(lineas, key=lambda l: l[1])
    for k, (nombre, x) in enumerate(lineas):
        ax.axvline(x, color=TENUE, linewidth=1.5, linestyle=(0, (6, 4)), zorder=3)
        cerca = len(lineas) > 1 and abs(lineas[1][1] - lineas[0][1]) < 1.6
        ha = ("right" if k == 0 else "left") if cerca else "center"
        dx = {"right": -0.08, "left": 0.08, "center": 0}[ha]
        ax.text(x + dx, filas - 0.38, f"{nombre} {x:g}", ha=ha, va="bottom", fontsize=9.5, color=TENUE, clip_on=False)


def grafico_materia(nombre, minima, meta, componentes, promedio, peso_evaluado, necesaria):
    """Nota de cada componente de una materia; los pendientes dicen cuánto necesita."""
    n = len(componentes)
    sub = (f"Promedio actual {promedio:.2f} con el {peso_evaluado:g} % evaluado" if promedio is not None
           else "Todavía no tiene notas")
    fig, ax, alto = _lienzo(n, f"{nombre}: nota por componente", sub)
    ys = list(range(n - 1, -1, -1))
    for y, c in zip(ys, componentes):
        if c["nota"] is None:
            texto = "pendiente" + (f"  ·  necesitas {necesaria:.2f}" if necesaria is not None else "")
            ax.text(0.12, y, texto, va="center", ha="left", fontsize=10, color=TENUE, style="italic")
        else:
            ax.barh(y, c["nota"], height=0.36, color=AZUL, zorder=2)
            ax.text(c["nota"] + 0.12, y, f"{c['nota']:.2f}", va="center", ha="left", fontsize=10.5,
                    color=TINTA, fontweight="bold")
    ax.set_yticks(ys, [f"{c['componente']}  ·  {c['peso']:g} %" for c in componentes])
    _referencias(ax, [("Mínima", minima)] + ([("Meta", meta)] if meta is not None else []), n)
    return _cerrar(fig, alto)


def grafico_resumen(filas):
    """Promedio actual de cada materia. filas: [{'materia', 'promedio', 'minima', 'evaluado'}]."""
    n = len(filas)
    fig, ax, alto = _lienzo(n, "Promedio actual por materia", "La línea punteada es la nota mínima para aprobar")
    ys = list(range(n - 1, -1, -1))
    minimas = {f["minima"] for f in filas}
    for y, f in zip(ys, filas):
        if f["promedio"] is None:
            ax.text(0.12, y, "sin notas", va="center", ha="left", fontsize=10, color=TENUE, style="italic")
        else:
            ax.barh(y, f["promedio"], height=0.36, color=AZUL, zorder=2)
            ax.text(f["promedio"] + 0.12, y, f"{f['promedio']:.2f}", va="center", ha="left", fontsize=10.5,
                    color=TINTA, fontweight="bold")
        if len(minimas) > 1:      # cada materia con su propia mínima
            ax.plot([f["minima"]] * 2, [y - 0.3, y + 0.3], color=TENUE, linewidth=1.5, linestyle=(0, (3, 2)), zorder=3)
    ax.set_yticks(ys, [f"{f['materia']}  ·  {f['evaluado']:g} % evaluado" for f in filas])
    if len(minimas) == 1:
        _referencias(ax, [("Mínima", minimas.pop())], n)
    return _cerrar(fig, alto)


def guardar(fig, carpeta, nombre):
    """Guarda el gráfico como PNG y devuelve la ruta."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    limpio = re.sub(r"[^a-z0-9]+", "-", nombre.lower()).strip("-")
    ruta = carpeta / f"{limpio}_{datetime.now():%Y%m%d_%H%M%S_%f}.png"
    fig.savefig(ruta, dpi=150, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return ruta
