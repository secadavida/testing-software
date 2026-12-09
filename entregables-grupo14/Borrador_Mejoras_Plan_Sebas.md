# Borrador de mejoras para el Plan de Pruebas de Sebas

Documento de trabajo para pegar en el Google Doc del plan (`Plan_de_Pruebas_Grupo14.docx`). Cada bloque indica **dónde va**, **qué problema resuelve** y el **texto listo para pegar**. Se respeta la numeración y el estilo de su plan (secciones 1 a 7). Los IDs de casos automatizados (IGU, CON, RED, OPC, SES, CTR, HTT, SEG, PRO) son los de `entregables-grupo14/api/test_api_propinas.py`; si el grupo usa otra suite, hay que cambiarlos por los de esa suite.

## 0. Resumen de qué se cambia

| # | Dónde | Cambio | Por qué |
|---|---|---|---|
| 1 | 1.2 matriz de trazabilidad | Reemplazar la columna "API" por IDs de casos | Hoy llega a "sección 4.1", no a un caso; no demuestra cobertura |
| 2 | 1.3 supuestos | Fijar la regla de empates de redondeo (mitad hacia arriba) y agregar el caso E | Era el único supuesto dudoso sin caso de prueba |
| 3 | 1.4 fuera de alcance | Corregir "Rendimiento" y "Seguridad avanzada" | Se contradicen con el umbral de 1 s y con las pruebas de booleanos y cuerpos inválidos |
| 4 | 2.2 y 3.1 | Aclarar `requirements.txt` | Dice "queda vacío" pero se pide `pip freeze` |
| 5 | 4 | Añadir 4.4 Seguridad y robustez | Cubre OWASP API 2023 en lo que aplica |
| 6 | 5 | Añadir CM-12 a CM-16 | Más cobertura de reintentos, empates y contador |
| 7 | 6 | Añadir criterios 6 a 9 (mutantes, estabilidad, defectos, manuales) | Hoy los criterios no miden resultados |
| 8 | Nueva sección 8 | Suspensión y reanudación | Falta en el plan |
| 9 | Nueva sección 9 | Ejecución, resultados y defectos | No hay evidencia de que algo se ejecutó |
| 10 | Nueva sección 10 | Roles, cronograma y entregables | Faltan |
| 11 | Portada | Autores y formato de entrega | Falta lista de integrantes; el PRD pide Google Docs con copia PDF/MD en `docs/` |

---

## 1. Matriz de trazabilidad (sección 1.2): columna "API" con IDs

**Reemplaza la columna "API" completa.** La columna "Consola" queda como está.

| RF | API (casos automatizados) |
|---|---|
| RF-01 | — |
| RF-02 | HTT-01, HTT-02 (analogía: ruta o método no válido) |
| RF-03 | IGU-12, IGU-21 |
| RF-04 | IGU-20, IGU-21, IGU-22, IGU-23, IGU-50, CON-20, CON-22, HTT-04 |
| RF-05 | IGU-31, CON-05, CON-06, CON-20, CON-21 |
| RF-06 | IGU-04, IGU-11, IGU-30, IGU-32 |
| RF-07 | CON-05, CON-07, CON-22 |
| RF-08 | OPC-01, OPC-02, OPC-03, IGU-02, IGU-41 |
| RF-09 | IGU-03, IGU-40, IGU-42, CON-30, OPC-03 |
| RF-10 | IGU-01, IGU-02, IGU-03, IGU-43, RED-01 |
| RF-11 | IGU-01, IGU-04, CON-40, RED-01 |
| RF-12 | CON-01, CON-02, RED-02 |
| RF-13 | CON-01, CON-03, CON-40, CON-41, RED-02 |
| RF-14 | IGU-08, IGU-09, CON-08, RED-01, RED-02, RED-04 |
| RF-15 | IGU-05, IGU-06, IGU-07, IGU-10, CON-04, CON-41, RED-01, RED-02, RED-03, RED-05 |
| RF-16 | IGU-01, CON-07, CTR-01, CTR-02, CTR-03, SES-05 a SES-09, SES-11, RED-04 |
| RF-17 | SES-02 |
| RF-18 | SES-01, SES-02, SES-03, SES-04, SES-06, SES-11, IGU-50, CTR-04 |

Añadir debajo de la tabla:

> **Cobertura.** 17 de los 18 requisitos tienen al menos un caso automatizado; RF-01 solo se verifica por consola (CM-01). Los 18 tienen caso manual o automatizado. Los casos CTR-00 a CTR-05, HTT-03 a HTT-12, SEG-01 a SEG-06 y PRO-01 a PRO-06 no provienen de un RF sino de la calidad de la API (contrato, protocolo, seguridad, propiedades de los métodos).

---

## 2. Supuestos (sección 1.3): empates de redondeo

**Reemplaza la fila "Redondeo de empates exactos".**

| Punto | Qué dice la especificación | Tratamiento en el plan |
|---|---|---|
| Redondeo de empates exactos (x,xx5) | No fija regla de desempate | Se adopta **mitad hacia arriba** (0,005 pasa a 0,01), con aritmética decimal exacta y no en coma flotante. Se prueba en el caso E (sección 4.2) y en los casos IGU-08 e IGU-09. Queda como decisión a confirmar con el docente |

**Añadir a la tabla de la sección 4.2 el caso E:**

| Caso | Entrada | Cuenta / propina / total | Pagos esperados | Qué demuestra |
|---|---|---|---|---|
| E. Empate exacto | Cuenta 0,10; 15 %; 1 comensal | 0,10 / 0,02 / 0,12 | 0,12 | La propina 0,015 es un empate exacto: con mitad hacia arriba da 0,02. En coma flotante podría dar 0,01 |

**Sustituir la frase** "Los casos del plan evitan empates exactos" **por** "Los empates exactos tienen un caso propio (E)". Con eso, el plan deja de dejar sin probar justo el redondeo que más errores produce.

---

## 3. Fuera de alcance (sección 1.4): corregir contradicciones

**Reemplaza las filas "Rendimiento" y "Seguridad avanzada".**

| Aspecto | Motivo |
|---|---|
| Rendimiento y carga | Quedan fuera pruebas de carga y de estrés. Solo se mantiene una señal de degradación grave: cada operación responde en menos de 1 s (PRO-05) |
| Seguridad avanzada | Autenticación, autorización y cifrado quedan fuera: la especificación no los contempla. Sí se prueba la robustez de la entrada (sección 4.4): cuerpos muy grandes, cadenas de ataque donde va un número, campos que el cliente no debe controlar |

---

## 4. Entorno (secciones 2.2 y 3.1): `requirements.txt`

**Sustituir** "requirements.txt queda vacío" **por:**

> Sin dependencias externas, `requirements.txt` contiene solo un comentario con la versión mínima de Python (3.9). No es necesario ejecutar `pip freeze`: no habría nada que fijar. Si en el futuro se añade una dependencia, entonces sí se registra con `pip freeze`.

**En 3.1, paso 3,** cambiar a: "Dejar constancia de la versión mínima de Python en `requirements.txt` (comentario)".

---

## 5. Nueva sección 4.4: Seguridad y robustez

Va después de 4.3. Aplica OWASP API Security Top 10 (2023) en lo que corresponde a esta API.

| Riesgo | Qué se prueba | Casos |
|---|---|---|
| Asignación masiva (API3:2023) | Si el cliente envía `id`, `total`, `propina`, `pagos` o `tipo`, el servidor los ignora y calcula los suyos | SEG-01 |
| Entrada hostil | Cadenas como `1; DROP TABLE`, `<script>`, `' OR '1'='1` o `${7*7}` donde va un número: respuesta 400, nunca 5xx, y el texto no se refleja en la respuesta | SEG-02 |
| Consumo de recursos (API4:2023) | Cuerpo de exactamente 65 536 bytes se procesa; 65 537 responde 413. Una estructura con 60 000 corchetes anidados responde 400 y el servidor sigue vivo | HTT-06, HTT-07, HTT-08, HTT-12 |
| Valores extremos y especiales | `1e308`, `1e400`, `1e-400`, enteros enormes, `NaN` e `Infinity` se rechazan con 400 controlado | SEG-03, HTT-04 |
| Robustez general (fuzzing) | 300 combinaciones aleatorias de tipos y valores, con semilla fija: solo se responde 201 o 400, nunca 5xx | SEG-04 |
| Exposición de detalles internos (API8:2023) | Ningún error muestra trazas, rutas de archivos ni nombres de clases | SEG-05 |
| Concurrencia | 40 peticiones simultáneas dan 40 identificadores distintos y un contador exacto | SEG-06 |

---

## 6. Casos manuales adicionales (sección 5)

Añadir a la tabla. Cada uno cubre un hueco del conjunto CM-01 a CM-11.

| Caso | RF | Qué se hace | Resultado esperado |
|---|---|---|---|
| CM-12 | RF-02 | Elegir una opción inexistente tres veces seguidas y luego una válida | Tres mensajes de error con nueva petición cada vez; la aplicación no se cierra y acepta la cuarta |
| CM-13 | RF-04, RF-06, RF-09 | En un mismo reparto, equivocarse en cuenta, comensales y porcentaje antes de acertar | Cada dato se vuelve a pedir solo hasta que sea válido; no se pierden los datos ya aceptados |
| CM-14 | RF-14, RF-15 | Partes iguales: cuenta 0,10; 15 %; 1 comensal (caso E) | Cuenta 0,10; propina 0,02; total 0,12; paga 0,12 |
| CM-15 | RF-12, RF-13, RF-15 | Por consumo: consumos 1,01, 1,01 y 1,01; 12,5 % (caso D) | Cuenta 3,03; propina 0,38; total 3,41; pagos 1,13 · 1,14 · 1,14 (el céntimo recae en el primero) |
| CM-16 | RF-17, RF-18 | Hacer dos repartos seguidos (uno de cada tipo) y salir | Tras cada resultado vuelve al menú; al salir informa de **2** cuentas repartidas |

Con estos casos, la sección 5 pasa de 11 a 16 casos y el criterio 4 de la sección 6 debe decir "16 casos".

---

## 7. Criterios de aceptación (sección 6): añadir 6 a 9

| # | Criterio | Cómo se comprueba |
|---|---|---|
| 6 | Defectos | Cero defectos críticos o mayores abiertos al cierre |
| 7 | Estabilidad | La suite da el mismo resultado en 10 ejecuciones consecutivas, sin intermitencias |
| 8 | Capacidad de la suite para detectar defectos | Introducir defectos a propósito en la API (análisis de mutantes) y comprobar que la suite detecta al menos el 90 % |
| 9 | Casos manuales ejecutados | Los 16 casos de consola ejecutados y con su resultado anotado |

---

## 8. Nueva sección 8: Criterios de suspensión y reanudación

> **Suspender** la ejecución si el servidor no arranca, si más del 20 % de los casos fallan por un mismo defecto, o si cambia un requisito o el contrato durante la ejecución.
>
> **Reanudar** cuando el defecto bloqueante esté corregido y su prueba de confirmación pase; después se repite la suite completa (regresión).

---

## 9. Nueva sección 9: Ejecución, resultados y defectos

### 9.1 Proceso de defectos

Cada defecto se registra con: ID (`DEF-nnn`), título, severidad (crítica, mayor, menor), pasos para reproducir, resultado esperado, resultado obtenido, estado (abierto, corregido, verificado) y caso que lo confirma. Antes de declararlo, se confirma el resultado esperado en el contrato (riesgo "oráculo equivocado" de la sección 7.1).

### 9.2 Resultados de la ejecución

*(Completar con los datos reales de la ejecución del grupo; los de abajo son los de la suite de referencia.)*

| Métrica | Valor |
|---|---|
| Casos automatizados | 87 (OPC 3 · IGU 24 · CON 14 · RED 5 · SES 11 · CTR 6 · HTT 12 · SEG 6 · PRO 6) |
| Resultado | 87 pasan, 0 fallos, 0 errores |
| Estabilidad | 12 ejecuciones consecutivas sin intermitencias |
| Mutantes | 31 introducidos, 31 detectados (100 %) |
| Casos manuales de consola | Pendiente de ejecutar |

### 9.3 Defecto encontrado

| Campo | Contenido |
|---|---|
| ID | DEF-001 |
| Título | Las respuestas 405 y 413 se pierden: el cliente recibe "conexión abortada" en vez del código de estado |
| Severidad | Mayor |
| Reproducir | `POST /api/repartos/iguales` con un cuerpo de 65 537 bytes o `PATCH /api/stats` con `{"x": 1}`; falla de forma intermitente en Windows |
| Causa | El servidor respondía sin leer el cuerpo que el cliente aún enviaba, y Windows reiniciaba la conexión (`WinError 10053`) |
| Corrección | Leer y descartar el cuerpo no usado antes de responder |
| Verificación | Casos HTT-02, HTT-06, HTT-12 y CTR-05 en verde; regresión estable |

### 9.4 Técnicas para vigilar la calidad de la propia suite

- **Oráculo independiente:** el resultado esperado se recalcula con enteros y fracciones, sin reutilizar el código del servidor, sobre 300 casos aleatorios con semilla fija (RED-01 y RED-02). Detecta errores de redondeo que un valor calculado a mano no vería.
- **Relación metamórfica:** si todos consumen lo mismo, "según consumo" debe dar el mismo reparto que "partes iguales" (CON-40).
- **Análisis de mutantes:** se introducen a propósito 31 defectos en la API (por ejemplo, ajuste al último comensal en vez del primero, límite de 50 cambiado a 51, 201 cambiado por 200) y se comprueba que la suite los detecta.

---

## 10. Nueva sección 10: Roles, cronograma y entregables

### 10.1 Roles *(ajustar a quién hace cada cosa)*

| Rol | Responsabilidad | Responsable |
|---|---|---|
| Líder de pruebas | Plan, seguimiento, criterios de salida | David Agudelo Arboleda |
| Diseñador de casos | Particiones, límites, casos manuales | Sebastián Cadavid Ahumada |
| Automatizador | API y suite `unittest`, análisis de mutantes | David Agudelo Arboleda |
| Ejecutor y reportador | Casos manuales de consola, informes de defectos | Integrante 3 |

### 10.2 Cronograma

| Actividad | Fecha | Estado |
|---|---|---|
| Contrato de la API (Fase 0) | hasta 2026-12-09 | Hecho |
| Diseño de casos y plan | 2026-12-09 | Hecho |
| API y suite automatizada | 2026-12-09 | Hecho |
| Casos manuales de consola | semana 16 (10 a 16/12/2026) | Pendiente |
| Revisión del grupo y entrega final | semana 16 | Pendiente |

### 10.3 Entregables de la prueba

| Entregable | Archivo |
|---|---|
| Plan de pruebas | Google Doc, con copia PDF y MD en `docs/` |
| API y suite de pruebas | Notebook `.ipynb` de la Tarea 2 |
| Contrato | `docs/Contrato_API_Fase0.md` |

---

## 11. Portada y entrega

- Añadir en la portada la fila **Integrantes**: David Agudelo Arboleda, Sebastián Cadavid Ahumada, Integrante 3.
- El criterio 5 de la sección 6 pide "formato acordado: Google Docs", pero el archivo del repo es `.docx`. Subirlo a Google Docs y guardar la copia en PDF y en Markdown dentro de `docs/`, como pide el PRD.

---

## Qué no se toca

Lo que ya está bien en el plan de Sebas y no hay que modificar: la justificación de por qué no se usa Selenium (2.1), las tablas de particiones (4.1), los casos A a D de redondeo (los valores son correctos), la tabla de errores de entorno (7.2), los 11 casos manuales actuales y los criterios 1 a 5.
