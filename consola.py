"""Versión de consola del agente. Uso:  python consola.py [mejorado|base]"""
import sys

from agente import Agente
from base_datos import conectar
from cliente_llm import ClienteLLM, ErrorLLM
from prompts import PROMPTS


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else "mejorado"
    try:
        agente = Agente(ClienteLLM(), PROMPTS[version], conectar(), mostrar=lambda linea: print("   [traza]", linea))
    except ErrorLLM as e:
        print(e)
        return
    print(f"Agente de notas (prompt {version}). Escribe 'nueva' para empezar otra conversación o 'salir' para terminar.")
    while True:
        texto = input("\nTú: ").strip()
        if texto.lower() in ("salir", "exit"):
            break
        if texto.lower() == "nueva":
            agente.reiniciar()
            print("Conversación nueva (los datos siguen guardados).")
            continue
        if not texto:
            continue
        try:
            r = agente.preguntar(texto)
            print(f"\nAgente: {r['respuesta']}")
            for a in r["archivos"]:
                print(f"   [archivo] {a['ruta']}")
        except ErrorLLM as e:
            print(f"\nNo pude conectarme con el modelo: {e}")


if __name__ == "__main__":
    main()
