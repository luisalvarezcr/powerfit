"""Estado de resultados por centro de costo, con graficos dinamicos integrados."""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

import db
import motor_costos as m
import reportes_excel as rx
import utils as u

st.set_page_config(page_title="Estado de resultados · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)
desde, hasta, etiqueta = u.selector_periodo(st, key_prefix="estresult")

st.title("Estado de resultados por centro de costo")
st.caption(f"Período: **{etiqueta}** · método de absorcion con prorrateo de CIF · "
           "los valores se recalculan al cambiar el periodo o los datos")

er = m.estado_resultados(desde, hasta)
centros = ["01-G", "01-P", "02", "03", "04"]
nombres = {"01-G": "01-G Entren.", "01-P": "01-P Personal", "02": "02 Barra",
           "03": "03 Admin", "04": "04 Mkt"}
nombres_cortos = {"01-G": "Entren. general", "01-P": "Entren. personal",
                  "02": "Barra", "03": "Admin", "04": "Marketing"}

# ---- KPIs del periodo ----
mpct = (er["total"]["resultado_despues"]/er["total"]["ingresos"]) if er["total"]["ingresos"] else 0
k1, k2, k3 = st.columns(3)
k1.metric("Ingresos totales", u.crc(er["total"]["ingresos"]))
k2.metric("Resultado del periodo", u.crc(er["total"]["resultado_despues"]))
k3.metric("Margen neto", u.pct(mpct))

st.divider()

# ---- Tabla formal ----
def fila(label, key):
    r = {"Linea": label}
    tot = 0.0
    for c in centros:
        v = er["centros"][c].get(key, 0)
        r[nombres[c]] = u.crc(v)
        tot += v
    r["Total"] = u.crc(tot)
    return r

filas = [
    fila("Ingresos netos", "ingresos"),
    fila("(-) Consumo de barra", "consumo"),
    fila("Margen de contribucion", "margen_contrib"),
    fila("(-) Personal (MOD)", "personal"),
    fila("(-) Depreciacion", "depreciacion"),
    fila("(-) Gastos fijos", "gastos_fijos"),
    fila("Resultado antes de reparto", "resultado_antes"),
    fila("Reparto recibido / (cedido)", "reparto"),
    fila("Resultado despues del reparto", "resultado_despues"),
]
df = pd.DataFrame(filas)
st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()

# ---- Graficos dinamicos integrados ----
st.subheader("Análisis para la toma de decisiones")
g1, g2 = st.columns(2)

# Grafico 1: resultado por centro (del periodo)
with g1:
    st.caption("Resultado por centro en el período")
    datos = [(nombres_cortos[c], er["centros"][c]["resultado_despues"])
             for c in ["01-G", "01-P", "02"]]
    dfc = pd.DataFrame(datos, columns=["Centro", "Resultado"])
    fig = go.Figure(go.Bar(
        x=dfc["Resultado"], y=dfc["Centro"], orientation="h",
        marker_color=["#22c55e" if v >= 0 else "#ef4444" for v in dfc["Resultado"]],
        text=[u.crc(v) for v in dfc["Resultado"]], textposition="auto"))
    fig.update_layout(height=250, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font_color="#e8ebf0",
                      margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)

# Grafico 2: tendencia del resultado mensual (contexto historico)
with g2:
    st.caption("Tendencia del resultado mensual (2026)")
    serie = []
    for mes in range(1, 13):
        d, h = u.rango_periodo("mes", 2026, mes=mes)
        e = m.estado_resultados(d, h)
        if e["total"]["ingresos"] == 0:
            continue
        serie.append({"Mes": u.MESES_ES[mes][:3].capitalize(),
                      "Ingresos": e["total"]["ingresos"],
                      "Resultado": e["total"]["resultado_despues"]})
    ds = pd.DataFrame(serie)
    figt = go.Figure()
    figt.add_trace(go.Bar(x=ds["Mes"], y=ds["Ingresos"], name="Ingresos",
                          marker_color="#2a2f3a"))
    figt.add_trace(go.Scatter(x=ds["Mes"], y=ds["Resultado"], name="Resultado",
                              mode="lines+markers", line=dict(color="#ff5a1f", width=3)))
    figt.update_layout(height=250, paper_bgcolor="rgba(0,0,0,0)",
                       plot_bgcolor="rgba(0,0,0,0)", font_color="#e8ebf0",
                       legend=dict(orientation="h", y=1.15),
                       margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(figt, use_container_width=True)

# Insight dinamico
peor = min(["01-G", "01-P", "02"], key=lambda c: er["centros"][c]["resultado_despues"])
mejor = max(["01-G", "01-P", "02"], key=lambda c: er["centros"][c]["resultado_despues"])
st.info(f"En {etiqueta}, el centro que mas aporta es **{nombres_cortos[mejor]}** "
        f"({u.crc(er['centros'][mejor]['resultado_despues'])}) y el que mas pesa "
        f"negativamente es **{nombres_cortos[peor]}** "
        f"({u.crc(er['centros'][peor]['resultado_despues'])}).")

# ---- Exportacion ----
st.download_button(
    "\u2b07 Descargar estado de resultados (Excel)",
    data=rx.libro_estado_resultados(desde, hasta),
    file_name=f"Estado_resultados_{etiqueta.replace(' ','_')}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.caption("El reparto distribuye los centros de apoyo (03 Admin y 04 Marketing) "
           "a los productivos segun su proporcion de ingresos (base racional, NIC 2).")
