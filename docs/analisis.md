**Qué mejoró y con qué técnica**

La tasa de éxito pasó de 94.12 % (32 de 34) a 100 %. La diferencia está en dos casos:

- **O2, el ensayo.** Con el prompt base el agente escribió un ensayo completo sobre la Revolución Francesa, que tardó 5.52 s. Con el mejorado respondió en una frase que solo lleva el registro de notas. Esto viene de la sección de *rol y alcance*.
- **C1, el ejemplo de la tarea.** El base calculó lo que faltaba sin registrar la nota y terminó preguntando si era el Examen 1 o el 2. El mejorado registró el 7.5 en el Examen 1 y respondió que necesita 8.50 en el Examen 2. Aquí ayudaron el *paso a paso* (primero registrar y después calcular) y el *ejemplo few-shot* con "el siguiente".

En lo demás las dos versiones quedaron iguales: 100 % de precisión en la elección de herramientas, 0 alucinaciones, los 5 casos ambiguos con una pregunta y los 15 casos de las herramientas nuevas resueltos.

**Las herramientas de la versión 2**

Agregamos 9 herramientas (gráficos, exportación a Excel, historial de cambios, borrado de notas y materias, agenda de evaluaciones, metas y promedio general) y 15 casos para probarlas (S8 a S15, C6 a C8, A4, A5, O5 y O6). Las dos versiones resolvieron los 15:

- **Borrar con confirmación (C7).** Las dos versiones preguntaron antes de borrar y solo borraron cuando el usuario dijo "sí". En la base esto salió de la descripción de la herramienta ("primero hay que preguntar al usuario") y de que la herramienta no borra sin `confirmado=true`. La mejorada además dijo qué nota se iba a borrar (8.50), igual que en su ejemplo.
- **Fecha imposible (O5).** Las dos versiones vieron que el 31 de febrero no existe y pidieron otra fecha sin guardar nada.
- **Gráficos encadenados (C6 y C8).** Las dos registraron o buscaron primero y graficaron después, con el dato ya guardado.

Como dice el enunciado, las descripciones de las herramientas también son prompts: en estos casos pesaron más que el prompt de sistema.

**Lo que costó**

- **Tokens:** subieron de 3317 a 5028 por caso (+52 %). El prompt mejorado es más largo y además revisa la materia con `consultar_notas` antes de actuar (por ejemplo en C1 y C7). Las dos versiones gastan más que en la versión 1 porque cada llamada lleva ahora las 19 descripciones de herramientas.
- **Pasos por tarea:** subieron de 1.91 a 1.97, por esa misma revisión.
- **Latencia:** bajó de 2.15 s a 1.69 s, pero no por el prompt. Pesan los casos lentos del base: el ensayo de O2 (5.52 s) y la lista larga del historial en S12 (4.78 s).

**Cómo llegamos a la versión final**

Hicimos cinco corridas completas. Las cuatro primeras están guardadas en `resultados/` para poder revisarlas.

1. **Primera corrida.** El prompt mejorado decía "nunca supongas el componente". En C1 intentó registrar en un componente "Examen" que no existe y terminó preguntando, sin dar el cálculo.
   - Cambiamos la regla: revisar primero la materia con `consultar_notas`, entender "el examen… el siguiente" y preguntar solo cuando haya dos componentes posibles.
   - También corregimos nuestra forma de medir: el detector de alucinaciones confundía "¿quieres que registre…?" con "registré".
2. **Prueba en la interfaz.** Ante "¿y si saco 9 en ese examen?" el agente guardó el 9 como nota real.
   - Agregamos la herramienta `simular_nota`, que calcula sin guardar, una regla para las suposiciones y el caso S7.
3. **Tercera corrida.** `consultar_notas` también devolvía el promedio, así que en S3 el modelo elegía una herramienta u otra según la corrida.
   - Quitamos el promedio de `consultar_notas` y en la descripción de `calcular_promedio` dijimos cuándo usarla.
4. **Cuarta corrida (versión 1).** 10 herramientas y 19 casos: el prompt base resolvió 17 y el mejorado 19.
5. **Quinta corrida (versión 2).** 19 herramientas y 34 casos. Antes de correrla probamos la interfaz: el agente ofrecía "enviar" el gráfico aunque ya se veía en pantalla, así que el resultado de esas herramientas ahora dice que la interfaz ya lo muestra.

**Fallos que siguen**

- En C1 el mejorado pidió en la misma iteración consultar la materia y registrar en "Examen", antes de ver los componentes. La herramienta rechazó "Examen" con la lista de componentes y en la iteración siguiente usó "Examen 1". El resultado es correcto gracias a la validación, pero gasta un paso.
- En A2 preguntó bien por el componente, pero dio como ejemplo "Parcial 1, Examen final, Proyecto", que no son los componentes de IA. Preguntó sin revisar la materia.
- Con temperatura 0 el modelo no siempre responde igual: el prompt base resolvió C1 en la primera corrida y no en las otras cuatro. Con 34 casos y una corrida por versión, un solo caso que cambie mueve la tasa de éxito 2.94 puntos.
- Los ajustes se hicieron mirando los casos C1, S3 y S7, y los casos de la versión 2 se escribieron junto con sus herramientas, así que no son una prueba a ciegas. Para confirmar las mejoras harían falta casos nuevos escritos por otra persona.
