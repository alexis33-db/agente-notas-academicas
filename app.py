"""Interfaz del agente en Streamlit. Ejecutar con:  streamlit run app.py
A la izquierda la conversación (con gráficos, descargas y la traza de cada respuesta); a la derecha el panel con
las materias, la agenda de evaluaciones y el registro de cambios, que se actualiza después de cada respuesta."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import graficos
import herramientas as h
from agente import RUTA_TRAZA, Agente
from base_datos import conectar
from cliente_llm import ClienteLLM, ErrorLLM
from prompts import PROMPTS

st.set_page_config(page_title="Agente de notas académicas", layout="wide")

EJEMPLOS = [
    "Saqué 7.5 en el examen de IA; ¿cuánto necesito en el siguiente para aprobar con 8?",
    "Muéstrame un gráfico de cómo voy en todas mis materias",
    "¿Qué evaluaciones tengo en los próximos 15 días?",
    "¿Cuál es mi promedio general?",
    "Exporta mis notas a Excel",
    "¿Qué cambios se han hecho en mis notas?",
]


@st.cache_resource
def base():
    return conectar()


def nuevo_agente(version):
    return Agente(ClienteLLM(), PROMPTS[version], base(), mostrar=print)    # la traza también sale en la consola


def mostrar_archivos(archivos, clave):
    for k, a in enumerate(archivos):
        ruta = Path(a["ruta"])
        if not ruta.exists():
            continue
        if ruta.suffix == ".png":
            st.image(str(ruta), width="stretch")
        else:
            st.download_button(f"Descargar {ruta.name}", ruta.read_bytes(), file_name=ruta.name, key=f"{clave}-{k}")


def mostrar_traza(r):
    with st.expander(f"Traza: {len(r['pasos'])} herramientas · {r['iteraciones']} iteraciones · "
                     f"{r['tokens']} tokens · {r['segundos']} s"):
        if not r["pasos"]:
            st.caption("No usó herramientas.")
        for i, p in enumerate(r["pasos"], 1):
            st.markdown(f"**{i}. {p['herramienta']}** (iteración {p['iteracion']})")
            st.code(json.dumps(p["argumentos"], ensure_ascii=False, indent=1), language="json")
            st.code(json.dumps(p["resultado"], ensure_ascii=False, indent=1), language="json")


def panel(con):
    materias = [m["nombre"] for m in con.execute("SELECT nombre FROM materias ORDER BY nombre")]
    t_materias, t_agenda, t_registro = st.tabs(["Materias", "Agenda", "Registro"])
    with t_materias:
        if not materias:
            st.caption("Todavía no hay materias. Pídele al agente que cree una.")
        else:
            fig = graficos.grafico_resumen(h.filas_resumen(con))
            st.pyplot(fig, width="stretch")
            plt.close(fig)
            nombre = st.selectbox("Materia", materias)
            d, p = h.consultar_notas(con, nombre), h.calcular_promedio(con, nombre)
            st.dataframe(pd.DataFrame([{"Componente": c["componente"], "Peso": f"{c['peso']:g} %",
                                        "Nota": "pendiente" if c["nota"] == "pendiente" else f"{c['nota']:.2f}",
                                        "Fecha": c.get("fecha", "")} for c in d["componentes"]]),
                         hide_index=True, width="stretch")
            partes = [f"Aprueba con {d['nota_minima']:g}"]
            if d.get("meta") is not None:
                partes.append(f"meta {d['meta']:g}")
            if p.get("promedio_actual") is not None:
                partes.insert(0, f"Promedio actual {p['promedio_actual']:.2f} con el {p['porcentaje_evaluado']:g} % evaluado")
            st.caption(" · ".join(partes))
    with t_agenda:
        r = h.proximas_evaluaciones(con, dias=120)
        if r["evaluaciones"]:
            st.dataframe(pd.DataFrame([{"Fecha": e["fecha"], "Faltan": f"{e['faltan_dias']} días", "Materia": e["materia"],
                                        "Evaluación": e["componente"],
                                        "Necesita": "" if e["nota_necesaria_para_aprobar"] is None
                                        else f"{e['nota_necesaria_para_aprobar']:.2f}"} for e in r["evaluaciones"]]),
                         hide_index=True, width="stretch")
            st.caption("«Necesita» es el promedio que hace falta en lo pendiente de esa materia para aprobar.")
        else:
            st.caption("No hay evaluaciones con fecha en los próximos 120 días.")
        if r["pendientes_sin_fecha"]:
            st.caption("Sin fecha: " + ", ".join(r["pendientes_sin_fecha"]) + ".")
    with t_registro:
        r = h.ver_historial(con, limite=50)
        if r["cambios"]:
            st.dataframe(pd.DataFrame([{"Fecha": c["fecha"].replace("T", " "), "Acción": c["accion"], "Materia": c["materia"],
                                        "Componente": c.get("componente", ""), "Antes": c.get("antes", ""),
                                        "Después": c.get("despues", "")} for c in r["cambios"]]),
                         hide_index=True, width="stretch", height=320)
        else:
            st.caption("Todavía no hay cambios.")
        if RUTA_TRAZA.exists():
            with st.expander("Traza del agente (últimas 40 líneas de logs/traza.log)"):
                lineas = RUTA_TRAZA.read_text(encoding="utf-8").splitlines()[-40:]
                st.code("\n".join(lineas), language=None, wrap_lines=True)


# ---------------------------------------------------------------- barra lateral
with st.sidebar:
    st.header("Configuración")
    version = st.radio("Prompt de sistema", ["mejorado", "base"], horizontal=True)
    if st.button("Nueva conversación", width="stretch"):
        st.session_state.pop("agente", None)
        st.session_state.chat = []
    st.subheader("Prueba con")
    for k, ejemplo in enumerate(EJEMPLOS):
        if st.button(ejemplo, key=f"ejemplo-{k}", width="stretch"):
            st.session_state.pendiente = ejemplo

if st.session_state.get("version") != version:          # al cambiar de prompt empieza otra conversación
    st.session_state.version = version
    st.session_state.pop("agente", None)
    st.session_state.chat = []

try:
    if "agente" not in st.session_state:
        st.session_state.agente = nuevo_agente(version)
except ErrorLLM as e:
    st.error(str(e))
    st.stop()

# ---------------------------------------------------------------- conversación y panel
st.title("Agente de notas académicas")
st.caption("Registra notas, calcula promedios, agenda evaluaciones, grafica y exporta. Cada paso del agente queda en la traza.")
izquierda, derecha = st.columns([1.15, 1], gap="large")

with izquierda:
    caja = st.container(height=620)
    with caja:
        if not st.session_state.get("chat"):
            st.caption("Escribe abajo o elige un ejemplo en la barra lateral.")
        for n, msg in enumerate(st.session_state.get("chat", [])):
            with st.chat_message(msg["rol"]):
                st.markdown(msg["texto"])
                if msg.get("resultado"):
                    mostrar_archivos(msg["resultado"].get("archivos", []), f"msg{n}")
                    mostrar_traza(msg["resultado"])
    texto = st.chat_input("Escribe, por ejemplo: Saqué 7.5 en el examen 1 de IA, ¿cuánto necesito en el siguiente?")

with derecha:
    panel(base())

texto = texto or st.session_state.pop("pendiente", None)
if texto:
    st.session_state.chat.append({"rol": "user", "texto": texto})
    try:
        resultado = st.session_state.agente.preguntar(texto)
        st.session_state.chat.append({"rol": "assistant", "texto": resultado["respuesta"], "resultado": resultado})
    except ErrorLLM as e:
        st.session_state.chat.append({"rol": "assistant", "texto": f"No pude conectarme con el modelo: {e}"})
    st.rerun()
