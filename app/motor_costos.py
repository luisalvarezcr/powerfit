"""
Motor de costos de Power Fit.
Calcula, para cualquier rango de fechas, el estado de costos, el estado de
resultados por centro, el costeo por servicio (ordenes especificas) y el
punto de equilibrio. Todo a partir de la base de datos.

Metodo: costeo por absorcion / ordenes especificas, base real,
con tasa predeterminada de CIF. Fundamentos: NIC 2, NIC 16, NIC 19, NIIF 15.
"""
import pandas as pd
from datetime import date
from db import get_conn

CENTROS_PRODUCTIVOS = ["01-G", "01-P", "02"]
CENTROS_APOYO = ["03", "04"]


def _meses_en_rango(desde, hasta):
    """Lista de primer-dia-de-mes (ISO) dentro del rango [desde, hasta]."""
    d0 = date.fromisoformat(desde)
    d1 = date.fromisoformat(hasta)
    meses = []
    y, m = d0.year, d0.month
    while (y, m) <= (d1.year, d1.month):
        meses.append(f"{y:04d}-{m:02d}-01")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return meses


def get_param(clave, default=None):
    with get_conn() as conn:
        row = conn.execute("SELECT valor FROM parametros WHERE clave=?", (clave,)).fetchone()
        return row[0] if row else default


# ---------------------------------------------------------------------------
# INGRESOS
# ---------------------------------------------------------------------------
def ingresos_por_centro(desde, hasta):
    """Ingreso neto por centro productivo en el rango."""
    with get_conn() as conn:
        df = pd.read_sql_query(
            """
            SELECT p.centro AS centro,
                   SUM(v.cantidad * v.precio_unit - v.descuento) AS ingreso
            FROM ventas v
            JOIN productos p ON p.codigo = v.producto
            WHERE v.fecha >= ? AND v.fecha <= ?
            GROUP BY p.centro
            """, conn, params=(desde, hasta))
    res = {c: 0.0 for c in CENTROS_PRODUCTIVOS}
    for _, r in df.iterrows():
        if r["centro"] in res:
            res[r["centro"]] += r["ingreso"] or 0
    return res


# ---------------------------------------------------------------------------
# INVENTARIO / MATERIALES (NIC 2 - costo promedio ponderado)
# ---------------------------------------------------------------------------
def consumo_inventario(desde, hasta):
    """Consumo real de insumos (incluye merma) en el rango, por mes agregado."""
    meses = _meses_en_rango(desde, hasta)
    total_consumo = 0.0
    total_merma = 0.0
    detalle = []
    with get_conn() as conn:
        for mes in meses:
            df = pd.read_sql_query(
                "SELECT * FROM inventario WHERE mes=?", conn, params=(mes,))
            for _, r in df.iterrows():
                cant_disp = (r["cant_inicial"] or 0) + (r["cant_comprada"] or 0)
                val_disp = (r["valor_inicial"] or 0) + (r["valor_compras"] or 0)
                costo_prom = (val_disp / cant_disp) if cant_disp else 0
                consumo_cant = cant_disp - (r["cant_final"] or 0)
                consumo_val = consumo_cant * costo_prom
                merma_val = (r["merma"] or 0) * costo_prom
                total_consumo += consumo_val
                total_merma += merma_val
                detalle.append({
                    "insumo": r["insumo"], "costo_prom": costo_prom,
                    "consumo": consumo_val, "merma": merma_val})
    return {"consumo": total_consumo, "merma": total_merma,
            "detalle": pd.DataFrame(detalle)}


def costo_unitario_insumos(mes):
    """Costo promedio por insumo en un mes dado."""
    with get_conn() as conn:
        df = pd.read_sql_query("SELECT * FROM inventario WHERE mes=?", conn, params=(mes,))
    costos = {}
    for _, r in df.iterrows():
        cant_disp = (r["cant_inicial"] or 0) + (r["cant_comprada"] or 0)
        val_disp = (r["valor_inicial"] or 0) + (r["valor_compras"] or 0)
        costos[r["insumo"]] = (val_disp / cant_disp) if cant_disp else 0
    return costos


# ---------------------------------------------------------------------------
# MANO DE OBRA (reparto por horas a centros)
# ---------------------------------------------------------------------------
def mano_obra_por_centro(desde, hasta):
    """Costo de personal repartido a centros segun horas, en el rango."""
    meses = _meses_en_rango(desde, hasta)
    res = {c: 0.0 for c in CENTROS_PRODUCTIVOS + CENTROS_APOYO}
    with get_conn() as conn:
        for mes in meses:
            df = pd.read_sql_query("SELECT * FROM personal WHERE mes=?", conn, params=(mes,))
            for _, r in df.iterrows():
                total = (r["remuneracion"] or 0) + (r["cargas"] or 0) + (r["otros"] or 0)
                horas = {
                    "01-G": r["horas_01g"] or 0, "01-P": r["horas_01p"] or 0,
                    "02": r["horas_02"] or 0, "03": r["horas_03"] or 0,
                    "04": r["horas_04"] or 0}
                suma_h = sum(horas.values())
                if suma_h > 0:
                    for c, h in horas.items():
                        res[c] += total * h / suma_h
    return res


# ---------------------------------------------------------------------------
# DEPRECIACION (NIC 16 - lineal)
# ---------------------------------------------------------------------------
def depreciacion_por_centro(desde, hasta):
    """Depreciacion lineal por centro, sumada en los meses del rango."""
    meses = _meses_en_rango(desde, hasta)
    res = {c: 0.0 for c in CENTROS_PRODUCTIVOS + CENTROS_APOYO}
    with get_conn() as conn:
        activos = pd.read_sql_query("SELECT * FROM activos", conn)
    for mes in meses:
        mes_d = date.fromisoformat(mes)
        for _, a in activos.iterrows():
            inicio = date.fromisoformat(a["inicio_uso"])
            dep_mensual = (a["costo"] - a["valor_residual"]) / a["vida_meses"]
            # activo vigente este mes?
            meses_transcurridos = (mes_d.year - inicio.year) * 12 + (mes_d.month - inicio.month)
            if 0 <= meses_transcurridos < a["vida_meses"] and a["centro"] in res:
                res[a["centro"]] += dep_mensual
    return res


# ---------------------------------------------------------------------------
# REPARTO de centros de apoyo a productivos
# ---------------------------------------------------------------------------
def _limites_mes(mes, desde, hasta):
    """Primer y ultimo dia del mes, recortados al rango [desde, hasta]."""
    import calendar
    d = date.fromisoformat(mes)
    fin = date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])
    return max(mes, desde), min(fin.isoformat(), hasta)


def aplicar_reparto(desde, hasta):
    """
    Distribuye el costo de los centros de apoyo (03 y 04) a los centros
    productivos, MES POR MES.

    Criterio (base racional y sistematica, NIC 2): proporcion de los ingresos
    netos reales de cada centro productivo en ese mes. Si un mes tiene costos de
    apoyo pero ninguna venta, se usa la regla guardada en la tabla 'reparto';
    si tampoco existe, el costo queda en su centro de origen (no se pierde).

    Devuelve (recibido por centro productivo, cedido por centro de apoyo).
    """
    recibido = {c: 0.0 for c in CENTROS_PRODUCTIVOS}
    cedido = {c: 0.0 for c in CENTROS_APOYO}
    for mes in _meses_en_rango(desde, hasta):
        d, h = _limites_mes(mes, desde, hasta)
        mo, dep, gas = mano_obra_por_centro(d, h), depreciacion_por_centro(d, h), gastos_por_centro(d, h)
        costo_apoyo = {c: mo[c] + dep[c] + gas[c] for c in CENTROS_APOYO}
        if not any(costo_apoyo.values()):
            continue

        ing = ingresos_por_centro(d, h)
        total_ing = sum(ing.values())
        proporcion = {}
        if total_ing > 0:
            base = {c: ing[c] / total_ing for c in CENTROS_PRODUCTIVOS}
            proporcion = {c: base for c in CENTROS_APOYO}
        else:
            with get_conn() as conn:
                reglas = conn.execute("SELECT * FROM reparto WHERE mes=?", (mes,)).fetchall()
            for rg in reglas:
                proporcion[rg["centro_origen"]] = {
                    "01-G": rg["pct_01g"] or 0, "01-P": rg["pct_01p"] or 0, "02": rg["pct_02"] or 0}

        for origen, monto in costo_apoyo.items():
            pct = proporcion.get(origen)
            if not monto or not pct:
                continue
            for c in CENTROS_PRODUCTIVOS:
                recibido[c] += monto * pct[c]
            cedido[origen] += monto * sum(pct.values())
    return recibido, cedido


# ---------------------------------------------------------------------------
# GASTOS del periodo (admin y ventas, no son costo del servicio)
# ---------------------------------------------------------------------------
def gastos_por_centro(desde, hasta):
    with get_conn() as conn:
        df = pd.read_sql_query(
            "SELECT centro, SUM(monto) AS total FROM gastos WHERE fecha>=? AND fecha<=? GROUP BY centro",
            conn, params=(desde, hasta))
    res = {c: 0.0 for c in CENTROS_PRODUCTIVOS + CENTROS_APOYO}
    for _, r in df.iterrows():
        if r["centro"] in res:
            res[r["centro"]] += r["total"] or 0
    return res


# ---------------------------------------------------------------------------
# ESTADO DE COSTOS (por elemento)
# ---------------------------------------------------------------------------
def estado_de_costos(desde, hasta):
    """Acumula materiales + MOD + CIF = costo del servicio prestado."""
    consumo = consumo_inventario(desde, hasta)
    materiales = consumo["consumo"]
    mo = mano_obra_por_centro(desde, hasta)
    # MOD = personal de centros productivos (01-G, 01-P, 02)
    mod = sum(mo[c] for c in CENTROS_PRODUCTIVOS)
    dep = depreciacion_por_centro(desde, hasta)
    gastos = gastos_por_centro(desde, hasta)
    # CIF del servicio = depreciacion de centros productivos
    #                  + gastos registrados en centros productivos (otros CIF)
    dep_prod = sum(dep[c] for c in CENTROS_PRODUCTIVOS)
    otros_cif = sum(gastos[c] for c in CENTROS_PRODUCTIVOS)
    cif = dep_prod + otros_cif
    costo_servicio = materiales + mod + cif
    return {
        "materiales": materiales,
        "merma": consumo["merma"],
        "mano_obra": mod,
        "cif": cif,
        "cif_depreciacion": dep_prod,
        "cif_otros": otros_cif,
        "costo_servicio": costo_servicio,
        "mo_detalle": mo,
        "dep_detalle": dep,
    }


# ---------------------------------------------------------------------------
# ESTADOS FINANCIEROS (detalle completo para pantalla y reportes oficiales)
# ---------------------------------------------------------------------------
def _gastos_por_cuenta(desde, hasta, centros):
    """Gastos del rango agrupados por cuenta contable, para los centros indicados."""
    marcas = ",".join("?" * len(centros))
    with get_conn() as conn:
        df = pd.read_sql_query(
            f"""SELECT g.cuenta AS cuenta, COALESCE(c.nombre, g.concepto) AS nombre,
                       COALESCE(c.grupo, substr(g.cuenta,1,3)) AS grupo,
                       SUM(g.monto) AS monto
                FROM gastos g LEFT JOIN cuentas c ON c.codigo = g.cuenta
                WHERE g.fecha >= ? AND g.fecha <= ? AND g.centro IN ({marcas})
                GROUP BY g.cuenta ORDER BY g.cuenta""",
            conn, params=(desde, hasta, *centros))
    return [(r["cuenta"], r["nombre"], r["grupo"] or "", float(r["monto"] or 0))
            for _, r in df.iterrows()]


def _inventario_del_mes(mes):
    """Valores de inventario de un mes: inicial, compras y final (costo promedio)."""
    with get_conn() as conn:
        df = pd.read_sql_query("SELECT * FROM inventario WHERE mes=?", conn, params=(mes,))
    ini = compras = final = 0.0
    for _, r in df.iterrows():
        cant_disp = (r["cant_inicial"] or 0) + (r["cant_comprada"] or 0)
        val_disp = (r["valor_inicial"] or 0) + (r["valor_compras"] or 0)
        cu = (val_disp / cant_disp) if cant_disp else 0
        ini += r["valor_inicial"] or 0
        compras += r["valor_compras"] or 0
        final += (r["cant_final"] or 0) * cu
    return {"inicial": ini, "compras": compras, "final": final}


def estados_financieros(desde, hasta):
    """
    Estado de costos del servicio prestado y estado de resultados por funcion,
    con todo el detalle. Cumple: ingresos - costo del servicio - gastos de
    operacion = resultado del periodo (el mismo del estado por centros).
    """
    ec = estado_de_costos(desde, hasta)
    mo, dep = ec["mo_detalle"], ec["dep_detalle"]

    # Ingresos por cuenta contable
    with get_conn() as conn:
        dfi = pd.read_sql_query(
            """SELECT p.cuenta_ingreso AS cuenta, COALESCE(c.nombre, p.nombre) AS nombre,
                      SUM(v.cantidad * v.precio_unit - v.descuento) AS monto
               FROM ventas v JOIN productos p ON p.codigo = v.producto
               LEFT JOIN cuentas c ON c.codigo = p.cuenta_ingreso
               WHERE v.fecha >= ? AND v.fecha <= ?
               GROUP BY p.cuenta_ingreso ORDER BY p.cuenta_ingreso""",
            conn, params=(desde, hasta))
    ingresos_det = [(r["cuenta"], r["nombre"], float(r["monto"] or 0)) for _, r in dfi.iterrows()]
    ingresos = sum(x[2] for x in ingresos_det)

    # Conciliacion de inventario (solo tiene sentido para un mes)
    meses = _meses_en_rango(desde, hasta)
    inventario = _inventario_del_mes(meses[0]) if len(meses) == 1 else None

    # Gastos de operacion: centros de apoyo (03 administracion, 04 marketing y ventas)
    def _bloque(centro, cuenta_personal, nombre_personal, cuenta_dep, nombre_dep):
        lineas = []
        if mo.get(centro, 0):
            lineas.append((cuenta_personal, nombre_personal, mo[centro]))
        if dep.get(centro, 0):
            lineas.append((cuenta_dep, nombre_dep, dep[centro]))
        lineas += [(c, n, mto) for c, n, _g, mto in _gastos_por_cuenta(desde, hasta, [centro])]
        return lineas

    gastos_admin = _bloque("03", "6.1.01-02", "Salarios y cargas sociales administrativos",
                           "6.1.18", "Depreciación de mobiliario y equipo administrativo")
    gastos_ventas = _bloque("04", "6.2", "Salarios y cargas sociales de ventas",
                            "6.2", "Depreciación de equipo de ventas")
    gastos_operacion = sum(x[2] for x in gastos_admin + gastos_ventas)

    utilidad_bruta = ingresos - ec["costo_servicio"]
    utilidad_operacion = utilidad_bruta - gastos_operacion

    return {
        "ingresos_detalle": ingresos_det,
        "ingresos": ingresos,
        "inventario": inventario,
        "materiales": ec["materiales"],
        "merma": ec["merma"],
        "mod_detalle": [("01-G", "Entrenamiento general", mo.get("01-G", 0)),
                        ("01-P", "Entrenamiento personal", mo.get("01-P", 0)),
                        ("02", "Barra de batidos", mo.get("02", 0))],
        "mano_obra": ec["mano_obra"],
        "cif_detalle": (
            [("5.1.06", "Depreciación de equipo de entrenamiento",
              dep.get("01-G", 0) + dep.get("01-P", 0)),
             ("5.2.10", "Depreciación de equipo de batidos y refrigeración", dep.get("02", 0))]
            + [(c, n, mto) for c, n, _g, mto in _gastos_por_cuenta(desde, hasta, CENTROS_PRODUCTIVOS)]),
        "cif": ec["cif"],
        "costo_servicio": ec["costo_servicio"],
        "utilidad_bruta": utilidad_bruta,
        "gastos_admin": gastos_admin,
        "gastos_ventas": gastos_ventas,
        "gastos_operacion": gastos_operacion,
        "utilidad_operacion": utilidad_operacion,
    }


# ---------------------------------------------------------------------------
# ESTADO DE RESULTADOS por centro
# ---------------------------------------------------------------------------
def estado_resultados(desde, hasta):
    """Estado de resultados completo por centro, con reparto aplicado."""
    ingresos = ingresos_por_centro(desde, hasta)
    consumo = consumo_inventario(desde, hasta)
    mo = mano_obra_por_centro(desde, hasta)
    dep = depreciacion_por_centro(desde, hasta)
    gastos = gastos_por_centro(desde, hasta)

    centros = CENTROS_PRODUCTIVOS + CENTROS_APOYO
    filas = {}

    # El consumo de inventario pertenece al centro 02 (barra)
    consumo_centro = {c: 0.0 for c in centros}
    consumo_centro["02"] = consumo["consumo"]

    # Resultado antes de reparto por centro
    res_antes = {}
    for c in centros:
        ing = ingresos.get(c, 0)
        mc = ing - consumo_centro[c]
        personal = mo.get(c, 0)
        deprec = dep.get(c, 0)
        gasto = gastos.get(c, 0)
        res_antes[c] = mc - personal - deprec - gasto
        filas[c] = {
            "ingresos": ing, "consumo": consumo_centro[c], "margen_contrib": mc,
            "personal": personal, "depreciacion": deprec, "gastos_fijos": gasto,
            "resultado_antes": res_antes[c]}

    # Reparto mes por mes: los centros de apoyo ceden su costo a los productivos.
    # Lo que no se pueda repartir queda en el centro de apoyo, asi el total cuadra siempre.
    recibido, cedido = aplicar_reparto(desde, hasta)

    for c in centros:
        if c in CENTROS_PRODUCTIVOS:
            filas[c]["reparto"] = -recibido[c]          # recibe carga = resta
        else:
            filas[c]["reparto"] = cedido[c]             # cede costo = suma
        filas[c]["resultado_despues"] = res_antes[c] + filas[c]["reparto"]

    total = {
        "ingresos": sum(ingresos.values()),
        "consumo": consumo["consumo"],
        "margen_contrib": sum(f["margen_contrib"] for f in filas.values()),
        "personal": sum(mo.values()),
        "depreciacion": sum(dep.values()),
        "gastos_fijos": sum(gastos.values()),
        "resultado_despues": sum(f["resultado_despues"] for f in filas.values()),
    }
    return {"centros": filas, "total": total}


# ---------------------------------------------------------------------------
# COSTEO POR SERVICIO (ordenes especificas)
# ---------------------------------------------------------------------------
def _unidades_por_centro(desde, hasta):
    """Unidades de servicio vendidas por centro productivo (socios, sesiones, productos de barra)."""
    with get_conn() as conn:
        df = pd.read_sql_query(
            """SELECT p.centro AS centro, SUM(v.cantidad) AS unidades
               FROM ventas v JOIN productos p ON p.codigo = v.producto
               WHERE v.fecha >= ? AND v.fecha <= ? GROUP BY p.centro""",
            conn, params=(desde, hasta))
    res = {c: 0.0 for c in CENTROS_PRODUCTIVOS}
    for _, r in df.iterrows():
        if r["centro"] in res:
            res[r["centro"]] = float(r["unidades"] or 0)
    return res


def _limites_de_mes(mes):
    import calendar
    d = date.fromisoformat(mes)
    return mes, date(d.year, d.month, calendar.monthrange(d.year, d.month)[1]).isoformat()


def aplicacion_cif(mes):
    """
    Tasa predeterminada de CIF por centro y su comparacion con el CIF real del mes.

    tasa = CIF presupuestado del centro / capacidad normal (NIC 2, parr. 13).
    El CIF presupuestado es la depreciacion mensual de los equipos del centro
    (costo fijo conocido). CIF aplicado = tasa x unidades reales.
    Diferencia = aplicado - real: positiva es sobreaplicacion, negativa subaplicacion
    (la subaplicacion por capacidad ociosa se reconoce como gasto del periodo, NIC 2).
    """
    d, h = _limites_de_mes(mes)
    real_dep = depreciacion_por_centro(d, h)
    real_gas = gastos_por_centro(d, h)
    unidades = _unidades_por_centro(d, h)
    res = {}
    for c in CENTROS_PRODUCTIVOS:
        capacidad = float(get_param(f"capacidad_{c}", "0") or 0)
        presupuestado = real_dep[c]               # depreciacion: fija y conocida de antemano
        tasa = (presupuestado / capacidad) if capacidad else 0.0
        aplicado = tasa * unidades[c]
        real = real_dep[c] + real_gas[c]
        res[c] = {"capacidad": capacidad, "unidades": unidades[c], "presupuestado": presupuestado,
                  "tasa": tasa, "aplicado": aplicado, "real": real, "diferencia": aplicado - real}
    return res


def costeo_producto(codigo, mes):
    """
    Costo unitario de un servicio o producto (orden especifica) en un mes:
      materiales directos (receta a costo promedio, NIC 2)
    + mano de obra directa (MOD real del centro / unidades vendidas del centro)
    + CIF aplicado (tasa predeterminada del centro sobre capacidad normal)
    = costo unitario del servicio
    """
    costos_ins = costo_unitario_insumos(mes)
    with get_conn() as conn:
        prod = conn.execute("SELECT * FROM productos WHERE codigo=?", (codigo,)).fetchone()
        recetas = pd.read_sql_query(
            "SELECT * FROM recetas WHERE producto=?", conn, params=(codigo,))
    if prod is None:
        return None
    centro = prod["centro"]

    insumos = 0.0
    detalle_ins = []
    for _, r in recetas.iterrows():
        cu = costos_ins.get(r["insumo"], 0)
        sub = cu * r["cant_porcion"]
        insumos += sub
        detalle_ins.append({"insumo": r["insumo"], "cant": r["cant_porcion"],
                            "costo_unit": cu, "subtotal": sub})

    d, h = _limites_de_mes(mes)
    unidades = _unidades_por_centro(d, h).get(centro, 0)
    mod_centro = mano_obra_por_centro(d, h).get(centro, 0)
    mod_u = (mod_centro / unidades) if unidades else 0.0
    cif_u = aplicacion_cif(mes).get(centro, {}).get("tasa", 0.0)
    costo = insumos + mod_u + cif_u
    precio = prod["precio_ref"]
    return {
        "producto": prod["nombre"], "centro": centro, "precio": precio,
        "insumos": insumos, "mod": mod_u, "cif": cif_u,
        "costo_total": costo,
        "margen_contribucion": precio - insumos,     # precio - costo variable
        "margen": precio - costo,                    # precio - costo unitario del servicio
        "unidades_centro": unidades,
        "detalle": pd.DataFrame(detalle_ins)}


def registrar_reparto_real():
    """
    Guarda en la tabla 'reparto' los porcentajes reales de ingresos de cada mes,
    que son los que usa el calculo. Asi la tabla documenta el criterio aplicado.
    """
    with get_conn() as conn:
        meses = [r[0] for r in conn.execute(
            "SELECT DISTINCT substr(fecha,1,7) || '-01' FROM ventas ORDER BY 1").fetchall()]
    filas = []
    for mes in meses:
        d, h = _limites_de_mes(mes)
        ing = ingresos_por_centro(d, h)
        total = sum(ing.values())
        if not total:
            continue
        p = {c: round(ing[c] / total, 6) for c in CENTROS_PRODUCTIVOS}
        for origen, nombre in (("03", "administración"), ("04", "marketing y ventas")):
            filas.append((mes, origen,
                          f"Prorrateo de {nombre} según ingresos netos reales del mes (NIC 2)",
                          p["01-G"], p["01-P"], p["02"]))
    with get_conn() as conn:
        conn.execute("DELETE FROM reparto")
        conn.executemany("INSERT INTO reparto (mes,centro_origen,criterio,pct_01g,pct_01p,pct_02) "
                         "VALUES (?,?,?,?,?,?)", filas)
    return len(filas)


# ---------------------------------------------------------------------------
# PUNTO DE EQUILIBRIO
# ---------------------------------------------------------------------------
def punto_equilibrio(desde, hasta):
    er = estado_resultados(desde, hasta)
    ingresos = er["total"]["ingresos"]
    consumo = er["total"]["consumo"]  # costo variable principal
    mc = ingresos - consumo
    mc_pct = (mc / ingresos) if ingresos else 0
    # costos fijos = personal + depreciacion + gastos
    costos_fijos = er["total"]["personal"] + er["total"]["depreciacion"] + er["total"]["gastos_fijos"]
    pe_ventas = (costos_fijos / mc_pct) if mc_pct else 0
    return {
        "ingresos": ingresos, "costos_fijos": costos_fijos,
        "margen_contrib": mc, "mc_pct": mc_pct,
        "pe_ventas": pe_ventas,
        "margen_seguridad": (ingresos - pe_ventas),
        "margen_seguridad_pct": ((ingresos - pe_ventas) / ingresos) if ingresos else 0}


# ---------------------------------------------------------------------------
# INDICADORES
# ---------------------------------------------------------------------------
def indicadores(desde, hasta):
    er = estado_resultados(desde, hasta)
    meses = _meses_en_rango(desde, hasta)
    with get_conn() as conn:
        act = pd.read_sql_query(
            "SELECT SUM(clientes_activos) AS cli, SUM(visitas) AS vis, SUM(sesiones) AS ses "
            "FROM actividad WHERE mes IN ({})".format(",".join("?" * len(meses))),
            conn, params=meses)
    clientes = int(act["cli"][0] or 0)
    costo_total = er["total"]["personal"] + er["total"]["depreciacion"] + \
        er["total"]["gastos_fijos"] + er["total"]["consumo"]
    return {
        "ingresos": er["total"]["ingresos"],
        "costo_total": costo_total,
        "resultado": er["total"]["resultado_despues"],
        "clientes_activos": clientes,
        "costo_por_cliente": (costo_total / clientes) if clientes else 0,
        "margen_pct": (er["total"]["resultado_despues"] / er["total"]["ingresos"])
                      if er["total"]["ingresos"] else 0,
    }
