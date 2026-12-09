# Plan de Pruebas — Propinas y división de cuenta

**Proyecto 14 · Grupo 14 · Testing de Software (3011418) · Facultad de Minas, Sede Medellín**

| Campo | Valor |
|---|---|
| Identificador del documento | PP-G14-001 |
| Versión | 1.0 (borrador para revisión del grupo) |
| Fecha | 2026-12-09 |
| Autores | David Agudelo Arboleda, Sebastián Cadavid Ahumada, Integrante 3 |
| Estructura | Basada en el plan de pruebas de ISO/IEC/IEEE 29119-3 (documentación de pruebas), el estándar que el curso cita en la Sesión 8 |
| Entregable relacionado | Entregable #2: API y pruebas de API (carpeta `api/`) |

> **Nota sobre la fuente de la plantilla.** El enunciado pide el plan "según el notebook de la Sesión 07", pero ese notebook (`Sesion07_arquitectura_entorno_primer_script.ipynb`) trata de la arquitectura de Selenium 4 y no contiene una plantilla de plan de pruebas. La Sesión 07 del calendario (semana 7) es *Planificación del Testing*. Por eso este plan sigue la estructura de ISO/IEC/IEEE 29119-3 y reutiliza lo visto en las Sesiones 5 (diseño de casos y técnicas de caja negra), 8 (gestión de defectos) y 10 (pruebas de API). Si el docente entregó otra plantilla, las secciones de este documento se pueden reubicar sin cambiar su contenido.

---

## 1. Introducción

### 1.1 Propósito
Definir qué se va a probar, cómo, con qué criterios, con qué recursos y con qué riesgos, para el sistema **Propinas y división de cuenta** (proyecto 14). El plan sirve de contrato entre quienes prueban y quienes evalúan el trabajo: dice cuándo se considera terminada la prueba y qué evidencia se entrega.

### 1.2 Descripción del objeto de prueba
Cuando un grupo come en un restaurante, el sistema calcula la propina (porcentaje de la cuenta) y dice cuánto debe pagar cada comensal. Tiene dos formas de repartir:

- **Partes iguales:** (cuenta + propina) ÷ número de comensales.
- **Según consumo:** cada comensal paga su consumo más la propina calculada sobre ese consumo; la cuenta es la suma de los consumos.

Reglas de negocio centrales (modelo verbal):

| Dato | Regla |
|---|---|
| Cuenta y cada consumo | Número mayor que cero |
| Comensales | Entero entre 1 y 50 |
| Porcentaje de propina | 0, 10, 15 o 20 %, o personalizado entre 0 y 50 % |
| Redondeo | Todos los valores de dinero a dos decimales |
| Diferencia por redondeo | Se suma o resta al pago del primer comensal |
| Fuera de alcance del sistema | Impuestos, descuentos y pagos reales |

### 1.3 Objetos de prueba concretos

| ID | Objeto | Descripción | Cómo se prueba |
|---|---|---|---|
| OP-1 | **API REST de Propinas** v1.0 (`api/servidor_propinas.py`) | Expone por HTTP/JSON la lógica de negocio RF-03 a RF-18, según el Contrato de la Fase 0 del grupo (rutas `/api/...`) | Automatizada: `unittest` + `urllib` (Sesión 10) |
| OP-2 | **Aplicación de consola** (modelo verbal, RF-01 a RF-18) | Menú, solicitud de datos y mensajes de error por consola | Manual guiada, con los casos de la sección 8 |

> **Supuesto A-00.** El código de la aplicación de consola no formó parte del material entregado; solo su modelo verbal y sus 18 requisitos. El plan supone que la consola y la API comparten las mismas reglas de cálculo y validación (el modelo verbal es el oráculo de ambas). Los requisitos exclusivos de la interfaz de texto (RF-01, RF-02 y la parte de menú de RF-17) no se pueden probar por API y se cubren con los casos manuales de la sección 8.

### 1.4 Referencias

1. Enunciado del proyecto: *14. Propinas y división de cuenta* (modelo verbal y requisitos RF-01 a RF-18).
2. ISO/IEC/IEEE 29119-3:2021, *Software testing — Test documentation*.
3. ISO/IEC/IEEE 29119-4:2021, *Software testing — Test techniques*.
4. Notebooks del curso: Sesión 5 (técnicas de caja negra), Sesión 8 (gestión de defectos), Sesión 10 (testing de APIs).
5. OWASP, *API Security Top 10 — 2023* (solo los riesgos aplicables, ver 5.4).
6. Documentación de `unittest` y `http.server` (biblioteca estándar de Python).

---

## 2. Alcance

### 2.1 Dentro del alcance

| Característica | Requisitos | Nivel |
|---|---|---|
| Validación de cuenta, consumos, comensales y porcentaje | RF-04, RF-06, RF-09 (RF-05 en lo que valida la cantidad de consumos) | API + consola |
| Solicitud de datos en ambos repartos | RF-03, RF-05, RF-07, RF-08 | API (campos obligatorios) + consola (preguntas) |
| Cálculo de propina y pagos | RF-10, RF-11, RF-12, RF-13 | API |
| Redondeo y ajuste al primer comensal | RF-14, RF-15 | API |
| Presentación del resultado | RF-16 | API + consola |
| Menú, errores de menú y retorno al menú | RF-01, RF-02, RF-17 | Consola (manual) |
| Contador de cuentas y salida | RF-18 | API + consola |
| Calidad de la API: contrato, protocolo HTTP, robustez, tiempo de respuesta | Requisitos derivados de la API (no están en el modelo verbal) | API |

### 2.2 Fuera del alcance

| Elemento | Motivo |
|---|---|
| Impuestos, descuentos, pagos reales | Excluidos por el modelo verbal |
| Autenticación y autorización | El modelo verbal no define usuarios con credenciales; la API es de una sola sesión. Se documenta como riesgo residual (R-06) |
| Pruebas de carga y estrés | Exigen requisitos no funcionales que el proyecto no define; solo se verifica un umbral de 1 s por petición como señal (Sesión 10, módulo 8) |
| Compatibilidad de sistemas operativos, accesibilidad, localización | No aplican a una API de cálculo ni a una consola de texto |
| Persistencia entre sesiones | El modelo verbal solo cuenta las cuentas "en la sesión" |

---

## 3. Análisis de la base de prueba: ambigüedades y supuestos

Al leer los requisitos para diseñar los casos aparecieron huecos. Cada uno se resolvió con un supuesto explícito, que además se prueba, para que un cambio de criterio rompa una prueba y no pase inadvertido. **Estos puntos conviene confirmarlos con el docente o cliente.**

| ID | Hueco en el modelo verbal | Supuesto adoptado | Caso(s) |
|---|---|---|---|
| A-01 | No dice **cómo se redondea** (mitad hacia arriba, bancario, truncar) | Mitad hacia arriba (redondeo comercial): 0.005 → 0.01 | IGU-08, RED-01, RED-02, mutante M01 |
| A-02 | ¿Se acepta una cuenta con más de dos decimales (10.005)? | Sí; se redondea a dos decimales (RF-14) | IGU-09, CON-08 |
| A-03 | Una cuenta positiva que redondea a 0.00 (por ejemplo 0.004) ¿es "mayor que cero"? | Se rechaza: el mínimo válido es 0.01 | IGU-20, CON-08, M20 |
| A-04 | ¿El porcentaje personalizado puede tener decimales (12.5)? | Sí, entre 0 y 50 inclusive | IGU-03, IGU-42 |
| A-05 | ¿"Entero" admite 3.0? | No; debe ser un entero (en consola, "3.0" se trata como no entero) | IGU-30 |
| A-06 | En consumo, ¿el ajuste de RF-15 se calcula contra cuenta + propina? | Sí: total = cuenta + propina; el ajuste es total − suma de pagos | CON-04 |
| A-07 | El máximo de valor monetario no está definido | La API impone un tope de 1 000 000 000 por valor (evita desbordes) | IGU-20, IGU-22, SEG-03, M26 |
| A-08 | ¿Cuenta como "repartida" un intento rechazado? | No; solo los resultados mostrados | IGU-50, SES-03 |
| A-09 | ¿Puede un pago individual quedar en 0.00 (0.01 entre 3)? | Sí, el ajuste lo deja en el primer comensal | IGU-10, RED-05 |
| A-10 | En consumo, ¿la propina total (RF-10) es la suma de las propinas individuales? | No necesariamente: se calcula sobre la cuenta y la diferencia se absorbe con RF-15 | CON-04, RED-02 |

---

## 4. Elementos a probar y no probar (resumen)

Ver sección 2. La trazabilidad completa de requisito a caso de prueba está en la sección 7.

---

## 5. Enfoque de prueba

### 5.1 Niveles y tipos de prueba

| Nivel | Qué verifica | Cómo |
|---|---|---|
| Componente (lógica de cálculo) | Fórmulas, redondeo, validadores | Cubierto a través de la API, con oráculo independiente (RED-01/02) |
| Integración / API | Rutas, métodos, códigos de estado, cabeceras, contrato | `unittest` + `urllib`, 87 casos automatizados |
| Sistema (consola) | Flujos completos de usuario | 16 casos manuales (sección 8) |
| Aceptación | Los 18 RF cumplidos | Matriz de trazabilidad + criterios de salida (sección 9) |

Tipos: funcional (principal), de contrato, de seguridad/robustez (solo lo aplicable), de regresión (la suite completa se repite tras cada cambio) y de confirmación (se repite la prueba que encontró un defecto). Una señal de rendimiento (umbral 1 s) como en la Sesión 10.

### 5.2 Técnicas de diseño (Sesión 5)

| Técnica | Dónde se aplica |
|---|---|
| **Partición de equivalencia** | Cuenta, consumo, comensales, porcentaje y tipo de cada campo (sección 6.1) |
| **Análisis de valores límite** (2 valores por frontera) | 0/0.01 en dinero; 0/1/50/51 en comensales; −0.01/0/50/50.01 en porcentaje; 65 536/65 537 bytes en cuerpo (HTT-12) |
| **Tabla de decisión** | Validez de una solicitud de reparto según sus campos (sección 6.2) |
| **Transición de estados** | Sesión y menú: contador, reinicio y estados del flujo (sección 6.3) |
| **Oráculo independiente** | Cálculo paralelo con enteros y fracciones (sin compartir código con la API), con 150 + 150 casos aleatorios de semilla fija |
| **Relación metamórfica** | Si todos consumen igual, "según consumo" debe dar lo mismo que "partes iguales" (CON-40) |
| **Adivinanza de errores / fuzzing** | 300 combinaciones aleatorias de tipos y valores: nunca debe haber un 5xx (SEG-04) |
| **Análisis de mutantes** | 31 defectos introducidos a propósito en la API; la suite debe detectarlos (sección 10.3) |

### 5.3 Capas de verificación de cada respuesta
Siguiendo la Sesión 10: **estado** HTTP → **cabeceras** (`Content-Type`, `Location`, `Allow`) → **estructura** (esquema) → **valores** (importes calculados a mano) → **efectos** (el contador y la lista de repartos cambian, o no cambian, según corresponda).

### 5.4 Seguridad (OWASP API Top 10, 2023)

| Riesgo | Aplica | Cobertura |
|---|---|---|
| API1 Autorización a nivel de objeto | No (sin usuarios) | — |
| API2 Autenticación rota | No | — |
| API3 Autorización a nivel de propiedad (asignación masiva) | **Sí** | SEG-01: el cliente no puede imponer `id`, `total`, `pagos` |
| API4 Consumo ilimitado de recursos | **Sí** | HTT-06/07/08/12 (tamaño y anidamiento), SEG-03 (números gigantes), tope por valor |
| API8 Configuración insegura | **Sí** | SEG-05: los errores no filtran trazas ni nombres internos |
| API5–7, 9–10 | No | — |

La regla ética de la guía se cumple: solo se prueba un sistema propio, en `127.0.0.1`.

### 5.5 Automatización y datos de prueba
- Herramientas: Python 3.12, `unittest`, `urllib.request`, `http.server`; sin dependencias externas.
- **Accesorio fresco:** `reiniciar_datos()` en cada `setUp`; las pruebas son independientes y se pueden ejecutar en cualquier orden (PRO-06).
- Datos: valores concretos calculados a mano (sección 8) y generados con semilla fija (14, 15, 16, 2026) para que cualquier fallo se pueda repetir.

---

## 6. Diseño de las condiciones de prueba

### 6.1 Particiones y valores límite

**Cuenta y cada consumo** (RF-03, RF-04, RF-07)

| Partición | Valores | Válida | Representante / límites | Casos |
|---|---|---|---|---|
| Menor o igual a cero | ≤ 0 | No | −100; **0**; **−0.01** | IGU-20, CON-20 |
| Positiva que redondea a 0.00 | 0 < x < 0.005 | No (A-03) | 0.004 | IGU-20, CON-08 |
| Rango válido | 0.01 – 1 000 000 000 | **Sí** | **0.01**; 0.005 (→0.01); 1; **1e9** | IGU-22 |
| Mayor que el tope | > 1e9 | No (A-07) | **1e9 + 0.01** | IGU-20, CON-20 |
| Tipo incorrecto | texto, booleano, nulo, lista, objeto | No | "100", true, null, [100], {} | IGU-20, CON-20 |
| Ausente | — | No | sin el campo | IGU-21, CON-21 |

**Comensales** (RF-05, RF-06)

| Partición | Valores | Válida | Límites | Casos |
|---|---|---|---|---|
| Menor que 1 | ≤ 0 | No | **0**; −1 | IGU-30 |
| Rango válido | 1 – 50 | **Sí** | **1**; 2; 49; **50** | IGU-32, IGU-04, IGU-11 |
| Mayor que 50 | ≥ 51 | No | **51**; 1000 | IGU-30 |
| No entero / otro tipo | 2.5; 3.0; "3"; true; null | No (A-05) | — | IGU-30 |
| Ausente | — | No | — | IGU-31 |

En el reparto según consumo la cantidad de comensales es la **longitud de la lista** `consumos`: vacía (0) → 400; 1 → válido; 50 → válido (CON-06); 51 → 400 (CON-20).

**Porcentaje de propina** (RF-08, RF-09)

| Partición | Valores | Válida | Límites | Casos |
|---|---|---|---|---|
| Menor que 0 | < 0 | No | **−0.01**; −1 | IGU-40 |
| Sugeridos | 0, 10, 15, 20 | **Sí** | los cuatro | IGU-02, OPC-01, OPC-02 |
| Personalizado válido | 0 – 50 | **Sí** | **0**; 0.01; 12.5; 49.99; **50** | IGU-42, IGU-43 |
| Mayor que 50 | > 50 | No | **50.01**; 100 | IGU-40 |
| Tipo incorrecto / ausente | "10", true, null | No | — | IGU-40, IGU-41 |

### 6.2 Tabla de decisión: ¿se acepta la solicitud de reparto en partes iguales?

| Condición | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|
| Cuenta válida (> 0) | S | **N** | S | S | **N** |
| Comensales válidos (1–50) | S | S | **N** | S | **N** |
| Porcentaje válido (0–50) | S | S | S | **N** | S |
| **Acción** | Calcula y registra (201) | 400 mensaje sobre `cuenta` | 400 mensaje sobre `comensales` | 400 mensaje sobre `porcentaje` | 400 (se informa el primer error: `cuenta`) |
| Casos | IGU-01 | IGU-20 | IGU-30 | IGU-40 | combinados en SEG-04 |

Los datos inválidos no deben dejar efectos (no se crea el reparto ni cambia el contador): IGU-50.

### 6.3 Transición de estados de la sesión (RF-17, RF-18)

```
              POST válido                POST válido
 [Sesión con 0] ─────────► [Sesión con n] ─────────► [Sesión con n+1]
      ▲   │ POST inválido        │ POST inválido
      │   └────(sin cambio)──────┘
   DELETE /api/repartos/{id} (n → n−1, si el id existe)
```

| Transición | Resultado esperado | Caso |
|---|---|---|
| Estado inicial | contador = 0 | SES-01 |
| Reparto válido (cualquier modo) | contador +1 y se puede repartir otra cuenta | SES-02 |
| Intento inválido | contador sin cambio (transición inválida) | SES-03 |
| `DELETE /api/repartos/{id}` | 204 sin cuerpo; el reparto deja de existir (404) y el contador baja en uno; los ids no se reutilizan | SES-04, SES-10 |
| Transición no válida por método | `405` con cabecera `Allow`, sin efectos | HTT-02, HTT-03 |

---

## 7. Matriz de trazabilidad: requisito → casos

Los identificadores **IGU/CON/RED/OPC/SES/CTR/HTT/SEG/PRO** son los de `api/test_api_propinas.py` (cada método lleva su ID en el docstring). Los **CC-xx** son los casos manuales de consola (sección 8).

| Requisito | Resumen | Casos automatizados (API) | Casos manuales |
|---|---|---|---|
| RF-01 | Bienvenida y menú | No aplica a la API | CC-01 |
| RF-02 | Error de menú y volver a pedir | HTT-01, HTT-02 (analogía: ruta/método no válido) | CC-02 |
| RF-03 | Solicitar la cuenta | IGU-12, IGU-21 | CC-03 |
| RF-04 | Error si cuenta/consumo ≤ 0 o no numérico | IGU-20/21/22/23, IGU-50, CON-20, CON-22, HTT-04 | CC-09, CC-12 |
| RF-05 | Solicitar número de comensales | IGU-31, CON-05, CON-06, CON-20, CON-21 | CC-03, CC-05 |
| RF-06 | Error si comensales no es entero 1–50 | IGU-04, IGU-11, IGU-30, IGU-32 | CC-10, CC-15 |
| RF-07 | Pedir el consumo de cada comensal por su número | CON-05, CON-07, CON-22 | CC-05, CC-12 |
| RF-08 | Opciones 0/10/15/20 y personalizado | OPC-01/02/03, IGU-02, IGU-41 | CC-03, CC-07 |
| RF-09 | Error si el personalizado no está entre 0 y 50 | IGU-03, IGU-40, IGU-42, CON-30, OPC-03 | CC-11 |
| RF-10 | Propina = cuenta × % ÷ 100 | IGU-01/02/03/43, RED-01 | CC-03, CC-04 |
| RF-11 | Pago en iguales = (cuenta + propina) ÷ n | IGU-01, IGU-04, CON-40, RED-01 | CC-03, CC-04 |
| RF-12 | Cuenta = suma de consumos | CON-01, CON-02, RED-02 | CC-05, CC-06 |
| RF-13 | Pago por consumo = consumo + % de ese consumo | CON-01, CON-03, CON-40, CON-41, RED-02 | CC-05, CC-06 |
| RF-14 | Redondeo a dos decimales | IGU-08, IGU-09, CON-08, RED-01/02/04 | CC-04, CC-06 |
| RF-15 | Ajuste al primer comensal | IGU-05/06/07/10, CON-04, CON-41, RED-01/02/03/05 | CC-04, CC-06 |
| RF-16 | Mostrar cuenta, propina, total y pago de cada uno | IGU-01, CON-07, CTR-01/02/03, SES-05/06/07/08/09/11, RED-04 | CC-03 a CC-07 |
| RF-17 | Volver al menú tras cada resultado | SES-02 (se puede repartir otra cuenta) | CC-13 |
| RF-18 | Mostrar cuántas cuentas se repartieron y salir | SES-01/02/03/04/06/11, IGU-50, CTR-04 | CC-14, CC-16 |

**Cobertura de requisitos:** 17 de 18 requisitos tienen al menos un caso automatizado; RF-01 solo se prueba por consola. Los 18 tienen caso manual o automatizado.

Casos que no provienen de un RF sino de la calidad de la API: CTR-00 a CTR-05 (contrato), HTT-03 a HTT-12 (protocolo y límites), SEG-01 a SEG-06 (seguridad y concurrencia), PRO-01 a PRO-06 (propiedades de los métodos y tiempo).

---

## 8. Casos de prueba manuales de la aplicación de consola

Convención: se ejecuta la aplicación desde cero para cada caso (independencia). **Resultado obtenido:** se completa al ejecutar. Los resultados esperados están calculados a mano y verificados con la API.

| ID | Condición (RF) | Precondición | Entradas (en orden) | Resultado esperado | Obtenido |
|---|---|---|---|---|---|
| CC-01 | Bienvenida y menú (RF-01) | Aplicación recién iniciada | (ninguna) | Muestra bienvenida y menú con: partes iguales, según consumo, salir | |
| CC-02 | Opción de menú inválida (RF-02) | En el menú | `7`; `abc`; (vacío); `1` | Para cada valor inválido muestra mensaje de error y vuelve a pedir la opción; con `1` avanza a partes iguales | |
| CC-03 | Reparto igual exacto (RF-03/05/08/10/11/16) | En el menú | Opción iguales; cuenta `90`; propina `20 %`; comensales `3` | Cuenta 90.00; propina 18.00; total 108.00; comensales 1, 2 y 3 pagan 36.00 cada uno | |
| CC-04 | Reparto igual con ajuste de redondeo (RF-10/11/14/15) | En el menú | Iguales; cuenta `100`; propina `10 %`; comensales `3` | Propina 10.00; total 110.00; comensal 1 paga **36.66**; 2 y 3 pagan **36.67** (la suma es 110.00) | |
| CC-05 | Reparto por consumo exacto (RF-05/07/12/13) | En el menú | Según consumo; comensales `2`; consumo 1 `30`; consumo 2 `70`; propina `20 %` | Cuenta 100.00; propina 20.00; total 120.00; comensal 1 paga 36.00; comensal 2 paga 84.00. Pide cada consumo identificando el número del comensal | |
| CC-06 | Consumo con ajuste de redondeo (RF-12/13/14/15) | En el menú | Según consumo; comensales `3`; consumos `10`, `20.5`, `15.25`; propina `15 %` | Cuenta 45.75; propina 6.87; total 52.61; pagan **11.49**, 23.58 y 17.54 (el primero absorbe −0.01) | |
| CC-07 | Propina personalizada (RF-08) | En el menú | Iguales; cuenta `80`; opción personalizada `12.5`; comensales `2` | Propina 10.00; total 90.00; cada uno paga 45.00 | |
| CC-08 | Propina 0 % | En el menú | Iguales; cuenta `100`; `0 %`; comensales `1` | Propina 0.00; total 100.00; comensal 1 paga 100.00 | |
| CC-09 | Cuenta inválida (RF-04) | En iguales, pidiendo la cuenta | `0`; `-5`; `abc`; `100` | Cada uno de los tres primeros da mensaje de error y vuelve a pedir la cuenta; `100` se acepta | |
| CC-10 | Comensales inválidos (RF-06) | En iguales, pidiendo comensales | `0`; `51`; `2.5`; `abc`; `2` | Los cuatro primeros dan error y vuelven a pedir; `2` se acepta | |
| CC-11 | Porcentaje personalizado inválido (RF-09) | Eligiendo propina personalizada | `-1`; `51`; `abc`; `25` | Los tres primeros dan error y vuelven a pedir; `25` se acepta | |
| CC-12 | Consumo inválido (RF-04/07) | En consumo con 2 comensales | consumo 1 `30`; consumo 2 `0`; luego `70` | Muestra error y vuelve a pedir **el consumo del comensal 2** (no reinicia el del 1); con `70` continúa | |
| CC-13 | Volver al menú (RF-17) | Se acaba de mostrar un resultado | (ninguna) | La aplicación vuelve al menú sin cerrarse | |
| CC-14 | Salir con cuentas repartidas (RF-18) | Se repartieron 2 cuentas (un reparto de cada tipo) | Opción salir | Muestra "2" cuentas repartidas, se despide y termina | |
| CC-15 | 50 comensales (RF-06, valor límite) | En iguales | Cuenta `99.99`; `15 %`; comensales `50` | Propina 15.00; total 114.99; la suma de los 50 pagos es 114.99; el comensal 1 paga 2.29 y los demás 2.30 | |
| CC-16 | Salir sin repartir (RF-18) | Aplicación recién iniciada | Opción salir | Muestra 0 cuentas repartidas y se despide | |

---

## 9. Criterios

### 9.1 Criterios de entrada (se puede empezar a ejecutar)
- Requisitos RF-01 a RF-18 disponibles y supuestos A-01 a A-10 registrados.
- API compilada/importable y la suite corre contra una instancia local en puerto libre.
- Entorno: Python 3.9 o superior (se usó 3.12) y ninguna dependencia externa.

### 9.2 Criterios de salida (se puede dar por terminada la prueba)
| Criterio | Meta | Resultado |
|---|---|---|
| Requisitos con al menos un caso diseñado | 18/18 | 18/18 |
| Casos automatizados ejecutados | 100 % | 87/87 |
| Casos automatizados que pasan | 100 % | 87/87 |
| Defectos críticos o mayores abiertos | 0 | 0 |
| Cinco capas verificadas en cada endpoint (estado, cabeceras, estructura, valores, efectos) | 6/6 endpoints | 6/6 (SES-11 recorre el ciclo completo) |
| Ejecuciones consecutivas estables (sin intermitencias) | ≥ 10 | 12 |
| Mutantes detectados por la suite | ≥ 90 % | 31/31 (100 %) |
| Casos manuales de consola ejecutados | 100 % | **Pendiente** (requiere la aplicación de consola) |

### 9.3 Criterios de suspensión y reanudación
- **Suspender** si el servidor no arranca, si más del 20 % de los casos fallan por un mismo defecto, o si cambia un requisito durante la ejecución.
- **Reanudar** cuando el defecto bloqueante esté corregido y la prueba de confirmación pase; luego se repite la suite completa (regresión).

---

## 10. Gestión de la ejecución y de los defectos

### 10.1 Entorno y cómo ejecutar

| Elemento | Valor |
|---|---|
| Sistema | Windows 11 |
| Lenguaje | Python 3.12 (mínimo 3.9) |
| Servidor | `http.server.ThreadingHTTPServer` en `127.0.0.1`, puerto libre elegido por el sistema |
| Datos | En memoria; reinicio en cada prueba |

Buenas prácticas de entorno (Sesión 07): se trabaja en un entorno virtual (`python -m venv .venv`); como no hay dependencias externas, `requirements.txt` solo declara Python 3.9 o superior. La primera celda del cuaderno imprime `sys.executable` y la versión de Python para confirmar que se usa el intérprete esperado. No se usa Selenium: la API se prueba por HTTP, sin navegador.

```powershell
cd Entregables_Grupo14\api
python -m unittest test_api_propinas -v      # suite completa (87 casos)
python analisis_de_mutantes.py               # 31 mutantes
python servidor_propinas.py                  # levanta la API en http://127.0.0.1:8000
```

### 10.1.1 Qué se adopta de la Sesión 07 y qué no

La Sesión 07 enseña Selenium WebDriver, una herramienta para automatizar páginas web. Aquí no hay página: el sistema es una aplicación de consola con una API HTTP/JSON, y el propio material de la sesión indica que Selenium no es la herramienta para probar APIs. Por eso se separa lo que depende de Selenium de lo que es disciplina de trabajo.

| Contenido de la Sesión 07 | Decisión | Motivo |
|---|---|---|
| Componentes: WebDriver, IDE y Grid | No se adopta | Automatizan navegadores; no hay UI web |
| Protocolo W3C, drivers y Selenium Manager | No se adopta | Infraestructura de Selenium; aquí no hay navegador |
| Primer script (`get`, `title`, `back`, ventanas) | No se adopta | No hay páginas que abrir ni historial que recorrer |
| Límites de Selenium (APIs, escritorio) | Se usa como argumento | Justifica elegir `unittest` + `urllib` para la API |
| Entorno virtual, `requirements.txt`, intérprete del editor, diagnóstico, cierre garantizado, tabla de errores comunes | **Se adopta** | Es la parte de "cómo trabajar", independiente de la herramienta |

| # | Práctica de la Sesión 07 | Equivalente en este proyecto |
|---|---|---|
| 1 | Entorno virtual y `pip freeze > requirements.txt` | Mismo entorno virtual; sin dependencias externas, `requirements.txt` solo documenta Python 3.9 o superior |
| 2 | Editor y kernel apuntando al intérprete del venv | Igual; el kernel del `.ipynb` debe ser el del `.venv` |
| 3 | Diagnóstico: versión, `sys.executable`, comprobar que el navegador abre | Primera celda del cuaderno: versión, `sys.executable` y, tras encender el servidor, una petición de prueba a `/api/stats` |
| 4 | Cierre garantizado (`driver.quit()` en `finally`) | `servidor.shutdown()` en `try/finally`, y apagado previo al reejecutar la celda |
| 5 | Tabla de errores comunes | Sección 10.5 |

### 10.1.2 Preparación paso a paso

| Paso | Acción | Detalle |
|---|---|---|
| 1 | Crear el entorno virtual | `python -m venv .venv` |
| 2 | Activarlo | PowerShell: `.venv\Scripts\Activate.ps1` · macOS y Linux: `source .venv/bin/activate` |
| 3 | Dejar constancia de versiones | `python -m pip freeze > requirements.txt` (queda sin dependencias) |
| 4 | Comprobar el intérprete | La ruta que imprime el diagnóstico debe contener `.venv` |
| 5 | Arrancar la API en un puerto libre | `python servidor_propinas.py` (puerto 8000) o la celda del cuaderno (puerto libre automático) |
| 6 | Petición de prueba | `GET /api/stats` debe responder 200 con `{"cuentas_repartidas": 0}` |
| 7 | Ejecutar las pruebas | `python -m unittest test_api_propinas -v` |

### 10.2 Proceso de defectos (Sesión 8)
Estados: **Nuevo → Asignado → Corregido → Verificado (prueba de confirmación) → Cerrado**, con retorno a *Reabierto* si la confirmación falla. Tras cada corrección se repite la suite completa (regresión).

Campos del informe: id, título, fecha, autor, objeto de prueba, entorno, pasos para reproducir, resultado esperado, resultado real, severidad, prioridad, estado, referencias.

| Severidad (impacto en el producto) | Criterio en este proyecto |
|---|---|
| Crítica | Importes mal calculados o pagos que no suman el total |
| Alta | Se acepta un dato inválido o se rechaza uno válido |
| Media | Código de estado, cabecera o mensaje incorrecto |
| Baja | Texto o formato sin efecto en el cálculo |

Prioridad (orden de corrección): **P1** inmediata, **P2** antes de la entrega, **P3** si hay tiempo. La asigna quien reporta y la confirma el responsable del proyecto.

### 10.3 Resultados de la ejecución (2026-12-09)

| Métrica | Valor |
|---|---|
| Casos automatizados | 87 (IGU 24 · CON 14 · HTT 12 · SES 11 · CTR 6 · SEG 6 · PRO 6 · RED 5 · OPC 3) |
| Subcasos (`subTest`) por tablas de datos | cientos (150 + 150 aleatorios con oráculo, 300 de *fuzzing*) |
| Resultado | 87 OK, 0 fallos, 0 errores |
| Estabilidad | 12 ejecuciones consecutivas sin intermitencias; ≈ 6 s cada una |
| Análisis de mutantes | 31 introducidos, 31 detectados |

**Defecto encontrado por las pruebas y corregido**

| Campo | Contenido |
|---|---|
| ID | DEF-001 |
| Título | Respuestas 405 y 413 se pierden: el cliente recibe "conexión abortada" en vez del código de estado |
| Objeto / entorno | API v1.0, Windows 11, Python 3.12, `urllib` |
| Detectado por | HTT-12 (cuerpo de 65 537 bytes, valor límite) y, de forma intermitente, CTR-05 y HTT-02 (`PATCH`/`PUT` con cuerpo sobre una ruta que no lo usa) |
| Pasos para reproducir | Enviar `POST /api/repartos/iguales` con un cuerpo de 65 537 bytes, o `PATCH /api/stats` con `{"x": 1}`, y leer la respuesta (falla en algunas ejecuciones) |
| Resultado esperado | `405` (o `413`) con su cuerpo JSON de error |
| Resultado real | `ConnectionAbortedError [WinError 10053]` en el cliente, de forma intermitente |
| Causa raíz | El servidor respondía y cerraba la conexión **sin leer el cuerpo que el cliente aún enviaba**; el sistema operativo reinicia la conexión y la respuesta no llega |
| Severidad / prioridad | Alta / P1 (un cliente real no podría ver el motivo del rechazo) |
| Corrección | `_descartar_cuerpo()` lee y descarta (hasta 1 MB) el cuerpo no usado antes de responder |
| Verificación | Prueba de confirmación: HTT-06, HTT-12, HTT-02 y CTR-05 en verde; regresión: 12 ejecuciones consecutivas sin fallos |
| Estado | **Cerrado** |

**Hallazgo sobre la suite (no sobre la API).** El primer análisis de mutantes dejó vivo M04 (aceptar cuenta 0 se escondía detrás del chequeo de "redondea a 0.00"). Se añadió IGU-23, que exige el mensaje "mayor que cero" de RF-04. Resultado final: 0 sobrevivientes.

### 10.4 Métricas de seguimiento
Casos ejecutados / diseñados; casos que pasan; defectos por severidad y por área (validación, cálculo, protocolo); cobertura de requisitos (sección 7); mutantes detectados; estabilidad (ejecuciones sin intermitencias).

### 10.5 Errores de entorno frecuentes

Adaptación de la tabla de errores comunes de la Sesión 07.

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `ModuleNotFoundError` al abrir el cuaderno | El editor o el kernel no usa el intérprete del `.venv` | Seleccionar el intérprete del `.venv` y comprobar que `sys.executable` lo contiene |
| `Address already in use` (Linux, macOS) o `WinError 10048` (Windows) | Puerto ocupado o servidor anterior sin apagar | Elegir otro puerto libre (`iniciar_servidor(0)`) o detener el proceso anterior |
| `ConnectionRefusedError` en una prueba | El servidor no está en marcha o el puerto no coincide | Hacer `GET /api/stats` antes de lanzar la suite |
| `ConnectionAbortedError` `WinError 10053` intermitente | El servidor responde sin leer el cuerpo enviado (DEF-001) | Ya corregido con `_descartar_cuerpo()`; si reaparece, revisar esa función |
| Procesos de Python acumulados tras varias ejecuciones | Pruebas que fallaron sin apagar el servidor | Apagar siempre en `finally`; cerrar a mano los sobrantes |
| Una prueba pasa sola pero falla con la suite completa | Dependencia del orden o de datos de otra prueba | `reiniciar_datos()` en `setUp` y revisar el estado inicial |

---

## 11. Riesgos

| ID | Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|---|
| R-01 | Los supuestos A-01 a A-10 no coinciden con lo que espera el docente o cliente (en especial el redondeo) | Media | Alto | Confirmarlos temprano; cada uno es una prueba que se cambia en una línea |
| R-02 | El código de la consola no está disponible, y los RF de interfaz quedan sin ejecutar | Alta | Medio | Casos manuales CC-01 a CC-16 listos; la API cubre la lógica compartida |
| R-03 | Errores de punto flotante en el dinero | Media | Alto | La API usa `Decimal`; la suite compara en centavos enteros y con un oráculo de fracciones |
| R-04 | Pruebas intermitentes por red o concurrencia | Baja | Medio | Servidor local en puerto libre; 12 ejecuciones estables; DEF-001 resuelto |
| R-05 | Pruebas que dependen del orden | Baja | Medio | Accesorio fresco en cada `setUp`; PRO-06 |
| R-06 | Sin autenticación, cualquier cliente local puede eliminar repartos (`DELETE /api/repartos/{id}`) | Media | Bajo | Fuera de alcance por diseño; documentado. Con usuarios reales se necesitaría API1/API2 |
| R-07 | La suite pasa pero no detecta defectos reales | Media | Alto | Análisis de mutantes (31/31) y oráculo independiente |
| R-08 | Poco tiempo antes de la entrega final (semanas 15–16) | Media | Medio | Automatización ya terminada; solo queda ejecutar lo manual |

---

## 12. Roles, cronograma y entregables

### 12.1 Roles

| Rol | Responsabilidad | Responsable |
|---|---|---|
| Líder de pruebas | Plan, seguimiento, criterios de salida | David Agudelo Arboleda |
| Diseñador de casos | Particiones, límites, tabla de decisión, casos manuales | Sebastián Cadavid Ahumada |
| Automatizador | API y suite `unittest`, análisis de mutantes | David Agudelo Arboleda |
| Ejecutor / reportador | Casos manuales de consola, informes de defectos | Integrante 3 |

### 12.2 Cronograma

| Actividad | Fecha | Estado |
|---|---|---|
| Análisis de requisitos y supuestos | hasta 2026-12-09 | Hecho |
| Diseño de casos y plan (este documento) | 2026-12-09 | Hecho |
| Desarrollo de la API y automatización (87 casos) | 2026-12-09 | Hecho |
| Ejecución de la suite y análisis de mutantes | 2026-12-09 | Hecho |
| Ejecución de los casos manuales de consola (CC-01 a CC-16) | semana 16 (10–16/12/2026) | Pendiente |
| Revisión del grupo y entrega final | semana 16 | Pendiente |

(Calendario del curso: seguimiento #2 del proyecto del 3 al 9 de diciembre de 2026; asesorías del proyecto final semanas 15 y 16.)

### 12.3 Entregables de la prueba

| Entregable | Archivo |
|---|---|
| Plan de pruebas | `Entregable1_Plan_de_Pruebas.md` |
| API | `api/servidor_propinas.py`, `api/openapi.yaml` |
| Cuaderno de la Tarea 2 (API y suite) | `Entregable2_API_Propinas.ipynb` |
| Casos de prueba automatizados | `api/test_api_propinas.py` |
| Análisis de mutantes | `api/analisis_de_mutantes.py` |
| Informe de ejecución y defectos | Sección 10 de este plan |
| Guía de uso | `api/README.md` |

---

## 13. Aprobaciones

| Nombre | Rol | Firma | Fecha |
|---|---|---|---|
| David Agudelo Arboleda | Líder de pruebas | | |
| Docente del curso | Docente / cliente | | |
