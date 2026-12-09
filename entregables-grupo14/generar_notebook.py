"""Genera y ejecuta Entregable2_API_Propinas.ipynb a partir de api/servidor_propinas.py y api/test_api_propinas.py.

El cuaderno sigue el formato acordado para la Tarea 2 (PRD): servidor de la API y suite de pruebas en un solo
.ipynb, con la misma estructura que la guía de la Sesión 10. No hay Jupyter instalado en este equipo, así que
cada celda de código se ejecuta aquí en un espacio de nombres compartido (igual que haría el kernel) y su salida
se guarda en el cuaderno.  Uso:  python generar_notebook.py
"""
import contextlib
import io
import json
import re
import sys
import traceback
from pathlib import Path

AQUI = Path(__file__).parent
SERVIDOR = (AQUI / "api" / "servidor_propinas.py").read_text(encoding="utf-8")
PRUEBAS = (AQUI / "api" / "test_api_propinas.py").read_text(encoding="utf-8")
SALIDA = AQUI / "Entregable2_API_Propinas.ipynb"

celdas = []


def md(texto):
    celdas.append({"cell_type": "markdown", "metadata": {}, "source": texto.strip("\n").splitlines(keepends=True)})


def codigo(texto):
    celdas.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                   "source": texto.strip("\n").splitlines(keepends=True)})


# ----------------------------------------------------------------------------
# Partes del código fuente
# ----------------------------------------------------------------------------
def sin_docstring_ni_main(src):
    src = re.sub(r'^""".*?"""\n', "", src, count=1, flags=re.S)
    return src[:src.index('if __name__ == "__main__":')].rstrip() + "\n"


servidor_src = sin_docstring_ni_main(SERVIDOR)

pruebas_src = sin_docstring_ni_main(PRUEBAS) if 'if __name__ == "__main__":' in PRUEBAS else PRUEBAS
pruebas_src = re.sub(r"^import servidor_propinas as api\n", "", pruebas_src, flags=re.M)
pruebas_src = re.sub(r"BASE_URL = None\n_servidor = None\n\n\ndef setUpModule\(\):.*?\n\n\ndef llamar", "def llamar",
                     pruebas_src, flags=re.S)
pruebas_src = re.sub(r"\n\nTODAS = \(.*", "", pruebas_src, flags=re.S)
pruebas_src = pruebas_src.replace("api.", "")

# Se separa por secciones ("# N. Título")
partes = re.split(r"# -{20,}\n# (\d+)\. (.*?)\n# -{20,}\n", pruebas_src)
infra = partes[0]
secciones = [(int(partes[i]), partes[i + 1], partes[i + 2].strip("\n") + "\n") for i in range(1, len(partes), 3)]

# ----------------------------------------------------------------------------
# Contenido del cuaderno
# ----------------------------------------------------------------------------
md("""
# Propinas y división de cuenta: API y pruebas (Grupo 14)

**Testing de Software (3011418) · Entregable 2 · Universidad Nacional de Colombia, Sede Medellín**

Integrantes: David Agudelo Arboleda, Sebastián Cadavid Ahumada, Integrante 3.

Este cuaderno tiene dos partes, igual que la guía de la Sesión 10:

1. **Parte 1. La API.** Un servidor HTTP/JSON, escrito solo con la biblioteca estándar, que calcula la propina y reparte una cuenta entre los comensales (RF-03 a RF-18). Implementa el **Contrato de la Fase 0** del grupo.
2. **Parte 2. La suite de pruebas.** Clases de `unittest` que prueban la API por capas (estado, cabeceras, estructura, valores y efectos) con partición de equivalencia, valores límite, redondeo, contrato, seguridad y propiedades de los métodos HTTP.

Ejecútalo de arriba abajo. Cada prueba prepara su propio estado con `reiniciar_datos()`, así que las clases también pasan en cualquier orden.
""")

md("""
## Requisitos y diagnóstico del entorno

Práctica de la Sesión 07: antes de empezar se comprueba qué intérprete ejecuta el cuaderno. La ruta que imprime debe contener `.venv` si se usa un entorno virtual (`python -m venv .venv`), y el kernel del cuaderno debe ser el de ese entorno. No hay dependencias externas, por eso `requirements.txt` solo documenta la versión mínima: **Python 3.9 o superior**.
""")
codigo('''
import sys

print("Python en uso:", sys.executable)
version = sys.version_info
print(f"Versión: {version.major}.{version.minor}.{version.micro}")
if version < (3, 9):
    print("Atención: este cuaderno necesita Python 3.9 o superior.")
else:
    print("Todo listo para empezar.")
''')

md("""
# Parte 1. La API

## Contrato (Fase 0)

| Método | Ruta | Qué hace | Éxito |
|---|---|---|---|
| POST | `/api/repartos/iguales` | Crea un reparto en partes iguales | `201` + `Location` |
| POST | `/api/repartos/consumo` | Crea un reparto según consumo | `201` + `Location` |
| GET | `/api/repartos` | Lista los repartos, ordenados por `id` | `200` |
| GET | `/api/repartos/{id}` | Devuelve un reparto | `200` |
| DELETE | `/api/repartos/{id}` | Elimina un reparto | `204` sin cuerpo |
| GET | `/api/stats` | Cuentas repartidas en la sesión | `200` |

Errores: `400` (validación o JSON mal formado), `404` (ruta o `id` inexistente), `405` con cabecera `Allow` (método no permitido en una ruta conocida). Todo error tiene la forma `{"error": "mensaje"}`.

**Peticiones**

- Partes iguales: `{"cuenta": número, "porcentaje": número, "comensales": entero}`
- Según consumo: `{"consumos": [números], "porcentaje": número}`

**Reglas de los datos**

| Campo | Regla |
|---|---|
| `cuenta` y cada consumo | Número mayor que cero (RF-04) |
| `comensales` | Entero entre 1 y 50 (RF-06). `3.0`, `"3"` y `true` se rechazan |
| `consumos` | Lista de 1 a 50 números (RF-05, RF-07) |
| `porcentaje` | Número entre 0 y 50 (RF-08, RF-09); 0, 10, 15 y 20 son las opciones ofrecidas |
| Cualquier campo | Un booleano nunca vale como número (en Python `True` es el entero 1) |

**Reglas de cálculo** (RF-10 a RF-15): `propina = redondeo2(cuenta × porcentaje / 100)`; `total = cuenta + propina`; en partes iguales cada pago es `redondeo2(total / comensales)`; por consumo la cuenta es la suma de los consumos y cada pago es `redondeo2(consumo × (1 + porcentaje / 100))`. Si la suma de los pagos no coincide con el total por el redondeo, **la diferencia se suma o resta al primer comensal**.

**Respuesta 201:** `{"id", "tipo", "cuenta", "porcentaje", "propina", "total", "pagos": [números], "comensales"}` y, en el reparto por consumo, también `"consumos"`. El `id` lo asigna siempre el servidor (secuencial desde 1); si el cliente envía uno, se ignora.

**Decisiones propias de la API** (el contrato no las fija): redondeo *mitad hacia arriba* (0.005 pasa a 0.01) con `Decimal` en lugar de `float`; una cuenta positiva que redondea a 0.00 (como 0.004) se rechaza; tope de 1 000 000 000 por valor y de 64 KB por cuerpo (respuesta `413`), por seguridad (OWASP API4:2023).
""")

codigo(servidor_src)

md("""
## Encender el servidor

El servidor corre en un hilo aparte (`daemon`) dentro del propio cuaderno. El puerto `0` le pide al sistema operativo cualquier puerto libre. Si vuelves a ejecutar la celda, se apaga primero el servidor anterior, así no quedan servidores huérfanos ni el puerto ocupado.
""")
codigo('''
# Si vuelves a ejecutar esta celda, se apaga el servidor anterior antes de crear uno nuevo.
try:
    servidor.shutdown()
    servidor.server_close()
except NameError:
    pass

servidor, BASE_URL = iniciar_servidor(0)
print("La API de Propinas y división de cuenta está escuchando en", BASE_URL)

# Diagnóstico (Sesión 07): una petición de prueba confirma que el servidor responde antes de seguir.
import urllib.request
prueba = urllib.request.urlopen(BASE_URL + "/api/stats", timeout=5)
print("Petición de prueba GET /api/stats ->", prueba.status, prueba.read().decode())
''')

md("""
## Cliente de pruebas y primeras llamadas

La función `llamar` envía una petición con `urllib` y devuelve siempre una respuesta ordenada (`estado`, `cabeceras`, `datos`, `segundos`), también para los `4xx` y `5xx`, porque en una prueba esos códigos son resultados que se quieren revisar. Las funciones `iguales` y `consumo` son atajos para los dos `POST`.
""")
codigo(infra.strip("\n") + "\n")

md("""
## Llamadas manuales a cada endpoint

Antes de escribir pruebas se explora la API a mano: los dos repartos, las tres consultas, el borrado y los errores `400`, `404` y `405`.
""")
codigo('''
reiniciar_datos()


def mostrar(titulo, r, cabecera=None):
    extra = f" | {cabecera}: {r.cabeceras[cabecera]}" if cabecera and r.cabeceras.get(cabecera) else ""
    print(f"{titulo:<46} -> {r.estado}{extra}")
    if r.datos is not None:
        print("    ", json.dumps(r.datos, ensure_ascii=False))


# POST /api/repartos/iguales: 100 con 10 % entre 3 -> 110 / 3 = 36.67; el centavo sobrante se resta al primero
mostrar("POST /api/repartos/iguales (100, 10 %, 3)", iguales(100, 10, 3), "Location")
# POST /api/repartos/consumo: ejemplo del contrato
mostrar("POST /api/repartos/iguales (50, 0 %, 1)", iguales(50, 0, 1), "Location")
mostrar("POST /api/repartos/iguales (cuenta 0)", iguales(0, 10, 2))
mostrar("POST /api/repartos/consumo", consumo([33.33, 33.33, 33.34], 10), "Location")
mostrar("POST /api/repartos/consumo ([20, 30], 20 %)", consumo([20, 30], 20), "Location")
mostrar("POST /api/repartos/consumo (lista vacía)", consumo([], 10))
mostrar("GET /api/repartos", llamar("GET", "/api/repartos"))
mostrar("GET /api/repartos/3", llamar("GET", "/api/repartos/3"))
mostrar("GET /api/repartos/999", llamar("GET", "/api/repartos/999"))
mostrar("GET /api/stats", llamar("GET", "/api/stats"))
mostrar("DELETE /api/repartos/1", llamar("DELETE", "/api/repartos/1"))
mostrar("DELETE /api/repartos/1 (otra vez)", llamar("DELETE", "/api/repartos/1"))
mostrar("GET /api/stats (tras eliminar uno)", llamar("GET", "/api/stats"))
print()
mostrar("400: comensales = 0", iguales(100, 10, 0))
mostrar("400: JSON mal formado", llamar("POST", "/api/repartos/iguales", cuerpo_crudo=b"{cuenta: 100"))
mostrar("404: reparto inexistente", llamar("GET", "/api/repartos/999"))
mostrar("405: PATCH /api/repartos/2", llamar("PATCH", "/api/repartos/2", {"x": 1}), "Allow")
mostrar("405: GET /api/repartos/iguales", llamar("GET", "/api/repartos/iguales"), "Allow")
reiniciar_datos()
''')

md("""
# Parte 2. La suite de pruebas

Siguen la guía de la Sesión 10 y las técnicas de la Sesión 5:

- **Accesorio fresco:** `PruebaBase.setUp` llama a `reiniciar_datos()` antes de cada prueba.
- **Verificación por capas:** estado, cabeceras (`Content-Type`, `Location`, `Allow`), estructura (esquema), valores (importes calculados a mano) y efectos (la lista de repartos y el contador).
- **Técnicas:** partición de equivalencia, valores límite, transición de estados, relación metamórfica, oráculo independiente (cálculo paralelo con fracciones) y *fuzzing* con semilla fija.
- **Identificadores:** cada método lleva en su descripción un código como `[IGU-05]` y los requisitos que cubre (`RF-15`), para la trazabilidad con el Plan de Pruebas.

Los resultados esperados salen del contrato y de las fórmulas del modelo verbal, calculados a mano, nunca de ejecutar el código.
""")

INTROS = {
    1: "El contrato no tiene un endpoint de opciones: RF-08 (porcentajes 0, 10, 15 y 20) se prueba con los valores que la API acepta.",
    2: "Particiones y límites de `cuenta`, `comensales` y `porcentaje`; los tres redondeos con ajuste al primer comensal (RF-15).",
    3: "Reparto según consumo: suma de consumos, propina por comensal, ajuste de redondeo y los ejemplos numéricos del contrato.",
    4: "Un **oráculo independiente** recalcula cada reparto con enteros y fracciones y lo compara con la API (300 casos aleatorios de semilla fija).",
    5: "Estadísticas, consulta, eliminación e identificadores. Es una prueba de **transición de estados**: contador en 0, reparto válido, intento inválido y eliminación.",
    6: "Prueba de **contrato**: un validador de esquemas (el de la Sesión 10, ampliado con `enum`, `minItems` y `maxItems`) revisa la estructura de cada respuesta.",
    7: "Rutas desconocidas, `405` con `Allow`, cuerpos que no son JSON y límites de tamaño (valores límite de 65 536 y 65 537 bytes).",
    8: "Riesgos de OWASP API 2023 que aplican: asignación masiva (API3), consumo de recursos (API4) y filtración de detalles internos (API8); además *fuzzing* y concurrencia.",
    9: "Propiedades de los métodos HTTP (GET seguro, POST no idempotente, DELETE idempotente en su efecto) y un umbral de tiempo de 1 s.",
}
clases_por_seccion = {}
for numero, titulo, cuerpo in secciones:
    clases = re.findall(r"^class (\w+)\(", cuerpo, flags=re.M)
    clases_por_seccion[numero] = [c for c in clases if c != "PruebaBase"]
    md(f"## {numero}. {titulo}\n\n{INTROS.get(numero, '')}")
    codigo(cuerpo)
    if clases_por_seccion[numero]:
        codigo("ejecutar(" + ", ".join(clases_por_seccion[numero]) + ")")

todas = [c for n in sorted(clases_por_seccion) for c in clases_por_seccion[n]]
md("""
## Suite completa, en un orden distinto al de escritura

Si las pruebas son independientes, el orden no importa. Se ejecutan todas las clases invertidas.
""")
codigo("resultado = ejecutar(\n    " + ",\n    ".join(reversed(todas)) + ",\n)\n"
       'print()\nprint("Pruebas ejecutadas:", resultado.testsRun)\n'
       'print("Fallos:", len(resultado.failures), "| Errores:", len(resultado.errors))\n'
       'print("Resultado global:", "la suite pasó" if resultado.wasSuccessful() else "hay pruebas que revisar")')

md("""
## Cierre: apagar el servidor

Se apaga siempre, incluso si algo falló antes (`try` y `finally` de la Sesión 07), para no dejar servidores huérfanos.
""")
codigo('''
try:
    servidor.shutdown()
finally:
    servidor.server_close()
print("La API se detuvo.")
''')

md("""
## Qué se encontró al probar

Al escribir esta suite apareció un defecto real, **DEF-001**: si el servidor respondía `405` o `413` sin leer el cuerpo que el cliente aún estaba enviando, en Windows el sistema operativo reiniciaba la conexión y el cliente recibía `ConnectionAbortedError [WinError 10053]` en vez de la respuesta, de forma intermitente. Se corrigió con `_descartar_cuerpo()` (lee y descarta el cuerpo no usado antes de responder); las pruebas `HTT-02`, `HTT-12` y `CTR-05` lo confirman y la regresión completa quedó estable.

Además, el análisis de mutantes (`api/analisis_de_mutantes.py`) introduce 31 defectos a propósito en la API y comprueba que esta misma suite los detecta todos.
""")

# ----------------------------------------------------------------------------
# Ejecución de las celdas de código (sustituye al kernel de Jupyter)
# ----------------------------------------------------------------------------
espacio = {"__name__": "__main__"}
contador = 0
fallos = 0
for celda in celdas:
    if celda["cell_type"] != "code":
        continue
    contador += 1
    celda["execution_count"] = contador
    salida = io.StringIO()
    try:
        with contextlib.redirect_stdout(salida), contextlib.redirect_stderr(salida):
            exec(compile("".join(celda["source"]), f"<celda {contador}>", "exec"), espacio)
    except Exception:                                   # noqa: BLE001
        fallos += 1
        salida.write(traceback.format_exc())
    texto = salida.getvalue()
    if texto:
        celda["outputs"] = [{"name": "stdout", "output_type": "stream", "text": texto.splitlines(keepends=True)}]

cuaderno = {"cells": celdas, "metadata": {
    "kernelspec": {"display_name": "Python 3 (ipykernel)", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": sys.version.split()[0]}}, "nbformat": 4, "nbformat_minor": 5}
for i, celda in enumerate(celdas):
    celda["id"] = f"celda{i:03d}"
SALIDA.write_text(json.dumps(cuaderno, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"Cuaderno generado: {SALIDA.name} | celdas de código: {contador} | con excepción: {fallos}")
ultima = [c for c in celdas if c["cell_type"] == "code" and "Resultado global" in "".join(c["source"])][0]
print("".join(ultima["outputs"][0]["text"][-4:]))
