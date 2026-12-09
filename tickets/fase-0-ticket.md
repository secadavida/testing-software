# Ticket FASE-0 — Contrato API congelado

## Objetivo
Congelar la interfaz que respetarán Parte 2 (servidor) y Parte 3 (pruebas).

## Entradas (leer)
- `docs/Grupo_14-propinas-y-division-de-cuenta.pdf` (RF-01–RF-18)
- `docs/Sesion10_testing_de_apis.ipynb` (convenciones: `201 + Location`, `400/404/405 + Allow`)
- `PRD.md` (Fase 0)
- `old-reference/src/propinas_api.py` (borrador previo, solo como referencia)

## Salida esperada
- Crear `docs/Contrato_API_Fase0.md` con: rutas y métodos, cuerpos de
  petición/respuesta con tipos y límites, códigos de estado y cabeceras
  (`Location`, `Allow`, `Content-Type`), reglas de validación por campo
  (cuenta/consumo > 0, comensales entero 1–50, porcentaje 0–50), reglas de
  redondeo RF-14–15 con 1 ejemplo numérico por tipo de reparto, y casos de
  error (`400` validación, `400` JSON malformado, `404`, `405`).
- Sin código, solo el contrato. En español, conciso.

## Aceptación
- Cubre los 6 endpoints del PRD y todos los errores listados.
- Los ejemplos numéricos son coherentes con redondeo a 2 decimales.
