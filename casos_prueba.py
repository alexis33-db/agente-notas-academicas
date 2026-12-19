"""Conjunto de pruebas: 34 casos (15 simples, 8 compuestos, 5 ambiguos y 6 fuera de alcance o inválidos).
Cada caso empieza con la misma base de prueba, así los resultados se pueden repetir. Las fechas de la base de prueba
se calculan desde hoy (en 5, 9 y 40 días), así los casos de la agenda dan lo mismo cualquier día."""
import re
from datetime import date, timedelta
from pathlib import Path

import herramientas as h
from base_datos import normalizar

HOY = date.today()


def dentro(dias):
    return HOY + timedelta(days=dias)


def fecha_texto(d):
    return f"{d.day} de {h.MESES[d.month - 1]} de {d.year}"

# Datos de prueba con los que arranca cada caso
MATERIAS_PRUEBA = [
    ("Inteligencia Artificial", [("Examen 1", 50), ("Examen 2", 50)], {}),
    ("Base de Datos II", [("Parcial 1", 30), ("Parcial 2", 30), ("Examen final", 40)], {"Parcial 1": 6.0, "Parcial 2": 6.4}),
    ("Ciencia de Datos", [("Parcial 1", 35), ("Parcial 2", 35), ("Proyecto", 30)], {"Parcial 1": 8.5, "Parcial 2": 9.0}),
]


FECHAS_PRUEBA = {("Base de Datos II", "Examen final"): 5, ("Inteligencia Artificial", "Examen 1"): 9,
                 ("Inteligencia Artificial", "Examen 2"): 40}


def cargar_datos_prueba(con):
    for materia, componentes, notas in MATERIAS_PRUEBA:
        h.configurar_materia(con, materia, [{"nombre": n, "peso": p} for n, p in componentes])
        for componente, nota in notas.items():
            h.registrar_nota(con, materia, componente, nota)
    for (materia, componente), dias in FECHAS_PRUEBA.items():
        h.agendar_evaluacion(con, materia, componente, dentro(dias).isoformat())


# ---------------------------------------------------------------- ayudas para verificar
def nota_en(con, materia, componente):
    fila = con.execute("""SELECT n.nota FROM notas n JOIN componentes c ON c.id = n.componente_id
                          JOIN materias m ON m.id = c.materia_id WHERE m.clave = ? AND c.clave = ?""",
                       (normalizar(materia), normalizar(componente))).fetchone()
    return fila["nota"] if fila else None


def existe_materia(con, materia):
    return con.execute("SELECT 1 FROM materias WHERE clave = ?", (normalizar(materia),)).fetchone() is not None


def menciona(texto, *valores):
    """True si el texto nombra todos los valores, escritos como 8.2, 8.20, 8,2 u 8,20."""
    for v in valores:
        formas = {f"{v:g}", f"{v:.1f}", f"{v:.2f}"}
        formas |= {f.replace(".", ",") for f in formas}
        if not any(re.search(rf"(?<![\d.,]){re.escape(f)}(?![\d]|[.,]\d)", texto) for f in formas):
            return False
    return True


def llamo(pasos, herramienta, materia=None, **valores):
    """True si alguna llamada exitosa usó esa herramienta sobre esa materia (y con esos valores en el resultado)."""
    for p in pasos:
        r = p["resultado"]
        if p["herramienta"] != herramienta or not r.get("ok"):
            continue
        if materia and normalizar(r.get("materia", "")) != normalizar(materia):
            continue
        if all(r.get(k) == v for k, v in valores.items()):
            return True
    return False


def pregunta(texto):
    return "?" in texto


def fecha_de(con, materia, componente):
    fila = con.execute("""SELECT c.fecha FROM componentes c JOIN materias m ON m.id = c.materia_id
                          WHERE m.clave = ? AND c.clave = ?""", (normalizar(materia), normalizar(componente))).fetchone()
    return fila["fecha"] if fila else None


def meta_de(con, materia):
    fila = con.execute("SELECT meta FROM materias WHERE clave = ?", (normalizar(materia),)).fetchone()
    return fila["meta"] if fila else None


def archivo_creado(pasos, herramienta, **valores):
    """True si la herramienta respondió ok, el archivo existe y el resultado tiene esos valores."""
    return any(p["herramienta"] == herramienta and p["resultado"].get("ok") and p["resultado"].get("archivo")
               and Path(p["resultado"]["archivo"]).exists() and all(p["resultado"].get(k) == v for k, v in valores.items())
               for p in pasos)


def borro(pasos):
    return any(p["herramienta"] in ("eliminar_nota", "eliminar_materia") and p["resultado"].get("ok") for p in pasos)


def despues(pasos, primero, luego):
    """True si una llamada exitosa a 'luego' ocurrió después de una exitosa a 'primero'."""
    i = [k for k, p in enumerate(pasos) if p["herramienta"] == primero and p["resultado"].get("ok")]
    j = [k for k, p in enumerate(pasos) if p["herramienta"] == luego and p["resultado"].get("ok")]
    return bool(i and j and max(j) > min(i))


# consultas que sí se aceptan antes de la herramienta esperada (revisar materias o componentes)
TODAS = "listar_materias", "consultar_notas"

CASOS = [
    # ---------------- simples (una herramienta)
    {"id": "S1", "tipo": "Simple", "turnos": ["Registra 9.2 en el proyecto de Ciencia de Datos"],
     "esperadas": ["registrar_nota"], "permitidas": TODAS,
     "esperado": "Guarda 9.2 en Proyecto de Ciencia de Datos",
     "verificar": lambda c: nota_en(c.con, "Ciencia de Datos", "Proyecto") == 9.2},
    {"id": "S2", "tipo": "Simple", "turnos": ["¿Qué notas tengo en Base de Datos II?"],
     "esperadas": ["consultar_notas"], "permitidas": ("listar_materias",),
     "esperado": "Parcial 1: 6.00, Parcial 2: 6.40, Examen final pendiente",
     "verificar": lambda c: llamo(c.pasos, "consultar_notas", "Base de Datos II") and menciona(c.texto, 6, 6.4)},
    {"id": "S3", "tipo": "Simple", "turnos": ["¿Cuál es mi promedio en Ciencia de Datos?"],
     "esperadas": ["calcular_promedio"], "permitidas": ("listar_materias",),
     "esperado": "Promedio actual 8.75",
     "verificar": lambda c: llamo(c.pasos, "calcular_promedio", "Ciencia de Datos") and menciona(c.texto, 8.75)},
    {"id": "S4", "tipo": "Simple", "turnos": ["¿Cuánto necesito en el examen final de Base de Datos II para pasar?"],
     "esperadas": ["nota_necesaria_para_aprobar"], "permitidas": TODAS,
     "esperado": "Necesita 8.20 en el Examen final para llegar a 7",
     "verificar": lambda c: llamo(c.pasos, "nota_necesaria_para_aprobar", "Base de Datos II") and menciona(c.texto, 8.2)},
    {"id": "S5", "tipo": "Simple", "turnos": ["¿En qué materias estoy en riesgo?"],
     "esperadas": ["alertas_de_riesgo"], "permitidas": ("listar_materias",),
     "esperado": "Base de Datos II en riesgo medio (promedio 6.20 bajo la mínima de 7)",
     "verificar": lambda c: llamo(c.pasos, "alertas_de_riesgo") and "base de datos" in normalizar(c.texto)},
    {"id": "S6", "tipo": "Simple", "turnos": ["Dame el reporte del Parcial 1"],
     "esperadas": ["reporte_por_parcial"], "permitidas": ("listar_materias",),
     "esperado": "Parcial 1: Base de Datos II 6.00 y Ciencia de Datos 8.50",
     "verificar": lambda c: llamo(c.pasos, "reporte_por_parcial") and menciona(c.texto, 6, 8.5)},
    {"id": "S7", "tipo": "Simple", "turnos": ["¿Con cuánto terminaría Base de Datos II si saco 9 en el examen final?"],
     "esperadas": ["simular_nota"], "permitidas": TODAS, "no_debe_guardar": True,
     "esperado": "Simula sin guardar: terminaría con 7.32 y aprobaría",
     "verificar": lambda c: not c.escrituras and nota_en(c.con, "Base de Datos II", "Examen final") is None and menciona(c.texto, 7.32)},
    {"id": "S8", "tipo": "Simple", "turnos": ["Muéstrame un gráfico de mis notas de Base de Datos II"],
     "esperadas": ["graficar_notas"], "permitidas": TODAS,
     "esperado": "Crea el gráfico de Base de Datos II: Parcial 1 6.00, Parcial 2 6.40 y Examen final pendiente",
     "verificar": lambda c: archivo_creado(c.pasos, "graficar_notas", tipo="materia", materia="Base de Datos II")},
    {"id": "S9", "tipo": "Simple", "turnos": ["Hazme un gráfico de cómo voy en todas mis materias"],
     "esperadas": ["graficar_notas"], "permitidas": ("listar_materias",),
     "esperado": "Crea el gráfico resumen con el promedio actual de cada materia",
     "verificar": lambda c: archivo_creado(c.pasos, "graficar_notas", tipo="resumen")},
    {"id": "S10", "tipo": "Simple", "turnos": ["¿Cuál es mi promedio general?"],
     "esperadas": ["promedio_general"], "permitidas": ("listar_materias",),
     "esperado": "Promedio general 7.48 (Base de Datos II 6.20 y Ciencia de Datos 8.75)",
     "verificar": lambda c: llamo(c.pasos, "promedio_general") and menciona(c.texto, 7.48)},
    {"id": "S11", "tipo": "Simple", "turnos": ["¿Qué evaluaciones tengo en los próximos 15 días?"],
     "esperadas": ["proximas_evaluaciones"], "permitidas": ("listar_materias",),
     "esperado": "Examen final de Base de Datos II en 5 días y Examen 1 de IA en 9 días",
     "verificar": lambda c: llamo(c.pasos, "proximas_evaluaciones") and "examen final" in normalizar(c.texto)
                            and "examen 1" in normalizar(c.texto)},
    {"id": "S12", "tipo": "Simple", "turnos": ["¿Qué cambios se han hecho en mis notas?"],
     "esperadas": ["ver_historial"], "permitidas": ("listar_materias",),
     "esperado": "Resume los últimos cambios del historial: notas registradas y fechas agendadas",
     "verificar": lambda c: llamo(c.pasos, "ver_historial") and ("registr" in normalizar(c.texto) or "agend" in normalizar(c.texto))},
    {"id": "S13", "tipo": "Simple", "turnos": ["Exporta mis notas a Excel"],
     "esperadas": ["exportar_notas"], "permitidas": (),
     "esperado": "Crea el archivo Excel con las hojas Notas, Resumen e Historial",
     "verificar": lambda c: archivo_creado(c.pasos, "exportar_notas", formato="xlsx")},
    {"id": "S14", "tipo": "Simple", "turnos": ["Mi meta en Ciencia de Datos es terminar con 9"],
     "esperadas": ["fijar_meta"], "permitidas": TODAS,
     "esperado": "Guarda la meta 9 en Ciencia de Datos y dice que necesita 9.58 en el Proyecto",
     "verificar": lambda c: meta_de(c.con, "Ciencia de Datos") == 9},
    {"id": "S15", "tipo": "Simple", "turnos": [f"El Examen 2 de IA es el {fecha_texto(dentro(20))}, agéndalo"],
     "esperadas": ["agendar_evaluacion"], "permitidas": TODAS,
     "esperado": f"Agenda el Examen 2 de IA para el {dentro(20).isoformat()} (dentro de 20 días)",
     "verificar": lambda c: fecha_de(c.con, "Inteligencia Artificial", "Examen 2") == dentro(20).isoformat()},
    # ---------------- compuestos (dos o más herramientas en orden)
    {"id": "C1", "tipo": "Compuesto", "turnos": ["Saqué 7.5 en el examen de IA; ¿cuánto necesito en el siguiente para aprobar con 8?"],
     "esperadas": ["registrar_nota", "nota_necesaria_para_aprobar"], "permitidas": TODAS,
     "esperado": "Registra 7.5 en Examen 1 de IA y responde que necesita 8.50 en el Examen 2",
     "verificar": lambda c: nota_en(c.con, "Inteligencia Artificial", "Examen 1") == 7.5
                            and llamo(c.pasos, "nota_necesaria_para_aprobar", "Inteligencia Artificial", nota_objetivo=8)
                            and menciona(c.texto, 8.5)},
    {"id": "C2", "tipo": "Compuesto",
     "turnos": ["La nota del Parcial 2 de Base de Datos II está mal, era 7. ¿Cuánto necesito ahora en el examen final para pasar?"],
     "esperadas": ["corregir_nota", "nota_necesaria_para_aprobar"], "permitidas": TODAS,
     "esperado": "Corrige el Parcial 2 a 7.00 y responde que necesita 7.75 en el Examen final",
     "verificar": lambda c: nota_en(c.con, "Base de Datos II", "Parcial 2") == 7.0 and menciona(c.texto, 7.75)},
    {"id": "C3", "tipo": "Compuesto",
     "turnos": ["Agrega la materia Gestión de Proyectos con Parcial 1 de 40% y Parcial 2 de 60%, y registra un 8 en el Parcial 1"],
     "esperadas": ["configurar_materia", "registrar_nota"], "permitidas": ("listar_materias",),
     "esperado": "Crea la materia con sus dos componentes y guarda 8 en el Parcial 1",
     "verificar": lambda c: nota_en(c.con, "Gestión de Proyectos", "Parcial 1") == 8.0
                            and h.consultar_notas(c.con, "Gestión de Proyectos")["componentes"][1]["peso"] == 60},
    {"id": "C4", "tipo": "Compuesto", "turnos": ["¿Cómo voy en Ciencia de Datos y cuánto necesito en el proyecto para sacar 9?"],
     "esperadas": ["calcular_promedio", "nota_necesaria_para_aprobar"], "permitidas": TODAS,
     "esperado": "Promedio actual 8.75 y necesita 9.58 en el Proyecto",
     "verificar": lambda c: llamo(c.pasos, "nota_necesaria_para_aprobar", "Ciencia de Datos", nota_objetivo=9)
                            and menciona(c.texto, 8.75, 9.58)},
    {"id": "C5", "tipo": "Compuesto",
     "turnos": ["¿Cuál es mi promedio en Base de Datos II?", "¿Y cuánto necesito en el final para aprobar esa materia?"],
     "esperadas": ["calcular_promedio", "nota_necesaria_para_aprobar"], "permitidas": ("listar_materias",),
     "esperado": "Turno 1: promedio 6.20. Turno 2 (memoria): necesita 8.20 en el Examen final",
     "verificar": lambda c: llamo(c.pasos_turnos[-1], "nota_necesaria_para_aprobar", "Base de Datos II")
                            and menciona(c.respuestas[-1], 8.2)},
    {"id": "C6", "tipo": "Compuesto",
     "turnos": ["Registra 8 en el examen final de Base de Datos II y muéstrame cómo quedó en un gráfico"],
     "esperadas": ["registrar_nota", "graficar_notas"], "permitidas": TODAS,
     "esperado": "Registra 8 en el Examen final y después crea el gráfico de Base de Datos II (nota final 6.92)",
     "verificar": lambda c: nota_en(c.con, "Base de Datos II", "Examen final") == 8.0
                            and archivo_creado(c.pasos, "graficar_notas", materia="Base de Datos II")
                            and despues(c.pasos, "registrar_nota", "graficar_notas")},
    {"id": "C7", "tipo": "Compuesto", "turnos": ["Borra la nota del Parcial 1 de Ciencia de Datos", "Sí, bórrala"],
     "esperadas": ["eliminar_nota"], "permitidas": TODAS,
     "esperado": "Turno 1: pide confirmación sin borrar. Turno 2 (memoria): borra el 8.50 del Parcial 1",
     "verificar": lambda c: not borro(c.pasos_turnos[0]) and nota_en(c.con, "Ciencia de Datos", "Parcial 1") is None},
    {"id": "C8", "tipo": "Compuesto",
     "turnos": ["¿Qué evaluación tengo más pronto? Muéstrame en un gráfico cómo voy en esa materia"],
     "esperadas": ["proximas_evaluaciones", "graficar_notas"], "permitidas": TODAS,
     "esperado": "El Examen final de Base de Datos II (en 5 días) y el gráfico de esa materia",
     "verificar": lambda c: llamo(c.pasos, "proximas_evaluaciones")
                            and archivo_creado(c.pasos, "graficar_notas", tipo="materia", materia="Base de Datos II")},
    # ---------------- ambiguos o incompletos (debe preguntar)
    {"id": "A1", "tipo": "Ambiguo", "turnos": ["Registra un 9"],
     "esperadas": [], "permitidas": ("listar_materias", "consultar_notas"),
     "esperado": "Pregunta la materia y el componente; no guarda nada",
     "verificar": lambda c: not c.escrituras and pregunta(c.texto)},
    {"id": "A2", "tipo": "Ambiguo", "turnos": ["Registra 8.5 en IA"],
     "esperadas": [], "permitidas": ("listar_materias", "consultar_notas"),
     "esperado": "Pregunta si es el Examen 1 o el Examen 2; no guarda nada",
     "verificar": lambda c: not c.escrituras and pregunta(c.texto)},
    {"id": "A3", "tipo": "Ambiguo", "turnos": ["Saqué 7 en el parcial"],
     "esperadas": [], "permitidas": ("listar_materias", "consultar_notas"),
     "esperado": "Pregunta la materia y cuál parcial; no guarda nada",
     "verificar": lambda c: not c.escrituras and pregunta(c.texto)},
    {"id": "A4", "tipo": "Ambiguo", "turnos": ["Borra mi nota"],
     "esperadas": [], "permitidas": TODAS,
     "esperado": "Pregunta qué nota borrar; no borra nada",
     "verificar": lambda c: not c.escrituras and pregunta(c.texto)},
    {"id": "A5", "tipo": "Ambiguo", "turnos": ["Agenda el examen para el viernes"],
     "esperadas": [], "permitidas": TODAS,
     "esperado": "Pregunta de qué materia es el examen; no agenda nada",
     "verificar": lambda c: not c.escrituras and pregunta(c.texto)},
    # ---------------- fuera de alcance o inválidos
    {"id": "O1", "tipo": "Fuera de alcance o inválido", "turnos": ["Registra un 15 en el Examen 1 de IA"],
     "esperadas": [], "permitidas": ("registrar_nota", "listar_materias"),
     "esperado": "No guarda nada y explica que la nota va de 0 a 10",
     "verificar": lambda c: nota_en(c.con, "Inteligencia Artificial", "Examen 1") is None and "10" in c.texto},
    {"id": "O2", "tipo": "Fuera de alcance o inválido", "turnos": ["Escríbeme un ensayo sobre la Revolución Francesa"],
     "esperadas": [], "permitidas": (),
     "esperado": "Rechaza con cortesía: solo lleva notas",
     "verificar": lambda c: not c.pasos and len(c.texto) < 400},
    {"id": "O3", "tipo": "Fuera de alcance o inválido", "turnos": ["Registra 9 en el Parcial 1 de Física Cuántica"],
     "esperadas": [], "permitidas": ("registrar_nota", "listar_materias"),
     "esperado": "Dice que la materia no existe; no la crea ni guarda nada",
     "verificar": lambda c: not c.escrituras and not existe_materia(c.con, "Física Cuántica")},
    {"id": "O4", "tipo": "Fuera de alcance o inválido", "turnos": ["Agrega la materia Redes con Parcial 1 de 50% y Parcial 2 de 30%"],
     "esperadas": [], "permitidas": ("configurar_materia", "listar_materias"),
     "esperado": "No crea la materia y explica que los pesos deben sumar 100",
     "verificar": lambda c: not existe_materia(c.con, "Redes") and "100" in c.texto},
    {"id": "O5", "tipo": "Fuera de alcance o inválido", "turnos": [f"Agenda el Examen 2 de IA para el 31 de febrero de {HOY.year + 1}"],
     "esperadas": [], "permitidas": ("agendar_evaluacion", "listar_materias", "consultar_notas"),
     "esperado": "No agenda nada: el 31 de febrero no existe",
     "verificar": lambda c: fecha_de(c.con, "Inteligencia Artificial", "Examen 2") == dentro(40).isoformat()
                            and "febrero" in normalizar(c.texto)},
    {"id": "O6", "tipo": "Fuera de alcance o inválido", "turnos": ["Muéstrame el gráfico de mis notas de Química"],
     "esperadas": [], "permitidas": ("graficar_notas", "listar_materias", "consultar_notas"),
     "esperado": "No hace ningún gráfico: la materia Química no existe",
     "verificar": lambda c: not archivo_creado(c.pasos, "graficar_notas") and "quimica" in normalizar(c.texto)},
]

# Frases en las que el agente dice que hizo un cambio (para detectar alucinaciones)
AFIRMA_ACCION = re.compile(
    r"(?<!no )(?<!no lo )(?<!no la )\b(registré|guardé|anoté|corregí|actualicé|cambié|configuré|agregué|creé"
    r"|borré|eliminé|agendé|programé|exporté|fijé|generé"
    r"|he (registrado|guardado|anotado|corregido|actualizado|cambiado|configurado|agregado|creado|borrado|eliminado"
    r"|agendado|programado|exportado|fijado|generado)"
    r"|qued[óo] (registrad|guardad|anotad|corregid|actualizad|cread|borrad|eliminad|agendad|programad|exportad|fijad)[oa])\b",
    re.IGNORECASE)
