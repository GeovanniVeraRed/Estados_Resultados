# Flujo detallado de automatizacion - Estado de Resultados, Flujo y Balance (FOCOPA)

## 1) Objetivo

Definir el flujo operativo completo para generar un solo Excel comparativo con:

1. `Detallado` (P&L por cuenta).
2. `Resumen` (P&L ejecutivo).
3. `Flujo_Efectivo` (metodo directo NIF B-2).
4. `Balance General` (doble catalogo).
5. `No_mapeadas` y `No_mapeadas_balance` (auditoria de mapeo).

## 2) Insumos de entrada

### 2.1 Balanzas

- Rutas separadas por anio:
  - `balances/FOCOPA/2025`
  - `balances/FOCOPA/2024`
- Archivo esperado: `Balanza FOCOPA <Mes> <Anio>.XLS`
- Campos relevantes:
  - `Soc.`
  - `Cta.mayor`
  - `Texto explicativo`
  - `Mon`
  - `Arrastre de saldos`
  - `Debe per.informe`
  - `HabPerInf`
  - `Saldo acumulado`

### 2.2 Catalogos

- Estado de Resultados:
  - `catalogo/catalogo_agrupaciones.json`
- Balance (doble nivel):
  - `catalogo/etl_cuenta.json`
  - `catalogo/segunda_configuracion_balance.json`

## 3) Reglas de negocio (vigentes)

### 3.1 Regla base comun

- P&L, Flujo y Balance usan el mismo origen de balanza.
- No se permite logica de ingesta paralela para Balance.

### 3.2 Calculo base por cuenta

- `movimiento = HabPerInf - Debe per.informe`
- Enero:
  - `saldo_final = Arrastre de saldos + movimiento`
- Febrero en adelante:
  - `saldo_final_mes = saldo_final_mes_anterior + movimiento`

### 3.3 Estado de Resultados

- Mapeo por `Cta.mayor` contra `catalogo_agrupaciones` (`num_arreglo = 1`).
- Grupos base: `INGRESOS`, `COSTO FIJO`, `COSTO VARIABLE`, `GASTOS`, `COSTO INTEGRAL DEL FINANCIAMIENTO`.
- Derivados:
  - `COSTO TOTAL = COSTO FIJO + COSTO VARIABLE`
  - `UTILIDAD BRUTA = INGRESOS - COSTO TOTAL`
  - `RESULTADO OPERATIVO = UTILIDAD BRUTA - GASTOS`
  - `RESULTADO EBIT = RESULTADO OPERATIVO + CIF`
- `No_mapeadas` solo para cuentas P&L (prefijo 4/5/6).

### 3.4 Balance General

- No es vaciado de balanza.
- Nivel 1:
  - `Cta.mayor` + `Texto explicativo` contra `etl_cuenta`.
- Nivel 2:
  - configuracion final y jerarquia en `segunda_configuracion_balance`.
- Salida esperada:
  - `Cuenta`, `Mes actual`, `Mes comparativo`, `Diferencia`, `%`.
- `% variacion`:
  - `(actual - comparativo) / comparativo`
  - si `comparativo = 0`, mostrar `-`.
- `No_mapeadas_balance` contiene cuentas de balance no clasificadas en `etl_cuenta`.

### 3.5 Flujo de Efectivo

- Metodo directo con base en matriz NIF B-2 del proyecto.
- Rubros operativos calculados con combinacion de:
  - resultados del mes
  - variaciones de balance (activo/pasivo/capital)

## 4) Flujo end-to-end (paso a paso)

1. Validar parametros (`empresa`, anios, mes objetivo, modo, rutas).
2. Verificar consistencia de archivos por anio (nombre vs carpeta).
3. Leer catalogos.
4. Cargar balanzas hasta mes objetivo para ambos anios.
5. Normalizar columnas y tipos numericos.
6. Quitar duplicados por llave contable dentro de cada archivo.
7. Calcular `movimiento` y `saldo_final` encadenado.
8. Construir P&L (`Detallado` y `Resumen`).
9. Construir Flujo de Efectivo (`Flujo_Efectivo`).
10. Construir Balance (`Balance General`) con doble catalogo.
11. Generar hojas de auditoria (`No_mapeadas`, `No_mapeadas_balance`).
12. Aplicar formato y guardar workbook.

## 5) Controles de calidad y validaciones

### 5.1 Estado de Resultados (obligatorio)

1. `Ingresos - Costo Total = Utilidad Bruta`.
2. `Utilidad Bruta - Gastos = Resultado Operativo`.
3. `Resultado Operativo + CIF = EBIT`.
4. Cuentas no mapeadas excluidas del P&L.

### 5.2 Balance (obligatorio)

1. Comparacion fila a fila contra referencia de plataforma.
2. Validar orden de filas por segundo catalogo.
3. Revisar colisiones de mapeo en `etl_cuenta` (misma cuenta, distinta agrupacion).
4. Revisar signos y naturaleza de rubros antes de liberar.

### 5.3 Datos de entrada (obligatorio)

1. No mezclar archivos de 2024 en carpeta 2025 ni viceversa.
2. Registrar cualquier correccion de carpeta como cambio de configuracion.

## 6) Control de cambios (obligatorio)

1. Crear ticket de cambio con alcance y evidencia esperada.
2. Versionar catalogos de Balance y P&L cuando apliquen cambios.
3. Ejecutar regresion completa de P&L antes de validar Balance.
4. Adjuntar comparativo contra plataforma en la aprobacion.
5. Si hay descuadre, rollback a catalogo previo y documentar causa raiz.

## 7) Criterios de aceptacion

1. P&L cuadra con detalle contable esperado.
2. Balance cuadra con plataforma para el mes objetivo.
3. Cuentas no mapeadas visibles en sus hojas de auditoria.
4. Workbook contiene todas las hojas requeridas.

## 8) Comando de ejecucion de referencia

```bash
.venv/bin/python generar_estado_resultados.py \
  --empresa FOCOPA \
  --anio-actual 2025 \
  --anio-comparativo 2024 \
  --mes-objetivo julio \
  --modo mensual \
  --balances-dir-actual balances/FOCOPA/2025 \
  --balances-dir-comparativo balances/FOCOPA/2024 \
  --catalog-path catalogo/catalogo_agrupaciones.json \
  --balance-etl-path catalogo/etl_cuenta.json \
  --balance-config-path catalogo/segunda_configuracion_balance.json \
  --output Estado_Resultados_FOCOPA_Julio_2025_vs_2024_Mensual.xlsx
```
