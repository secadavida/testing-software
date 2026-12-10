# Propinas y división de cuenta — Grupo 14

Proyecto del curso **Testing de Software (3011418)** — Facultad de Minas, Universidad Nacional, Sede Medellín.

Autores: David Agudelo Arboleda · Sebastián Cadavid Ahumada · Tomás Murillo Aristizábal

El proyecto prueba un sistema que calcula la propina de una cuenta de restaurante y la reparte entre los comensales, en **partes iguales** o **según el consumo** de cada uno. Incluye un plan de pruebas, una API que implementa la lógica de negocio y una suite automatizada que la verifica.

## Entregables

| # | Qué es | Archivo |
|---|---|---|
| 1 | **Plan de pruebas** (cuaderno ejecutable + copia Markdown) | `entregables-grupo14/Entregable1_Plan_de_Pruebas.ipynb` / `.md` |
| 2 | **Pruebas de API** (API + suite en un cuaderno + informe) | `entregables-grupo14/Entregable2_API_Propinas.ipynb`, `Entregable2_Pruebas_API.md` / `.pdf` |

El plan de pruebas sigue la metodología del notebook *Test Planning — Punto y Fama* de la Sesión 07: objetivos medibles, análisis de riesgos FMEA/RPN, estimación PERT, diseño de casos con las técnicas de caja negra, matriz de trazabilidad, gestión de defectos y criterios de parada. El cuaderno no solo describe el plan: importa la API, ejecuta la suite real y genera el documento final.

## Estructura del repositorio

```
entregables-grupo14/
├── Entregable1_Plan_de_Pruebas.ipynb   Plan de pruebas (ejecutable)
├── Entregable1_Plan_de_Pruebas.md      Plan en Markdown (para Google Docs / PDF)
├── Entregable2_API_Propinas.ipynb      API y suite en un solo cuaderno
├── Entregable2_Pruebas_API.md / .pdf   Informe de las pruebas de API
├── ENTREGA.md                          Guía de la entrega
├── requirements.txt                    Dependencias (solo stdlib; pandas opcional)
├── api/                                API, suite, mutantes, contrato OpenAPI
│   ├── servidor_propinas.py            La API (lógica + servidor http.server)
│   ├── test_api_propinas.py            Suite de 87 pruebas (unittest)
│   ├── analisis_de_mutantes.py         31 mutantes para medir la suite
│   ├── openapi.yaml                    Contrato OpenAPI 3.1
│   └── README.md                       Guía de uso de la API
├── referencias/                        Material base del proyecto
│   ├── Grupo_14-propinas-y-division-de-cuenta.pdf   Enunciado (RF-01 a RF-18)
│   ├── Sesion07_Punto_y_Fama_Test_Planning_v01_1.ipynb
│   ├── Sesion10_testing_de_apis.ipynb
│   └── Contrato_API_Fase0.md           Interfaz congelada que implementa la API
└── _trabajo-interno/
    └── PRD.md                          Planificación interna del grupo (no se entrega)
```

## Cómo ejecutar

Requiere **Python 3.9 o superior** (se desarrolló con 3.12). La API y las pruebas usan solo la biblioteca estándar; no hay dependencias externas.

```bash
cd entregables-grupo14/api

python -m unittest test_api_propinas -v   # suite completa (87 casos)
python analisis_de_mutantes.py            # 31 mutantes
python servidor_propinas.py               # levanta la API en http://127.0.0.1:8000
```

Para abrir los cuadernos `.ipynb` se necesita Jupyter o Google Colab. El paquete `pandas` es opcional (mejora el formato de las tablas; sin él, el cuaderno usa texto plano). Ver `entregables-grupo14/requirements.txt`.

## Estado

- Suite automatizada: **87/87 casos en verde**, estable en 12 ejecuciones consecutivas.
- Análisis de mutantes: **31 de 31 detectados**.
- Defectos: 1 encontrado y cerrado (DEF-001).
- Cobertura: los 18 requisitos tienen caso de prueba (17 automatizados; RF-01, el menú, es manual).
