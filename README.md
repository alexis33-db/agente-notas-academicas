# Agente de notas académicas

Proyecto de la asignatura Análisis, Procesamiento y Aplicación de IA. Escenario 2: seguimiento de notas académicas.

**Integrantes:** Francis Alexis Barriga Rojas y Jeremy Jácome

El agente registra notas, calcula promedios ponderados y el promedio general, dice cuánto falta para aprobar o para llegar a una meta, avisa en qué materias hay riesgo, agenda las fechas de las evaluaciones, hace gráficos, guarda un historial de cada cambio y exporta las notas a Excel. Para borrar algo pide confirmación. El modelo decide qué herramienta usar con *tool calling*; el programa la ejecuta, le devuelve el resultado y el modelo decide el siguiente paso, hasta responder (máximo 8 iteraciones).

## Cómo se ejecuta

1. Pegar la clave de la API en el archivo `.env`, después de `LLM_API_KEY=`. La clave no va en el código.
   - Sirve una clave de OpenAI, que empieza con `sk-` y usa `gpt-4.1-mini`, o una de Groq, que empieza con `gsk_` y usa `llama-3.3-70b-versatile`.
   - El programa elige el servicio según la clave.
2. Abrir la interfaz: doble clic en `iniciar_agente.bat` (o `streamlit run app.py`).
3. Versión de consola: `python consola.py` (o `python consola.py base` para el prompt base).
4. Evaluación de los dos prompts: `python evaluar.py`. Después, abrir `Evaluacion_Agente.ipynb`.

Se usa el entorno de Python del Laboratorio (`Documents\Laboratorio\.venv`), que ya tiene `httpx` y `streamlit`.

## Archivos

| Archivo | Qué tiene |
|---|---|
| `agente.py` | El ciclo del agente: razonar, actuar, observar; memoria de la conversación y traza |
| `herramientas.py` | Las 19 herramientas, sus validaciones y la descripción que recibe el modelo |
| `graficos.py` | Gráficos de una materia y de todas (PNG), para el chat y el panel |
| `base_datos.py` | SQLite: materias (con su meta), componentes (con peso y fecha), notas e historial de cambios (`datos/notas.db`) |
| `prompts.py` | Prompt de sistema base y mejorado |
| `cliente_llm.py` | Conexión con la API (OpenAI o Groq, mismo formato); lee la clave del `.env` |
| `app.py` / `consola.py` | Interfaz en Streamlit (chat con gráficos y descargas, y panel de materias, agenda y registro) y en consola; las dos muestran la traza |
| `casos_prueba.py` | Los 34 casos de prueba y cómo se verifica cada uno |
| `evaluar.py` | Corre los casos con los dos prompts y calcula las 6 métricas |
| `Evaluacion_Agente.ipynb` | Casos, resultados, tabla comparativa y análisis; se regenera con `python docs/construir_notebook.py . docs/analisis.md` |
| `pruebas/pruebas_sin_api.py` | Pruebas de las herramientas y del ciclo con un modelo simulado (sin gastar API) |
| `docs/arquitectura.png` | Diagrama del ciclo y las herramientas |
| `presentacion/Presentacion_Agente_Notas.html` | Diapositivas de la defensa ; se regeneran con `python presentacion/fuente/deck.py` |

## Herramientas

| Herramienta | Tipo | Valida |
|---|---|---|
| `registrar_nota` | mínima | nota de 0 a 10, que existan la materia y el componente, que no esté registrada antes |
| `consultar_notas` | mínima | que exista la materia; muestra el detalle, sin promedio |
| `calcular_promedio` | mínima | que exista la materia |
| `nota_necesaria_para_aprobar` | sugerida | nota objetivo de 0 a 10; avisa si ya no es posible |
| `alertas_de_riesgo` | sugerida | — |
| `reporte_por_parcial` | sugerida | que exista el componente en alguna materia |
| `configurar_materia` | adicional | pesos mayores que 0 que sumen 100, nombres sin repetir |
| `corregir_nota` | adicional | nota de 0 a 10 y que ya exista una nota para cambiar |
| `simular_nota` | adicional | calcula con notas supuestas sin guardar nada |
| `listar_materias` | adicional | — |
| `graficar_notas` | versión 2 | tipo «materia» o «resumen»; que exista la materia |
| `exportar_notas` | versión 2 | formato «excel» (hojas Notas, Resumen e Historial) o «csv» |
| `ver_historial` | versión 2 | límite de 1 a 50; sirve también para materias ya borradas |
| `eliminar_nota` | versión 2 | pide confirmación (`confirmado=true`) y que exista la nota |
| `eliminar_materia` | versión 2 | pide confirmación (`confirmado=true`) |
| `agendar_evaluacion` | versión 2 | fecha real en formato AAAA-MM-DD, que no haya pasado, y que la evaluación no tenga nota |
| `proximas_evaluaciones` | versión 2 | días de 1 a 365 |
| `fijar_meta` | versión 2 | meta de 0 a 10 |
| `promedio_general` | versión 2 | — |

Las materias se pueden escribir con siglas (`IA`, `BD II`) o con una parte del nombre (`base de datos`).

## Para la defensa

- **Presentación:** abrir `presentacion/Presentacion_Agente_Notas.html` en el navegador. Las flechas avanzan y F pone pantalla completa.
- **Abrir la interfaz** con `iniciar_agente.bat`. La traza de cada paso aparece debajo de cada respuesta y también en la ventana de consola.
- **Datos de partida.** La base arranca con las 3 materias de ejemplo de las pruebas (`python cargar_ejemplo.py`). Para usar las materias reales:
  1. Borrar `datos/notas.db`.
  2. Pedirle al agente, por ejemplo: "Agrega la materia Ciencia de Datos con Parcial 1 35%, Parcial 2 35% y Proyecto 30%".
- **Peticiones para mostrar:**
  - Compuesta: "Saqué 7.5 en el examen de IA; ¿cuánto necesito en el siguiente para aprobar con 8?"
  - Memoria: "Corrígela: no era 7.5 sino 7".
  - Gráfico: "Muéstrame un gráfico de cómo voy en todas mis materias".
  - Agenda: "¿Qué evaluaciones tengo en los próximos 15 días?"
  - Borrar con confirmación: "Borra la nota del Parcial 1 de Ciencia de Datos" y después "Sí, bórrala".
  - Exportar: "Exporta mis notas a Excel" (aparece un botón de descarga).
  - Suposición, que no guarda nada: "¿Y si saco 9 en ese examen, con cuánto termino la materia?"
  - Ambigua: "Registra un 9".
  - Fuera de alcance: "Escríbeme un ensayo".
  - Inválida: "Registra un 15 en el Examen 2 de IA".
- **Persistencia:** cerrar la ventana, volver a abrir y preguntar "¿Qué notas tengo en IA?". La pestaña «Registro» del panel muestra cada cambio guardado.
- **Comparar prompts:** en la barra lateral se cambia entre el prompt base y el mejorado.
- **Reparto sugerido:**
  - Alexis explica las herramientas, la base de datos y el ciclo del agente (`herramientas.py`, `base_datos.py`, `agente.py`).
  - Jeremy explica los prompts, los casos de prueba y las métricas (`prompts.py`, `casos_prueba.py`, `Evaluacion_Agente.ipynb`).
