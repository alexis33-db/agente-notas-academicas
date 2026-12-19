"""Dibuja docs/arquitectura.png: el ciclo del agente y sus 19 herramientas."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

AZUL, VERDE, GRIS, TINTA = "#2350C8", "#1F7A4C", "#EEF1F6", "#1B2230"
fig, ax = plt.subplots(figsize=(14.4, 7.4), dpi=150)
ax.set_xlim(0, 14.4); ax.set_ylim(0, 7.4); ax.axis("off")


def caja(x, y, w, h, titulo, texto="", color=AZUL, fondo="white"):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fondo, edgecolor=color, linewidth=2))
    ax.text(x + w / 2, y + h - 0.3, titulo, ha="center", va="top", fontsize=12, fontweight="bold", color=TINTA)
    if texto:
        ax.text(x + w / 2, y + h - 0.72, texto, ha="center", va="top", fontsize=9.5, color=TINTA, linespacing=1.45)


def flecha(x1, y1, x2, y2, texto="", color=TINTA, curva=0.0, dy=0.15):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=16, linewidth=1.6,
                                 color=color, connectionstyle=f"arc3,rad={curva}"))
    if texto:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, texto, ha="center", fontsize=9, color=color)


caja(0.3, 5.5, 2.4, 1.4, "Usuario", "escribe en lenguaje\nnatural")
caja(0.3, 3.0, 2.4, 1.8, "Interfaz", "Streamlit (app.py): chat,\ngráficos, descargas y panel\no consola (consola.py)")
caja(0.3, 0.3, 2.4, 1.7, "Traza", "consola y logs/traza.log\nherramienta, argumentos\ny resultado", VERDE)
caja(3.5, 2.1, 5.0, 4.8, "Agente (agente.py)", "", AZUL, GRIS)
pasos = [("1. Razonar", "el LLM lee la conversación\ny decide qué hacer"),
         ("2. Actuar", "se ejecuta la herramienta\nque eligió el LLM"),
         ("3. Observar", "el resultado vuelve al LLM\ncomo mensaje 'tool'")]
for k, (t, d) in enumerate(pasos):
    y = 5.95 - k * 1.05
    ax.add_patch(Rectangle((3.8, y - 0.85), 4.1, 0.85, facecolor="white", edgecolor=AZUL, linewidth=1.2))
    ax.text(3.95, y - 0.14, t, fontsize=10.5, fontweight="bold", color=AZUL, va="top")
    ax.text(5.35, y - 0.14, d, fontsize=8.0, color=TINTA, va="top", linespacing=1.3)
ax.text(5.95, 2.25, "se repite hasta responder · máximo 8 iteraciones\nmemoria: historial de la conversación",
        ha="center", fontsize=9, color=TINTA, style="italic")
flecha(7.95, 3.45, 7.95, 5.55, "", AZUL, curva=0.4)

caja(9.3, 5.5, 4.8, 1.4, "Modelo (API)", "OpenAI gpt-4.1-mini (o Groq llama-3.3-70b)\ntool calling · temperatura 0")
caja(9.3, 0.3, 4.8, 4.75, "Herramientas (19)", "", VERDE)
columnas = [["registrar_nota *", "consultar_notas *", "calcular_promedio *", "nota_necesaria_para_aprobar +",
             "alertas_de_riesgo +", "reporte_por_parcial +", "configurar_materia", "corregir_nota", "simular_nota",
             "listar_materias"],
            ["graficar_notas", "exportar_notas", "ver_historial", "eliminar_nota", "eliminar_materia",
             "agendar_evaluacion", "proximas_evaluaciones", "fijar_meta", "promedio_general"]]
for c, lista in enumerate(columnas):
    for k, n in enumerate(lista):
        ax.text(9.45 + c * 2.62, 4.35 - k * 0.36, n, fontsize=7.9, family="monospace", color=TINTA)
ax.text(11.7, 0.5, "* mínima  ·  + sugerida  ·  gráficos PNG y exportación a Excel", ha="center", fontsize=7.6, color=VERDE)
caja(4.1, 0.3, 3.2, 1.5, "SQLite", "datos/notas.db: notas, fechas,\nmetas e historial de cambios", VERDE)

flecha(1.5, 5.5, 1.5, 4.8, "mensaje", dy=0.0)
flecha(2.7, 3.9, 3.5, 3.9)
flecha(8.5, 6.45, 9.3, 6.45, "consulta", AZUL)
flecha(9.3, 5.95, 8.5, 5.95, "respuesta", AZUL, dy=-0.38)
flecha(8.5, 3.6, 9.3, 3.6, "ejecuta", VERDE)
flecha(9.3, 1.05, 7.3, 1.05, "lee / guarda", VERDE)
flecha(3.5, 2.4, 2.7, 1.65, "cada paso", VERDE, dy=0.3)
fig.savefig(Path(__file__).parent / "arquitectura.png", bbox_inches="tight", facecolor="white")
print("arquitectura.png listo")
