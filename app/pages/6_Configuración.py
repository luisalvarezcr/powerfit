"""Configuracion: productos, equipos, cuentas, centros de costo y capacidad normal."""
import pandas as pd
import streamlit as st

import db
import edicion as ed
import utils as u

st.set_page_config(page_title="Configuración · Power Fit", page_icon=u.ICONO, layout="wide")
db.init_db()
u.aplicar_marca(st)
cc = st.column_config

st.title("Configuración")
st.caption("Datos que cambian poco: el catálogo de productos, los equipos, las cuentas contables, los centros "
           "de costo y la capacidad normal. Editá en las tablas y confirmá con **Guardar cambios**.")

with db.get_conn() as conn:
    centros_df = pd.read_sql_query("SELECT * FROM centros ORDER BY codigo", conn)
    cuentas_ing = [r[0] for r in conn.execute("SELECT codigo FROM cuentas WHERE grupo LIKE '4%' ORDER BY codigo")]
CENTROS = list(centros_df["codigo"])
PRODUCTIVOS = list(centros_df[centros_df["tipo"] == "productivo"]["codigo"])
TIPOS = ["Servicio", "Batido", "Bebida", "Producto"]

t_prod, t_act, t_cta, t_cen, t_cap = st.tabs(
    ["🏋️ Productos y servicios", "🛠️ Equipos", "📒 Cuentas contables", "🏢 Centros de costo", "📏 Parámetros"])


def usado(sql, valor):
    with db.get_conn() as conn:
        return conn.execute(sql, (valor,)).fetchone()[0] > 0


# ================================================================= PRODUCTOS
with t_prod:
    with db.get_conn() as conn:
        dp = pd.read_sql_query("SELECT codigo, nombre, tipo, centro, precio_ref, cuenta_ingreso, notas "
                               "FROM productos ORDER BY centro, codigo", conn)

    def validar_prod(f, conn):
        e = []
        if not f.get("nombre"):
            e.append("escribí el nombre")
        if f.get("tipo") not in TIPOS:
            e.append("elegí el tipo")
        if f.get("centro") not in PRODUCTIVOS:
            e.append("el centro debe ser 01-G, 01-P o 02")
        if f.get("precio_ref") is None or f["precio_ref"] < 0:
            e.append("el precio no puede quedar vacío ni ser negativo")
        if f.get("cuenta_ingreso") not in cuentas_ing:
            e.append("elegí una cuenta de ingreso (4.x)")
        return e

    columnas = {"codigo": "texto", "nombre": "texto", "tipo": "texto", "centro": "texto",
                "precio_ref": "numero", "cuenta_ingreso": "texto", "notas": "texto"}
    ed.tabla_editable(
        st, dp, "productos", "productos", "codigo", columnas,
        {"codigo": cc.TextColumn("Código"), "nombre": cc.TextColumn("Nombre", required=True),
         "tipo": cc.SelectboxColumn("Tipo", options=TIPOS, required=True),
         "centro": cc.SelectboxColumn("Centro", options=PRODUCTIVOS, required=True),
         "precio_ref": cc.NumberColumn("Precio (sin IVA)", min_value=0, format="localized"),
         "cuenta_ingreso": cc.SelectboxColumn("Cuenta de ingreso", options=cuentas_ing, required=True),
         "notas": cc.TextColumn("Notas")},
        validar=validar_prod, permitir_filas=False, autoincremento=False,
        ayuda="El precio es la referencia para registrar ventas; cambiarlo no modifica las ventas ya registradas.")

    c1, c2 = st.columns(2)
    with c1.expander("➕ Agregar producto o servicio"):
        with st.form("nuevo_prod", clear_on_submit=True):
            n_cod = st.text_input("Código", placeholder="BAT06")
            n_nom = st.text_input("Nombre")
            n_tip = st.selectbox("Tipo", TIPOS)
            n_cen = st.selectbox("Centro", PRODUCTIVOS)
            n_pre = st.number_input("Precio (sin IVA)", min_value=0.0, step=100.0)
            n_cta = st.selectbox("Cuenta de ingreso", cuentas_ing)
            if st.form_submit_button("Agregar", type="primary"):
                fila = {"codigo": n_cod.strip().upper(), "nombre": n_nom.strip(), "tipo": n_tip, "centro": n_cen,
                        "precio_ref": n_pre, "cuenta_ingreso": n_cta, "notas": None, "_fila": "producto nuevo"}
                with db.get_conn() as conn:
                    err = validar_prod(fila, conn)
                    if not fila["codigo"]:
                        err.append("escribí el código")
                    elif conn.execute("SELECT 1 FROM productos WHERE codigo=?", (fila["codigo"],)).fetchone():
                        err.append("ese código ya existe")
                ok, msj = (False, err) if err else ed.guardar("productos", "codigo", columnas, [fila], [], [],
                                                              autoincremento=False)
                (st.success if ok else st.error)("; ".join(msj))
                if ok:
                    st.rerun()
    with c2.expander("🗑️ Borrar producto"):
        sel = st.selectbox("Producto", list(dp["codigo"]), key="borrar_prod")
        if st.button("Borrar producto"):
            if usado("SELECT (SELECT COUNT(*) FROM ventas WHERE producto=?1) + "
                     "(SELECT COUNT(*) FROM recetas WHERE producto=?1)", sel):
                st.error(f"{sel} tiene ventas o receta registradas y no se puede borrar. Para dejar de venderlo, "
                         "agregale '(descontinuado)' al nombre.")
            else:
                ed.guardar("productos", "codigo", columnas, [], [], [{"codigo": sel, "_fila": sel}],
                           autoincremento=False)
                st.rerun()

# ================================================================= EQUIPOS
with t_act:
    with db.get_conn() as conn:
        da = pd.read_sql_query("SELECT codigo, equipo, centro, inicio_uso, costo, valor_residual, vida_meses, "
                               "ultimo_mes FROM activos ORDER BY codigo", conn)
    for c in ("inicio_uso", "ultimo_mes"):
        da[c] = pd.to_datetime(da[c]).dt.date

    def validar_act(f, conn):
        e = []
        if not f.get("equipo"):
            e.append("escribí el nombre del equipo")
        if f.get("centro") not in CENTROS:
            e.append("elegí el centro donde se usa")
        if not f.get("inicio_uso"):
            e.append("indicá la fecha de inicio de uso")
        if not f.get("costo") or f["costo"] <= 0:
            e.append("el costo debe ser mayor que 0")
        f["valor_residual"] = f.get("valor_residual") or 0
        if f["valor_residual"] < 0 or f["valor_residual"] >= (f.get("costo") or 0):
            e.append("el valor residual debe ser menor que el costo")
        if not f.get("vida_meses") or f["vida_meses"] <= 0:
            e.append("la vida útil debe ser de al menos 1 mes")
        if f.get("ultimo_mes") and f.get("inicio_uso") and f["ultimo_mes"] < f["inicio_uso"]:
            e.append("el último mes de uso no puede ser anterior al inicio")
        return e

    col_act = {"codigo": "texto", "equipo": "texto", "centro": "texto", "inicio_uso": "fecha", "costo": "numero",
               "valor_residual": "numero", "vida_meses": "entero", "ultimo_mes": "fecha"}
    st.warning("Los cambios en equipos recalculan la depreciación de todos los meses, incluidos los cerrados. "
               "Registrá aquí solo correcciones justificadas; para un equipo dado de baja, indicá su último mes de uso.")
    ed.tabla_editable(
        st, da, "activos", "activos", "codigo", col_act,
        {"codigo": cc.TextColumn("Código"), "equipo": cc.TextColumn("Equipo", required=True),
         "centro": cc.SelectboxColumn("Centro", options=CENTROS, required=True),
         "inicio_uso": cc.DateColumn("Inicio de uso", format="DD/MM/YYYY", required=True),
         "costo": cc.NumberColumn("Costo de compra", min_value=0, format="localized"),
         "valor_residual": cc.NumberColumn("Valor residual", min_value=0, format="localized"),
         "vida_meses": cc.NumberColumn("Vida útil (meses)", min_value=1, step=1),
         "ultimo_mes": cc.DateColumn("Último mes de uso", format="DD/MM/YYYY",
                                     help="Solo si el equipo se dio de baja")},
        validar=validar_act, permitir_filas=False, autoincremento=False)
    if not da.empty:
        dep = da.copy()
        dep["Depreciación mensual"] = ((dep["costo"] - dep["valor_residual"]) / dep["vida_meses"]).apply(u.crc)
        st.dataframe(dep[["codigo", "equipo", "centro", "Depreciación mensual"]].rename(
            columns={"codigo": "Código", "equipo": "Equipo", "centro": "Centro"}), hide_index=True, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1.expander("➕ Agregar equipo"):
        with st.form("nuevo_act", clear_on_submit=True):
            a_cod = st.text_input("Código", placeholder="ACT-009")
            a_equ = st.text_input("Equipo")
            a_cen = st.selectbox("Centro", CENTROS)
            a_ini = st.date_input("Inicio de uso")
            a_cos = st.number_input("Costo de compra", min_value=0.0, step=1000.0)
            a_res = st.number_input("Valor residual", min_value=0.0, step=1000.0)
            a_vid = st.number_input("Vida útil (meses)", min_value=1, step=1, value=60)
            if st.form_submit_button("Agregar", type="primary"):
                fila = {"codigo": a_cod.strip().upper(), "equipo": a_equ.strip(), "centro": a_cen,
                        "inicio_uso": a_ini.isoformat(), "costo": a_cos, "valor_residual": a_res,
                        "vida_meses": int(a_vid), "ultimo_mes": None, "_fila": "equipo nuevo"}
                with db.get_conn() as conn:
                    err = validar_act(fila, conn)
                    if not fila["codigo"]:
                        err.append("escribí el código")
                    elif conn.execute("SELECT 1 FROM activos WHERE codigo=?", (fila["codigo"],)).fetchone():
                        err.append("ese código ya existe")
                ok, msj = (False, err) if err else ed.guardar("activos", "codigo", col_act, [fila], [], [],
                                                              autoincremento=False)
                (st.success if ok else st.error)("; ".join(msj))
                if ok:
                    st.rerun()
    with c2.expander("🗑️ Borrar equipo"):
        st.caption("Borrar un equipo elimina su depreciación de todos los meses. Si se dio de baja, es mejor "
                   "indicar su último mes de uso en la tabla.")
        sel = st.selectbox("Equipo", list(da["codigo"]), key="borrar_act")
        if st.button("Borrar equipo"):
            ed.guardar("activos", "codigo", col_act, [], [], [{"codigo": sel, "_fila": sel}], autoincremento=False)
            st.rerun()

# ================================================================= CUENTAS
with t_cta:
    with db.get_conn() as conn:
        dc = pd.read_sql_query("SELECT codigo, nombre, grupo, naturaleza FROM cuentas ORDER BY codigo", conn)
    col_cta = {"codigo": "texto", "nombre": "texto", "grupo": "texto", "naturaleza": "texto"}

    def validar_cta(f, conn):
        return [] if f.get("nombre") else ["escribí el nombre de la cuenta"]

    ed.tabla_editable(
        st, dc, "cuentas", "cuentas", "codigo", col_cta,
        {"codigo": cc.TextColumn("Código"), "nombre": cc.TextColumn("Cuenta", required=True),
         "grupo": cc.TextColumn("Grupo"),
         "naturaleza": cc.SelectboxColumn("Naturaleza", options=["Deudora", "Acreedora", "Acreedora (contraactivo)",
                                                                 "Deudora o acreedora"])},
        validar=validar_cta, permitir_filas=False, autoincremento=False,
        ayuda="Catálogo del Manual de Cuentas. Los gastos usan cuentas 5.x y 6.x; los productos, cuentas 4.x.")
    c1, c2 = st.columns(2)
    with c1.expander("➕ Agregar cuenta"):
        with st.form("nueva_cta", clear_on_submit=True):
            k_cod = st.text_input("Código", placeholder="6.1.21")
            k_nom = st.text_input("Nombre")
            k_nat = st.selectbox("Naturaleza", ["Deudora", "Acreedora"])
            if st.form_submit_button("Agregar", type="primary"):
                cod = k_cod.strip()
                partes = cod.split(".")
                with db.get_conn() as conn:
                    existe = conn.execute("SELECT 1 FROM cuentas WHERE codigo=?", (cod,)).fetchone()
                if len(partes) != 3 or not all(p.isdigit() for p in partes):
                    st.error("El código debe tener la forma 6.1.21.")
                elif existe or not k_nom.strip():
                    st.error("El código ya existe o falta el nombre.")
                else:
                    ed.guardar("cuentas", "codigo", col_cta,
                               [{"codigo": cod, "nombre": k_nom.strip(), "grupo": ".".join(partes[:2]),
                                 "naturaleza": k_nat, "_fila": cod}], [], [], autoincremento=False)
                    st.rerun()
    with c2.expander("🗑️ Borrar cuenta"):
        sel = st.selectbox("Cuenta", list(dc["codigo"]), key="borrar_cta")
        if st.button("Borrar cuenta"):
            if usado("SELECT (SELECT COUNT(*) FROM gastos WHERE cuenta=?1) + "
                     "(SELECT COUNT(*) FROM productos WHERE cuenta_ingreso=?1)", sel):
                st.error("La cuenta tiene gastos o productos asociados y no se puede borrar.")
            else:
                ed.guardar("cuentas", "codigo", col_cta, [], [], [{"codigo": sel, "_fila": sel}],
                           autoincremento=False)
                st.rerun()

# ================================================================= CENTROS
with t_cen:
    col_cen = {"codigo": "texto", "nombre": "texto", "tipo": "texto", "descripcion": "texto"}
    ed.tabla_editable(
        st, centros_df, "centros", "centros", "codigo", col_cen,
        {"codigo": cc.TextColumn("Código"), "nombre": cc.TextColumn("Centro", required=True),
         "tipo": cc.TextColumn("Tipo"), "descripcion": cc.TextColumn("Descripción")},
        validar=lambda f, conn: [] if f.get("nombre") else ["escribí el nombre"],
        permitir_filas=False, autoincremento=False, deshabilitadas=["tipo"],
        ayuda="Se pueden cambiar el nombre y la descripción. Los códigos y el tipo (productivo o de apoyo) "
              "son fijos porque el cálculo del reparto depende de ellos.")

# ================================================================= CAPACIDAD
with t_cap:
    st.markdown("La **capacidad normal** es lo que cada área puede atender en un mes normal. Se usa para la tasa "
                "predeterminada de costos indirectos (CIF presupuestado ÷ capacidad normal, NIC 2 párr. 13). "
                "Revisala una vez al año o cuando cambie la estructura del gimnasio.")
    with db.get_conn() as conn:
        actuales = {r[0]: float(r[1]) for r in conn.execute(
            "SELECT clave, valor FROM parametros WHERE clave LIKE 'capacidad_%'").fetchall()}
    with st.form("capacidad"):
        c1, c2, c3 = st.columns(3)
        v_g = c1.number_input("01-G · socios por mes", min_value=1, step=1, value=int(actuales.get("capacidad_01-G", 125)))
        v_p = c2.number_input("01-P · sesiones por mes", min_value=1, step=1, value=int(actuales.get("capacidad_01-P", 10)))
        v_b = c3.number_input("02 · productos de barra por mes", min_value=1, step=1,
                              value=int(actuales.get("capacidad_02", 150)))
        if st.form_submit_button("Guardar", type="primary"):
            ed.respaldo_automatico()
            with db.get_conn() as conn:
                for clave, valor in (("capacidad_01-G", v_g), ("capacidad_01-P", v_p), ("capacidad_02", v_b)):
                    conn.execute("INSERT OR REPLACE INTO parametros (clave, valor) VALUES (?,?)", (clave, str(valor)))
                ed.registrar_bitacora(conn, "parametros", "edición",
                                      f"Capacidad normal: 01-G {v_g}, 01-P {v_p}, 02 {v_b}")
            st.success("Capacidad normal guardada.")

    st.divider()
    st.markdown("La **tasa de cargas sociales** se aplica al salario cuando se registra o modifica una persona en "
                "Captura de datos → Personal. Incluye las cargas patronales y las provisiones de aguinaldo y "
                "vacaciones (NIC 19). Los meses ya registrados conservan sus cargas hasta que se modifique a la persona.")
    with st.form("tasa_cargas"):
        tasa_actual = 0.30
        with db.get_conn() as conn:
            fila = conn.execute("SELECT valor FROM parametros WHERE clave='tasa_cargas'").fetchone()
        if fila:
            tasa_actual = float(fila[0])
        v_t = st.number_input("Tasa de cargas sociales (% del salario)", min_value=0.0, max_value=100.0,
                              step=0.5, value=round(tasa_actual * 100, 2))
        if st.form_submit_button("Guardar tasa", type="primary"):
            ed.respaldo_automatico()
            with db.get_conn() as conn:
                conn.execute("INSERT OR REPLACE INTO parametros (clave, valor) VALUES ('tasa_cargas', ?)",
                             (str(v_t / 100),))
                ed.registrar_bitacora(conn, "parametros", "edición", f"Tasa de cargas sociales: {v_t:g} %")
            st.success("Tasa de cargas sociales guardada.")
