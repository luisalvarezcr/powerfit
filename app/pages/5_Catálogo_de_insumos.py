"""Catalogo de insumos: ver, agregar, editar y borrar insumos y sus recetas."""
import streamlit as st
import pandas as pd

import db
import motor_costos as m
import utils as u

st.set_page_config(page_title="Catálogo de insumos · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)
desde, hasta, etiqueta = u.mes_mas_reciente()
mes = desde

st.title("Catálogo de insumos")
st.caption(f"Insumos de la barra con su costo promedio ponderado (NIC 2) · base {etiqueta}")

tab_cat, tab_recetas = st.tabs(["\U0001F9C3 Insumos", "\U0001F4DD Recetas"])

# =========================================================
# CATALOGO DE INSUMOS
# =========================================================
with tab_cat:
    costos = m.costo_unitario_insumos(mes)
    with db.get_conn() as conn:
        insumos = pd.read_sql_query("SELECT * FROM insumos ORDER BY codigo", conn)

    # tabla con costo promedio
    vista = insumos.copy()
    vista["Costo promedio"] = vista["codigo"].apply(lambda c: u.crc(costos.get(c, 0)))
    vista = vista.rename(columns={"codigo": "Código", "nombre": "Insumo", "unidad": "Unidad"})
    st.subheader("Insumos registrados")
    st.dataframe(vista, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        with st.expander("\u2795 Agregar insumo", expanded=False):
            with st.form("add_insumo", clear_on_submit=True):
                codigo = st.text_input("Código", placeholder="INS-013")
                nombre = st.text_input("Nombre del insumo")
                unidad = st.selectbox("Unidad base",
                    ["gramos", "mililitros", "unidades", "kilogramos", "litros",
                     "juegos", "sobres", "onzas"])
                if st.form_submit_button("Guardar", type="primary"):
                    if codigo and nombre:
                        try:
                            with db.get_conn() as conn:
                                conn.execute("INSERT INTO insumos VALUES (?,?,?)",
                                             (codigo, nombre, unidad))
                            st.success(f"Insumo {codigo} agregado."); st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")
                    else:
                        st.warning("Código y nombre son obligatorios.")
    with col2:
        with st.expander("\u270F Editar / borrar insumo", expanded=False):
            if not insumos.empty:
                sel = st.selectbox("Insumo", insumos["codigo"].tolist(), key="ed_ins")
                row = insumos[insumos["codigo"] == sel].iloc[0]
                nuevo_nombre = st.text_input("Nombre", value=row["nombre"], key="ins_nom")
                nueva_unidad = st.text_input("Unidad", value=row["unidad"], key="ins_uni")
                ce, cd = st.columns(2)
                if ce.button("Actualizar", type="primary", key="ins_upd"):
                    with db.get_conn() as conn:
                        conn.execute("UPDATE insumos SET nombre=?, unidad=? WHERE codigo=?",
                                     (nuevo_nombre, nueva_unidad, sel))
                    st.success("Actualizado."); st.rerun()
                if cd.button("Borrar", key="ins_del"):
                    with db.get_conn() as conn:
                        usos = conn.execute("SELECT COUNT(*) FROM recetas WHERE insumo=?", (sel,)).fetchone()[0]
                        if usos > 0:
                            st.error(f"No se puede borrar: el insumo se usa en {usos} receta(s).")
                        else:
                            conn.execute("DELETE FROM insumos WHERE codigo=?", (sel,))
                            st.success("Borrado."); st.rerun()

    st.download_button(
        "\u2b07 Exportar catalogo de insumos (Excel)",
        data=u.df_to_excel_bytes({"Insumos": vista}),
        file_name="Catalogo_insumos.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# =========================================================
# RECETAS
# =========================================================
with tab_recetas:
    st.subheader("Recetas por producto")
    st.caption("Cantidad de cada insumo por porción. Define el costo de insumos del producto.")

    with db.get_conn() as conn:
        productos = pd.read_sql_query(
            "SELECT codigo, nombre FROM productos WHERE tipo IN ('Batido','Bebida') ORDER BY codigo", conn)
        insumos_all = [r[0] for r in conn.execute("SELECT codigo FROM insumos").fetchall()]

    if not productos.empty:
        prod_sel = st.selectbox(
            "Producto", productos["codigo"].tolist(),
            format_func=lambda c: f"{c} - {productos[productos['codigo']==c]['nombre'].iloc[0]}")

        costos = m.costo_unitario_insumos(mes)
        with db.get_conn() as conn:
            rec = pd.read_sql_query(
                "SELECT r.id, r.insumo, i.nombre, r.cant_porcion, i.unidad "
                "FROM recetas r JOIN insumos i ON i.codigo=r.insumo WHERE r.producto=?",
                conn, params=(prod_sel,))

        if not rec.empty:
            rec["Costo unit."] = rec["insumo"].apply(lambda c: costos.get(c, 0))
            rec["Subtotal"] = rec["cant_porcion"] * rec["Costo unit."]
            total_ins = rec["Subtotal"].sum()
            disp = rec.copy()
            disp["Costo unit."] = disp["Costo unit."].apply(u.crc)
            disp["Subtotal"] = disp["Subtotal"].apply(u.crc)
            disp = disp.rename(columns={"insumo": "Código", "nombre": "Insumo",
                                        "cant_porcion": "Cant/porción", "unidad": "Unidad"})
            st.dataframe(disp[["Código", "Insumo", "Cant/porción", "Unidad", "Costo unit.", "Subtotal"]],
                         use_container_width=True, hide_index=True)
            st.metric("Costo de insumos por porción", u.crc(total_ins))
        else:
            st.info("Este producto no tiene receta cargada.")

        c1, c2 = st.columns(2)
        with c1:
            with st.expander("\u2795 Agregar insumo a la receta"):
                with st.form("add_rec", clear_on_submit=True):
                    ins = st.selectbox("Insumo", insumos_all)
                    cant = st.number_input("Cantidad por porción", min_value=0.0, step=0.01, format="%.2f")
                    if st.form_submit_button("Agregar", type="primary"):
                        try:
                            with db.get_conn() as conn:
                                conn.execute(
                                    "INSERT INTO recetas (producto,insumo,cant_porcion) VALUES (?,?,?)",
                                    (prod_sel, ins, cant))
                            st.success("Insumo agregado a la receta."); st.rerun()
                        except Exception as e:
                            st.error(f"Ese insumo ya esta en la receta o hubo un error: {e}")
        with c2:
            with st.expander("\U0001F5D1 Quitar insumo de la receta"):
                if not rec.empty:
                    quitar = st.selectbox("Insumo a quitar", rec["insumo"].tolist())
                    if st.button("Quitar de la receta"):
                        with db.get_conn() as conn:
                            conn.execute("DELETE FROM recetas WHERE producto=? AND insumo=?",
                                         (prod_sel, quitar))
                        st.success("Insumo quitado."); st.rerun()

st.caption("El costo promedio se calcula desde el inventario del período: "
           "(valor inicial + compras) / (cantidad inicial + comprada).")
