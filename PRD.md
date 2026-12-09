# PRD — Propinas y división de cuenta (Grupo 14)

Fuentes: `docs/Grupo_14-propinas-y-division-de-cuenta.pdf` (RF-01–RF-18),
`docs/Sesion07_arquitectura_entorno_primer_script.ipynb`,
`docs/Sesion10_testing_de_apis.ipynb`.
Referencia previa (borrador): `old-reference/`.

Entrega acordada: Tarea 1 en Google Docs, Tarea 2 en `.ipynb`.

## Fase 0 — Contrato API (los 3, previo al reparto)

Definir por escrito y congelar: rutas, cuerpos, códigos (`201 + Location`,
`400/404/405 + Allow`), esquemas y reglas RF-10–15 (redondeo a 2 decimales
con ajuste al primer comensal; validación: cuenta/consumo > 0, comensales
entero 1–50, porcentaje 0–50). Es la interfaz que las 3 partes respetan.

## Parte 1 — Plan de Pruebas (Google Docs)

* Objetivo y alcance: RF-01–RF-18 dentro; impuestos/descuentos/pagos fuera.
* Estrategia Sesión 07: justificar por qué Selenium no ejecuta aquí (no hay
  UI web) y reutilizar venv, `requirements.txt`, intérprete, diagnóstico,
  `try/finally` y tabla de errores comunes.
* Entorno: Python ≥ 3.9, solo stdlib, cómo arrancar y correr pruebas.
* Diseño API: particiones y límites por campo, redondeo, contrato, propiedades.
* Tabla manual M-01–M-10 trazable a cada RF (menú, reintentos, cálculos, salida).
* Criterios de aceptación y riesgos.
* Aceptación: Docs completo y trazable a los 18 RF; copia PDF/MD en `docs/`.

## Parte 2 — Notebook: servidor API

* Celdas: especificación, `reiniciar_datos()`, validaciones, funciones
  `calcular_iguales` / `calcular_consumo`, `ManejadorPropinas` (`http.server`),
  arranque en hilo `daemon` con puerto libre y apagado previo al re-ejecutar.
* Endpoints: `POST /api/repartos/iguales`, `POST /api/repartos/consumo`,
  `GET /api/repartos`, `GET /api/repartos/{id}`, `DELETE /api/repartos/{id}`,
  `GET /api/stats`; `id` asignado por el servidor.
* Aceptación: 2–3 llamadas manuales por endpoint cumplen el contrato.

## Parte 3 — Notebook: suite de pruebas

* Celdas: ayuda `llamar()` (`urllib`), mini-validador de esquema, clases
  `unittest` con `reiniciar_datos()` en `setUp`: capas
  (estado/cabeceras/`Location`/estructura/valores/efectos), particiones,
  límites (1/50, 0/50, tipos inválidos, JSON malformado), redondeo
  (`100,10%,3 → 36.66,36.67,36.67`), contrato, generales (`404/405` + `Allow`,
  `id` no imponible, ciclo crear/consultar/eliminar, `stats`), propiedades
  (GET seguro, DELETE `204→404` mismo estado, POST crea dos) y umbral < 1 s.
* Aceptación: notebook ejecutado de arriba abajo en verde, pasando en
  cualquier orden.

## Integración

Una sola persona ensambla el `.ipynb` final (evitar fusiones de notebook en
git; B y C trabajan en secciones o `.py` separados). Cierre conjunto:
ejecución completa en verde + revisión cruzada contra el Docs.
