# Power Fit · Sistema de Costos

Sistema de contabilidad y control de costos para **Power Fit**, centro de entrenamiento funcional en Heredia, Costa Rica.
**Aplicación en línea:** https://powerfit.streamlit.app/

Proyecto del curso CP-460 *Selección, Diseño e Implementación de un Sistema de Contabilidad de Costos* (Universidad Fidélitas, 2026).

## Qué hace

- Registra ventas, gastos, personal, activos, inventario y recetas por centro de costo y cuenta contable.
- Costea cada servicio y producto por **órdenes específicas**: materiales directos + mano de obra directa + costos indirectos aplicados con tasa predeterminada sobre capacidad normal.
- Reparte cada mes el costo de Administración y Marketing a los centros productivos según sus ingresos.
- Genera el estado de costos del servicio prestado, el estado de resultados y el estado por centro de costo, con filtro de período y descarga en Excel con formato oficial.
- La captura se hace con formularios guiados: el usuario registra ventas, gastos, compras y conteos, y la aplicación calcula precios, cuentas, cargas sociales, consumo y clientes activos.
- Toda la información se edita desde la aplicación. Cada cambio se valida y se guarda completo o no se guarda; los meses se revisan con controles y se cierran para protegerlos; cada cambio queda en una bitácora y la base se respalda sola cada día.

Base normativa: NIC 2 (inventarios), NIC 16 (depreciación), NIC 19 (beneficios a empleados) y NIIF 15 (ingresos).

## Manual de uso

El [Manual de uso](MANUAL_DE_USO.md) explica cada sección y las tareas frecuentes, paso a paso. También se puede leer dentro de la aplicación, en la sección **Manual de uso**.

## Datos

Noviembre de 2026 corresponde a datos del gimnasio. Julio a octubre de 2026 son proyecciones basadas en la estructura de costos de noviembre.

## Ejecutar en una computadora

Requiere Python 3.11 o superior.

- **Windows:** doble clic en `Iniciar_PowerFit.bat`.
- **Manual:**
  ```
  pip install -r requirements.txt
  streamlit run app/Inicio.py
  ```

## Estructura

| Ruta | Contenido |
|---|---|
| `app/Inicio.py` | Portada de la aplicación |
| `app/pages/` | Estado de costos, estado de resultados, costeo, captura de datos, catálogo de insumos, configuración, controles y cierre, reportes y manual de uso |
| `app/motor_costos.py` | Motor de cálculo de costos y estados |
| `app/reportes_excel.py` | Estados en Excel con formato de presentación |
| `app/edicion.py` | Edición de tablas con validación, bloqueo de meses cerrados, bitácora y respaldo automático |
| `app/captura.py` | Cálculos automáticos de la captura: precios, clasificación de gastos, cargas sociales, inventario y clientes activos |
| `app/operacion.py` | Controles del mes, cierre, reapertura y preparación de un mes nuevo |
| `app/catalogo_cuentas.py` | Catálogo de cuentas del Manual de Cuentas |
| `app/db.py` | Esquema de la base de datos SQLite |
| `datos/powerfit.db` | Base de datos |
| `app/seed_noviembre.py`, `app/seed_ejemplo.py` | Carga de datos de noviembre y proyecciones |
