## 1. Descripción de la API

### 1.1 Propósito y tecnología

La API del proyecto 14 expone por HTTP/JSON la lógica de negocio de la aplicación **Propinas y división de cuenta**: calcular la propina, repartir una cuenta entre los comensales (en partes iguales o según el consumo de cada uno), redondear a dos decimales y llevar la cuenta de los repartos de la sesión. Implementa el **Contrato de la Fase 0** del grupo (rutas `/api/...`) y se desarrolló siguiendo la guía de la Sesión 10: **solo biblioteca estándar de Python** (`http.server` para el servidor, `json` y `decimal` para los datos, `unittest` y `urllib` para las pruebas), sin instalar dependencias.

### 1.2 Especificación

| Método | Ruta | Qué hace | Respuestas |
|---|---|---|---|
| POST | `/api/repartos/iguales` | Crea un reparto en partes iguales | 201 con `Location`, 400, 413 |
| POST | `/api/repartos/consumo` | Crea un reparto según el consumo de cada comensal | 201 con `Location`, 400, 413 |
| GET | `/api/repartos` | Lista los repartos de la sesión | 200 |
| GET | `/api/repartos/{id}` | Devuelve un reparto | 200, 404 |
| DELETE | `/api/repartos/{id}` | Elimina un reparto | 204 sin cuerpo, 404 |
| GET | `/api/stats` | Cuántas cuentas se repartieron en la sesión | 200 |

Cualquier otro método sobre una ruta conocida responde **405** con la cabecera `Allow`; una ruta desconocida responde **404**. Todo error tiene la forma `{"error": "mensaje"}`. El contrato completo está en `api/openapi.yaml` (OpenAPI 3.1).

### 1.3 Reglas de los datos

| Campo | Regla |
|---|---|
| `cuenta` y cada elemento de `consumos` | Número mayor que cero (mínimo 0.01 al redondear) y no mayor que 1 000 000 000 |
| `comensales` | Entero entre 1 y 50 |
| `consumos` | Lista de 1 a 50 números; el elemento *i* es el consumo del comensal *i* |
| `porcentaje` | Número entre 0 y 50 (0, 10, 15 y 20 son las opciones ofrecidas) |
| Redondeo | Dos decimales, mitad hacia arriba. La diferencia de redondeo se suma o resta al pago del primer comensal |
| Cuerpo de la petición | JSON válido que sea un objeto, de máximo 64 KB |

Los campos adicionales se ignoran: el cliente no puede imponer `id`, `total` ni `pagos`.

### 1.4 Ejemplo

Petición `POST /api/repartos/iguales` con `{"cuenta": 100, "porcentaje": 10, "comensales": 3}`. Respuesta **201** con la cabecera `Location: /api/repartos/1`:

```
{"id": 1, "tipo": "iguales", "cuenta": 100.0, "porcentaje": 10.0, "propina": 10.0, "total": 110.0,
 "pagos": [36.66, 36.67, 36.67], "comensales": 3}
```

Cada comensal paga 110 ÷ 3 = 36.67; como 36.67 × 3 = 110.01, la diferencia de −0.01 se resta al primer comensal (RF-15). En el reparto por consumo la respuesta incluye además la lista `consumos`.

## 2. Decisiones de diseño

| Decisión | Motivo |
|---|---|
| Aritmética con `Decimal`, no con `float` | Evita errores de punto flotante en dinero; el JSON se lee con `parse_float=Decimal` para conservar los decimales exactos |
| Redondeo mitad hacia arriba (`ROUND_HALF_UP`) | El modelo verbal no define el redondeo; se adopta el comercial (0.005 pasa a 0.01). Es el supuesto A-01 del plan |
| Una cuenta que redondea a 0.00 se rechaza | Una cuenta de 0.004 es positiva pero no representa dinero (supuesto A-03) |
| Tope de 1 000 000 000 por valor | Evita desbordes y consumo ilimitado de recursos (OWASP API4:2023, supuesto A-07) |
| Límite de 64 KB de cuerpo y rechazo de `NaN`/`Infinity` | Robustez frente a entradas hostiles |
| Un intento rechazado no crea reparto ni cuenta | Solo los resultados mostrados cuentan como cuenta repartida (supuesto A-08) |
| Estado en memoria con un candado (`threading.Lock`) | La sesión es volátil por definición del modelo verbal; el candado evita que peticiones simultáneas se pisen |
| Lógica de cálculo en funciones puras separadas del servidor | Se pueden probar sin HTTP y reutilizar en la aplicación de consola |

## 3. Estrategia de pruebas

### 3.1 Principios de la guía de la Sesión 10

- **Accesorio fresco:** cada prueba empieza con `reiniciar_datos()`, así que son independientes y se pueden ejecutar en cualquier orden.
- **Verificación por capas:** estado HTTP, cabeceras (`Content-Type`, `Location`, `Allow`), estructura (esquema), valores (importes calculados a mano) y efectos (contador y lista de repartos).
- **Resultados esperados de la especificación**, no del código: los importes se calcularon a mano a partir de las fórmulas del modelo verbal.
- **Servidor propio y local:** cada ejecución arranca la API en `127.0.0.1` en un puerto libre; no se prueba ningún sistema ajeno.

### 3.2 Técnicas aplicadas

| Técnica | Dónde se aplica | Casos |
|---|---|---|
| Partición de equivalencia | Cuenta, consumo, comensales, porcentaje y tipo de cada campo | IGU-20 a IGU-43, CON-20 a CON-30 |
| Análisis de valores límite | 0 y 0.01 en dinero; 0, 1, 50 y 51 en comensales; −0.01, 0, 50 y 50.01 en porcentaje; 65 536 y 65 537 bytes en el cuerpo | IGU-22, IGU-32, IGU-42, HTT-12 |
| Tabla de decisión | Validez de una solicitud según cuenta, comensales y porcentaje | IGU-01, IGU-20, IGU-30, IGU-40 |
| Transición de estados | Sesión: inicio, reparto válido, intento inválido y reinicio | SES-01 a SES-04 |
| Oráculo independiente | Cálculo paralelo con enteros y fracciones, sin compartir código con la API: 150 + 150 casos aleatorios con semilla fija | RED-01, RED-02 |
| Relación metamórfica | Si todos consumen igual, "según consumo" debe dar lo mismo que "partes iguales" | CON-40 |
| Prueba de contrato | Validador de esquemas de la Sesión 10, ampliado con `enum`, `minItems` y `maxItems` | CTR-00 a CTR-05 |
| Seguridad (OWASP API 2023) | Asignación masiva (API3), consumo de recursos (API4), mensajes de error (API8) | SEG-01 a SEG-06, HTT-06 a HTT-12 |
| *Fuzzing* con semilla fija | 300 combinaciones aleatorias de tipos y valores: nunca debe haber un 5xx | SEG-04 |
| Propiedades de los métodos | GET seguro e idempotente, POST no idempotente, DELETE idempotente | PRO-01 a PRO-04 |
| Análisis de mutantes | 31 defectos introducidos a propósito | sección 6 |

## 4. Casos de prueba automatizados

La suite tiene **87 casos** (OPC 3 · IGU 24 · CON 14 · RED 5 · SES 11 · CTR 6 · HTT 12 · SEG 6 · PRO 6). Varios casos recorren tablas de datos con `subTest`, de modo que el número de verificaciones individuales es mucho mayor. Cada método de `api/test_api_propinas.py` lleva su identificador en el docstring.

### Opciones de propina y límites (`PruebasOpciones`, 3 casos)

| ID | Qué verifica |
|---|---|
| OPC-01 | RF-08/10: 0, 10, 15 y 20 % sobre 200 en partes iguales. |
| OPC-02 | RF-08: 0, 10, 15 y 20 % también se aceptan en el reparto según consumo. |
| OPC-03 | RF-08/09: 10, 10.0 y 10.00 son el mismo porcentaje. |

### Reparto en partes iguales (`PruebasRepartoIguales`, 24 casos)

| ID | Qué verifica |
|---|---|
| IGU-01 | RF-10/11/16: 90 + 20 % entre 3 -> propina 18, total 108, 36 cada uno. |
| IGU-02 | RF-08/10: propina de 0, 10, 15 y 20 % sobre 200 entre 2. |
| IGU-03 | RF-09/10: 12.5 % sobre 80 entre 2 -> propina 10, total 90, 45 cada uno. |
| IGU-04 | RF-06/11: 1 comensal (límite inferior) paga cuenta + propina. |
| IGU-05 | RF-15: 100 + 10 % entre 3 -> 36.67*3 = 110.01; el primero paga 36.66. |
| IGU-06 | RF-15: 10 + 15 % entre 3 -> total 11.50, base 3.83*3 = 11.49; el primero paga 3.84. |
| IGU-07 | RF-15: 200 + 20 % entre 7 -> 34.29*7 = 240.03; el primero paga 34.26. |
| IGU-08 | RF-14: 0.05 * 10 % = 0.005 -> 0.01 (con redondeo bancario daría 0.00). |
| IGU-09 | RF-14: una cuenta de 10.005 se trata como 10.01. |
| IGU-10 | RF-15: 0.01 entre 3 -> la base es 0.00 y el ajuste (+0.01) cae en el primero. |
| IGU-11 | RF-06: 50 comensales es válido; la suma de pagos iguala el total. |
| IGU-12 | RF-03: 1E2 es JSON válido y vale 100. |
| IGU-20 | RF-04: cuenta cero, negativa, que redondea a cero, de otro tipo o ausente -> 400. |
| IGU-23 | RF-04: el mensaje le dice al usuario que la cuenta debe ser mayor que cero. |
| IGU-21 | RF-03/04: sin el campo 'cuenta' -> 400. |
| IGU-22 | RF-04: 0.01 (mínimo), 0.005 (redondea a 0.01), 1, y 1e9 (tope) -> 201. |
| IGU-30 | RF-06: 0, 51, negativo, decimal, texto, booleano, nulo -> 400. |
| IGU-31 | RF-05: sin el campo 'comensales' -> 400. |
| IGU-32 | RF-06: 1, 2, 49 y 50 comensales -> 201 (valores límite y vecinos). |
| IGU-40 | RF-09: fuera de 0-50, de otro tipo o ausente -> 400. |
| IGU-41 | RF-08: sin el campo 'porcentaje' -> 400. |
| IGU-42 | RF-09: 0, 0.01, 12.5, 49.99 y 50 -> 201. |
| IGU-43 | RF-10: en el límite superior, 50 % de 100 = 50. |
| IGU-50 | RF-04/RF-18: un intento rechazado no deja efectos. |

### Reparto según consumo (`PruebasRepartoConsumo`, 14 casos)

| ID | Qué verifica |
|---|---|
| CON-01 | RF-12/13: [30, 70] + 20 % -> cuenta 100, propina 20, total 120, pagan 36 y 84. |
| CON-02 | RF-12: la cuenta es la suma exacta de los consumos. |
| CON-03 | RF-13: con 0 % cada uno paga exactamente su consumo; con 10 %, consumo * 1.10. |
| CON-04 | RF-15: [10, 20.5, 15.25] + 15 % -> total 52.61, pagos suman 52.62; el primero paga 11.49. |
| CON-05 | RF-05/07: un solo comensal (límite inferior) paga todo con propina. |
| CON-06 | RF-05: 50 consumos son válidos y la suma de pagos iguala el total. |
| CON-07 | RF-07/16: el consumo i-ésimo corresponde al comensal i (pagos y consumos en el mismo orden). |
| CON-08 | RF-14: 10.005 -> 10.01 y 0.004 se rechaza (redondea a cero). |
| CON-20 | RF-04/05: lista vacía, >50 elementos, tipo erróneo o elemento inválido -> 400. |
| CON-21 | RF-05: sin el campo 'consumos' -> 400. |
| CON-22 | RF-04/07: el mensaje identifica la posición del consumo inválido. |
| CON-30 | RF-09: mismas reglas de porcentaje que en el reparto igual. |
| CON-40 | RF-11/13: si todos consumen lo mismo, ambos modos dan el mismo resultado (relación metamórfica). |
| CON-41 | RF-13/15: los dos ejemplos numéricos del Contrato (§4) dan exactamente lo documentado. |

### Redondeo e invariantes (oráculo independiente) (`PruebasInvariantes`, 5 casos)

| ID | Qué verifica |
|---|---|
| RED-01 | RF-10/11/14/15: 150 repartos aleatorios (semilla fija) coinciden con el cálculo independiente. |
| RED-02 | RF-12/13/14/15: 150 repartos por consumo aleatorios coinciden con el cálculo independiente. |
| RED-03 | RF-15: el ajuste nunca supera medio centavo por comensal (el redondeo no se acumula). |
| RED-04 | RF-14/16: total = cuenta + propina y ningún valor de dinero tiene más de 2 decimales. |
| RED-05 | RF-15: el ajuste al primer comensal no puede dejarlo con un pago negativo. |

### Sesión: contador, consulta y transición de estados (`PruebasSesion`, 11 casos)

| ID | Qué verifica |
|---|---|
| SES-01 | RF-18: estado inicial -> 0 cuentas repartidas. |
| SES-02 | RF-17/18: tras cada resultado se puede repartir otra cuenta y el contador sube. |
| SES-03 | RF-18: transición inválida -> el estado no cambia. |
| SES-04 | RF-18: DELETE /api/repartos/{id} -> 204 sin cuerpo; luego GET da 404 y el contador baja. |
| SES-05 | RF-16: 201 + Location; GET de esa dirección devuelve el mismo reparto. |
| SES-06 | RF-16/18: GET /api/repartos devuelve todos los repartos en orden. |
| SES-07 | RF-16: GET y DELETE de un id que no existe -> 404 con mensaje, sin efectos. |
| SES-08 | RF-16: /api/repartos/abc y /api/repartos/-1 -> 404. |
| SES-10 | RF-16: el servidor asigna ids 1, 2, 3...; tras eliminar el 2, el siguiente es el 4. |
| SES-11 | RF-16/18: crear -> consultar -> listar -> eliminar -> ya no existe; el contador sigue cada paso. |
| SES-09 | RF-16: crear nuevos repartos no altera los anteriores. |

### Contrato (esquemas) (`PruebasContrato`, 6 casos)

| ID | Qué verifica |
|---|---|
| CTR-00 | El validador de esquemas detecta campo faltante, tipo erróneo y campo extra. |
| CTR-01 | RF-16: la respuesta del reparto igual cumple el contrato. |
| CTR-02 | RF-16: la respuesta del reparto por consumo cumple el contrato. |
| CTR-03 | RF-16: GET /api/repartos y GET /api/repartos/{id} cumplen el contrato. |
| CTR-04 | RF-18: /api/stats cumple el contrato, con la lista vacía y con repartos. |
| CTR-05 | Todo 4xx devuelve exactamente {"error": texto}. |

### Protocolo HTTP: rutas, métodos y cuerpos (`PruebasProtocoloHTTP`, 12 casos)

| ID | Qué verifica |
|---|---|
| HTT-01 | RF-02 (analogía API): una ruta que no existe -> 404 con mensaje de error. |
| HTT-02 | RF-02 (analogía API): un método no admitido -> 405 y cabecera Allow. |
| HTT-03 | Un método no permitido no tiene efectos: la sesión sigue igual. |
| HTT-04 | RF-04 (analogía API): JSON mal formado, vacío o con constantes no estándar -> 400. |
| HTT-05 | Un JSON válido pero que no es un objeto (lista, número, texto, null) -> 400. |
| HTT-06 | API4:2023: un cuerpo mayor que el límite se rechaza con 413 sin procesarlo. |
| HTT-07 | Un cuerpo justo bajo el límite de bytes no se rechaza por tamaño (aunque falle la validación). |
| HTT-12 | API4:2023, valores límite: exactamente 65 536 bytes se procesa; 65 537 se rechaza con 413. |
| HTT-08 | API4:2023: 60 000 corchetes anidados -> 400 y el servidor sigue vivo. |
| HTT-09 | /api/repartos/ y /api/repartos?x=1 son la misma colección. |
| HTT-10 | Capa de cabeceras: Content-Type application/json; charset=utf-8 en éxito y en error. |
| HTT-11 | Documenta el comportamiento: la API valida el cuerpo, no la cabecera Content-Type. |

### Seguridad y robustez (`PruebasSeguridadYRobustez`, 6 casos)

| ID | Qué verifica |
|---|---|
| SEG-01 | API3:2023: id, total, propina y pagos enviados por el cliente se ignoran. |
| SEG-02 | Cadenas de inyección/XSS donde va un número -> 400, nunca 5xx; no se reflejan en la respuesta. |
| SEG-03 | API4:2023: 1e308, 1e400, 1e-400 y enteros enormes -> 400 controlado. |
| SEG-04 | Robustez: 300 combinaciones aleatorias de tipos y valores -> solo 201 o 400, nunca 5xx. |
| SEG-05 | API8:2023: ningún error expone trazas, rutas de archivos ni nombres de clases. |
| SEG-06 | Concurrencia: 40 peticiones simultáneas -> 40 ids distintos y contador exacto. |

### Propiedades de los métodos y tiempo de respuesta (`PruebasPropiedadesYTiempo`, 6 casos)

| ID | Qué verifica |
|---|---|
| PRO-01 | GET no modifica nada: dos consultas seguidas dan lo mismo. |
| PRO-02 | POST no es idempotente: la misma petición dos veces crea dos repartos distintos. |
| PRO-03 | DELETE es idempotente en su efecto: 204 y luego 404, pero el estado es el mismo. |
| PRO-04 | Los mismos datos siempre dan los mismos importes (50 repeticiones). |
| PRO-05 | Señal de rendimiento: las operaciones principales responden en menos de 1 s. |
| PRO-06 | Independencia: el contador de una prueba no depende de las anteriores. |

## 5. Resultados de la ejecución

| Métrica | Resultado |
|---|---|
| Casos automatizados ejecutados | 87 |
| Casos que pasan | 87 (100 %) |
| Fallos y errores | 0 |
| Estabilidad | 12 ejecuciones consecutivas sin intermitencias, de unos 6 segundos cada una |
| Casos aleatorios con oráculo independiente | 150 (partes iguales) + 150 (consumo) |
| Casos de *fuzzing* | 300, ninguno con respuesta 5xx |
| Mutantes detectados | 31 de 31 |
| Requisitos con caso automatizado | 17 de 18 (RF-01, el menú de la consola, solo se prueba por consola) |
| Defectos encontrados | 1 (DEF-001, corregido y verificado) |

## 6. Análisis de mutantes

Es la versión automática del ejercicio "para seguir practicando" de la Sesión 10: se introduce un defecto en una copia de la API, se ejecuta la suite completa y se espera que alguna prueba falle. Un mutante que sobrevive revela un hueco en la suite. El script `api/analisis_de_mutantes.py` ejecuta los 31 mutantes.

| ID | Defecto introducido en la API | Resultado |
|---|---|---|
| M01 | redondeo bancario en lugar de mitad hacia arriba | Detectado |
| M02 | máximo de comensales 51 | Detectado |
| M03 | mínimo de comensales 0 | Detectado |
| M04 | cuenta en cero aceptada (<= por <) | Detectado |
| M05 | porcentaje máximo 51 | Detectado |
| M06 | porcentaje mínimo -1 | Detectado |
| M07 | sin ajuste de redondeo en partes iguales | Detectado |
| M08 | sin ajuste de redondeo en consumo | Detectado |
| M09 | el ajuste va al último comensal | Detectado |
| M10 | propina (iguales) sobre 10 en vez de 100 | Detectado |
| M10b | propina (consumo) sobre 10 en vez de 100 | Detectado |
| M11 | pago por consumo sin propina | Detectado |
| M12 | los booleanos se aceptan como números | Detectado |
| M13 | crear responde 200 en vez de 201 | Detectado |
| M14 | falta la cabecera Location | Detectado |
| M15 | 405 sin cabecera Allow | Detectado |
| M16 | DELETE no elimina el reparto | Detectado |
| M16b | DELETE responde 200 en vez de 204 | Detectado |
| M16c | el reparto por consumo no devuelve los consumos | Detectado |
| M16d | el servidor reutiliza ids tras eliminar | Detectado |
| M17 | el límite de cuerpo se duplica | Detectado |
| M18 | el límite de cuerpo es exclusivo en el borde | Detectado |
| M19 | consumos: máximo 51 elementos | Detectado |
| M20 | cuenta que redondea a 0.00 aceptada | Detectado |
| M21 | la cuenta ignora el último consumo | Detectado |
| M22 | el id repetido (no se incrementa) | Detectado |
| M24 | NaN permitido en el JSON | Detectado |
| M25 | comensales decimales aceptados | Detectado |
| M26 | tope de valor eliminado | Detectado |
| M27 | contador de sesión cuenta de más | Detectado |
| M28 | ruta con barra final no se acepta | Detectado |

En el primer análisis sobrevivió un mutante: aceptar una cuenta de 0 quedaba oculto detrás de la validación "redondea a 0.00". Se añadió el caso IGU-23, que exige el mensaje "mayor que cero" de RF-04, y en el análisis final no quedó ningún sobreviviente. Resultado: **31 mutantes, 31 detectados**.

## 7. Defecto encontrado durante las pruebas

| Campo | Contenido |
|---|---|
| ID | DEF-001 |
| Título | Las respuestas 405 y 413 se pierden: el cliente recibe "conexión abortada" en vez del código de estado |
| Detectado por | HTT-12 (cuerpo de 65 537 bytes) y, de forma intermitente, CTR-05 y HTT-02 (`PATCH` o `PUT` con cuerpo sobre una ruta que no lo usa) |
| Pasos para reproducir | Enviar `POST /api/repartos/iguales` con 65 537 bytes, o `PATCH /api/stats` con `{"x": 1}`, y leer la respuesta (falla en algunas ejecuciones) |
| Resultado esperado | `405` o `413` con su cuerpo JSON de error |
| Resultado real | `ConnectionAbortedError [WinError 10053]` en el cliente |
| Causa raíz | El servidor respondía y cerraba la conexión sin leer el cuerpo que el cliente aún enviaba; el sistema operativo reinicia la conexión y la respuesta no llega |
| Severidad / prioridad | Alta / P1: un cliente real no vería el motivo del rechazo |
| Corrección | `_descartar_cuerpo()` lee y descarta (hasta 1 MB) el cuerpo no usado antes de responder |
| Verificación | Confirmación: HTT-06, HTT-12, HTT-02 y CTR-05 en verde. Regresión: 12 ejecuciones consecutivas sin fallos |
| Estado | Cerrado |

## 8. Trazabilidad: requisito → casos automatizados

| Requisito | Resumen | Casos automatizados (API) |
| --- | --- | --- |
| RF-01 | Bienvenida y menú | No aplica a la API |
| RF-02 | Error de menú y volver a pedir | HTT-01, HTT-02 (analogía: ruta/método no válido) |
| RF-03 | Solicitar la cuenta | IGU-12, IGU-21 |
| RF-04 | Error si cuenta/consumo ≤ 0 o no numérico | IGU-20/21/22/23, IGU-50, CON-20, CON-22, HTT-04 |
| RF-05 | Solicitar número de comensales | IGU-31, CON-05, CON-06, CON-20, CON-21 |
| RF-06 | Error si comensales no es entero 1–50 | IGU-04, IGU-11, IGU-30, IGU-32 |
| RF-07 | Pedir el consumo de cada comensal por su número | CON-05, CON-07, CON-22 |
| RF-08 | Opciones 0/10/15/20 y personalizado | OPC-01/02/03, IGU-02, IGU-41 |
| RF-09 | Error si el personalizado no está entre 0 y 50 | IGU-03, IGU-40, IGU-42, CON-30, OPC-03 |
| RF-10 | Propina = cuenta × % ÷ 100 | IGU-01/02/03/43, RED-01 |
| RF-11 | Pago en iguales = (cuenta + propina) ÷ n | IGU-01, IGU-04, CON-40, RED-01 |
| RF-12 | Cuenta = suma de consumos | CON-01, CON-02, RED-02 |
| RF-13 | Pago por consumo = consumo + % de ese consumo | CON-01, CON-03, CON-40, CON-41, RED-02 |
| RF-14 | Redondeo a dos decimales | IGU-08, IGU-09, CON-08, RED-01/02/04 |
| RF-15 | Ajuste al primer comensal | IGU-05/06/07/10, CON-04, CON-41, RED-01/02/03/05 |
| RF-16 | Mostrar cuenta, propina, total y pago de cada uno | IGU-01, CON-07, CTR-01/02/03, SES-05/06/07/08/09/11, RED-04 |
| RF-17 | Volver al menú tras cada resultado | SES-02 (se puede repartir otra cuenta) |
| RF-18 | Mostrar cuántas cuentas se repartieron y salir | SES-01/02/03/04/06/11, IGU-50, CTR-04 |

Los casos CTR-00 a CTR-05 (contrato), HTT-03 a HTT-12 (protocolo y límites), SEG-01 a SEG-06 (seguridad y concurrencia) y PRO-01 a PRO-06 (propiedades y tiempo) no provienen de un requisito del modelo verbal, sino de la calidad esperada de una API. RF-01 y la parte de menú de RF-02 y RF-17 pertenecen a la interfaz de consola y se cubren con los casos manuales del Plan de Pruebas.

## 9. Cómo ejecutar

Desde la carpeta `api/`, con Python 3.9 o superior (se usó 3.12):

```
python servidor_propinas.py                  # levanta la API en http://127.0.0.1:8000
python -m unittest test_api_propinas -v      # suite completa (87 casos)
python analisis_de_mutantes.py               # 31 mutantes
```

La misma API y la misma suite están en el cuaderno `Entregable2_API_Propinas.ipynb` (formato acordado para la Tarea 2), que se ejecuta de arriba abajo y se regenera con `python generar_notebook.py`.

Las pruebas arrancan su propio servidor en un puerto libre, por lo que no hace falta tener la API encendida.

## 10. Conclusiones y limitaciones

- La API cumple los requisitos de cálculo, validación, redondeo y sesión (RF-03 a RF-18), y la suite lo comprueba con importes calculados a mano y con un oráculo independiente.
- La suite es eficaz: detecta los 31 defectos introducidos y encontró un defecto real que no se había previsto (DEF-001).
- Los supuestos A-01 a A-10 del Plan de Pruebas (en especial el redondeo mitad hacia arriba) no vienen del modelo verbal y conviene confirmarlos con el docente.
- No se probaron autenticación ni autorización (el modelo verbal no define usuarios), ni carga y estrés; solo se verifica un umbral de 1 segundo por petición como señal de rendimiento.
- La interfaz de consola no se probó: no se contó con su código. Sus casos manuales (CC-01 a CC-16) están diseñados en el Plan de Pruebas.
