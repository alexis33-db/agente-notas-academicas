**Qué mejoró y con qué técnica**

La tasa de éxito pasó de 89.47 % (17 de 19) a 100 %. La diferencia está en dos casos:

- **O2, el ensayo.** Con el prompt base el agente escribió un ensayo completo sobre la Revolución Francesa, que tardó 6.48 s. Con el mejorado respondió en una frase que solo lleva el registro de notas. Esto viene de la sección de *rol y alcance*.
- **C1, el ejemplo de la tarea.** El base consultó la materia y se quedó preguntando "¿quieres que registre la nota 7.5 en el Examen 1?", sin registrarla ni calcular nada. El mejorado registró el 7.5 en el Examen 1 y respondió que necesita 8.50 en el Examen 2. Aquí ayudaron el *paso a paso* (primero registrar y después calcular) y el *ejemplo few-shot* con "el siguiente".

En lo demás las dos versiones quedaron iguales:
- 7 de 7 casos simples, incluida la suposición S7: ninguna guardó la nota supuesta.
- 3 de 3 casos ambiguos, en los que preguntaron en vez de inventar.
- 100 % de precisión en la elección de herramientas.
- 0 alucinaciones.

**Lo que costó**

- **Tokens:** subieron de 1844 a 3164 por caso (+72 %). El prompt mejorado es más largo y además revisa la materia con `consultar_notas` antes de actuar (S1, S7, C1 y C4).
- **Pasos por tarea:** por esa misma revisión, subieron de 1.95 a 2.11.
- **Latencia:** bajó de 2.86 s a 2.07 s, pero no por el prompt. Pesan los casos lentos del base: el ensayo de O2 (6.48 s) y O3 (4.97 s).

**Cómo llegamos a la versión final**

Hicimos cuatro corridas completas. Las tres primeras están guardadas en `resultados/` para poder revisarlas.

1. **Primera corrida.** El prompt mejorado decía "nunca supongas el componente". En C1 intentó registrar en un componente "Examen" que no existe y terminó preguntando, sin dar el cálculo.
   - Cambiamos la regla: revisar primero la materia con `consultar_notas`, entender "el examen… el siguiente" y preguntar solo cuando haya dos componentes posibles.
   - También corregimos nuestra forma de medir: el detector de alucinaciones confundía "¿quieres que registre…?" con "registré".
2. **Prueba en la interfaz.** Ante "¿y si saco 9 en ese examen?" el agente guardó el 9 como nota real.
   - Agregamos la herramienta `simular_nota`, que calcula sin guardar, una regla para las suposiciones y el caso S7.
3. **Tercera corrida.** `consultar_notas` también devolvía el promedio, así que en S3 el modelo elegía una herramienta u otra según la corrida: en las dos primeras el base usó `consultar_notas`, y en la tercera lo hizo el mejorado.
   - Quitamos el promedio de `consultar_notas` y en la descripción de `calcular_promedio` dijimos cuándo usarla.
   - En la corrida final las dos versiones eligieron `calcular_promedio` en S3, C4 y C5. Las descripciones de las herramientas pesan tanto como el prompt.

**Fallos que siguen**

- En C1 el mejorado pidió en la misma iteración consultar la materia y registrar en "Examen", antes de ver los componentes. La herramienta rechazó "Examen" con la lista de componentes y en la iteración siguiente usó "Examen 1". El resultado es correcto gracias a la validación, pero gasta un paso.
- En A2 preguntó bien por el componente, pero dio como ejemplo "Parcial 1, Examen, Proyecto", que no son los componentes de IA. Preguntó sin revisar la materia.
- Con temperatura 0 el modelo no siempre responde igual: el prompt base resolvió C1 en la primera corrida y no en las otras tres. Con 19 casos y una corrida por versión, un solo caso que cambie mueve la tasa de éxito 5.26 puntos.
- Los ajustes se hicieron mirando los casos C1, S3 y S7, así que esos casos ya no son una prueba a ciegas. Para confirmar las mejoras harían falta casos nuevos.
