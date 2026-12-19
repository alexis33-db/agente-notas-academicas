"""Herramientas que el modelo puede llamar. Cada una valida sus datos y devuelve un diccionario:
{"ok": True, ...} si salió bien, o {"ok": False, "error": "..."} con un mensaje que el agente pueda explicar."""
import json
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import graficos
from base_datos import anotar, normalizar

CARPETA_GRAFICOS = Path(__file__).parent / "graficos"
CARPETA_EXPORTES = Path(__file__).parent / "exportes"
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]

PALABRAS_VACIAS = {"de", "del", "la", "las", "el", "los", "y", "en"}


def redondear(x):
    """Redondeo normal a 2 decimales (8.125 -> 8.13), no el redondeo bancario de Python."""
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def error(mensaje):
    return {"ok": False, "error": mensaje}


# ---------------------------------------------------------------- validaciones
def validar_nota(valor, nombre="nota"):
    try:
        nota = float(str(valor).replace(",", "."))
    except ValueError:
        return None, f"La {nombre} debe ser un número; recibí '{valor}'."
    if not 0 <= nota <= 10:
        return None, f"La {nombre} debe estar entre 0 y 10; recibí {valor}."
    return nota, None


def siglas(nombre):
    """'Inteligencia Artificial' -> 'ia', 'Base de Datos II' -> 'bdii'."""
    partes = normalizar(nombre).split()
    return "".join(p if p in ("i", "ii", "iii", "iv") else p[0] for p in partes if p not in PALABRAS_VACIAS)


def buscar_materia(con, nombre):
    """Busca por nombre exacto, por parte del nombre o por siglas. Devuelve (fila, error)."""
    materias = con.execute("SELECT * FROM materias ORDER BY nombre").fetchall()
    if not materias:
        return None, "Todavía no hay materias registradas. Primero hay que configurar la materia con sus componentes."
    buscado = normalizar(nombre)
    exactas = [m for m in materias if m["clave"] == buscado]
    if exactas:
        return exactas[0], None
    por_siglas = [m for m in materias if buscado.replace(" ", "") == siglas(m["nombre"])]
    if len(por_siglas) == 1:
        return por_siglas[0], None
    # parte del nombre, siempre que empiece una palabra: "base de datos" -> "Base de Datos II"
    parecidas = por_siglas or [m for m in materias if len(buscado) >= 3 and re.search(rf"\b{re.escape(buscado)}", m["clave"])]
    if len(parecidas) == 1:
        return parecidas[0], None
    nombres = ", ".join(m["nombre"] for m in (parecidas or materias))
    if parecidas:
        return None, f"'{nombre}' puede ser varias materias: {nombres}. Indica cuál."
    return None, f"No existe la materia '{nombre}'. Materias registradas: {nombres}."


def buscar_componente(con, materia, nombre):
    comps = con.execute("SELECT * FROM componentes WHERE materia_id = ? ORDER BY orden", (materia["id"],)).fetchall()
    buscado = normalizar(nombre)
    for c in comps:
        if c["clave"] == buscado:
            return c, None
    nombres = ", ".join(c["nombre"] for c in comps)
    return None, f"La materia {materia['nombre']} no tiene el componente '{nombre}'. Sus componentes son: {nombres}."


def detalle_materia(con, materia):
    """Componentes con peso y nota (None si está pendiente), y los cálculos de la materia."""
    filas = con.execute("""SELECT c.nombre, c.peso, c.fecha, n.nota FROM componentes c
                           LEFT JOIN notas n ON n.componente_id = c.id
                           WHERE c.materia_id = ? ORDER BY c.orden""", (materia["id"],)).fetchall()
    componentes = [{"componente": f["nombre"], "peso": f["peso"], "nota": f["nota"], **({"fecha": f["fecha"]} if f["fecha"] else {})}
                   for f in filas]
    evaluados = [c for c in componentes if c["nota"] is not None]
    peso_evaluado = sum(c["peso"] for c in evaluados)
    puntos = sum(c["nota"] * c["peso"] for c in evaluados) / 100      # puntos ya ganados sobre 10
    promedio = puntos * 100 / peso_evaluado if peso_evaluado else None
    return componentes, peso_evaluado, puntos, promedio


# ---------------------------------------------------------------- herramientas
def listar_materias(con):
    materias = con.execute("SELECT * FROM materias ORDER BY nombre").fetchall()
    salida = []
    for m in materias:
        comps = con.execute("SELECT nombre, peso FROM componentes WHERE materia_id = ? ORDER BY orden", (m["id"],)).fetchall()
        salida.append({"materia": m["nombre"], "nota_minima": m["nota_minima"],
                       **({"meta": m["meta"]} if m["meta"] is not None else {}),
                       "componentes": [{"componente": c["nombre"], "peso": c["peso"]} for c in comps]})
    return {"ok": True, "materias": salida}


def configurar_materia(con, materia, componentes, nota_minima=7.0):
    nombre = str(materia).strip()
    if not nombre:
        return error("Falta el nombre de la materia.")
    minima, err = validar_nota(nota_minima, "nota mínima")
    if err:
        return error(err)
    if not isinstance(componentes, list) or not 1 <= len(componentes) <= 8:
        return error("Hay que indicar entre 1 y 8 componentes, cada uno con nombre y peso en porcentaje.")
    limpios, claves = [], set()
    for c in componentes:
        try:
            comp_nombre, peso = str(c["nombre"]).strip(), float(c["peso"])
        except (KeyError, TypeError, ValueError):
            return error("Cada componente necesita 'nombre' y 'peso' (porcentaje), por ejemplo {'nombre': 'Parcial 1', 'peso': 30}.")
        if not comp_nombre or peso <= 0:
            return error(f"El componente '{comp_nombre}' necesita un nombre y un peso mayor que 0.")
        if normalizar(comp_nombre) in claves:
            return error(f"El componente '{comp_nombre}' está repetido.")
        claves.add(normalizar(comp_nombre))
        limpios.append((comp_nombre, peso))
    suma = sum(p for _, p in limpios)
    if abs(suma - 100) > 0.01:
        return error(f"Los pesos suman {suma:g} %; deben sumar 100 %.")
    existente = con.execute("SELECT * FROM materias WHERE clave = ?", (normalizar(nombre),)).fetchone()
    if existente:
        con_notas = con.execute("""SELECT COUNT(*) FROM notas n JOIN componentes c ON c.id = n.componente_id
                                   WHERE c.materia_id = ?""", (existente["id"],)).fetchone()[0]
        if con_notas:
            return error(f"La materia {existente['nombre']} ya tiene notas registradas; no se pueden cambiar sus componentes.")
        con.execute("DELETE FROM materias WHERE id = ?", (existente["id"],))
    cur = con.execute("INSERT INTO materias (nombre, clave, nota_minima) VALUES (?, ?, ?)", (nombre, normalizar(nombre), minima))
    for orden, (comp_nombre, peso) in enumerate(limpios, 1):
        con.execute("INSERT INTO componentes (materia_id, nombre, clave, peso, orden) VALUES (?, ?, ?, ?, ?)",
                    (cur.lastrowid, comp_nombre, normalizar(comp_nombre), peso, orden))
    anotar(con, "crear materia", nombre, None, None, "; ".join(f"{n} {p:g} %" for n, p in limpios) + f"; mínima {minima:g}")
    con.commit()
    return {"ok": True, "materia": nombre, "nota_minima": minima,
            "componentes": [{"componente": n, "peso": p} for n, p in limpios]}


def registrar_nota(con, materia, componente, nota):
    valor, err = validar_nota(nota)
    if err:
        return error(err)
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    c, err = buscar_componente(con, m, componente)
    if err:
        return error(err)
    previa = con.execute("SELECT nota FROM notas WHERE componente_id = ?", (c["id"],)).fetchone()
    if previa:
        return error(f"{c['nombre']} de {m['nombre']} ya tiene nota ({previa['nota']:g}). Para cambiarla se usa corregir_nota.")
    con.execute("INSERT INTO notas (componente_id, nota, registrada) VALUES (?, ?, ?)",
                (c["id"], valor, datetime.now().isoformat(timespec="seconds")))
    anotar(con, "registrar nota", m["nombre"], c["nombre"], None, f"{valor:g}")
    con.commit()
    return {"ok": True, "materia": m["nombre"], "componente": c["nombre"], "nota": valor, "peso": c["peso"]}


def corregir_nota(con, materia, componente, nota):
    valor, err = validar_nota(nota)
    if err:
        return error(err)
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    c, err = buscar_componente(con, m, componente)
    if err:
        return error(err)
    previa = con.execute("SELECT nota FROM notas WHERE componente_id = ?", (c["id"],)).fetchone()
    if not previa:
        return error(f"{c['nombre']} de {m['nombre']} todavía no tiene nota; para ponerla se usa registrar_nota.")
    con.execute("UPDATE notas SET nota = ?, registrada = ? WHERE componente_id = ?",
                (valor, datetime.now().isoformat(timespec="seconds"), c["id"]))
    anotar(con, "corregir nota", m["nombre"], c["nombre"], f"{previa['nota']:g}", f"{valor:g}")
    con.commit()
    return {"ok": True, "materia": m["nombre"], "componente": c["nombre"], "nota_anterior": previa["nota"], "nota_nueva": valor}


def consultar_notas(con, materia):
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    componentes, peso_evaluado, _, _ = detalle_materia(con, m)
    return {"ok": True, "materia": m["nombre"], "nota_minima": m["nota_minima"],
            **({"meta": m["meta"]} if m["meta"] is not None else {}),
            "componentes": [{**c, "nota": c["nota"] if c["nota"] is not None else "pendiente"} for c in componentes],
            "porcentaje_evaluado": peso_evaluado}


def calcular_promedio(con, materia):
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    _, peso_evaluado, puntos, promedio = detalle_materia(con, m)
    if promedio is None:
        return {"ok": True, "materia": m["nombre"], "promedio_actual": None, "mensaje": "La materia todavía no tiene notas."}
    estado = "en curso"
    if peso_evaluado >= 100:
        estado = "aprobada" if puntos >= m["nota_minima"] else "reprobada"
    return {"ok": True, "materia": m["nombre"], "promedio_actual": redondear(promedio),
            "porcentaje_evaluado": peso_evaluado, "puntos_acumulados": redondear(puntos),
            "nota_minima": m["nota_minima"], **({"meta": m["meta"]} if m["meta"] is not None else {}), "estado": estado}


def nota_necesaria_para_aprobar(con, materia, nota_objetivo=None):
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    objetivo = m["nota_minima"]
    if nota_objetivo is not None:
        objetivo, err = validar_nota(nota_objetivo, "nota objetivo")
        if err:
            return error(err)
    componentes, peso_evaluado, puntos, _ = detalle_materia(con, m)
    pendientes = [c for c in componentes if c["nota"] is None]
    peso_pendiente = 100 - peso_evaluado
    base = {"ok": True, "materia": m["nombre"], "nota_objetivo": objetivo, "puntos_acumulados": redondear(puntos)}
    if not pendientes:
        return {**base, "componentes_pendientes": [], "nota_final": redondear(puntos), "alcanzable": puntos >= objetivo,
                "mensaje": f"Ya no quedan evaluaciones: la nota final es {redondear(puntos):.2f}."}
    necesaria = (objetivo - puntos) * 100 / peso_pendiente
    if necesaria <= 0:
        mensaje = f"Ya tiene asegurado el {objetivo:g} aunque saque 0 en lo que falta."
    elif necesaria > 10:
        mensaje = f"No es posible: necesitaría {redondear(necesaria):.2f} y la nota máxima es 10."
    else:
        mensaje = f"Necesita {redondear(necesaria):.2f} en promedio en: " + ", ".join(c["componente"] for c in pendientes) + "."
    return {**base, "componentes_pendientes": [{"componente": c["componente"], "peso": c["peso"]} for c in pendientes],
            "nota_necesaria": redondear(max(necesaria, 0)), "alcanzable": necesaria <= 10, "mensaje": mensaje}


def simular_nota(con, materia, notas):
    """Calcula cómo quedaría la materia con notas supuestas, sin guardar nada."""
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    if not isinstance(notas, list) or not notas:
        return error("Hay que indicar al menos una nota supuesta, por ejemplo [{'componente': 'Examen final', 'nota': 9}].")
    supuestas = {}
    for n in notas:
        try:
            nombre, valor = n["componente"], n["nota"]
        except (KeyError, TypeError):
            return error("Cada nota supuesta necesita 'componente' y 'nota'.")
        c, err = buscar_componente(con, m, nombre)
        if err:
            return error(err)
        valor, err = validar_nota(valor)
        if err:
            return error(err)
        supuestas[c["nombre"]] = valor
    componentes, _, _, _ = detalle_materia(con, m)
    peso, puntos, detalle = 0, 0.0, []
    for c in componentes:
        nota = supuestas.get(c["componente"], c["nota"])
        detalle.append({"componente": c["componente"], "peso": c["peso"],
                        "nota": nota if nota is not None else "pendiente", "supuesta": c["componente"] in supuestas})
        if nota is not None:
            peso += c["peso"]
            puntos += nota * c["peso"] / 100
    completa = peso >= 100
    return {"ok": True, "materia": m["nombre"], "guardado": False, "detalle": detalle, "nota_minima": m["nota_minima"],
            "nota_final": redondear(puntos) if completa else None,
            "aprobaria": (puntos >= m["nota_minima"]) if completa else None,
            "promedio_con_supuestos": redondear(puntos * 100 / peso) if peso else None,
            "mensaje": "Es una simulación: no se guardó ninguna nota."}


def alertas_de_riesgo(con):
    alertas, sin_notas = [], []
    for m in con.execute("SELECT * FROM materias ORDER BY nombre").fetchall():
        componentes, peso_evaluado, puntos, promedio = detalle_materia(con, m)
        if promedio is None:
            sin_notas.append(m["nombre"])
            continue
        peso_pendiente = 100 - peso_evaluado
        necesaria = (m["nota_minima"] - puntos) * 100 / peso_pendiente if peso_pendiente else None
        if (necesaria is None and puntos < m["nota_minima"]) or (necesaria is not None and necesaria > 10):
            riesgo = "alto"       # ya no puede llegar a la nota mínima
        elif promedio < m["nota_minima"]:
            riesgo = "medio"      # va por debajo, pero todavía puede recuperar
        else:
            riesgo = "bajo"
        alertas.append({"materia": m["nombre"], "riesgo": riesgo, "promedio_actual": redondear(promedio),
                        "nota_minima": m["nota_minima"],
                        "nota_necesaria": redondear(max(necesaria, 0)) if necesaria is not None else None})
    alertas.sort(key=lambda a: ["alto", "medio", "bajo"].index(a["riesgo"]))
    return {"ok": True, "alertas": alertas, "materias_sin_notas": sin_notas,
            "regla": "alto: ya no alcanza la nota mínima; medio: promedio actual bajo la mínima; bajo: promedio igual o mayor a la mínima"}


def reporte_por_parcial(con, parcial):
    buscado = normalizar(parcial)
    filas = con.execute("""SELECT m.nombre AS materia, c.nombre AS componente, c.peso, n.nota FROM componentes c
                           JOIN materias m ON m.id = c.materia_id LEFT JOIN notas n ON n.componente_id = c.id
                           WHERE c.clave = ? ORDER BY m.nombre""", (buscado,)).fetchall()
    if not filas:
        nombres = sorted({f["nombre"] for f in con.execute("SELECT nombre FROM componentes").fetchall()})
        return error(f"Ninguna materia tiene el componente '{parcial}'. Componentes que existen: {', '.join(nombres) or 'ninguno'}.")
    detalle = [{"materia": f["materia"], "componente": f["componente"], "peso": f["peso"],
                "nota": f["nota"] if f["nota"] is not None else "pendiente"} for f in filas]
    notas = [f["nota"] for f in filas if f["nota"] is not None]
    return {"ok": True, "parcial": filas[0]["componente"], "detalle": detalle,
            "promedio_del_parcial": redondear(sum(notas) / len(notas)) if notas else None}


# ---------------------------------------------------------------- herramientas nuevas (versión 2)
def fecha_larga(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def leer_fecha(texto):
    try:
        return datetime.strptime(str(texto).strip(), "%Y-%m-%d").date(), None
    except ValueError:
        return None, f"La fecha '{texto}' no es válida: debe existir y escribirse como AAAA-MM-DD, por ejemplo 2027-01-20."


def es_si(valor):
    return valor is True or str(valor).strip().lower() in ("true", "1", "si", "sí", "yes")


def filas_resumen(con):
    """Promedio actual y porcentaje evaluado de cada materia (para el gráfico resumen, el panel y la exportación)."""
    filas = []
    for m in con.execute("SELECT * FROM materias ORDER BY nombre").fetchall():
        _, peso, _, promedio = detalle_materia(con, m)
        filas.append({"materia": m["nombre"], "promedio": redondear(promedio) if promedio is not None else None,
                      "minima": m["nota_minima"], "evaluado": peso})
    return filas


def graficar_notas(con, tipo="resumen", materia=None):
    tipo = normalizar(tipo or "resumen")
    if tipo not in ("materia", "resumen"):
        return error("El tipo de gráfico debe ser 'materia' (una materia) o 'resumen' (todas las materias).")
    if tipo == "materia":
        if not materia:
            return error("Para graficar una materia hay que decir cuál.")
        m, err = buscar_materia(con, materia)
        if err:
            return error(err)
        componentes, peso, _, promedio = detalle_materia(con, m)
        falta = nota_necesaria_para_aprobar(con, m["nombre"])
        necesaria = falta.get("nota_necesaria")
        visible = necesaria if necesaria is not None and 0 < necesaria <= 10 else None
        fig = graficos.grafico_materia(m["nombre"], m["nota_minima"], m["meta"], componentes, promedio, peso, visible)
        ruta = graficos.guardar(fig, CARPETA_GRAFICOS, f"materia {m['clave']}")
        return {"ok": True, "tipo": "materia", "materia": m["nombre"], "archivo": str(ruta), "en_pantalla": "La interfaz ya le muestra este gráfico al usuario: no ofrezcas enviarlo.",
                "muestra": "Barras con la nota de cada componente y línea punteada en la nota mínima"
                           + (" y en la meta" if m["meta"] is not None else "") + ".",
                "notas": [f"{c['componente']}: {c['nota']:.2f}" for c in componentes if c["nota"] is not None],
                "pendientes": [c["componente"] for c in componentes if c["nota"] is None],
                "promedio_actual": redondear(promedio) if promedio is not None else None,
                "nota_necesaria_en_pendientes": necesaria}
    filas = filas_resumen(con)
    if not filas:
        return error("Todavía no hay materias para graficar.")
    ruta = graficos.guardar(graficos.grafico_resumen(filas), CARPETA_GRAFICOS, "resumen")
    return {"ok": True, "tipo": "resumen", "archivo": str(ruta), "en_pantalla": "La interfaz ya le muestra este gráfico al usuario: no ofrezcas enviarlo.",
            "muestra": "Barras con el promedio actual de cada materia y línea punteada en la nota mínima.",
            "materias": [{"materia": f["materia"], "promedio_actual": f["promedio"], "porcentaje_evaluado": f["evaluado"]}
                         for f in filas]}


def ver_historial(con, materia=None, limite=10):
    try:
        limite = max(1, min(int(limite), 50))
    except (TypeError, ValueError):
        return error("El límite debe ser un número entero.")
    condicion, params = "", []
    if materia:
        m, err = buscar_materia(con, materia)
        nombre = m["nombre"] if m else None
        if not m:       # también sirve para materias que ya se borraron
            nombres = [f["materia"] for f in con.execute("SELECT DISTINCT materia FROM historial")]
            iguales = [n for n in nombres if normalizar(n) == normalizar(materia)]
            if not iguales:
                return error(err)
            nombre = iguales[0]
        condicion, params = " WHERE materia = ?", [nombre]
    total = con.execute("SELECT COUNT(*) FROM historial" + condicion, params).fetchone()[0]
    filas = con.execute("SELECT * FROM historial" + condicion + " ORDER BY id DESC LIMIT ?", params + [limite]).fetchall()
    cambios = [{k: f[k] for k in ("fecha", "accion", "materia", "componente", "antes", "despues") if f[k] is not None}
               for f in filas]
    return {"ok": True, "total": total, "mostrados": len(cambios), "cambios": cambios}


def eliminar_nota(con, materia, componente, confirmado=False):
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    c, err = buscar_componente(con, m, componente)
    if err:
        return error(err)
    previa = con.execute("SELECT nota FROM notas WHERE componente_id = ?", (c["id"],)).fetchone()
    if not previa:
        return error(f"{c['nombre']} de {m['nombre']} no tiene nota: no hay nada que borrar.")
    if not es_si(confirmado):
        return {"ok": False, "requiere_confirmacion": True,
                "error": f"Falta confirmación: se borraría la nota {previa['nota']:.2f} de {c['nombre']} de {m['nombre']}. "
                         "Pregunta al usuario y, solo si dice que sí, vuelve a llamar con confirmado=true."}
    con.execute("DELETE FROM notas WHERE componente_id = ?", (c["id"],))
    anotar(con, "borrar nota", m["nombre"], c["nombre"], f"{previa['nota']:g}", None)
    con.commit()
    return {"ok": True, "materia": m["nombre"], "componente": c["nombre"], "nota_borrada": previa["nota"]}


def eliminar_materia(con, materia, confirmado=False):
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    n = con.execute("""SELECT COUNT(*) FROM notas n JOIN componentes c ON c.id = n.componente_id
                       WHERE c.materia_id = ?""", (m["id"],)).fetchone()[0]
    if not es_si(confirmado):
        return {"ok": False, "requiere_confirmacion": True,
                "error": f"Falta confirmación: se borraría la materia {m['nombre']} con sus {n} notas. "
                         "Pregunta al usuario y, solo si dice que sí, vuelve a llamar con confirmado=true."}
    con.execute("DELETE FROM materias WHERE id = ?", (m["id"],))
    anotar(con, "borrar materia", m["nombre"], None, f"{n} notas", None)
    con.commit()
    return {"ok": True, "materia": m["nombre"], "notas_borradas": n}


def agendar_evaluacion(con, materia, componente, fecha):
    dia, err = leer_fecha(fecha)
    if err:
        return error(err)
    hoy = date.today()
    if dia < hoy:
        return error(f"La fecha {dia.isoformat()} ya pasó: hoy es {hoy.isoformat()}.")
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    c, err = buscar_componente(con, m, componente)
    if err:
        return error(err)
    if con.execute("SELECT 1 FROM notas WHERE componente_id = ?", (c["id"],)).fetchone():
        return error(f"{c['nombre']} de {m['nombre']} ya tiene nota: esa evaluación ya se rindió.")
    con.execute("UPDATE componentes SET fecha = ? WHERE id = ?", (dia.isoformat(), c["id"]))
    anotar(con, "agendar", m["nombre"], c["nombre"], c["fecha"], dia.isoformat())
    con.commit()
    return {"ok": True, "materia": m["nombre"], "componente": c["nombre"], "fecha": dia.isoformat(),
            "dia": fecha_larga(dia), "faltan_dias": (dia - hoy).days, "fecha_anterior": c["fecha"]}


def proximas_evaluaciones(con, dias=30):
    try:
        dias = int(dias)
    except (TypeError, ValueError):
        return error("Los días deben ser un número entero, por ejemplo 15.")
    if not 1 <= dias <= 365:
        return error("Los días deben estar entre 1 y 365.")
    hoy = date.today()
    filas = con.execute("""SELECT m.nombre AS materia, c.nombre AS componente, c.peso, c.fecha FROM componentes c
                           JOIN materias m ON m.id = c.materia_id LEFT JOIN notas n ON n.componente_id = c.id
                           WHERE n.id IS NULL AND c.fecha BETWEEN ? AND ? ORDER BY c.fecha, m.nombre""",
                        (hoy.isoformat(), (hoy + timedelta(days=dias)).isoformat())).fetchall()
    evaluaciones = []
    for f in filas:
        d = date.fromisoformat(f["fecha"])
        evaluaciones.append({"materia": f["materia"], "componente": f["componente"], "peso": f["peso"], "fecha": f["fecha"],
                             "dia": fecha_larga(d), "faltan_dias": (d - hoy).days,
                             "nota_necesaria_para_aprobar": nota_necesaria_para_aprobar(con, f["materia"]).get("nota_necesaria")})
    sin_fecha = [f"{f['componente']} de {f['materia']}" for f in con.execute(
        """SELECT m.nombre AS materia, c.nombre AS componente FROM componentes c JOIN materias m ON m.id = c.materia_id
           LEFT JOIN notas n ON n.componente_id = c.id WHERE n.id IS NULL AND c.fecha IS NULL ORDER BY m.nombre, c.orden""")]
    return {"ok": True, "hoy": hoy.isoformat(), "dias": dias, "evaluaciones": evaluaciones, "pendientes_sin_fecha": sin_fecha,
            "nota": "nota_necesaria_para_aprobar es el promedio que necesita en todo lo pendiente de esa materia para llegar a la mínima."}


def fijar_meta(con, materia, nota):
    valor, err = validar_nota(nota, "meta")
    if err:
        return error(err)
    m, err = buscar_materia(con, materia)
    if err:
        return error(err)
    con.execute("UPDATE materias SET meta = ? WHERE id = ?", (valor, m["id"]))
    anotar(con, "meta", m["nombre"], None, None if m["meta"] is None else f"{m['meta']:g}", f"{valor:g}")
    con.commit()
    return {"ok": True, "materia": m["nombre"], "meta": valor, "meta_anterior": m["meta"],
            "para_llegar_a_la_meta": nota_necesaria_para_aprobar(con, m["nombre"], valor).get("mensaje")}


def promedio_general(con):
    materias, sin_notas, promedios = [], [], []
    for m in con.execute("SELECT * FROM materias ORDER BY nombre").fetchall():
        _, peso, puntos, promedio = detalle_materia(con, m)
        if promedio is None:
            sin_notas.append(m["nombre"])
            continue
        estado = "en curso" if peso < 100 else ("aprobada" if puntos >= m["nota_minima"] else "reprobada")
        promedios.append(promedio)
        materias.append({"materia": m["nombre"], "promedio_actual": redondear(promedio), "porcentaje_evaluado": peso,
                         "estado": estado})
    if not materias:
        return {"ok": True, "promedio_general": None, "materias_sin_notas": sin_notas, "mensaje": "Todavía no hay notas."}
    return {"ok": True, "promedio_general": redondear(sum(promedios) / len(promedios)), "materias": materias,
            "mas_alta": max(materias, key=lambda x: x["promedio_actual"])["materia"],
            "mas_baja": min(materias, key=lambda x: x["promedio_actual"])["materia"], "materias_sin_notas": sin_notas,
            "calculo": "promedio simple de los promedios actuales de las materias con notas"}


def exportar_notas(con, formato="excel"):
    import pandas as pd
    from openpyxl.utils import get_column_letter
    ext = {"excel": "xlsx", "xlsx": "xlsx", "csv": "csv"}.get(normalizar(formato or "excel"))
    if not ext:
        return error("El formato debe ser 'excel' o 'csv'.")
    filas = con.execute("""SELECT m.nombre AS "Materia", c.nombre AS "Componente", c.peso AS "Peso (%)", n.nota AS "Nota",
                           c.fecha AS "Fecha de evaluación", m.nota_minima AS "Nota mínima", m.meta AS "Meta"
                           FROM componentes c JOIN materias m ON m.id = c.materia_id
                           LEFT JOIN notas n ON n.componente_id = c.id ORDER BY m.nombre, c.orden""").fetchall()
    if not filas:
        return error("No hay materias para exportar.")
    notas = pd.DataFrame([dict(f) for f in filas])
    resumen = pd.DataFrame([{"Materia": f["materia"], "Promedio actual": f["promedio"], "% evaluado": f["evaluado"],
                             "Nota mínima": f["minima"]} for f in filas_resumen(con)])
    hist = pd.DataFrame([dict(f) for f in con.execute(
        """SELECT fecha AS "Fecha", accion AS "Acción", materia AS "Materia", componente AS "Componente",
                  antes AS "Antes", despues AS "Después" FROM historial ORDER BY id""")])
    CARPETA_EXPORTES.mkdir(parents=True, exist_ok=True)
    ruta = CARPETA_EXPORTES / f"notas_{datetime.now():%Y%m%d_%H%M%S}.{ext}"
    if ext == "csv":
        notas.to_csv(ruta, index=False, encoding="utf-8-sig")
        hojas = ["Notas"]
    else:
        hojas = ["Notas", "Resumen", "Historial"]
        with pd.ExcelWriter(ruta, engine="openpyxl") as w:
            for nombre_hoja, df in zip(hojas, (notas, resumen, hist)):
                df.to_excel(w, sheet_name=nombre_hoja, index=False)
                for k, col in enumerate(df.columns, 1):
                    largo = max([len(str(col))] + [len(str(v)) for v in df[col].tolist()])
                    w.sheets[nombre_hoja].column_dimensions[get_column_letter(k)].width = min(largo + 2, 45)
    return {"ok": True, "archivo": str(ruta), "formato": ext, "filas": len(notas), "hojas": hojas,
            "en_pantalla": "La interfaz ya le muestra al usuario un botón para descargar el archivo: no ofrezcas enviarlo."}


# ---------------------------------------------------------------- descripción para el modelo
def _herramienta(nombre, descripcion, propiedades=None, requeridos=()):
    return {"type": "function", "function": {
        "name": nombre, "description": descripcion,
        "parameters": {"type": "object", "properties": propiedades or {}, "required": list(requeridos)}}}


MATERIA = {"type": "string", "description": "Nombre de la materia, por ejemplo 'Base de Datos II'. Se aceptan siglas como 'IA'."}
COMPONENTE = {"type": "string", "description": "Nombre del componente tal como está en la materia: 'Parcial 1', 'Examen final', 'Proyecto'..."}
NOTA = {"type": "number", "description": "Nota de 0 a 10."}

ESQUEMAS = [
    _herramienta("listar_materias", "Lista las materias registradas con su nota mínima y sus componentes con el peso de cada uno."),
    _herramienta("configurar_materia",
                 "Crea una materia nueva con sus componentes y pesos en porcentaje (deben sumar 100). "
                 "Usar solo cuando el usuario da la materia y todos sus pesos.",
                 {"materia": MATERIA,
                  "componentes": {"type": "array", "description": "Lista de componentes con nombre y peso en porcentaje.",
                                  "items": {"type": "object", "properties": {"nombre": {"type": "string"}, "peso": {"type": "number"}},
                                            "required": ["nombre", "peso"]}},
                  "nota_minima": {"type": "number", "description": "Nota para aprobar, de 0 a 10. Si el usuario no la dice, no enviar (vale 7)."}},
                 ["materia", "componentes"]),
    _herramienta("registrar_nota", "Guarda la nota de un componente que todavía no tiene nota.",
                 {"materia": MATERIA, "componente": COMPONENTE, "nota": NOTA}, ["materia", "componente", "nota"]),
    _herramienta("corregir_nota", "Cambia una nota que ya estaba registrada.",
                 {"materia": MATERIA, "componente": COMPONENTE, "nota": NOTA}, ["materia", "componente", "nota"]),
    _herramienta("consultar_notas", "Muestra el detalle de una materia: cada componente con su peso y su nota o 'pendiente'. No calcula promedios.",
                 {"materia": MATERIA}, ["materia"]),
    _herramienta("calcular_promedio", "Calcula el promedio ponderado actual de una materia y su estado. Es la herramienta para '¿cuál es mi promedio?' o '¿cómo voy?'.",
                 {"materia": MATERIA}, ["materia"]),
    _herramienta("nota_necesaria_para_aprobar",
                 "Calcula qué nota promedio necesita el estudiante en los componentes pendientes para llegar a una nota objetivo, según los pesos.",
                 {"materia": MATERIA,
                  "nota_objetivo": {"type": "number", "description": "Nota final que quiere alcanzar (0 a 10). Si no la dice, no enviar: se usa la nota mínima."}},
                 ["materia"]),
    _herramienta("simular_nota",
                 "Calcula cómo quedaría una materia con notas supuestas ('¿y si saco 9 en el final?'). No guarda nada.",
                 {"materia": MATERIA,
                  "notas": {"type": "array", "description": "Notas supuestas, una por componente.",
                            "items": {"type": "object", "properties": {"componente": {"type": "string"}, "nota": {"type": "number"}},
                                      "required": ["componente", "nota"]}}},
                 ["materia", "notas"]),
    _herramienta("alertas_de_riesgo", "Revisa todas las materias y dice en cuáles el estudiante está en riesgo de no aprobar."),
    _herramienta("reporte_por_parcial", "Muestra la nota de un mismo componente (por ejemplo 'Parcial 1') en todas las materias que lo tienen.",
                 {"parcial": {"type": "string", "description": "Nombre del componente, por ejemplo 'Parcial 1'."}}, ["parcial"]),
    _herramienta("graficar_notas",
                 "Crea un gráfico (imagen) de las notas. tipo='materia': la nota de cada componente de una materia, con la "
                 "nota mínima y la meta. tipo='resumen': el promedio actual de todas las materias. Usar cuando pidan un "
                 "gráfico, 'muéstrame' o 'cómo voy' de forma visual.",
                 {"tipo": {"type": "string", "enum": ["materia", "resumen"], "description": "'materia' o 'resumen'."},
                  "materia": {**MATERIA, "description": "Solo para tipo='materia'."}},
                 ["tipo"]),
    _herramienta("ver_historial",
                 "Muestra el historial de cambios guardados (notas registradas, corregidas o borradas, materias creadas, "
                 "fechas agendadas y metas), del más reciente al más antiguo.",
                 {"materia": {**MATERIA, "description": "Opcional: solo los cambios de esa materia."},
                  "limite": {"type": "integer", "description": "Cuántos cambios mostrar (1 a 50). Por defecto 10."}}),
    _herramienta("eliminar_nota",
                 "Borra la nota de un componente. No se puede deshacer: primero hay que preguntar al usuario y enviar "
                 "confirmado=true solo después de que diga que sí.",
                 {"materia": MATERIA, "componente": COMPONENTE,
                  "confirmado": {"type": "boolean", "description": "true solo si el usuario ya confirmó el borrado."}},
                 ["materia", "componente"]),
    _herramienta("eliminar_materia",
                 "Borra una materia con todos sus componentes y notas. No se puede deshacer: primero hay que preguntar al "
                 "usuario y enviar confirmado=true solo después de que diga que sí.",
                 {"materia": MATERIA,
                  "confirmado": {"type": "boolean", "description": "true solo si el usuario ya confirmó el borrado."}},
                 ["materia"]),
    _herramienta("agendar_evaluacion",
                 "Guarda la fecha de una evaluación que todavía no tiene nota, por ejemplo el Examen final el 2027-01-20.",
                 {"materia": MATERIA, "componente": COMPONENTE,
                  "fecha": {"type": "string", "description": "Fecha en formato AAAA-MM-DD."}},
                 ["materia", "componente", "fecha"]),
    _herramienta("proximas_evaluaciones",
                 "Lista las evaluaciones pendientes con fecha dentro de los próximos días, de la más cercana a la más "
                 "lejana, con cuántos días faltan y cuánto necesita en lo pendiente para aprobar.",
                 {"dias": {"type": "integer", "description": "Cuántos días hacia adelante revisar (1 a 365). Por defecto 30."}}),
    _herramienta("fijar_meta",
                 "Guarda la nota final que el estudiante quiere alcanzar en una materia (su meta) y dice cuánto necesita para llegar.",
                 {"materia": MATERIA, "nota": {"type": "number", "description": "Meta de 0 a 10."}},
                 ["materia", "nota"]),
    _herramienta("promedio_general",
                 "Calcula el promedio general: el promedio simple de los promedios actuales de todas las materias con notas."),
    _herramienta("exportar_notas",
                 "Exporta todas las notas a un archivo para descargar: 'excel' (hojas de notas, resumen e historial) o 'csv'.",
                 {"formato": {"type": "string", "enum": ["excel", "csv"], "description": "Por defecto 'excel'."}}),
]

FUNCIONES = {"listar_materias": listar_materias, "configurar_materia": configurar_materia, "registrar_nota": registrar_nota,
             "corregir_nota": corregir_nota, "consultar_notas": consultar_notas, "calcular_promedio": calcular_promedio,
             "nota_necesaria_para_aprobar": nota_necesaria_para_aprobar, "simular_nota": simular_nota,
             "alertas_de_riesgo": alertas_de_riesgo,
             "reporte_por_parcial": reporte_por_parcial, "graficar_notas": graficar_notas, "ver_historial": ver_historial,
             "eliminar_nota": eliminar_nota, "eliminar_materia": eliminar_materia,
             "agendar_evaluacion": agendar_evaluacion, "proximas_evaluaciones": proximas_evaluaciones,
             "fijar_meta": fijar_meta, "promedio_general": promedio_general, "exportar_notas": exportar_notas}
# herramientas que modifican los datos del estudiante
ESCRITURA = {"configurar_materia", "registrar_nota", "corregir_nota", "eliminar_nota", "eliminar_materia",
             "agendar_evaluacion", "fijar_meta"}
ARCHIVOS = {"graficar_notas", "exportar_notas"}       # herramientas que generan un archivo (gráfico o exportación)


def ejecutar(con, nombre, argumentos_json):
    """Ejecuta la herramienta que pidió el modelo. Los errores también vuelven al modelo como texto."""
    if nombre not in FUNCIONES:
        return error(f"La herramienta '{nombre}' no existe.")
    try:
        argumentos = json.loads(argumentos_json or "{}")
    except json.JSONDecodeError:
        return error("Los argumentos no son un JSON válido.")
    if not isinstance(argumentos, dict):
        return error("Los argumentos deben ser un objeto JSON.")
    try:
        return FUNCIONES[nombre](con, **argumentos)
    except TypeError as e:
        return error(f"Argumentos incorrectos para {nombre}: {e}")
    except Exception as e:      # cualquier otra falla vuelve al modelo como error, sin tumbar la aplicación
        return error(f"La herramienta {nombre} falló: {type(e).__name__}: {e}")
