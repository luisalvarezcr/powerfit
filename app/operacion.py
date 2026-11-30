"""
Operacion mensual: controles de calidad de la informacion, preparacion de un mes nuevo y
cierre / reapertura de meses.
"""
import calendar
from datetime import date, datetime

import db
import edicion as ed
import motor_costos as m

OK, ADV, ERR = "OK", "Advertencia", "Error"


def limites(mes):
    d = date.fromisoformat(mes)
    return mes, date(d.year, d.month, calendar.monthrange(d.year, d.month)[1]).isoformat()


def mes_anterior(mes):
    d = date.fromisoformat(mes)
    y, mo = (d.year - 1, 12) if d.month == 1 else (d.year, d.month - 1)
    return f"{y:04d}-{mo:02d}-01"


def mes_siguiente(mes):
    d = date.fromisoformat(mes)
    y, mo = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return f"{y:04d}-{mo:02d}-01"


def meses_con_datos():
    """Meses que tienen ventas, gastos, personal, inventario o actividad."""
    with db.get_conn() as conn:
        filas = conn.execute("""
            SELECT substr(fecha,1,7) || '-01' FROM ventas UNION
            SELECT substr(fecha,1,7) || '-01' FROM gastos UNION
            SELECT mes FROM personal UNION SELECT mes FROM inventario UNION SELECT mes FROM actividad
            ORDER BY 1""").fetchall()
    return [r[0] for r in filas if r[0]]


def _inventario(conn, mes):
    """{insumo: dict con cantidades, valores, costo promedio, consumo y valor final}."""
    res = {}
    for r in conn.execute("SELECT * FROM inventario WHERE mes=?", (mes,)).fetchall():
        disp = (r["cant_inicial"] or 0) + (r["cant_comprada"] or 0)
        val = (r["valor_inicial"] or 0) + (r["valor_compras"] or 0)
        cu = val / disp if disp else 0
        res[r["insumo"]] = {"ini": r["cant_inicial"] or 0, "val_ini": r["valor_inicial"] or 0,
                            "comp": r["cant_comprada"] or 0, "disp": disp, "cu": cu,
                            "final": r["cant_final"] or 0, "merma": r["merma"] or 0,
                            "consumo": disp - (r["cant_final"] or 0),
                            "val_final": (r["cant_final"] or 0) * cu}
    return res


# ---------------------------------------------------------------------------
# Controles
# ---------------------------------------------------------------------------
def controles_mes(mes):
    """Lista de (control, estado, detalle)."""
    d, h = limites(mes)
    res = []
    with db.get_conn() as conn:
        ventas = conn.execute("""SELECT v.*, p.centro, p.tipo FROM ventas v JOIN productos p ON p.codigo=v.producto
                                 WHERE v.fecha>=? AND v.fecha<=?""", (d, h)).fetchall()
        n_gastos = conn.execute("SELECT COUNT(*) FROM gastos WHERE fecha>=? AND fecha<=?", (d, h)).fetchone()[0]
        personal = conn.execute("SELECT * FROM personal WHERE mes=?", (mes,)).fetchall()
        act = conn.execute("SELECT * FROM actividad WHERE mes=?", (mes,)).fetchone()
        inv = _inventario(conn, mes)
        inv_prev = _inventario(conn, mes_anterior(mes))
        recetas = conn.execute("SELECT producto, insumo, cant_porcion FROM recetas").fetchall()
        nombres = {r[0]: r[1] for r in conn.execute("SELECT codigo, nombre FROM insumos").fetchall()}

    # 1. Ventas
    res.append(("Ventas registradas", OK if ventas else ERR,
                f"{len(ventas)} registro(s)." if ventas else "No hay ventas en el mes."))
    malas = [v["id"] for v in ventas if (v["precio_unit"] or 0) <= 0
             or (v["descuento"] or 0) > (v["cantidad"] or 0) * (v["precio_unit"] or 0)]
    res.append(("Precios y descuentos de las ventas", ADV if malas else OK,
                f"Revisar las ventas con ID {', '.join(map(str, malas[:10]))}." if malas
                else "Todas las ventas tienen precio y un descuento válido."))

    # 2. Gastos
    res.append(("Gastos registrados", OK if n_gastos else ADV,
                f"{n_gastos} registro(s)." if n_gastos else "No hay gastos en el mes. Revisá alquiler y servicios."))

    # 3. Personal
    sin_horas = [p["persona"] for p in personal
                 if sum((p[c] or 0) for c in ("horas_01g", "horas_01p", "horas_02", "horas_03", "horas_04")) <= 0]
    if not personal:
        res.append(("Personal del mes", ERR, "No hay personal registrado: el costo saldría sin mano de obra."))
    else:
        res.append(("Personal del mes", ERR if sin_horas else OK,
                    f"Sin horas asignadas: {', '.join(sin_horas)}." if sin_horas
                    else f"{len(personal)} persona(s) con horas por centro."))

    # 4. Inventario
    ventas_barra = sum(v["cantidad"] for v in ventas if v["centro"] == "02")
    if not inv:
        res.append(("Inventario del mes", ERR if ventas_barra else ADV,
                    "No hay inventario registrado." + (" La barra tiene ventas." if ventas_barra else "")))
    else:
        consumo_total = sum(x["consumo"] for x in inv.values())
        if ventas_barra and consumo_total <= 0:
            res.append(("Conteo físico del inventario", ERR,
                        "El inventario final es igual al disponible: falta registrar el conteo físico."))
        else:
            res.append(("Conteo físico del inventario", OK, f"{len(inv)} insumo(s) con conteo."))
        fisico = [nombres.get(k, k) for k, x in inv.items() if x["final"] + x["merma"] > x["disp"] + 1e-9]
        res.append(("Coherencia de cantidades", ERR if fisico else OK,
                    f"Final más merma supera lo disponible en: {', '.join(fisico)}." if fisico
                    else "El inventario final y la merma no superan lo disponible."))
        if inv_prev:
            saltos = [nombres.get(k, k) for k, x in inv.items() if k in inv_prev and (
                abs(x["ini"] - inv_prev[k]["final"]) > 0.001 or abs(x["val_ini"] - inv_prev[k]["val_final"]) > 1)]
            res.append(("Continuidad del inventario", ERR if saltos else OK,
                        f"El inicial no coincide con el final del mes anterior en: {', '.join(saltos)}." if saltos
                        else "El inventario inicial coincide con el final del mes anterior."))
        # Consumo real (sin merma) frente al teorico de las recetas
        vend = {}
        for v in ventas:
            vend[v["producto"]] = vend.get(v["producto"], 0) + (v["cantidad"] or 0)
        teorico = {}
        for r in recetas:
            teorico[r["insumo"]] = teorico.get(r["insumo"], 0) + r["cant_porcion"] * vend.get(r["producto"], 0)
        desvios = []
        for k, x in inv.items():
            t = teorico.get(k, 0)
            real = x["consumo"] - x["merma"]
            if t > 0 and abs(real - t) / t > 0.15:
                desvios.append(f"{nombres.get(k, k)} ({(real - t) / t:+.0%})")
        res.append(("Consumo real frente a recetas", ADV if desvios else OK,
                    f"Diferencia mayor a 15 %: {', '.join(desvios)}. Revisá conteo, recetas o merma." if desvios
                    else "El consumo de insumos coincide con las recetas (diferencia de 15 % o menos)."))

    # 5. Recetas de los productos de barra vendidos
    con_receta = {r["producto"] for r in recetas}
    sin_receta = sorted({v["producto"] for v in ventas if v["centro"] == "02" and v["producto"] not in con_receta})
    res.append(("Recetas de la barra", ADV if sin_receta else OK,
                f"Vendidos sin receta: {', '.join(sin_receta)}." if sin_receta
                else "Todos los productos de barra vendidos tienen receta."))

    # 6. Actividad
    res.append(("Clientes activos", OK if act and (act["clientes_activos"] or 0) > 0 else ADV,
                f"{act['clientes_activos']} socios." if act and (act["clientes_activos"] or 0) > 0
                else "No se registró el número de clientes activos."))

    # 7. Cuadre de los estados
    ef = m.estados_financieros(d, h)
    er = m.estado_resultados(d, h)
    dif = abs(ef["utilidad_operacion"] - er["total"]["resultado_despues"])
    res.append(("Cuadre de los estados", OK if dif < 0.5 else ERR,
                "El estado de costos, el de resultados y el de centros dan la misma utilidad." if dif < 0.5
                else f"Diferencia de {dif:,.2f} entre estados."))
    sin_repartir = sum(er["centros"][c]["resultado_despues"] for c in ("03", "04"))
    if abs(sin_repartir) > 0.5:
        res.append(("Reparto de centros de apoyo", ADV,
                    "Hay costos de Administración o Marketing sin repartir porque el mes no tiene ventas."))
    return res


def puede_cerrarse(controles):
    return not any(estado == ERR for _c, estado, _d in controles)


# ---------------------------------------------------------------------------
# Cierre y reapertura
# ---------------------------------------------------------------------------
def cerrar_mes(mes):
    with db.get_conn() as conn:
        conn.execute("INSERT OR REPLACE INTO cierres (mes, fecha_cierre) VALUES (?,?)",
                     (mes, datetime.now().strftime("%Y-%m-%d %H:%M")))
        ed.registrar_bitacora(conn, "cierres", "cierre", f"Mes {mes[:7]} cerrado")


def reabrir_mes(mes):
    with db.get_conn() as conn:
        conn.execute("DELETE FROM cierres WHERE mes=?", (mes,))
        ed.registrar_bitacora(conn, "cierres", "reapertura", f"Mes {mes[:7]} reabierto")


# ---------------------------------------------------------------------------
# Preparar un mes nuevo a partir del anterior
# ---------------------------------------------------------------------------
def preparar_mes(mes, personal=True, gastos_fijos=True, inventario=True, actividad=True):
    """Copia la estructura del mes anterior. No duplica lo que ya exista en el mes nuevo."""
    if mes in ed.meses_cerrados():
        return ["El mes está cerrado."]
    prev = mes_anterior(mes)
    d_prev, h_prev = limites(prev)
    _, ultimo_dia = limites(mes)
    hechos = []
    ed.respaldo_automatico()
    with db.get_conn() as conn:
        if personal and not conn.execute("SELECT 1 FROM personal WHERE mes=?", (mes,)).fetchone():
            filas = conn.execute("SELECT * FROM personal WHERE mes=?", (prev,)).fetchall()
            for p in filas:
                conn.execute("""INSERT INTO personal (mes,persona,puesto,remuneracion,cargas,otros,
                                horas_01g,horas_01p,horas_02,horas_03,horas_04) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                             (mes, p["persona"], p["puesto"], p["remuneracion"], p["cargas"], p["otros"],
                              p["horas_01g"], p["horas_01p"], p["horas_02"], p["horas_03"], p["horas_04"]))
            hechos.append(f"Personal: {len(filas)} persona(s) copiadas.")
        if gastos_fijos:
            filas = conn.execute("SELECT * FROM gastos WHERE fecha>=? AND fecha<=? AND comportamiento='Fijo'",
                                 (d_prev, h_prev)).fetchall()
            existentes = {(g["concepto"], g["cuenta"]) for g in conn.execute(
                "SELECT concepto, cuenta FROM gastos WHERE fecha>=? AND fecha<=?", limites(mes)).fetchall()}
            n = 0
            for g in filas:
                if (g["concepto"], g["cuenta"]) in existentes:
                    continue
                dia = min(int(g["fecha"][8:10]), int(ultimo_dia[8:10]))
                conn.execute("""INSERT INTO gastos (fecha,comprobante,proveedor,concepto,cuenta,centro,
                                comportamiento,monto,notas) VALUES (?,?,?,?,?,?,?,?,?)""",
                             (f"{mes[:8]}{dia:02d}", "", g["proveedor"], g["concepto"], g["cuenta"], g["centro"],
                              "Fijo", g["monto"], f"Copiado de {prev[:7]}: confirmar el monto con el comprobante"))
                n += 1
            hechos.append(f"Gastos fijos: {n} copiado(s); confirmá los montos.")
        if inventario and not conn.execute("SELECT 1 FROM inventario WHERE mes=?", (mes,)).fetchone():
            inv = _inventario(conn, prev)
            for insumo, x in inv.items():
                conn.execute("""INSERT INTO inventario (mes,insumo,cant_inicial,valor_inicial,cant_comprada,
                                valor_compras,cant_final,merma) VALUES (?,?,?,?,?,?,?,?)""",
                             (mes, insumo, x["final"], round(x["val_final"], 2), 0, 0, x["final"], 0))
            hechos.append(f"Inventario: {len(inv)} insumo(s) con el saldo final de {prev[:7]} como inicial. "
                          "Registrá las compras y el conteo final.")
        if actividad and not conn.execute("SELECT 1 FROM actividad WHERE mes=?", (mes,)).fetchone():
            a = conn.execute("SELECT * FROM actividad WHERE mes=?", (prev,)).fetchone()
            if a:
                conn.execute("""INSERT INTO actividad (mes,clientes_activos,visitas,clases,sesiones,
                                horas_personales,notas) VALUES (?,?,?,?,?,?,?)""",
                             (mes, a["clientes_activos"], 0, 0, 0, 0, f"Copiado de {prev[:7]}: actualizar"))
                hechos.append("Clientes activos: copiado del mes anterior; actualizalo.")
        ed.registrar_bitacora(conn, "mes", "preparación", f"Mes {mes[:7]}: " + " ".join(hechos))
    return hechos or ["No había nada que copiar."]
