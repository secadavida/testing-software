"""Análisis de mutantes: ¿detecta la suite los defectos que se le introducen?

Es la versión automática del ejercicio "Para seguir practicando" de la Sesión 10 (introducir un defecto
en la API y ver qué pruebas lo detectan). Cada mutante cambia una línea de servidor_propinas.py en una
copia temporal y ejecuta la suite completa. Un mutante está "muerto" si alguna prueba falla (bien) y
"sobreviviente" si todas pasan (la suite tiene un hueco).

Uso:  python analisis_de_mutantes.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).parent
ORIGINAL = (AQUI / "servidor_propinas.py").read_text(encoding="utf-8")

# (descripción, texto original, texto mutado)
MUTANTES = [
    ("M01 redondeo bancario en lugar de mitad hacia arriba", "rounding=ROUND_HALF_UP", "rounding=ROUND_HALF_EVEN"),
    ("M02 máximo de comensales 51", "COMENSALES_MAXIMO = 50  ", "COMENSALES_MAXIMO = 51  "),
    ("M03 mínimo de comensales 0", "COMENSALES_MINIMO = 1  ", "COMENSALES_MINIMO = 0  "),
    ("M04 cuenta en cero aceptada (<= por <)", "    if valor <= 0:\n        raise ErrorDeValidacion(f\"'{campo}' debe ser mayor",
                                              "    if valor < 0:\n        raise ErrorDeValidacion(f\"'{campo}' debe ser mayor"),
    ("M05 porcentaje máximo 51", "PORCENTAJE_MAXIMO = Decimal(50)", "PORCENTAJE_MAXIMO = Decimal(51)"),
    ("M06 porcentaje mínimo -1", "PORCENTAJE_MINIMO = Decimal(0)", "PORCENTAJE_MINIMO = Decimal(-1)"),
    ("M07 sin ajuste de redondeo en partes iguales", "    pagos[0] += total - sum(pagos)         # RF-15",
                                                     "    pass                                   # RF-15"),
    ("M08 sin ajuste de redondeo en consumo", "    pagos[0] += total - sum(pagos)                                      # RF-15",
                                              "    pass                                                                # RF-15"),
    ("M09 el ajuste va al último comensal", "    pagos[0] += total - sum(pagos)         # RF-15",
                                            "    pagos[-1] += total - sum(pagos)        # RF-15"),
    ("M10 propina (iguales) sobre 10 en vez de 100",
     "    comensales = validar_comensales(comensales)\n    propina = redondear(cuenta * porcentaje / 100)",
     "    comensales = validar_comensales(comensales)\n    propina = redondear(cuenta * porcentaje / 10)"),
    ("M10b propina (consumo) sobre 10 en vez de 100", "    propina = redondear(cuenta * porcentaje / 100)                      # RF-10",
     "    propina = redondear(cuenta * porcentaje / 10)                       # RF-10"),
    ("M11 pago por consumo sin propina", "redondear(c + c * porcentaje / 100)", "redondear(c)"),
    ("M12 los booleanos se aceptan como números", "isinstance(valor, (int, Decimal)) and not isinstance(valor, bool)",
                                                  "isinstance(valor, (int, Decimal))"),
    ("M13 crear responde 200 en vez de 201", "self._responder(201, reparto,", "self._responder(200, reparto,"),
    ("M14 falta la cabecera Location", "{\"Location\": f\"/api/repartos/{reparto['id']}\"}", "None"),
    ("M15 405 sin cabecera Allow", "{\"Allow\": permitidos})", "None)"),
    ("M16 DELETE no elimina el reparto", "existia = _datos[\"repartos\"].pop(ident, None) is not None", "existia = ident in _datos[\"repartos\"]"),
    ("M16b DELETE responde 200 en vez de 204", "        self._responder(204)", "        self._responder(200, {})"),
    ("M16c el reparto por consumo no devuelve los consumos", "\"consumos\": [_numero(c) for c in consumos]}", "\"otro\": 0}"),
    ("M16d el servidor reutiliza ids tras eliminar", "ident = _datos[\"siguiente_id\"]", "ident = len(_datos[\"repartos\"]) + 1"),
    ("M17 el límite de cuerpo se duplica", "if largo > TAMANO_MAXIMO_CUERPO:", "if largo > TAMANO_MAXIMO_CUERPO * 2:"),
    ("M18 el límite de cuerpo es exclusivo en el borde", "if largo > TAMANO_MAXIMO_CUERPO:", "if largo >= TAMANO_MAXIMO_CUERPO:"),
    ("M19 consumos: máximo 51 elementos", "if not COMENSALES_MINIMO <= len(valor) <= COMENSALES_MAXIMO:",
                                          "if not COMENSALES_MINIMO <= len(valor) <= COMENSALES_MAXIMO + 1:"),
    ("M20 cuenta que redondea a 0.00 aceptada", "    if redondeado <= 0:", "    if redondeado < 0:"),
    ("M21 la cuenta ignora el último consumo", "cuenta = sum(consumos)  ", "cuenta = sum(consumos[:-1]) if len(consumos) > 1 else sum(consumos)  "),
    ("M22 el id repetido (no se incrementa)", "_datos[\"siguiente_id\"] += 1", "_datos[\"siguiente_id\"] += 0"),
    ("M24 NaN permitido en el JSON", "parse_constant=_rechazar_constante", "parse_constant=lambda c: Decimal(1)"),
    ("M25 comensales decimales aceptados", "if not isinstance(valor, int) or isinstance(valor, bool):\n        raise ErrorDeValidacion(\"'comensales'",
                                           "if isinstance(valor, bool):\n        raise ErrorDeValidacion(\"'comensales'"),
    ("M26 tope de valor eliminado", "if valor > VALOR_MAXIMO:", "if valor > VALOR_MAXIMO * 10**30:"),
    ("M27 contador de sesión cuenta de más", "cantidad = len(_datos[\"repartos\"])", "cantidad = len(_datos[\"repartos\"]) + 1"),
    ("M28 ruta con barra final no se acepta", ".rstrip(\"/\") or \"/\"", " or \"/\""),
]


def ejecutar_suite(carpeta):
    comando = [sys.executable, "-m", "unittest", "test_api_propinas"]
    return subprocess.run(comando, cwd=carpeta, capture_output=True, text=True, timeout=300)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sobrevivientes = []
    with tempfile.TemporaryDirectory() as temporal:
        carpeta = Path(temporal)
        shutil.copy(AQUI / "test_api_propinas.py", carpeta)
        # Línea base: la suite debe pasar con el código original.
        (carpeta / "servidor_propinas.py").write_text(ORIGINAL, encoding="utf-8")
        base = ejecutar_suite(carpeta)
        print("Línea base (sin mutar):", "pasa" if base.returncode == 0 else "FALLA")
        if base.returncode != 0:
            print(base.stderr[-2000:])
            return 1
        print()
        for descripcion, viejo, nuevo in MUTANTES:
            if ORIGINAL.count(viejo) != 1:
                print(f"{descripcion:62s} OMITIDO (el texto a mutar aparece {ORIGINAL.count(viejo)} veces)")
                continue
            (carpeta / "servidor_propinas.py").write_text(ORIGINAL.replace(viejo, nuevo), encoding="utf-8")
            try:
                resultado = ejecutar_suite(carpeta)
                muerto = resultado.returncode != 0
            except subprocess.TimeoutExpired:
                muerto = True    # un mutante que cuelga el servidor también se detecta
            print(f"{descripcion:62s} {'MUERTO' if muerto else 'SOBREVIVE  <-- hueco en la suite'}")
            if not muerto:
                sobrevivientes.append(descripcion)
    print()
    print(f"Mutantes: {len(MUTANTES)} | sobrevivientes: {len(sobrevivientes)}")
    return 0 if not sobrevivientes else 2


if __name__ == "__main__":
    sys.exit(main())
