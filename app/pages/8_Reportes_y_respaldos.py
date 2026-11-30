"""Reportes exportables y respaldos de la base de datos."""
import streamlit as st
import pandas as pd
import shutil
from datetime import datetime
from pathlib import Path

import db
import motor_costos as m
import reportes_excel as rx
import utils as u

st.set_page_config(page_title="Reportes y respaldos · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)
desde, hasta, etiqueta = u.mes_mas_reciente()

st.title("Reportes y respaldos")
st.caption(f"Período activo: **{etiqueta}**")

col1, col2 = st.columns(2)

# ---- REPORTES ----
with col1:
    st.subheader("\U0001F4E5 Descargar reportes")
    st.caption("Cada reporte se exporta a Excel para análisis externo")

    # Reporte integral: todas las hojas de la base
    with db.get_conn() as conn:
        tablas = {
            "Productos": pd.read_sql_query("SELECT * FROM productos", conn),
            "Ventas": pd.read_sql_query("SELECT * FROM ventas", conn),
            "Gastos": pd.read_sql_query("SELECT * FROM gastos", conn),
            "Personal": pd.read_sql_query("SELECT * FROM personal", conn),
            "Activos": pd.read_sql_query("SELECT * FROM activos", conn),
            "Inventario": pd.read_sql_query("SELECT * FROM inventario", conn),
            "Recetas": pd.read_sql_query("SELECT * FROM recetas", conn),
        }
    st.download_button(
        "\u2b07 Base de datos completa (Excel, todas las hojas)",
        data=u.df_to_excel_bytes(tablas),
        file_name="PowerFit_base_completa.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True)

    # Estados financieros con formato oficial (mes mas reciente)
    xlsx = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    sufijo = etiqueta.replace(" ", "_")
    st.download_button(
        "\u2b07 Estados financieros completos (Excel, 3 estados)",
        data=rx.libro_estados_completo(desde, hasta),
        file_name=f"Estados_financieros_{sufijo}.xlsx", mime=xlsx,
        use_container_width=True)
    st.download_button(
        "\u2b07 Estado de costos del servicio prestado (Excel)",
        data=rx.libro_estado_costos(desde, hasta),
        file_name=f"Estado_costos_{sufijo}.xlsx", mime=xlsx,
        use_container_width=True)
    st.download_button(
        "\u2b07 Estado de resultados y resultados por centro (Excel)",
        data=rx.libro_estado_resultados(desde, hasta),
        file_name=f"Estado_resultados_{sufijo}.xlsx", mime=xlsx,
        use_container_width=True)
    st.caption("Para otro período, descargá los estados desde las páginas Estado de "
               "costos o Estado de resultados, que tienen el filtro de período.")

# ---- RESPALDOS ----
with col2:
    st.subheader("\U0001F4BE Respaldos de la base de datos")
    st.caption("Un clic guarda una copia fechada de toda la información")

    backup_dir = db.DATA_DIR / "respaldos"
    backup_dir.mkdir(exist_ok=True)

    if st.button("Crear respaldo ahora", type="primary", use_container_width=True):
        ts = datetime.now().strftime("%Y-%m-%d_%H%M")
        dest = backup_dir / f"powerfit_{ts}.db"
        shutil.copy(db.DB_PATH, dest)
        st.success(f"Respaldo creado: {dest.name}")

    # Descargar la base directamente
    if db.DB_PATH.exists():
        with open(db.DB_PATH, "rb") as f:
            st.download_button(
                "\u2b07 Descargar base de datos (.db)",
                data=f.read(),
                file_name="powerfit.db",
                use_container_width=True)

    st.markdown("**Respaldos existentes:**")
    respaldos = sorted(backup_dir.glob("*.db"), reverse=True)
    if respaldos:
        df_bk = pd.DataFrame([
            {"Respaldo": r.name,
             "Fecha": datetime.fromtimestamp(r.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
             "Tamaño": f"{r.stat().st_size/1024:.0f} KB"}
            for r in respaldos])
        st.dataframe(df_bk, use_container_width=True, hide_index=True)
    else:
        st.info("Aún no hay respaldos. Creá el primero con el botón de arriba.")

st.divider()
st.caption("Toda la información vive en un solo archivo local (datos/powerfit.db). "
           "Sin servidor, sin internet. Respaldar es copiar ese archivo.")
