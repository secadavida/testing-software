# Plan de pruebas — Propinas y división de cuenta

**Proyecto 14 · Grupo 14 · Testing de Software (3011418) · Facultad de Minas, Sede Medellín**

| Campo | Valor |
|---|---|
| Identificador del documento | PP-G14-001 |
| Versión del plan | 1.0 |
| Estado | Borrador para revisión del grupo |
| Fecha | 2026-12-09 |
| Autores | David Agudelo Arboleda, Sebastián Cadavid Ahumada, Tomás Murillo Aristizábal |
| Estructura | Metodología de planificación de pruebas de la Sesión 07 (notebook *Test Planning — Punto y Fama*): fases 1 a 16 y documento del plan en 11 secciones |
| Entregable relacionado | Entregable #2: API y pruebas de API (carpeta `api/` y cuaderno) |

> **Nota sobre la plantilla.** Este plan sigue la metodología del notebook de la Sesión 07 del curso (`Sesion07_Punto_y_Fama_Test_Planning_v01_1.ipynb`): objetivos medibles, alcance, enfoque (los siete tipos de prueba), análisis de riesgos con **FMEA/RPN**, recursos y estimación **PERT**, cronograma, diseño de casos con las tres técnicas de caja negra, datos de prueba en cuatro categorías, ejecución automatizada con `unittest`, matriz de trazabilidad, gestión de defectos en siete pasos y criterios de parada. La parte de **pruebas de API** reutiliza la guía de la Sesión 10. El documento se cierra con las 11 secciones que propone ese notebook (sección 15 del plan).

---

## Fases del plan (orden de trabajo)

Igual que en el notebook de la Sesión 07, cada fase usa lo que produjo la anterior:

```
 1 Objetivos -> 2 Alcance -> 3 Enfoque -> 4 Riesgos -> 5 Recursos -> 6 Cronograma
                                                                        |
                                                                        v
 10 Trazabilidad <- 9 Ejecución <- 8 Datos de prueba <- 7 Casos de prueba
      |
      v
 11 Defectos -> 12 Criterios de parada -> 13 Revisión -> 14 Documento del plan
```

---

## 1. Introducción y sistema bajo prueba

### 1.1 Propósito
Definir qué se va a probar, cómo, con qué criterios, con qué recursos y con qué riesgos, para el sistema **Propinas y división de cuenta** (proyecto 14). El plan es el contrato entre quienes prueban y quienes evalúan: dice cuándo se considera terminada la prueba y qué evidencia se entrega. Como en el notebook de la Sesión 07, el plan forma parte del ciclo de vida del software (SDLC): se escribe antes de probar y se actualiza durante el proyecto.

### 1.2 El sistema bajo prueba (SUT)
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
| Fuera de alcance | Impuestos, descuentos y pagos reales |

### 1.3 Requisitos del sistema

Cada requisito tiene un identificador para poder rastrearlo (como REQ-01… en el notebook de la Sesión 07). La última columna marca los **requisitos críticos** (cálculo de dinero y validación): deben quedar al 100 % verificados antes de liberar (ver sección 12).

| Requisito | Descripción | Crítico |
|---|---|---|
| RF-01 | Bienvenida y menú | No |
| RF-02 | Error de menú y volver a pedir la opción | No |
| RF-03 | Solicitar la cuenta | No |
| RF-04 | Error si cuenta/consumo ≤ 0 o no numérico | **Sí** |
| RF-05 | Solicitar el número de comensales | No |
| RF-06 | Error si comensales no es entero entre 1 y 50 | **Sí** |
| RF-07 | Pedir el consumo de cada comensal por su número | No |
| RF-08 | Opciones 0/10/15/20 % y personalizado | No |
| RF-09 | Error si el porcentaje personalizado no está entre 0 y 50 | **Sí** |
| RF-10 | Propina = cuenta × % ÷ 100 | **Sí** |
| RF-11 | Pago en iguales = (cuenta + propina) ÷ n | **Sí** |
| RF-12 | Cuenta = suma de consumos | **Sí** |
| RF-13 | Pago por consumo = consumo + % de ese consumo | **Sí** |
| RF-14 | Redondeo a dos decimales | **Sí** |
| RF-15 | Ajuste de la diferencia al primer comensal | **Sí** |
| RF-16 | Mostrar cuenta, propina, total y el pago de cada uno | No |
| RF-17 | Volver al menú tras cada resultado | No |
| RF-18 | Mostrar cuántas cuentas se repartieron y salir | No |

### 1.4 Objetos de prueba concretos

| ID | Objeto | Descripción | Cómo se prueba |
|---|---|---|---|
| OP-1 | **API REST de Propinas** v1.0 (`api/servidor_propinas.py`) | Expone por HTTP/JSON la lógica de negocio RF-03 a RF-18, según el Contrato de la Fase 0 del grupo | Automatizada: `unittest` + `urllib` (Sesión 10) |
| OP-2 | **Aplicación de consola** (modelo verbal, RF-01 a RF-18) | Menú, solicitud de datos y mensajes de error por consola | Manual guiada (sección 7.4) |

> **Supuesto A-00.** El código de la aplicación de consola no formó parte del material entregado; solo su modelo verbal y sus 18 requisitos. El plan supone que la consola y la API comparten las mismas reglas de cálculo y validación (el modelo verbal es el oráculo de ambas). Los requisitos exclusivos de la interfaz de texto (RF-01, RF-02 y la parte de menú de RF-17) se cubren con los casos manuales de la sección 7.4.

### 1.5 Referencias

1. Enunciado del proyecto: *14. Propinas y división de cuenta* (modelo verbal y requisitos RF-01 a RF-18).
2. Notebooks del curso: **Sesión 07 — *Planificación de pruebas: Punto y Fama*** (metodología de este plan), Sesión 05 (técnicas de caja negra), Sesión 08 (gestión de defectos), Sesión 10 (testing de APIs).
3. OWASP, *API Security Top 10 — 2023* (solo los riesgos aplicables, ver sección 3.4).
4. Documentación de `unittest` y `http.server` (biblioteca estándar de Python).

---

## 2. Objetivos de prueba

Un objetivo general es difícil de comprobar, así que cada uno se convierte en un objetivo **medible**: una métrica y un valor meta (método de la Sesión 07). Los resultados reales están en la sección 9.

| # | Objetivo | Métrica y meta |
|---|---|---|
| 1 | Cumplir los requisitos | Cada RF-01 a RF-18 tiene al menos un caso de prueba (manual o automatizado) |
| 2 | Identificar defectos | La suite y el análisis de mutantes encuentran los defectos sembrados; los reales se registran |
| 3 | Verificar el cálculo | Los importes de cada reparto coinciden con un oráculo independiente en 150 + 150 casos aleatorios |
| 4 | Asegurar la calidad de la API | Las cinco capas (estado, cabeceras, estructura, valores, efectos) se verifican en los 6 endpoints |
| 5 | Reducir el riesgo de fallos | ≥ 90 % de mutantes detectados; umbral logrado: 31/31 (100 %) |
| 6 | Asegurar robustez y seguridad | Ningún 5xx ante entradas hostiles (300 casos de *fuzzing*); riesgos OWASP aplicables cubiertos |
| 7 | Entregar con confianza | 100 % de requisitos críticos verificados y 0 defectos de severidad alta abiertos (sección 12) |

---

## 3. Enfoque de pruebas

### 3.1 Los siete enfoques

El notebook de la Sesión 07 nombra siete enfoques. Esta tabla dice cuáles se usan y por qué.

| Enfoque | ¿Se usa? | Justificación |
|---|---|---|
| **Caja negra** | Sí | Los RF son claros; de ellos salen la mayoría de los casos (particiones, límites, tabla de decisión) |
| **Caja blanca** | Parcial | La lógica de cálculo y validación es corta; su lectura orientó los casos de redondeo y de tope de valor |
| **Caja gris** | Sí | Se conoce el contrato y el esquema de la API sin depender de su implementación interna |
| **Manual** | Sí | Los RF de interfaz de consola (RF-01, RF-02, menú de RF-17) se prueban a mano (sección 7.4) |
| **Automatizado** | Sí | `unittest` + `urllib` ejecuta 87 casos sobre la API; base de la regresión |
| **Exploratorio** | Sí | *Fuzzing* con 300 combinaciones aleatorias de tipos y valores (SEG-04) |
| **Regresión** | Sí | La suite completa se repite tras cada corrección y en el análisis de mutantes |

Además: pruebas de **contrato** (esquema de cada respuesta), de **confirmación** (se repite la prueba que encontró un defecto) y una **señal de rendimiento** (umbral de 1 s por petición, Sesión 10).

### 3.2 Niveles de prueba

| Nivel | Qué verifica | Cómo |
|---|---|---|
| Componente (lógica de cálculo) | Fórmulas, redondeo, validadores | A través de la API, con oráculo independiente (RED-01/02) |
| Integración / API | Rutas, métodos, códigos de estado, cabeceras, contrato | `unittest` + `urllib`, 87 casos |
| Sistema (consola) | Flujos completos de usuario | 16 casos manuales (sección 7.4) |
| Aceptación | Los 18 RF cumplidos | Matriz de trazabilidad (sección 10) + criterios de parada (sección 12) |

### 3.3 Capas de verificación de cada respuesta
Siguiendo la Sesión 10: **estado** HTTP → **cabeceras** (`Content-Type`, `Location`, `Allow`) → **estructura** (esquema) → **valores** (importes calculados a mano) → **efectos** (el contador y la lista de repartos cambian, o no, según corresponda).

### 3.4 Seguridad (OWASP API Top 10, 2023)

| Riesgo | Aplica | Cobertura |
|---|---|---|
| API1 Autorización a nivel de objeto | No (sin usuarios) | — |
| API2 Autenticación rota | No | — |
| API3 Autorización a nivel de propiedad (asignación masiva) | **Sí** | SEG-01: el cliente no puede imponer `id`, `total`, `pagos` |
| API4 Consumo ilimitado de recursos | **Sí** | HTT-06/07/08/12 (tamaño y anidamiento), SEG-03 (números gigantes), tope por valor |
| API8 Configuración insegura | **Sí** | SEG-05: los errores no filtran trazas ni nombres internos |
| API5–7, 9–10 | No | — |

La regla ética se cumple: solo se prueba un sistema propio, en `127.0.0.1`.

### 3.5 Roles
El analista de pruebas diseña, automatiza y ejecuta; quien desarrolla la API corrige los defectos; el líder de pruebas aprueba el plan y los criterios de parada. El reparto nominal está en la sección 5.

---

## 4. Análisis de riesgos (FMEA)

Se usa **FMEA** (Análisis de Modos de Fallo y sus Efectos), como en la Sesión 07. Cada modo de fallo recibe tres notas de 1 a 10: **Severidad (S)**, **Ocurrencia (O)** y **Detección (D)** (10 = muy difícil de notar). El **RPN** (número de prioridad de riesgo) es S × O × D; un RPN alto se prueba primero.

| ID | Modo de fallo | Efecto | RF | S | O | D | RPN | Nivel | Mitigación / caso |
|---|---|---|---|---|---|---|---|---|---|
| R-01 | El redondeo no sigue el criterio esperado | Importes de dinero mal calculados | RF-14 | 9 | 5 | 6 | **270** | Alto | Supuesto A-01 probado; RED-01/02, IGU-08, mutante M01 |
| R-02 | La diferencia de redondeo no se ajusta y los pagos no suman el total | El total mostrado no cuadra | RF-15 | 9 | 5 | 5 | **225** | Alto | IGU-05/06/07/10, CON-04, RED-03/05, mutantes M07/M08/M09 |
| R-03 | Se acepta un dato inválido (cuenta ≤ 0, comensales fuera de 1–50, % fuera de 0–50) | Cálculo sobre datos imposibles | RF-04/06/09 | 8 | 5 | 4 | **160** | Alto | Particiones y límites (sección 7.1); mutantes M02–M06, M20 |
| R-04 | Errores de punto flotante en el dinero | Centavos perdidos o sobrantes | RF-14 | 7 | 4 | 5 | **140** | Medio | La API usa `Decimal`; la suite compara en centavos y con oráculo de fracciones |
| R-05 | La suite pasa pero no detecta defectos reales | Falsa confianza | — | 8 | 3 | 5 | **120** | Medio | Análisis de mutantes (31/31) y oráculo independiente |
| R-06 | Pruebas intermitentes por red o concurrencia | Resultados no repetibles | — | 5 | 4 | 5 | **100** | Medio | Servidor local en puerto libre; 12 ejecuciones estables; DEF-001 resuelto |
| R-07 | El código de la consola no está disponible | RF de interfaz sin ejecutar | RF-01/02/17 | 5 | 8 | 2 | **80** | Medio | Casos manuales CC-01 a CC-16 listos; la API cubre la lógica compartida |
| R-08 | Los supuestos A-01…A-10 no coinciden con lo que espera el cliente | Rechazo del criterio de redondeo o de validación | varios | 6 | 4 | 3 | **72** | Medio | Confirmar temprano; cada supuesto es una prueba que se cambia en una línea |
| R-09 | Pruebas que dependen del orden | Fallos espurios | — | 4 | 3 | 4 | **48** | Bajo | Accesorio fresco en cada `setUp`; PRO-06 |
| R-10 | Sin autenticación, cualquier cliente local puede eliminar repartos | Borrado no autorizado | — | 3 | 4 | 3 | **36** | Bajo | Fuera de alcance por diseño; documentado. Con usuarios reales se necesitaría API1/API2 |

Niveles: RPN ≥ 150 alto, 60–149 medio, < 60 bajo. Los riesgos de nivel alto y medio tienen casos de prioridad alta (sección 7).

---

## 5. Recursos y estimación

### 5.1 Recursos

| Tipo | Detalle |
|---|---|
| Personal | 1 analista de pruebas, 1 desarrollador de la API, 1 líder de pruebas |
| Herramientas | Python 3.9+ (se usó 3.12), `unittest`, `urllib`, `http.server`; sin dependencias externas |
| Infraestructura | Un computador personal; servidor local en `127.0.0.1`; no se necesita red externa |
| Datos | Valores calculados a mano y generados con semilla fija (14, 15, 16, 2026) |
| Presupuesto | Horas del equipo del curso (sin costo monetario externo) |

### 5.2 Estimación del esfuerzo (PERT)

Juicio experto con tres valores por actividad: optimista (O), más probable (M) y pesimista (P). El estimado **PERT** es (O + 4M + P) / 6.

| Actividad | O (h) | M (h) | P (h) | PERT (h) |
|---|---|---|---|---|
| Análisis de requisitos y supuestos | 2 | 3 | 5 | 3.2 |
| Diseño de casos (particiones, límites, tabla de decisión) | 3 | 5 | 8 | 5.2 |
| Desarrollo de la API | 4 | 6 | 10 | 6.3 |
| Automatización de la suite (87 casos) | 5 | 8 | 12 | 8.2 |
| Análisis de mutantes | 2 | 3 | 5 | 3.2 |
| Ejecución manual de consola (pendiente) | 1 | 2 | 4 | 2.2 |
| Redacción y revisión del plan | 2 | 4 | 6 | 4.0 |
| **Total estimado** | | | | **≈ 32.3 h** |

---

## 6. Cronograma

Una **dependencia** significa que una actividad no puede empezar hasta que termine otra. (Calendario del curso: seguimiento #2 del 3 al 9 de diciembre de 2026; asesorías del proyecto final semanas 15 y 16.)

| ID | Actividad | Responsable | Depende de | Inicio | Fin | Estado |
|---|---|---|---|---|---|---|
| A1 | Análisis de requisitos y supuestos | Analista | — | 2026-12-03 | 2026-12-09 | Hecho |
| A2 | Diseño de casos y plan (este documento) | Analista | A1 | 2026-12-09 | 2026-12-09 | Hecho |
| A3 | Desarrollo de la API | Desarrollador | A1 | 2026-12-09 | 2026-12-09 | Hecho |
| A4 | Automatización (87 casos) | Analista | A2, A3 | 2026-12-09 | 2026-12-09 | Hecho |
| A5 | Ejecución de la suite y mutantes | Analista | A4 | 2026-12-09 | 2026-12-09 | Hecho |
| A6 | Ejecución manual de consola (CC-01 a CC-16) | Ejecutor | código de consola | semana 16 | semana 16 | Pendiente |
| A7 | Revisión del grupo y entrega final | Líder | A5 | semana 16 | semana 16 | Pendiente |

```
A1 ──► A2 ──► A4 ──► A5 ──► A7
  └──► A3 ──┘         A6 (bloqueada: falta el código de consola)
```

---

## 7. Diseño de casos de prueba

Se aplican las tres técnicas de caja negra de la Sesión 07: **partición de equivalencia**, **análisis de valores límite** y **tabla de decisión**. Se añaden, por ser una API, oráculo independiente, relación metamórfica, *fuzzing* y análisis de mutantes.

### 7.0 Ambigüedades del modelo verbal y supuestos adoptados

Al diseñar los casos aparecieron huecos en los requisitos. Cada uno se resolvió con un supuesto explícito, que además se prueba, para que un cambio de criterio rompa una prueba y no pase inadvertido. **Conviene confirmarlos con el docente o cliente** (riesgo R-08).

| ID | Hueco en el modelo verbal | Supuesto adoptado | Caso(s) |
|---|---|---|---|
| A-01 | No dice **cómo se redondea** | Mitad hacia arriba (comercial): 0.005 → 0.01 | IGU-08, RED-01/02, mutante M01 |
| A-02 | ¿Se acepta una cuenta con más de dos decimales (10.005)? | Sí; se redondea a dos decimales (RF-14) | IGU-09, CON-08 |
| A-03 | Una cuenta positiva que redondea a 0.00 (0.004) ¿es "mayor que cero"? | Se rechaza: el mínimo válido es 0.01 | IGU-20, CON-08, M20 |
| A-04 | ¿El porcentaje personalizado puede tener decimales (12.5)? | Sí, entre 0 y 50 inclusive | IGU-03, IGU-42 |
| A-05 | ¿"Entero" admite 3.0? | No; debe ser un entero | IGU-30 |
| A-06 | En consumo, ¿el ajuste de RF-15 se calcula contra cuenta + propina? | Sí: total = cuenta + propina; ajuste = total − suma de pagos | CON-04 |
| A-07 | No hay máximo de valor monetario | La API impone un tope de 1 000 000 000 por valor | IGU-20/22, SEG-03, M26 |
| A-08 | ¿Cuenta como "repartida" un intento rechazado? | No; solo los resultados mostrados | IGU-50, SES-03 |
| A-09 | ¿Puede un pago individual quedar en 0.00? | Sí, el ajuste lo deja en el primer comensal | IGU-10, RED-05 |
| A-10 | En consumo, ¿la propina total es la suma de las individuales? | No; se calcula sobre la cuenta y la diferencia se absorbe con RF-15 | CON-04, RED-02 |

### 7.1 Técnica 1 y 2: particiones y valores límite

**Cuenta y cada consumo** (RF-03, RF-04, RF-07)

| Partición | Válida | Representante / límites | Casos |
|---|---|---|---|
| Menor o igual a cero | No | −100; **0**; **−0.01** | IGU-20, CON-20 |
| Positiva que redondea a 0.00 | No (A-03) | 0.004 | IGU-20, CON-08 |
| Rango válido 0.01 – 1e9 | **Sí** | **0.01**; 0.005 (→0.01); 1; **1e9** | IGU-22 |
| Mayor que el tope | No (A-07) | **1e9 + 0.01** | IGU-20, CON-20 |
| Tipo incorrecto | No | "100", true, null, [100], {} | IGU-20, CON-20 |
| Ausente | No | sin el campo | IGU-21, CON-21 |

**Comensales** (RF-05, RF-06)

| Partición | Válida | Límites | Casos |
|---|---|---|---|
| Menor que 1 | No | **0**; −1 | IGU-30 |
| Rango válido 1 – 50 | **Sí** | **1**; 2; 49; **50** | IGU-32, IGU-04, IGU-11 |
| Mayor que 50 | No | **51**; 1000 | IGU-30 |
| No entero / otro tipo | No (A-05) | 2.5; 3.0; "3"; true; null | IGU-30 |
| Ausente | No | — | IGU-31 |

En el reparto según consumo la cantidad de comensales es la **longitud de la lista** `consumos`: vacía → 400; 1 → válido; 50 → válido (CON-06); 51 → 400 (CON-20).

**Porcentaje de propina** (RF-08, RF-09)

| Partición | Válida | Límites | Casos |
|---|---|---|---|
| Menor que 0 | No | **−0.01**; −1 | IGU-40 |
| Sugeridos 0, 10, 15, 20 | **Sí** | los cuatro | IGU-02, OPC-01/02 |
| Personalizado válido 0 – 50 | **Sí** | **0**; 0.01; 12.5; 49.99; **50** | IGU-42, IGU-43 |
| Mayor que 50 | No | **50.01**; 100 | IGU-40 |
| Tipo incorrecto / ausente | No | "10", true, null | IGU-40, IGU-41 |

### 7.2 Técnica 3: tabla de decisión — ¿se acepta la solicitud de reparto en partes iguales?

| Condición | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|
| Cuenta válida (> 0) | S | **N** | S | S | **N** |
| Comensales válidos (1–50) | S | S | **N** | S | **N** |
| Porcentaje válido (0–50) | S | S | S | **N** | S |
| **Acción** | Calcula y registra (201) | 400 sobre `cuenta` | 400 sobre `comensales` | 400 sobre `porcentaje` | 400 (se informa el primer error: `cuenta`) |
| Casos | IGU-01 | IGU-20 | IGU-30 | IGU-40 | combinados en SEG-04 |

Los datos inválidos no deben dejar efectos (no se crea el reparto ni cambia el contador): IGU-50.

### 7.3 Transición de estados de la sesión (RF-17, RF-18)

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
| Intento inválido | contador sin cambio | SES-03 |
| `DELETE /api/repartos/{id}` | 204 sin cuerpo; el reparto deja de existir (404), el contador baja, los ids no se reutilizan | SES-04, SES-10 |
| Método no válido | `405` con cabecera `Allow`, sin efectos | HTT-02, HTT-03 |

### 7.4 Casos de prueba manuales de la aplicación de consola

Convención: se ejecuta la aplicación desde cero para cada caso (independencia). Los resultados esperados están calculados a mano y verificados con la API. **Resultado obtenido:** se completa al ejecutar (pendiente: falta el código de consola, riesgo R-07).

| ID | Condición (RF) | Precondición | Entradas (en orden) | Resultado esperado | Obtenido |
|---|---|---|---|---|---|
| CC-01 | Bienvenida y menú (RF-01) | Aplicación recién iniciada | (ninguna) | Muestra bienvenida y menú: partes iguales, según consumo, salir | |
| CC-02 | Opción de menú inválida (RF-02) | En el menú | `7`; `abc`; (vacío); `1` | Cada valor inválido da error y vuelve a pedir; con `1` avanza a partes iguales | |
| CC-03 | Reparto igual exacto (RF-03/05/08/10/11/16) | En el menú | Iguales; cuenta `90`; propina `20 %`; comensales `3` | Cuenta 90.00; propina 18.00; total 108.00; cada uno paga 36.00 | |
| CC-04 | Reparto igual con ajuste (RF-10/11/14/15) | En el menú | Iguales; cuenta `100`; `10 %`; comensales `3` | Propina 10.00; total 110.00; comensal 1 paga **36.66**; 2 y 3 pagan **36.67** | |
| CC-05 | Consumo exacto (RF-05/07/12/13) | En el menú | Consumo; comensales `2`; `30` y `70`; propina `20 %` | Cuenta 100.00; propina 20.00; total 120.00; pagan 36.00 y 84.00; pide cada consumo por su número | |
| CC-06 | Consumo con ajuste (RF-12/13/14/15) | En el menú | Consumo; `10`, `20.5`, `15.25`; propina `15 %` | Cuenta 45.75; propina 6.87; total 52.61; pagan **11.49**, 23.58 y 17.54 | |
| CC-07 | Propina personalizada (RF-08) | En el menú | Iguales; cuenta `80`; personalizada `12.5`; comensales `2` | Propina 10.00; total 90.00; cada uno paga 45.00 | |
| CC-08 | Propina 0 % | En el menú | Iguales; cuenta `100`; `0 %`; comensales `1` | Propina 0.00; total 100.00; comensal 1 paga 100.00 | |
| CC-09 | Cuenta inválida (RF-04) | Pidiendo la cuenta | `0`; `-5`; `abc`; `100` | Los tres primeros dan error y vuelven a pedir; `100` se acepta | |
| CC-10 | Comensales inválidos (RF-06) | Pidiendo comensales | `0`; `51`; `2.5`; `abc`; `2` | Los cuatro primeros dan error; `2` se acepta | |
| CC-11 | Porcentaje personalizado inválido (RF-09) | Eligiendo personalizada | `-1`; `51`; `abc`; `25` | Los tres primeros dan error; `25` se acepta | |
| CC-12 | Consumo inválido (RF-04/07) | Consumo con 2 comensales | `30`; `0`; luego `70` | Error y vuelve a pedir el consumo del comensal 2 (no reinicia el del 1); `70` continúa | |
| CC-13 | Volver al menú (RF-17) | Tras mostrar un resultado | (ninguna) | Vuelve al menú sin cerrarse | |
| CC-14 | Salir con cuentas repartidas (RF-18) | Se repartieron 2 cuentas | Opción salir | Muestra "2" cuentas, se despide y termina | |
| CC-15 | 50 comensales (RF-06, límite) | En iguales | Cuenta `99.99`; `15 %`; comensales `50` | Propina 15.00; total 114.99; comensal 1 paga 2.29 y los demás 2.30; la suma es 114.99 | |
| CC-16 | Salir sin repartir (RF-18) | Aplicación recién iniciada | Opción salir | Muestra 0 cuentas y se despide | |

---

## 8. Datos de prueba

Como en la Sesión 07, los datos se clasifican en cuatro tipos. Fuente: valores escritos a mano y un generador con **semilla fija** (14, 15, 16, 2026), para que cualquier fallo se pueda repetir.

| Tipo | Qué son | Ejemplos en este proyecto | Casos |
|---|---|---|---|
| **Normales** | Valores típicos del uso diario | cuenta 90 con 20 % entre 3; consumos [30, 70] con 20 % | IGU-01, CON-01 |
| **Límite** | Valores en el borde de lo permitido | cuenta 0.01 y 1e9; comensales 1 y 50; porcentaje 0 y 50; cuerpo de 65 536 y 65 537 bytes | IGU-22/32/42, HTT-12 |
| **Negativos** | Valores inválidos que deben rechazarse | cuenta 0 o negativa; comensales 0, 51 o 2.5; porcentaje −0.01 o 50.01; tipos erróneos | IGU-20/30/40, CON-20 |
| **De error** | Valores que deben producir un mensaje específico | cuenta ≤ 0 → "mayor que cero"; posición del consumo inválido; JSON mal formado | IGU-23, CON-22, HTT-04 |

Además, dos conjuntos generados con semilla fija: 150 + 150 repartos aleatorios con oráculo independiente (RED-01/02) y 300 combinaciones de *fuzzing* (SEG-04).

---

## 9. Ejecución automatizada

Cada condición de prueba se implementa como un método `unittest` en `api/test_api_propinas.py`; cada método lleva su identificador en el docstring. **Accesorio fresco:** `reiniciar_datos()` en cada `setUp`, de modo que las pruebas son independientes y se pueden ejecutar en cualquier orden (PRO-06). La misma API y la misma suite están en el cuaderno `Entregable2_API_Propinas.ipynb`, que se ejecuta de arriba abajo.

### 9.1 Resumen de la suite (87 casos)

| Grupo | Casos | Qué cubre |
|---|---|---|
| OPC | 3 | Opciones de propina 0/10/15/20 y personalizado |
| IGU | 24 | Reparto en partes iguales: cálculo, validación, redondeo, ajuste |
| CON | 14 | Reparto según consumo: cálculo, validación, orden, relación metamórfica |
| RED | 5 | Redondeo e invariantes con oráculo independiente |
| SES | 11 | Contador, consulta, ciclo crear/consultar/eliminar, transición de estados |
| CTR | 6 | Contrato: esquema de cada respuesta |
| HTT | 12 | Protocolo HTTP: rutas, métodos, cuerpos y límites |
| SEG | 6 | Seguridad y robustez (OWASP), concurrencia, *fuzzing* |
| PRO | 6 | Propiedades de los métodos (GET/POST/DELETE) y tiempo de respuesta |

### 9.2 Resultados de la ejecución (2026-12-09)

| Objetivo (sección 2) | Métrica | Meta | Resultado |
|---|---|---|---|
| 1 | Requisitos con al menos un caso | 18/18 | 18/18 |
| 1 | Casos automatizados que pasan | 100 % | **87/87** |
| 3 | Casos aleatorios con oráculo | 150 + 150 | 150 + 150, todos coinciden |
| 4 | Cinco capas por endpoint | 6/6 | 6/6 (SES-11 recorre el ciclo completo) |
| 5 | Mutantes detectados | ≥ 90 % | **31/31 (100 %)** |
| 6 | Respuestas 5xx ante *fuzzing* | 0 | 0 en 300 casos |
| — | Estabilidad (ejecuciones sin intermitencias) | ≥ 10 | 12 consecutivas, ≈ 6 s cada una |
| — | Casos manuales de consola ejecutados | 100 % | **Pendiente** (falta el código de consola) |

### 9.3 Cómo ejecutar

```
cd entregables-grupo14-v2/api
python servidor_propinas.py                  # levanta la API en http://127.0.0.1:8000
python -m unittest test_api_propinas -v      # suite completa (87 casos)
python analisis_de_mutantes.py               # 31 mutantes
```

Buenas prácticas de entorno: entorno virtual (`python -m venv .venv`); como no hay dependencias externas, `requirements.txt` solo declara Python 3.9 o superior. Las pruebas arrancan su propio servidor en un puerto libre, así que no hace falta tener la API encendida. No se usa Selenium: no hay interfaz web, y la propia Sesión 07 indica que Selenium no es la herramienta para probar APIs; por eso la API se prueba por HTTP con `unittest` + `urllib`.

---

## 10. Matriz de trazabilidad: requisito → casos

Los identificadores **IGU/CON/RED/OPC/SES/CTR/HTT/SEG/PRO** son los de `api/test_api_propinas.py`. Los **CC-xx** son los casos manuales de consola (sección 7.4).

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
| RF-17 | Volver al menú tras cada resultado | SES-02 | CC-13 |
| RF-18 | Mostrar cuántas cuentas se repartieron y salir | SES-01/02/03/04/06/11, IGU-50, CTR-04 | CC-14, CC-16 |

**Cobertura de requisitos:** 17 de 18 tienen al menos un caso automatizado; RF-01 solo se prueba por consola. Los 18 tienen caso manual o automatizado.

Casos que no provienen de un RF sino de la calidad de la API: CTR-00 a CTR-05 (contrato), HTT-03 a HTT-12 (protocolo y límites), SEG-01 a SEG-06 (seguridad y concurrencia), PRO-01 a PRO-06 (propiedades y tiempo).

---

## 11. Gestión de defectos

Siete pasos, como en la Sesión 07: **1 Registro → 2 Clasificación → 3 Análisis (causa raíz) → 4 Asignación → 5 Corrección → 6 Verificación (confirmación + regresión) → 7 Cierre**. Si la verificación falla, el defecto se reabre.

Campos del informe: id, título, fecha, autor, objeto de prueba, entorno, pasos para reproducir, resultado esperado, resultado real, severidad, prioridad, estado, referencias.

| Severidad (impacto) | Criterio en este proyecto |
|---|---|
| Crítica | Importes mal calculados o pagos que no suman el total |
| Alta | Se acepta un dato inválido o se rechaza uno válido |
| Media | Código de estado, cabecera o mensaje incorrecto |
| Baja | Texto o formato sin efecto en el cálculo |

Prioridad: **P1** inmediata, **P2** antes de la entrega, **P3** si hay tiempo.

### 11.1 Defecto encontrado y cerrado

| Campo | Contenido |
|---|---|
| ID | DEF-001 |
| Título | Las respuestas 405 y 413 se pierden: el cliente recibe "conexión abortada" en vez del código de estado |
| Objeto / entorno | API v1.0, Windows 11, Python 3.12, `urllib` |
| Detectado por | HTT-12 (cuerpo de 65 537 bytes) y, de forma intermitente, CTR-05 y HTT-02 (`PATCH`/`PUT` con cuerpo sobre una ruta que no lo usa) |
| Pasos para reproducir | Enviar `POST /api/repartos/iguales` con 65 537 bytes, o `PATCH /api/stats` con `{"x": 1}`, y leer la respuesta |
| Resultado esperado | `405` (o `413`) con su cuerpo JSON de error |
| Resultado real | `ConnectionAbortedError [WinError 10053]` en el cliente, de forma intermitente |
| Causa raíz | El servidor respondía y cerraba la conexión sin leer el cuerpo que el cliente aún enviaba; el sistema operativo reinicia la conexión y la respuesta no llega |
| Severidad / prioridad | Alta / P1 |
| Corrección | `_descartar_cuerpo()` lee y descarta (hasta 1 MB) el cuerpo no usado antes de responder |
| Verificación | Confirmación: HTT-06, HTT-12, HTT-02 y CTR-05 en verde. Regresión: 12 ejecuciones consecutivas sin fallos |
| Estado | **Cerrado** |

**Hallazgo sobre la suite (no sobre la API).** El primer análisis de mutantes dejó vivo M04 (aceptar cuenta 0 se escondía detrás del chequeo de "redondea a 0.00"). Se añadió IGU-23, que exige el mensaje "mayor que cero" de RF-04. Resultado final: 0 sobrevivientes.

### 11.2 Análisis de mutantes

Es la versión automática del ejercicio "para seguir practicando" de la Sesión 10: se introduce un defecto en una copia de la API, se ejecuta la suite completa y se espera que alguna prueba falle. El script `api/analisis_de_mutantes.py` ejecuta 31 mutantes; la suite detecta los **31 (100 %)**. El detalle de cada mutante está en el Entregable #2, sección 6.

---

## 12. Criterios de parada

Los criterios se acuerdan antes de probar y se escriben en el plan, para que nadie discuta al final. Igual que en la Sesión 07, se usan tres:

| Criterio | Meta | Resultado | ¿Cumple? |
|---|---|---|---|
| Porcentaje de casos que pasan | ≥ 95 % | 87/87 = 100 % (automatizados) | Sí |
| Requisitos críticos verificados (todos sus casos pasan) | 100 % | RF-04/06/09/10/11/12/13/14/15 verificados por la API | Sí |
| Defectos de severidad alta abiertos | 0 | 0 (DEF-001 cerrado) | Sí |

**Decisión:** los tres criterios se cumplen para la API. Queda pendiente la ejecución manual de consola (CC-01 a CC-16), que depende del código de la aplicación de consola (riesgo R-07); hasta tenerlo, RF-01 y los flujos de menú quedan diseñados pero no ejecutados.

### 12.1 Criterios de entrada (se puede empezar a ejecutar)
- Requisitos RF-01 a RF-18 disponibles y supuestos A-01 a A-10 registrados.
- API importable y la suite corre contra una instancia local en puerto libre.
- Python 3.9 o superior; ninguna dependencia externa.

### 12.2 Suspensión y reanudación
- **Suspender** si el servidor no arranca, si más del 20 % de los casos fallan por un mismo defecto, o si cambia un requisito durante la ejecución.
- **Reanudar** cuando el defecto bloqueante esté corregido y la prueba de confirmación pase; luego se repite la suite completa (regresión).

---

## 13. Revisión y aprobación del plan

El plan es un **documento vivo**: se revisa con los interesados (el grupo, el analista y el docente como cliente) y cada cambio se vuelve a aprobar. Lista de revisión:

| Punto de la revisión | ¿Cumple? |
|---|---|
| Los objetivos de prueba están definidos y son medibles (7) | Sí |
| El alcance indica qué entra y qué no | Sí |
| El enfoque nombra los siete tipos de prueba y justifica cada uno | Sí |
| El análisis de riesgos usa FMEA con RPN | Sí |
| Los recursos y la estimación (PERT) están | Sí |
| El cronograma tiene actividades, responsables y dependencias | Sí |
| Los casos de prueba están diseñados con las tres técnicas | Sí |
| Los datos de prueba están en las cuatro categorías | Sí |
| La matriz de trazabilidad cubre los 18 RF | Sí |
| La gestión de defectos tiene los siete pasos | Sí |
| Los criterios de parada están acordados | Sí |

---

## 14. Roles y entregables

### 14.1 Roles

| Rol | Responsabilidad | Responsable |
|---|---|---|
| Líder de pruebas | Plan, seguimiento, criterios de parada | David Agudelo Arboleda |
| Diseñador de casos | Particiones, límites, tabla de decisión, casos manuales | Sebastián Cadavid Ahumada |
| Automatizador | API y suite `unittest`, análisis de mutantes | David Agudelo Arboleda |
| Ejecutor / reportador | Casos manuales de consola, informes de defectos | Tomás Murillo Aristizábal |

### 14.2 Entregables de la prueba

| Entregable | Archivo |
|---|---|
| Plan de pruebas | `Entregable1_Plan_de_Pruebas.md` |
| API | `api/servidor_propinas.py`, `api/openapi.yaml` |
| Cuaderno de la Tarea 2 (API y suite) | `Entregable2_API_Propinas.ipynb` |
| Casos de prueba automatizados | `api/test_api_propinas.py` |
| Análisis de mutantes | `api/analisis_de_mutantes.py` |
| Informe de ejecución y defectos | Secciones 9 y 11 de este plan; Entregable #2 |
| Guía de uso | `api/README.md` |

---

## 15. Documento del plan de pruebas (resumen en 11 secciones)

El notebook de la Sesión 07 cierra uniendo todo en un documento de once secciones. Este es ese resumen para Propinas y división de cuenta.

**Versión del plan:** 1.0 · **Estado:** Borrador para revisión · **Aprobado por:** (pendiente de firma) · **Fecha:** 2026-12-09

1. **Introducción.** API y consola que calculan la propina y reparten una cuenta entre comensales (partes iguales o según consumo), con redondeo a dos decimales y ajuste de la diferencia al primer comensal. Requisitos RF-01 a RF-18 (sección 1.3). Dentro del alcance: validación, cálculo, redondeo, presentación, sesión. Fuera: impuestos, descuentos, pagos, autenticación, carga, persistencia entre sesiones.
2. **Objetivos de prueba.** Siete objetivos medibles (sección 2): cobertura de RF, detección de defectos, cálculo correcto con oráculo, cinco capas por endpoint, ≥ 90 % de mutantes, 0 respuestas 5xx, 0 defectos altos abiertos.
3. **Enfoque de pruebas.** Caja negra (principal), caja blanca y gris parciales, manual (consola), automatizado (`unittest` + `urllib`), exploratorio (*fuzzing*) y regresión; más contrato, confirmación y señal de rendimiento.
4. **Cronograma.** Siete actividades (sección 6); automatización terminada; pendientes la ejecución manual de consola y la entrega final (semana 16). Esfuerzo estimado ≈ 32 h (PERT).
5. **Entorno de pruebas.** Un computador personal; Python 3.9+ (se usó 3.12), `unittest`, `http.server`, `urllib`; servidor local en `127.0.0.1`, puerto libre; sin red externa ni dependencias.
6. **Datos de prueba.** Cuatro tipos (normales, límite, negativos, de error) con semilla fija (sección 8); 150 + 150 casos con oráculo y 300 de *fuzzing*.
7. **Casos de prueba.** 87 casos automatizados (sección 9.1) y 16 manuales de consola (sección 7.4), diseñados con particiones, valores límite y tabla de decisión.
8. **Automatización.** `unittest` + `urllib`; 87 de 87 casos automatizados; las mismas pruebas sirven de regresión en cada ejecución y en el análisis de mutantes.
9. **Riesgos y problemas.** FMEA con 10 modos de fallo (sección 4); los de RPN alto (redondeo y ajuste) tienen casos de prioridad alta. Un defecto encontrado y cerrado: DEF-001.
10. **Reportes y comunicación.** Informe tras cada ejecución al grupo y al líder; formato: este documento con las tablas de resultados (secciones 9 y 11) y el Entregable #2.
11. **Conclusión.** La API pasa 87 de 87 casos, detecta 31 de 31 mutantes y encontró un defecto real (DEF-001, cerrado). Se cumplen los tres criterios de parada para la API. Queda pendiente la ejecución manual de consola y confirmar con el docente los supuestos A-01 a A-10. Con eso, se recomienda la entrega.

---

## 16. Herramientas

Como en el notebook de la Sesión 07, todo se hizo con Python y su biblioteca estándar para ver cada técnica en funcionamiento. En un proyecto real se usarían herramientas especializadas; esta tabla las relaciona (solo informativa).

| Técnica de este plan | Sección | Herramientas reales equivalentes |
|---|---|---|
| Análisis de riesgos (FMEA) | 4 | Hojas de cálculo; módulos de riesgo de Jira |
| Estimación (PERT) | 5 | Hojas de cálculo; datos históricos en Jira |
| Diseño de casos | 7 | TestRail, Xray, Zephyr |
| Automatización de API | 9 | Postman/Newman, REST-assured, pytest + requests |
| Análisis de mutantes | 11.2 | mutmut, Cosmic Ray (Python) |
| Gestión de defectos | 11 | Jira, Bugzilla, GitHub Issues |

---

## 17. Aprobaciones

| Nombre | Rol | Firma | Fecha |
|---|---|---|---|
| David Agudelo Arboleda | Líder de pruebas | | |
| Docente del curso | Docente / cliente | | |
