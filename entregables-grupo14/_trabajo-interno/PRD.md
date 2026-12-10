# PRD — Propinas y división de cuenta (Grupo 14)

Documento de trabajo interno del grupo. Registra el alcance acordado y el estado
final de los entregables. No forma parte de la entrega al docente.

Fuentes (en `../referencias/`):
`Grupo_14-propinas-y-division-de-cuenta.pdf` (RF-01–RF-18),
`Sesion07_Punto_y_Fama_Test_Planning_v01_1.ipynb` (metodología del Entregable #1),
`Sesion10_testing_de_apis.ipynb` (base del Entregable #2),
`Contrato_API_Fase0.md` (interfaz congelada que implementa la API).

Formato de entrega acordado: Entregable #1 como cuaderno `.ipynb` (con copia `.md`
para Google Docs) y Entregable #2 como `.ipynb` (con copia `.md` e informe en PDF).

---

## Fase 0 — Contrato API (congelado)

Definido y congelado en `referencias/Contrato_API_Fase0.md`: rutas, cuerpos,
códigos (`201 + Location`, `400/404/405 + Allow`), esquemas y reglas de cálculo
(RF-10–15: redondeo a 2 decimales mitad hacia arriba con ajuste al primer
comensal; validación: cuenta/consumo > 0, comensales entero 1–50, porcentaje
0–50). Es la interfaz que respetan el servidor y la suite de pruebas.

**Estado: hecho.** La API (`api/servidor_propinas.py`) implementa el contrato;
`api/openapi.yaml` lo documenta en OpenAPI 3.1.

## Entregable #1 — Plan de Pruebas

Sigue la metodología del notebook de la **Sesión 07** (*Test Planning — Punto y
Fama*): introducción y SUT, objetivos medibles, alcance, enfoque (los siete tipos
de prueba), análisis de riesgos **FMEA/RPN**, recursos y estimación **PERT**,
cronograma con dependencias, diseño de casos con las tres técnicas de caja negra,
datos de prueba en cuatro categorías, ejecución automatizada, matriz de
trazabilidad, gestión de defectos en siete pasos, criterios de parada, revisión y
el documento del plan en 11 secciones.

Entregado como **cuaderno ejecutable** `Entregable1_Plan_de_Pruebas.ipynb`: no
solo describe el plan, lo ejecuta (importa la API, corre la suite real de 87
casos, lanza el análisis de mutantes y genera el documento final). Copia en
`Entregable1_Plan_de_Pruebas.md` para Google Docs / PDF.

> Corrección registrada: una primera versión siguió por error la estructura ISO/IEC/IEEE
> 29119 porque se tomó como referencia el notebook equivocado de la Sesión 07 (el de
> arquitectura de Selenium). La versión final sigue el notebook correcto de la Sesión 07.

**Estado: hecho.** Trazable a los 18 RF. Pendiente: confirmar con el docente los
supuestos A-01 a A-10 y ejecutar los casos manuales de consola (falta el código
de la consola).

## Entregable #2 — Pruebas de API

Cuaderno `Entregable2_API_Propinas.ipynb` con la API y la suite en un solo
archivo, ejecutable de arriba abajo. Informe en `Entregable2_Pruebas_API.md`
(y PDF): especificación, decisiones de diseño, técnicas, 87 casos, resultados,
análisis de 31 mutantes y el defecto DEF-001.

Endpoints: `POST /api/repartos/iguales`, `POST /api/repartos/consumo`,
`GET /api/repartos`, `GET /api/repartos/{id}`, `DELETE /api/repartos/{id}`,
`GET /api/stats`; el `id` lo asigna el servidor.

**Estado: hecho.** 87/87 casos en verde, 31/31 mutantes detectados, 0 defectos
abiertos; estable en 12 ejecuciones consecutivas.

## Estrategia de pruebas (resumen)

- Solo biblioteca estándar de Python (`http.server`, `json`, `unittest`,
  `urllib`); sin dependencias externas. Python 3.9 o superior.
- Accesorio fresco (`reiniciar_datos()` en cada `setUp`): pruebas independientes,
  ejecutables en cualquier orden.
- Verificación por capas: estado, cabeceras (`Location`, `Allow`), estructura
  (esquema), valores (importes a mano) y efectos (contador y lista).
- Oráculo independiente (150 + 150 casos aleatorios con semilla fija),
  relación metamórfica, *fuzzing* (300 casos) y análisis de mutantes.
- No se usa Selenium: no hay interfaz web, y la API se prueba por HTTP.

## Integración y cierre

Una sola persona ensambla cada `.ipynb` final (se evita fusionar notebooks en
git). Cierre conjunto: ejecución completa en verde y revisión cruzada entre el
plan y las pruebas. La entrega final vive en la carpeta `entregables-grupo14/`.
