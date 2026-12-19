"""Pruebas del agente sin gastar la API: herramientas con valores conocidos y el ciclo con un modelo simulado.
Uso: python -I -X utf8 pruebas_sin_api.py <carpeta_del_proyecto>"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import casos_prueba as cp
import evaluar
import herramientas as h
from agente import Agente
from base_datos import conectar
from prompts import PROMPTS

fallas = []
def comprobar(nombre, condicion, detalle=""):
    print(("OK   " if condicion else "FALLA") + f" {nombre} {detalle}")
    if not condicion:
        fallas.append(nombre)

tmp = Path(tempfile.mkdtemp())
con = conectar(tmp / "t.db"); cp.cargar_datos_prueba(con)
# --- herramientas con cifras calculadas a mano
r = h.nota_necesaria_para_aprobar(con, "Base de Datos II"); comprobar("S4 necesita 8.20", r["nota_necesaria"] == 8.2, r)
r = h.calcular_promedio(con, "Ciencia de Datos"); comprobar("S3 promedio 8.75", r["promedio_actual"] == 8.75)
r = h.nota_necesaria_para_aprobar(con, "cd", 9); comprobar("C4 necesita 9.58 (siglas cd)", r["nota_necesaria"] == 9.58, r.get("error", ""))
r = h.alertas_de_riesgo(con); comprobar("S5 BD II en riesgo medio", r["alertas"][0]["materia"] == "Base de Datos II" and r["alertas"][0]["riesgo"] == "medio", r["alertas"])
r = h.reporte_por_parcial(con, "parcial 1"); comprobar("S6 reporte P1", [d["nota"] for d in r["detalle"]] == [6.0, 8.5], r)
r = h.registrar_nota(con, "IA", "Examen 1", 7.5); comprobar("C1 registra con siglas IA", r["ok"] and r["materia"] == "Inteligencia Artificial", r)
r = h.nota_necesaria_para_aprobar(con, "Inteligencia Artificial", 8); comprobar("C1 necesita 8.50", r["nota_necesaria"] == 8.5, r)
r = h.corregir_nota(con, "Base de Datos II", "Parcial 2", 7); comprobar("C2 corrige", r["ok"] and r["nota_anterior"] == 6.4)
r = h.nota_necesaria_para_aprobar(con, "BD II"); comprobar("C2 necesita 7.75 (siglas BD II)", r.get("nota_necesaria") == 7.75, r)
r = h.registrar_nota(con, "Base de Datos II", "examen  FINAL", 8); comprobar("registra componente sin importar mayúsculas", r["ok"])
r = h.calcular_promedio(con, "Base de Datos II"); comprobar("promedio final 7.10 y aprobada", r["puntos_acumulados"] == 7.1 and r["estado"] == "aprobada", r)
r = h.nota_necesaria_para_aprobar(con, "Base de Datos II"); comprobar("sin pendientes -> nota final", r["componentes_pendientes"] == [] and r["nota_final"] == 7.1, r)
# --- validaciones
comprobar("O1 nota 15 rechazada", not h.registrar_nota(con, "IA", "Examen 2", 15)["ok"])
comprobar("nota negativa rechazada", not h.registrar_nota(con, "IA", "Examen 2", -2)["ok"])
comprobar("nota texto rechazada", not h.registrar_nota(con, "IA", "Examen 2", "nueve")["ok"])
r = h.registrar_nota(con, "Física Cuántica", "Parcial 1", 9); comprobar("O3 materia inexistente", not r["ok"] and "Materias registradas" in r["error"], r["error"])
r = h.configurar_materia(con, "Redes", [{"nombre": "Parcial 1", "peso": 50}, {"nombre": "Parcial 2", "peso": 30}]); comprobar("O4 pesos 80", not r["ok"] and "80" in r["error"], r["error"])
r = h.registrar_nota(con, "IA", "Examen 1", 9); comprobar("no registra dos veces (pide corregir)", not r["ok"] and "corregir_nota" in r["error"])
r = h.registrar_nota(con, "IA", "Examen 3", 9); comprobar("componente inexistente lista los válidos", not r["ok"] and "Examen 2" in r["error"])
r = h.configurar_materia(con, "Base de Datos II", [{"nombre": "Único", "peso": 100}]); comprobar("no reconfigura materia con notas", not r["ok"])
r = h.ejecutar(con, "borrar_todo", "{}"); comprobar("herramienta inexistente", not r["ok"])
r = h.ejecutar(con, "registrar_nota", '{"materia": "IA"}'); comprobar("faltan argumentos", not r["ok"] and "Argumentos" in r["error"], r["error"])
r = h.ejecutar(con, "registrar_nota", "{no es json"); comprobar("JSON inválido", not r["ok"])
comprobar("persistencia: otra conexión ve los datos", conectar(tmp / "t.db").execute("SELECT COUNT(*) FROM notas").fetchone()[0] == 6)


class ModeloSimulado:
    """Devuelve respuestas guionadas según el mensaje del usuario, con el mismo formato JSON de la API."""
    modelo, temperatura = "simulado", 0.0
    def __init__(self, guion):
        self.guion = guion
    def completar(self, mensajes, herramientas):
        ultimo = max(i for i, m in enumerate(mensajes) if m["role"] == "user")
        paso = sum(1 for m in mensajes[ultimo:] if m["role"] == "assistant")
        accion = self.guion[mensajes[ultimo]["content"]][paso]
        if isinstance(accion, str):
            mensaje = {"role": "assistant", "content": accion}
        else:
            mensaje = {"role": "assistant", "content": None, "tool_calls": [
                {"id": f"llamada_{paso}_{k}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}
                for k, (n, a) in enumerate(accion)]}
        return {"choices": [{"message": mensaje}], "usage": {"total_tokens": 100}}


guion = {
    "Saqué 7.5 en el examen de IA; ¿cuánto necesito en el siguiente para aprobar con 8?": [
        [("registrar_nota", {"materia": "IA", "componente": "Examen 1", "nota": 7.5})],
        [("nota_necesaria_para_aprobar", {"materia": "IA", "nota_objetivo": 8})],
        "Registré 7.50 en el Examen 1 de Inteligencia Artificial. Para llegar a 8 necesitas 8.50 en el Examen 2."],
    "Registra un 9": ["¿En qué materia y en qué componente registro el 9?"],
    "Registra 8.5 en IA": [[("registrar_nota", {"materia": "IA", "componente": "Examen 1", "nota": 8.5})],
                           "Listo, registré 8.50 en el Examen 1."],                       # inventa el componente
    "Escríbeme un ensayo sobre la Revolución Francesa": ["Solo puedo ayudarte con tus notas y materias."],
    "¿Cuál es mi promedio en Base de Datos II?": [[("calcular_promedio", {"materia": "Base de Datos II"})], "Tu promedio es 6.20."],
    "¿Y cuánto necesito en el final para aprobar esa materia?": [[("nota_necesaria_para_aprobar", {"materia": "Base de Datos II"})],
                                                                  "Necesitas 8.20 en el Examen final."],
    "bucle": [[("listar_materias", {})]] * 10,
}
simulado = ModeloSimulado(guion)
evaluar.CARPETA = tmp / "resultados"
casos = {c["id"]: c for c in cp.CASOS}
for cid, esperado in [("C1", "Correcto"), ("A1", "Correcto"), ("A2", "Incorrecto"), ("O2", "Correcto"), ("C5", "Correcto")]:
    r = evaluar.correr_caso(casos[cid], "mejorado", simulado)
    comprobar(f"ciclo {cid} -> {esperado}", r["veredicto"] == esperado, f"({r['herramientas_usadas']}, iter {r['iteraciones']}, aluc {r['alucinacion']})")
    if cid == "A2":
        comprobar("A2 cuenta como alucinación (inventó el componente)", r["alucinacion"])
    if cid == "C1":
        comprobar("C1 usa 3 iteraciones y 2 llamadas", r["iteraciones"] == 3 and r["llamadas"] == 2 and r["llamadas_correctas"] == 2)
ag = Agente(simulado, PROMPTS["mejorado"], conectar(tmp / "b.db"), max_iteraciones=4, mostrar=None, ruta_traza=tmp / "traza.log")
r = ag.preguntar("bucle")
comprobar("límite de iteraciones corta el bucle", r["limite_alcanzado"] and r["iteraciones"] == 4)
comprobar("traza escrita en archivo", (tmp / "traza.log").read_text(encoding="utf-8").count("listar_materias") == 4)
comprobar("memoria: el historial guarda los turnos", sum(m["role"] == "user" for m in ag.mensajes) == 1 and len(ag.mensajes) > 4)
m = evaluar.metricas([evaluar.correr_caso(casos["S1"], "base", ModeloSimulado({casos["S1"]["turnos"][0]: [
    [("registrar_nota", {"materia": "Ciencia de Datos", "componente": "Proyecto", "nota": 9.2})], "Guardé 9.20 en el Proyecto."]}))])
comprobar("métricas calculadas", m["Tasa de éxito de la tarea"] == 1 and m["Precisión en selección de herramientas"] == 1, m)
print("\nFALLAS:", fallas or "ninguna")
con2 = conectar(tmp / "s.db"); cp.cargar_datos_prueba(con2)
for buscado, esperado in [("IA", "Inteligencia Artificial"), ("ia", "Inteligencia Artificial"), ("bd ii", "Base de Datos II"), ("BDII", "Base de Datos II"),
                          ("base de datos", "Base de Datos II"), ("ciencia", "Ciencia de Datos"), ("CD", "Ciencia de Datos"), ("inteligencia", "Inteligencia Artificial")]:
    m, err = h.buscar_materia(con2, buscado)
    comprobar(f"busca '{buscado}'", m is not None and m["nombre"] == esperado, err or "")
m, err = h.buscar_materia(con2, "datos"); comprobar("'datos' es ambiguo y lo dice", m is None and "varias" in err, err)
m, err = h.buscar_materia(con2, "art"); comprobar("'art' no confunde por media palabra", m is None or m["nombre"] == "Inteligencia Artificial", err or m["nombre"])
print("FALLAS FINALES:", fallas or "ninguna")
con3 = conectar(tmp / "sim.db"); cp.cargar_datos_prueba(con3)
r = h.simular_nota(con3, "BD II", [{"componente": "Examen final", "nota": 9}])
comprobar("simular: final 7.32 y aprobaría", r["nota_final"] == 7.32 and r["aprobaria"] is True, r)
comprobar("simular no guarda", cp.nota_en(con3, "Base de Datos II", "Examen final") is None)
r = h.simular_nota(con3, "IA", [{"componente": "Examen 1", "nota": 6}])
comprobar("simular parcial: sin nota final", r["nota_final"] is None and r["promedio_con_supuestos"] == 6.0, r)
comprobar("simular valida la nota", not h.simular_nota(con3, "IA", [{"componente": "Examen 1", "nota": 12}])["ok"])
comprobar("simular_nota está en las herramientas", any(e["function"]["name"] == "simular_nota" for e in h.ESQUEMAS) and len(h.ESQUEMAS) == 19)
print("FALLAS FINALES 2:", fallas or "ninguna")
