"""Dibuja el cronograma (Gantt) del proyecto para cada etapa de la memoria.

    py -3.11 herramientas/cronograma.py          (genera cronograma_etapa1.png ... etapa5.png)

El estado de cada actividad (completada, en curso, pendiente) depende de la fecha de
corte de la etapa (ver herramientas/plan.py).
"""

import os
import sys
from datetime import timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan import ACTIVIDADES, ENTREGA, ETAPAS, INICIO  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLOR = {"Completado": "#548235", "En curso": "#2F5597", "Pendiente": "#BFBFBF"}
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


def estado(ini, fin, corte):
    if fin <= corte:
        return "Completado"
    if ini <= corte:
        return "En curso"
    return "Pendiente"


def dibujar(etapa):
    nombre, corte, _ = ETAPAS[etapa]
    fig, ax = plt.subplots(figsize=(11.5, 5.6), dpi=200)
    n = len(ACTIVIDADES)
    for i, (act, ini, fin, _) in enumerate(ACTIVIDADES):
        y = n - 1 - i
        ax.barh(y, (fin - ini).days + 1, left=mdates.date2num(ini), height=0.6,
                color=COLOR[estado(ini, fin, corte)], edgecolor="white")
    ax.set_yticks(range(n))
    ax.set_yticklabels([a[0] for a in reversed(ACTIVIDADES)], fontsize=8.3)
    dias = [INICIO + timedelta(days=k) for k in range((ENTREGA - INICIO).days + 1)]
    ax.set_xticks([mdates.date2num(d) + 0.5 for d in dias])
    ax.set_xticklabels([f"{DIAS[d.weekday()]}\n{d.day}" + ("\ndic" if d.month == 12 and d.day == 1 else "")
                        for d in dias], fontsize=7.5)
    ax.set_xlim(mdates.date2num(INICIO), mdates.date2num(ENTREGA) + 1)
    for d in dias:
        if d.weekday() >= 5:
            ax.axvspan(mdates.date2num(d), mdates.date2num(d) + 1, color="#F2F2F2", zorder=0)
    for k, (nom, f, _) in ETAPAS.items():
        x = mdates.date2num(f) + 1
        ax.axvline(x, color="#BF9000", lw=0.8, ls=":", zorder=1)
        ax.text(x - 0.05, n - 0.35, nom.replace("Documento final", "Final"), rotation=90, fontsize=7,
                color="#7F6000", ha="right", va="top")
    xc = mdates.date2num(corte) + 1
    ax.axvline(xc, color="#C00000", lw=1.5, ls="--")
    ax.text(xc + 0.1, -1.0, f"Corte de esta versión: {corte.day}-{'dic' if corte.month == 12 else 'nov'}", color="#C00000", fontsize=8)
    ax.set_ylim(-1.3, n)
    ax.grid(axis="x", color="#E7E7E7")
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(handles=[Patch(color=c, label=e) for e, c in COLOR.items()], loc="upper center",
              bbox_to_anchor=(0.5, -0.1), ncol=3, fontsize=8, frameon=False)
    ax.set_title(f"Cronograma del proyecto DOCQL (12 de noviembre al 1 de diciembre de 2026) — {nombre}", fontsize=11,
                 color="#1F3864", weight="bold")
    plt.tight_layout()
    salida = os.path.join(RAIZ, "docs", "diagramas", f"cronograma_etapa{etapa}.png")
    plt.savefig(salida, facecolor="white")
    plt.close(fig)
    print("cronograma:", salida)


if __name__ == "__main__":
    for e in (sys.argv[1:] or ETAPAS):
        dibujar(int(e))
