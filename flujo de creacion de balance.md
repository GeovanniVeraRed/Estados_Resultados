# Flujo de creacion de Balance (vision de negocio)

## Objetivo

Explicar, en lenguaje financiero y operativo, como se arma el Balance mensual comparativo para que Contabilidad y Finanzas puedan validarlo sin depender del detalle tecnico.

## Que se toma como base

1. Se usan las mismas balanzas que ya alimentan Estado de Resultados.
2. Se comparan dos periodos del mismo mes (por ejemplo julio 2025 vs julio 2024).
3. Se usa un catalogo de clasificacion en dos etapas:
   - Catalogo 1: clasifica cuentas contables a rubros base.
   - Catalogo 2: organiza rubros, subtotales y totales del Balance final.

## Flujo paso a paso (como lo haria Finanzas)

### Paso 1. Confirmar insumos del mes

- Se valida que esten cargadas las balanzas del anio actual y comparativo.
- Se confirma que cada archivo este en su carpeta correcta de anio.
- Se define el mes de corte a reportar.

**Resultado esperado:** insumo listo y confiable para comparar periodos.

### Paso 2. Tomar movimientos del mes

- Para cada cuenta se identifica el movimiento neto del mes (cargo contra abono).
- Ese movimiento es la base del Balance mensual comparativo en esta version.

**Resultado esperado:** cada cuenta tiene un valor mensual comparable entre anios.

### Paso 3. Clasificar cuentas al primer nivel de rubros

- Cada cuenta contable se asigna a un rubro financiero base, por ejemplo:
  - Caja, Bancos e Inversiones
  - Cuentas por Cobrar
  - Impuestos por Pagar
  - Capital Social
- Si una cuenta no tiene clasificacion valida, se manda a hoja de auditoria para revision.

**Resultado esperado:** todas las cuentas relevantes quedan en un rubro base de Balance.

### Paso 4. Configurar estructura final del Balance

- Con el segundo catalogo se define el orden y la jerarquia de presentacion:
  - Rubros base
  - Subtotales (ejemplo: Total Activo Circulante)
  - Totales mayores (ejemplo: Total Activo, Total Pasivo, Total de Pasivo y Capital)
- Aqui tambien se define como se agrupan y presentan los signos por bloque.

**Resultado esperado:** estructura financiera lista para presentacion ejecutiva.

### Paso 5. Consolidar cifras por rubro y por total

- Se suman los movimientos de cuentas segun su rubro base.
- Se calculan subtotales y totales segun la configuracion del catalogo 2.
- Se conserva el orden exacto del reporte esperado por negocio.

**Resultado esperado:** Balance consolidado para ambos periodos.

### Paso 6. Armar comparativo

Se construyen las columnas finales:

- `Cuenta`
- `Mes Anio actual`
- `Mes Anio comparativo`
- `Diferencia = actual - comparativo`
- `% variacion = Diferencia / comparativo`

Si el comparativo es cero, el porcentaje se muestra como `-`.

**Resultado esperado:** tabla lista para analisis de variaciones.

### Paso 7. Emitir auditoria de cuentas no clasificadas

- Se genera hoja `No_mapeadas_balance` con cuentas sin clasificacion.
- Esta hoja sirve para mantenimiento de catalogos y control de calidad.

**Resultado esperado:** trazabilidad completa de lo que entra y lo que queda pendiente de catalogar.

### Paso 8. Validacion financiera antes de liberar

Validaciones recomendadas con el encargado:

1. Revisar rubros sensibles:
   - Caja, Bancos e Inversiones
   - Inversiones en Acciones
   - Cuentas por Pagar
   - Impuestos por Pagar
2. Confirmar que subtotales y totales sigan la jerarquia definida.
3. Confirmar que diferencias contra plataforma sean nulas o solo por redondeo.

**Resultado esperado:** Balance aprobado por negocio para uso operativo.

## Que decide Contabilidad/Finanzas en este flujo

1. A que rubro debe pertenecer cada cuenta contable cuando hay ambiguedad.
2. Como se presenta cada subtotal y total en el Balance final.
3. Que reglas de signo y naturaleza se aplican por rubro.
4. Que variaciones se aceptan como redondeo y cuales se consideran error.

## Salidas finales para el usuario de negocio

1. Hoja `Balance General` lista para analisis.
2. Hoja `No_mapeadas_balance` para depuracion de catalogo.
3. Evidencia de comparacion contra plataforma para aprobacion.
