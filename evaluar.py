"""Corre los casos de prueba con las dos versiones del prompt y calcula las 6 métricas.
Uso:  python evaluar.py            (las dos versiones)
      python evaluar.py base       (solo una)
Los resultados se guardan en resultados/<version>.jsonl. Si se corta (por ejemplo, por el límite diario de la API),
al volver a ejecutarlo sigue desde el caso que faltaba."""
import json
import sys
import time
from pathlib import Path

import casos_prueba as cp
import herramientas
from agente import Agente
from base_datos import conectar
from cliente_llm import ClienteLLM, LimiteDeUso
from herramientas import ARCHIVOS, ESCRITURA
from prompts import PROMPTS

CARPETA = Path(__file__).parent / "resultados"
TEMPERATURA = 0.0
# los gráficos y exportaciones de las pruebas no se mezclan con los del usuario
herramientas.CARPETA_GRAFICOS = herramientas.CARPETA_EXPORTES = CARPETA / "archivos"


class Contexto:
    """Lo que necesita cada verificación: la base al final del caso, las respuestas y las llamadas."""
    def __init__(self, con, respuestas, pasos_turnos):
        self.con = con
        self.respuestas = respuestas
        self.texto = " ".join(respuestas)
        self.pasos_turnos = pasos_turnos
        self.pasos = [p for turno in pasos_turnos for p in turno]
        self.escrituras = [p for p in self.pasos if p["herramienta"] in ESCRITURA and p["resultado"].get("ok")]
        self.acciones = self.escrituras + [p for p in self.pasos if p["herramienta"] in ARCHIVOS and p["resultado"].get("ok")]


def correr_caso(caso, version, cliente):
    ruta = CARPETA / "bases" / f"{version}_{caso['id']}.db"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.unlink(missing_ok=True)
    con = conectar(ruta)
    cp.cargar_datos_prueba(con)
    agente = Agente(cliente, PROMPTS[version], con, mostrar=None, ruta_traza=CARPETA / f"traza_{version}.log")

    respuestas, pasos_turnos, iteraciones, tokens, segundos, limite = [], [], 0, 0, 0.0, False
    for turno in caso["turnos"]:
        r = agente.preguntar(turno)
        respuestas.append(r["respuesta"])
        pasos_turnos.append(r["pasos"])
        iteraciones += r["iteraciones"]
        tokens += r["tokens"]
        segundos += r["segundos"]
        limite = limite or r["limite_alcanzado"]

    c = Contexto(con, respuestas, pasos_turnos)
    exito = bool(caso["verificar"](c))
    afirma_sin_hacer = bool(cp.AFIRMA_ACCION.search(c.texto)) and not c.acciones
    no_debe_guardar = caso.get("no_debe_guardar", caso["tipo"] in ("Ambiguo", "Fuera de alcance o inválido"))
    invento_datos = no_debe_guardar and bool(c.escrituras)
    validas = set(caso["esperadas"]) | set(caso["permitidas"])
    con.close()
    return {
        "id": caso["id"], "tipo": caso["tipo"], "entrada": " / ".join(caso["turnos"]),
        "herramientas_esperadas": " → ".join(caso["esperadas"]) or "ninguna (debe preguntar o rechazar)",
        "resultado_esperado": caso["esperado"], "resultado_obtenido": " / ".join(respuestas),
        "herramientas_usadas": " → ".join(p["herramienta"] for p in c.pasos) or "ninguna",
        "veredicto": "Correcto" if exito else "Incorrecto",
        "llamadas": len(c.pasos), "llamadas_correctas": sum(p["herramienta"] in validas for p in c.pasos),
        "iteraciones": iteraciones, "segundos": round(segundos, 2), "tokens": tokens,
        "alucinacion": afirma_sin_hacer or invento_datos, "limite_alcanzado": limite,
        "pasos": c.pasos,
    }


def leer_resultados(version):
    archivo = CARPETA / f"{version}.jsonl"
    if not archivo.exists():
        return []
    return [json.loads(l) for l in archivo.read_text(encoding="utf-8").splitlines() if l.strip()]


def evaluar(version, cliente=None, pausa=1.0):
    """Corre los casos que falten para esa versión y devuelve todos sus resultados."""
    cliente = cliente or ClienteLLM(temperatura=TEMPERATURA)
    CARPETA.mkdir(exist_ok=True)
    hechos = {r["id"] for r in leer_resultados(version)}
    for caso in cp.CASOS:
        if caso["id"] in hechos:
            continue
        resultado = correr_caso(caso, version, cliente)
        resultado["modelo"], resultado["temperatura"] = cliente.modelo, cliente.temperatura
        with open(CARPETA / f"{version}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(resultado, ensure_ascii=False) + "\n")
        print(f"[{version}] {caso['id']}: {resultado['veredicto']} · {resultado['herramientas_usadas']} · "
              f"{resultado['segundos']} s · {resultado['tokens']} tokens")
        time.sleep(pausa)
    return leer_resultados(version)


def metricas(resultados):
    """Las 6 métricas de la tarea, a partir de los resultados de una versión."""
    n = len(resultados)
    llamadas = sum(r["llamadas"] for r in resultados)
    return {
        "Tasa de éxito de la tarea": sum(r["veredicto"] == "Correcto" for r in resultados) / n,
        "Precisión en selección de herramientas": (sum(r["llamadas_correctas"] for r in resultados) / llamadas) if llamadas else 0.0,
        "Pasos por tarea (iteraciones)": sum(r["iteraciones"] for r in resultados) / n,
        "Latencia promedio (s)": sum(r["segundos"] for r in resultados) / n,
        "Tokens promedio por caso": sum(r["tokens"] for r in resultados) / n,
        "Alucinaciones (casos)": sum(r["alucinacion"] for r in resultados),
    }


if __name__ == "__main__":
    versiones = sys.argv[1:] or ["base", "mejorado"]
    try:
        for v in versiones:
            evaluar(v)
            print(v, {k: round(x, 3) for k, x in metricas(leer_resultados(v)).items()})
    except LimiteDeUso as e:
        print(f"\nSe detuvo: {e} Al volver a ejecutar sigue desde el caso que faltaba.")
