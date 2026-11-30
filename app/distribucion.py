"""
Distribucion realista de las transacciones dentro de cada mes (datos de ejemplo).

Solo decide FECHAS, CLIENTES y COMPROBANTES. Las cantidades y los montos de cada mes
los definen los seeds; por eso los estados mensuales no cambian.

Supuestos de comportamiento:
- Membresias: cada socio paga siempre el mismo dia (renovacion mensual). Los dias de
  pago se concentran al inicio (1-5), a la quincena (14-17) y al final del mes (27-31),
  que son las fechas usuales de pago de salario, con algunos socios en otros dias.
- Rotacion de socios: cada mes se van algunos socios y entran otros nuevos; el total
  de cada mes es el definido en CONTEO_SOCIOS.
- Barra y sesiones personales: solo de lunes a sabado (domingo cerrado), con mas
  movimiento a inicio de semana y menos el sabado.
- Sesiones personales: pocos clientes que toman varias sesiones al mes.
- Gastos: cada servicio se paga en su fecha habitual (alquiler el 1, agua el 12...).
- Descuentos (solo meses proyectados): cerca del 4 % de los socios paga tarifa de
  estudiante (15 %) y otro 4 % tarifa de pareja (10 %); varia segun quien este activo.
- Visitas y clases: estimadas, porque el gimnasio no las registra.
Todo es reproducible: las mismas semillas generan siempre los mismos datos.
"""
import calendar
import random
from datetime import date

# Socios activos por mes (julio-octubre proyectados, noviembre real)
CONTEO_SOCIOS = {7: 117, 8: 120, 9: 118, 10: 121, 11: 122}
ANIO = 2026

# Peso del movimiento por dia de la semana (lunes=0 ... domingo=6, cerrado)
PESO_DIA = {0: 1.25, 1: 1.15, 2: 1.10, 3: 1.05, 4: 0.90, 5: 0.65, 6: 0.0}

# Dia habitual de pago de cada gasto fijo (por codigo de comprobante del seed)
DIA_GASTO = {"EST-01": 1,    # alquiler: primer dia del mes
             "EST-02": 20,   # electricidad: segun el ciclo de lectura
             "EST-03": 12,   # agua
             "EST-04": 8,    # internet
             "EST-05": 15,   # servicio de limpieza
             "EST-06": 3}    # publicidad en redes


def _ultimo_dia(mes):
    return calendar.monthrange(ANIO, mes)[1]


def _fecha(mes, dia):
    return date(ANIO, mes, min(dia, _ultimo_dia(mes))).isoformat()


def dias_abiertos(mes):
    return [d for d in range(1, _ultimo_dia(mes) + 1) if date(ANIO, mes, d).weekday() != 6]


def dia_de_pago(socio):
    """Dia fijo de pago de un socio (1-31), reproducible."""
    r = random.Random(f"pago-{socio}")
    x = r.random()
    if x < 0.40:
        return r.randint(1, 5)        # inicio de mes
    if x < 0.70:
        return r.randint(14, 17)      # quincena
    if x < 0.90:
        return r.randint(27, 31)      # final de mes
    return r.randint(6, 26)           # otros dias


def socios_por_mes():
    """{mes: [numeros de socio]} con rotacion: se van algunos y entran nuevos."""
    r = random.Random("rotacion-socios")
    meses = sorted(CONTEO_SOCIOS)
    activos = list(range(1, CONTEO_SOCIOS[meses[0]] + 1))
    siguiente = activos[-1] + 1
    res = {meses[0]: list(activos)}
    for mes in meses[1:]:
        se_van = r.randint(4, 7)
        for s in r.sample(activos, se_van):
            activos.remove(s)
        while len(activos) < CONTEO_SOCIOS[mes]:
            activos.append(siguiente)
            siguiente += 1
        while len(activos) > CONTEO_SOCIOS[mes]:
            activos.remove(r.choice(activos))
        res[mes] = sorted(activos)
    return res


def descuento_socio(socio):
    """Porcentaje de descuento fijo de cada socio: estudiante 15 %, pareja 10 %, el resto ninguno."""
    x = random.Random(f"plan-{socio}").random()
    if x < 0.04:
        return 15
    if x < 0.08:
        return 10
    return 0


def visitas_del_mes(mes):
    """Visitas estimadas: cada socio tiene su frecuencia habitual (ocasional, regular o frecuente)."""
    r = random.Random(f"visitas-{ANIO}-{mes}")
    escala = len(dias_abiertos(mes)) / 26
    total = 0
    for s in socios_por_mes()[mes]:
        x = random.Random(f"frecuencia-{s}").random()
        base = (4, 8) if x < 0.30 else (9, 14) if x < 0.75 else (15, 22)
        total += round(r.randint(*base) * escala)
    return total


def clases_del_mes(mes):
    """Clases grupales: dos por dia de lunes a viernes y una el sabado."""
    return sum(2 if date(ANIO, mes, d).weekday() < 5 else 1 for d in dias_abiertos(mes))


def ventas_del_mes(mes, unidades_barra, sesiones, con_descuentos=False):
    """
    unidades_barra: {codigo: (cantidad, precio)} de batidos y te.
    con_descuentos: aplica el descuento fijo de cada socio (estudiante o pareja).
    Devuelve filas (fecha, comprobante, cliente, producto, cantidad, precio, descuento),
    ordenadas por fecha y con comprobante consecutivo.
    """
    r = random.Random(f"ventas-{ANIO}-{mes}")
    abiertos = dias_abiertos(mes)
    pesos = [PESO_DIA[date(ANIO, mes, d).weekday()] for d in abiertos]
    filas = []

    for s in socios_por_mes()[mes]:
        desc = 25000 * descuento_socio(s) / 100 if con_descuentos else 0
        filas.append((_fecha(mes, dia_de_pago(s)), f"Socio {s:03d}", "MEM25", 25000, desc))

    for codigo, (cantidad, precio) in unidades_barra.items():
        for d in r.choices(abiertos, weights=pesos, k=cantidad):
            filas.append((_fecha(mes, d), "Cliente barra", codigo, precio, 0))

    # Sesiones personales: 3 clientes; el primero entrena mas seguido
    clientes = r.choices(["Cliente personal 01", "Cliente personal 02", "Cliente personal 03"],
                         weights=[3, 2, 1.5], k=sesiones)
    semana = [d for d in abiertos if date(ANIO, mes, d).weekday() < 5] or abiertos
    dias = r.sample(semana, sesiones) if sesiones <= len(semana) else r.choices(semana, k=sesiones)
    for cliente, d in zip(clientes, dias):
        filas.append((_fecha(mes, d), cliente, "PER12", 12000, 0))

    filas.sort(key=lambda f: (f[0], f[2], f[1]))
    return [(fecha, f"{ANIO}{mes:02d}-{i:04d}", cliente, prod, 1, precio, desc)
            for i, (fecha, cliente, prod, precio, desc) in enumerate(filas, 1)]


def fecha_gasto(mes, comprobante):
    return _fecha(mes, DIA_GASTO.get(comprobante, 5))
