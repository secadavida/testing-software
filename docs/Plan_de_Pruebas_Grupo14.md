# Plan de Pruebas — Grupo 14: Propinas y división de cuenta (borrador Google Docs)

Fuentes: `docs/Grupo_14-propinas-y-division-de-cuenta.pdf` (RF-01–RF-18), `docs/Sesion07_arquitectura_entorno_primer_script.ipynb`, `PRD.md` (Parte 1), `tickets/fase-0-ticket.md`.
Contrato de referencia: inferido del PRD Fase 0 + `old-reference/src/propinas_api.py` (a congelar en `docs/Contrato_API_Fase0.md`).

## 1. Objetivo y alcance

**Objetivo:** verificar que el cálculo de propina y reparto (RF-10–RF-15), las validaciones con reintento (RF-02/RF-04/RF-06/RF-09), la presentación de resultados (RF-16) y el menú/salida (RF-01/RF-17/RF-18) cumplen el PDF.

**Dentro del alcance (RF-01–RF-18):**

| Grupo | RF |
|---|---|
| Menú y navegación | RF-01 (bienvenida + menú: iguales / consumo / salir), RF-02 (opción inválida → error + reintento), RF-17 (volver al menú), RF-18 (contador de cuentas + despedida) |
| Entradas y validación | RF-03 (pedir cuenta en iguales), RF-04 (cuenta/consumo > 0 o error + reintento), RF-05 (pedir nº comensales en ambos repartos), RF-06 (comensales entero 1–50 o error + reintento), RF-07 (pedir consumo de cada comensal numerado), RF-08 (porcentajes 0/10/15/20 + personalizado), RF-09 (personalizado 0–50 o error + reintento) |
| Cálculo y salida | RF-10 (propina = cuenta × % / 100), RF-11 (iguales: (cuenta+propina)/n), RF-12 (consumo: cuenta = suma consumos), RF-13 (consumo: pago_i = consumo_i + % sobre consumo_i), RF-14 (redondeo a 2 decimales), RF-15 (diferencia por redondeo al primer comensal), RF-16 (mostrar cuenta, propina, total y pago por comensal numerado) |

**Fuera del alcance:** impuestos, descuentos y pagos reales (el PDF los excluye explícitamente); rendimiento/carga, accesibilidad y seguridad avanzada (sin autenticación por especificación).

## 2. Estrategia (Sesión 07 + Sesión 10)

**Por qué Selenium no ejecuta aquí:** la Sesión 07 enseña Selenium WebDriver (control de navegador vía protocolo W3C: `POST /session`, `driver.get/title/quit`, `Options/Service`, `By`, sincronización). El propio notebook (§1.1.2) indica que Selenium **no sirve para probar APIs directamente** (para eso: `requests`/`urllib`/Postman) ni apps de consola/escritorio. Nuestro sistema es consola (menú en ventana de texto) + API REST sin UI web: no hay página, ni localizadores, ni navegador que automatizar. Usar Selenium sería forzar la herramienta fuera de su propósito.

**Qué se reutiliza de la Sesión 07 (disciplina de entorno):**

| Práctica Sesión 07 | Aplicación en este plan |
|---|---|
| venv + `requirements.txt` (§1.3.1) | entorno reproducible, `pip freeze > requirements.txt` |
| Selección del intérprete del venv en el editor (§1.3.3) | evita el clásico `No module named ...` |
| Diagnóstico reproducible (§1.3.2: `sys.executable`, versión, apertura) | `python --version`, arranque del API, `GET /api/stats` como "¿abre?" |
| Limpieza garantizada con `try/finally` (cierre `driver.quit()`) | servidor en hilo `daemon` + apagado en `finally`/`tearDown`; `reiniciar_datos()` como accesorio fresco |
| Tabla de errores comunes (§1.5) | §7 Riesgos de este plan |

**Ejecución funcional (ideas Sesión 10):** dos niveles.

1. **API automatizada** (`unittest` + `urllib`, solo stdlib): capas estado → cabeceras → estructura → valores → efectos; particiones/límites; contrato/esquema; propiedades de métodos; suite independiente y reordenable.
2. **Consola manual** (tabla M-01–M-10, §5): menú, mensajes de error con reintento y presentación de resultados.

## 3. Entorno

* **Python ≥ 3.9** (`python --version`; comprobar también `sys.executable` apunta al venv).
* **Solo stdlib:** `http.server`, `json`, `urllib.request`, `unittest` (sin Selenium, sin dependencias externas).
* **Arranque del API (puerto libre, p. ej. 8000):**
  ```bash
  python -m venv .venv && source .venv/bin/activate
  python -m pip freeze > requirements.txt
  python -m src.propinas_api 8000
  curl http://127.0.0.1:8000/api/stats
  ```
* **Ejecución de pruebas:**
  ```bash
  python -m unittest discover -s tests -v
  ```
* **Diagnóstico mínimo:** versión de Python + intérprete del venv + `GET /api/stats → 200`. Si el puerto está ocupado, usar otro puerto libre o detener el servidor anterior antes de re-ejecutar.

## 4. Diseño de pruebas API

Contrato bajo prueba (Fase 0, inferido del PRD + `old-reference`):

| Método | Ruta | Éxito | Errores |
|---|---|---|---|
| POST | `/api/repartos/iguales` `{cuenta>0, porcentaje 0–50, comensales int 1–50}` | `201` + `Location: /api/repartos/{id}` + `Content-Type: application/json` | `400` validación / JSON malformado |
| POST | `/api/repartos/consumo` `{consumos:[>0] 1–50 ítems, porcentaje 0–50}` | `201` + `Location` | `400` validación / JSON malformado |
| GET | `/api/repartos` | `200` lista | — |
| GET | `/api/repartos/{id}` | `200` objeto | `404` inexistente |
| DELETE | `/api/repartos/{id}` | `204` sin cuerpo | `404` inexistente |
| GET | `/api/stats` | `200 {"cuentas_repartidas": n}` (RF-18) | — |
| Cualquiera | ruta inexistente / método indebido | — | `404` ruta; `405` + cabecera `Allow` |

Reglas de cálculo: `propina = r2(cuenta×%/100)` (RF-10); `total = r2(cuenta+propina)`; iguales: `pago = r2(total/n)` (RF-11); consumo: `cuenta = r2(suma consumos)` (RF-12), `pago_i = r2(consumo_i×(1+%/100))` (RF-13); todo a 2 decimales (RF-14); diferencia por redondeo al comensal 1 (RF-15). El `id` lo asigna el servidor; si llega en el cuerpo se ignora.

**4.1 Particiones y límites por campo:**

| Campo | Particiones válidas | Particiones inválidas | Límites a probar |
|---|---|---|---|
| `cuenta` (RF-03/RF-04) | número > 0 | `0, -5`, texto `"abc"`, `bool`, ausente, `NaN/Inf` | `0.01` (mínimo), `0` / `-0.01` (frontera) |
| `consumos[i]` (RF-07/RF-04) | cada uno > 0 | `0`, negativo, texto, `bool` | lista de `1`, `50` (válidas), `0` y `51` ítems (inválidas) |
| `comensales` (RF-05/RF-06) | entero 1–50 | `0, 51, 1.5, "3", True, ausente` | `1, 2, 49, 50` válidos; `0, 51` inválidos |
| `porcentaje` (RF-08/RF-09) | número 0–50 (reps. `0, 10, 15, 20, 12.5`) | `-1, 50.01, "10", True, ausente` | `0, 50` válidos; `-0.01, 50.01` inválidos |
| Cuerpo | objeto JSON válido | JSON malformado, no-objeto, campos ausentes | cada campo obligatorio ausente una vez |

**4.2 Redondeo (RF-14/RF-15) — ejemplos oráculo:**

| Caso | Entrada | Esperado |
|---|---|---|
| Iguales con residuo | `cuenta=100, 10%, n=3` | `cuenta 100.00, propina 10.00, total 110.00`; 3 pagos a 2 decimales que **suman 110.00** con el ajuste en el comensal 1 (p. ej. `36.66, 36.67, 36.67` con el primero ajustado) |
| Consumo exacto | `consumos=[10,10,10], 10%` | `cuenta 30.00, propina 3.00, total 33.00`, pagos `11.00, 11.00, 11.00` |
| Consumo con residuo | p. ej. `consumos=[10,10,10], 15%` | cada pago `r2(c×1.15)`; `suma(pagos) == total` tras ajuste al primero |

**4.3 Contrato/esquema:** validar `type/required/properties/items/minimum/maximum`; `bool` no vale como entero (`True` → `400`); `201` exige `Location` con forma `/api/repartos/{id}`; `405` exige `Allow` (`GET`, `GET, DELETE`, `POST` según ruta); `204` sin cuerpo.

**4.4 Propiedades de métodos:** GET repetido no cambia estado (seguro); DELETE repetido deja el mismo estado (`204` y luego `404`); POST repetido crea dos recursos con `id` distinto; `GET /api/stats` refleja creados−eliminados; cada prueba parte de `reiniciar_datos()` y pasa en cualquier orden; umbral orientativo `GET < 1 s` (señal, no prueba de carga).

## 5. Casos manuales de consola M-01–M-10 (trazabilidad a RF)

| ID | RF | Entradas | Resultado esperado |
|---|---|---|---|
| M-01 | RF-01 | iniciar app | bienvenida + menú (iguales, consumo, salir) |
| M-02 | RF-02 | opción `9` / texto | error + vuelve a pedir opción (sin salir ni calcular) |
| M-03 | RF-03/RF-04 | iguales, cuenta `0`, `-5`, `abc` | error + reintenta; acepta valor > 0 |
| M-04 | RF-05/RF-06 | comensales `0, 51, 2.5, abc` | error + reintenta; acepta entero 1–50 |
| M-05 | RF-07 | consumo, 3 comensales | pide `consumo 1, 2, 3` identificados por número |
| M-06 | RF-08/RF-09 | porcentaje `60, -1, abc` | error + reintenta; acepta 0–50 (ofrece 0/10/15/20 + personalizado) |
| M-07 | RF-10/RF-11/RF-14/RF-16 | iguales `100, 10%, 3` | muestra `100.00, 10.00, 110.00` y 3 pagos numerados que suman el total |
| M-08 | RF-12/RF-13/RF-16 | consumos `[20, 30], 10%` | muestra cuenta `50.00`, pagos `22.00, 33.00` numerados |
| M-09 | RF-14/RF-15 | caso con residuo (p. ej. `100, 10%, 3`) | todo a 2 decimales; diferencia por redondeo cargada al comensal 1 |
| M-10 | RF-17/RF-18 | un reparto + seguir + salir | tras el resultado vuelve al menú; al salir informa `1` cuenta repartida y se despide |

Cobertura: M-01→RF-01; M-02→RF-02; M-03→RF-03+RF-04; M-04→RF-05+RF-06; M-05→RF-07 (+RF-04/RF-05); M-06→RF-08+RF-09; M-07→RF-10+RF-11+RF-14+RF-16 (+RF-15 si hay residuo); M-08→RF-12+RF-13+RF-16 (+RF-10/RF-14); M-09→RF-14+RF-15; M-10→RF-17+RF-18. RF-01–RF-18 quedan cubiertos entre §4 (API) y §5 (manual).

## 6. Criterios de aceptación

1. Trazabilidad completa: cada RF-01–RF-18 aparece en §1/§4/§5.
2. Suite API en verde, ejecutada de arriba abajo y en cualquier orden (accesorio fresco `reiniciar_datos()` en `setUp`).
3. Capas verificadas por endpoint: estado, cabeceras (`Location`/`Allow`/`Content-Type`), estructura, valores (incluidos ejemplos §4.2) y efectos (`stats`, ciclo crear/consultar/eliminar).
4. Casos M-01–M-10 ejecutables manualmente con oráculos de la tabla.
5. Borrador listo para pegar en Google Docs (este archivo + copia PDF en `docs/`).

## 7. Riesgos y mitigaciones (estilo Sesión 07 §Errores)

| Riesgo | Mitigación |
|---|---|
| Comparar floats sin redondear → falsos fallos | comparar solo valores `r2` / a 2 decimales |
| `bool` es `int` en Python (`True == 1`) | validar `isinstance(x, bool)` antes que `int` (comensales/porcentaje) |
| Puerto ocupado / servidor anterior vivo | puerto libre + apagado en `finally`; reiniciar antes de re-ejecutar |
| Pruebas orden-dependientes | accesorio fresco obligatorio (`reiniciar_datos()` en `setUp`) |
| Oráculo equivocado (p. ej. esperar `200` donde es `201`) | confirmar contrato (Fase 0 + este plan) antes de reportar defecto |
| Sin autenticación por especificación | documentado como limitación; no se exige `401/403` |
