"""Ciclo del agente: el modelo razona, elige una herramienta, el programa la ejecuta, el modelo observa el
resultado y decide el siguiente paso, hasta responder o llegar al límite de iteraciones."""
import json
import time
from datetime import date, datetime
from pathlib import Path

import herramientas

RUTA_TRAZA = Path(__file__).parent / "logs" / "traza.log"


def contexto_fecha(hoy=None):
    """Los dos prompts reciben la fecha de hoy para entender 'el viernes' o 'el 20 de enero'."""
    hoy = hoy or date.today()
    return f"\n\nFecha de hoy: {herramientas.fecha_larga(hoy)} ({hoy.isoformat()})."


class Agente:
    def __init__(self, cliente, prompt_sistema, con, max_iteraciones=8, mostrar=print, ruta_traza=RUTA_TRAZA):
        self.cliente = cliente
        self.prompt_sistema = prompt_sistema
        self.con = con
        self.max_iteraciones = max_iteraciones
        self.mostrar = mostrar            # función para la traza en consola (None = no mostrar)
        self.ruta_traza = ruta_traza      # archivo de log (None = no guardar)
        self.reiniciar()

    def reiniciar(self):
        """Empieza una conversación nueva. Los datos siguen guardados en la base."""
        self.mensajes = [{"role": "system", "content": self.prompt_sistema + contexto_fecha()}]

    def _traza(self, texto):
        linea = f"{datetime.now():%Y-%m-%d %H:%M:%S} | {texto}"
        if self.mostrar:
            self.mostrar(linea)
        if self.ruta_traza:
            Path(self.ruta_traza).parent.mkdir(parents=True, exist_ok=True)
            with open(self.ruta_traza, "a", encoding="utf-8") as f:
                f.write(linea + "\n")

    def preguntar(self, texto):
        self.mensajes.append({"role": "user", "content": texto})
        self._traza(f"USUARIO: {texto}")
        pasos, archivos, tokens, inicio = [], [], 0, time.perf_counter()
        respuesta, iteracion = None, 0

        for iteracion in range(1, self.max_iteraciones + 1):
            r = self.cliente.completar(self.mensajes, herramientas.ESQUEMAS)       # 1. razonar
            tokens += (r.get("usage") or {}).get("total_tokens", 0)
            mensaje = r["choices"][0]["message"]
            llamadas = mensaje.get("tool_calls") or []
            nuevo = {"role": "assistant", "content": mensaje.get("content")}
            if llamadas:
                nuevo["tool_calls"] = llamadas
            self.mensajes.append(nuevo)

            if not llamadas:                                                      # ya puede responder
                respuesta = mensaje.get("content") or ""
                break

            for llamada in llamadas:                                              # 2. actuar
                nombre = llamada["function"]["name"]
                argumentos = llamada["function"].get("arguments") or "{}"
                resultado = herramientas.ejecutar(self.con, nombre, argumentos)
                try:
                    args = json.loads(argumentos)
                except json.JSONDecodeError:
                    args = argumentos
                pasos.append({"iteracion": iteracion, "herramienta": nombre, "argumentos": args, "resultado": resultado})
                if resultado.get("ok") and resultado.get("archivo"):              # gráfico o archivo exportado
                    archivos.append({"herramienta": nombre, "ruta": resultado["archivo"]})
                self._traza(f"iteración {iteracion} | {nombre}({json.dumps(args, ensure_ascii=False)}) -> "
                            f"{json.dumps(resultado, ensure_ascii=False)}")
                self.mensajes.append({"role": "tool", "tool_call_id": llamada["id"],     # 3. observar
                                      "content": json.dumps(resultado, ensure_ascii=False)})

        limite = respuesta is None
        if limite:
            respuesta = "No pude terminar la petición dentro del límite de pasos. ¿Puedes dividirla en partes más simples?"
        segundos = round(time.perf_counter() - inicio, 2)
        self._traza(f"AGENTE ({iteracion} iteraciones, {tokens} tokens, {segundos} s): {respuesta}")
        return {"respuesta": respuesta, "pasos": pasos, "archivos": archivos, "iteraciones": iteracion, "tokens": tokens,
                "segundos": segundos, "limite_alcanzado": limite}
