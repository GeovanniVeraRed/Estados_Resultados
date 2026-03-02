# Plantilla de revision manual del Balance

## Objetivo

Contar con una guia de trabajo para que Contabilidad y Finanzas validen manualmente que el Balance es correcto, con trazabilidad completa desde cuenta contable (hija) hasta rubro y total (padre).

## Documentos de apoyo

1. `catalogo/trazabilidad_cuentas_balance.csv`
2. `catalogo/etl_cuenta.json`
3. `catalogo/segunda_configuracion_balance.json`
4. Hoja `Balance General` del reporte generado.
5. Hoja `No_mapeadas_balance` del reporte generado.

## Alcance de la revision

- Validar rubros de Balance del mes actual vs comparativo.
- Confirmar jerarquia de cuentas hija -> cuenta padre.
- Confirmar que subtotales y totales cierran correctamente.
- Detectar errores de clasificacion, signo o cuentas sin mapear.

## Fase 1. Validacion de insumos

### Check 1. Integridad de balanzas

- [ ] Se recibieron balanzas del mes actual y comparativo.
- [ ] Cada archivo esta en su carpeta de anio correcto.
- [ ] Se valida que correspondan a la misma unidad de negocio.

### Check 2. Integridad de catalogos

- [ ] `etl_cuenta` esta actualizado y aprobado por negocio.
- [ ] `segunda_configuracion_balance` esta actualizado y aprobado por negocio.
- [ ] Existe version/fecha de control de cambio de ambos catalogos.

## Fase 2. Trazabilidad cuenta hija -> cuenta padre

Usar `catalogo/trazabilidad_cuentas_balance.csv`.

### Check 3. Mapeo de cuentas relevantes

Para cada cuenta material (alta variacion o alto monto):

- [ ] Identificar `Cuenta_hija` y `Nombre_cuenta_hija`.
- [ ] Validar `Rubro_hijo_etl` asignado.
- [ ] Validar `Cuenta_padre_inmediata`.
- [ ] Revisar `Ruta_jerarquica` completa.

### Check 4. Conflictos de mapeo

- [ ] Filtrar `Conflicto_mapeo_etl = SI`.
- [ ] Revisar con Contabilidad el rubro correcto.
- [ ] Dejar minuta de decision y actualizar catalogo si aplica.

## Fase 3. Revision de rubros criticos

Revisar siempre estos rubros:

1. Caja, Bancos e Inversiones
2. Inversiones en Acciones
3. Cuentas por Pagar
4. Impuestos por Pagar
5. Capital Social
6. Resultado de Ejercicios Anteriores

### Check 5. Consistencia de clasificacion

- [ ] Cada cuenta material cae en el rubro esperado por negocio.
- [ ] No hay cuentas de inversiones mezcladas en caja/bancos (ni viceversa).
- [ ] No hay cuentas fiscales clasificadas como cuentas por pagar operativas.

## Fase 4. Cuadres de jerarquia

Validar matematicamente en la hoja `Balance General`:

- [ ] `TOTAL ACTIVO CIRCULANTE = suma de sus rubros hijos`.
- [ ] `TOTAL ACTIVO FIJO = suma de sus rubros hijos`.
- [ ] `TOTAL ACTIVO = ACTIVO CIRCULANTE + ACTIVO FIJO + OTROS ACTIVOS`.
- [ ] `TOTAL PASIVO = PASIVO CORTO PLAZO + PASIVO LARGO PLAZO`.
- [ ] `TOTAL DE PASIVO Y CAPITAL = TOTAL PASIVO + TOTAL CAPITAL`.

Si hay diferencias, clasificar la causa:

- [ ] Redondeo
- [ ] Mapeo de cuenta
- [ ] Signo/naturaleza
- [ ] Cuenta no mapeada

## Fase 5. Validacion de variaciones

Para cada rubro material:

- [ ] Revisar `Diferencia = Actual - Comparativo`.
- [ ] Revisar `% variacion`.
- [ ] Pedir explicacion financiera cuando la variacion sea material.

Sugerencia de umbral de materialidad (ajustable por negocio):

- Variacion absoluta > 50,000 MXN, o
- Variacion relativa > 20%.

## Fase 6. Revision de no mapeadas

- [ ] Abrir hoja `No_mapeadas_balance`.
- [ ] Verificar si hay cuentas con impacto material.
- [ ] Si hay impacto material, no cerrar revision hasta mapearlas.
- [ ] Documentar altas/cambios en catalogo.

## Formato de evidencia (llenado manual)

### Resumen de revision

- Empresa / Unidad: __________________________
- Mes actual: ________________________________
- Mes comparativo: ___________________________
- Responsable revision: ______________________
- Fecha: ____________________________________

### Hallazgos

1. __________________________________________
2. __________________________________________
3. __________________________________________

### Ajustes solicitados a catalogo

1. Cuenta: ___________ | Cambio: ____________________________
2. Cuenta: ___________ | Cambio: ____________________________
3. Cuenta: ___________ | Cambio: ____________________________

### Dictamen

- [ ] Aprobado sin cambios
- [ ] Aprobado con ajustes menores
- [ ] No aprobado (requiere reproceso)

Firma Contabilidad: ____________________

Firma Finanzas: ________________________

## Nota operativa

Esta plantilla valida consistencia financiera y trazabilidad contable. La comparacion con plataforma es un control adicional, no el unico criterio de aprobacion.
