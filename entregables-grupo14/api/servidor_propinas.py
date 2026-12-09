"""API de "Propinas y división de cuenta" (Grupo 14), según el Contrato de la Fase 0.

Expone por HTTP/JSON la misma lógica de negocio que la aplicación de consola descrita en el modelo verbal
del proyecto (RF-03 a RF-18). Usa solo la biblioteca estándar, igual que la API de práctica de la guía de la
Sesión 10: http.server para el servidor y json para los datos.

| Método | Ruta                      | Qué hace                              | Éxito                   |
|--------|---------------------------|---------------------------------------|-------------------------|
| POST   | /api/repartos/iguales     | Crea un reparto en partes iguales     | 201 + Location          |
| POST   | /api/repartos/consumo     | Crea un reparto según consumo         | 201 + Location          |
| GET    | /api/repartos             | Lista los repartos (ordenados por id) | 200                     |
| GET    | /api/repartos/{id}        | Devuelve un reparto                   | 200                     |
| DELETE | /api/repartos/{id}        | Elimina un reparto                    | 204 sin cuerpo          |
| GET    | /api/stats                | Cuentas repartidas en la sesión       | 200                     |

Errores: 400 (validación o JSON mal formado), 404 (ruta o id inexistente), 405 + Allow (método no permitido),
413 (cuerpo mayor que 64 KB; añadido por la API, ver README).
"""
import json
import re
import threading
from decimal import ROUND_HALF_UP, Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ----------------------------------------------------------------------------
# Reglas de negocio (modelo verbal y contrato)
# ----------------------------------------------------------------------------
PORCENTAJE_MINIMO = Decimal(0)               # RF-09
PORCENTAJE_MAXIMO = Decimal(50)              # RF-09
COMENSALES_MINIMO = 1                        # RF-06
COMENSALES_MAXIMO = 50                       # RF-06
# Añadidos de la API (no están en el contrato): tope por valor, para evitar desbordes y consumo ilimitado
# de recursos (OWASP API4:2023), y tamaño máximo del cuerpo.
VALOR_MAXIMO = Decimal(1_000_000_000)
TAMANO_MAXIMO_CUERPO = 64 * 1024             # bytes

CENTAVO = Decimal("0.01")


class ErrorDeValidacion(Exception):
    """Dato de entrada inválido; se traduce en una respuesta 400 con {"error": mensaje}."""


def redondear(valor):
    """RF-14: redondea a dos decimales, mitad hacia arriba (redondeo comercial)."""
    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def _es_numero(valor):
    # En Python, True y False también son enteros: se rechazan a propósito.
    return isinstance(valor, (int, Decimal)) and not isinstance(valor, bool)


def validar_dinero(valor, campo):
    """RF-04: la cuenta y cada consumo deben ser números mayores que cero."""
    if not _es_numero(valor):
        raise ErrorDeValidacion(f"'{campo}' debe ser un número.")
    valor = Decimal(valor)
    if valor <= 0:
        raise ErrorDeValidacion(f"'{campo}' debe ser mayor que cero.")
    if valor > VALOR_MAXIMO:
        raise ErrorDeValidacion(f"'{campo}' no puede superar {VALOR_MAXIMO}.")
    redondeado = redondear(valor)
    if redondeado <= 0:
        raise ErrorDeValidacion(f"'{campo}' debe ser al menos 0.01 al redondear a dos decimales.")
    return redondeado


def validar_comensales(valor):
    """RF-06: número entero entre 1 y 50."""
    if not isinstance(valor, int) or isinstance(valor, bool):
        raise ErrorDeValidacion("'comensales' debe ser un número entero.")
    if not COMENSALES_MINIMO <= valor <= COMENSALES_MAXIMO:
        raise ErrorDeValidacion(f"'comensales' debe estar entre {COMENSALES_MINIMO} y {COMENSALES_MAXIMO}.")
    return valor


def validar_porcentaje(valor):
    """RF-08 y RF-09: 0, 10, 15 o 20, o un valor personalizado entre 0 y 50."""
    if not _es_numero(valor):
        raise ErrorDeValidacion("'porcentaje' debe ser un número.")
    valor = Decimal(valor)
    if not PORCENTAJE_MINIMO <= valor <= PORCENTAJE_MAXIMO:
        raise ErrorDeValidacion(f"'porcentaje' debe estar entre {PORCENTAJE_MINIMO} y {PORCENTAJE_MAXIMO}.")
    return valor


def validar_consumos(valor):
    """RF-05 y RF-07: entre 1 y 50 consumos; cada uno es dinero válido."""
    if not isinstance(valor, list):
        raise ErrorDeValidacion("'consumos' debe ser una lista de números.")
    if not COMENSALES_MINIMO <= len(valor) <= COMENSALES_MAXIMO:
        raise ErrorDeValidacion(
            f"'consumos' debe tener entre {COMENSALES_MINIMO} y {COMENSALES_MAXIMO} elementos (uno por comensal).")
    return [validar_dinero(c, f"consumos[{i}]") for i, c in enumerate(valor)]


def _numero(decimal):
    """Convierte un Decimal de dos decimales a número JSON (float exacto para estos rangos)."""
    return float(decimal)


def repartir_iguales(cuenta, porcentaje, comensales):
    """RF-10, RF-11, RF-14, RF-15: reparto en partes iguales."""
    cuenta = validar_dinero(cuenta, "cuenta")
    porcentaje = validar_porcentaje(porcentaje)
    comensales = validar_comensales(comensales)
    propina = redondear(cuenta * porcentaje / 100)
    total = cuenta + propina
    pagos = [redondear(total / comensales)] * comensales
    pagos[0] += total - sum(pagos)         # RF-15: la diferencia por redondeo va al primer comensal
    return {"tipo": "iguales", "cuenta": _numero(cuenta), "porcentaje": _numero(porcentaje),
            "propina": _numero(propina), "total": _numero(total),
            "pagos": [_numero(p) for p in pagos], "comensales": comensales}


def repartir_por_consumo(consumos, porcentaje):
    """RF-10, RF-12, RF-13, RF-14, RF-15: reparto según el consumo de cada comensal."""
    consumos = validar_consumos(consumos)
    porcentaje = validar_porcentaje(porcentaje)
    cuenta = sum(consumos)                                              # RF-12
    propina = redondear(cuenta * porcentaje / 100)                      # RF-10
    total = cuenta + propina
    pagos = [redondear(c + c * porcentaje / 100) for c in consumos]     # RF-13
    pagos[0] += total - sum(pagos)                                      # RF-15
    return {"tipo": "consumo", "cuenta": _numero(cuenta), "porcentaje": _numero(porcentaje),
            "propina": _numero(propina), "total": _numero(total),
            "pagos": [_numero(p) for p in pagos], "comensales": len(consumos),
            "consumos": [_numero(c) for c in consumos]}


# ----------------------------------------------------------------------------
# Estado de la sesión (en memoria)
# ----------------------------------------------------------------------------
_candado = threading.Lock()
_datos = {}


def reiniciar_datos():
    """Deja la sesión en un estado inicial conocido (muy útil para las pruebas)."""
    with _candado:
        _datos.clear()
        _datos["repartos"] = {}
        _datos["siguiente_id"] = 1


def _registrar(resultado):
    with _candado:
        ident = _datos["siguiente_id"]
        _datos["siguiente_id"] += 1
        # El id lo asigna siempre el servidor; el primer campo del reparto.
        reparto = {"id": ident, **resultado}
        _datos["repartos"][ident] = reparto
    return reparto


def _rechazar_constante(nombre):
    raise ValueError(f"Constante JSON no permitida: {nombre}")


# ----------------------------------------------------------------------------
# Servidor HTTP
# ----------------------------------------------------------------------------
class ManejadorPropinas(BaseHTTPRequestHandler):
    PERMITIDOS = {"iguales": "POST", "consumo": "POST", "coleccion": "GET",
                  "reparto": "GET, DELETE", "stats": "GET"}

    def log_message(self, formato, *args):
        pass  # sin registro por petición

    # ---------- utilidades ----------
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

    def _error(self, estado, mensaje, cabeceras=None):
        self._responder(estado, {"error": mensaje}, cabeceras)

    def _descartar_cuerpo(self):
        """Lee y tira el cuerpo que el cliente ya está enviando (hasta un tope), sin interpretarlo.

        Si se responde sin leerlo y se cierra la conexión con bytes pendientes, el sistema operativo
        reinicia la conexión y el cliente nunca llega a leer la respuesta (error 10053 en Windows).
        """
        try:
            pendiente = min(int(self.headers.get("Content-Length", 0)), 1024 * 1024)
        except ValueError:
            return
        while pendiente > 0:
            trozo = self.rfile.read(min(pendiente, 8192))
            if not trozo:
                break
            pendiente -= len(trozo)

    def _leer_json(self):
        """Devuelve (cuerpo, None) o (None, (estado, mensaje))."""
        try:
            largo = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return None, (400, "Content-Length inválido.")
        if largo < 0:
            return None, (400, "Content-Length inválido.")
        if largo > TAMANO_MAXIMO_CUERPO:
            self._descartar_cuerpo()
            return None, (413, f"El cuerpo no puede superar {TAMANO_MAXIMO_CUERPO} bytes.")
        crudo = self.rfile.read(largo) if largo else b""
        try:
            # parse_float=Decimal conserva los decimales exactos (0.1 no se vuelve 0.1000000000000000055).
            return json.loads(crudo.decode("utf-8"), parse_float=Decimal,
                              parse_constant=_rechazar_constante), None
        except (UnicodeDecodeError, ValueError, RecursionError):
            return None, (400, "El cuerpo no es JSON válido.")

    def _ruta(self):
        ruta = self.path.split("?")[0].rstrip("/") or "/"
        fijas = {"/api/repartos/iguales": "iguales", "/api/repartos/consumo": "consumo",
                 "/api/repartos": "coleccion", "/api/stats": "stats"}
        if ruta in fijas:
            return fijas[ruta], None
        coincidencia = re.fullmatch(r"/api/repartos/(\d+)", ruta)
        if coincidencia:
            return "reparto", int(coincidencia.group(1))
        return None, None

    def _despachar(self, metodo):
        tipo, ident = self._ruta()
        if not (metodo == "POST" and tipo in ("iguales", "consumo")):
            self._descartar_cuerpo()      # estas rutas no usan el cuerpo: se descarta antes de responder
        if tipo is None:
            return self._error(404, "Ruta no encontrada.")
        permitidos = self.PERMITIDOS[tipo]
        if metodo not in permitidos.split(", "):
            return self._error(405, "Método no permitido en esta ruta.", {"Allow": permitidos})
        return getattr(self, f"_{metodo.lower()}_{tipo}")(ident)

    # ---------- manejadores por método HTTP ----------
    def do_GET(self):
        self._despachar("GET")

    def do_POST(self):
        self._despachar("POST")

    def do_PUT(self):
        self._despachar("PUT")

    def do_PATCH(self):
        self._despachar("PATCH")

    def do_DELETE(self):
        self._despachar("DELETE")

    # ---------- operaciones ----------
    def _crear(self, funcion):
        cuerpo, problema = self._leer_json()
        if problema:
            return self._error(*problema)
        if not isinstance(cuerpo, dict):
            return self._error(400, "El cuerpo debe ser un objeto JSON.")
        try:
            resultado = funcion(cuerpo)
        except ErrorDeValidacion as error:
            return self._error(400, str(error))
        reparto = _registrar(resultado)
        self._responder(201, reparto, {"Location": f"/api/repartos/{reparto['id']}"})

    def _post_iguales(self, _):
        # .get(): un campo ausente llega como None y la validación lo rechaza como "no es número".
        self._crear(lambda c: repartir_iguales(c.get("cuenta"), c.get("porcentaje"), c.get("comensales")))

    def _post_consumo(self, _):
        self._crear(lambda c: repartir_por_consumo(c.get("consumos"), c.get("porcentaje")))

    def _get_coleccion(self, _):
        with _candado:
            lista = sorted(_datos["repartos"].values(), key=lambda r: r["id"])
        self._responder(200, lista)

    def _get_reparto(self, ident):
        with _candado:
            reparto = _datos["repartos"].get(ident)
        if reparto is None:
            return self._error(404, "Reparto no encontrado.")
        self._responder(200, reparto)

    def _delete_reparto(self, ident):
        with _candado:
            existia = _datos["repartos"].pop(ident, None) is not None
        if not existia:
            return self._error(404, "Reparto no encontrado.")
        self._responder(204)

    def _get_stats(self, _):
        with _candado:
            cantidad = len(_datos["repartos"])
        self._responder(200, {"cuentas_repartidas": cantidad})   # RF-18


def iniciar_servidor(puerto=0, host="127.0.0.1"):
    """Enciende la API en un hilo aparte. Con puerto=0 el sistema operativo elige uno libre.

    Devuelve (servidor, url_base). Para apagarla: servidor.shutdown(); servidor.server_close().
    """
    reiniciar_datos()
    servidor = ThreadingHTTPServer((host, puerto), ManejadorPropinas)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor, f"http://{host}:{servidor.server_address[1]}"


if __name__ == "__main__":
    servidor, url = iniciar_servidor(8000)
    print(f"API de Propinas y división de cuenta escuchando en {url}  (Ctrl+C para detener)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        servidor.shutdown()
        servidor.server_close()
