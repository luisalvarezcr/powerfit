"""
Carga los datos reales de noviembre 2026 (ya corregidos) en la base de datos.
Estos datos provienen del archivo Sistema_de_costos_gimnasio_CON_RECETAS.xlsx
ya verificado y con las correcciones de cuentas y reparto aplicadas.
"""
from db import get_conn, init_db

MES = "2026-11-01"

CENTROS = [
    ("01-G", "Entrenamiento general", "productivo", "Membresías, pases y clases generales"),
    ("01-P", "Entrenamiento personal", "productivo", "Sesiones personales"),
    ("02",   "Barra de batidos", "productivo", "Batidos, tes y productos de barra"),
    ("03",   "Administración", "apoyo", "Costos de gestión y apoyo general"),
    ("04",   "Marketing y ventas", "apoyo", "Publicidad, promociones y captacion"),
]

CUENTAS = [
    ("4.1.01", "Membresías mensuales", "4.1", "Acreedora"),
    ("4.1.04", "Entrenamientos personalizados", "4.1", "Acreedora"),
    ("4.2.01", "Venta de batidos", "4.2", "Acreedora"),
    ("4.2.03", "Venta de bebidas", "4.2", "Acreedora"),
    ("5.1.01", "Salarios de entrenadores", "5.1", "Deudora"),
    ("5.1.06", "Depreciación de equipos de entrenamiento", "5.1", "Deudora"),
    ("5.2.01", "Ingredientes consumidos en batidos", "5.2", "Deudora"),
    ("5.2.06", "Salarios del personal de preparación de batidos", "5.2", "Deudora"),
    ("5.2.10", "Depreciación de equipo de batidos y refrigeración", "5.2", "Deudora"),
    ("6.1.05", "Alquiler del local", "6.1", "Deudora"),
    ("6.1.06", "Electricidad", "6.1", "Deudora"),
    ("6.1.07", "Agua", "6.1", "Deudora"),
    ("6.1.08", "Internet y telefonía", "6.1", "Deudora"),
    ("6.1.09", "Servicios y suministros de limpieza", "6.1", "Deudora"),
    ("6.2.01", "Publicidad en redes sociales", "6.2", "Deudora"),
]

PRODUCTOS = [
    ("MEM25", "Membresía mensual", "Servicio", "01-G", 25000, "4.1.01", "122 socios activos"),
    ("PER12", "Sesión de entrenamiento personal", "Servicio", "01-P", 12000, "4.1.04", "2 sesiones mensuales"),
    ("BAT25", "Batido proteína y banano", "Batido", "02", 2500, "4.2.01", "Porción 400-500 ml"),
    ("BAT02", "Batido fresa y avena", "Batido", "02", 2000, "4.2.01", "Porción 400-500 ml"),
    ("BAT03", "Batido maní y banano", "Batido", "02", 2500, "4.2.01", "Porción 400-500 ml"),
    ("BAT04", "Batido proteína y fresa", "Batido", "02", 2800, "4.2.01", "Porción 400-500 ml"),
    ("BAT05", "Batido banano y miel", "Batido", "02", 2000, "4.2.01", "Porción 400-500 ml"),
    ("TE20",  "Té natural", "Bebida", "02", 2000, "4.2.03", "Agregado al catálogo"),
]

INSUMOS = [
    ("INS-001", "Proteína en polvo", "gramos"),
    ("INS-002", "Leche", "mililitros"),
    ("INS-003", "Banano", "unidades"),
    ("INS-004", "Fresas congeladas", "gramos"),
    ("INS-005", "Avena", "gramos"),
    ("INS-006", "Mantequilla de maní", "gramos"),
    ("INS-007", "Miel", "mililitros"),
    ("INS-008", "Hielo", "kilogramos"),
    ("INS-009", "Vasos desechables", "unidades"),
    ("INS-010", "Tapas y pajillas", "juegos"),
    ("INS-011", "Té en bolsitas", "unidades"),
    ("INS-012", "Endulzante", "sobres"),
]

# Inventario nov 2026: (insumo, cant_ini, val_ini, cant_comp, val_comp, cant_final, merma)
# Dimensionado para un consumo coherente con 145 productos vendidos.
# Costo unitario constante: proteina 30, leche 1.2, banano 200, fresas 5, avena 2.5,
# mani 6, miel 6, hielo 800, vasos 100, tapas 70, te 150, endulzante 50.
# Consumo = (inicial + comprado) - final - merma.
INVENTARIO = [
    # proteina: consumo 1650 g. inicial 800 + compra 1200 = 2000, final 350
    ("INS-001", 800, 24000, 1200, 36000, 350, 0),
    # leche: consumo 22000 ml. inicial 10000 + compra 16000 = 26000, final 4000
    ("INS-002", 10000, 12000, 16000, 19200, 4000, 0),
    # banano: consumo 75 u (incluye 1 merma). inicial 40 + compra 50 = 90, final 14, merma 1
    ("INS-003", 40, 8000, 50, 10000, 14, 1),
    # fresas: consumo 3900 g. inicial 2000 + compra 2500 = 4500, final 600
    ("INS-004", 2000, 10000, 2500, 12500, 600, 0),
    # avena: consumo 2100 g. inicial 1000 + compra 1500 = 2500, final 400
    ("INS-005", 1000, 2500, 1500, 3750, 400, 0),
    # mani: consumo 450 g. inicial 400 + compra 300 = 700, final 250
    ("INS-006", 400, 2400, 300, 1800, 250, 0),
    # miel: consumo 455 ml. inicial 300 + compra 400 = 700, final 245
    ("INS-007", 300, 1800, 400, 2400, 245, 0),
    # hielo: consumo 5.5 kg. inicial 5 + compra 4 = 9, final 3.5
    ("INS-008", 5, 4000, 4, 3200, 3.5, 0),
    # vasos: consumo 145 u. inicial 80 + compra 120 = 200, final 55
    ("INS-009", 80, 8000, 120, 12000, 55, 0),
    # tapas: consumo 145 juegos. inicial 80 + compra 120 = 200, final 55
    ("INS-010", 80, 5600, 120, 8400, 55, 0),
    # te en bolsitas: consumo 35 u. inicial 30 + compra 30 = 60, final 25
    ("INS-011", 30, 4500, 30, 4500, 25, 0),
    # endulzante: consumo 35 sobres. inicial 30 + compra 30 = 60, final 25
    ("INS-012", 30, 1500, 30, 1500, 25, 0),
]

# Recetas: (producto, insumo, cant_porcion)
RECETAS = [
    ("BAT25", "INS-001", 30), ("BAT25", "INS-003", 1), ("BAT25", "INS-002", 200),
    ("BAT25", "INS-005", 20), ("BAT25", "INS-008", 0.05), ("BAT25", "INS-009", 1), ("BAT25", "INS-010", 1),
    ("BAT02", "INS-004", 120), ("BAT02", "INS-002", 200), ("BAT02", "INS-005", 30),
    ("BAT02", "INS-007", 10), ("BAT02", "INS-008", 0.05), ("BAT02", "INS-009", 1), ("BAT02", "INS-010", 1),
    ("BAT03", "INS-003", 1), ("BAT03", "INS-006", 25), ("BAT03", "INS-002", 200),
    ("BAT03", "INS-005", 20), ("BAT03", "INS-008", 0.05), ("BAT03", "INS-009", 1), ("BAT03", "INS-010", 1),
    ("BAT04", "INS-001", 30), ("BAT04", "INS-004", 100), ("BAT04", "INS-002", 200),
    ("BAT04", "INS-008", 0.05), ("BAT04", "INS-009", 1), ("BAT04", "INS-010", 1),
    ("BAT05", "INS-003", 1), ("BAT05", "INS-002", 200), ("BAT05", "INS-007", 15),
    ("BAT05", "INS-005", 20), ("BAT05", "INS-008", 0.05), ("BAT05", "INS-009", 1), ("BAT05", "INS-010", 1),
    # Te natural: 1 bolsita de te + 1 endulzante + vaso + tapa (servido para llevar)
    ("TE20", "INS-011", 1), ("TE20", "INS-012", 1), ("TE20", "INS-009", 1), ("TE20", "INS-010", 1),
]

GASTOS = [
    ("2026-11-05", "EST-01", "Proveedor por confirmar", "Alquiler mensual", "6.1.05", "03", "Fijo", 400000, "Supuesto academico"),
    ("2026-11-05", "EST-02", "Proveedor por confirmar", "Electricidad", "6.1.06", "03", "Fijo", 85000, "Supuesto academico"),
    ("2026-11-05", "EST-03", "Proveedor por confirmar", "Agua", "6.1.07", "03", "Fijo", 25000, "Supuesto academico"),
    ("2026-11-05", "EST-04", "Proveedor por confirmar", "Internet", "6.1.08", "03", "Fijo", 25000, "Supuesto academico"),
    ("2026-11-05", "EST-05", "Proveedor por confirmar", "Limpieza y mantenimiento", "6.1.09", "03", "Fijo", 60000, "Supuesto academico"),
    ("2026-11-05", "EST-06", "Proveedor por confirmar", "Publicidad", "6.2.01", "04", "Fijo", 40000, "Supuesto academico"),
]

# Personal de noviembre.
# - Equipo de entrenamiento (Shirley + Alexandra): 160 h repartidas 150 general / 10 personal
#   (coherente con ~8-10 sesiones personales al mes).
# - Barra (Carlos y Blanca): cada uno 160 h, repartidas 70% barra (112h) / 30% limpieza (48h).
#   La limpieza es un costo administrativo (centro 03).
PERSONAL = [
    (MES, "Equipo de entrenamiento (Shirley / Alexandra)", "Entrenamiento general y personal", 450000, 135000, 0, 150, 10, 0, 0, 0),
    (MES, "Carlos Cerdas", "Barra de batidos y limpieza", 350000, 105000, 0, 0, 0, 112, 48, 0),
    (MES, "Blanca Aragón", "Barra de batidos y limpieza", 350000, 105000, 0, 0, 0, 112, 48, 0),
]

# Supuesto declarado: los equipos estan en uso desde el 1 de enero de 2026,
# por lo que todos los meses analizados (julio a noviembre) llevan su depreciacion.
ACTIVOS = [
    ("ACT-001", "Caminadoras (2 unidades)", "01-G", "2026-01-01", 1200000, 120000, 60, None),
    ("ACT-002", "Bicicletas estáticas (2)", "01-G", "2026-01-01", 600000, 60000, 60, None),
    ("ACT-003", "Máquina multifuncional de pesas", "01-G", "2026-01-01", 950000, 95000, 84, None),
    ("ACT-004", "Prensa de piernas", "01-G", "2026-01-01", 650000, 65000, 84, None),
    ("ACT-005", "Banco de pesas y mancuernas", "01-G", "2026-01-01", 450000, 45000, 60, None),
    ("ACT-006", "Rack y barras olímpicas", "01-G", "2026-01-01", 500000, 50000, 84, None),
    ("ACT-007", "Licuadora industrial", "02", "2026-01-01", 95000, 9500, 36, None),
    ("ACT-008", "Refrigeradora para barra", "02", "2026-01-01", 300000, 30000, 60, None),
]

REPARTO = [
    (MES, "03", "Prorrateo de administración según ingresos netos por centro (NIC 2)", 0.9842, 0.0077, 0.0081),
    (MES, "04", "Prorrateo de marketing segun ingresos netos por centro", 0.9842, 0.0077, 0.0081),
]

def _actividad():
    """Socios y sesiones del gimnasio; visitas y clases estimadas (el gimnasio no las registra)."""
    import distribucion
    return [(MES, 122, distribucion.visitas_del_mes(11), distribucion.clases_del_mes(11), 8, 8,
             "122 miembros; 8 sesiones personales; barra con 145 productos vendidos; "
             "visitas y clases estimadas")]

PARAMETROS = [
    # Capacidad normal mensual por centro (unidades de servicio). Base para la tasa
    # predeterminada de CIF = CIF presupuestado del centro / capacidad normal (NIC 2, parr. 13).
    ("capacidad_01-G", "125"),   # socios con membresia
    ("capacidad_01-P", "10"),    # sesiones de entrenamiento personal
    ("capacidad_02", "150"),     # batidos y tes
    ("mes_actual", MES),
]


# Reparto de los batidos entre los 5 sabores (precio de cada uno).
# El mas vendido es el de proteina y banano (BAT25).
BATIDOS_MIX = [
    ("BAT25", 2500, 40),  # proteina y banano (el mas popular)
    ("BAT02", 2000, 20),  # fresa y avena
    ("BAT03", 2500, 18),  # mani y banano
    ("BAT04", 2800, 15),  # proteina y fresa
    ("BAT05", 2000, 17),  # banano y miel
]  # total 110 batidos


def build_ventas():
    """
    Ventas reales de noviembre: 122 membresias, 110 batidos, 35 tes y 8 sesiones.
    Los totales son los del gimnasio; las fechas se distribuyen en el mes como
    ocurren normalmente (ver distribucion.py).
    """
    import distribucion
    barra = {cod: (cant, precio) for cod, precio, cant in BATIDOS_MIX}
    barra["TE20"] = (35, 2000)
    return distribucion.ventas_del_mes(11, barra, sesiones=8)


def build_gastos():
    """Gastos de noviembre, cada uno en su fecha habitual de pago."""
    import distribucion
    return [(distribucion.fecha_gasto(11, g[1]), *g[1:]) for g in GASTOS]


def seed():
    init_db()
    with get_conn() as conn:
        # limpiar
        for t in ["ventas", "gastos", "personal", "activos", "inventario",
                  "recetas", "reparto", "membresias", "actividad", "productos",
                  "insumos", "cuentas", "centros", "parametros"]:
            conn.execute(f"DELETE FROM {t}")

        conn.executemany("INSERT INTO centros VALUES (?,?,?,?)", CENTROS)
        from catalogo_cuentas import CUENTAS as CATALOGO   # las 118 cuentas del Manual de Cuentas
        conn.executemany("INSERT OR IGNORE INTO cuentas VALUES (?,?,?,?)", CATALOGO + CUENTAS)
        conn.executemany("INSERT INTO productos VALUES (?,?,?,?,?,?,?)", PRODUCTOS)
        conn.executemany("INSERT INTO insumos VALUES (?,?,?)", INSUMOS)
        conn.executemany(
            "INSERT INTO inventario (mes,insumo,cant_inicial,valor_inicial,cant_comprada,valor_compras,cant_final,merma) "
            "VALUES (?,?,?,?,?,?,?,?)",
            [(MES, *row) for row in INVENTARIO])
        conn.executemany(
            "INSERT INTO recetas (producto,insumo,cant_porcion) VALUES (?,?,?)", RECETAS)
        conn.executemany(
            "INSERT INTO ventas (fecha,comprobante,cliente,producto,cantidad,precio_unit,descuento) "
            "VALUES (?,?,?,?,?,?,?)", build_ventas())
        conn.executemany(
            "INSERT INTO gastos (fecha,comprobante,proveedor,concepto,cuenta,centro,comportamiento,monto,notas) "
            "VALUES (?,?,?,?,?,?,?,?,?)", build_gastos())
        conn.executemany(
            "INSERT INTO personal (mes,persona,puesto,remuneracion,cargas,otros,horas_01g,horas_01p,horas_02,horas_03,horas_04) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)", PERSONAL)
        conn.executemany(
            "INSERT INTO activos (codigo,equipo,centro,inicio_uso,costo,valor_residual,vida_meses,ultimo_mes) "
            "VALUES (?,?,?,?,?,?,?,?)", ACTIVOS)
        conn.executemany(
            "INSERT INTO reparto (mes,centro_origen,criterio,pct_01g,pct_01p,pct_02) "
            "VALUES (?,?,?,?,?,?)", REPARTO)
        conn.executemany(
            "INSERT INTO actividad (mes,clientes_activos,visitas,clases,sesiones,horas_personales,notas) "
            "VALUES (?,?,?,?,?,?,?)", _actividad())
        conn.executemany("INSERT INTO parametros VALUES (?,?)", PARAMETROS)

    import motor_costos
    motor_costos.registrar_reparto_real()
    print("Datos de noviembre 2026 cargados correctamente.")


if __name__ == "__main__":
    seed()
