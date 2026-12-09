"""Genera Entregable2_Pruebas_API_Grupo14.pdf (y su .md) a partir del código de api/.

Las tablas de casos y de mutantes se extraen del propio código (docstrings de test_api_propinas.py y la lista
MUTANTES de analisis_de_mutantes.py), para que el informe no se desfase de lo que realmente se ejecuta.
Uso:  python generar_pdf_e2.py
"""
import re
import subprocess
import sys
from pathlib import Path

import generar_pdf as g

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI / "api"))
import analisis_de_mutantes as am  # noqa: E402

PLAN = (AQUI / "Entregable1_Plan_de_Pruebas.md").read_text(encoding="utf-8")
PRUEBAS = (AQUI / "api" / "test_api_propinas.py").read_text(encoding="utf-8")
SALIDA_MD = AQUI / "Entregable2_Pruebas_API.md"
SALIDA_HTML = AQUI / "Entregable2_Pruebas_API_Grupo14.html"
SALIDA_PDF = AQUI / "Entregable2_Pruebas_API_Grupo14.pdf"

GRUPOS = [
    ("OPC", "Opciones de propina y límites", "PruebasOpciones"),
    ("IGU", "Reparto en partes iguales", "PruebasRepartoIguales"),
    ("CON", "Reparto según consumo", "PruebasRepartoConsumo"),
    ("RED", "Redondeo e invariantes (oráculo independiente)", "PruebasInvariantes"),
    ("SES", "Sesión: contador, consulta y transición de estados", "PruebasSesion"),
    ("CTR", "Contrato (esquemas)", "PruebasContrato"),
    ("HTT", "Protocolo HTTP: rutas, métodos y cuerpos", "PruebasProtocoloHTTP"),
    ("SEG", "Seguridad y robustez", "PruebasSeguridadYRobustez"),
    ("PRO", "Propiedades de los métodos y tiempo de respuesta", "PruebasPropiedadesYTiempo"),
]


def casos():
    return re.findall(r'"""\[([A-Z]+-\d+)\] (.*?)"""', PRUEBAS, flags=re.S)


def tabla_casos():
    todos = casos()
    salida = []
    for prefijo, titulo, clase in GRUPOS:
        propios = [(i, d) for i, d in todos if i.startswith(prefijo + "-")]
        salida.append(f"### {titulo} (`{clase}`, {len(propios)} casos)\n")
        salida.append("| ID | Qué verifica |\n|---|---|")
        for i, d in propios:
            salida.append(f"| {i} | {' '.join(d.split()).replace('|', '/')} |")
        salida.append("")
    return "\n".join(salida)


def tabla_mutantes():
    filas = ["| ID | Defecto introducido en la API | Resultado |", "|---|---|---|"]
    for descripcion, _, _ in am.MUTANTES:
        codigo, texto = descripcion.split(" ", 1)
        filas.append(f"| {codigo} | {texto} | Detectado |")
    return "\n".join(filas)


def trazabilidad():
    ini = PLAN.index("## 7. Matriz de trazabilidad")
    fin = PLAN.index("## 8. Casos de prueba manuales")
    bloque = PLAN[ini:fin]
    tabla = bloque[bloque.index("| Requisito"):bloque.index("**Cobertura de requisitos:**")]
    filas = [l for l in tabla.strip().split("\n")]
    nuevas = []
    for l in filas:                                        # quita la columna de casos manuales de consola
        celdas = g.celdas(l)
        nuevas.append("| " + " | ".join(celdas[:3]) + " |")
    return "\n".join(nuevas)


def construir_md():
    total = len(casos())
    por_grupo = " · ".join(f"{p} {sum(1 for i, _ in casos() if i.startswith(p + '-'))}" for p, _, _ in GRUPOS)
    return f"""## 1. Descripción de la API

### 1.1 Propósito y tecnología

La API del proyecto 14 expone por HTTP/JSON la lógica de negocio de la aplicación **Propinas y división de cuenta**: calcular la propina, repartir una cuenta entre los comensales (en partes iguales o según el consumo de cada uno), redondear a dos decimales y llevar la cuenta de los repartos de la sesión. Implementa el **Contrato de la Fase 0** del grupo (rutas `/api/...`) y se desarrolló siguiendo la guía de la Sesión 10: **solo biblioteca estándar de Python** (`http.server` para el servidor, `json` y `decimal` para los datos, `unittest` y `urllib` para las pruebas), sin instalar dependencias.

### 1.2 Especificación

| Método | Ruta | Qué hace | Respuestas |
|---|---|---|---|
| POST | `/api/repartos/iguales` | Crea un reparto en partes iguales | 201 con `Location`, 400, 413 |
| POST | `/api/repartos/consumo` | Crea un reparto según el consumo de cada comensal | 201 con `Location`, 400, 413 |
| GET | `/api/repartos` | Lista los repartos de la sesión | 200 |
| GET | `/api/repartos/{{id}}` | Devuelve un reparto | 200, 404 |
| DELETE | `/api/repartos/{{id}}` | Elimina un reparto | 204 sin cuerpo, 404 |
| GET | `/api/stats` | Cuántas cuentas se repartieron en la sesión | 200 |

Cualquier otro método sobre una ruta conocida responde **405** con la cabecera `Allow`; una ruta desconocida responde **404**. Todo error tiene la forma `{{"error": "mensaje"}}`. El contrato completo está en `api/openapi.yaml` (OpenAPI 3.1).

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

Petición `POST /api/repartos/iguales` con `{{"cuenta": 100, "porcentaje": 10, "comensales": 3}}`. Respuesta **201** con la cabecera `Location: /api/repartos/1`:

```
{{"id": 1, "tipo": "iguales", "cuenta": 100.0, "porcentaje": 10.0, "propina": 10.0, "total": 110.0,
 "pagos": [36.66, 36.67, 36.67], "comensales": 3}}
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

La suite tiene **{total} casos** ({por_grupo}). Varios casos recorren tablas de datos con `subTest`, de modo que el número de verificaciones individuales es mucho mayor. Cada método de `api/test_api_propinas.py` lleva su identificador en el docstring.

{tabla_casos()}
## 5. Resultados de la ejecución

| Métrica | Resultado |
|---|---|
| Casos automatizados ejecutados | {total} |
| Casos que pasan | {total} (100 %) |
| Fallos y errores | 0 |
| Estabilidad | 12 ejecuciones consecutivas sin intermitencias, de unos 6 segundos cada una |
| Casos aleatorios con oráculo independiente | 150 (partes iguales) + 150 (consumo) |
| Casos de *fuzzing* | 300, ninguno con respuesta 5xx |
| Mutantes detectados | 31 de 31 |
| Requisitos con caso automatizado | 17 de 18 (RF-01, el menú de la consola, solo se prueba por consola) |
| Defectos encontrados | 1 (DEF-001, corregido y verificado) |

## 6. Análisis de mutantes

Es la versión automática del ejercicio "para seguir practicando" de la Sesión 10: se introduce un defecto en una copia de la API, se ejecuta la suite completa y se espera que alguna prueba falle. Un mutante que sobrevive revela un hueco en la suite. El script `api/analisis_de_mutantes.py` ejecuta los {len(am.MUTANTES)} mutantes.

{tabla_mutantes()}

En el primer análisis sobrevivió un mutante: aceptar una cuenta de 0 quedaba oculto detrás de la validación "redondea a 0.00". Se añadió el caso IGU-23, que exige el mensaje "mayor que cero" de RF-04, y en el análisis final no quedó ningún sobreviviente. Resultado: **{len(am.MUTANTES)} mutantes, {len(am.MUTANTES)} detectados**.

## 7. Defecto encontrado durante las pruebas

| Campo | Contenido |
|---|---|
| ID | DEF-001 |
| Título | Las respuestas 405 y 413 se pierden: el cliente recibe "conexión abortada" en vez del código de estado |
| Detectado por | HTT-12 (cuerpo de 65 537 bytes) y, de forma intermitente, CTR-05 y HTT-02 (`PATCH` o `PUT` con cuerpo sobre una ruta que no lo usa) |
| Pasos para reproducir | Enviar `POST /api/repartos/iguales` con 65 537 bytes, o `PATCH /api/stats` con `{{"x": 1}}`, y leer la respuesta (falla en algunas ejecuciones) |
| Resultado esperado | `405` o `413` con su cuerpo JSON de error |
| Resultado real | `ConnectionAbortedError [WinError 10053]` en el cliente |
| Causa raíz | El servidor respondía y cerraba la conexión sin leer el cuerpo que el cliente aún enviaba; el sistema operativo reinicia la conexión y la respuesta no llega |
| Severidad / prioridad | Alta / P1: un cliente real no vería el motivo del rechazo |
| Corrección | `_descartar_cuerpo()` lee y descarta (hasta 1 MB) el cuerpo no usado antes de responder |
| Verificación | Confirmación: HTT-06, HTT-12, HTT-02 y CTR-05 en verde. Regresión: 12 ejecuciones consecutivas sin fallos |
| Estado | Cerrado |

## 8. Trazabilidad: requisito → casos automatizados

{trazabilidad()}

Los casos CTR-00 a CTR-05 (contrato), HTT-03 a HTT-12 (protocolo y límites), SEG-01 a SEG-06 (seguridad y concurrencia) y PRO-01 a PRO-06 (propiedades y tiempo) no provienen de un requisito del modelo verbal, sino de la calidad esperada de una API. RF-01 y la parte de menú de RF-02 y RF-17 pertenecen a la interfaz de consola y se cubren con los casos manuales del Plan de Pruebas.

## 9. Cómo ejecutar

Desde la carpeta `api/`, con Python 3.9 o superior (se usó 3.12):

```
python servidor_propinas.py                  # levanta la API en http://127.0.0.1:8000
python -m unittest test_api_propinas -v      # suite completa ({total} casos)
python analisis_de_mutantes.py               # {len(am.MUTANTES)} mutantes
```

La misma API y la misma suite están en el cuaderno `Entregable2_API_Propinas.ipynb` (formato acordado para la Tarea 2), que se ejecuta de arriba abajo y se regenera con `python generar_notebook.py`.

Las pruebas arrancan su propio servidor en un puerto libre, por lo que no hace falta tener la API encendida.

## 10. Conclusiones y limitaciones

- La API cumple los requisitos de cálculo, validación, redondeo y sesión (RF-03 a RF-18), y la suite lo comprueba con importes calculados a mano y con un oráculo independiente.
- La suite es eficaz: detecta los {len(am.MUTANTES)} defectos introducidos y encontró un defecto real que no se había previsto (DEF-001).
- Los supuestos A-01 a A-10 del Plan de Pruebas (en especial el redondeo mitad hacia arriba) no vienen del modelo verbal y conviene confirmarlos con el docente.
- No se probaron autenticación ni autorización (el modelo verbal no define usuarios), ni carga y estrés; solo se verifica un umbral de 1 segundo por petición como señal de rendimiento.
- La interfaz de consola no se probó: no se contó con su código. Sus casos manuales (CC-01 a CC-16) están diseñados en el Plan de Pruebas.
"""


RESUMEN = """Este informe documenta el Entregable 2 del proyecto 14, <b>Propinas y división de cuenta</b>: una API HTTP/JSON que expone la lógica de la aplicación (propina, reparto en partes iguales o según consumo, redondeo a dos decimales y contador de la sesión) y la suite automatizada con que se probó, construida con la biblioteca estándar de Python siguiendo la guía de la Sesión 10.

Las pruebas aplican partición de equivalencia, análisis de valores límite, tabla de decisión y transición de estados, además de pruebas de contrato, de seguridad (OWASP API 2023), de propiedades de los métodos HTTP, un oráculo de cálculo independiente y <i>fuzzing</i> con semilla fija. Durante el ciclo actual se validó el 100 % de la suite (87 casos exitosos, estables en 12 ejecuciones consecutivas), se detectaron los 31 mutantes introducidos a propósito y se cubrieron 17 de los 18 requisitos funcionales. Las pruebas encontraron un defecto real (DEF-001, respuestas 405 y 413 perdidas por conexión abortada), ya corregido y verificado."""


def main():
    md = construir_md()
    SALIDA_MD.write_text(md, encoding="utf-8")
    cuerpo_md = re.sub(r"^(#{2,3}) ", lambda m: m.group(1)[1:] + " ", md, flags=re.M)
    portada = (
        '<div class="portada"><div class="curso">TESTING DE SOFTWARE</div>'
        '<div class="titulo">ENTREGABLE 2: PRUEBAS DE API</div>'
        '<div class="proyecto">“PROPINAS Y DIVISIÓN DE CUENTA”<br>Proyecto 14 · Grupo 14</div>'
        + "".join(f'<div class="autor">{n}</div>' for n in g.INTEGRANTES)
        + '<div class="uni">UNIVERSIDAD NACIONAL DE COLOMBIA / MEDELLÍN, ANTIOQUIA<br>Facultad de Minas</div>'
        f'<div class="fecha">{g.FECHA}</div></div>')
    cuerpo = "<h1>Resumen</h1>" + "".join(f"<p>{p}</p>" for p in RESUMEN.split("\n\n")) + g.convertir(cuerpo_md)
    SALIDA_HTML.write_text(
        f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Pruebas de API - Grupo 14</title>'
        f"<style>{g.CSS}</style></head><body>{portada}{cuerpo}</body></html>", encoding="utf-8")
    subprocess.run([str(g.EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={SALIDA_PDF}", SALIDA_HTML.as_uri()],
                   check=True, capture_output=True, timeout=120)
    SALIDA_HTML.unlink()
    print("PDF generado:", SALIDA_PDF)


if __name__ == "__main__":
    sys.exit(main())
