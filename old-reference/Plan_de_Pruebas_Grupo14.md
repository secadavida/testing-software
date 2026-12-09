# Plan de Pruebas — Grupo 14: Propinas y división de cuenta

Proyecto asignado: `docs/Grupo_14-propinas-y-division-de-cuenta.pdf` (RF-01 a RF-18).
Referencia de entorno y ejecución: `docs/Sesion07_arquitectura_entorno_primer_script.ipynb`.
Referencia de diseño de pruebas API: `docs/Sesion10_testing_de_apis.ipynb`.

## 1. Objetivo

Verificar que la aplicación calcula propina y reparto según RF-10 a RF-15,
valida entradas según RF-02/RF-04/RF-06/RF-09, muestra resultados según RF-16
y gestiona menú/salida según RF-01/RF-17/RF-18.

## 2. Alcance

En alcance: los 18 RF del PDF. Dos formas de reparto (iguales, según consumo),
reglas de validación (cuenta/consumo > 0, comensales entero 1–50, porcentaje
0–50 con opciones 0/10/15/20 + personalizado), redondeo a 2 decimales con
ajuste al primer comensal, y mensajes de error con reintento.

Fuera de alcance: impuestos, descuentos, pagos reales (el PDF los excluye),
rendimiento/carga y accesibilidad.

## 3. Estrategia (mapeo a Sesión 07 y Sesión 10)

La Sesión 07 enseña Selenium WebDriver (navegador, `get/title/current_url`,
historial, ventana, `Options/Service`, `quit` en `finally`). El proyecto
asignado es consola + API, sin UI web: Selenium **no aplica** como herramienta
de ejecución. Se reutiliza de la Sesión 07 la disciplina de entorno:

* venv + `requirements.txt` + intérprete del editor (§1.3).
* diagnóstico reproducible (versiones, registro) y tabla de errores comunes.
* scripts pequeños con limpieza garantizada (`try/finally`).

La ejecución funcional se hace en dos niveles ( ideas de la Sesión 10):

1. Pruebas de API con `unittest` + `urllib` (solo biblioteca estándar):
   capas (estado, cabeceras, estructura, valores, efectos), particiones de
   equivalencia y valores límite, contrato/esquema, propiedades de métodos
   (seguro/idempotente) y suite independiente con accesorio fresco.
2. Pruebas manuales de consola para menú/mensajes (RF-01/RF-02/RF-17/RF-18),
   con tabla de casos en §6.

## 4. Entorno

* Python >= 3.9 (`python --version`).
* Sin dependencias externas: `http.server`, `json`, `urllib.request`,
  `unittest` (igual que la guía de Sesión 10).
* API local: `python -m src.propinas_api` (puerto 8000 por defecto).
* Pruebas: `python -m unittest discover -s tests -v`.

## 5. Diseño de pruebas API (técnicas de la Sesión 10)

Recursos implementados en `src/propinas_api.py`:

| Método | Ruta | Respuestas |
|---|---|---|
| POST | `/api/repartos/iguales` | 201 + `Location`, 400 |
| POST | `/api/repartos/consumo` | 201 + `Location`, 400 |
| GET | `/api/repartos` | 200 |
| GET | `/api/repartos/{id}` | 200, 404 |
| DELETE | `/api/repartos/{id}` | 204, 404 |
| GET | `/api/stats` | 200 `{"cuentas_repartidas": n}` |

Particiones y límites aplicados (`tests/test_propinas_api.py`):

* `cuenta` / `consumo[i]`: inválido `<= 0`, texto, `bool`, ausente; válido `> 0`.
* `comensales`: inválido `0, 51, 1.5, "3", True`, ausente; límites `1, 2, 49, 50, 51`.
* `porcentaje`: inválido `-1, 50.01, "10", True`, ausente; límites `-0.01, 0, 50, 50.01`;
  representantes `0, 10, 15, 20, 12.5`.
* `consumos`: lista vacía, 51 elementos, elemento `0` o texto.
* Redondeo: caso `cuenta=100, 10%, n=3` → total `110.00`, pagos suman el total
  y la diferencia va al primero (`36.66, 36.67, 36.67` en algún orden con el
  primero ajustado); caso consumo `[10, 10, 10], 10%` → `11.00` cada uno.
* Contrato: esquemas `type/required/properties/additionalProperties/items/`
  `minLength/maxLength/minimum/maximum`; el `bool` no cuenta como `integer`.
* Propiedades: GET repetido no cambia estado; DELETE repetido deja el mismo
  estado (`204` luego `404`); POST repetido crea dos recursos distintos;
  `405` informa `Allow`; tiempo de `GET` < 1 s (señal, no prueba de carga).
* Seguridad aplicable: el cliente no puede imponer `id` (se ignora y el
  servidor asigna); sin autenticación por especificación (se documenta como
  riesgo/limitación, no se prueba `401/403`).

Criterio de aceptación: suite en verde, cada prueba independiente
(`reiniciar_datos()` en `setUp`), ejecutable en cualquier orden.

## 6. Casos manuales de consola (trazabilidad a RF)

| ID | RF | Entradas | Esperado |
|---|---|---|---|
| M-01 | RF-01 | iniciar | bienvenida + menú (iguales, consumo, salir) |
| M-02 | RF-02 | opción `9` / texto | error + vuelve a pedir opción |
| M-03 | RF-03/04 | cuenta `0`, `-5`, `abc` | error + reintenta; acepta `> 0` |
| M-04 | RF-05/06 | comensales `0, 51, 2.5` | error + reintenta; acepta entero 1–50 |
| M-05 | RF-07 | consumo, 3 comensales | pide consumo 1, 2, 3 identificados |
| M-06 | RF-08/09 | porcentaje `60`, `-1`, `abc` | error + reintenta; acepta 0–50 |
| M-07 | RF-10–16 | iguales `100, 10%, 3` | cuenta `100.00`, propina `10.00`, total `110.00`, 3 pagos que suman el total |
| M-08 | RF-12–13 | consumos `[20, 30], 10%` | cuenta `50.00`, pagos `22.00, 33.00` |
| M-09 | RF-14/15 | caso con residuo de centavos | valores a 2 decimales, ajuste en comensal 1 |
| M-10 | RF-17/18 | un reparto + salir | vuelve al menú; al salir informa `1` cuenta y se despide |

## 7. Riesgos (errores comunes, estilo Sesión 07 §Errores)

* Comparar floats sin redondear → falsos fallos; verificar con valores
  redondeados a 2 decimales.
* `bool` es `int` en Python → validar `isinstance(x, bool)` antes que `int`.
* Puerto ocupado / servidor anterior vivo → usar puerto libre o reiniciar.
* Pruebas que interactúan (orden-dependientes) → accesorio fresco obligatorio.
* Expectativa equivocada (p. ej. esperar `200` donde la especificación dice
  `201`) → confirmar el oráculo (este plan + PDF) antes de reportar defecto.
