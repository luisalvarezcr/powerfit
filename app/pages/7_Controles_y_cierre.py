"""Controles de calidad de la informacion, cierre de mes y bitacora de cambios."""
import pandas as pd
import streamlit as st

import db
import edicion as ed
import operacion as op
import utils as u

st.set_page_config(page_title="Controles y cierre · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)

st.title("Controles y cierre")
st.caption("Antes de usar las cifras de un mes, revisá sus controles. Cuando todo esté correcto, cerralo: "
           "un mes cerrado ya no se puede modificar por error.")

ICONO = {op.OK: "✅", op.ADV: "⚠️", op.ERR: "❌"}
meses = op.meses_con_datos()
if not meses:
    st.info("Todavía no hay información registrada.")
    st.stop()


def nombre(mes):
    return f"{u.MESES_ES[int(mes[5:7])].capitalize()} {mes[:4]}"


mes = st.selectbox("Mes", meses, index=len(meses) - 1, format_func=nombre)
with db.get_conn() as conn:
    cierre = conn.execute("SELECT fecha_cierre FROM cierres WHERE mes=?", (mes,)).fetchone()

controles = op.controles_mes(mes)
errores = sum(1 for _c, e, _d in controles if e == op.ERR)
avisos = sum(1 for _c, e, _d in controles if e == op.ADV)

c1, c2, c3 = st.columns(3)
c1.metric("Estado del mes", "Cerrado 🔒" if cierre else "Abierto")
c2.metric("Errores", errores)
c3.metric("Advertencias", avisos)

st.dataframe(pd.DataFrame([{"": ICONO[e], "Control": c, "Resultado": e, "Detalle": d} for c, e, d in controles]),
             hide_index=True, use_container_width=True)
st.caption("❌ Error: hay que corregirlo antes de cerrar el mes. ⚠️ Advertencia: conviene revisarlo, pero no "
           "impide el cierre. Las correcciones se hacen en Captura de datos o en Configuración.")

st.divider()
if cierre:
    st.success(f"{nombre(mes)} se cerró el {cierre[0]}. Sus datos no se pueden modificar.")
    with st.expander("Reabrir el mes"):
        st.write("Reabrí el mes solo para corregir un error. Después de corregirlo, revisá los controles y "
                 "volvé a cerrarlo.")
        if st.checkbox("Entiendo que reabrir permite modificar los datos del mes", key="conf_reabrir"):
            if st.button("Reabrir mes"):
                op.reabrir_mes(mes)
                st.rerun()
else:
    if errores:
        st.error(f"{nombre(mes)} tiene {errores} error(es). Corregilos para poder cerrarlo.")
    else:
        st.info("Todos los controles obligatorios están correctos. Al cerrar el mes, sus ventas, gastos, "
                "personal, inventario y clientes quedan protegidos contra cambios.")
        if st.button(f"Cerrar {nombre(mes)}", type="primary"):
            op.cerrar_mes(mes)
            st.rerun()

# ---- Estado de todos los meses ----
st.divider()
st.subheader("Estado de todos los meses")
cerrados = ed.meses_cerrados()
resumen = []
for x in meses:
    ctr = op.controles_mes(x)
    resumen.append({"Mes": nombre(x), "Estado": "Cerrado 🔒" if x in cerrados else "Abierto",
                    "Errores": sum(1 for _c, e, _d in ctr if e == op.ERR),
                    "Advertencias": sum(1 for _c, e, _d in ctr if e == op.ADV)})
st.dataframe(pd.DataFrame(resumen), hide_index=True, use_container_width=True)

# ---- Bitacora ----
st.divider()
st.subheader("Bitácora de cambios")
with db.get_conn() as conn:
    bit = pd.read_sql_query("SELECT fecha_hora AS 'Fecha y hora', tabla AS Tabla, accion AS Acción, "
                            "detalle AS Detalle FROM bitacora ORDER BY id DESC LIMIT 200", conn)
if bit.empty:
    st.caption("Todavía no hay cambios registrados desde la aplicación.")
else:
    st.dataframe(bit, hide_index=True, use_container_width=True)
    st.download_button("⬇ Descargar bitácora (Excel)", data=u.df_to_excel_bytes({"Bitácora": bit}),
                       file_name="Bitacora_PowerFit.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
st.caption("Antes del primer cambio de cada día se guarda automáticamente una copia de la base de datos "
           "en datos/respaldos.")
