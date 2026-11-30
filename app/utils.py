"""Utilidades compartidas: formato de moneda, rangos de periodo, exportacion."""
import io
from datetime import date
import pandas as pd


def crc(valor):
    """Formatea un numero como colones costarricenses."""
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return "-"
    neg = v < 0
    s = f"\u20a1{abs(v):,.0f}"
    return f"({s})" if neg else s


def pct(valor, dec=1):
    try:
        return f"{float(valor)*100:.{dec}f}%"
    except (TypeError, ValueError):
        return "-"


MESES_ES = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio",
            "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"]


def nombre_mes(iso_mes):
    d = date.fromisoformat(iso_mes)
    return f"{MESES_ES[d.month].capitalize()} {d.year}"


def rango_periodo(tipo, anio, mes=None, trimestre=None):
    """
    Devuelve (desde, hasta) ISO segun el tipo de periodo.
    tipo: 'mes', 'trimestre', 'ytd', 'anio'
    """
    if tipo == "mes":
        d0 = date(anio, mes, 1)
        if mes == 12:
            d1 = date(anio, 12, 31)
        else:
            d1 = date(anio, mes + 1, 1)
            d1 = date(d1.year, d1.month, 1)
            from datetime import timedelta
            d1 = d1 - timedelta(days=1)
        return d0.isoformat(), d1.isoformat()
    if tipo == "trimestre":
        inicio_mes = (trimestre - 1) * 3 + 1
        d0 = date(anio, inicio_mes, 1)
        fin_mes = inicio_mes + 2
        from datetime import timedelta
        if fin_mes == 12:
            d1 = date(anio, 12, 31)
        else:
            d1 = date(anio, fin_mes + 1, 1) - timedelta(days=1)
        return d0.isoformat(), d1.isoformat()
    if tipo == "ytd":
        return date(anio, 1, 1).isoformat(), date(anio, 12, 31).isoformat()
    if tipo == "anio":
        return date(anio, 1, 1).isoformat(), date(anio, 12, 31).isoformat()
    return date(anio, 1, 1).isoformat(), date(anio, 12, 31).isoformat()


# ---------------------------------------------------------------------------
# Marca (logo de Power Fit)
# Rutas absolutas para que funcionen igual en local y en Streamlit Cloud.
# ---------------------------------------------------------------------------
from pathlib import Path as _Path

ASSETS = _Path(__file__).resolve().parent / "assets"
LOGO = str(ASSETS / "logo.png")          # logo circular, fondo transparente
ICONO = str(ASSETS / "logo_icono.png")   # version pequena para la pestana del navegador


def aplicar_marca(st):
    """Muestra el logo arriba del menu de la barra lateral, en todas las paginas."""
    st.logo(LOGO, size="large", icon_image=LOGO)
    # st.logo llega como maximo a 32 px; se agranda para que el logo sea legible
    st.markdown("""
    <style>
      [data-testid="stSidebarHeader"] { height: auto !important; padding-top: 1.2rem; padding-bottom: .4rem; }
      [data-testid="stSidebarHeader"] img { height: 6.5rem !important; width: auto !important; max-width: 100%; }
    </style>""", unsafe_allow_html=True)


def logo_base64():
    """Logo en base64, para incrustarlo dentro de bloques HTML (portada)."""
    import base64
    with open(LOGO, "rb") as f:
        return base64.b64encode(f.read()).decode()


def rango_datos():
    """(primer dia del primer mes con ventas, ultimo dia del ultimo mes con ventas)."""
    import db
    with db.get_conn() as conn:
        ini, fin = conn.execute("SELECT MIN(substr(fecha,1,7)), MAX(substr(fecha,1,7)) FROM ventas").fetchone()
    ini, fin = ini or "2026-07", fin or "2026-11"
    desde, _ = rango_periodo("mes", int(ini[:4]), mes=int(ini[5:7]))
    _, hasta = rango_periodo("mes", int(fin[:4]), mes=int(fin[5:7]))
    return desde, hasta


def ajustar_a_datos(desde, hasta):
    """Recorta el periodo a los meses con datos registrados, para no cargar costos
    (como la depreciacion) de meses sin operacion registrada."""
    ini, fin = rango_datos()
    if hasta < ini or desde > fin:
        return desde, hasta, False          # periodo sin datos: se deja igual y se avisa
    return max(desde, ini), min(hasta, fin), True


def mes_mas_reciente():
    """
    Devuelve (desde, hasta, etiqueta) del ultimo mes con ventas registradas.
    Lo usan las paginas que no requieren analisis de varianza (costeo, reportes,
    catalogo), para trabajar siempre sobre el periodo mas actual.
    """
    import db
    with db.get_conn() as conn:
        row = conn.execute("SELECT MAX(substr(fecha,1,7)) FROM ventas").fetchone()
    ym = row[0] if row and row[0] else "2026-11"
    anio, mes = int(ym[:4]), int(ym[5:7])
    desde, hasta = rango_periodo("mes", anio, mes=mes)
    etiqueta = f"{MESES_ES[mes].capitalize()} {anio}"
    return desde, hasta, etiqueta


def selector_periodo(st, key_prefix="per"):
    """
    Dibuja el selector de periodo en la barra lateral y devuelve (desde, hasta, etiqueta).
    Se usa en cada pagina de analisis para que el filtro este siempre disponible
    y el calculo responda al periodo elegido. Guarda la seleccion en session_state.
    """
    st.sidebar.subheader("Período de análisis")
    tipo = st.sidebar.selectbox(
        "Tipo de período",
        ["Mes", "Trimestre", "Acumulado del año (YTD)", "Año completo"],
        index=0, key=f"{key_prefix}_tipo")
    ini_datos, fin_datos = rango_datos()
    anios = list(range(int(ini_datos[:4]), int(fin_datos[:4]) + 1))
    anio = st.sidebar.selectbox("Año", anios, index=len(anios) - 1, key=f"{key_prefix}_anio")
    mes_reciente = int(fin_datos[5:7]) if anio == int(fin_datos[:4]) else 12

    if tipo == "Mes":
        mes_nombres = [MESES_ES[i].capitalize() for i in range(1, 13)]
        mes_sel = st.sidebar.selectbox("Mes", mes_nombres, index=mes_reciente - 1, key=f"{key_prefix}_mes")
        mes_num = mes_nombres.index(mes_sel) + 1
        desde, hasta = rango_periodo("mes", anio, mes=mes_num)
        etiqueta = f"{mes_sel} {anio}"
    elif tipo == "Trimestre":
        q = st.sidebar.selectbox("Trimestre", [1, 2, 3, 4], index=3, key=f"{key_prefix}_q")
        desde, hasta = rango_periodo("trimestre", anio, trimestre=q)
        etiqueta = f"Q{q} {anio}"
    elif tipo == "Acumulado del año (YTD)":
        desde, hasta = rango_periodo("ytd", anio)
        etiqueta = f"YTD {anio}"
    else:
        desde, hasta = rango_periodo("anio", anio)
        etiqueta = f"Año {anio}"

    # Los periodos se recortan a los meses con datos. Asi el YTD, el trimestre y el
    # ano no cargan costos (por ejemplo, depreciacion) de meses sin operacion registrada.
    desde, hasta, con_datos = ajustar_a_datos(desde, hasta)

    st.sidebar.caption(f"Rango: {desde} a {hasta}")
    if not con_datos:
        st.sidebar.warning("Este período no tiene ventas registradas.")
    st.session_state["periodo"] = (desde, hasta, etiqueta)
    return desde, hasta, etiqueta


def df_to_excel_bytes(dfs: dict):
    """
    Convierte un dict {nombre_hoja: DataFrame} a bytes de un archivo Excel.
    Para el boton de descarga de Streamlit.
    """
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for nombre, df in dfs.items():
            hoja = nombre[:31]  # limite Excel
            df.to_excel(writer, sheet_name=hoja, index=False)
            ws = writer.sheets[hoja]

            # Encabezado con el color de la marca
            for celda in ws[1]:
                celda.font = Font(name="Calibri", bold=True, color="FFFFFF")
                celda.fill = PatternFill("solid", fgColor="3B1450")
                celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            ws.row_dimensions[1].height = 24
            ws.freeze_panes = "A2"
            if ws.max_row > 1:
                ws.auto_filter.ref = ws.dimensions

            # Formato numerico y ancho de columnas segun el contenido
            for i, col in enumerate(df.columns, start=1):
                letra = get_column_letter(i)
                serie = df[col]
                if pd.api.types.is_float_dtype(serie):
                    fmt = '#,##0.00;(#,##0.00);"–"'
                elif pd.api.types.is_integer_dtype(serie):
                    fmt = '#,##0;(#,##0);"–"'
                else:
                    fmt = None
                if fmt:
                    for fila in range(2, ws.max_row + 1):
                        ws[f"{letra}{fila}"].number_format = fmt
                largo = max([len(str(col))] + [len(f"{v:,.2f}" if isinstance(v, float) else str(v))
                                               for v in serie.head(500)])
                ws.column_dimensions[letra].width = min(max(largo + 3, 10), 60)
    return buf.getvalue()
