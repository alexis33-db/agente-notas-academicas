"""Construye y ejecuta Evaluacion_Agente.ipynb en la carpeta del proyecto.
Uso (desde la carpeta del proyecto): python -X utf8 docs/construir_notebook.py . docs/analisis.md
Sin analisis.md deja el análisis pendiente (primera pasada); con él, lo inserta (segunda pasada)."""
import sys
from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

proyecto = Path(sys.argv[1]).resolve()
analisis = Path(sys.argv[2]).read_text(encoding="utf-8") if len(sys.argv) > 2 else "_(pendiente: se escribe con los resultados)_"
celdas = []
md = lambda s: celdas.append(nbf.v4.new_markdown_cell(s.strip("\n")))
code = lambda s: celdas.append(nbf.v4.new_code_cell(s.strip("\n")))

md("""
# Agente de IA para el seguimiento de notas académicas

**Asignatura:** Análisis, Procesamiento y Aplicación de IA

**Integrantes:** Francis Alexis Barriga Rojas y Jeremy Jácome

**Escenario:** 2. Seguimiento de notas académicas

En este notebook están la arquitectura del agente, las dos versiones del prompt de sistema, los casos de prueba, los resultados de cada versión y la tabla comparativa de métricas.
""")
code("""
import os
import sys
import pandas as pd
from IPython.display import Image, display

sys.path.insert(0, os.getcwd())
pd.set_option("display.max_colwidth", 120)
from casos_prueba import CASOS
from evaluar import evaluar, metricas, leer_resultados
from herramientas import ESQUEMAS
from prompts import PROMPT_BASE, PROMPT_MEJORADO
from cliente_llm import ClienteLLM

cliente = ClienteLLM(temperatura=0.0)
print("Modelo:", cliente.modelo, "· temperatura:", cliente.temperatura)
""")
md("""
## 1. Arquitectura

El agente sigue el ciclo razonar, actuar y observar. El modelo recibe la conversación y la lista de herramientas, y decide si responde o llama a una herramienta. El programa ejecuta esa herramienta y le devuelve el resultado como un mensaje `tool`. El ciclo se repite hasta que el modelo responde o se llega a 8 iteraciones. Los dos prompts reciben al final la fecha de hoy, para entender fechas como «el viernes».
""")
code('display(Image("docs/arquitectura.png", width=900))')
md("Estas son las herramientas tal como las recibe el modelo, con su nombre y su descripción:")
code("""
pd.DataFrame([{"herramienta": e["function"]["name"], "descripción": e["function"]["description"],
               "parámetros": ", ".join(e["function"]["parameters"]["properties"]) or "-"} for e in ESQUEMAS])
""")
md("""
## 2. Prompts de sistema

Las dos versiones se prueban con el mismo modelo, la misma temperatura (0) y los mismos casos.
""")
code('print("PROMPT BASE\\n" + PROMPT_BASE)')
code('print(PROMPT_MEJORADO)')
md("""
Técnicas que aplicamos en la versión mejorada:

| Técnica | Dónde está en el prompt | Para qué |
|---|---|---|
| Rol y alcance | Secciones *Rol* y *Alcance* | Que sepa la escala de notas y la nota mínima, y que rechace lo que no es de notas |
| Instrucciones explícitas y delimitadas | Títulos con `#` para cada parte | Que cada regla esté separada y sea fácil de seguir |
| Paso a paso | *Cómo trabajar, paso a paso* | Que en peticiones compuestas primero registre y después calcule |
| Reglas ante datos faltantes | *Datos faltantes o ambiguos* | Que pregunte en vez de suponer la materia, el componente o la fecha |
| Restricción para acciones irreversibles | *Acciones que no se deshacen* | Que pida confirmación antes de borrar una nota o una materia |
| Ejemplos few-shot | *Ejemplos* | Mostrar una petición compuesta, una que debe preguntar y un borrado que pide confirmación |
| Formato de salida | *Formato de la respuesta* | Respuestas cortas, notas con 2 decimales y no decir que guardó algo si la herramienta no respondió `ok` |
""")
md("""
## 3. Casos de prueba

Son 34 casos: 15 simples (uno es una suposición que no debe guardar nada), 8 compuestos (dos con dos mensajes: memoria y confirmación antes de borrar), 5 ambiguos y 6 fuera de alcance o inválidos. Los casos S8 a S15, C6 a C8, A4, A5, O5 y O6 prueban las herramientas de la versión 2: gráficos, promedio general, agenda, historial, exportación, metas y borrado. Cada caso arranca con la misma base de prueba:

- Inteligencia Artificial: Examen 1 (50 %) y Examen 2 (50 %), sin notas.
- Base de Datos II: Parcial 1 (30 %) = 6.0, Parcial 2 (30 %) = 6.4, Examen final (40 %) pendiente.
- Ciencia de Datos: Parcial 1 (35 %) = 8.5, Parcial 2 (35 %) = 9.0, Proyecto (30 %) pendiente.
- Fechas, contadas desde el día de la prueba: Examen final de Base de Datos II en 5 días; Examen 1 de IA en 9 días y Examen 2 en 40 días.
""")
code("""
pd.DataFrame([{"id": c["id"], "tipo": c["tipo"], "entrada": " / ".join(c["turnos"]),
               "herramientas esperadas": " → ".join(c["esperadas"]) or "ninguna (preguntar o rechazar)",
               "resultado esperado": c["esperado"]} for c in CASOS])
""")
md("""
## 4. Ejecución de las pruebas

`evaluar()` corre cada caso con una base nueva, guarda el resultado en `resultados/<version>.jsonl` y la traza en `resultados/traza_<version>.log`. Si un caso ya estaba guardado, no lo vuelve a correr.

Cómo se decide cada métrica:
- **Éxito:** se revisa la base de datos al final del caso y los valores de la respuesta (por ejemplo, que diga 8.20 cuando la herramienta calculó 8.2).
- **Precisión de herramientas:** una llamada es correcta si es una de las esperadas o una consulta permitida para ese caso.
- **Alucinación:** el agente dice que guardó, cambió, borró, agendó o exportó algo sin que una herramienta lo haya hecho, o guarda datos en un caso ambiguo, inválido o de suposición.
- Los gráficos y archivos de las pruebas se guardan en `resultados/archivos`, aparte de los del usuario.
""")
code("""
base = evaluar("base", cliente)
mejorado = evaluar("mejorado", cliente)
print(len(base), "casos con el prompt base ·", len(mejorado), "casos con el prompt mejorado")
""")
code("""
columnas = ["id", "tipo", "herramientas_usadas", "resultado_obtenido", "veredicto", "alucinacion"]
pd.DataFrame(base)[columnas]
""")
code("pd.DataFrame(mejorado)[columnas]")
md("Detalle de cada caso con el prompt mejorado: entrada, herramientas esperadas, resultado esperado, resultado obtenido y veredicto.")
code("""
pd.DataFrame(mejorado)[["id", "entrada", "herramientas_esperadas", "resultado_esperado", "resultado_obtenido", "veredicto"]]
""")
md("Uno de los gráficos que creó el agente durante las pruebas (caso C6, prompt mejorado: registra 8 en el examen final y grafica la materia):")
code('''
from pathlib import Path
c6 = next(r for r in mejorado if r["id"] == "C6")
grafico = next((p["resultado"]["archivo"] for p in c6["pasos"] if p["herramienta"] == "graficar_notas" and p["resultado"].get("ok")), None)
display(Image(grafico, width=700)) if grafico and Path(grafico).exists() else print("Ese caso no generó gráfico.")
''')
md("## 5. Tabla comparativa de métricas")
code("""
tabla = pd.DataFrame({"Prompt base": metricas(base), "Prompt mejorado": metricas(mejorado)})
tabla.loc["Tasa de éxito de la tarea"] *= 100
tabla.loc["Precisión en selección de herramientas"] *= 100
tabla = tabla.rename(index={"Tasa de éxito de la tarea": "Tasa de éxito de la tarea (%)",
                            "Precisión en selección de herramientas": "Precisión en selección de herramientas (%)"})
tabla.round(2)
""")
code("""
por_tipo = pd.DataFrame({
    "Prompt base": pd.DataFrame(base).groupby("tipo")["veredicto"].apply(lambda v: f"{(v == 'Correcto').sum()} de {len(v)}"),
    "Prompt mejorado": pd.DataFrame(mejorado).groupby("tipo")["veredicto"].apply(lambda v: f"{(v == 'Correcto').sum()} de {len(v)}")})
por_tipo
""")
md("## 6. Análisis de resultados\n\n" + analisis)

nb = nbf.v4.new_notebook(cells=celdas, metadata={"kernelspec": {"display_name": "Python 3 (ipykernel)", "language": "python", "name": "python3"}})
NotebookClient(nb, timeout=1800, kernel_name="python3", resources={"metadata": {"path": str(proyecto)}}).execute()
errores = [o for c in nb.cells if c.cell_type == "code" for o in c.outputs if o.output_type == "error"]
nbf.write(nb, proyecto / "Evaluacion_Agente.ipynb")
print("Evaluacion_Agente.ipynb:", len(nb.cells), "celdas,", len(errores), "errores")
for e in errores:
    print("  ", e.ename, e.evalue[:300])
