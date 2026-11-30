"""
Estados financieros de costos en Excel con formato de presentacion oficial.

- Estado de costos del servicio prestado
- Estado de resultados (por funcion, con analisis vertical)
- Estado de resultados por centro de costo

Las cifras se escriben como numeros (no como texto) para que el archivo se
pueda analizar en Excel. Los negativos se muestran entre parentesis.
"""
import io
from datetime import date

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

import db
import motor_costos as m
import utils as u

EMPRESA = "Power Fit"
MONEDA = "(Expresado en colones costarricenses)"
NOTA = ("Nota: costeo por órdenes específicas sobre base real, con tasa predeterminada de "
        "costos indirectos. Inventarios al costo promedio ponderado (NIC 2); depreciación "
        "por línea recta (NIC 16); beneficios a empleados según NIC 19; ingresos reconocidos "
        "al prestar el servicio (NIIF 15).")

FMT = '#,##0;(#,##0);"–"'
FMT_PCT = '0.0%;(0.0%);"–"'
MORADO = "3B1450"

F_BASE = Font(name="Calibri", size=11)
F_NEG = Font(name="Calibri", size=11, bold=True)
F_EMPRESA = Font(name="Calibri", size=15, bold=True, color=MORADO)
F_TITULO = Font(name="Calibri", size=13, bold=True)
F_SUB = Font(name="Calibri", size=11, italic=True, color="404040")
F_NOTA = Font(name="Calibri", size=9, italic=True, color="595959")
DELGADA = Side(style="thin", color="000000")
DOBLE = Side(style="double", color="000000")
RELLENO_ENC = PatternFill("solid", fgColor="EDE7F3")


# ---------------------------------------------------------------------------
# Utilidades de formato
# ---------------------------------------------------------------------------
def periodo_texto(desde, hasta):
    """'Del 1 de noviembre al 30 de noviembre de 2026'. Si el rango pasa del ultimo
    mes con datos (por ejemplo YTD), el cierre se ajusta a ese mes."""
    desde, hasta, _ = u.ajustar_a_datos(desde, hasta)
    d0 = date.fromisoformat(desde)
    d1 = date.fromisoformat(hasta)
    m0, m1 = u.MESES_ES[d0.month], u.MESES_ES[d1.month]
    if d0.year == d1.year:
        return f"Del {d0.day} de {m0} al {d1.day} de {m1} de {d1.year}"
    return f"Del {d0.day} de {m0} de {d0.year} al {d1.day} de {m1} de {d1.year}"


def _nueva_hoja(wb, nombre, anchos, horizontal=False):
    ws = wb.create_sheet(nombre)
    ws.sheet_view.showGridLines = False
    for col, ancho in anchos.items():
        ws.column_dimensions[col].width = ancho
    ws.page_setup.orientation = "landscape" if horizontal else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.page_margins.left = ws.page_margins.right = 0.5
    return ws


def _encabezado(ws, titulo, periodo, ultima_col):
    """Logo + empresa + nombre del estado + periodo + moneda. Devuelve la fila siguiente."""
    try:
        logo = XLImage(u.LOGO)
        logo.width = logo.height = 72
        ws.add_image(logo, "A1")
    except Exception:
        pass  # si no hay logo, el estado se genera igual
    lineas = [(EMPRESA, F_EMPRESA), (titulo, F_TITULO), (periodo, F_SUB), (MONEDA, F_SUB)]
    for i, (texto, fuente) in enumerate(lineas, start=1):
        ws.merge_cells(f"A{i}:{ultima_col}{i}")
        c = ws[f"A{i}"]
        c.value, c.font = texto, fuente
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[i].height = 20
    for col in range(1, ws[f"{ultima_col}1"].column + 1):
        ws.cell(row=5, column=col).border = Border(bottom=DELGADA)
    return 7


def _linea(ws, fila, texto, valores=None, nivel=0, negrita=False,
           raya_arriba=False, doble_abajo=False, cursiva=False, pct=None):
    """Escribe una linea del estado. valores: {columna: monto}. pct: {columna: porcentaje}."""
    c = ws.cell(row=fila, column=1, value=texto)
    c.font = Font(name="Calibri", size=11, bold=negrita, italic=cursiva)
    c.alignment = Alignment(indent=nivel * 2, vertical="center")
    for col, valor in (valores or {}).items():
        celda = ws[f"{col}{fila}"]
        celda.value = round(valor, 2) if valor is not None else None
        celda.number_format = FMT
        celda.font = F_NEG if negrita else F_BASE
        celda.border = Border(top=DELGADA if raya_arriba else None,
                              bottom=DOBLE if doble_abajo else None)
    for col, valor in (pct or {}).items():
        celda = ws[f"{col}{fila}"]
        celda.value = valor
        celda.number_format = FMT_PCT
        celda.font = Font(name="Calibri", size=10, italic=True, color="404040", bold=negrita)
    return fila + 1


def _pie(ws, fila, ultima_col, col_firma2):
    """Nota metodologica, fecha de generacion y lineas de firma."""
    fila += 1
    ws.merge_cells(f"A{fila}:{ultima_col}{fila}")
    n = ws[f"A{fila}"]
    n.value, n.font = NOTA, F_NOTA
    n.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[fila].height = 42
    fila += 1
    g = ws.cell(row=fila, column=1,
                value=f"Generado por el Sistema de Costos Power Fit el {date.today():%d/%m/%Y}.")
    g.font = F_NOTA
    fila += 4
    for col, rotulo in (("A", "Elaborado por: Contabilidad de costos"),
                        (col_firma2, "Aprobado por: Dirección general")):
        ws[f"{col}{fila}"] = "_" * 32
        ws[f"{col}{fila + 1}"] = rotulo
        ws[f"{col}{fila + 1}"].font = Font(name="Calibri", size=10)
    return fila + 2


def _ajustar(valores, objetivo):
    """Redondea una lista de montos a colones enteros de modo que sumen exactamente
    'objetivo' (metodo del residuo mayor: el colon sobrante va a la fraccion mas alta)."""
    import math
    if not valores:
        return []
    base = [math.floor(v) for v in valores]
    faltan = int(round(objetivo)) - sum(base)
    orden = sorted(range(len(valores)), key=lambda i: valores[i] - base[i], reverse=True)
    for k in range(max(0, min(faltan, len(valores)))):
        base[orden[k]] += 1
    if faltan > len(valores) or faltan < 0:           # caso extremo: ajustar la mayor partida
        base[orden[0]] += int(round(objetivo)) - sum(base)
    return base


def _redondear(ef, er):
    """
    Lleva todas las cifras a colones enteros de forma consistente:
    cada detalle suma su total y los tres estados muestran el mismo costo del
    servicio y la misma utilidad.
    """
    r = {}
    # --- Estado de costos ---
    r["materiales"] = round(ef["materiales"])
    r["merma"] = round(ef["merma"])
    inv = ef["inventario"]
    if inv:
        ini, comp = round(inv["inicial"]), round(inv["compras"])
        r["inventario"] = {"inicial": ini, "compras": comp, "final": ini + comp - r["materiales"]}
    else:
        r["inventario"] = None
    r["mano_obra"] = round(ef["mano_obra"])
    r["mod_detalle"] = [(c, n, v) for (c, n, _), v in
                        zip(ef["mod_detalle"], _ajustar([x[2] for x in ef["mod_detalle"]], r["mano_obra"]))]
    r["cif"] = round(ef["cif"])
    r["cif_detalle"] = [(c, n, v) for (c, n, _), v in
                        zip(ef["cif_detalle"], _ajustar([x[2] for x in ef["cif_detalle"]], r["cif"]))]
    r["costo_servicio"] = r["materiales"] + r["mano_obra"] + r["cif"]

    # --- Estado de resultados ---
    r["ingresos"] = round(ef["ingresos"])
    r["ingresos_detalle"] = [(c, n, v) for (c, n, _), v in
                             zip(ef["ingresos_detalle"],
                                 _ajustar([x[2] for x in ef["ingresos_detalle"]], r["ingresos"]))]
    r["gastos_admin"] = [(c, n, round(v)) for c, n, v in ef["gastos_admin"]]
    r["gastos_ventas"] = [(c, n, round(v)) for c, n, v in ef["gastos_ventas"]]
    r["gastos_operacion"] = sum(x[2] for x in r["gastos_admin"] + r["gastos_ventas"])
    r["utilidad_bruta"] = r["ingresos"] - r["costo_servicio"]
    r["utilidad_operacion"] = r["utilidad_bruta"] - r["gastos_operacion"]

    # --- Estado por centro (mismos totales que los otros dos estados) ---
    ce = er["centros"]
    prod, apoyo = ["01-G", "01-P", "02"], ["03", "04"]

    def fila(clave, objetivo_prod, apoyo_vals):
        vals = dict(zip(prod, _ajustar([ce[c][clave] for c in prod], objetivo_prod)))
        vals.update(apoyo_vals)
        return vals

    mo_ap = {c: round(ce[c]["personal"]) for c in apoyo}
    dep_ap = {c: round(ce[c]["depreciacion"]) for c in apoyo}
    gas_ap = {"03": sum(x[2] for x in r["gastos_admin"]) - mo_ap["03"] - dep_ap["03"],
              "04": sum(x[2] for x in r["gastos_ventas"]) - mo_ap["04"] - dep_ap["04"]}
    dep_prod_obj = sum(v for (c, _n, v) in r["cif_detalle"] if c in ("5.1.06", "5.2.10"))
    cen = {
        "ingresos": fila("ingresos", r["ingresos"], {c: 0 for c in apoyo}),
        "consumo": fila("consumo", r["materiales"], {c: 0 for c in apoyo}),
        "personal": fila("personal", r["mano_obra"], mo_ap),
        "depreciacion": fila("depreciacion", dep_prod_obj, dep_ap),
        "gastos_fijos": fila("gastos_fijos", r["cif"] - dep_prod_obj, gas_ap),
    }
    cedido = {c: round(ce[c]["reparto"]) for c in apoyo}
    cen["reparto"] = fila("reparto", -sum(cedido.values()), cedido)
    todos = prod + apoyo
    cen["margen_contrib"] = {c: cen["ingresos"][c] - cen["consumo"][c] for c in todos}
    cen["resultado_antes"] = {c: cen["margen_contrib"][c] - cen["personal"][c]
                              - cen["depreciacion"][c] - cen["gastos_fijos"][c] for c in todos}
    cen["resultado_despues"] = {c: cen["resultado_antes"][c] + cen["reparto"][c] for c in todos}
    r["centros"] = cen
    return r


def _lineas_detalle(ws, fila, partidas, col, nivel, negativo=False):
    """Partidas (codigo, nombre, monto) en la columna de detalle; raya bajo la ultima."""
    partidas = [p for p in partidas if abs(p[2]) > 0.005]
    for i, (_cod, nombre, monto) in enumerate(partidas):
        ultima = i == len(partidas) - 1
        fila = _linea(ws, fila, nombre, {col: -monto if negativo else monto}, nivel=nivel)
        if ultima:
            ws[f"{col}{fila - 1}"].border = Border(bottom=DELGADA)
    return fila


# ---------------------------------------------------------------------------
# Hojas
# ---------------------------------------------------------------------------
def _hoja_estado_costos(wb, ef, periodo):
    ws = _nueva_hoja(wb, "Estado de costos", {"A": 58, "B": 17, "C": 17})
    f = _encabezado(ws, "Estado de Costos del Servicio Prestado", periodo, "C")

    # Materiales directos
    f = _linea(ws, f, "MATERIALES DIRECTOS", negrita=True)
    inv = ef["inventario"]
    if inv:
        f = _linea(ws, f, "Inventario inicial de insumos", {"B": inv["inicial"]}, nivel=1)
        f = _linea(ws, f, "(+) Compras de insumos", {"B": inv["compras"]}, nivel=1)
        ws[f"B{f - 1}"].border = Border(bottom=DELGADA)
        f = _linea(ws, f, "Insumos disponibles para el período",
                   {"B": inv["inicial"] + inv["compras"]}, nivel=1)
        f = _linea(ws, f, "(−) Inventario final de insumos", {"B": -inv["final"]}, nivel=1)
        ws[f"B{f - 1}"].border = Border(bottom=DELGADA)
    else:
        f = _linea(ws, f, "Insumos consumidos en el período",
                   {"B": ef["materiales"] - ef["merma"]}, nivel=1)
        f = _linea(ws, f, "Merma de insumos", {"B": ef["merma"]}, nivel=1)
        ws[f"B{f - 1}"].border = Border(bottom=DELGADA)
    f = _linea(ws, f, "Materiales directos utilizados", {"C": ef["materiales"]}, nivel=1, negrita=True)
    if inv and ef["merma"] > 0:
        f = _linea(ws, f, f"(Incluye merma de insumos por ₡{ef['merma']:,.0f})", nivel=2, cursiva=True)
    f += 1

    # Mano de obra directa
    f = _linea(ws, f, "MANO DE OBRA DIRECTA", negrita=True)
    f = _lineas_detalle(ws, f, ef["mod_detalle"], "B", nivel=1)
    f = _linea(ws, f, "Total mano de obra directa", {"C": ef["mano_obra"]}, nivel=1, negrita=True)
    f += 1

    # Costos indirectos
    f = _linea(ws, f, "COSTOS INDIRECTOS DEL SERVICIO (CIF)", negrita=True)
    f = _lineas_detalle(ws, f, ef["cif_detalle"], "B", nivel=1)
    f = _linea(ws, f, "Total costos indirectos", {"C": ef["cif"]}, nivel=1, negrita=True)
    ws[f"C{f - 1}"].border = Border(bottom=DELGADA)
    f += 1

    f = _linea(ws, f, "COSTO DEL SERVICIO PRESTADO", {"C": ef["costo_servicio"]},
               negrita=True, doble_abajo=True)
    _pie(ws, f + 1, "C", "C")
    return ws


def _hoja_estado_resultados(wb, ef, periodo):
    ws = _nueva_hoja(wb, "Estado de resultados", {"A": 52, "B": 16, "C": 16, "D": 11})
    f = _encabezado(ws, "Estado de Resultados", periodo, "D")
    ws[f"D{f - 1}"] = "% s/ingresos"
    ws[f"D{f - 1}"].font = Font(name="Calibri", size=9, italic=True, color="404040")
    ws[f"D{f - 1}"].alignment = Alignment(horizontal="right")
    ing = ef["ingresos"] or 1

    def pct(v):
        return {"D": v / ing}

    f = _linea(ws, f, "INGRESOS DE OPERACIÓN", negrita=True)
    f = _lineas_detalle(ws, f, ef["ingresos_detalle"], "B", nivel=1)
    f = _linea(ws, f, "Total ingresos de operación", {"C": ef["ingresos"]}, nivel=1,
               negrita=True, pct=pct(ef["ingresos"]))
    f = _linea(ws, f, "(−) Costo del servicio prestado (ver Estado de Costos)",
               {"C": -ef["costo_servicio"]}, nivel=1, pct=pct(-ef["costo_servicio"]))
    ws[f"C{f - 1}"].border = Border(bottom=DELGADA)
    f = _linea(ws, f, "UTILIDAD BRUTA", {"C": ef["utilidad_bruta"]}, negrita=True,
               pct=pct(ef["utilidad_bruta"]))
    f += 1

    f = _linea(ws, f, "GASTOS DE OPERACIÓN", negrita=True)
    if ef["gastos_admin"]:
        f = _linea(ws, f, "Gastos administrativos", nivel=1, cursiva=True)
        f = _lineas_detalle(ws, f, ef["gastos_admin"], "B", nivel=2, negativo=True)
    if ef["gastos_ventas"]:
        f = _linea(ws, f, "Gastos de ventas", nivel=1, cursiva=True)
        f = _lineas_detalle(ws, f, ef["gastos_ventas"], "B", nivel=2, negativo=True)
    f = _linea(ws, f, "Total gastos de operación", {"C": -ef["gastos_operacion"]}, nivel=1,
               negrita=True, pct=pct(-ef["gastos_operacion"]))
    ws[f"C{f - 1}"].border = Border(bottom=DELGADA)
    f += 1

    f = _linea(ws, f, "UTILIDAD DE OPERACIÓN ANTES DE IMPUESTOS", {"C": ef["utilidad_operacion"]},
               negrita=True, doble_abajo=True, pct=pct(ef["utilidad_operacion"]))
    _pie(ws, f + 1, "D", "C")
    return ws


def _hoja_por_centro(wb, er, periodo):
    centros = [("01-G", "Entrenamiento general"), ("01-P", "Entrenamiento personal"),
               ("02", "Barra de batidos"), ("03", "Administración"), ("04", "Marketing y ventas")]
    cols = ["B", "C", "D", "E", "F", "G"]
    ws = _nueva_hoja(wb, "Resultados por centro",
                     {"A": 40, **{c: 16 for c in cols}}, horizontal=True)
    f = _encabezado(ws, "Estado de Resultados por Centro de Costo", periodo, "G")

    # Encabezado de columnas
    ws.cell(row=f, column=1, value="Concepto")
    for col, (cod, nombre) in zip(cols, centros + [("", "Total")]):
        ws[f"{col}{f}"] = f"{cod}\n{nombre}".strip()
    for col in ["A"] + cols:
        c = ws[f"{col}{f}"]
        c.font = Font(name="Calibri", size=10, bold=True)
        c.fill = RELLENO_ENC
        c.alignment = Alignment(horizontal="center" if col != "A" else "left",
                                vertical="center", wrap_text=True)
        c.border = Border(top=DELGADA, bottom=DELGADA)
    ws.row_dimensions[f].height = 32
    f += 1

    def valores(clave, signo=1):
        vals = {col: signo * er["centros"][clave][cod] for col, (cod, _n) in zip(cols, centros)}
        vals["G"] = sum(vals.values())
        return vals

    f = _linea(ws, f, "Ingresos netos", valores("ingresos"))
    f = _linea(ws, f, "(−) Consumo de insumos de barra", valores("consumo", -1))
    f = _linea(ws, f, "Margen de contribución", valores("margen_contrib"), negrita=True, raya_arriba=True)
    f = _linea(ws, f, "(−) Mano de obra", valores("personal", -1))
    f = _linea(ws, f, "(−) Depreciación", valores("depreciacion", -1))
    f = _linea(ws, f, "(−) Gastos de operación", valores("gastos_fijos", -1))
    f = _linea(ws, f, "Resultado antes del reparto", valores("resultado_antes"), negrita=True, raya_arriba=True)
    f = _linea(ws, f, "Reparto de centros de apoyo recibido / (cedido)", valores("reparto"))
    f = _linea(ws, f, "RESULTADO DEL PERÍODO", valores("resultado_despues"),
               negrita=True, raya_arriba=True, doble_abajo=True)
    f += 1
    ws.merge_cells(f"A{f}:G{f}")
    n = ws[f"A{f}"]
    n.value = ("El costo de los centros de apoyo (Administración y Marketing) se reparte cada mes "
               "a los centros productivos en proporción a sus ingresos netos del mes "
               "(base racional y sistemática, NIC 2).")
    n.font, n.alignment = F_NOTA, Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[f].height = 30
    _pie(ws, f + 1, "G", "E")
    return ws


# ---------------------------------------------------------------------------
# Libros para descargar
# ---------------------------------------------------------------------------
def _libro(desde, hasta, hojas):
    desde, hasta, _ = u.ajustar_a_datos(desde, hasta)
    # Cifras en colones enteros, consistentes entre los tres estados
    r = _redondear(m.estados_financieros(desde, hasta), m.estado_resultados(desde, hasta))
    periodo = periodo_texto(desde, hasta)
    wb = Workbook()
    wb.remove(wb.active)
    wb.properties.creator = "Sistema de Costos Power Fit"
    for hoja in hojas:
        if hoja == "costos":
            _hoja_estado_costos(wb, r, periodo)
        elif hoja == "resultados":
            _hoja_estado_resultados(wb, r, periodo)
        elif hoja == "centros":
            _hoja_por_centro(wb, r, periodo)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def libro_estado_costos(desde, hasta):
    """Estado de costos + estado de resultados que lo complementa."""
    return _libro(desde, hasta, ["costos", "resultados"])


def libro_estado_resultados(desde, hasta):
    """Estado de resultados + estado de resultados por centro de costo."""
    return _libro(desde, hasta, ["resultados", "centros"])


def libro_estados_completo(desde, hasta):
    """Los tres estados en un solo archivo."""
    return _libro(desde, hasta, ["costos", "resultados", "centros"])
