"""Captura de datos del mes: ventas, gastos, personal, inventario y clientes activos."""
import pandas as pd
import streamlit as st

import db
import edicion as ed
import motor_costos as m
import operacion as op
import utils as u

st.set_page_config(page_title="Captura de datos · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)
cc = st.column_config

st.title("Captura de datos")
st.caption("Registro y corrección de la información de cada mes. Editá directamente en las tablas "
           "y confirmá con **Guardar cambios**.")

# ---------------------------------------------------------------- mes de trabajo
meses = op.meses_con_datos()
siguiente = op.mes_siguiente(meses[-1]) if meses else u.rango_datos()[0]
opciones = meses + [siguiente]


def etiqueta_mes(mes):
    texto = f"{u.MESES_ES[int(mes[5:7])].capitalize()} {mes[:4]}"
    return f"{texto} (mes nuevo)" if mes not in meses else texto


mes = st.selectbox("Mes de trabajo", opciones, index=len(meses) - 1 if meses else 0,
                   format_func=etiqueta_mes)
d_mes, h_mes = op.limites(mes)
cerrado = mes in ed.meses_cerrados()

if mes not in meses:
    st.info(f"**{etiqueta_mes(mes)}** todavía no tiene información. Podés preparar el mes a partir de "
            f"{etiqueta_mes(op.mes_anterior(mes))} y luego completar o corregir lo necesario.")
    with st.form("preparar"):
        c1, c2 = st.columns(2)
        o_per = c1.checkbox("Copiar el personal (salarios y horas)", value=True)
        o_gas = c1.checkbox("Copiar los gastos fijos (alquiler, servicios, publicidad)", value=True)
        o_inv = c2.checkbox("Iniciar el inventario con el saldo final del mes anterior", value=True)
        o_act = c2.checkbox("Copiar los clientes activos", value=True)
        if st.form_submit_button("Preparar mes", type="primary"):
            for linea in op.preparar_mes(mes, o_per, o_gas, o_inv, o_act):
                st.success(linea)
            st.rerun()
    st.caption("También podés empezar a registrar directamente en las pestañas de abajo.")

if cerrado:
    st.warning("🔒 Este mes está **cerrado**: se puede consultar pero no modificar. "
               "Para corregirlo, reabrilo en **Controles y cierre**.")


def en_mes(fila, campo="fecha"):
    return fila.get(campo) is not None and d_mes <= fila[campo] <= h_mes


with db.get_conn() as conn:
    productos = pd.read_sql_query("SELECT codigo, nombre, centro, precio_ref FROM productos ORDER BY codigo", conn)
    cuentas = pd.read_sql_query("SELECT codigo, nombre FROM cuentas WHERE grupo LIKE '5%' OR grupo LIKE '6%' "
                                "ORDER BY codigo", conn)
    insumos = pd.read_sql_query("SELECT codigo, nombre, unidad FROM insumos ORDER BY codigo", conn)
    centros = [r[0] for r in conn.execute("SELECT codigo FROM centros ORDER BY codigo").fetchall()]

t_ven, t_gas, t_per, t_inv, t_act = st.tabs(
    ["🧾 Ventas", "💸 Gastos", "👥 Personal", "📦 Inventario", "🙋 Clientes activos"])

# ================================================================= VENTAS
with t_ven:
    with db.get_conn() as conn:
        dv = pd.read_sql_query("""SELECT id, fecha, comprobante, cliente, producto, cantidad, precio_unit, descuento
                                  FROM ventas WHERE fecha>=? AND fecha<=? ORDER BY fecha, id""",
                               conn, params=(d_mes, h_mes))
    dv["fecha"] = pd.to_datetime(dv["fecha"]).dt.date
    precios = dict(zip(productos["codigo"], productos["precio_ref"]))

    def validar_venta(f, conn):
        e = []
        if not en_mes(f):
            e.append(f"la fecha debe estar dentro de {etiqueta_mes(mes)}")
        if f.get("producto") not in precios:
            e.append("elegí un producto del catálogo")
        if not f.get("cantidad") or f["cantidad"] <= 0:
            e.append("la cantidad debe ser mayor que 0")
        if not f.get("precio_unit"):
            f["precio_unit"] = precios.get(f.get("producto"), 0)      # precio del catalogo
        if (f.get("precio_unit") or 0) < 0:
            e.append("el precio no puede ser negativo")
        f["descuento"] = f.get("descuento") or 0
        if f["descuento"] < 0 or f["descuento"] > (f.get("cantidad") or 0) * (f.get("precio_unit") or 0):
            e.append("el descuento debe estar entre 0 y el total de la línea")
        return e

    ed.tabla_editable(
        st, dv, "ventas", "ventas", "id",
        {"fecha": "fecha", "comprobante": "texto", "cliente": "texto", "producto": "texto",
         "cantidad": "numero", "precio_unit": "numero", "descuento": "numero"},
        {"id": cc.NumberColumn("ID", width="small"),
         "fecha": cc.DateColumn("Fecha", format="DD/MM/YYYY", required=True),
         "comprobante": cc.TextColumn("Comprobante"),
         "cliente": cc.TextColumn("Cliente / referencia"),
         "producto": cc.SelectboxColumn("Producto", options=list(precios), required=True),
         "cantidad": cc.NumberColumn("Cantidad", min_value=0, step=1, required=True),
         "precio_unit": cc.NumberColumn("Precio unitario", min_value=0, format="localized",
                                        help="Sin IVA. En blanco o 0 = precio del catálogo."),
         "descuento": cc.NumberColumn("Descuento", min_value=0, format="localized")},
        validar=validar_venta, mes_fila=lambda f: ed.mes_de(f["fecha"]) if f.get("fecha") else mes,
        bloqueada=cerrado, despues=m.registrar_reparto_real,
        ayuda="Una fila por venta (o por grupo de ventas iguales del mismo día). Montos sin IVA.")
    if not dv.empty:
        neto = (dv["cantidad"] * dv["precio_unit"] - dv["descuento"]).sum()
        st.metric("Ingresos netos registrados en el mes", u.crc(neto))
    with st.expander("Productos del catálogo"):
        st.dataframe(productos.rename(columns={"codigo": "Código", "nombre": "Producto", "centro": "Centro",
                                               "precio_ref": "Precio"}), hide_index=True, use_container_width=True)

# ================================================================= GASTOS
with t_gas:
    with db.get_conn() as conn:
        dg = pd.read_sql_query("""SELECT id, fecha, comprobante, proveedor, concepto, cuenta, centro,
                                  comportamiento, monto, notas FROM gastos WHERE fecha>=? AND fecha<=?
                                  ORDER BY fecha, id""", conn, params=(d_mes, h_mes))
    dg["fecha"] = pd.to_datetime(dg["fecha"]).dt.date
    cods_cuenta = list(cuentas["codigo"])

    def validar_gasto(f, conn):
        e = []
        if not en_mes(f):
            e.append(f"la fecha debe estar dentro de {etiqueta_mes(mes)}")
        if not f.get("concepto"):
            e.append("escribí el concepto")
        if f.get("cuenta") not in cods_cuenta:
            e.append("elegí una cuenta de costo (5.x) o de gasto (6.x)")
        if f.get("centro") not in centros:
            e.append("elegí el centro de costo")
        if f.get("comportamiento") not in ("Fijo", "Variable"):
            e.append("indicá si el gasto es Fijo o Variable")
        if not f.get("monto") or f["monto"] <= 0:
            e.append("el monto debe ser mayor que 0")
        return e

    ed.tabla_editable(
        st, dg, "gastos", "gastos", "id",
        {"fecha": "fecha", "comprobante": "texto", "proveedor": "texto", "concepto": "texto",
         "cuenta": "texto", "centro": "texto", "comportamiento": "texto", "monto": "numero", "notas": "texto"},
        {"id": cc.NumberColumn("ID", width="small"),
         "fecha": cc.DateColumn("Fecha", format="DD/MM/YYYY", required=True),
         "comprobante": cc.TextColumn("Comprobante"), "proveedor": cc.TextColumn("Proveedor"),
         "concepto": cc.TextColumn("Concepto", required=True),
         "cuenta": cc.SelectboxColumn("Cuenta", options=cods_cuenta, required=True),
         "centro": cc.SelectboxColumn("Centro", options=centros, required=True),
         "comportamiento": cc.SelectboxColumn("Comportamiento", options=["Fijo", "Variable"], required=True),
         "monto": cc.NumberColumn("Monto", min_value=0, format="localized", required=True),
         "notas": cc.TextColumn("Notas")},
        validar=validar_gasto, mes_fila=lambda f: ed.mes_de(f["fecha"]) if f.get("fecha") else mes,
        bloqueada=cerrado,
        ayuda="Gastos generales en 03, publicidad en 04; mantenimiento o materiales de un área productiva "
              "en su centro (01-G, 01-P o 02). Montos sin IVA.")
    with st.expander("Cuentas contables disponibles"):
        st.dataframe(cuentas.rename(columns={"codigo": "Código", "nombre": "Cuenta"}),
                     hide_index=True, use_container_width=True)

# ================================================================= PERSONAL
with t_per:
    with db.get_conn() as conn:
        dp = pd.read_sql_query("""SELECT id, mes, persona, puesto, remuneracion, cargas, otros,
                                  horas_01g, horas_01p, horas_02, horas_03, horas_04
                                  FROM personal WHERE mes=? ORDER BY id""", conn, params=(mes,))
    HORAS = ["horas_01g", "horas_01p", "horas_02", "horas_03", "horas_04"]

    def validar_personal(f, conn):
        f["mes"] = mes
        e = []
        if not f.get("persona"):
            e.append("escribí el nombre de la persona")
        for c in ("remuneracion", "cargas", "otros", *HORAS):
            f[c] = f.get(c) or 0
            if f[c] < 0:
                e.append("los montos y las horas no pueden ser negativos")
                break
        if sum(f[c] for c in HORAS) <= 0:
            e.append("asigná horas al menos a un centro")
        otro = conn.execute("SELECT id FROM personal WHERE mes=? AND persona=? AND id IS NOT ?",
                            (mes, f.get("persona"), f.get("id"))).fetchone()
        if otro:
            e.append("esa persona ya está registrada en el mes")
        return e

    ed.tabla_editable(
        st, dp, "personal", "personal", "id",
        {"mes": "fecha", "persona": "texto", "puesto": "texto", "remuneracion": "numero", "cargas": "numero",
         "otros": "numero", **{h: "numero" for h in HORAS}},
        {"id": cc.NumberColumn("ID", width="small"),
         "persona": cc.TextColumn("Persona", required=True), "puesto": cc.TextColumn("Puesto"),
         "remuneracion": cc.NumberColumn("Salario", min_value=0, format="localized"),
         "cargas": cc.NumberColumn("Cargas y provisiones", min_value=0, format="localized",
                                   help="Cargas sociales, aguinaldo y vacaciones del mes"),
         "otros": cc.NumberColumn("Otros costos", min_value=0, format="localized"),
         "horas_01g": cc.NumberColumn("Horas 01-G", min_value=0), "horas_01p": cc.NumberColumn("Horas 01-P", min_value=0),
         "horas_02": cc.NumberColumn("Horas 02", min_value=0), "horas_03": cc.NumberColumn("Horas 03", min_value=0),
         "horas_04": cc.NumberColumn("Horas 04", min_value=0)},
        validar=validar_personal, mes_fila=lambda f: mes, bloqueada=cerrado,
        mostrar=["id", "persona", "puesto", "remuneracion", "cargas", "otros", *HORAS],
        ayuda="Una fila por persona. El costo se reparte entre centros según las horas: 01-G entrenamiento "
              "general, 01-P personal, 02 barra, 03 administración y limpieza, 04 marketing.")
    if not dp.empty:
        total = dp[["remuneracion", "cargas", "otros"]].sum(axis=1)
        suma_h = dp[HORAS].sum(axis=1).replace(0, float("nan"))
        resumen = pd.DataFrame({"Persona": dp["persona"], "Costo del mes": total.apply(u.crc)})
        for h, nombre in zip(HORAS, ["01-G", "01-P", "02", "03", "04"]):
            resumen[nombre] = (total * dp[h] / suma_h).fillna(0).apply(u.crc)
        st.markdown("**Costo asignado a cada centro**")
        st.dataframe(resumen, hide_index=True, use_container_width=True)

# ================================================================= INVENTARIO
with t_inv:
    with db.get_conn() as conn:
        di = pd.read_sql_query("""SELECT id, mes, insumo, cant_inicial, valor_inicial, cant_comprada,
                                  valor_compras, cant_final, merma FROM inventario WHERE mes=? ORDER BY insumo""",
                               conn, params=(mes,))
    cods_ins = list(insumos["codigo"])
    nombre_ins = dict(zip(insumos["codigo"], insumos["nombre"] + " (" + insumos["unidad"] + ")"))

    def validar_inv(f, conn):
        f["mes"] = mes
        e = []
        if f.get("insumo") not in cods_ins:
            e.append("elegí un insumo del catálogo")
        for c in ("cant_inicial", "valor_inicial", "cant_comprada", "valor_compras", "cant_final", "merma"):
            f[c] = f.get(c) or 0
            if f[c] < 0:
                e.append("las cantidades y los valores no pueden ser negativos")
                break
        if f["cant_final"] + f["merma"] > f["cant_inicial"] + f["cant_comprada"] + 1e-9:
            e.append("el inventario final más la merma no puede superar lo disponible (inicial + compras)")
        if f["cant_comprada"] > 0 and f["valor_compras"] <= 0:
            e.append("indicá el valor de las compras")
        otro = conn.execute("SELECT id FROM inventario WHERE mes=? AND insumo=? AND id IS NOT ?",
                            (mes, f.get("insumo"), f.get("id"))).fetchone()
        if otro:
            e.append("ese insumo ya tiene una fila en el mes")
        return e

    ed.tabla_editable(
        st, di, "inventario", "inventario", "id",
        {"mes": "fecha", "insumo": "texto", "cant_inicial": "numero", "valor_inicial": "numero",
         "cant_comprada": "numero", "valor_compras": "numero", "cant_final": "numero", "merma": "numero"},
        {"id": cc.NumberColumn("ID", width="small"),
         "insumo": cc.SelectboxColumn("Insumo", options=cods_ins, required=True),
         "cant_inicial": cc.NumberColumn("Cant. inicial", min_value=0),
         "valor_inicial": cc.NumberColumn("Valor inicial", min_value=0, format="localized"),
         "cant_comprada": cc.NumberColumn("Cant. comprada", min_value=0),
         "valor_compras": cc.NumberColumn("Valor compras", min_value=0, format="localized"),
         "cant_final": cc.NumberColumn("Cant. final (conteo)", min_value=0),
         "merma": cc.NumberColumn("Merma", min_value=0, help="Producto dañado o vencido, incluido en el consumo")},
        validar=validar_inv, mes_fila=lambda f: mes, bloqueada=cerrado,
        mostrar=["id", "insumo", "cant_inicial", "valor_inicial", "cant_comprada", "valor_compras",
                 "cant_final", "merma"],
        ayuda="Una fila por insumo. El inicial debe ser el final del mes anterior. Al cierre del mes, contá "
              "físicamente lo que queda y anotalo en 'Cant. final'. Usá la misma unidad que en las recetas.")
    if not di.empty:
        with db.get_conn() as conn:
            inv = op._inventario(conn, mes)
        vend = {}
        with db.get_conn() as conn:
            for r in conn.execute("SELECT producto, SUM(cantidad) FROM ventas WHERE fecha>=? AND fecha<=? "
                                  "GROUP BY producto", (d_mes, h_mes)).fetchall():
                vend[r[0]] = r[1]
            teor = {}
            for r in conn.execute("SELECT producto, insumo, cant_porcion FROM recetas").fetchall():
                teor[r[1]] = teor.get(r[1], 0) + r[2] * vend.get(r[0], 0)
        filas = [{"Insumo": nombre_ins.get(k, k), "Costo promedio": f"₡{x['cu']:,.2f}",
                  "Consumo real": round(x["consumo"], 2), "Según recetas": round(teor.get(k, 0), 2),
                  "Valor consumido": u.crc(x["consumo"] * x["cu"])} for k, x in inv.items()]
        st.markdown("**Consumo del mes**")
        st.dataframe(pd.DataFrame(filas), hide_index=True, use_container_width=True)

# ================================================================= CLIENTES ACTIVOS
with t_act:
    with db.get_conn() as conn:
        a = conn.execute("SELECT * FROM actividad WHERE mes=?", (mes,)).fetchone()
    a = dict(a) if a else {}
    with st.form("actividad"):
        c1, c2, c3 = st.columns(3)
        cli = c1.number_input("Clientes activos (socios)", min_value=0, step=1, value=int(a.get("clientes_activos") or 0),
                              disabled=cerrado)
        vis = c2.number_input("Visitas", min_value=0, step=1, value=int(a.get("visitas") or 0), disabled=cerrado)
        cla = c3.number_input("Clases impartidas", min_value=0, step=1, value=int(a.get("clases") or 0), disabled=cerrado)
        c4, c5 = st.columns(2)
        ses = c4.number_input("Sesiones personales", min_value=0, step=1, value=int(a.get("sesiones") or 0),
                              disabled=cerrado)
        hor = c5.number_input("Horas de entrenamiento personal", min_value=0.0, step=1.0,
                              value=float(a.get("horas_personales") or 0), disabled=cerrado)
        notas = st.text_input("Fuente / notas", value=a.get("notas") or "", disabled=cerrado)
        if st.form_submit_button("Guardar", type="primary", disabled=cerrado):
            ed.respaldo_automatico()
            with db.get_conn() as conn:
                conn.execute("INSERT OR REPLACE INTO actividad (mes,clientes_activos,visitas,clases,sesiones,"
                             "horas_personales,notas) VALUES (?,?,?,?,?,?,?)", (mes, cli, vis, cla, ses, hor, notas))
                ed.registrar_bitacora(conn, "actividad", "edición", f"Mes {mes[:7]}: {cli} clientes activos")
            st.success("Guardado.")
    st.caption("Se usa para los indicadores por cliente. Contá cada socio una sola vez en el mes.")
