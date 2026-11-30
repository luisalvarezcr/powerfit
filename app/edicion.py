"""
Edicion de datos con control: validacion, meses cerrados, bitacora y respaldo automatico.

Las tablas se editan con st.data_editor. Streamlit guarda los cambios del usuario en
st.session_state[clave] como {"edited_rows", "added_rows", "deleted_rows"}, con posiciones
de fila referidas al DataFrame que se mostro. preparar() convierte esos cambios en
operaciones; guardar() las valida y las ejecuta en una sola transaccion (todo o nada).
"""
import math
import shutil
from datetime import date, datetime

import pandas as pd

import db


# ---------------------------------------------------------------------------
# Meses cerrados, bitacora y respaldo
# ---------------------------------------------------------------------------
def meses_cerrados():
    with db.get_conn() as conn:
        return {r[0] for r in conn.execute("SELECT mes FROM cierres").fetchall()}


def mes_de(fecha_iso):
    """'2026-11-17' -> '2026-11-01'."""
    return f"{str(fecha_iso)[:7]}-01"


def registrar_bitacora(conn, tabla, accion, detalle=""):
    conn.execute("INSERT INTO bitacora (fecha_hora, tabla, accion, detalle) VALUES (?,?,?,?)",
                 (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), tabla, accion, detalle))


def respaldo_automatico():
    """Copia la base de datos una vez al dia, antes del primer cambio."""
    carpeta = db.DATA_DIR / "respaldos"
    carpeta.mkdir(exist_ok=True)
    destino = carpeta / f"powerfit_{date.today():%Y-%m-%d}_auto.db"
    if not destino.exists() and db.DB_PATH.exists():
        shutil.copy(db.DB_PATH, destino)


# ---------------------------------------------------------------------------
# Limpieza de valores que llegan del editor
# ---------------------------------------------------------------------------
def vacio(v):
    return v is None or (isinstance(v, float) and math.isnan(v)) or (isinstance(v, str) and not v.strip()) \
        or (v is pd.NaT)


def normalizar(valor, tipo):
    """tipo: 'texto', 'numero', 'entero', 'fecha'."""
    if vacio(valor):
        return None
    if tipo == "fecha":
        if isinstance(valor, (datetime, pd.Timestamp)):
            return valor.date().isoformat()
        if isinstance(valor, date):
            return valor.isoformat()
        return str(valor)[:10]
    if tipo == "numero":
        return float(valor)
    if tipo == "entero":
        return int(round(float(valor)))
    return str(valor).strip()


# ---------------------------------------------------------------------------
# De los cambios del editor a operaciones
# ---------------------------------------------------------------------------
def preparar(df, cambios, pk, columnas):
    """
    df: DataFrame mostrado (con la columna pk). cambios: dict del data_editor.
    columnas: {nombre: tipo}. Devuelve (insertar, actualizar, borrar) con filas como dict.
    Cada fila lleva '_fila' (texto para mensajes).
    """
    cambios = cambios or {}
    df = df.reset_index(drop=True)

    def nativo(v):
        """Convierte tipos de NumPy (int64, float64) a tipos de Python, que SQLite acepta."""
        return v.item() if hasattr(v, "item") else v

    def fila_base(pos):
        return {c: normalizar(nativo(df.iloc[pos][c]), t) for c, t in columnas.items()}

    borrar = []
    for pos in cambios.get("deleted_rows", []):
        pos = int(pos)
        borrar.append({**fila_base(pos), pk: nativo(df.iloc[pos][pk]), "_fila": f"fila {pos + 1}"})

    actualizar = []
    for pos, cambio in (cambios.get("edited_rows") or {}).items():
        pos = int(pos)
        if pos in {int(p) for p in cambios.get("deleted_rows", [])}:
            continue
        fila = fila_base(pos)
        for c, v in cambio.items():
            if c in columnas:
                fila[c] = normalizar(v, columnas[c])
        fila[pk] = nativo(df.iloc[pos][pk])
        fila["_fila"] = f"fila {pos + 1}"
        actualizar.append(fila)

    insertar = []
    for k, nueva in enumerate(cambios.get("added_rows") or []):
        if all(vacio(v) for v in nueva.values()):
            continue                                   # fila agregada pero sin datos
        fila = {c: normalizar(nueva.get(c), t) for c, t in columnas.items()}
        fila["_fila"] = f"fila nueva {k + 1}"
        insertar.append(fila)
    return insertar, actualizar, borrar


def guardar(tabla, pk, columnas, insertar, actualizar, borrar, validar=None,
            mes_fila=None, autoincremento=True, despues=None):
    """
    Valida y ejecuta las operaciones en una sola transaccion.
    validar(fila, conn) -> lista de errores (texto). mes_fila(fila) -> mes ISO para el control de cierre.
    Devuelve (ok, mensajes).
    """
    errores = []
    cerrados = meses_cerrados()
    with db.get_conn() as conn:
        for op, filas in (("agregar", insertar), ("modificar", actualizar), ("borrar", borrar)):
            for f in filas:
                if mes_fila and mes_fila(f) in cerrados:
                    errores.append(f"{f['_fila']}: el mes {mes_fila(f)[:7]} está cerrado. Reabrilo en "
                                   "Controles y cierre para modificarlo.")
                if validar and op != "borrar":
                    errores += [f"{f['_fila']}: {e}" for e in validar(f, conn)]
    if errores:
        return False, errores
    if not (insertar or actualizar or borrar):
        return True, ["No hay cambios para guardar."]

    respaldo_automatico()
    cols = list(columnas)
    with db.get_conn() as conn:                        # una transaccion: todo o nada
        for f in borrar:
            conn.execute(f"DELETE FROM {tabla} WHERE {pk}=?", (f[pk],))
        for f in actualizar:
            sets = ", ".join(f"{c}=?" for c in cols if c != pk)
            conn.execute(f"UPDATE {tabla} SET {sets} WHERE {pk}=?",
                         [f[c] for c in cols if c != pk] + [f[pk]])
        for f in insertar:
            usar = [c for c in cols if not (autoincremento and c == pk)]
            conn.execute(f"INSERT INTO {tabla} ({', '.join(usar)}) VALUES ({', '.join('?' * len(usar))})",
                         [f[c] for c in usar])
        registrar_bitacora(conn, tabla, "edición",
                           f"{len(insertar)} agregado(s), {len(actualizar)} modificado(s), {len(borrar)} borrado(s)")
    if despues:
        despues()
    return True, [f"Guardado: {len(insertar)} agregado(s), {len(actualizar)} modificado(s), "
                  f"{len(borrar)} borrado(s)."]


# ---------------------------------------------------------------------------
# Componente de pantalla: tabla editable con botones Guardar / Descartar
# ---------------------------------------------------------------------------
def tabla_editable(st, df, clave, tabla, pk, columnas, column_config, validar=None, mes_fila=None,
                   permitir_filas=True, bloqueada=False, autoincremento=True, despues=None,
                   mostrar=None, ayuda=None, deshabilitadas=()):
    """
    Dibuja el editor y procesa el guardado.
    - permitir_filas: agregar y borrar filas desde la tabla.
    - bloqueada: solo lectura (por ejemplo, mes cerrado).
    - deshabilitadas: columnas que no se pueden editar (la clave siempre lo esta).
    - mostrar: orden de columnas visibles.
    """
    version = st.session_state.get(f"{clave}_v", 0)
    key = f"{clave}_{version}"
    if ayuda:
        st.caption(ayuda)
    if bloqueada:
        bloqueo = True
    else:
        bloqueo = list(dict.fromkeys([pk, *deshabilitadas]))
    st.data_editor(
        df.reset_index(drop=True), key=key, hide_index=True, use_container_width=True,
        num_rows="dynamic" if (permitir_filas and not bloqueada) else "fixed",
        disabled=bloqueo, column_config=column_config, column_order=mostrar)
    if bloqueada:
        return
    c1, c2, _ = st.columns([1, 1, 4])
    if c1.button("Guardar cambios", type="primary", key=f"g_{clave}"):
        ins, act, bor = preparar(df, st.session_state.get(key), pk, columnas)
        ok, mensajes = guardar(tabla, pk, columnas, ins, act, bor, validar, mes_fila,
                               autoincremento, despues)
        if ok:
            st.session_state[f"{clave}_v"] = version + 1
            st.session_state[f"{clave}_msg"] = mensajes[0]
            st.rerun()
        else:
            for m in mensajes:
                st.error(m)
    if c2.button("Descartar cambios", key=f"d_{clave}"):
        st.session_state[f"{clave}_v"] = version + 1
        st.rerun()
    msg = st.session_state.pop(f"{clave}_msg", None)
    if msg:
        st.success(msg)
