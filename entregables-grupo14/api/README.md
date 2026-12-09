# API de Propinas y división de cuenta (Grupo 14)

API HTTP/JSON que expone la lógica de negocio del proyecto 14 (RF-03 a RF-18). Sigue la estructura de la guía de la Sesión 10: solo biblioteca estándar de Python (`http.server`, `json`, `unittest`, `urllib`), sin instalar nada.

## Archivos

| Archivo | Para qué sirve |
|---|---|
| `servidor_propinas.py` | La API (lógica de cálculo + servidor) |
| `openapi.yaml` | Contrato OpenAPI 3.1 |
| `test_api_propinas.py` | Suite de 84 pruebas automatizadas (`unittest`) |
| `analisis_de_mutantes.py` | Introduce 28 defectos a propósito y comprueba que la suite los detecta |

## Cómo ejecutar (PowerShell, desde esta carpeta)

```powershell
python servidor_propinas.py
```

```powershell
python -m unittest test_api_propinas -v
```

```powershell
python analisis_de_mutantes.py
```

Las pruebas arrancan su propio servidor en un puerto libre, así que no hace falta tener la API encendida.

## Especificación

| Método | Ruta | Qué hace | Respuestas |
|---|---|---|---|
| GET | `/propinas/opciones` | Porcentajes (0, 10, 15, 20), rango personalizado (0–50) y rango de comensales (1–50) | 200 |
| POST | `/repartos/iguales` | Reparte en partes iguales | 201 + `Location`, 400, 413 |
| POST | `/repartos/consumo` | Reparte según el consumo de cada comensal | 201 + `Location`, 400, 413 |
| GET | `/repartos` | Repartos de la sesión | 200 |
| GET | `/repartos/{id}` | Un reparto | 200, 404 |
| GET | `/sesion` | Cuántas cuentas se repartieron | 200 |
| DELETE | `/sesion` | Inicia una sesión nueva | 204 |

Cualquier otro método en una ruta conocida responde **405** con la cabecera `Allow`. Una ruta desconocida responde **404**. Los errores siempre tienen la forma `{"error": "...", "campo": "..."}`.

### Reglas de los datos

| Campo | Regla |
|---|---|
| `cuenta`, cada elemento de `consumos` | Número > 0 (mínimo 0.01 al redondear) y ≤ 1 000 000 000 |
| `comensales` | Entero entre 1 y 50 |
| `consumos` | Lista de 1 a 50 números (el elemento *i* es del comensal *i*) |
| `porcentaje_propina` | Número entre 0 y 50 (0, 10, 15 y 20 son las opciones sugeridas) |
| Redondeo | Dos decimales, mitad hacia arriba. La diferencia de redondeo se suma o resta al primer comensal |
| Cuerpo | Máximo 64 KB, JSON válido que sea un objeto |

Los campos extra se ignoran (el cliente no puede imponer `id`, `total` ni `pagos`).

### Ejemplos

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/repartos/iguales -ContentType application/json -Body '{"cuenta": 100, "porcentaje_propina": 10, "comensales": 3}' | ConvertTo-Json -Depth 5
```

Respuesta (201):

```json
{"id": 1, "tipo": "iguales", "cuenta": 100.0, "porcentaje_propina": 10.0, "propina": 10.0, "total": 110.0,
 "comensales": 3, "pagos": [{"comensal": 1, "pago": 36.66}, {"comensal": 2, "pago": 36.67}, {"comensal": 3, "pago": 36.67}],
 "ajuste_redondeo": -0.01}
```

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/repartos/consumo -ContentType application/json -Body '{"consumos": [10, 20.5, 15.25], "porcentaje_propina": 15}' | ConvertTo-Json -Depth 5
```

## Supuestos de la API (no están en el modelo verbal)

Documentados con su caso de prueba en la sección 3 del Plan de Pruebas: redondeo mitad hacia arriba, cuenta que redondea a 0.00 se rechaza, tope de 1 000 000 000 por valor, "entero" no admite 3.0, un intento rechazado no cuenta como cuenta repartida.
