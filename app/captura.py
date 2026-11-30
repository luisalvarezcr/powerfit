"""
Calculos automaticos de la captura de datos.

Todo lo que se puede deducir de otros datos se calcula aqui, para que el usuario solo
registre hechos (una venta, un gasto, una compra, un conteo):
- precio de la venta = precio del catalogo; descuento en porcentaje.
- cuenta, centro y comportamiento del gasto segun su tipo.
- cargas sociales = salario x tasa de cargas (parametro).
- clientes activos y sesiones personales = ventas del mes.
- inventario inicial = final del mes anterior; consumo esperado segun recetas.
Cada escritura pasa por edicion.guardar o registra bitacora, respeta los meses cerrados y
hace el respaldo automatico.
"""
from datetime import date

import db
import edicion as ed
import motor_costos as m
import operacion as op

TASA_CARGAS_DEFECTO = 0.30

# (tipo de gasto, cuenta, centro, comportamiento)
TIPOS_GASTO = [
    ("Alquiler del local", "6.1.05", "03", "Fijo"),
    ("Electricidad", "6.1.06", "03", "Fijo"),
    ("Agua", "6.1.07", "03", "Fijo"),
    ("Internet y teléfono", "6.1.08", "03", "Fijo"),
    ("Limpieza (servicio y suministros)", "6.1.09", "03", "Fijo"),
    ("Publicidad en redes sociales", "6.2.01", "04", "Fijo"),
    ("Diseño y creación de contenido", "6.2.02", "04", "Variable"),
    ("Promociones y eventos", "6.2.03", "04", "Variable"),
    ("Comisiones por cobros con tarjeta", "6.2.05", "04", "Variable"),
    ("Mantenimiento de máquinas", "5.1.07", "01-G", "Variable"),
    ("Accesorios de entrenamiento", "5.1.08", "01-G", "Variable"),
    ("Honorarios contables", "6.1.10", "03", "Fijo"),
    ("Sistemas y suscripciones", "6.1.12", "03", "Fijo"),
    ("Seguros", "6.1.13", "03", "Fijo"),
    ("Patentes, permisos y tasas", "6.1.14", "03", "Fijo"),
    ("Papelería y útiles", "6.1.15", "03", "Variable"),
    ("Reparaciones del local", "6.1.16", "03", "Variable"),
    ("Seguridad y vigilancia", "6.1.17", "03", "Fijo"),
]
OTRO_GASTO = "Otro (elegir la cuenta)"

AREAS = [("horas_01g", "01-G", "Entrenamiento general"), ("horas_01p", "01-P", "Entrenamiento personal"),
         ("horas_02", "02", "Barra de batidos"), ("horas_03", "03", "Administración y limpieza"),
         ("horas_04", "04", "Marketing y ventas")]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def fecha_sugerida(mes):
    """Hoy si cae dentro del mes; si no, el ultimo dia (mes pasado) o el primero (mes futuro)."""
    d, h = op.limites(mes)
    hoy = date.today().isoformat()
    return date.fromisoformat(min(max(hoy, d), h))


def tasa_cargas():
    try:
        return float(m.get_param("tasa_cargas", TASA_CARGAS_DEFECTO))
    except (TypeError, ValueError):
        return TASA_CARGAS_DEFECTO


def _cerrado(mes):
    return mes in ed.meses_cerrados()


# ---------------------------------------------------------------------------
# Ventas
# ---------------------------------------------------------------------------
def productos():
    with db.get_conn() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT codigo, nombre, tipo, centro, precio_ref FROM productos ORDER BY centro, codigo").fetchall()]


def sincronizar_actividad(mes):
    """Clientes activos = membresias vendidas (01-G); sesiones = ventas de 01-P. Conserva visitas y notas."""
    if _cerrado(mes):
        return
    d, h = op.limites(mes)
    with db.get_conn() as conn:
        uni = {r[0]: r[1] or 0 for r in conn.execute(
            """SELECT p.centro, SUM(v.cantidad) FROM ventas v JOIN productos p ON p.codigo=v.producto
               WHERE v.fecha>=? AND v.fecha<=? GROUP BY p.centro""", (d, h)).fetchall()}
        cli, ses = int(round(uni.get("01-G", 0))), int(round(uni.get("01-P", 0)))
        a = conn.execute("SELECT * FROM actividad WHERE mes=?", (mes,)).fetchone()
        if a is None:
            if cli or ses:
                conn.execute("INSERT INTO actividad (mes, clientes_activos, visitas, clases, sesiones, "
                             "horas_personales, notas) VALUES (?,?,0,0,?,?,?)",
                             (mes, cli, ses, ses, "Calculado con las ventas del mes"))
        elif (a["clientes_activos"], a["sesiones"]) != (cli, ses):
            conn.execute("UPDATE actividad SET clientes_activos=?, sesiones=?, horas_personales=? WHERE mes=?",
                         (cli, ses, ses, mes))


def _despues_ventas(mes):
    def f():
        m.registrar_reparto_real()
        sincronizar_actividad(mes)
    return f


COLS_VENTA = {"fecha": "fecha", "comprobante": "texto", "cliente": "texto", "producto": "texto",
              "cantidad": "numero", "precio_unit": "numero", "descuento": "numero"}


def registrar_ventas(mes, filas):
    """
    filas: [{fecha, producto, cantidad, descuento_pct, cliente, comprobante}]. El precio sale del catalogo.
    Devuelve (ok, mensajes).
    """
    precios = {p["codigo"]: p["precio_ref"] for p in productos()}
    d, h = op.limites(mes)
    insertar, errores = [], []
    for k, f in enumerate(filas, 1):
        cant = float(f.get("cantidad") or 0)
        if cant <= 0:
            continue
        prod = f.get("producto")
        fecha = str(f.get("fecha"))[:10]
        pct = float(f.get("descuento_pct") or 0)
        if prod not in precios:
            errores.append(f"línea {k}: elegí un producto del catálogo")
            continue
        if not d <= fecha <= h:
            errores.append(f"línea {k}: la fecha debe estar dentro del mes")
        if not 0 <= pct <= 100:
            errores.append(f"línea {k}: el descuento debe estar entre 0 % y 100 %")
        precio = float(precios[prod])
        insertar.append({"fecha": fecha, "comprobante": (f.get("comprobante") or "").strip() or None,
                         "cliente": (f.get("cliente") or "").strip() or None, "producto": prod,
                         "cantidad": cant, "precio_unit": precio,
                         "descuento": round(cant * precio * pct / 100, 2), "_fila": f"línea {k}"})
    if errores:
        return False, errores
    if not insertar:
        return False, ["Indicá al menos una cantidad mayor que 0."]
    return ed.guardar("ventas", "id", COLS_VENTA, insertar, [], [], mes_fila=lambda f: ed.mes_de(f["fecha"]),
                      despues=_despues_ventas(mes))


def resumen_ventas(mes):
    d, h = op.limites(mes)
    with db.get_conn() as conn:
        return [dict(r) for r in conn.execute(
            """SELECT p.codigo, p.nombre, p.centro, SUM(v.cantidad) AS unidades,
                      SUM(v.cantidad * v.precio_unit - v.descuento) AS ingresos
               FROM ventas v JOIN productos p ON p.codigo=v.producto
               WHERE v.fecha>=? AND v.fecha<=? GROUP BY p.codigo ORDER BY ingresos DESC""", (d, h)).fetchall()]


# ---------------------------------------------------------------------------
# Gastos
# ---------------------------------------------------------------------------
COLS_GASTO = {"fecha": "fecha", "comprobante": "texto", "proveedor": "texto", "concepto": "texto",
              "cuenta": "texto", "centro": "texto", "comportamiento": "texto", "monto": "numero", "notas": "texto"}


def clasificar_gasto(tipo):
    for t, cta, cen, comp in TIPOS_GASTO:
        if t == tipo:
            return cta, cen, comp
    return None, None, None


def registrar_gasto(mes, fecha, concepto, cuenta, centro, comportamiento, monto,
                    proveedor="", comprobante="", notas=""):
    d, h = op.limites(mes)
    fecha = str(fecha)[:10]
    err = []
    if not d <= fecha <= h:
        err.append("la fecha debe estar dentro del mes")
    if not (concepto or "").strip():
        err.append("escribí el concepto")
    if not cuenta:
        err.append("elegí la cuenta")
    if not centro:
        err.append("elegí el centro")
    if comportamiento not in ("Fijo", "Variable"):
        err.append("indicá si el gasto es fijo o variable")
    if not monto or monto <= 0:
        err.append("el monto debe ser mayor que 0")
    if err:
        return False, err
    fila = {"fecha": fecha, "comprobante": comprobante.strip() or None, "proveedor": proveedor.strip() or None,
            "concepto": concepto.strip(), "cuenta": cuenta, "centro": centro, "comportamiento": comportamiento,
            "monto": float(monto), "notas": notas.strip() or None, "_fila": concepto.strip()}
    return ed.guardar("gastos", "id", COLS_GASTO, [fila], [], [], mes_fila=lambda f: ed.mes_de(f["fecha"]))


def gastos_fijos_pendientes(mes):
    """Gastos fijos del mes anterior que todavia no se registraron en este mes."""
    pd_, ph = op.limites(op.mes_anterior(mes))
    d, h = op.limites(mes)
    with db.get_conn() as conn:
        previos = [dict(r) for r in conn.execute(
            "SELECT * FROM gastos WHERE fecha>=? AND fecha<=? AND comportamiento='Fijo' ORDER BY id",
            (pd_, ph)).fetchall()]
        actuales = {r[0] for r in conn.execute(
            "SELECT cuenta FROM gastos WHERE fecha>=? AND fecha<=?", (d, h)).fetchall()}
    return [g for g in previos if g["cuenta"] not in actuales]


def registrar_pendiente(mes, g):
    dia = min(int(g["fecha"][8:10]), int(op.limites(mes)[1][8:10]))
    return registrar_gasto(mes, f"{mes[:8]}{dia:02d}", g["concepto"], g["cuenta"], g["centro"], "Fijo",
                           g["monto"], g.get("proveedor") or "", "", f"Mismo monto que {op.mes_anterior(mes)[:7]}")


# ---------------------------------------------------------------------------
# Personal
# ---------------------------------------------------------------------------
COLS_PERSONAL = {"mes": "fecha", "persona": "texto", "puesto": "texto", "remuneracion": "numero",
                 "cargas": "numero", "otros": "numero", "horas_01g": "numero", "horas_01p": "numero",
                 "horas_02": "numero", "horas_03": "numero", "horas_04": "numero"}


def personal_del_mes(mes):
    with db.get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM personal WHERE mes=? ORDER BY id", (mes,)).fetchall()]


def costo_persona(p):
    return (p.get("remuneracion") or 0) + (p.get("cargas") or 0) + (p.get("otros") or 0)


def reparto_persona(p):
    """{centro: monto} segun las horas."""
    horas = {cen: p.get(col) or 0 for col, cen, _n in AREAS}
    total_h = sum(horas.values())
    total = costo_persona(p)
    return {cen: (total * hh / total_h if total_h else 0) for cen, hh in horas.items()}


def guardar_persona(mes, datos, id_=None):
    """datos: persona, puesto, remuneracion, otros y horas_*. Las cargas se calculan con la tasa."""
    f = {c: datos.get(c) for c in COLS_PERSONAL}
    f["mes"] = mes
    f["persona"] = (f.get("persona") or "").strip()
    f["puesto"] = (f.get("puesto") or "").strip() or None
    for c in ("remuneracion", "otros", *[a[0] for a in AREAS]):
        f[c] = float(f.get(c) or 0)
    f["cargas"] = round(f["remuneracion"] * tasa_cargas(), 2)
    f["_fila"] = f["persona"] or "persona"

    def validar(fila, conn):
        e = []
        if not fila["persona"]:
            e.append("escribí el nombre")
        if fila["remuneracion"] <= 0:
            e.append("el salario debe ser mayor que 0")
        if any(fila[c] < 0 for c in ("remuneracion", "otros", *[a[0] for a in AREAS])):
            e.append("los montos y las horas no pueden ser negativos")
        if sum(fila[a[0]] for a in AREAS) <= 0:
            e.append("asigná horas al menos a un área")
        if conn.execute("SELECT 1 FROM personal WHERE mes=? AND persona=? AND id IS NOT ?",
                        (mes, fila["persona"], fila.get("id"))).fetchone():
            e.append("esa persona ya está registrada en el mes")
        return e

    if id_ is None:
        return ed.guardar("personal", "id", COLS_PERSONAL, [f], [], [], validar, lambda _f: mes)
    f["id"] = id_
    return ed.guardar("personal", "id", COLS_PERSONAL, [], [f], [], validar, lambda _f: mes)


def quitar_persona(mes, id_, nombre):
    return ed.guardar("personal", "id", COLS_PERSONAL, [], [], [{"id": id_, "_fila": nombre}],
                      mes_fila=lambda _f: mes)


# ---------------------------------------------------------------------------
# Inventario
# ---------------------------------------------------------------------------
def insumos():
    with db.get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT codigo, nombre, unidad FROM insumos ORDER BY codigo").fetchall()]


def consumo_segun_recetas(mes):
    """{insumo: cantidad} = recetas x unidades vendidas en el mes."""
    d, h = op.limites(mes)
    with db.get_conn() as conn:
        vend = {r[0]: r[1] for r in conn.execute(
            "SELECT producto, SUM(cantidad) FROM ventas WHERE fecha>=? AND fecha<=? GROUP BY producto",
            (d, h)).fetchall()}
        teor = {}
        for r in conn.execute("SELECT producto, insumo, cant_porcion FROM recetas").fetchall():
            teor[r[1]] = teor.get(r[1], 0) + r[2] * (vend.get(r[0]) or 0)
    return teor


def iniciar_inventario(mes):
    """Crea las filas del mes con el saldo final del mes anterior (si no existen)."""
    return op.preparar_mes(mes, personal=False, gastos_fijos=False, inventario=True, actividad=False)


def registrar_compra(mes, insumo, cantidad, monto):
    """Suma la compra al mes. Si el insumo no tiene fila, la crea con el final del mes anterior."""
    if _cerrado(mes):
        return False, ["El mes está cerrado. Reabrilo en Controles y cierre para modificarlo."]
    if not cantidad or cantidad <= 0:
        return False, ["la cantidad debe ser mayor que 0"]
    if not monto or monto <= 0:
        return False, ["el monto pagado debe ser mayor que 0"]
    ed.respaldo_automatico()
    with db.get_conn() as conn:
        r = conn.execute("SELECT * FROM inventario WHERE mes=? AND insumo=?", (mes, insumo)).fetchone()
        if r is None:
            prev = op._inventario(conn, op.mes_anterior(mes)).get(insumo)
            ini, val = (prev["final"], round(prev["val_final"], 2)) if prev else (0, 0)
            conn.execute("""INSERT INTO inventario (mes, insumo, cant_inicial, valor_inicial, cant_comprada,
                            valor_compras, cant_final, merma) VALUES (?,?,?,?,?,?,?,0)""",
                         (mes, insumo, ini, val, cantidad, monto, ini + cantidad))
        else:
            disponible = (r["cant_inicial"] or 0) + (r["cant_comprada"] or 0)
            sin_conteo = abs((r["cant_final"] or 0) - disponible) < 1e-9
            nuevo_final = (r["cant_final"] or 0) + (cantidad if sin_conteo else 0)
            conn.execute("""UPDATE inventario SET cant_comprada=cant_comprada+?, valor_compras=valor_compras+?,
                            cant_final=? WHERE id=?""", (cantidad, monto, nuevo_final, r["id"]))
        ed.registrar_bitacora(conn, "inventario", "compra",
                              f"{mes[:7]} {insumo}: {cantidad:g} por ₡{monto:,.0f}")
    return True, ["Compra registrada."]


def tabla_conteo(mes):
    """Filas para la pantalla de conteo: disponible, consumo esperado, lo que deberia quedar y el conteo."""
    teor = consumo_segun_recetas(mes)
    nombres = {i["codigo"]: i for i in insumos()}
    with db.get_conn() as conn:
        inv = op._inventario(conn, mes)
    filas = []
    for cod, x in inv.items():
        esperado = max(x["disp"] - teor.get(cod, 0), 0)
        filas.append({"insumo": cod, "nombre": nombres.get(cod, {}).get("nombre", cod),
                      "unidad": nombres.get(cod, {}).get("unidad", ""), "disponible": round(x["disp"], 2),
                      "segun_recetas": round(teor.get(cod, 0), 2), "deberia_quedar": round(esperado, 2),
                      "conteo": round(x["final"], 2), "merma": round(x["merma"], 2), "cu": x["cu"]})
    return filas


def guardar_conteo(mes, conteos):
    """conteos: {insumo: (cantidad_final, merma)}."""
    if _cerrado(mes):
        return False, ["El mes está cerrado. Reabrilo en Controles y cierre para modificarlo."]
    errores = []
    with db.get_conn() as conn:
        inv = op._inventario(conn, mes)
    nombres = {i["codigo"]: i["nombre"] for i in insumos()}
    for cod, (fin, mer) in conteos.items():
        x = inv.get(cod)
        fin, mer = float(fin or 0), float(mer or 0)
        if x is None:
            continue
        if fin < 0 or mer < 0:
            errores.append(f"{nombres.get(cod, cod)}: no se aceptan cantidades negativas")
        elif fin + mer > x["disp"] + 1e-9:
            errores.append(f"{nombres.get(cod, cod)}: lo contado más la merma ({fin + mer:g}) supera lo "
                           f"disponible ({x['disp']:g})")
    if errores:
        return False, errores
    ed.respaldo_automatico()
    with db.get_conn() as conn:
        for cod, (fin, mer) in conteos.items():
            conn.execute("UPDATE inventario SET cant_final=?, merma=? WHERE mes=? AND insumo=?",
                         (float(fin or 0), float(mer or 0), mes, cod))
        ed.registrar_bitacora(conn, "inventario", "conteo", f"{mes[:7]}: conteo de {len(conteos)} insumo(s)")
    return True, ["Conteo guardado."]


# ---------------------------------------------------------------------------
# Actividad
# ---------------------------------------------------------------------------
def actividad(mes):
    with db.get_conn() as conn:
        a = conn.execute("SELECT * FROM actividad WHERE mes=?", (mes,)).fetchone()
    return dict(a) if a else {}


def guardar_actividad_manual(mes, visitas, clases, notas):
    if _cerrado(mes):
        return False, ["El mes está cerrado."]
    sincronizar_actividad(mes)
    ed.respaldo_automatico()
    with db.get_conn() as conn:
        if not conn.execute("SELECT 1 FROM actividad WHERE mes=?", (mes,)).fetchone():
            conn.execute("INSERT INTO actividad (mes, clientes_activos, visitas, clases, sesiones, "
                         "horas_personales, notas) VALUES (?,0,?,?,0,0,?)", (mes, visitas, clases, notas))
        else:
            conn.execute("UPDATE actividad SET visitas=?, clases=?, notas=? WHERE mes=?",
                         (visitas, clases, notas, mes))
        ed.registrar_bitacora(conn, "actividad", "edición", f"{mes[:7]}: {visitas} visitas, {clases} clases")
    return True, ["Guardado."]


# ---------------------------------------------------------------------------
# Resumen del mes (para mostrar que todo se recalcula)
# ---------------------------------------------------------------------------
def resumen_mes(mes):
    d, h = op.limites(mes)
    ef = m.estados_financieros(d, h)
    ctr = op.controles_mes(mes)
    return {"ingresos": ef["ingresos"], "costo": ef["costo_servicio"], "gastos": ef["gastos_operacion"],
            "utilidad": ef["utilidad_operacion"],
            "errores": sum(1 for _c, e, _d in ctr if e == op.ERR),
            "advertencias": sum(1 for _c, e, _d in ctr if e == op.ADV)}
