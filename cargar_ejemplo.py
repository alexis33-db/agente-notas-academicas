"""Carga las materias de ejemplo (las mismas de las pruebas) si la base está vacía.
Uso: python cargar_ejemplo.py      Para empezar de cero, borrar datos/notas.db."""
from base_datos import RUTA_DB, conectar
from casos_prueba import MATERIAS_PRUEBA, cargar_datos_prueba

con = conectar()
if con.execute("SELECT COUNT(*) FROM materias").fetchone()[0]:
    print(f"La base {RUTA_DB} ya tiene materias; no se cargó nada.")
else:
    cargar_datos_prueba(con)
    print(f"Cargadas {len(MATERIAS_PRUEBA)} materias de ejemplo en {RUTA_DB}.")
