"""Captura de datos del mes: formularios guiados con calculos automaticos y tablas para corregir."""
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st
from streamlit.errors import StreamlitAPIException

import captura as cap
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
st.caption("Registrá lo que pasó en el mes; la aplicación calcula el resto. Los estados, los gráficos y el "
           "costeo se actualizan en cuanto guardás.")


# ---------------------------------------------------------------------------
# Ayudas de pantalla
# ---------------------------------------------------------------------------
def version(nombre):
    """Clave que cambia despues de guardar, para limpiar el formulario."""
    return f"{nombre}_{st.session_state.get(f'v_{nombre}', 0)}"


def resultado(nombre, ok, mensajes):
    if ok:
        st.session_state[f"v_{nombre}"] = st.session_state.get(f"v_{nombre}", 0) + 1
        st.session_state[f"msg_{nombre}"] = mensajes[0]
        st.rerun()
    for x in mensajes:
        st.error(x)


def aviso(nombre):
    msg = st.session_state.pop(f"msg_{nombre}", None)
    if msg:
        st.success(f"✅ {msg} Los estados y gráficos ya incluyen el cambio.")


def etiqueta_mes(mes):
    texto = f"{u.MESES_ES[int(mes[5:7])].capitalize()} {mes[:4]}"
    return f"{texto} (mes nuevo)" if mes not in meses else texto


# ---------------------------------------------------------------------------
# Mes de trabajo
# ---------------------------------------------------------------------------
meses = op.meses_con_datos()
siguiente = op.mes_siguiente(meses[-1]) if meses else u.rango_datos()[0]
opciones = meses + [siguiente]
mes = st.selectbox("Mes de trabajo", opciones, index=len(meses) - 1 if meses else 0, format_func=etiqueta_mes)
d_mes, h_mes = op.limites(mes)
cerrado = mes in ed.meses_cerrados()

if mes not in meses:
    st.info(f"**{etiqueta_mes(mes)}** todavía no tiene información. Prepará el mes con lo que se repite del "
            f"mes anterior y después registrá las ventas, las compras y el conteo.")
    with st.form("preparar"):
        c1, c2, c3 = st.columns(3)
        o_per = c1.checkbox("Copiar el personal (salarios y horas)", value=True)
        o_gas = c2.checkbox("Copiar los gastos fijos (alquiler, servicios, publicidad)", value=True)
        o_inv = c3.checkbox("Iniciar el inventario con el saldo final del mes anterior", value=True)
        if st.form_submit_button("Preparar mes", type="primary"):
            for linea in op.preparar_mes(mes, o_per, o_gas, o_inv, actividad=False):
                st.success(linea)
            st.rerun()

if cerrado:
    st.warning("🔒 Este mes está **cerrado**: se puede consultar pero no modificar. "
               "Para corregirlo, reabrilo en **Controles y cierre**.")

# Resumen del mes: muestra al instante el efecto de cada registro
r = cap.resumen_mes(mes)
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Ingresos del mes", u.crc(r["ingresos"]))
k2.metric("Costo del servicio", u.crc(r["costo"]))
k3.metric("Gastos de operación", u.crc(r["gastos"]))
k4.metric("Utilidad de operación", u.crc(r["utilidad"]))
if cerrado:
    k5.metric("Estado del mes", "🔒 Cerrado")
elif r["errores"]:
    k5.metric("Por corregir", f"❌ {r['errores']}", help="Detalle en Controles y cierre")
elif r["advertencias"]:
    k5.metric("Por revisar", f"⚠ {r['advertencias']}", help="Detalle en Controles y cierre")
else:
    k5.metric("Controles", "✅ Listo", help="El mes se puede cerrar en Controles y cierre")
l1, l2, l3 = st.columns(3)
try:
    l1.page_link("pages/1_Estado_de_costos.py", label="Ver estado de costos", icon="📊")
    l2.page_link("pages/2_Estado_de_resultados.py", label="Ver estado de resultados", icon="📈")
    l3.page_link("pages/7_Controles_y_cierre.py", label="Ver controles y cerrar el mes", icon="✅")
except StreamlitAPIException:      # la pagina se ejecuta sola (pruebas), sin el menu de la app
    pass

with db.get_conn() as conn:
    centros_df = pd.read_sql_query("SELECT codigo, nombre FROM centros ORDER BY codigo", conn)
    cuentas = pd.read_sql_query("SELECT codigo, nombre FROM cuentas WHERE grupo LIKE '5%' OR grupo LIKE '6%' "
                                "ORDER BY codigo", conn)
nombre_centro = dict(zip(centros_df["codigo"], centros_df["nombre"]))
centros = list(centros_df["codigo"])
nombre_cuenta = dict(zip(cuentas["codigo"], cuentas["nombre"]))
prods = cap.productos()
prod = {p["codigo"]: p for p in prods}

t_ven, t_gas, t_per, t_inv, t_act = st.tabs(
    ["🧾 Ventas", "💸 Gastos", "👥 Personal", "📦 Inventario", "🙋 Clientes activos"])

# ================================================================= VENTAS
with t_ven:
    aviso("venta")
    aviso("barra")
    if not cerrado:
        c_izq, c_der = st.columns(2, gap="large")
        with c_izq:
            st.subheader("Registrar una venta")
            st.caption("Membresías, sesiones personales o cualquier producto. El precio sale del catálogo.")
            k = version("venta")
            codigo = st.selectbox(
                "¿Qué se vendió?", list(prod), key=f"{k}_p",
                format_func=lambda c: f"{prod[c]['nombre']} · {u.crc(prod[c]['precio_ref'])}")
            a1, a2, a3 = st.columns(3)
            cant = a1.number_input("Cantidad", min_value=1, step=1, value=1, key=f"{k}_c")
            desc = a2.number_input("Descuento (%)", min_value=0.0, max_value=100.0, step=5.0, format="%g",
                                   key=f"{k}_d")
            fecha = a3.date_input("Fecha", value=cap.fecha_sugerida(mes), min_value=date.fromisoformat(d_mes),
                                  max_value=date.fromisoformat(h_mes), format="DD/MM/YYYY", key=f"{k}_f")
            b1, b2 = st.columns(2)
            cliente = b1.text_input("Cliente (opcional)", key=f"{k}_cl")
            comp = b2.text_input("N.º de factura o tiquete (opcional)", key=f"{k}_co")
            precio = prod[codigo]["precio_ref"]
            bruto = cant * precio
            neto = bruto * (1 - desc / 100)
            st.markdown(f"**Total de la venta: {u.crc(neto)}**"
                        + (f" &nbsp;·&nbsp; {cant} × {u.crc(precio)} − {desc:g} %" if desc else
                           f" &nbsp;·&nbsp; {cant} × {u.crc(precio)}"))
            if st.button("Registrar venta", type="primary", key=f"{k}_b"):
                ok, msj = cap.registrar_ventas(mes, [{"fecha": fecha, "producto": codigo, "cantidad": cant,
                                                      "descuento_pct": desc, "cliente": cliente,
                                                      "comprobante": comp}])
                resultado("venta", ok, msj)
        with c_der:
            st.subheader("Ventas del día en la barra")
            st.caption("Anotá cuántos se vendieron de cada producto y registralos todos juntos.")
            k = version("barra")
            fecha_b = st.date_input("Fecha", value=cap.fecha_sugerida(mes), min_value=date.fromisoformat(d_mes),
                                    max_value=date.fromisoformat(h_mes), format="DD/MM/YYYY", key=f"{k}_f")
            barra = [p for p in prods if p["centro"] == "02"]
            cols = st.columns(2)
            cantidades = {}
            for i, p in enumerate(barra):
                cantidades[p["codigo"]] = cols[i % 2].number_input(
                    f"{p['nombre']} ({u.crc(p['precio_ref'])})", min_value=0, step=1, key=f"{k}_{p['codigo']}")
            total_b = sum(cantidades[c] * prod[c]["precio_ref"] for c in cantidades)
            st.markdown(f"**{sum(cantidades.values())} productos · total {u.crc(total_b)}**")
            if st.button("Registrar ventas de la barra", type="primary", key=f"{k}_b",
                         disabled=sum(cantidades.values()) == 0):
                ok, msj = cap.registrar_ventas(mes, [{"fecha": fecha_b, "producto": c, "cantidad": q}
                                                     for c, q in cantidades.items() if q])
                resultado("barra", ok, msj)

    st.divider()
    st.subheader(f"Ventas de {etiqueta_mes(mes).lower()}")
    rv = pd.DataFrame(cap.resumen_ventas(mes))
    if rv.empty:
        st.info("Todavía no hay ventas en este mes.")
    else:
        uni = rv.groupby("centro")["unidades"].sum()
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Ingresos netos", u.crc(rv["ingresos"].sum()))
        s2.metric("Membresías", f"{uni.get('01-G', 0):,.0f}")
        s3.metric("Sesiones personales", f"{uni.get('01-P', 0):,.0f}")
        s4.metric("Productos de barra", f"{uni.get('02', 0):,.0f}")
        fig = px.bar(rv.sort_values("ingresos"), x="ingresos", y="nombre", orientation="h",
                     text=rv.sort_values("ingresos")["ingresos"].apply(u.crc),
                     labels={"ingresos": "Ingresos", "nombre": ""}, height=60 + 38 * len(rv))
        fig.update_traces(marker_color="#C8102E", textposition="outside", cliponaxis=False)
        fig.update_layout(margin=dict(l=0, r=40, t=10, b=0), xaxis_visible=False)
        st.plotly_chart(fig, use_container_width=True)

    with st.expander("✏️ Ver y corregir las ventas del mes"):
        with db.get_conn() as conn:
            dv = pd.read_sql_query("""SELECT id, fecha, comprobante, cliente, producto, cantidad, precio_unit,
                                      descuento FROM ventas WHERE fecha>=? AND fecha<=? ORDER BY fecha DESC, id DESC""",
                                   conn, params=(d_mes, h_mes))
        dv["fecha"] = pd.to_datetime(dv["fecha"]).dt.date
        precios = {c: p["precio_ref"] for c, p in prod.items()}

        def validar_venta(f, conn):
            e = []
            if not (f.get("fecha") and d_mes <= f["fecha"] <= h_mes):
                e.append(f"la fecha debe estar dentro de {etiqueta_mes(mes)}")
            if f.get("producto") not in precios:
                e.append("elegí un producto del catálogo")
            if not f.get("cantidad") or f["cantidad"] <= 0:
                e.append("la cantidad debe ser mayor que 0")
            if not f.get("precio_unit"):
                f["precio_unit"] = precios.get(f.get("producto"), 0)
            f["descuento"] = f.get("descuento") or 0
            if f["descuento"] < 0 or f["descuento"] > (f.get("cantidad") or 0) * (f.get("precio_unit") or 0):
                e.append("el descuento debe estar entre 0 y el total de la línea")
            return e

        ed.tabla_editable(
            st, dv, "ventas", "ventas", "id", cap.COLS_VENTA,
            {"id": cc.NumberColumn("ID", width="small"),
             "fecha": cc.DateColumn("Fecha", format="DD/MM/YYYY", required=True),
             "comprobante": cc.TextColumn("Comprobante"), "cliente": cc.TextColumn("Cliente"),
             "producto": cc.SelectboxColumn("Producto", options=list(precios), required=True),
             "cantidad": cc.NumberColumn("Cantidad", min_value=0, step=1, required=True),
             "precio_unit": cc.NumberColumn("Precio unitario", min_value=0, format="localized"),
             "descuento": cc.NumberColumn("Descuento (₡)", min_value=0, format="localized")},
            validar=validar_venta, mes_fila=lambda f: ed.mes_de(f["fecha"]) if f.get("fecha") else mes,
            bloqueada=cerrado, despues=cap._despues_ventas(mes),
            ayuda="Cambiá un dato con doble clic; para borrar, marcá la fila y usá el basurero. Montos sin IVA.")

# ================================================================= GASTOS
with t_gas:
    aviso("gasto")
    aviso("pendiente")
    if not cerrado:
        pendientes = cap.gastos_fijos_pendientes(mes)
        if pendientes:
            st.subheader("Gastos fijos pendientes")
            st.caption(f"Se pagaron en {etiqueta_mes(op.mes_anterior(mes)).lower()} y todavía no están en este mes. "
                       "Registralos con un clic si el monto no cambió, o usá el formulario si cambió.")
            for g in pendientes:
                p1, p2, p3 = st.columns([3, 1, 1])
                p1.markdown(f"**{g['concepto']}** · {nombre_centro.get(g['centro'], g['centro'])}")
                p2.markdown(u.crc(g["monto"]))
                if p3.button("Registrar igual", key=f"pend_{g['id']}"):
                    ok, msj = cap.registrar_pendiente(mes, g)
                    resultado("pendiente", ok, msj)
            st.divider()

        st.subheader("Registrar un gasto")
        k = version("gasto")
        tipos = [t[0] for t in cap.TIPOS_GASTO] + [cap.OTRO_GASTO]
        g1, g2, g3 = st.columns([2, 1, 1])
        tipo = g1.selectbox("Tipo de gasto", tipos, key=f"{k}_t")
        monto = g2.number_input("Monto sin IVA (₡)", min_value=0.0, step=1000.0, key=f"{k}_m")
        fecha_g = g3.date_input("Fecha", value=cap.fecha_sugerida(mes), min_value=date.fromisoformat(d_mes),
                                max_value=date.fromisoformat(h_mes), format="DD/MM/YYYY", key=f"{k}_f")
        if tipo == cap.OTRO_GASTO:
            o1, o2, o3 = st.columns([2, 2, 1])
            cuenta = o1.selectbox("Cuenta", list(cuentas["codigo"]), key=f"{k}_cta",
                                  format_func=lambda c: f"{c} · {nombre_cuenta.get(c, '')}")
            centro = o2.selectbox("Área", centros, key=f"{k}_cen",
                                  format_func=lambda c: f"{c} · {nombre_centro.get(c, '')}")
            comport = o3.radio("Comportamiento", ["Fijo", "Variable"], key=f"{k}_comp", horizontal=True)
            concepto_def = ""
        else:
            cuenta, centro, comport = cap.clasificar_gasto(tipo)
            concepto_def = tipo
            st.caption(f"Se registra en la cuenta **{cuenta} {nombre_cuenta.get(cuenta, '')}**, área "
                       f"**{nombre_centro.get(centro, centro)}**, como gasto **{comport.lower()}**. "
                       + ("Es costo del servicio (CIF)." if centro in ("01-G", "01-P", "02")
                          else "Es gasto de operación."))
        h1, h2, h3 = st.columns(3)
        concepto = h1.text_input("Concepto", value=concepto_def, key=f"{k}_con")
        proveedor = h2.text_input("Proveedor (opcional)", key=f"{k}_prov")
        comp_g = h3.text_input("N.º de factura (opcional)", key=f"{k}_comp_n")
        if st.button("Registrar gasto", type="primary", key=f"{k}_b"):
            ok, msj = cap.registrar_gasto(mes, fecha_g, concepto, cuenta, centro, comport, monto,
                                          proveedor, comp_g)
            resultado("gasto", ok, msj)

    st.divider()
    st.subheader(f"Gastos de {etiqueta_mes(mes).lower()}")
    with db.get_conn() as conn:
        dg = pd.read_sql_query("""SELECT id, fecha, comprobante, proveedor, concepto, cuenta, centro,
                                  comportamiento, monto, notas FROM gastos WHERE fecha>=? AND fecha<=?
                                  ORDER BY fecha, id""", conn, params=(d_mes, h_mes))
    if dg.empty:
        st.info("Todavía no hay gastos en este mes.")
    else:
        por_area = dg.groupby("centro")["monto"].sum()
        cols = st.columns(len(por_area) + 1)
        cols[0].metric("Total de gastos", u.crc(dg["monto"].sum()))
        for i, (c, v) in enumerate(por_area.items(), 1):
            cols[i].metric(nombre_centro.get(c, c), u.crc(v))
    dg["fecha"] = pd.to_datetime(dg["fecha"]).dt.date
    with st.expander("✏️ Ver y corregir los gastos del mes", expanded=not dg.empty):
        cods_cuenta = list(cuentas["codigo"])

        def validar_gasto(f, conn):
            e = []
            if not (f.get("fecha") and d_mes <= f["fecha"] <= h_mes):
                e.append(f"la fecha debe estar dentro de {etiqueta_mes(mes)}")
            if not f.get("concepto"):
                e.append("escribí el concepto")
            if f.get("cuenta") not in cods_cuenta:
                e.append("elegí una cuenta de costo (5.x) o de gasto (6.x)")
            if f.get("centro") not in centros:
                e.append("elegí el área")
            if f.get("comportamiento") not in ("Fijo", "Variable"):
                e.append("indicá si el gasto es Fijo o Variable")
            if not f.get("monto") or f["monto"] <= 0:
                e.append("el monto debe ser mayor que 0")
            return e

        ed.tabla_editable(
            st, dg, "gastos", "gastos", "id", cap.COLS_GASTO,
            {"id": cc.NumberColumn("ID", width="small"),
             "fecha": cc.DateColumn("Fecha", format="DD/MM/YYYY", required=True),
             "comprobante": cc.TextColumn("Comprobante"), "proveedor": cc.TextColumn("Proveedor"),
             "concepto": cc.TextColumn("Concepto", required=True),
             "cuenta": cc.SelectboxColumn("Cuenta", options=cods_cuenta, required=True),
             "centro": cc.SelectboxColumn("Área", options=centros, required=True),
             "comportamiento": cc.SelectboxColumn("Comportamiento", options=["Fijo", "Variable"], required=True),
             "monto": cc.NumberColumn("Monto", min_value=0, format="localized", required=True),
             "notas": cc.TextColumn("Notas")},
            validar=validar_gasto, mes_fila=lambda f: ed.mes_de(f["fecha"]) if f.get("fecha") else mes,
            bloqueada=cerrado,
            ayuda="Cambiá un dato con doble clic; para borrar, marcá la fila y usá el basurero. Montos sin IVA.")

# ================================================================= PERSONAL
with t_per:
    aviso("persona")
    tasa = cap.tasa_cargas()
    st.caption(f"Las cargas sociales se calculan solas: salario × {tasa * 100:g} %"
               + " (la tasa se cambia en Configuración → Parámetros). El costo de cada persona se reparte entre "
                 "las áreas según sus horas.")
    gente = cap.personal_del_mes(mes)

    def form_persona(p, clave):
        """Formulario de una persona; p = dict existente o {} para una nueva."""
        with st.form(clave):
            f1, f2 = st.columns(2)
            nombre = f1.text_input("Nombre", value=p.get("persona", ""))
            puesto = f2.text_input("Puesto", value=p.get("puesto") or "")
            f3, f4 = st.columns(2)
            sal = f3.number_input("Salario mensual (₡)", min_value=0.0, step=5000.0,
                                  value=float(p.get("remuneracion") or 0))
            otros = f4.number_input("Otros costos (₡)", min_value=0.0, step=1000.0, value=float(p.get("otros") or 0),
                                    help="Uniformes, capacitaciones u otros costos de la persona.")
            st.markdown("**Horas al mes en cada área**")
            hc = st.columns(5)
            horas = {col: hc[i].number_input(nom, min_value=0.0, step=1.0, value=float(p.get(col) or 0))
                     for i, (col, _cen, nom) in enumerate(cap.AREAS)}
            b1, b2 = st.columns([1, 4])
            guardar = b1.form_submit_button("Guardar" if p else "Agregar persona", type="primary",
                                            disabled=cerrado)
        if guardar:
            ok, msj = cap.guardar_persona(mes, {"persona": nombre, "puesto": puesto, "remuneracion": sal,
                                                "otros": otros, **horas}, p.get("id"))
            resultado("persona", ok, msj)

    if not gente:
        st.info("No hay personal registrado en este mes. Usá **Preparar mes** o agregá a cada persona.")
    for p in gente:
        rep = cap.reparto_persona(p)
        total_h = sum(p[c] for c, _x, _n in cap.AREAS) or 1
        areas = ", ".join(f"{nom} {p[col] / total_h:.0%}" for col, _c, nom in cap.AREAS if p[col])
        with st.expander(f"**{p['persona']}** · {u.crc(cap.costo_persona(p))} al mes · {areas}"):
            st.markdown(f"Salario {u.crc(p['remuneracion'])} + cargas {u.crc(p['cargas'])}"
                        + (f" + otros {u.crc(p['otros'])}" if p["otros"] else "")
                        + f" = **{u.crc(cap.costo_persona(p))}**")
            form_persona(p, f"per_{p['id']}_{version('persona')}")
            if not cerrado and st.button("Quitar a esta persona del mes", key=f"quitar_{p['id']}"):
                ok, msj = cap.quitar_persona(mes, p["id"], p["persona"])
                resultado("persona", ok, msj)
    if not cerrado:
        with st.expander("➕ Agregar una persona"):
            form_persona({}, f"nueva_{version('persona')}")

    if gente:
        st.divider()
        st.subheader("Costo del personal por área")
        filas = []
        for p in gente:
            rep = cap.reparto_persona(p)
            filas.append({"Persona": p["persona"], "Costo del mes": cap.costo_persona(p),
                          **{nombre_centro.get(c, c): rep[c] for _col, c, _n in cap.AREAS}})
        tabla = pd.DataFrame(filas)
        tabla = tabla.loc[:, (tabla != 0).any(axis=0)]
        total = tabla.drop(columns="Persona").sum()
        tabla.loc[len(tabla)] = {"Persona": "Total", **total.to_dict()}
        st.dataframe(tabla.style.format({c: u.crc for c in tabla.columns if c != "Persona"}),
                     hide_index=True, use_container_width=True)

# ================================================================= INVENTARIO
with t_inv:
    aviso("compra")
    aviso("conteo")
    conteo = cap.tabla_conteo(mes)
    ins = {i["codigo"]: i for i in cap.insumos()}
    if not conteo and not cerrado:
        st.info(f"Este mes no tiene inventario. Inicialo con el saldo final de "
                f"{etiqueta_mes(op.mes_anterior(mes)).lower()}.")
        if st.button("Iniciar inventario", type="primary"):
            cap.iniciar_inventario(mes)
            st.rerun()
    if conteo:
        with db.get_conn() as conn:
            inv = op._inventario(conn, mes)
        v_ini = sum(x["val_ini"] for x in inv.values())
        v_comp = sum(x["disp"] * x["cu"] for x in inv.values()) - v_ini
        v_fin = sum(x["val_final"] for x in inv.values())
        i1, i2, i3, i4 = st.columns(4)
        i1.metric("Inventario inicial", u.crc(v_ini))
        i2.metric("Compras del mes", u.crc(v_comp))
        i3.metric("Consumo (materiales)", u.crc(v_ini + v_comp - v_fin))
        i4.metric("Inventario final", u.crc(v_fin))

    if not cerrado:
        st.subheader("1. Registrar una compra")
        k = version("compra")
        c1, c2, c3 = st.columns([2, 1, 1])
        insumo = c1.selectbox("Insumo", list(ins), key=f"{k}_i",
                              format_func=lambda c: f"{ins[c]['nombre']} ({ins[c]['unidad']})")
        cant_c = c2.number_input(f"Cantidad ({ins[insumo]['unidad']})", min_value=0.0, step=1.0, key=f"{k}_c")
        monto_c = c3.number_input("Monto pagado sin IVA (₡)", min_value=0.0, step=500.0, key=f"{k}_m")
        if cant_c and monto_c:
            st.caption(f"Costo por {ins[insumo]['unidad'].rstrip('s')}: ₡{monto_c / cant_c:,.2f}. "
                       "Las compras son inventario: pasan al costo solo cuando se consumen (NIC 2).")
        if st.button("Registrar compra", type="primary", key=f"{k}_b"):
            ok, msj = cap.registrar_compra(mes, insumo, cant_c, monto_c)
            resultado("compra", ok, msj)

    if conteo:
        st.subheader("2. Conteo de fin de mes")
        st.caption("Al cerrar el mes, contá lo que queda de cada insumo y anotalo en **Quedan (conteo)**. "
                   "La columna **Debería quedar** es lo que indican las recetas según lo vendido; si tu conteo "
                   "es muy distinto, revisá la merma o las recetas.")
        df_c = pd.DataFrame(conteo)
        k = version("conteo")
        editado = st.data_editor(
            df_c[["insumo", "nombre", "unidad", "disponible", "segun_recetas", "deberia_quedar", "conteo", "merma"]],
            key=k, hide_index=True, use_container_width=True, disabled=cerrado or
            ["insumo", "nombre", "unidad", "disponible", "segun_recetas", "deberia_quedar"],
            column_config={"insumo": None, "nombre": cc.TextColumn("Insumo"), "unidad": cc.TextColumn("Unidad"),
                           "disponible": cc.NumberColumn("Disponible", help="Inicial + compras"),
                           "segun_recetas": cc.NumberColumn("Consumo según recetas"),
                           "deberia_quedar": cc.NumberColumn("Debería quedar"),
                           "conteo": cc.NumberColumn("Quedan (conteo)", min_value=0),
                           "merma": cc.NumberColumn("Merma", min_value=0,
                                                    help="Producto dañado o vencido que se botó")})
        if not cerrado:
            b1, b2, _ = st.columns([1, 1.4, 3])
            if b1.button("Guardar conteo", type="primary"):
                ok, msj = cap.guardar_conteo(mes, {r["insumo"]: (r["conteo"], r["merma"])
                                                   for r in editado.to_dict("records")})
                resultado("conteo", ok, msj)
            if b2.button("Llenar con lo que debería quedar",
                         help="Útil para empezar; después corregí con el conteo real."):
                ok, msj = cap.guardar_conteo(mes, {r["insumo"]: (r["deberia_quedar"], r["merma"])
                                                   for r in conteo})
                resultado("conteo", ok, msj)

        st.markdown("**Consumo del mes**")
        filas = [{"Insumo": x["nombre"], "Costo promedio": f"₡{x['cu']:,.2f}",
                  "Consumo real": round(x["disponible"] - x["conteo"], 2), "Según recetas": x["segun_recetas"],
                  "Valor consumido": u.crc((x["disponible"] - x["conteo"]) * x["cu"])} for x in conteo]
        st.dataframe(pd.DataFrame(filas), hide_index=True, use_container_width=True)

        with st.expander("✏️ Ver y corregir el inventario del mes (avanzado)"):
            with db.get_conn() as conn:
                di = pd.read_sql_query("""SELECT id, mes, insumo, cant_inicial, valor_inicial, cant_comprada,
                                          valor_compras, cant_final, merma FROM inventario WHERE mes=?
                                          ORDER BY insumo""", conn, params=(mes,))
            cods_ins = list(ins)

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
                    e.append("el inventario final más la merma no puede superar lo disponible")
                if f["cant_comprada"] > 0 and f["valor_compras"] <= 0:
                    e.append("indicá el valor de las compras")
                if conn.execute("SELECT id FROM inventario WHERE mes=? AND insumo=? AND id IS NOT ?",
                                (mes, f.get("insumo"), f.get("id"))).fetchone():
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
                 "merma": cc.NumberColumn("Merma", min_value=0)},
                validar=validar_inv, mes_fila=lambda f: mes, bloqueada=cerrado,
                mostrar=["id", "insumo", "cant_inicial", "valor_inicial", "cant_comprada", "valor_compras",
                         "cant_final", "merma"],
                ayuda="Solo para corregir errores. El inicial debe ser el final del mes anterior.")

# ================================================================= CLIENTES ACTIVOS
with t_act:
    aviso("actividad")
    cap.sincronizar_actividad(mes)
    a = cap.actividad(mes)
    st.caption("Los clientes activos y las sesiones se calculan solos con las ventas del mes: cada membresía "
               "vendida es un cliente activo y cada sesión vendida es una sesión personal.")
    x1, x2 = st.columns(2)
    x1.metric("Clientes activos (membresías del mes)", f"{a.get('clientes_activos') or 0:,}")
    x2.metric("Sesiones de entrenamiento personal", f"{a.get('sesiones') or 0:,}")
    st.markdown("**Datos opcionales**")
    with st.form("actividad"):
        y1, y2 = st.columns(2)
        vis = y1.number_input("Visitas al gimnasio", min_value=0, step=1, value=int(a.get("visitas") or 0),
                              disabled=cerrado)
        cla = y2.number_input("Clases grupales impartidas", min_value=0, step=1, value=int(a.get("clases") or 0),
                              disabled=cerrado)
        notas = st.text_input("Notas", value=a.get("notas") or "", disabled=cerrado)
        if st.form_submit_button("Guardar", type="primary", disabled=cerrado):
            ok, msj = cap.guardar_actividad_manual(mes, vis, cla, notas)
            resultado("actividad", ok, msj)
