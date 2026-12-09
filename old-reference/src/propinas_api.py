"""API de propinas y division de cuenta (solo biblioteca estandar).

Especificacion implementada (del PDF Grupo 14, RF-01..RF-18 adaptados a REST):

  POST /api/repartos/iguales  {"cuenta": >0, "porcentaje": 0..50, "comensales": 1..50}
  POST /api/repartos/consumo  {"consumos": [>0, ...] (1..50 items), "porcentaje": 0..50}
  GET  /api/repartos           lista
  GET  /api/repartos/{id}      uno (200 / 404)
  DELETE /api/repartos/{id}    elimina (204 / 404)
  GET  /api/stats              {"cuentas_repartidas": n}  (RF-18)

Reglas de negocio (RF-10..RF-15):
  propina = redondeo2(cuenta * porcentaje / 100)
  total   = redondeo2(cuenta + propina)
  iguales: cada pago = redondeo2(total / n); la diferencia por redondeo
           (total - suma) se suma al primer comensal.
  consumo: cuenta = suma(consumos); cada pago_i = redondeo2(consumo_i * (1+p/100));
           misma correccion al primero.
Todos los valores de dinero se redondean a 2 decimales.
El cliente no puede imponer el id: se ignora si llega en el cuerpo.

Uso:
  python -m src.propinas_api [puerto]   # por defecto 8000
"""

import json
import math
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

COMENSALES_MIN = 1
COMENSALES_MAX = 50
PORCENTAJE_MIN = 0.0
PORCENTAJE_MAX = 50.0

_candado = threading.Lock()
_datos = {}


def reiniciar_datos():
    """Deja los datos en un estado inicial conocido (accesorio fresco)."""
    with _candado:
        _datos.clear()
        _datos["repartos"] = {}
        _datos["siguiente_id"] = 1


reiniciar_datos()


def r2(valor):
    """Redondea dinero a dos decimales."""
    return round(float(valor), 2)


def _es_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)


def validar_porcentaje(valor):
    if not _es_numero(valor):
        return "El campo 'porcentaje' es obligatorio y debe ser un numero entre 0 y 50."
    if not PORCENTAJE_MIN <= float(valor) <= PORCENTAJE_MAX:
        return f"El campo 'porcentaje' debe estar entre {int(PORCENTAJE_MIN)} y {int(PORCENTAJE_MAX)}."
    return None


def validar_cuenta(valor):
    if not _es_numero(valor):
        return "El campo 'cuenta' es obligatorio y debe ser un numero mayor que cero."
    if not float(valor) > 0:
        return "El campo 'cuenta' es obligatorio y debe ser un numero mayor que cero."
    return None


def validar_comensales(valor):
    if not isinstance(valor, int) or isinstance(valor, bool):
        return f"El campo 'comensales' debe ser un entero entre {COMENSALES_MIN} y {COMENSALES_MAX}."
    if not COMENSALES_MIN <= valor <= COMENSALES_MAX:
        return f"El campo 'comensales' debe ser un entero entre {COMENSALES_MIN} y {COMENSALES_MAX}."
    return None


def validar_consumos(valor):
    if not isinstance(valor, list):
        return "El campo 'consumos' es obligatorio y debe ser una lista de 1 a 50 consumos."
    if not COMENSALES_MIN <= len(valor) <= COMENSALES_MAX:
        return "El campo 'consumos' es obligatorio y debe ser una lista de 1 a 50 consumos."
    for consumo in valor:
        if not _es_numero(consumo) or not float(consumo) > 0:
            return "Cada consumo debe ser un numero mayor que cero."
    return None


def validar_iguales(cuerpo):
    if not isinstance(cuerpo, dict):
        return "El cuerpo debe ser un objeto JSON."
    for campo in ("cuenta", "porcentaje", "comensales"):
        if campo not in cuerpo:
            return f"Falta el campo obligatorio '{campo}'."
    return validar_cuenta(cuerpo["cuenta"]) or validar_porcentaje(cuerpo["porcentaje"]) or validar_comensales(
        cuerpo["comensales"]
    )


def validar_consumo(cuerpo):
    if not isinstance(cuerpo, dict):
        return "El cuerpo debe ser un objeto JSON."
    for campo in ("consumos", "porcentaje"):
        if campo not in cuerpo:
            return f"Falta el campo obligatorio '{campo}'."
    return validar_consumos(cuerpo["consumos"]) or validar_porcentaje(cuerpo["porcentaje"])


def calcular_iguales(cuenta, porcentaje, comensales):
    cuenta = r2(cuenta)
    propina = r2(cuenta * float(porcentaje) / 100)
    total = r2(cuenta + propina)
    pagos = [r2(total / comensales)] * comensales
    pagos[0] = r2(pagos[0] + r2(total - r2(sum(pagos))))
    return {"cuenta": cuenta, "porcentaje": float(porcentaje), "propina": propina, "total": total, "pagos": pagos,
            "comensales": comensales}


def calcular_consumo(consumos, porcentaje):
    consumos = [r2(c) for c in consumos]
    cuenta = r2(sum(consumos))
    propina = r2(cuenta * float(porcentaje) / 100)
    total = r2(cuenta + propina)
    pagos = [r2(c * (1 + float(porcentaje) / 100)) for c in consumos]
    pagos[0] = r2(pagos[0] + r2(total - r2(sum(pagos))))
    return {"cuenta": cuenta, "porcentaje": float(porcentaje), "propina": propina, "total": total, "pagos": pagos,
            "comensales": len(consumos), "consumos": consumos}


class ManejadorPropinas(BaseHTTPRequestHandler):
    PERMITIDOS = {
        "iguales": "POST",
        "consumo": "POST",
        "coleccion": "GET",
        "reparto": "GET, DELETE",
        "stats": "GET",
    }

    def log_message(self, formato, *args):
        pass

    def _responder(self, estado, datos=None, cabeceras=None):
        cuerpo = b"" if datos is None else json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(estado)
        if datos is not None:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        for nombre, valor in (cabeceras or {}).items():
            self.send_header(nombre, valor)
        self.end_headers()
        if cuerpo:
            self.wfile.write(cuerpo)

    def _leer_json(self):
        largo = int(self.headers.get("Content-Length", 0))
        crudo = self.rfile.read(largo) if largo else b""
        try:
            return json.loads(crudo.decode("utf-8")), None
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, "El cuerpo no es JSON valido."

    def _ruta(self):
        ruta = self.path.split("?")[0].rstrip("/") or "/"
        if ruta == "/api/repartos/iguales":
            return "iguales", None
        if ruta == "/api/repartos/consumo":
            return "consumo", None
        if ruta == "/api/repartos":
            return "coleccion", None
        coincidencia = re.fullmatch(r"/api/repartos/(\d+)", ruta)
        if coincidencia:
            return "reparto", int(coincidencia.group(1))
        if ruta == "/api/stats":
            return "stats", None
        return None, None

    def _no_encontrada(self):
        self._responder(404, {"error": "Ruta no encontrada."})

    def _no_permitido(self, tipo):
        self._responder(405, {"error": "Metodo no permitido en esta ruta."}, {"Allow": self.PERMITIDOS[tipo]})

    def _guardar(self, tipo, detalle):
        with _candado:
            nuevo_id = _datos["siguiente_id"]
            _datos["siguiente_id"] += 1
            reparto = {"id": nuevo_id, "tipo": tipo, **detalle}
            _datos["repartos"][nuevo_id] = reparto
        return reparto

    def do_GET(self):
        tipo, ident = self._ruta()
        if tipo is None:
            return self._no_encontrada()
        if tipo == "coleccion":
            with _candado:
                lista = sorted(_datos["repartos"].values(), key=lambda r: r["id"])
            return self._responder(200, lista)
        if tipo == "reparto":
            with _candado:
                reparto = _datos["repartos"].get(ident)
            if reparto is None:
                return self._responder(404, {"error": "Reparto no encontrado."})
            return self._responder(200, reparto)
        if tipo == "stats":
            with _candado:
                n = len(_datos["repartos"])
            return self._responder(200, {"cuentas_repartidas": n})
        return self._no_permitido(tipo)

    def do_POST(self):
        tipo, _ = self._ruta()
        if tipo is None:
            return self._no_encontrada()
        if tipo == "iguales":
            cuerpo, error = self._leer_json()
            error = error or validar_iguales(cuerpo)
            if error:
                return self._responder(400, {"error": error})
            reparto = self._guardar("iguales", calcular_iguales(cuerpo["cuenta"], cuerpo["porcentaje"],
                                                               cuerpo["comensales"]))
            return self._responder(201, reparto, {"Location": f"/api/repartos/{reparto['id']}"})
        if tipo == "consumo":
            cuerpo, error = self._leer_json()
            error = error or validar_consumo(cuerpo)
            if error:
                return self._responder(400, {"error": error})
            reparto = self._guardar("consumo", calcular_consumo(cuerpo["consumos"], cuerpo["porcentaje"]))
            return self._responder(201, reparto, {"Location": f"/api/repartos/{reparto['id']}"})
        return self._no_permitido(tipo)

    def do_DELETE(self):
        tipo, ident = self._ruta()
        if tipo is None:
            return self._no_encontrada()
        if tipo != "reparto":
            return self._no_permitido(tipo)
        with _candado:
            existia = _datos["repartos"].pop(ident, None) is not None
        if not existia:
            return self._responder(404, {"error": "Reparto no encontrado."})
        return self._responder(204)

    def do_PUT(self):
        tipo, _ = self._ruta()
        if tipo is None:
            return self._no_encontrada()
        return self._no_permitido(tipo)

    def do_PATCH(self):
        tipo, _ = self._ruta()
        if tipo is None:
            return self._no_encontrada()
        return self._no_permitido(tipo)


def crear_servidor(puerto=8000):
    return ThreadingHTTPServer(("127.0.0.1", puerto), ManejadorPropinas)


if __name__ == "__main__":
    import sys

    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    reiniciar_datos()
    with crear_servidor(puerto) as servidor:
        print(f"API de propinas en http://127.0.0.1:{puerto}")
        servidor.serve_forever()
