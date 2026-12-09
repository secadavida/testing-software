"""Genera Borrador_Mejoras_Plan_Sebas.pdf a partir de Borrador_Mejoras_Plan_Sebas.md con el mismo formato de los entregables.

Uso:  python generar_pdf_borrador.py
"""
import re
import subprocess
import sys
from pathlib import Path

import generar_pdf as g

AQUI = Path(__file__).parent
FUENTE = AQUI / "Borrador_Mejoras_Plan_Sebas.md"
SALIDA_HTML = AQUI / "Borrador_Mejoras_Plan_Sebas.html"
SALIDA_PDF = AQUI / "Borrador_Mejoras_Plan_Sebas.pdf"


def main():
    md = FUENTE.read_text(encoding="utf-8")
    intro = md[md.index("\n") + 1:md.index("## 0.")].strip()
    cuerpo_md = md[md.index("## 0."):]
    cuerpo_md = re.sub(r"^(#{2,3}) ", lambda m: m.group(1)[1:] + " ", cuerpo_md, flags=re.M)
    cuerpo_md = cuerpo_md.replace("\n---\n", "\n")
    portada = (
        '<div class="portada"><div class="curso">TESTING DE SOFTWARE</div>'
        '<div class="titulo">BORRADOR DE MEJORAS PARA EL PLAN DE PRUEBAS</div>'
        '<div class="proyecto">“PROPINAS Y DIVISIÓN DE CUENTA”<br>Proyecto 14 · Grupo 14</div>'
        + "".join(f'<div class="autor">{n}</div>' for n in g.INTEGRANTES)
        + '<div class="uni">UNIVERSIDAD NACIONAL DE COLOMBIA / MEDELLÍN, ANTIOQUIA<br>Facultad de Minas</div>'
        f'<div class="fecha">{g.FECHA}</div></div>')
    cuerpo = "<h1>Presentación</h1>" + g.convertir(intro) + g.convertir(cuerpo_md)
    SALIDA_HTML.write_text(
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Borrador de mejoras - Grupo 14</title>'
        f"<style>{g.CSS}</style></head><body>{portada}{cuerpo}</body></html>", encoding="utf-8")
    subprocess.run([str(g.EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={SALIDA_PDF}", SALIDA_HTML.as_uri()],
                   check=True, capture_output=True, timeout=120)
    SALIDA_HTML.unlink()
    print("PDF generado:", SALIDA_PDF)


if __name__ == "__main__":
    sys.exit(main())
