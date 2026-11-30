"""Costeo por servicio (ordenes especificas): materiales + mano de obra + CIF aplicado."""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

import db
import motor_costos as m
import utils as u

st.set_page_config(page_title="Costeo por servicio · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)
desde, hasta, etiqueta = u.mes_mas_reciente()
mes = desde

st.title("Costeo por servicio (órdenes específicas)")
st.caption(f"Base de costos: **{etiqueta}** · cada servicio o producto acumula sus tres "
           "elementos del costo")

st.markdown(
    "**Costo unitario = materiales directos + mano de obra directa + CIF aplicado**  \n"
    "• Materiales: receta valorada al costo promedio ponderado (NIC 2).  \n"
    "• Mano de obra: costo real del centro en el mes ÷ unidades vendidas por el centro (base real).  \n"
    "• CIF aplicado: tasa predeterminada = CIF presupuestado del centro ÷ capacidad normal (NIC 2, párr. 13).")

NOMBRES_CENTRO = {"01-G": "Entrenamiento general", "01-P": "Entrenamiento personal", "02": "Barra de batidos"}

with db.get_conn() as conn:
    productos = pd.read_sql_query(
        "SELECT codigo, nombre, tipo, centro, precio_ref FROM productos ORDER BY centro, codigo", conn)

costeos = {p["codigo"]: m.costeo_producto(p["codigo"], mes) for _, p in productos.iterrows()}
filas = []
for _, p in productos.iterrows():
    c = costeos[p["codigo"]]
    if not c or c["precio"] <= 0:
        continue
    filas.append({
        "Código": p["codigo"], "Servicio / producto": c["producto"],
        "Centro": NOMBRES_CENTRO.get(c["centro"], c["centro"]),
        "Precio": c["precio"], "Materiales": c["insumos"], "Mano de obra": c["mod"],
        "CIF aplicado": c["cif"], "Costo unitario": c["costo_total"],
        "Margen de contribución": c["margen_contribucion"],
        "Margen sobre costo": c["margen"], "Margen %": c["margen"] / c["precio"]})
dt = pd.DataFrame(filas)

# ---- Tabla principal ----
st.divider()
st.subheader("Costo unitario por servicio y producto")
disp = dt.copy()
for col in ["Precio", "Materiales", "Mano de obra", "CIF aplicado", "Costo unitario",
            "Margen de contribución", "Margen sobre costo"]:
    disp[col] = disp[col].apply(u.crc)
disp["Margen %"] = disp["Margen %"].apply(u.pct)
st.dataframe(disp, use_container_width=True, hide_index=True)
st.caption("Margen de contribución = precio − materiales (lo que deja cada unidad para cubrir "
           "costos fijos). Margen sobre costo = precio − costo unitario del servicio.")

# ---- Grafico: composicion del costo vs precio ----
st.subheader("Composición del costo unitario frente al precio")
fig = go.Figure()
for col, color in [("Materiales", "#38bdf8"), ("Mano de obra", "#ff5a1f"), ("CIF aplicado", "#22c55e")]:
    fig.add_trace(go.Bar(name=col, x=dt["Código"], y=dt[col], marker_color=color))
fig.add_trace(go.Scatter(name="Precio de venta", x=dt["Código"], y=dt["Precio"], mode="markers",
                         marker=dict(symbol="line-ew-open", size=26, color="#ffb020", line=dict(width=4))))
fig.update_layout(barmode="stack", height=340, paper_bgcolor="rgba(0,0,0,0)",
                  plot_bgcolor="rgba(0,0,0,0)", font_color="#e8ebf0",
                  legend=dict(orientation="h", y=1.12), margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig, use_container_width=True)

# ---- Aplicacion de CIF ----
st.divider()
st.subheader("Aplicación de costos indirectos (tasa predeterminada)")
apl = m.aplicacion_cif(mes)
fa = []
for c, a in apl.items():
    fa.append({
        "Centro": NOMBRES_CENTRO[c],
        "Capacidad normal": f"{a['capacidad']:,.0f}",
        "Unidades reales": f"{a['unidades']:,.0f}",
        "Uso de capacidad": u.pct(a["unidades"] / a["capacidad"]) if a["capacidad"] else "–",
        "CIF presupuestado": u.crc(a["presupuestado"]),
        "Tasa por unidad": f"₡{a['tasa']:,.2f}",
        "CIF aplicado": u.crc(a["aplicado"]),
        "CIF real": u.crc(a["real"]),
        "Sobre / (sub) aplicación": u.crc(a["diferencia"])})
st.dataframe(pd.DataFrame(fa), use_container_width=True, hide_index=True)
sub = sum(a["diferencia"] for a in apl.values())
st.caption("CIF presupuestado = depreciación mensual de los equipos del centro (costo fijo conocido). "
           "Una subaplicación indica capacidad ociosa: según NIC 2, ese costo no se carga a los "
           f"servicios sino al gasto del período. Diferencia total del mes: {u.crc(sub)}.")

# ---- Insight: volumen que necesita la barra ----
barra = dt[dt["Centro"] == NOMBRES_CENTRO["02"]]
if not barra.empty:
    d_mes, h_mes = u.rango_periodo("mes", int(mes[:4]), mes=int(mes[5:7]))
    with db.get_conn() as conn:
        vend = pd.read_sql_query(
            "SELECT producto AS cod, SUM(cantidad) AS n FROM ventas WHERE fecha>=? AND fecha<=? "
            "GROUP BY producto", conn, params=(d_mes, h_mes))
    vend = dict(zip(vend["cod"], vend["n"]))
    unid = sum(vend.get(cod, 0) for cod in barra["Código"])
    contrib = sum(vend.get(r["Código"], 0) * r["Margen de contribución"] for _, r in barra.iterrows())
    if unid and contrib > 0:
        contrib_prom = contrib / unid
        mod_barra = m.mano_obra_por_centro(d_mes, h_mes)["02"]
        fijo_barra = mod_barra + apl["02"]["real"]
        necesarias = fijo_barra / contrib_prom
        st.info(
            f"En {etiqueta} la barra vendió **{unid:,.0f} productos** con un margen de contribución "
            f"promedio de **{u.crc(contrib_prom)}** por unidad. Para cubrir su mano de obra y su "
            f"depreciación ({u.crc(fijo_barra)}) necesitaría vender unos **{necesarias:,.0f} productos "
            f"al mes** (cerca de {necesarias/26:,.0f} por día hábil), sin contar su parte de "
            "administración. Las palancas son el volumen, el precio o las horas de personal asignadas.")

# ---- Detalle de recetas ----
st.divider()
st.subheader("Detalle de materiales por receta")
cols = st.columns(2)
i = 0
for _, p in productos.iterrows():
    c = costeos[p["codigo"]]
    if not c or c["detalle"].empty:
        continue
    with cols[i % 2]:
        with st.expander(f"{c['producto']} ({p['codigo']}) · materiales {u.crc(c['insumos'])}"):
            det = c["detalle"].copy()
            det["costo_unit"] = det["costo_unit"].apply(u.crc)
            det["subtotal"] = det["subtotal"].apply(u.crc)
            det = det.rename(columns={"insumo": "Insumo", "cant": "Cant/porción",
                                      "costo_unit": "Costo unit.", "subtotal": "Subtotal"})
            st.dataframe(det, use_container_width=True, hide_index=True)
    i += 1

# ---- Exportacion ----
st.divider()
export_apl = pd.DataFrame([{"Centro": NOMBRES_CENTRO[c], **{k: v for k, v in a.items()}}
                           for c, a in apl.items()]).rename(columns={
    "capacidad": "Capacidad normal", "unidades": "Unidades reales",
    "presupuestado": "CIF presupuestado", "tasa": "Tasa por unidad",
    "aplicado": "CIF aplicado", "real": "CIF real", "diferencia": "Sobre (sub) aplicación"})
st.download_button(
    "\u2b07 Descargar costeo por servicio (Excel)",
    data=u.df_to_excel_bytes({"Costeo unitario": dt.round(2), "Aplicación de CIF": export_apl.round(2)}),
    file_name=f"Costeo_por_servicio_{etiqueta.replace(' ', '_')}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
