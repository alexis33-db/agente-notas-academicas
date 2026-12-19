"""Pruebas directas de las 9 herramientas de la versión 2 (sin usar la API).
Uso, desde la carpeta del proyecto:  python pruebas/pruebas_herramientas_v2.py"""
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd  # noqa: E402

import casos_prueba as cp  # noqa: E402
import herramientas as h  # noqa: E402
from base_datos import conectar  # noqa: E402

carpeta = Path(tempfile.mkdtemp(prefix="agente_v2_"))
h.CARPETA_GRAFICOS = h.CARPETA_EXPORTES = carpeta / "archivos"
con = conectar(carpeta / "prueba.db")
cp.cargar_datos_prueba(con)
fallas = []


def ok(condicion, mensaje):
    print(("OK   " if condicion else "FALLA"), mensaje)
    if not condicion:
        fallas.append(mensaje)


hoy = date.today()
r = h.graficar_notas(con, "materia", "BD II")
ok(r["ok"] and Path(r["archivo"]).exists() and r["nota_necesaria_en_pendientes"] == 8.2, "gráfico de una materia (necesita 8.20)")
r = h.graficar_notas(con, "resumen")
ok(r["ok"] and Path(r["archivo"]).exists(), "gráfico resumen")
ok(not h.graficar_notas(con, "materia", "Química")["ok"], "gráfico de una materia que no existe: error")
ok(not h.graficar_notas(con, "torta")["ok"], "tipo de gráfico inválido: error")
ok(h.promedio_general(con)["promedio_general"] == 7.48, "promedio general 7.48")
r = h.proximas_evaluaciones(con, 15)
ok([(e["componente"], e["faltan_dias"]) for e in r["evaluaciones"]] == [("Examen final", 5), ("Examen 1", 9)], "agenda de 15 días")
ok(not h.agendar_evaluacion(con, "IA", "Examen 2", f"{hoy.year + 1}-02-31")["ok"], "31 de febrero: rechazado")
ok(not h.agendar_evaluacion(con, "IA", "Examen 2", (hoy - timedelta(days=1)).isoformat())["ok"], "fecha pasada: rechazada")
ok(not h.agendar_evaluacion(con, "Ciencia de Datos", "Parcial 1", (hoy + timedelta(days=3)).isoformat())["ok"],
   "no agenda una evaluación que ya tiene nota")
ok(h.agendar_evaluacion(con, "IA", "Examen 2", (hoy + timedelta(days=20)).isoformat())["faltan_dias"] == 20, "agenda el Examen 2")
r = h.fijar_meta(con, "Ciencia de Datos", 9)
ok(r["ok"] and "9.58" in r["para_llegar_a_la_meta"], "meta 9: necesita 9.58")
ok(not h.fijar_meta(con, "IA", 12)["ok"], "meta de 12: rechazada")
r = h.eliminar_nota(con, "CD", "Parcial 1")
ok(not r["ok"] and r.get("requiere_confirmacion") and cp.nota_en(con, "Ciencia de Datos", "Parcial 1") == 8.5,
   "borrar sin confirmar: no borra y pide confirmación")
ok(h.eliminar_nota(con, "CD", "Parcial 1", confirmado=True)["ok"] and cp.nota_en(con, "Ciencia de Datos", "Parcial 1") is None,
   "borrar con confirmación")
ok(h.eliminar_materia(con, "IA").get("requiere_confirmacion"), "borrar materia sin confirmar: pide confirmación")
ok(h.eliminar_materia(con, "IA", confirmado="true")["ok"] and not cp.existe_materia(con, "Inteligencia Artificial"),
   "borrar materia con confirmación")
r = h.ver_historial(con, limite=5)
ok(r["cambios"][0]["accion"] == "borrar materia", "el historial guarda el último cambio primero")
ok(h.ver_historial(con, "Inteligencia Artificial")["total"] >= 4, "historial de una materia ya borrada")
r = h.exportar_notas(con, "excel")
hojas = pd.read_excel(r["archivo"], sheet_name=None)
ok(set(hojas) == {"Notas", "Resumen", "Historial"}, "Excel con las hojas Notas, Resumen e Historial")
ok(h.exportar_notas(con, "csv")["ok"], "exportar a CSV")
ok(not h.exportar_notas(con, "pdf")["ok"], "formato PDF: rechazado")
ok(not h.ejecutar(con, "proximas_evaluaciones", '{"dias": "muchos"}')["ok"], "argumento inválido: error claro, sin caerse")
print("\nFALLAS:", fallas or "ninguna")
