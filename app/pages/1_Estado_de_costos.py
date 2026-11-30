"""Estado de costos del servicio prestado, con graficos dinamicos integrados."""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

import db
import motor_costos as m
import reportes_excel as rx
import utils as u

st.set_page_config(page_title="Estado de costos · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)
desde, hasta, etiqueta = u.selector_periodo(st, key_prefix="estcostos")

st.title("Panel de análisis de costos")
st.caption(f"Período: **{etiqueta}** · análisis de costos y estado de costos del "
           "servicio prestado · se recalcula al cambiar el período o los datos")

ec = m.estado_de_costos(desde, hasta)
er = m.estado_resultados(desde, hasta)
ind = m.indicadores(desde, hasta)
ef = m.estados_financieros(desde, hasta)

ingresos = ef["ingresos"]
costo_serv = ef["costo_servicio"]
util_bruta = ef["utilidad_bruta"]
# Gastos de operacion = todo el costo de los centros de apoyo (personal, depreciacion y gastos)
gastos_oper = ef["gastos_operacion"]
util_oper = ef["utilidad_operacion"]

# ---- Panel general del negocio ----
p1, p2, p3, p4 = st.columns(4)
p1.metric("Ingresos netos", u.crc(ingresos))
p2.metric("Costo total", u.crc(ind["costo_total"]))
p3.metric("Resultado del período", u.crc(ind["resultado"]),
          delta=f"{u.pct(ind['margen_pct'])} margen")
p4.metric("Clientes activos", f"{ind['clientes_activos']:,}")

# Resultado por centro + composicion del costo (del panel anterior)
pc1, pc2 = st.columns([1.3, 1])
with pc1:
    st.caption("Resultado por centro de costo")
    nombres_cortos = {"01-G": "Entren. general", "01-P": "Entren. personal", "02": "Barra"}
    datos = [(nombres_cortos[c], er["centros"][c]["resultado_despues"]) for c in ["01-G", "01-P", "02"]]
    dfc = pd.DataFrame(datos, columns=["Centro", "Resultado"])
    figp = go.Figure(go.Bar(
        x=dfc["Resultado"], y=dfc["Centro"], orientation="h",
        marker_color=["#22c55e" if v >= 0 else "#ef4444" for v in dfc["Resultado"]],
        text=[u.crc(v) for v in dfc["Resultado"]], textposition="auto"))
    figp.update_layout(height=220, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                       font_color="#e8ebf0", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(figp, use_container_width=True)
with pc2:
    st.caption("Composición del costo total")
    comp0 = pd.DataFrame({
        "Elemento": ["Mano de obra directa", "Gastos de operación", "Materiales", "Costos indirectos"],
        "Monto": [ec["mano_obra"], gastos_oper, ec["materiales"], ec["cif"]]})
    figc = px.pie(comp0, values="Monto", names="Elemento", hole=0.55,
                  color_discrete_sequence=["#ff5a1f", "#ffb020", "#38bdf8", "#22c55e"])
    figc.update_layout(height=220, paper_bgcolor="rgba(0,0,0,0)", font_color="#e8ebf0",
                       showlegend=True, legend=dict(orientation="h", y=-0.15),
                       margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(figc, use_container_width=True)

st.divider()
st.subheader("Estado de costos del servicio prestado")
st.caption("Acumulación de los tres elementos del costo (NIC 2)")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Materiales directos", u.crc(ec["materiales"]))
k2.metric("Mano de obra directa", u.crc(ec["mano_obra"]))
k3.metric("Costos indirectos (CIF)", u.crc(ec["cif"]))
k4.metric("Costo del servicio", u.crc(costo_serv))

st.divider()
col1, col2 = st.columns(2)

with col1:
    st.subheader("Estado de costos por elemento")
    filas = [
        ("1. Materiales directos", ""),
        ("   Insumos de barra consumidos", u.crc(ec["materiales"] - ec["merma"])),
        ("   Merma incluida en el consumo", u.crc(ec["merma"])),
        ("   Total materiales directos", u.crc(ec["materiales"])),
        ("2. Mano de obra directa (MOD)", ""),
        ("   Personal de centros productivos", u.crc(ec["mano_obra"])),
        ("3. Costos indirectos (CIF)", ""),
        ("   Depreciación y otros costos indirectos", u.crc(ec["cif"])),
        ("= Costo total del servicio prestado", u.crc(costo_serv)),
    ]
    df1 = pd.DataFrame(filas, columns=["Concepto", "Monto"])
    st.dataframe(df1, use_container_width=True, hide_index=True)

with col2:
    st.subheader("Resumen del período (estado financiero)")
    mb = (util_bruta / ingresos) if ingresos else 0
    mo = (util_oper / ingresos) if ingresos else 0
    filas2 = [
        ("Ingresos netos", u.crc(ingresos)),
        ("(-) Costo del servicio prestado", u.crc(-costo_serv)),
        ("= Utilidad bruta", u.crc(util_bruta)),
        ("   Margen bruto", u.pct(mb)),
        ("(-) Gastos de operación", u.crc(-gastos_oper)),
        ("= Utilidad de operación", u.crc(util_oper)),
        ("   Margen de operación", u.pct(mo)),
    ]
    df2 = pd.DataFrame(filas2, columns=["Concepto", "Monto"])
    st.dataframe(df2, use_container_width=True, hide_index=True)

st.divider()

# ---- Graficos dinamicos integrados ----
st.subheader("Análisis para la toma de decisiones")
g1, g2 = st.columns(2)

# Grafico 1: estructura del costo (composicion del periodo)
with g1:
    st.caption("Estructura del costo del servicio en el período")
    comp = pd.DataFrame({
        "Elemento": ["Mano de obra", "Materiales", "CIF"],
        "Monto": [ec["mano_obra"], ec["materiales"], ec["cif"]]})
    fig = px.pie(comp, values="Monto", names="Elemento", hole=0.55,
                 color_discrete_sequence=["#ff5a1f", "#38bdf8", "#22c55e"])
    fig.update_traces(textposition="inside", texttemplate="%{label}<br>%{percent}")
    fig.update_layout(height=270, paper_bgcolor="rgba(0,0,0,0)", font_color="#e8ebf0",
                      showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)

# Grafico 2: tendencia del costo del servicio y margen bruto
with g2:
    st.caption("Tendencia: costo del servicio y margen bruto (2026)")
    serie = []
    for mes in range(1, 13):
        d, h = u.rango_periodo("mes", 2026, mes=mes)
        e = m.estado_resultados(d, h)
        c = m.estado_de_costos(d, h)
        ing = e["total"]["ingresos"]
        if ing == 0:
            continue
        mb_mes = (ing - c["costo_servicio"]) / ing if ing else 0
        serie.append({"Mes": u.MESES_ES[mes][:3].capitalize(),
                      "Costo servicio": c["costo_servicio"],
                      "Margen bruto": mb_mes * 100})
    ds = pd.DataFrame(serie)
    figt = go.Figure()
    figt.add_trace(go.Bar(x=ds["Mes"], y=ds["Costo servicio"], name="Costo servicio",
                          marker_color="#38bdf8", yaxis="y"))
    figt.add_trace(go.Scatter(x=ds["Mes"], y=ds["Margen bruto"], name="Margen bruto %",
                              mode="lines+markers", line=dict(color="#ffb020", width=3),
                              yaxis="y2"))
    figt.update_layout(
        height=270, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color="#e8ebf0", legend=dict(orientation="h", y=1.15),
        yaxis=dict(title="Costo"),
        yaxis2=dict(title="Margen %", overlaying="y", side="right", showgrid=False),
        margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(figt, use_container_width=True)

# Insight dinamico
total = costo_serv or 1
peso_mo = ec["mano_obra"] / total
st.info(f"En {etiqueta}, la **mano de obra** representa el {u.pct(peso_mo)} del costo del "
        f"servicio, propio de un negocio intensivo en personal. El margen bruto del "
        f"período es **{u.pct((util_bruta/ingresos) if ingresos else 0)}**.")

# ---- Exportacion ----
st.download_button(
    "\u2b07 Descargar estado de costos (Excel)",
    data=rx.libro_estado_costos(desde, hasta),
    file_name=f"Estado_de_costos_{etiqueta.replace(' ','_')}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.caption("Equivale, en una empresa de servicios, al Estado de Costo de "
           "Produccion y Ventas de una industria.")
