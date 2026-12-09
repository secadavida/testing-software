# Contrato API Fase 0 — Propinas y división de cuenta

Fuentes: PDF Grupo 14 (RF-01–RF-18), Sesión 10 (convenciones HTTP), PRD Fase 0, `old-reference/src/propinas_api.py` (solo referencia). Congelado para Parte 2 (servidor) y Parte 3 (pruebas).

Base: `http://127.0.0.1:<puerto>`. Formato: JSON. `Content-Type: application/json; charset=utf-8` en toda respuesta con cuerpo.

## 1. Endpoints

| Método | Ruta | Acción | Éxito |
|---|---|---|---|
| POST | `/api/repartos/iguales` | Crear reparto en partes iguales | `201` + `Location: /api/repartos/{id}` |
| POST | `/api/repartos/consumo` | Crear reparto según consumo | `201` + `Location: /api/repartos/{id}` |
| GET | `/api/repartos` | Listar repartos (ordenados por `id`) | `200` |
| GET | `/api/repartos/{id}` | Obtener un reparto | `200` |
| DELETE | `/api/repartos/{id}` | Eliminar un reparto | `204` sin cuerpo |
| GET | `/api/stats` | Contador de cuentas repartidas | `200` |

Métodos permitidos por ruta (cabecera `Allow` en `405`): `iguales: POST`, `consumo: POST`, `colección: GET`, `reparto: GET, DELETE`, `stats: GET`.

## 2. Cuerpos

### 2.1 POST /api/repartos/iguales — petición

| Campo | Tipo | Límites |
|---|---|---|
| `cuenta` | número (int/float, no bool) | obligatorio, > 0 |
| `porcentaje` | número (int/float, no bool) | obligatorio, 0–50 ambos incluidos |
| `comensales` | entero (int, no bool) | obligatorio, 1–50 ambos incluidos |

### 2.2 POST /api/repartos/consumo — petición

| Campo | Tipo | Límites |
|---|---|---|
| `consumos` | lista de números (int/float, no bool) | obligatoria, 1–50 elementos, cada uno > 0 |
| `porcentaje` | número | obligatorio, 0–50 ambos incluidos |

### 2.3 Respuesta 201 (ambos POST)

- `iguales`: `{"id": int, "tipo": "iguales", "cuenta": número, "porcentaje": número, "propina": número, "total": número, "pagos": [número × comensales], "comensales": int}`.
- `consumo`: `{"id": int, "tipo": "consumo", "cuenta": número, "porcentaje": número, "propina": número, "total": número, "pagos": [número × n], "comensales": int (= len(consumos)), "consumos": [número]}`.
- `id`: entero asignado por el servidor, secuencial desde 1. Si el cliente envía `id` en el cuerpo, se ignora.
- Todos los valores de dinero con 2 decimales.

### 2.4 GET colección / uno / stats

- `GET /api/repartos` → `200` + lista `[...repartos...]` (vacía `[]` si no hay).
- `GET /api/repartos/{id}` → `200` + objeto reparto (según §2.3).
- `GET /api/stats` → `200` + `{"cuentas_repartidas": int >= 0}`.
- Cuerpo de error: `{"error": "mensaje"}`.

## 3. Reglas de validación por campo

- `cuenta`: debe ser número finito (no texto, no bool, no null); > 0. `0`, negativos, `"100"`, `true` → `400`.
- `consumos`: debe ser lista de 1–50 elementos; cada elemento número finito > 0. Lista vacía, > 50 elementos, o cualquier consumo ≤ 0 / no numérico → `400`.
- `comensales`: debe ser entero exacto (no float, no bool, no texto); 1–50. `0`, `51`, `3.0`, `"3"` → `400`.
- `porcentaje`: debe ser número finito; 0–50. Faltante, texto, `< 0`, `> 50` → `400`.
- Campo obligatorio ausente o cuerpo que no sea objeto JSON → `400`.
- Cuerpo que no sea JSON válido (sintaxis rota, vacío ilegible, codificación inválida) → `400` con `{"error": "El cuerpo no es JSON válido."}`. Un POST rechazado no crea recursos.

## 4. Reglas de cálculo y redondeo (RF-10–15)

1. `propina = redondeo2(cuenta × porcentaje / 100)` (RF-10).
2. `total = redondeo2(cuenta + propina)`.
3. Reparto igual (RF-11): cada pago = `redondeo2(total / comensales)`.
4. Reparto por consumo (RF-12–13): `cuenta = redondeo2(suma(consumos))`; cada pago = `redondeo2(consumo_i × (1 + porcentaje/100))`.
5. `redondeo2` = redondeo a 2 decimales (RF-14).
6. Ajuste (RF-15): si `suma(pagos) ≠ total` por redondeo, la diferencia (`total − suma`, ya redondeada a 2 decimales) se suma al pago del primer comensal. Solo el primero cambia; `suma(pagos) == total` siempre al final.

### Ejemplo reparto igual

Entrada: `{"cuenta": 100, "porcentaje": 10, "comensales": 3}` → `propina = 10.00`, `total = 110.00`, `110/3 = 36.666… → 36.67` cada uno, suma `110.01`, diferencia `−0.01` al primero → `pagos = [36.66, 36.67, 36.67]`, suma `110.00`.

### Ejemplo reparto por consumo

Entrada: `{"consumos": [33.33, 33.33, 33.34], "porcentaje": 10}` → `cuenta = 100.00`, `propina = 10.00`, `total = 110.00`; pagos sin ajustar `[36.66, 36.66, 36.67]`, suma `109.99`, diferencia `+0.01` al primero → `pagos = [36.67, 36.66, 36.67]`, suma `110.00`.

## 5. Códigos de estado y cabeceras

| Código | Cuándo | Cabeceras |
|---|---|---|
| `200` | GET exitoso | `Content-Type: application/json; charset=utf-8` |
| `201` | POST crea reparto | `Content-Type` + `Location: /api/repartos/{id}` |
| `204` | DELETE exitoso | Sin cuerpo, sin `Content-Type` |
| `400` | Validación fallida o JSON malformado | `Content-Type` + `{"error": …}` |
| `404` | Ruta desconocida o `id` inexistente | `Content-Type` + `{"error": …}` |
| `405` | Método no permitido en ruta conocida | `Content-Type` + `{"error": …}` + `Allow` (ver §1) |

## 6. Casos de error

- `400` validación: p. ej. `{"cuenta": -5, …}`, `{"comensales": 0}`, `{"comensales": 51}`, `{"porcentaje": 60}`, `{"consumos": []}`, consumo `0`, campo ausente, tipo inválido (`"100"`, `true`). No crea recurso; GET posterior muestra estado sin cambios.
- `400` JSON malformado: p. ej. enviar `{cuenta: 100` como bytes. Respuesta `{"error": "El cuerpo no es JSON válido."}`; no crea recurso.
- `404`: `GET /api/repartos/999` (inexistente) → `{"error": "Reparto no encontrado."}`; `DELETE /api/repartos/999` igual; `GET /ruta-inexistente` → `{"error": "Ruta no encontrada."}`.
- `405` + `Allow`: p. ej. `PATCH /api/repartos/1` → `405`, `Allow: GET, DELETE`; `GET /api/repartos/iguales` → `405`, `Allow: POST`; `PUT`/`PATCH` no implementados en ninguna ruta.
