# Manual de uso · Sistema de Costos Power Fit

Este manual explica para qué sirve cada sección de la aplicación y cómo usarla, paso a paso.

**Contenido**

1. Para qué sirve la aplicación
2. Cómo entrar y salir
3. Cómo moverse dentro de la aplicación
4. Conceptos que conviene conocer
5. Las secciones, una por una
6. Cómo editar las tablas
7. Tareas frecuentes, paso a paso
8. Reglas para que los números sean correctos
9. Problemas comunes y cómo resolverlos

---

## 1. Para qué sirve la aplicación

La aplicación le dice a Power Fit **cuánto le cuesta prestar cada servicio** y **cuánto gana o pierde cada área** del gimnasio.

Con ella se puede:

- Registrar y corregir las ventas, los gastos, el personal, el inventario, los productos, los equipos y las recetas de la barra.
- Revisar que cada mes esté completo y cuadrado, y cerrarlo para que nadie lo modifique por error.
- Ver el **estado de costos** (cuánto costó prestar los servicios) y el **estado de resultados** (cuánto se ganó) de cualquier mes, trimestre o del año.
- Saber cuánto cuesta una membresía, una sesión personal o cada batido, y cuánto deja cada uno.
- Descargar los estados en Excel, listos para imprimir o presentar.
- Guardar copias de respaldo de toda la información.

Todos los cálculos se hacen solos. Cada vez que se registra o se corrige un dato, los estados y los gráficos se actualizan.

---

## 2. Cómo entrar y salir

**Desde internet (celular o computadora)**

Abrí **https://powerfit.streamlit.app/** en el navegador. No hay que instalar nada.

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

**El mes de trabajo**

**Captura de datos** y **Controles y cierre** tienen arriba una lista para elegir el mes con el que se trabaja. Las demás secciones usan siempre el **mes más reciente** que tiene datos.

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
| **Conteo físico** | Contar al final del mes cuánto queda de cada insumo. Con ese conteo se calcula lo que se consumió. |
| **Cierre del mes** | Marcar un mes como terminado. Un mes cerrado se puede consultar, pero no modificar. |
| **Bitácora** | Registro automático de cada cambio hecho en la aplicación, con fecha y hora. |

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

**Para qué sirve:** registrar lo que pasó en el mes. Solo se anotan los hechos (una venta, un gasto, una compra, un conteo); la aplicación calcula el resto.

Arriba elegí el **Mes de trabajo**. La lista incluye todos los meses con datos y, al final, el mes siguiente marcado como *(mes nuevo)*.

**Resumen del mes.** Debajo del mes aparecen los ingresos, el costo del servicio, los gastos de operación, la utilidad de operación y el estado de los controles. Estas cifras cambian en cuanto se guarda un registro, igual que los estados, los gráficos y el costeo de las demás secciones. Los enlaces **Ver estado de costos**, **Ver estado de resultados** y **Ver controles y cerrar el mes** llevan directo a esas secciones.

**Preparar un mes nuevo.** Al elegir un mes nuevo aparece el recuadro **Preparar mes**, que copia del mes anterior lo que se repite: el personal, los gastos fijos y el inventario inicial (igual al conteo final del mes anterior). Hacé clic en **Preparar mes** y después corregí lo que haya cambiado.

Si el mes está **cerrado**, aparece un aviso con candado y no se puede registrar nada.

**Pestaña Ventas**

- **Registrar una venta:** elegí qué se vendió (la lista muestra el nombre y el precio), la cantidad, el descuento en porcentaje si lo hay y la fecha. El cliente y el número de factura son opcionales. Debajo se ve el total de la venta antes de guardarla. Hacé clic en **Registrar venta**.
- **Ventas del día en la barra:** anotá cuántos se vendieron de cada batido y del té, y hacé clic en **Registrar ventas de la barra**. Se registran todos juntos.
- **Ventas del mes:** el total de ingresos, las membresías, las sesiones personales, los productos de barra y un gráfico de ingresos por producto.

El precio sale siempre del catálogo (Configuración → Productos y servicios) y el descuento se convierte solo en colones.

**Pestaña Gastos**

- **Gastos fijos pendientes:** lista los gastos fijos del mes anterior que todavía no están en este mes. Si el monto no cambió, hacé clic en **Registrar igual**.
- **Registrar un gasto:** elegí el **tipo de gasto** (alquiler, electricidad, publicidad, mantenimiento de máquinas, etc.), el monto sin IVA y la fecha. La aplicación indica en qué cuenta, en qué área y con qué comportamiento (fijo o variable) se registra, y si es costo del servicio o gasto de operación. Si el gasto no está en la lista, elegí **Otro (elegir la cuenta)** y escogé la cuenta, el área y el comportamiento.
- **Gastos del mes:** el total y lo que corresponde a cada área.

**Pestaña Personal**

Hay un recuadro por persona con su costo del mes y el porcentaje de tiempo en cada área. Al abrirlo se pueden cambiar el nombre, el puesto, el salario, otros costos y las **horas al mes en cada área**. Hacé clic en **Guardar**.

- Las **cargas sociales** se calculan solas: salario × la tasa de cargas (30 %, se cambia en Configuración → Parámetros).
- El costo de cada persona se reparte entre las áreas según sus horas. La tabla **Costo del personal por área** muestra el resultado.
- **Agregar una persona** abre un recuadro igual, vacío. **Quitar a esta persona del mes** la elimina solo de ese mes.

**Pestaña Inventario**

Arriba se ven el inventario inicial, las compras, el consumo (materiales directos) y el inventario final, en colones. Si el mes no tiene inventario, el botón **Iniciar inventario** lo crea con el saldo final del mes anterior.

1. **Registrar una compra:** elegí el insumo, la cantidad (en su unidad) y el monto pagado sin IVA. La aplicación muestra el costo por unidad y suma la compra al inventario. Las compras no son gasto: pasan al costo cuando se consumen (NIC 2).
2. **Conteo de fin de mes:** una tabla con cada insumo, lo disponible (inicial + compras), el consumo según las recetas y lo que **debería quedar**. Anotá lo que realmente queda en **Quedan (conteo)** y, si se botó producto, la **Merma**. Hacé clic en **Guardar conteo**. El botón **Llenar con lo que debería quedar** sirve para empezar; después corregí con el conteo real.

La tabla **Consumo del mes** compara el consumo real con el de las recetas.

**Pestaña Clientes activos**

Los **clientes activos** y las **sesiones personales** se calculan solos con las ventas: cada membresía vendida en el mes es un cliente activo y cada sesión vendida es una sesión personal. Opcionalmente se pueden anotar las visitas, las clases grupales y notas.

**Corregir registros.** Debajo de las ventas, los gastos y el inventario hay un recuadro **Ver y corregir…** con la tabla de los registros del mes. Ahí se cambia o se borra un registro (ver la sección 6).

La aplicación revisa cada registro antes de guardarlo. Por ejemplo, no acepta una venta con fecha de otro mes, un gasto sin monto, una persona sin horas o un conteo mayor que lo disponible.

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

### 5.7 Configuración

**Para qué sirve:** mantener los datos que cambian poco. Tiene cinco pestañas.

| Pestaña | Qué contiene | Qué se puede hacer |
|---|---|---|
| **Productos y servicios** | Todo lo que se vende: código, nombre, tipo, centro, precio sin IVA y cuenta de ingreso. | Editar en la tabla; agregar con **Agregar producto o servicio**; borrar con **Borrar producto**. Un producto con ventas o receta no se puede borrar: agregale "(descontinuado)" al nombre. Cambiar un precio no modifica las ventas ya registradas. |
| **Equipos** | Los activos con su centro, inicio de uso, costo, valor residual, vida útil y último mes de uso. Debajo se ve la depreciación mensual de cada uno. | Editar en la tabla; agregar con **Agregar equipo**; borrar con **Borrar equipo**. Si un equipo se dio de baja, es mejor anotar su **último mes de uso** que borrarlo. |
| **Cuentas contables** | El catálogo completo del Manual de Cuentas. | Cambiar nombres; agregar una cuenta con código de la forma `6.1.21`; borrar una cuenta que no tenga gastos ni productos. |
| **Centros de costo** | Los cinco centros. | Cambiar el nombre y la descripción. El código y el tipo no se cambian porque el reparto depende de ellos. |
| **Parámetros** | La **capacidad normal** (socios, sesiones y productos de barra que cada área atiende en un mes normal) y la **tasa de cargas sociales** (porcentaje del salario que incluye cargas patronales, aguinaldo y vacaciones; hoy 30 %). | Cambiar los valores y hacer clic en **Guardar** o **Guardar tasa**. Conviene revisarlos una vez al año. La tasa nueva se aplica a cada persona cuando se guarda en Captura de datos → Personal. |

> **Cuidado con los equipos:** un cambio en el costo, la vida útil o las fechas de un equipo recalcula la depreciación de todos los meses, incluso de los cerrados. Hacelo solo para corregir un error justificado.

### 5.8 Controles y cierre

**Para qué sirve:** comprobar que un mes está completo y correcto, y cerrarlo.

Elegí el **Mes** arriba. La tabla de controles revisa, entre otras cosas:

- Que haya ventas registradas y que tengan precio.
- Que haya gastos.
- Que el personal tenga horas asignadas.
- Que haya conteo físico del inventario y que el inventario inicial sea el final del mes anterior.
- Que el consumo real de cada insumo sea parecido al que indican las recetas.
- Que los productos de la barra tengan receta.
- Que haya clientes activos.
- Que los estados cuadren entre sí.

Cada control tiene un resultado:

| Resultado | Qué significa |
|---|---|
| ✅ OK | Está correcto. |
| ⚠ Advertencia | Conviene revisarlo, pero no impide cerrar el mes. |
| ❌ Error | Hay que corregirlo antes de cerrar el mes. |

**Cerrar el mes:** si no hay errores, aparece el botón **Cerrar** con el nombre del mes. Al cerrarlo, sus ventas, gastos, personal, inventario y clientes activos ya no se pueden modificar.

**Reabrir el mes:** abrí **Reabrir el mes**, marcá la casilla de confirmación y hacé clic en **Reabrir mes**. Usalo solo para corregir un error; después volvé a cerrarlo.

Más abajo están:

- **Estado de todos los meses:** cuáles están cerrados y cuáles tienen errores o advertencias.
- **Bitácora de cambios:** cada cambio hecho en la aplicación, con fecha, hora, tabla y detalle. Se puede descargar en Excel.

Antes del primer cambio de cada día, la aplicación guarda sola una copia de la base de datos en `datos/respaldos`.

### 5.9 Reportes y respaldos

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
- **Respaldos existentes:** lista de las copias guardadas, incluidas las automáticas (terminan en `_auto`).

Para recuperar un respaldo en la computadora del gimnasio: cerrá la aplicación, copiá el archivo de respaldo a la carpeta `datos`, cambiale el nombre a `powerfit.db` (reemplazando el actual) y volvé a abrir la aplicación.

### 5.10 Manual de uso

Esta misma guía.

---

## 6. Cómo editar las tablas

Para registrar, usá los formularios de **Captura de datos**. Las tablas sirven para corregir: están en los recuadros **Ver y corregir…** de Captura de datos y en **Configuración**, y se editan como una hoja de cálculo:

- **Cambiar un dato:** hacé doble clic en la celda, escribí el valor nuevo y presioná Enter. En las columnas con lista (producto, cuenta, centro), elegí la opción.
- **Agregar una fila:** hacé clic en la fila vacía del final de la tabla (o en el **+** de la esquina superior derecha) y completala. En Productos, Equipos y Cuentas se agrega con el formulario **Agregar** que está debajo de la tabla.
- **Borrar una fila:** marcá la casilla a la izquierda de la fila y hacé clic en el ícono de basurero de la esquina superior derecha. En Productos, Equipos y Cuentas se borra con el recuadro **Borrar** que está debajo de la tabla.

Los cambios no se guardan hasta que hacés clic en **Guardar cambios**. Con **Descartar cambios** la tabla vuelve a como estaba.

Al guardar, la aplicación revisa todas las filas:

- Si todo está bien, guarda y muestra cuántas filas se agregaron, modificaron o borraron.
- Si alguna fila tiene un error, **no guarda nada** y dice qué fila y qué dato corregir. Corregilo y volvé a hacer clic en **Guardar cambios**.

Cada cambio guardado queda en la bitácora (sección 5.8).

---

## 7. Tareas frecuentes, paso a paso

**Empezar un mes nuevo**

1. Abrí **Captura de datos** y elegí en **Mes de trabajo** el mes marcado *(mes nuevo)*.
2. En **Preparar mes**, dejá marcadas las opciones y hacé clic en **Preparar mes**.
3. Revisá las pestañas **Personal** y **Gastos** y corregí lo que haya cambiado (por ejemplo, un aumento de salario o un recibo de luz distinto).

**Registrar una membresía o una sesión personal**

1. En **Captura de datos**, elegí el mes y abrí la pestaña **Ventas**.
2. En **Registrar una venta**, elegí *Membresía mensual* o *Sesión de entrenamiento personal*, la cantidad y la fecha.
3. Revisá el total y hacé clic en **Registrar venta**. Los clientes activos se actualizan solos.

**Registrar las ventas del día en la barra**

1. En la pestaña **Ventas**, en **Ventas del día en la barra**, elegí la fecha.
2. Anotá cuántos se vendieron de cada producto.
3. Hacé clic en **Registrar ventas de la barra**.

**Registrar un gasto**

1. En la pestaña **Gastos**, si el gasto aparece en **Gastos fijos pendientes** con el mismo monto, hacé clic en **Registrar igual**.
2. Si no, en **Registrar un gasto** elegí el tipo de gasto, escribí el monto y la fecha, y hacé clic en **Registrar gasto**. La cuenta y el área se asignan solas.

**Corregir una venta o un gasto**

1. Abrí **Ver y corregir las ventas del mes** (o **los gastos del mes**).
2. Cambiá el dato directamente en la celda, o borrá la fila si sobra.
3. Hacé clic en **Guardar cambios**.

**Registrar una compra de insumos**

1. En la pestaña **Inventario**, en **Registrar una compra**, elegí el insumo.
2. Escribí la cantidad comprada y el monto pagado sin IVA.
3. Hacé clic en **Registrar compra**.

**Hacer el conteo de fin de mes**

1. Contá lo que queda de cada insumo en la barra.
2. En la pestaña **Inventario**, en **Conteo de fin de mes**, anotá cada cantidad en **Quedan (conteo)** y la merma si se botó producto.
3. Hacé clic en **Guardar conteo** y revisá la tabla **Consumo del mes**: el consumo real debería parecerse al que indican las recetas.

**Cambiar un salario o las horas de una persona**

1. En la pestaña **Personal**, abrí el recuadro de la persona.
2. Cambiá el salario o las horas por área y hacé clic en **Guardar**. Las cargas sociales se recalculan solas.

**Agregar un batido nuevo**

1. En **Configuración → Productos y servicios**, abrí **Agregar producto o servicio**: tipo **Batido**, centro **02** y cuenta **4.2.01**.
2. En **Catálogo de insumos → Recetas**, elegí el batido y agregá cada ingrediente con su cantidad por porción.
3. Revisá su costo en **Costeo por servicio**.

**Cambiar un precio**

1. En **Configuración → Productos y servicios**, cambiá el precio en la tabla.
2. Hacé clic en **Guardar cambios**.

Las ventas ya registradas conservan el precio con que se hicieron.

**Registrar un equipo nuevo**

1. En **Configuración → Equipos**, abrí **Agregar equipo**.
2. Completá código, nombre, centro, fecha de inicio de uso, costo, valor residual y vida útil en meses.
3. Hacé clic en **Agregar**. Su depreciación se suma desde el mes de inicio de uso.

**Cerrar el mes**

1. Verificá que estén registradas todas las ventas, los gastos, el personal, las compras y el conteo final del inventario. El resumen de arriba en Captura de datos indica si quedan controles por corregir.
2. Abrí **Controles y cierre** y elegí el mes. Corregí todos los ❌ y revisá las ⚠.
3. Hacé clic en **Cerrar** (el botón tiene el nombre del mes).
4. En **Estado de costos** y **Estado de resultados**, elegí **Mes** y el mes cerrado, revisá las cifras y descargá los Excel.
5. En **Reportes y respaldos**, hacé clic en **Crear respaldo ahora**.

**Corregir un mes cerrado**

1. En **Controles y cierre**, elegí el mes y abrí **Reabrir el mes**.
2. Marcá la casilla de confirmación y hacé clic en **Reabrir mes**.
3. Hacé la corrección en **Captura de datos**.
4. Volvé a **Controles y cierre** y cerrá el mes de nuevo.

**Comparar períodos**

En **Estado de costos** o **Estado de resultados**, cambiá el período en la barra lateral (por ejemplo, de un mes a un trimestre). Los gráficos de tendencia muestran todos los meses para comparar.

---

## 8. Reglas para que los números sean correctos

- **Usá la fecha real** de cada venta o gasto. La fecha decide en qué mes aparece.
- **Registrá los montos sin IVA.** El sistema calcula costos, no impuestos.
- **Elegí bien el centro de costo.** Un gasto en el centro equivocado cambia el resultado de las áreas.
- **Usá las cuentas del Manual de Cuentas.** Cada cuenta tiene indicado su centro y su uso en el sistema.
- **Asigná las horas reales del personal** a cada centro. Las horas deciden cuánto del salario va a cada área.
- **Hacé el conteo físico** del inventario al final de cada mes. Sin conteo, el consumo de la barra no se puede calcular.
- **No borres productos con historial.** Si un producto deja de venderse, cambiale el nombre.
- **Usá la misma unidad** (gramos, mililitros, unidades) en el insumo, en la receta y en el inventario.
- **Cerrá cada mes** cuando sus controles estén correctos, y no lo reabras salvo para corregir un error.
- **Hacé un respaldo** al terminar cada mes.

---

## 9. Problemas comunes y cómo resolverlos

| Problema | Qué hacer |
|---|---|
| Registré una venta y no la veo en el estado. | Revisá que haya aparecido el mensaje verde de confirmación y que el filtro de período incluya la fecha de la venta. |
| Faltan los clientes activos del mes. | Se calculan con las membresías vendidas. Registrá las membresías del mes en la pestaña **Ventas**. |
| Al guardar aparece un error y no se guardó nada. | El mensaje indica la fila y el dato con problema. Corregilo y volvé a guardar. Si preferís empezar de nuevo, hacé clic en **Descartar cambios**. |
| No puedo modificar una tabla; aparece un candado. | El mes está cerrado. Reabrilo en **Controles y cierre** si hay que corregir algo. |
| No aparece el botón para cerrar el mes. | Hay al menos un control con ❌. Corregilo en **Captura de datos** y volvé a **Controles y cierre**. |
| El control de continuidad del inventario marca error. | El inventario inicial de algún insumo no coincide con el final del mes anterior. Corregí la cantidad inicial en **Inventario → Ver y corregir el inventario del mes**. |
| El consumo real de un insumo es muy distinto al de las recetas. | Revisá el conteo final, las compras y la merma. Si la receta cambió, actualizala en **Catálogo de insumos**. |
| Aparece "Este período no tiene ventas registradas". | El mes elegido no tiene ventas. Elegí otro mes o registrá sus ventas. |
| No puedo borrar un producto. | Tiene ventas o receta. Cambiale el nombre en lugar de borrarlo. |
| No puedo borrar un insumo. | Se usa en una receta. Quitalo primero de la receta. |
| No puedo borrar una cuenta. | Tiene gastos o productos asociados. |
| En la versión de internet desaparecieron datos que registré. | La versión de internet vuelve a los datos originales cuando se reinicia. Registrá la información en la versión de la computadora. |
| Al hacer doble clic en `Iniciar_PowerFit.bat` sale "No se encontró Python". | Instalá Python desde python.org y volvé a intentar. |
| La ventana negra dice que el puerto 8501 está en uso. | La aplicación ya está abierta. Entrá a `http://localhost:8501` en el navegador. |
| El navegador no se abrió solo. | Escribí `http://localhost:8501` en el navegador. |
