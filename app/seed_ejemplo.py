"""
Genera meses PROYECTADOS (julio a octubre 2026) marcados como supuesto academico,
a partir de la estructura de costos real de noviembre 2026.
Noviembre 2026 son los datos reales (cargados por seed_noviembre.py).

Criterio de negocio: en un gimnasio establecido, las membresias y los servicios
se mantienen relativamente constantes (hay rotacion natural de clientes, pero el
total se mantiene en un rango estrecho).

Variabilidad aplicada:
- Socios: 117 a 121 (rotacion natural alrededor del dato real de 122)
- Batidos, tes, sesiones: variacion mensual
- Descuentos de estudiante y pareja segun los socios activos (ver distribucion.py)
- Electricidad, agua y suministros de limpieza: varian con el consumo (MONTOS_MES)
- Publicidad: campana en agosto y refuerzo en octubre
- Alquiler, internet y salarios: constantes (contratos)
- Inventario: compras segun lo que piden las recetas (ver _plan_inventario)
"""
import random

import distribucion
from db import get_conn, init_db

random.seed(2026)  # reproducible: siempre genera los mismos numeros

# Meses proyectados del segundo semestre (julio a octubre). Noviembre es real.
MESES_PROYECTADOS = [7, 8, 9, 10]

# Socios por mes dentro de un rango realista y estable (rotacion natural)
SOCIOS = {m: distribucion.CONTEO_SOCIOS[m] for m in MESES_PROYECTADOS}
# Total de batidos por mes (se reparten entre los 5 sabores). Variabilidad realista.
BATIDOS = {7: 98, 8: 118, 9: 104, 10: 112}
TES = {7: 30, 8: 40, 9: 33, 10: 36}
SESIONES = {7: 9, 8: 7, 9: 10, 10: 8}

# Mix de reparto de batidos entre sabores (proporciones, se escalan al total del mes)
BATIDOS_MIX = [("BAT25", 2500, 0.36), ("BAT02", 2000, 0.18),
               ("BAT03", 2500, 0.17), ("BAT04", 2800, 0.14), ("BAT05", 2000, 0.15)]

# Inventario base dimensionado para ~145 productos (igual que noviembre).
# El generador varia compras y consumo +/-12% por mes para dar realismo.
INVENTARIO_BASE = [
    ("INS-001", 800, 24000, 1200, 36000, 350, 0),
    ("INS-002", 10000, 12000, 16000, 19200, 4000, 0),
    ("INS-003", 40, 8000, 50, 10000, 14, 1),
    ("INS-004", 2000, 10000, 2500, 12500, 600, 0),
    ("INS-005", 1000, 2500, 1500, 3750, 400, 0),
    ("INS-006", 400, 2400, 300, 1800, 250, 0),
    ("INS-007", 300, 1800, 400, 2400, 245, 0),
    ("INS-008", 5, 4000, 4, 3200, 3.5, 0),
    ("INS-009", 80, 8000, 120, 12000, 55, 0),
    ("INS-010", 80, 5600, 120, 8400, 55, 0),
    ("INS-011", 30, 4500, 30, 4500, 25, 0),
    ("INS-012", 30, 1500, 30, 1500, 25, 0),
]

GASTOS_BASE = [
    ("EST-01", "Alquiler mensual", "6.1.05", "03", "Fijo", 400000),
    ("EST-02", "Electricidad", "6.1.06", "03", "Fijo", 85000),
    ("EST-03", "Agua", "6.1.07", "03", "Fijo", 25000),
    ("EST-04", "Internet", "6.1.08", "03", "Fijo", 25000),
    ("EST-05", "Limpieza y mantenimiento", "6.1.09", "03", "Fijo", 60000),
    ("EST-06", "Publicidad", "6.2.01", "04", "Fijo", 40000),
]

# Monto de cada mes cuando no es constante (noviembre es la base de 85.000, 25.000...).
# - Alquiler e internet: fijos por contrato.
# - Electricidad y agua: varian con el consumo y los dias del ciclo de facturacion.
# - Limpieza: el servicio es fijo, los suministros varian.
# - Publicidad: base de 40.000; campana de medio año en agosto y refuerzo en octubre.
MONTOS_MES = {
    "EST-02": {7: 81640, 8: 87920, 9: 84310, 10: 89750},
    "EST-03": {7: 23480, 8: 26150, 9: 24870, 10: 25940},
    "EST-05": {7: 57800, 8: 61900, 9: 59400, 10: 62300},
    "EST-06": {7: 40000, 8: 55000, 9: 40000, 10: 45000},
}

# Personal base (misma estructura que noviembre). Las horas del entrenador
# entre general y personal se ajustan por mes segun las sesiones (ver seed_ejemplo).
# Barra: Carlos y Blanca, 70% barra (112h) / 30% limpieza (48h, centro 03).
PERSONAL_BASE = [
    ("Carlos Cerdas", "Barra de batidos y limpieza", 350000, 105000, 0, 0, 0, 112, 48, 0),
    ("Blanca Aragón", "Barra de batidos y limpieza", 350000, 105000, 0, 0, 0, 112, 48, 0),
]


def _plan_inventario():
    """
    Inventario de julio a octubre, continuo entre meses.
    - Consumo del mes: lo que indican las recetas para lo vendido, mas la merma.
    - Final: el saldo final base; en octubre, el saldo inicial real de noviembre.
    - Inicial: el final del mes anterior (julio parte del saldo base).
    - Compras: lo necesario para que inicial + compras - consumo = final.
    Devuelve {insumo: {mes: (cant_ini, val_ini, cant_comp, val_comp, cant_final, merma)}}.
    """
    from seed_noviembre import INVENTARIO as INV_NOV, RECETAS
    inicial_nov = {row[0]: row[1] for row in INV_NOV}

    # Consumo teorico de cada mes = receta x unidades vendidas (mismo reparto que las ventas)
    teorico = {}
    for mes_num in MESES_PROYECTADOS:
        unidades, repartidos = {"TE20": TES[mes_num]}, 0
        for idx, (cod, _precio, prop) in enumerate(BATIDOS_MIX):
            cant = round(BATIDOS[mes_num] * prop) if idx < len(BATIDOS_MIX) - 1 else BATIDOS[mes_num] - repartidos
            repartidos += cant
            unidades[cod] = cant
        teorico[mes_num] = {}
        for prod, insumo, cant_porcion in RECETAS:
            teorico[mes_num][insumo] = teorico[mes_num].get(insumo, 0) + cant_porcion * unidades.get(prod, 0)

    plan = {}
    for cod, ci, vi, cc, vc, cf, merma in INVENTARIO_BASE:
        precio = (vi + vc) / (ci + cc)
        saldo = ci
        plan[cod] = {}
        for mes_num in MESES_PROYECTADOS:
            consumo = round(teorico[mes_num].get(cod, 0) + merma, 3)   # recetas + merma
            final = inicial_nov[cod] if mes_num == MESES_PROYECTADOS[-1] else cf
            compras = consumo + final - saldo
            if compras < 0:                       # no deberia ocurrir; se ajusta el final
                compras, final = 0, saldo - consumo
            plan[cod][mes_num] = (saldo, saldo * precio, compras, compras * precio, final, merma)
            saldo = final
    return plan


def _varia(valor, pct=0.10):
    """Varia un valor +/- pct de forma aleatoria pero controlada."""
    factor = 1 + random.uniform(-pct, pct)
    return round(valor * factor)


def limpiar_meses_antiguos():
    """Elimina cualquier mes de ejemplo distinto a julio-noviembre 2026."""
    descartar = [f"2026-{m:02d}-01" for m in range(1, 7)]  # enero a junio
    with get_conn() as conn:
        for mes in descartar:
            # borrar ventas de ese mes
            prefijo = mes[:7]  # 2026-01
            conn.execute("DELETE FROM ventas WHERE substr(fecha,1,7)=?", (prefijo,))
            conn.execute("DELETE FROM gastos WHERE substr(fecha,1,7)=?", (prefijo,))
            conn.execute("DELETE FROM personal WHERE mes=?", (mes,))
            conn.execute("DELETE FROM inventario WHERE mes=?", (mes,))
            conn.execute("DELETE FROM reparto WHERE mes=?", (mes,))
            conn.execute("DELETE FROM actividad WHERE mes=?", (mes,))


def seed_ejemplo():
    global PLAN_INVENTARIO
    PLAN_INVENTARIO = _plan_inventario()
    init_db()
    limpiar_meses_antiguos()
    with get_conn() as conn:
        for mes_num in MESES_PROYECTADOS:
            mes = f"2026-{mes_num:02d}-01"

            # evitar duplicar
            ya = conn.execute("SELECT COUNT(*) FROM actividad WHERE mes=?", (mes,)).fetchone()[0]
            if ya:
                conn.execute("DELETE FROM ventas WHERE substr(fecha,1,7)=?", (mes[:7],))
                conn.execute("DELETE FROM gastos WHERE substr(fecha,1,7)=?", (mes[:7],))
                conn.execute("DELETE FROM personal WHERE mes=?", (mes,))
                conn.execute("DELETE FROM inventario WHERE mes=?", (mes,))
                conn.execute("DELETE FROM reparto WHERE mes=?", (mes,))
                conn.execute("DELETE FROM actividad WHERE mes=?", (mes,))

            socios = SOCIOS[mes_num]
            nbat = BATIDOS[mes_num]
            ntes = TES[mes_num]
            nses = SESIONES[mes_num]

            # Ventas: las cantidades del mes, con fechas, clientes y comprobantes realistas
            barra, repartidos = {}, 0
            for idx, (cod, precio, prop) in enumerate(BATIDOS_MIX):
                cant = round(nbat * prop) if idx < len(BATIDOS_MIX) - 1 else (nbat - repartidos)
                repartidos += cant
                barra[cod] = (max(0, cant), precio)
            barra["TE20"] = (ntes, 2000)
            ventas = distribucion.ventas_del_mes(mes_num, barra, sesiones=nses, con_descuentos=True)
            conn.executemany(
                "INSERT INTO ventas (fecha,comprobante,cliente,producto,cantidad,precio_unit,descuento) "
                "VALUES (?,?,?,?,?,?,?)", ventas)

            # Gastos (fijos constantes)
            conn.executemany(
                "INSERT INTO gastos (fecha,comprobante,proveedor,concepto,cuenta,centro,comportamiento,monto,notas) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                [(distribucion.fecha_gasto(mes_num, g[0]), g[0], "Proyeccion", g[1], g[2], g[3], g[4],
                  MONTOS_MES.get(g[0], {}).get(mes_num, g[5]),
                  "PROYECCION - estructura real de nov 2026") for g in GASTOS_BASE])

            # Personal: barra (2 personas) + equipo de entrenamiento.
            # Horas del entrenador: ~1.25 h por sesion personal, resto a general (total 160h).
            horas_pers = min(20, max(5, round(nses * 1.25)))
            horas_gral = 160 - horas_pers
            entrenamiento = ("Equipo de entrenamiento (Shirley / Alexandra)",
                             "Entrenamiento general y personal",
                             450000, 135000, 0, horas_gral, horas_pers, 0, 0, 0)
            personal_mes = [entrenamiento] + list(PERSONAL_BASE)
            conn.executemany(
                "INSERT INTO personal (mes,persona,puesto,remuneracion,cargas,otros,horas_01g,horas_01p,horas_02,horas_03,horas_04) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                [(mes, *p) for p in personal_mes])

            # Inventario (NIC 2 - costo promedio ponderado).
            # Supuesto declarado: los PRECIOS unitarios de compra se mantienen
            # constantes (iguales a noviembre). Lo que varia mes a mes es el VOLUMEN
            # (cantidad comprada y consumida), ligado a las ventas del periodo.
            # Asi el costo unitario promedio es estable y solo cambia el costo TOTAL
            # por el nivel de actividad. Es un supuesto conservador y defendible.
            # Inventario encadenado: el inicial de cada mes es el final del anterior,
            # y octubre cierra con el saldo con que abre noviembre (dato real).
            # Todo se valora al precio de compra constante (costo promedio = precio).
            inv_mes = [(mes, cod, *PLAN_INVENTARIO[cod][mes_num]) for cod in PLAN_INVENTARIO]
            conn.executemany(
                "INSERT INTO inventario (mes,insumo,cant_inicial,valor_inicial,cant_comprada,valor_compras,cant_final,merma) "
                "VALUES (?,?,?,?,?,?,?,?)", inv_mes)

            # Reparto
            conn.executemany(
                "INSERT INTO reparto (mes,centro_origen,criterio,pct_01g,pct_01p,pct_02) VALUES (?,?,?,?,?,?)",
                [(mes, "03", "Prorrateo admin por ingresos (proyeccion)", 0.9842, 0.0077, 0.0081),
                 (mes, "04", "Prorrateo marketing por ingresos (proyeccion)", 0.9842, 0.0077, 0.0081)])

            # Actividad
            conn.execute(
                "INSERT INTO actividad (mes,clientes_activos,visitas,clases,sesiones,horas_personales,notas) "
                "VALUES (?,?,?,?,?,?,?)",
                (mes, socios, distribucion.visitas_del_mes(mes_num), distribucion.clases_del_mes(mes_num), nses, nses,
                 "PROYECCION - supuesto academico basado en nov 2026; visitas y clases estimadas"))

    import motor_costos
    motor_costos.registrar_reparto_real()
    print("Meses proyectados (jul-oct 2026) generados con variabilidad realista.")


if __name__ == "__main__":
    seed_ejemplo()
