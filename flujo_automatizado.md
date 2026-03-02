# Flujo automatizado - Estado de Resultados y Balance (FOCOPA)

## Objetivo

Ejecutar un solo script en Python que genere un workbook comparativo con:

1. Estado de Resultados (`Detallado`, `Resumen`) validado contra balanza.
2. Flujo de Efectivo (`Flujo_Efectivo`) bajo reglas NIF B-2.
3. Balance General (`Balance General`) usando doble catalogo.
4. Hojas de control (`No_mapeadas`, `No_mapeadas_balance`).

## Entradas oficiales

- Balanzas separadas por anio:
  - `balances/FOCOPA/2025/`
  - `balances/FOCOPA/2024/`
- Patron de archivo: `Balanza <Empresa> <Mes> <Anio>.XLS`
- Catalogos:
  - P&L: `catalogo/catalogo_agrupaciones.json`
  - Balance nivel 1: `catalogo/etl_cuenta.json`
  - Balance nivel 2: `catalogo/segunda_configuracion_balance.json`

## Reglas de negocio vigentes

### 1) Base de calculo comun

- P&L y Balance usan las mismas balanzas de entrada.
- La base monetaria se calcula con la misma logica de `saldo_final` por cuenta.
- No se permite una ruta de ingesta distinta para Balance.

### 2) Estado de Resultados (cerrado)

- Mapeo por `Cta.mayor` contra `catalogo_agrupaciones` (`num_arreglo = 1`).
- `No_mapeadas` solo considera cuentas candidatas a P&L (prefijo 4/5/6).
- Modo `mensual`: usa `movimiento = HabPerInf - Debe per.informe`.
- Modo `acumulado`: usa `saldo_final` al mes objetivo.
- Estructura: Ingresos, Costo Fijo, Costo Variable, Costo Total, Utilidad Bruta, Gastos, Total Costo y Gastos, Utilidad Operativa, CIF, EBIT.

### 3) Balance General (en revision funcional)

- Balance no es vaciado crudo.
- Debe pasar por doble catalogo:
  1. `etl_cuenta.json` (cuenta contable -> agrupacion base).
  2. `segunda_configuracion_balance.json` (agrupacion base -> fila final y totales).
- La salida esperada usa columnas: `Cuenta`, `<Mes Anio actual>`, `<Mes Anio comparativo>`, `Diferencia`, `%`.
- `%` de variacion: `(actual - comparativo) / comparativo`; cuando comparativo es `0`, mostrar `-`.
- Estado actual: el Balance aun requiere calibracion de signos/naturaleza para cuadrar con plataforma.

## Flujo operativo actualizado

1. Validar carpetas de balanzas por anio y consistencia de nombre de archivo.
2. Cargar catalogos (P&L y Balance).
3. Leer balanzas hasta mes objetivo para actual y comparativo.
4. Normalizar columnas y tipos; quitar duplicados por llave contable.
5. Calcular `movimiento` y `saldo_final` encadenado por cuenta.
6. Construir P&L y Flujo de Efectivo.
7. Construir Balance con doble catalogo.
8. Exportar hojas:
   - `Detallado`
   - `Resumen`
   - `Flujo_Efectivo`
   - `No_mapeadas`
   - `Balance General`
   - `No_mapeadas_balance`
9. Aplicar formato ejecutivo y resaltado de totales.

## Control de cambios obligatorio

1. Todo ajuste de Balance debe iniciar en ticket (motivo, alcance, impacto).
2. Versionar catalogos de Balance (`etl_cuenta`, `segunda_configuracion_balance`).
3. Ejecutar regresion completa de Estado de Resultados antes de liberar.
4. Validar Balance contra plataforma con evidencia por fila clave.
5. Si no cuadra, rollback a catalogo anterior y documentar causa.

## Validaciones minimas por corrida

- P&L:
  - `Ingresos - Costo Total = Utilidad Bruta`
  - `Utilidad Bruta - Gastos = Resultado Operativo`
  - `Resultado Operativo + CIF = EBIT`
- Balance:
  - comparacion fila a fila contra referencia de plataforma
  - control de cuentas sin mapeo en `No_mapeadas_balance`
  - cuadre de `TOTAL DE PASIVO Y CAPITAL` segun definicion vigente

## Scripts y comando de referencia

- `generar_estado_resultados.py`
- `app_estado_resultados_gui.py`

```bash
.venv/bin/python generar_estado_resultados.py \
  --empresa FOCOPA \
  --anio-actual 2025 \
  --anio-comparativo 2024 \
  --mes-objetivo julio \
  --modo mensual \
  --balances-dir-actual balances/FOCOPA/2025 \
  --balances-dir-comparativo balances/FOCOPA/2024 \
  --balance-etl-path catalogo/etl_cuenta.json \
  --balance-config-path catalogo/segunda_configuracion_balance.json \
  --output Estado_Resultados_FOCOPA_Julio_2025_vs_2024_Mensual.xlsx
```
