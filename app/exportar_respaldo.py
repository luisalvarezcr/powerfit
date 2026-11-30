"""
Genera el documento de respaldo maestro (Excel) que acompana a la aplicacion.
Contiene todos los datos de la base y los estados de costos/resultados por mes.
Sirve como evidencia documental coherente con la app para el proyecto.
"""
import pandas as pd
from pathlib import Path

import db
import motor_costos as m
import utils as u

SALIDA = db.BASE_DIR / "Respaldo_Sistema_Costos_PowerFit.xlsx"

MESES = {7: "Julio", 8: "Agosto", 9: "Setiembre", 10: "Octubre", 11: "Noviembre"}


def generar():
    hojas = {}

    with db.get_conn() as conn:
        hojas["Centros"] = pd.read_sql_query("SELECT * FROM centros", conn)
        hojas["Cuentas"] = pd.read_sql_query("SELECT * FROM cuentas", conn)
        hojas["Productos"] = pd.read_sql_query("SELECT * FROM productos", conn)
        hojas["Insumos"] = pd.read_sql_query("SELECT * FROM insumos", conn)
        hojas["Recetas"] = pd.read_sql_query(
            "SELECT r.producto, r.insumo, i.nombre AS insumo_nombre, r.cant_porcion, i.unidad "
            "FROM recetas r JOIN insumos i ON i.codigo=r.insumo ORDER BY r.producto", conn)
        hojas["Ventas"] = pd.read_sql_query(
            "SELECT fecha, comprobante, cliente, producto, cantidad, precio_unit, descuento FROM ventas", conn)
        hojas["Gastos"] = pd.read_sql_query(
            "SELECT fecha, concepto, cuenta, centro, comportamiento, monto, notas FROM gastos", conn)
        hojas["Personal"] = pd.read_sql_query("SELECT * FROM personal", conn)
        hojas["Activos"] = pd.read_sql_query("SELECT * FROM activos", conn)
        hojas["Inventario"] = pd.read_sql_query("SELECT * FROM inventario", conn)
        hojas["Reparto"] = pd.read_sql_query("SELECT * FROM reparto", conn)
        hojas["Actividad"] = pd.read_sql_query("SELECT * FROM actividad", conn)

    # Estado de costos por mes
    filas_costos = []
    filas_result = []
    for mnum, mnom in MESES.items():
        d, h = u.rango_periodo("mes", 2026, mes=mnum)
        ec = m.estado_de_costos(d, h)
        er = m.estado_resultados(d, h)
        ing = er["total"]["ingresos"]
        filas_costos.append({
            "Mes": mnom,
            "Materiales directos": round(ec["materiales"]),
            "Mano de obra directa": round(ec["mano_obra"]),
            "CIF": round(ec["cif"]),
            "Costo del servicio": round(ec["costo_servicio"]),
        })
        filas_result.append({
            "Mes": mnom,
            "Ingresos": round(ing),
            "Costo del servicio": round(ec["costo_servicio"]),
            "Utilidad bruta": round(ing - ec["costo_servicio"]),
            "Gastos de operacion": round(er["total"]["gastos_fijos"]),
            "Utilidad de operacion": round(er["total"]["resultado_despues"]),
        })
    hojas["Estado de costos"] = pd.DataFrame(filas_costos)
    hojas["Estado de resultados"] = pd.DataFrame(filas_result)

    with pd.ExcelWriter(SALIDA, engine="openpyxl") as writer:
        # portada con nota
        nota = pd.DataFrame({
            "Sistema de Costos - Power Fit": [
                "Documento de respaldo generado desde la aplicacion.",
                "Noviembre 2026: datos reales entregados por el gimnasio.",
                "Julio a octubre 2026: proyeccion (supuesto academico) basada en la",
                "   estructura de costos real de noviembre 2026.",
                "Metodo: costeo por ordenes especificas, base real, CIF predeterminado.",
                "Fundamentos: NIC 2 (inventarios), NIC 16 (depreciacion),",
                "   NIC 19 (beneficios a empleados), NIIF 15 (ingresos).",
            ]})
        nota.to_excel(writer, sheet_name="Portada", index=False)
        for nombre, df in hojas.items():
            df.to_excel(writer, sheet_name=nombre[:31], index=False)

    print(f"Respaldo generado: {SALIDA}")


if __name__ == "__main__":
    generar()
