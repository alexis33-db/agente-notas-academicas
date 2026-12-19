"""Cliente para APIs compatibles con OpenAI (Groq por defecto). La clave se lee del archivo .env, nunca del código."""
import os
import ssl
import time
from pathlib import Path

import httpx

RUTA_ENV = Path(__file__).parent / ".env"


class ErrorLLM(Exception):
    """Falla de la API: sin clave, sin conexión o respuesta con error."""


class LimiteDeUso(ErrorLLM):
    """Se agotó el límite de uso del plan (por ejemplo, el límite diario de tokens)."""


def cargar_env(ruta=RUTA_ENV):
    """Lee el archivo .env (líneas CLAVE=valor) y lo pasa a variables de entorno."""
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


class ClienteLLM:
    def __init__(self, modelo=None, temperatura=0.0, timeout=60):
        cargar_env()
        clave = os.environ.get("LLM_API_KEY", "")
        if not clave:
            raise ErrorLLM("Falta la clave de la API: escríbela en el archivo .env como LLM_API_KEY=...")
        # Las claves de OpenAI empiezan con "sk-" y las de Groq con "gsk_": con eso se elige el servicio
        es_openai = clave.startswith("sk-")
        self.base_url = os.environ.get("LLM_BASE_URL", "").rstrip("/")
        if not self.base_url or (es_openai and "groq.com" in self.base_url):
            self.base_url = "https://api.openai.com/v1" if es_openai else "https://api.groq.com/openai/v1"
        modelo_env = os.environ.get("LLM_MODELO", "")
        if es_openai and (not modelo_env or "llama" in modelo_env):
            modelo_env = "gpt-4.1-mini"
        self.modelo = modelo or modelo_env or "llama-3.3-70b-versatile"
        self.temperatura = temperatura
        try:
            import truststore  # usa los certificados de Windows, igual que el navegador
            verificar = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except ImportError:
            verificar = True
        self._http = httpx.Client(timeout=timeout, verify=verificar, headers={"Authorization": f"Bearer {clave}"})

    def completar(self, mensajes, herramientas):
        """Envía la conversación y la lista de herramientas; devuelve la respuesta JSON del modelo."""
        datos = {"model": self.modelo, "messages": mensajes, "tools": herramientas,
                 "tool_choice": "auto", "temperature": self.temperatura}
        for intento in range(6):
            try:
                r = self._http.post(f"{self.base_url}/chat/completions", json=datos)
            except httpx.HTTPError as e:
                if intento == 5:
                    raise ErrorLLM(f"No hay conexión con la API ({type(e).__name__}).")
                time.sleep(2)
                continue
            if r.status_code == 429 and "insufficient_quota" in r.text:
                raise ErrorLLM("La cuenta de la API no tiene saldo. En OpenAI hay que cargar crédito en platform.openai.com.")
            if r.status_code == 429:                       # límite por minuto: esperar lo que indica la API
                espera = float(r.headers.get("retry-after", 5))
                if espera > 120:
                    raise LimiteDeUso(f"Se agotó el límite de uso de la API; se puede seguir en {espera / 60:.0f} minutos.")
                time.sleep(espera + 0.5)
                continue
            if r.status_code == 400 and "tool_use_failed" in r.text and intento < 2:
                continue                                    # el modelo armó mal la llamada: se reintenta
            if r.status_code >= 400:
                raise ErrorLLM(f"La API respondió {r.status_code}: {r.text[:300]}")
            return r.json()
        raise ErrorLLM("La API no respondió después de varios intentos.")
