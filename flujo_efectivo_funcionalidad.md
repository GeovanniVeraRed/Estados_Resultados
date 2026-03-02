# Funcionalidad: Flujo de Efectivo (NIF B-2)

## Objetivo

Generar un reporte de flujo de efectivo por metodo directo con base en reglas NIF B-2 y publicarlo dentro del workbook principal de Estado de Resultados.

## Scripts relacionados

- `generar_flujo_efectivo.py` (standalone)
- `generar_estado_resultados.py` (integrado en hoja `Flujo_Efectivo`)

## Entradas

- Carpeta de balanzas: `balances/` (o `Balances/`)
- Patron de archivo: `Balanza <Empresa> <Mes> <Anio>.XLS`
- Campos usados:
  - `Soc.`
  - `Cta.mayor`
  - `Texto explicativo`
  - `Arrastre de saldos`
  - `Debe per.informe`
  - `HabPerInf`
  - `Saldo acumulado`

## Reglas operativas aplicadas

- Cobros por colegiaturas y servicios: suma absoluta de ingresos devengados.
- Ajuste por Cuentas por Cobrar: resta variacion de activo.
- Intereses cobrados: suma absoluta del ingreso por intereses.
- Pagos de nomina y asimilados: suma absoluta con signo negativo.
- Pagos de seguridad social y prestaciones: suma absoluta con signo negativo.
- Pagos a proveedores y otros gastos: suma absoluta con signo negativo.
- Ajuste por Cuentas por Pagar: suma variacion del pasivo.
- Ajustes fiscales (impuestos por pagar / a favor): variaciones segun naturaleza.
- Inversiones en acciones: variacion con signo de salida en incremento.
- Aportaciones de capital: variacion de capital social.
- Comprobacion de efectivo inicial/final con diferencia de cuadre.

## Reglas de control actualizadas

1. El Flujo se calcula con la misma base de balanza que P&L y Balance.
2. Cualquier cambio en catalogos de Balance requiere regresion de `Flujo_Efectivo`.
3. Si cambian criterios contables, primero se actualiza la matriz `matriz_reglas_negocio_flujo_efectivo.md` y despues el codigo.
4. En corrida comparativa, validar que los archivos de cada anio esten en su carpeta correcta antes de ejecutar.

## Salida

Archivo Excel con hoja:

- `Flujo_Efectivo`

Incluye categorias:

1. Operacion
2. Inversion
3. Financiamiento
4. Comprobacion

## Comando de ejemplo

```bash
.venv/bin/python generar_flujo_efectivo.py \
  --empresa FOCOPA \
  --anio 2025 \
  --mes julio \
  --balances-dir balances \
  --output Flujo_Efectivo_FOCOPA_Julio_2025.xlsx
```

## Estado de calibracion

- Flujo de Efectivo: funcional y documentado para metodo directo.
- Estado de Resultados: validado en corrida julio 2025 vs julio 2024.
- Balance General: en revision de negocio por diferencias contra plataforma; esta revision no invalida la matriz de Flujo pero si obliga a controlar cambios con mayor rigor.
