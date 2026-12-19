"""Base de datos SQLite del agente: materias, componentes (parciales, exámenes...), notas e historial de cambios."""
import os
import sqlite3
import unicodedata
from datetime import datetime
from pathlib import Path

# La variable NOTAS_DB permite usar otra base (por ejemplo, una copia para pruebas)
RUTA_DB = Path(os.environ.get("NOTAS_DB", Path(__file__).parent / "datos" / "notas.db"))

ESQUEMA = """
CREATE TABLE IF NOT EXISTS materias (
    id          INTEGER PRIMARY KEY,
    nombre      TEXT NOT NULL,
    clave       TEXT NOT NULL UNIQUE,
    nota_minima REAL NOT NULL DEFAULT 7.0,
    meta        REAL
);
CREATE TABLE IF NOT EXISTS componentes (
    id         INTEGER PRIMARY KEY,
    materia_id INTEGER NOT NULL REFERENCES materias(id) ON DELETE CASCADE,
    nombre     TEXT NOT NULL,
    clave      TEXT NOT NULL,
    peso       REAL NOT NULL,
    orden      INTEGER NOT NULL,
    fecha      TEXT,
    UNIQUE (materia_id, clave)
);
CREATE TABLE IF NOT EXISTS notas (
    id            INTEGER PRIMARY KEY,
    componente_id INTEGER NOT NULL UNIQUE REFERENCES componentes(id) ON DELETE CASCADE,
    nota          REAL NOT NULL,
    registrada    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS historial (
    id         INTEGER PRIMARY KEY,
    fecha      TEXT NOT NULL,
    accion     TEXT NOT NULL,
    materia    TEXT NOT NULL,
    componente TEXT,
    antes      TEXT,
    despues    TEXT
);
"""
# Columnas agregadas en la versión 2: se crean solas en las bases que ya existían
COLUMNAS_NUEVAS = [("materias", "meta", "REAL"), ("componentes", "fecha", "TEXT")]


def normalizar(texto):
    """Minúsculas, sin tildes y sin espacios repetidos: así 'Examen  Final' y 'examen final' son lo mismo."""
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return " ".join(texto.lower().split())


def conectar(ruta=RUTA_DB):
    """Abre (o crea) la base y deja listas las tablas."""
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta, check_same_thread=False)    # Streamlit puede usarla desde otro hilo
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(ESQUEMA)
    for tabla, columna, tipo in COLUMNAS_NUEVAS:
        if columna not in {f["name"] for f in con.execute(f"PRAGMA table_info({tabla})")}:
            con.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {tipo}")
    con.commit()
    return con


def anotar(con, accion, materia, componente=None, antes=None, despues=None):
    """Deja constancia de un cambio en el historial (lo confirma la herramienta que hizo el cambio)."""
    con.execute("INSERT INTO historial (fecha, accion, materia, componente, antes, despues) VALUES (?, ?, ?, ?, ?, ?)",
                (datetime.now().isoformat(timespec="seconds"), accion, materia, componente,
                 None if antes is None else str(antes), None if despues is None else str(despues)))
