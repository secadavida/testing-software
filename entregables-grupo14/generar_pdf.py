"""Genera Entregable1_Plan_de_Pruebas_Grupo14.pdf a partir de Entregable1_Plan_de_Pruebas.md.

Convierte el Markdown del plan (subconjunto: títulos, tablas, listas, citas, código, negrita, código en línea)
a HTML con formato de informe académico (portada centrada, secciones numeradas, tablas con borde) y lo
imprime a PDF con Microsoft Edge en modo headless.  Uso:  python generar_pdf.py
"""
import html
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).parent
FUENTE = AQUI / "Entregable1_Plan_de_Pruebas.md"
SALIDA_HTML = AQUI / "Entregable1_Plan_de_Pruebas_Grupo14.html"
SALIDA_PDF = AQUI / "Entregable1_Plan_de_Pruebas_Grupo14.pdf"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

INTEGRANTES = ["DAVID AGUDELO ARBOLEDA", "SEBASTIÁN CADAVID AHUMADA", "INTEGRANTE 3"]
FECHA = "9 de diciembre de 2026"

RESUMEN = """El presente plan de pruebas define el alcance, el enfoque, los criterios, los recursos y los riesgos de la verificación del sistema <b>Propinas y división de cuenta</b> (proyecto 14), una aplicación que calcula la propina de una cuenta y reparte el valor entre los comensales, en partes iguales o según el consumo de cada uno. Sus dieciocho requisitos funcionales (RF-01 a RF-18) se prueban en dos niveles: la lógica de negocio mediante una API HTTP/JSON desarrollada para este fin y la interfaz de consola mediante casos manuales guiados.

El diseño de casos aplica las técnicas de caja negra vistas en el curso: partición de equivalencia, análisis de valores límite, tabla de decisión y transición de estados, además de un oráculo de cálculo independiente, una relación metamórfica y análisis de mutantes. Durante la ejecución actual se validó el 100 % de la suite automatizada (84 casos exitosos, estables en 12 ejecuciones consecutivas), la detección de los 28 defectos introducidos a propósito en la API y la cobertura de 17 de los 18 requisitos con casos automatizados. En la ejecución se encontró un defecto real (DEF-001, respuestas 405 y 413 perdidas por conexión abortada), ya corregido y verificado. Los 16 casos manuales de la aplicación de consola permanecen como hito pendiente, marcado en la sección 12."""


def en_linea(texto):
    t = html.escape(texto, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def celdas(linea):
    return [c.strip() for c in linea.strip().strip("|").split("|")]


def convertir(md):
    salida, i, lineas = [], 0, md.split("\n")
    while i < len(lineas):
        l = lineas[i]
        if l.strip() == "---" or not l.strip():
            i += 1
        elif l.startswith("```"):
            bloque = []
            i += 1
            while not lineas[i].startswith("```"):
                bloque.append(lineas[i])
                i += 1
            i += 1
            salida.append("<pre>" + html.escape("\n".join(bloque)) + "</pre>")
        elif l.startswith("#"):
            nivel = len(l) - len(l.lstrip("#"))
            salida.append(f"<h{nivel}>{en_linea(l[nivel:].strip())}</h{nivel}>")
            i += 1
        elif l.startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].startswith("|"):
                filas.append(lineas[i])
                i += 1
            cab, cuerpo = celdas(filas[0]), [celdas(f) for f in filas[2:]]
            t = "<table><thead><tr>" + "".join(f"<th>{en_linea(c)}</th>" for c in cab) + "</tr></thead><tbody>"
            for fila in cuerpo:
                t += "<tr>" + "".join(f"<td>{en_linea(c)}</td>" for c in fila) + "</tr>"
            salida.append(t + "</tbody></table>")
        elif l.startswith(">"):
            texto = []
            while i < len(lineas) and lineas[i].startswith(">"):
                texto.append(lineas[i].lstrip("> "))
                i += 1
            salida.append("<blockquote>" + en_linea(" ".join(texto)) + "</blockquote>")
        elif re.match(r"\s*([-*]|\d+\.) ", l):
            ordenada = bool(re.match(r"\s*\d+\.", l))
            items = []
            while i < len(lineas) and re.match(r"\s*([-*]|\d+\.) ", lineas[i]):
                items.append(re.sub(r"^\s*([-*]|\d+\.) ", "", lineas[i]))
                i += 1
            etiqueta = "ol" if ordenada else "ul"
            salida.append(f"<{etiqueta}>" + "".join(f"<li>{en_linea(x)}</li>" for x in items) + f"</{etiqueta}>")
        else:
            parrafo = []
            while i < len(lineas) and lineas[i].strip() and not re.match(r"(#|\||>|```|---|\s*([-*]|\d+\.) )", lineas[i]):
                parrafo.append(lineas[i])
                i += 1
            salida.append("<p>" + en_linea(" ".join(parrafo)) + "</p>")
    return "\n".join(salida)


CSS = """
@page { size: Letter; margin: 2.3cm 2.3cm 2.3cm 2.3cm;
        @bottom-center { content: counter(page); font: 9pt Arial, sans-serif; color: #444; } }
@page :first { @bottom-center { content: none; } }
body { font-family: Arial, Helvetica, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #111; }
.portada { height: 23cm; display: flex; flex-direction: column; justify-content: center; align-items: center;
           text-align: center; page-break-after: always; }
.portada .curso { font-size: 15pt; font-weight: bold; letter-spacing: .5px; margin-bottom: 22px; }
.portada .titulo { font-size: 14pt; font-weight: bold; margin-bottom: 26px; }
.portada .proyecto { font-size: 13pt; margin-bottom: 40px; }
.portada .autor { font-size: 12.5pt; margin: 5px 0; }
.portada .uni { margin-top: 55px; font-size: 11pt; }
.portada .fecha { margin-top: 28px; font-size: 11pt; }
h1 { font-size: 15pt; margin: 22px 0 8px; page-break-after: avoid; }
h2 { font-size: 12.5pt; margin: 18px 0 6px; page-break-after: avoid; }
h3 { font-size: 11pt; margin: 14px 0 4px; page-break-after: avoid; }
p { margin: 6px 0; text-align: justify; }
ul, ol { margin: 6px 0 6px 20px; padding-left: 14px; } li { margin: 3px 0; }
table { border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 9pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #777; padding: 4px 6px; vertical-align: top; text-align: left; }
th { background: #e6e9ee; }
code { font-family: Consolas, 'Courier New', monospace; font-size: 9pt; background: #f1f1f1; padding: 0 2px; }
pre { font-family: Consolas, 'Courier New', monospace; font-size: 8.5pt; background: #f5f5f5; border: 1px solid #ccc;
      padding: 8px; white-space: pre-wrap; page-break-inside: avoid; }
blockquote { margin: 8px 0; padding: 6px 12px; border-left: 3px solid #888; background: #f7f7f7; font-size: 10pt; }
"""


def main():
    md = FUENTE.read_text(encoding="utf-8")
    cuerpo_md = md[md.index("## 1. Introducción"):]                  # sin el encabezado inicial
    # El Markdown usa "## N." para secciones y "### N.N" para subsecciones: se suben un nivel en el PDF.
    cuerpo_md = re.sub(r"^(#{2,3}) ", lambda m: m.group(1)[1:] + " ", cuerpo_md, flags=re.M)
    cuerpo_md = cuerpo_md.replace("[completar]", "Por asignar")
    cuerpo_md = cuerpo_md.replace("| Por asignar | Líder de pruebas | | |", f"| {INTEGRANTES[0].title()} | Integrante | | |")
    cuerpo_md = cuerpo_md.replace("| Por asignar | Docente / cliente | | |",
                                  f"| {INTEGRANTES[1].title()} | Integrante | | |\n| Integrante 3 | Integrante | | |\n| | Docente | | |")
    ficha = ("| Campo | Valor |\n|---|---|\n| Identificador del documento | PP-G14-001 |\n| Versión | 1.0 |\n"
             f"| Fecha | {FECHA} |\n| Proyecto | 14. Propinas y división de cuenta (Grupo 14) |\n"
             "| Integrantes | David Agudelo Arboleda, Sebastián Cadavid Ahumada, Integrante 3 |\n"
             "| Estructura | Plan de pruebas de ISO/IEC/IEEE 29119-3, citado por el curso en la Sesión 8 |\n"
             "| Entregable relacionado | Entregable #2: API y pruebas de API (carpeta `api/`) |")
    portada = (
        '<div class="portada"><div class="curso">TESTING DE SOFTWARE</div>'
        '<div class="titulo">ENTREGABLE 1: PLANIFICACIÓN DEL TESTING (PLAN DE PRUEBAS)</div>'
        '<div class="proyecto">“PROPINAS Y DIVISIÓN DE CUENTA”<br>Proyecto 14 · Grupo 14</div>'
        + "".join(f'<div class="autor">{n}</div>' for n in INTEGRANTES)
        + '<div class="uni">UNIVERSIDAD NACIONAL DE COLOMBIA / MEDELLÍN, ANTIOQUIA<br>Facultad de Minas</div>'
        f'<div class="fecha">{FECHA}</div></div>')
    cuerpo = ("<h1>Resumen</h1>" + "".join(f"<p>{p}</p>" for p in RESUMEN.split("\n\n"))
              + convertir(ficha) + convertir(cuerpo_md))
    SALIDA_HTML.write_text(
        f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Plan de Pruebas - Grupo 14</title>'
        f"<style>{CSS}</style></head><body>{portada}{cuerpo}</body></html>", encoding="utf-8")
    comando = [str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
               f"--print-to-pdf={SALIDA_PDF}", SALIDA_HTML.as_uri()]
    subprocess.run(comando, check=True, capture_output=True, timeout=120)
    print("PDF generado:", SALIDA_PDF)


if __name__ == "__main__":
    sys.exit(main())
