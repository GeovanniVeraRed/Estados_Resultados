# Matriz de reglas de negocio - Flujo de Efectivo (NIF B-2)

| Categoría NIF B-2 | Rubro en Flujo de Efectivo | Origen de Datos (Vista) | Campo exacto en el Sistema (CIMA_DWH) | Naturaleza Contable | Regla de Cálculo y Signo (Base Flujo) | Justificación Financiera |
|---|---|---|---|---|---|---|
| 1. Operación | Cobros por colegiaturas y servicios | estadoresultado | Ingresos por servicios profesionales | Resultados (Ingreso) | (+) Tomar el valor absoluto del ingreso devengado en el mes. | Representa el total facturado/devengado a favor de la universidad. |
| 1. Operación | Cobros por colegiaturas y servicios | balancegeneral | Cuentas por Cobrar | Balance (Activo) | (-) Restar la variación del mes (Saldo Final - Saldo Inicial). | Si la cuenta por cobrar aumentó, significa que no todo el ingreso se cobró (resta efectivo). Si disminuyó, cobramos de más (suma efectivo). |
| 1. Operación | Intereses cobrados | estadoresultado | Intereses ganados en inversiones financ | Resultados (Ingreso) | (+) Tomar el valor absoluto del ingreso en el mes. | Entrada directa de efectivo por rendimientos bancarios. |
| 1. Operación | Pagos de nómina y asimilados | estadoresultado | Sueldos directos / indirectos, Aguinaldo directos / indirectos, Prima vacacional directos / indirectos, Honorarios asimilables | Resultados (Gasto) | (-) Sumar el valor absoluto de los gastos y presentarlo con signo negativo (Salida). | Total de gasto devengado por la plantilla laboral. |
| 1. Operación | Pagos de seguridad social y prestaciones | estadoresultado | Cuotas de seguridad social (dir/ind), Aportaciones para el retiro (dir/ind), Aportaciones para vivienda (dir/ind), Impuestos sobre nómina (dir/ind), Fondo de ahorro (dir/ind), Previsión social (dir/ind), Seguros al personal | Resultados (Gasto) | (-) Sumar el valor absoluto de los gastos y presentarlo con signo negativo (Salida). | Salida de efectivo por obligaciones patronales y prestaciones asociadas a la nómina. |
| 1. Operación | Pagos a proveedores y otros gastos | estadoresultado | Servicios profesionales, Gastos de producción, Comisiones bancarias, Comisiones sobre ventas | Resultados (Gasto) | (-) Sumar el valor absoluto de los gastos devengados. | Base del gasto operativo antes de evaluar si se quedó a deber o se pagó. |
| 1. Operación | Pagos a proveedores y otros gastos | balancegeneral | Cuentas por Pagar | Balance (Pasivo) | (+) Sumar la variación del mes (Saldo Final - Saldo Inicial) contra el gasto. | Si el pasivo aumentó, retuvimos efectivo (disminuye la salida). Si el pasivo bajó, pagamos deudas anteriores (aumenta la salida). |
| 1. Operación | Pago de impuestos | balancegeneral | Impuestos por Pagar | Balance (Pasivo) | (+) Sumar la variación del mes (Saldo Final - Saldo Inicial). | Un incremento en impuestos por pagar es una "fuente" temporal de efectivo (dinero que no salió este mes). |
| 1. Operación | Pago de impuestos | balancegeneral | Impuestos a Favor | Balance (Activo) | (-) Restar la variación del mes (Saldo Final - Saldo Inicial). | Un incremento en impuestos a favor (pagos provisionales, retenciones) representa una salida de efectivo. |
| 1. Operación | Partidas excluidas (Virtuales) | Ambas vistas | Depreciaciones, Amortizaciones, Ajustes menores | Resultados y Balance | (0) No se incluyen en el query. | La NIF B-2 exige que las partidas que no involucran efectivo real sean eliminadas en el método directo. |
| 2. Inversión | Inversiones en Acciones | balancegeneral | Inversiones en Acciones | Balance (Activo) | (-) Restar la variación del mes (Saldo Final - Saldo Inicial). | Un incremento en el activo representa una salida de efectivo para adquirir más inversiones. |
| 3. Financiamiento | Aportaciones de Capital | balancegeneral | Capital Social | Balance (Capital) | (+) Sumar la variación del mes (Saldo Final - Saldo Inicial). | Un incremento en el capital social representa entrada de dinero por parte de los socios/accionistas. |
| 4. Comprobación | Efectivo al inicio del periodo | balancegeneral | Caja, Bancos e Inversiones | Balance (Activo) | (=) Tomar la columna saldoinicialbal del periodo consultado. | Base de efectivo inicial para cuadrar el flujo. |
| 4. Comprobación | Efectivo al final del periodo | balancegeneral | Caja, Bancos e Inversiones | Balance (Activo) | (=) Tomar la columna saldofinalbal del periodo consultado. | Meta de cuadre. La suma del Flujo Neto + Saldo Inicial debe dar exactamente este número. |

## Nota de uso

- Esta matriz es la fuente funcional para la hoja `Flujo_Efectivo` integrada en el archivo final de Estado de Resultados.
- Si cambia un criterio contable o de mapeo, se debe actualizar primero esta matriz y después el script.

## Reglas transversales de control (actualizadas)

1. La base de balanzas para Flujo, P&L y Balance debe ser la misma corrida y mismo mes objetivo.
2. Antes de ejecutar, validar que no existan archivos de 2024 dentro de carpeta 2025 ni viceversa.
3. Si se actualiza cualquier catalogo de Balance o P&L, correr regresion de `Flujo_Efectivo` para confirmar que no cambian rubros de forma no intencional.
4. Si un rubro de Flujo depende de una cuenta no mapeada en Balance, no se altera esta matriz: el ajuste se documenta en la hoja de auditoria correspondiente.

## Estado de revision

- Estado de Resultados: validado para julio 2025 vs julio 2024.
- Balance General: en revision funcional por diferencias contra plataforma; no usar como referencia final hasta cerrar calibracion de naturaleza y signos.
