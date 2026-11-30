# Manual de uso · Sistema de Costos Power Fit

Este manual explica para qué sirve cada sección de la aplicación y cómo usarla, paso a paso.

**Contenido**

1. Para qué sirve la aplicación
2. Cómo entrar y salir
3. Cómo moverse dentro de la aplicación
4. Conceptos que conviene conocer
5. Las secciones, una por una
6. Tareas frecuentes, paso a paso
7. Reglas para que los números sean correctos
8. Problemas comunes y cómo resolverlos

---

## 1. Para qué sirve la aplicación

La aplicación le dice a Power Fit **cuánto le cuesta prestar cada servicio** y **cuánto gana o pierde cada área** del gimnasio.

Con ella se puede:

- Registrar las ventas, los gastos, los productos y las recetas de la barra.
- Ver el **estado de costos** (cuánto costó prestar los servicios) y el **estado de resultados** (cuánto se ganó) de cualquier mes, trimestre o del año.
- Saber cuánto cuesta una membresía, una sesión personal o cada batido, y cuánto deja cada uno.
- Descargar los estados en Excel, listos para imprimir o presentar.
- Guardar copias de respaldo de toda la información.

Todos los cálculos se hacen solos. Cada vez que se registra o se corrige un dato, los estados y los gráficos se actualizan.

---

## 2. Cómo entrar y salir

**Desde internet (celular o computadora)**

Abrí el enlace de la aplicación en el navegador. No hay que instalar nada.

> En la versión de internet, la información registrada se puede perder cuando la aplicación se reinicia (por ejemplo, después de varios días sin uso). Esa versión sirve para consultar y para demostraciones. Para el trabajo diario del gimnasio, usá la versión instalada en la computadora.

**Desde la computadora del gimnasio**

1. Abrí la carpeta `PowerFit_App`.
2. Hacé doble clic en **`Iniciar_PowerFit.bat`**.
3. Se abre una ventana negra y, a los pocos segundos, la aplicación en el navegador.

La primera vez puede tardar unos minutos porque instala lo que necesita. La computadora debe tener Python instalado.

**Para salir:** cerrá la ventana negra. La información queda guardada.

---

## 3. Cómo moverse dentro de la aplicación

A la izquierda está la **barra lateral**. Arriba tiene el logo y, debajo, el **menú** con todas las secciones. Hacé clic en el nombre de una sección para abrirla. En el celular, la barra lateral está oculta: se abre tocando la flecha de la esquina superior izquierda.

**El filtro de período**

Las secciones **Estado de costos** y **Estado de resultados** tienen, en la barra lateral, el bloque **Período de análisis**. Ahí se elige qué período mirar:

| Opción | Qué muestra |
|---|---|
| Mes | Un solo mes. Elegí el mes en la lista. |
| Trimestre | Tres meses juntos (Q1 enero a marzo, Q2 abril a junio, Q3 julio a setiembre, Q4 octubre a diciembre). |
| Acumulado del año (YTD) | Desde el inicio del año hasta el último mes con datos. |
| Año completo | Todos los meses del año que tienen datos. |

Debajo aparece el **Rango** de fechas que se está analizando. La aplicación solo toma en cuenta los meses que tienen ventas registradas; por eso, por ejemplo, el acumulado del año termina en el último mes con datos y no en diciembre. Si elegís un mes sin ventas, aparece el aviso *"Este período no tiene ventas registradas"*.

Las demás secciones trabajan siempre con el **mes más reciente** que tiene datos.

---

## 4. Conceptos que conviene conocer

| Término | Qué significa |
|---|---|
| **Centro de costo** | Cada área del gimnasio. Hay cinco: **01-G** Entrenamiento general (membresías), **01-P** Entrenamiento personal (sesiones), **02** Barra de batidos, **03** Administración y **04** Marketing y ventas. |
| **Centros productivos y de apoyo** | 01-G, 01-P y 02 venden servicios o productos. 03 y 04 no venden, pero apoyan a los demás. |
| **Materiales directos** | Los insumos que se usan en la barra: proteína, leche, frutas, vasos, tapas, té, etc. |
| **Mano de obra directa** | El salario y las cargas sociales de quienes prestan el servicio: el equipo de entrenamiento y el personal de la barra. |
| **Costos indirectos (CIF)** | Costos necesarios para el servicio que no son ni materiales ni mano de obra, como la depreciación de las máquinas y de la licuadora. |
| **Costo del servicio prestado** | Materiales directos + mano de obra directa + costos indirectos. |
| **Gastos de operación** | Lo que cuesta administrar y promocionar el gimnasio: alquiler, luz, agua, internet, limpieza, publicidad y la parte del personal dedicada a limpieza. |
| **Reparto** | Cada mes, los gastos de Administración y Marketing se reparten entre las áreas que venden, según cuánto vendió cada una. |
| **Margen de contribución** | Precio de venta menos el costo de los materiales. Es lo que deja cada venta para pagar los demás costos. |
| **Capacidad normal** | Lo que cada área puede atender en un mes normal: 125 socios, 10 sesiones personales y 150 productos de barra. |
| **Punto de equilibrio** | Las ventas mínimas para no perder dinero. |

---

## 5. Las secciones, una por una

### 5.1 Inicio

**Para qué sirve:** presenta el gimnasio y el sistema.

Muestra la descripción de Power Fit, su misión, visión y valores, los centros de costo, el equipo y las normas contables en las que se basa el sistema. No tiene nada que llenar.

### 5.2 Estado de costos

**Para qué sirve:** ver de un vistazo cómo le fue al gimnasio en el período y cuánto costó prestar los servicios.

Primero elegí el período en la barra lateral. La página tiene cuatro partes:

1. **Panel de análisis de costos.** Cuatro cifras principales:
   - *Ingresos netos:* todo lo vendido en el período.
   - *Costo total:* todo lo que costó operar.
   - *Resultado del período:* la ganancia (o pérdida), con el porcentaje que representa de los ingresos.
   - *Clientes activos:* socios atendidos. En un período de varios meses es la suma de los socios de cada mes.

   Debajo hay dos gráficos. **Resultado por centro de costo** muestra en verde las áreas que ganan y en rojo las que pierden. **Composición del costo total** muestra qué parte del costo es mano de obra, gastos de operación, materiales y costos indirectos.

2. **Estado de costos del servicio prestado.** Las cifras de materiales, mano de obra y costos indirectos, y su suma: el costo del servicio.

3. **Estado de costos por elemento** y **Resumen del período**. El detalle de cada elemento del costo y, al lado, el camino desde los ingresos hasta la utilidad: ingresos, menos costo del servicio (utilidad bruta), menos gastos de operación (utilidad de operación).

4. **Análisis para la toma de decisiones.** Un gráfico con el peso de cada elemento en el costo y otro con la evolución mensual del costo del servicio y del margen bruto. Al final, un recuadro azul resume la lectura principal.

**Botón "Descargar estado de costos (Excel)":** descarga el estado de costos y el estado de resultados del período elegido, con formato oficial (logo, encabezado, firmas).

### 5.3 Estado de resultados

**Para qué sirve:** ver cuánto ganó o perdió cada área.

Elegí el período en la barra lateral. Arriba aparecen los ingresos totales, el resultado del período y el margen neto.

La tabla tiene una columna por centro de costo y una de total. Se lee de arriba hacia abajo:

- **Ingresos netos** de cada área.
- Menos el **consumo de la barra** = **margen de contribución**.
- Menos **personal**, **depreciación** y **gastos** = **resultado antes del reparto**.
- **Reparto recibido / (cedido):** Administración y Marketing le pasan su costo a las áreas que venden.
- **Resultado después del reparto:** lo que realmente ganó o perdió cada área.

Debajo hay un gráfico del resultado por área, otro con la tendencia mensual y un recuadro que indica qué área aporta más y cuál pesa más en contra.

**Botón "Descargar estado de resultados (Excel)":** descarga el estado de resultados y el estado por centro de costo, con formato oficial.

### 5.4 Costeo por servicio

**Para qué sirve:** saber cuánto cuesta cada servicio o producto y cuánto deja.

Trabaja con el mes más reciente. Contiene:

- **Costo unitario por servicio y producto.** Una fila por membresía, sesión, batido y té, con su precio, sus materiales, su mano de obra, sus costos indirectos, su costo unitario y dos márgenes:
  - *Margen de contribución* (precio − materiales): si es positivo, la venta cubre sus insumos.
  - *Margen sobre costo* (precio − costo unitario): si es positivo, la venta cubre todo su costo.
- **Gráfico de composición del costo.** Cada barra es el costo de un producto, dividido en materiales, mano de obra y costos indirectos. La raya amarilla es el precio de venta: si la barra queda por encima, ese producto cuesta más de lo que se cobra.
- **Aplicación de costos indirectos.** Para cada área: su capacidad normal, cuánto se atendió, qué porcentaje de la capacidad se usó, la tasa por unidad y la diferencia entre lo aplicado y lo real. Una diferencia negativa (subaplicación) indica capacidad sin usar.
- **Recuadro de la barra.** Cuántos productos tendría que vender la barra al mes para cubrir su propio costo.
- **Detalle de materiales por receta.** Hacé clic en cada producto para ver sus ingredientes, cantidades y costos.

**Botón "Descargar costeo por servicio (Excel)":** descarga el costeo y la aplicación de costos indirectos.

### 5.5 Captura de datos

**Para qué sirve:** registrar y corregir la información del día a día. Tiene tres pestañas.

**Pestaña Productos y servicios**

Muestra el catálogo de todo lo que se vende.

- **Agregar producto:** abrí el recuadro y completá:

  | Campo | Qué poner |
  |---|---|
  | Código | Un código corto y único, por ejemplo `BAT06`. |
  | Nombre | El nombre que se verá en reportes. |
  | Tipo | Servicio, Batido, Bebida o Producto. |
  | Centro | 01-G para membresías y clases, 01-P para sesiones personales, 02 para la barra. |
  | Precio ref. neto | Precio de venta sin IVA. |
  | Cuenta de ingreso | Cuenta contable del ingreso (ver el Manual de Cuentas). |
  | Notas | Opcional. |

  Hacé clic en **Guardar**.
- **Editar / borrar producto:** elegí el producto, cambiá el precio o el nombre y hacé clic en **Actualizar**. **Borrar** solo funciona si el producto no tiene ventas ni receta; si las tiene, conviene cambiarle el nombre (por ejemplo, agregarle "(descontinuado)") para conservar su historial.
- **Exportar catálogo (Excel):** descarga la lista.

**Pestaña Ventas**

Muestra las últimas 200 ventas. La columna **id** es el número de cada venta.

- **Registrar venta:** abrí el recuadro y completá:

  | Campo | Qué poner |
  |---|---|
  | Fecha del ingreso | El día en que se prestó el servicio o se vendió el producto. |
  | Producto | El código del producto. |
  | Cliente / referencia | Nombre o código del socio. Opcional. |
  | Cantidad | Unidades vendidas. |
  | Precio unitario | Precio sin IVA. Si se deja en 0, se usa el precio del catálogo. |
  | Descuento total | Descuento de toda la línea, sin IVA. |
  | Comprobante | Número de factura o tiquete. |

  Hacé clic en **Registrar venta**.
- **Borrar venta por ID:** escribí el número de la columna **id** y hacé clic en **Borrar venta**.
- **Exportar ventas (Excel):** descarga la lista.

**Pestaña Gastos**

Muestra los últimos 200 gastos.

- **Registrar gasto:** abrí el recuadro y completá:

  | Campo | Qué poner |
  |---|---|
  | Fecha del gasto | El día al que corresponde el gasto. |
  | Concepto | Qué se pagó, por ejemplo "Electricidad de noviembre". |
  | Cuenta contable | La cuenta del Manual de Cuentas, por ejemplo 6.1.06 Electricidad. |
  | Centro | El área a la que pertenece. Los gastos generales van en 03; la publicidad en 04; el mantenimiento de máquinas en 01-G. |
  | Comportamiento | **Fijo** si se paga igual cada mes (alquiler); **Variable** si cambia con el volumen. |
  | Monto | El monto sin IVA. |
  | Notas | Opcional. |

  Hacé clic en **Registrar gasto**.
- **Borrar gasto por ID:** escribí el número de la columna **id** y hacé clic en **Borrar gasto**.
- **Exportar gastos (Excel):** descarga la lista.

### 5.6 Catálogo de insumos

**Para qué sirve:** administrar los ingredientes de la barra y las recetas. Tiene dos pestañas.

**Pestaña Insumos**

Muestra cada insumo con su código, unidad y **costo promedio** (lo que cuesta cada gramo, mililitro o unidad, según las compras).

- **Agregar insumo:** completá el código (por ejemplo `INS-013`), el nombre y la unidad base, y hacé clic en **Guardar**. Usá siempre la misma unidad que en la receta.
- **Editar / borrar insumo:** elegí el insumo, cambiá el nombre o la unidad y hacé clic en **Actualizar**. Un insumo que se usa en alguna receta no se puede borrar.
- **Exportar catálogo de insumos (Excel):** descarga la lista.

**Pestaña Recetas**

Elegí un batido o una bebida para ver sus ingredientes, la cantidad por porción y el **costo de insumos por porción**.

- **Agregar insumo a la receta:** elegí el insumo, escribí la cantidad por porción y hacé clic en **Agregar**.
- **Quitar insumo de la receta:** elegí el insumo y hacé clic en **Quitar de la receta**.

Si cambia una receta, el costo del producto se actualiza solo en el Costeo por servicio.

### 5.7 Reportes y respaldos

**Para qué sirve:** descargar los reportes y proteger la información.

**Descargar reportes** (del mes más reciente):

| Botón | Qué descarga |
|---|---|
| Base de datos completa | Todas las tablas del sistema en un Excel, una hoja por tabla. |
| Estados financieros completos | Estado de costos, estado de resultados y estado por centro de costo, en un solo archivo. |
| Estado de costos del servicio prestado | El estado de costos y el estado de resultados. |
| Estado de resultados y resultados por centro | El estado de resultados y el estado por centro de costo. |

Para descargar los estados de otro mes, trimestre o del año, usá el botón de descarga de las secciones Estado de costos o Estado de resultados, después de elegir el período.

**Respaldos de la base de datos:**

- **Crear respaldo ahora:** guarda una copia fechada de toda la información en la carpeta `datos/respaldos`.
- **Descargar base de datos (.db):** descarga a la computadora el archivo con toda la información.
- **Respaldos existentes:** lista de las copias guardadas.

Para recuperar un respaldo en la computadora del gimnasio: cerrá la aplicación, copiá el archivo de respaldo a la carpeta `datos`, cambiale el nombre a `powerfit.db` (reemplazando el actual) y volvé a abrir la aplicación.

### 5.8 Manual de uso

Esta misma guía.

---

## 6. Tareas frecuentes, paso a paso

**Registrar las ventas del día**

1. Abrí **Captura de datos** y la pestaña **Ventas**.
2. Abrí **Registrar venta**.
3. Elegí la fecha, el producto y la cantidad. Dejá el precio en 0 para usar el del catálogo.
4. Hacé clic en **Registrar venta**. La venta aparece en la tabla.

**Registrar un gasto del mes**

1. Abrí **Captura de datos** y la pestaña **Gastos**.
2. Abrí **Registrar gasto** y completá fecha, concepto, cuenta, centro, comportamiento y monto.
3. Hacé clic en **Registrar gasto**.

**Agregar un batido nuevo**

1. En **Captura de datos → Productos y servicios**, agregá el batido con tipo **Batido**, centro **02** y cuenta **4.2.01**.
2. En **Catálogo de insumos → Recetas**, elegí el batido y agregá cada ingrediente con su cantidad por porción.
3. Revisá su costo en **Costeo por servicio**.

**Cambiar un precio**

1. En **Captura de datos → Productos y servicios**, abrí **Editar / borrar producto**.
2. Elegí el producto, escribí el precio nuevo y hacé clic en **Actualizar**.

Las ventas ya registradas conservan el precio con que se hicieron.

**Corregir un error en una venta o un gasto**

1. Buscá el registro en la tabla y anotá su **id**.
2. Borralo con **Borrar venta por ID** o **Borrar gasto por ID**.
3. Registralo de nuevo con los datos correctos.

**Cerrar el mes**

1. Verificá que todas las ventas y gastos del mes estén registrados.
2. En **Estado de costos**, elegí **Mes** y el mes que se cierra. Revisá las cifras y los gráficos.
3. Hacé clic en **Descargar estado de costos (Excel)**.
4. En **Estado de resultados**, con el mismo mes, hacé clic en **Descargar estado de resultados (Excel)**.
5. En **Reportes y respaldos**, hacé clic en **Crear respaldo ahora**.

**Comparar períodos**

En **Estado de costos** o **Estado de resultados**, cambiá el período en la barra lateral (por ejemplo, de un mes a un trimestre). Los gráficos de tendencia muestran todos los meses para comparar.

---

## 7. Reglas para que los números sean correctos

- **Usá la fecha real** de cada venta o gasto. La fecha decide en qué mes aparece.
- **Registrá los montos sin IVA.** El sistema calcula costos, no impuestos.
- **Elegí bien el centro de costo.** Un gasto en el centro equivocado cambia el resultado de las áreas.
- **Usá las cuentas del Manual de Cuentas.** Cada cuenta tiene indicado su centro y su uso en el sistema.
- **No borres productos con historial.** Si un producto deja de venderse, cambiale el nombre.
- **Usá la misma unidad** (gramos, mililitros, unidades) en el insumo y en la receta.
- **Hacé un respaldo** al terminar cada mes.

La información de personal (salarios y horas por área), equipos (costo y vida útil), inventario mensual de insumos y número de clientes activos se carga al configurar el sistema. Si alguno de esos datos cambia, pedile al administrador del sistema que lo actualice.

---

## 8. Problemas comunes y cómo resolverlos

| Problema | Qué hacer |
|---|---|
| Registré una venta y no la veo en el estado. | Revisá el filtro de período: la venta solo aparece si su fecha está dentro del rango elegido. |
| Aparece "Este período no tiene ventas registradas". | El mes elegido no tiene ventas. Elegí otro mes o registrá sus ventas. |
| No puedo borrar un producto. | Tiene ventas o receta. Cambiale el nombre en lugar de borrarlo. |
| No puedo borrar un insumo. | Se usa en una receta. Quitalo primero de la receta. |
| Una venta salió con un ingreso distinto al esperado. | Revisá cantidad, precio y descuento en la tabla de Ventas. Si está mal, borrala por su id y registrala de nuevo. |
| En la versión de internet desaparecieron datos que registré. | La versión de internet vuelve a los datos originales cuando se reinicia. Registrá la información en la versión de la computadora. |
| Al hacer doble clic en `Iniciar_PowerFit.bat` sale "No se encontró Python". | Instalá Python desde python.org y volvé a intentar. |
| La ventana negra dice que el puerto 8501 está en uso. | La aplicación ya está abierta. Entrá a `http://localhost:8501` en el navegador. |
| El navegador no se abrió solo. | Escribí `http://localhost:8501` en el navegador. |
