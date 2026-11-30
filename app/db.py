"""
Capa de datos de Power Fit - Sistema de Costos.
Base de datos SQLite local (un solo archivo, sin servidor).
"""
import sqlite3
import os
from pathlib import Path
from contextlib import contextmanager

# La base de datos vive junto a la app, en la carpeta datos/
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "datos"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "powerfit.db"


@contextmanager
def get_conn():
    """Conexion a la base de datos con filas tipo diccionario."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA = """
-- ========== CATALOGOS BASE ==========

-- Centros de costo (areas operativas)
CREATE TABLE IF NOT EXISTS centros (
    codigo      TEXT PRIMARY KEY,      -- 01-G, 01-P, 02, 03, 04
    nombre      TEXT NOT NULL,
    tipo        TEXT NOT NULL,         -- 'productivo' o 'apoyo'
    descripcion TEXT
);

-- Catalogo de cuentas contables
CREATE TABLE IF NOT EXISTS cuentas (
    codigo      TEXT PRIMARY KEY,      -- 4.1.01, 6.1.05, etc.
    nombre      TEXT NOT NULL,
    grupo       TEXT,                  -- 4.1, 5.1, 6.1, etc.
    naturaleza  TEXT                   -- Deudora / Acreedora
);

-- Productos y servicios
CREATE TABLE IF NOT EXISTS productos (
    codigo          TEXT PRIMARY KEY,  -- MEM25, BAT25, TE20...
    nombre          TEXT NOT NULL,
    tipo            TEXT NOT NULL,     -- Servicio, Batido, Bebida, Producto
    centro          TEXT NOT NULL REFERENCES centros(codigo),
    precio_ref      REAL NOT NULL DEFAULT 0,
    cuenta_ingreso  TEXT REFERENCES cuentas(codigo),
    notas           TEXT
);

-- Insumos / inventario (catalogo)
CREATE TABLE IF NOT EXISTS insumos (
    codigo      TEXT PRIMARY KEY,      -- INS-001...
    nombre      TEXT NOT NULL,
    unidad      TEXT NOT NULL          -- gramos, mililitros, unidades...
);

-- Recetas: un insumo por batido con su cantidad por porcion
CREATE TABLE IF NOT EXISTS recetas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    producto        TEXT NOT NULL REFERENCES productos(codigo),
    insumo          TEXT NOT NULL REFERENCES insumos(codigo),
    cant_porcion    REAL NOT NULL,
    UNIQUE(producto, insumo)
);

-- ========== TRANSACCIONES (con fecha = clave del multi-periodo) ==========

-- Ventas / servicios prestados (devengo)
CREATE TABLE IF NOT EXISTS ventas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha           TEXT NOT NULL,     -- ISO yyyy-mm-dd
    comprobante     TEXT,
    cliente         TEXT,
    producto        TEXT NOT NULL REFERENCES productos(codigo),
    cantidad        REAL NOT NULL,
    precio_unit     REAL NOT NULL,
    descuento       REAL NOT NULL DEFAULT 0
);

-- Costos y gastos del mes
CREATE TABLE IF NOT EXISTS gastos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha           TEXT NOT NULL,
    comprobante     TEXT,
    proveedor       TEXT,
    concepto        TEXT NOT NULL,
    cuenta          TEXT REFERENCES cuentas(codigo),
    centro          TEXT NOT NULL REFERENCES centros(codigo),
    comportamiento  TEXT NOT NULL,     -- Fijo / Variable
    monto           REAL NOT NULL,
    notas           TEXT
);

-- Personal por mes (mano de obra), repartido por horas a centros
CREATE TABLE IF NOT EXISTS personal (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    mes             TEXT NOT NULL,     -- primer dia del mes ISO
    persona         TEXT NOT NULL,
    puesto          TEXT,
    remuneracion    REAL NOT NULL DEFAULT 0,
    cargas          REAL NOT NULL DEFAULT 0,
    otros           REAL NOT NULL DEFAULT 0,
    horas_01g       REAL NOT NULL DEFAULT 0,
    horas_01p       REAL NOT NULL DEFAULT 0,
    horas_02        REAL NOT NULL DEFAULT 0,
    horas_03        REAL NOT NULL DEFAULT 0,
    horas_04        REAL NOT NULL DEFAULT 0
);

-- Activos y depreciacion
CREATE TABLE IF NOT EXISTS activos (
    codigo          TEXT PRIMARY KEY,
    equipo          TEXT NOT NULL,
    centro          TEXT NOT NULL REFERENCES centros(codigo),
    inicio_uso      TEXT NOT NULL,
    costo           REAL NOT NULL,
    valor_residual  REAL NOT NULL DEFAULT 0,
    vida_meses      INTEGER NOT NULL,
    ultimo_mes      TEXT
);

-- Inventario por mes e insumo (costeo NIC 2)
CREATE TABLE IF NOT EXISTS inventario (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    mes             TEXT NOT NULL,
    insumo          TEXT NOT NULL REFERENCES insumos(codigo),
    cant_inicial    REAL NOT NULL DEFAULT 0,
    valor_inicial   REAL NOT NULL DEFAULT 0,
    cant_comprada   REAL NOT NULL DEFAULT 0,
    valor_compras   REAL NOT NULL DEFAULT 0,
    cant_final      REAL NOT NULL DEFAULT 0,
    merma           REAL NOT NULL DEFAULT 0,
    UNIQUE(mes, insumo)
);

-- Reglas de reparto de centros de apoyo a productivos
CREATE TABLE IF NOT EXISTS reparto (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    mes             TEXT NOT NULL,
    centro_origen   TEXT NOT NULL REFERENCES centros(codigo),
    criterio        TEXT,
    pct_01g         REAL NOT NULL DEFAULT 0,
    pct_01p         REAL NOT NULL DEFAULT 0,
    pct_02          REAL NOT NULL DEFAULT 0,
    UNIQUE(mes, centro_origen)
);

-- Membresias / contratos
CREATE TABLE IF NOT EXISTS membresias (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_cod     TEXT,
    nombre          TEXT,
    plan            TEXT REFERENCES productos(codigo),
    fecha_inicio    TEXT,
    fecha_fin       TEXT,
    precio          REAL DEFAULT 0,
    descuento       REAL DEFAULT 0
);

-- Actividad operativa por mes (indicadores)
CREATE TABLE IF NOT EXISTS actividad (
    mes                 TEXT PRIMARY KEY,
    clientes_activos    INTEGER DEFAULT 0,
    visitas             INTEGER DEFAULT 0,
    clases              INTEGER DEFAULT 0,
    sesiones            INTEGER DEFAULT 0,
    horas_personales    REAL DEFAULT 0,
    notas               TEXT
);

-- Parametros del sistema (por ejemplo, capacidad normal por centro)
CREATE TABLE IF NOT EXISTS parametros (
    clave   TEXT PRIMARY KEY,
    valor   TEXT
);

-- Meses cerrados: no se pueden modificar hasta reabrirlos
CREATE TABLE IF NOT EXISTS cierres (
    mes             TEXT PRIMARY KEY,   -- primer dia del mes ISO
    fecha_cierre    TEXT NOT NULL
);

-- Bitacora de cambios hechos desde la aplicacion
CREATE TABLE IF NOT EXISTS bitacora (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha_hora  TEXT NOT NULL,
    tabla       TEXT NOT NULL,
    accion      TEXT NOT NULL,
    detalle     TEXT
);
"""


def init_db():
    """Crea las tablas si no existen."""
    with get_conn() as conn:
        conn.executescript(SCHEMA)


def db_exists_with_data():
    """True si la base existe y tiene productos cargados."""
    if not DB_PATH.exists():
        return False
    try:
        with get_conn() as conn:
            n = conn.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
            return n > 0
    except sqlite3.Error:
        return False


if __name__ == "__main__":
    init_db()
    print(f"Base de datos lista en: {DB_PATH}")
