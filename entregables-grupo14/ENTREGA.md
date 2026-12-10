# Entrega del Grupo 14 — Propinas y división de cuenta

Autores: David Agudelo Arboleda · Sebastián Cadavid Ahumada · Tomás Murillo Aristizábal

Carpeta final del proyecto. Contiene los dos entregables, la API con su suite de
pruebas, el material de referencia y el trabajo interno del grupo.

## Entregable #1: Planificación del Testing

| Archivo | Nota |
|---|---|
| `Entregable1_Plan_de_Pruebas.ipynb` | **Cuaderno ejecutable**: planifica y ejecuta las pruebas paso a paso (metodología del notebook de la Sesión 07) y, al final, genera el documento del plan. Se ejecuta de arriba abajo en verde |
| `Entregable1_Plan_de_Pruebas.md` | El mismo plan en Markdown, para pegar en Google Docs o exportar a PDF |

El cuaderno sigue la estructura del notebook de referencia *Test Planning — Punto y Fama*: requisitos, objetivos medibles, alcance, enfoque (7 tipos de prueba), riesgos **FMEA/RPN**, recursos y estimación **PERT**, cronograma con dependencias, casos con las 3 técnicas de caja negra, datos de prueba en 4 categorías, **ejecución de la suite real de 87 casos** (importa `api/servidor_propinas.py`), matriz de trazabilidad, gestión del defecto DEF-001 en 7 pasos, **análisis de mutantes**, criterios de parada y el documento del plan en 11 secciones. Última ejecución verificada: 87/87 casos, 31/31 mutantes, 0 errores.

## Entregable #2: Pruebas de API

| Archivo | Nota |
|---|---|
| `Entregable2_API_Propinas.ipynb` | API y suite en un solo cuaderno; se ejecuta de arriba abajo en verde (87 pruebas) |
| `Entregable2_Pruebas_API.md` | Informe: especificación, técnicas, resultados, mutantes y defecto DEF-001 |
| `Entregable2_Pruebas_API_Grupo14.pdf` | Versión en PDF del informe anterior |

Se basa en la guía de la Sesión 10 (testing de APIs).

## Carpeta `api/` (anexo técnico)

| Archivo | Para qué sirve |
|---|---|
| `servidor_propinas.py` | La API (lógica de cálculo + servidor), implementa el Contrato de la Fase 0 |
| `openapi.yaml` | Contrato en OpenAPI 3.1 |
| `test_api_propinas.py` | Suite de 87 pruebas (`unittest`) |
| `analisis_de_mutantes.py` | Introduce 31 defectos y comprueba que la suite los detecta |
| `README.md` | Guía de uso de la API |

## Carpeta `referencias/`

Material base del proyecto: enunciado con los 18 RF, los notebooks de las Sesiones
07 y 10 en que se apoyan los entregables, y el contrato de la Fase 0.

## Carpeta `_trabajo-interno/`

`PRD.md`: documento de planificación del grupo con el estado final. No se envía al docente.

## Cómo ejecutar

```
cd api
python -m unittest test_api_propinas -v      # suite completa (87 casos)
python analisis_de_mutantes.py               # 31 mutantes
python servidor_propinas.py                  # levanta la API en http://127.0.0.1:8000
```

Solo biblioteca estándar de Python 3.9+. Para abrir los cuadernos: Jupyter o Google
Colab; `pandas` es opcional (ver `requirements.txt`).

## Pendientes antes de enviar

- Confirmar con el docente los supuestos **A-01 a A-10** (en especial el redondeo mitad hacia arriba).
- Ejecutar los **casos manuales de consola** (CC-01 a CC-16): dependen del código de la consola, que no se entregó.
- Regenerar el **PDF del Entregable #1** desde el `.md` o el `.ipynb` nuevos (el PDF anterior seguía la estructura vieja y se descartó).
