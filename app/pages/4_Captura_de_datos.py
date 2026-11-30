"""Captura de datos: CRUD de productos, ventas y gastos."""
import streamlit as st
import pandas as pd

import db
import utils as u

st.set_page_config(page_title="Captura de datos · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)
st.title("Captura de datos")
st.caption("Registro, edición y eliminación de productos, ventas y gastos")

tab_prod, tab_ventas, tab_gastos = st.tabs(
    ["\U0001F3CB Productos y servicios", "\U0001F9FE Ventas", "\U0001F4B8 Gastos"])

# =========================================================
# PRODUCTOS
# =========================================================
with tab_prod:
    with db.get_conn() as conn:
        centros = [r[0] for r in conn.execute("SELECT codigo FROM centros").fetchall()]
        cuentas = [r[0] for r in conn.execute(
            "SELECT codigo FROM cuentas WHERE grupo LIKE '4%'").fetchall()]
        productos = pd.read_sql_query("SELECT * FROM productos ORDER BY codigo", conn)

    st.subheader("Catálogo actual")
    st.dataframe(productos, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        with st.expander("\u2795 Agregar producto", expanded=False):
            with st.form("add_prod", clear_on_submit=True):
                codigo = st.text_input("Código", placeholder="BAT06")
                nombre = st.text_input("Nombre")
                tipo = st.selectbox("Tipo", ["Servicio", "Batido", "Bebida", "Producto"])
                centro = st.selectbox("Centro", centros)
                precio = st.number_input("Precio ref. neto", min_value=0.0, step=100.0)
                cuenta = st.selectbox("Cuenta de ingreso", cuentas)
                notas = st.text_input("Notas")
                if st.form_submit_button("Guardar", type="primary"):
                    if codigo and nombre:
                        try:
                            with db.get_conn() as conn:
                                conn.execute(
                                    "INSERT INTO productos VALUES (?,?,?,?,?,?,?)",
                                    (codigo, nombre, tipo, centro, precio, cuenta, notas))
                            st.success(f"Producto {codigo} agregado.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {e}")
                    else:
                        st.warning("Código y nombre son obligatorios.")
    with col2:
        with st.expander("\u270F Editar / borrar producto", expanded=False):
            if not productos.empty:
                sel = st.selectbox("Producto", productos["codigo"].tolist(), key="ed_prod")
                row = productos[productos["codigo"] == sel].iloc[0]
                nuevo_precio = st.number_input("Nuevo precio", value=float(row["precio_ref"]), step=100.0)
                nuevo_nombre = st.text_input("Nuevo nombre", value=row["nombre"])
                cedit, cdel = st.columns(2)
                if cedit.button("Actualizar", type="primary"):
                    with db.get_conn() as conn:
                        conn.execute("UPDATE productos SET precio_ref=?, nombre=? WHERE codigo=?",
                                     (nuevo_precio, nuevo_nombre, sel))
                    st.success("Actualizado."); st.rerun()
                if cdel.button("Borrar", type="secondary"):
                    with db.get_conn() as conn:
                        usos = conn.execute(
                            "SELECT (SELECT COUNT(*) FROM ventas WHERE producto=?) + "
                            "(SELECT COUNT(*) FROM recetas WHERE producto=?)", (sel, sel)).fetchone()[0]
                    if usos:
                        st.error(f"No se puede borrar {sel}: tiene ventas o una receta registradas. "
                                 "Para dejar de venderlo, cambiale el nombre (por ejemplo, agregá "
                                 "'(descontinuado)') y conservá su historial.")
                    else:
                        with db.get_conn() as conn:
                            conn.execute("DELETE FROM productos WHERE codigo=?", (sel,))
                        st.success("Borrado."); st.rerun()

    st.download_button(
        "\u2b07 Exportar catálogo (Excel)",
        data=u.df_to_excel_bytes({"Productos": productos}),
        file_name="Productos.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# =========================================================
# VENTAS
# =========================================================
with tab_ventas:
    with db.get_conn() as conn:
        prod_cods = [r[0] for r in conn.execute("SELECT codigo FROM productos").fetchall()]
        ventas = pd.read_sql_query(
            """SELECT v.id, v.fecha, v.comprobante, v.cliente, v.producto,
                      v.cantidad, v.precio_unit, v.descuento,
                      (v.cantidad*v.precio_unit - v.descuento) AS neto
               FROM ventas v ORDER BY v.fecha DESC, v.id DESC LIMIT 200""", conn)

    st.subheader("Ventas recientes (últimas 200)")
    st.caption(f"Total de registros en el período mostrado: {len(ventas)}")
    st.dataframe(ventas, use_container_width=True, hide_index=True)

    with st.expander("\u2795 Registrar venta", expanded=False):
        with st.form("add_venta", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            fecha = c1.date_input("Fecha del ingreso")
            prod = c2.selectbox("Producto", prod_cods)
            cliente = c3.text_input("Cliente / referencia")
            c4, c5, c6 = st.columns(3)
            cant = c4.number_input("Cantidad", min_value=1.0, step=1.0, value=1.0)
            precio = c5.number_input("Precio unitario (0 = precio del catálogo)", min_value=0.0, step=100.0)
            desc = c6.number_input("Descuento total", min_value=0.0, step=100.0)
            comp = st.text_input("Comprobante")
            if st.form_submit_button("Registrar venta", type="primary"):
                with db.get_conn() as conn:
                    if precio == 0:
                        precio = conn.execute("SELECT precio_ref FROM productos WHERE codigo=?",
                                              (prod,)).fetchone()[0] or 0
                    conn.execute(
                        "INSERT INTO ventas (fecha,comprobante,cliente,producto,cantidad,precio_unit,descuento) "
                        "VALUES (?,?,?,?,?,?,?)",
                        (fecha.isoformat(), comp, cliente, prod, cant, precio, desc))
                st.success("Venta registrada."); st.rerun()

    with st.expander("\U0001F5D1 Borrar venta por ID", expanded=False):
        del_id = st.number_input("ID a borrar", min_value=1, step=1)
        if st.button("Borrar venta"):
            with db.get_conn() as conn:
                n = conn.execute("DELETE FROM ventas WHERE id=?", (int(del_id),)).rowcount
            if n:
                st.success("Venta borrada."); st.rerun()
            else:
                st.warning(f"No existe una venta con ID {int(del_id)}.")

    st.download_button(
        "\u2b07 Exportar ventas (Excel)",
        data=u.df_to_excel_bytes({"Ventas": ventas}),
        file_name="Ventas.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# =========================================================
# GASTOS
# =========================================================
with tab_gastos:
    with db.get_conn() as conn:
        centros = [r[0] for r in conn.execute("SELECT codigo FROM centros").fetchall()]
        cuentas_g = [r[0] for r in conn.execute(
            "SELECT codigo FROM cuentas WHERE grupo LIKE '6%' OR grupo LIKE '5%'").fetchall()]
        gastos = pd.read_sql_query(
            "SELECT id, fecha, concepto, cuenta, centro, comportamiento, monto, notas "
            "FROM gastos ORDER BY fecha DESC, id DESC LIMIT 200", conn)

    st.subheader("Gastos registrados (últimos 200)")
    st.dataframe(gastos, use_container_width=True, hide_index=True)

    with st.expander("\u2795 Registrar gasto", expanded=False):
        with st.form("add_gasto", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            fecha = c1.date_input("Fecha del gasto")
            concepto = c2.text_input("Concepto")
            cuenta = c3.selectbox("Cuenta contable", cuentas_g)
            c4, c5, c6 = st.columns(3)
            centro = c4.selectbox("Centro", centros)
            comport = c5.selectbox("Comportamiento", ["Fijo", "Variable"])
            monto = c6.number_input("Monto", min_value=0.0, step=1000.0)
            notas = st.text_input("Notas", key="gnotas")
            if st.form_submit_button("Registrar gasto", type="primary"):
                with db.get_conn() as conn:
                    conn.execute(
                        "INSERT INTO gastos (fecha,comprobante,proveedor,concepto,cuenta,centro,comportamiento,monto,notas) "
                        "VALUES (?,?,?,?,?,?,?,?,?)",
                        (fecha.isoformat(), "", "", concepto, cuenta, centro, comport, monto, notas))
                st.success("Gasto registrado."); st.rerun()

    with st.expander("\U0001F5D1 Borrar gasto por ID", expanded=False):
        del_gid = st.number_input("ID a borrar", min_value=1, step=1, key="del_gasto")
        if st.button("Borrar gasto"):
            with db.get_conn() as conn:
                n = conn.execute("DELETE FROM gastos WHERE id=?", (int(del_gid),)).rowcount
            if n:
                st.success("Gasto borrado."); st.rerun()
            else:
                st.warning(f"No existe un gasto con ID {int(del_gid)}.")

    st.download_button(
        "\u2b07 Exportar gastos (Excel)",
        data=u.df_to_excel_bytes({"Gastos": gastos}),
        file_name="Gastos.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
