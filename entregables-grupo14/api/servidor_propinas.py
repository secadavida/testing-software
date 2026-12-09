"""API de "Propinas y división de cuenta" (Grupo 14).

Expone por HTTP/JSON la misma lógica de negocio que la aplicación de consola descrita
en el modelo verbal del proyecto (RF-03 a RF-18). Usa solo la biblioteca estándar, igual que
la API de práctica de la guía de la Sesión 10: http.server para el servidor y json para los datos.

Especificación resumida (la versión completa está en README.md):

| Método | Ruta                 | Qué hace                                         | Respuestas            |
|--------|----------------------|--------------------------------------------------|-----------------------|
| GET    | /propinas/opciones   | Porcentajes ofrecidos y límites de los datos     | 200                   |
| POST   | /repartos/iguales    | Reparte en partes iguales                        | 201 (+Location), 400  |
| POST   | /repartos/consumo    | Reparte según el consumo de cada comensal        | 201 (+Location), 400  |
| GET    | /repartos            | Lista los repartos de la sesión                  | 200                   |
| GET    | /repartos/{id}       | Devuelve un reparto                              | 200, 404              |
| GET    | /sesion              | Cuántas cuentas se repartieron en la sesión      | 200                   |
| DELETE | /sesion              | Inicia una sesión nueva (borra los repartos)     | 204                   |

Otros códigos: 404 ruta desconocida, 405 método no permitido (con cabecera Allow),
413 cuerpo demasiado grande.
"""
import json
import re
import threading
from decimal import ROUND_HALF_UP, Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ----------------------------------------------------------------------------
# Reglas de negocio (modelo verbal del proyecto)
# ----------------------------------------------------------------------------
PORCENTAJES_SUGERIDOS = [0, 10, 15, 20]      # RF-08
PORCENTAJE_MINIMO = Decimal(0)               # RF-09
PORCENTAJE_MAXIMO = Decimal(50)              # RF-09
COMENSALES_MINIMO = 1                        # RF-06
COMENSALES_MAXIMO = 50                       # RF-06
# Supuesto de la API (no está en el modelo verbal): tope por valor para evitar desbordes
# y consumo ilimitado de recursos (OWASP API4:2023).
VALOR_MAXIMO = Decimal(1_000_000_000)
TAMANO_MAXIMO_CUERPO = 64 * 1024             # bytes

CENTAVO = Decimal("0.01")


class ErrorDeValidacion(Exception):
    """Dato de entrada inválido; se traduce en una respuesta 400."""

    def __init__(self, mensaje, campo=None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.campo = campo


def redondear(valor):
    """RF-14: redondea a dos decimales, mitad hacia arriba (redondeo comercial)."""
    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def _es_numero(valor):
    # En Python, True y False también son enteros: se rechazan a propósito.
    return isinstance(valor, (int, Decimal)) and not isinstance(valor, bool)


def validar_dinero(valor, campo):
    """RF-04: la cuenta y cada consumo deben ser números mayores que cero."""
    if not _es_numero(valor):
        raise ErrorDeValidacion(f"'{campo}' debe ser un número.", campo)
    valor = Decimal(valor)
    if valor <= 0:
        raise ErrorDeValidacion(f"'{campo}' debe ser mayor que cero.", campo)
    if valor > VALOR_MAXIMO:
        raise ErrorDeValidacion(f"'{campo}' no puede superar {VALOR_MAXIMO}.", campo)
    redondeado = redondear(valor)
    if redondeado <= 0:
        raise ErrorDeValidacion(f"'{campo}' debe ser al menos 0.01 al redondear a dos decimales.", campo)
    return redondeado


def validar_comensales(valor):
    """RF-06: número entero entre 1 y 50."""
    if not isinstance(valor, int) or isinstance(valor, bool):
        raise ErrorDeValidacion("'comensales' debe ser un número entero.", "comensales")
    if not COMENSALES_MINIMO <= valor <= COMENSALES_MAXIMO:
        raise ErrorDeValidacion(
            f"'comensales' debe estar entre {COMENSALES_MINIMO} y {COMENSALES_MAXIMO}.", "comensales")
    return valor


def validar_porcentaje(valor):
    """RF-08 y RF-09: 0, 10, 15 o 20, o un valor personalizado entre 0 y 50."""
    if not _es_numero(valor):
        raise ErrorDeValidacion("'porcentaje_propina' debe ser un número.", "porcentaje_propina")
    valor = Decimal(valor)
    if not PORCENTAJE_MINIMO <= valor <= PORCENTAJE_MAXIMO:
        raise ErrorDeValidacion(
            f"'porcentaje_propina' debe estar entre {PORCENTAJE_MINIMO} y {PORCENTAJE_MAXIMO}.",
            "porcentaje_propina")
    return valor


def validar_consumos(valor):
    """RF-05 y RF-07: entre 1 y 50 consumos; cada uno es dinero válido."""
    if not isinstance(valor, list):
        raise ErrorDeValidacion("'consumos' debe ser una lista de números.", "consumos")
    if not COMENSALES_MINIMO <= len(valor) <= COMENSALES_MAXIMO:
        raise ErrorDeValidacion(
            f"'consumos' debe tener entre {COMENSALES_MINIMO} y {COMENSALES_MAXIMO} elementos "
            "(uno por comensal).", "consumos")
    return [validar_dinero(c, f"consumos[{i}]") for i, c in enumerate(valor)]


def _como_numero(decimal):
    """Convierte un Decimal de dos decimales a número JSON (float exacto para estos rangos)."""
    return float(decimal)


def _resultado(tipo, cuenta, porcentaje, propina, total, pagos, ajuste):
    return {
        "tipo": tipo,
        "cuenta": _como_numero(cuenta),
        "porcentaje_propina": _como_numero(porcentaje),
        "propina": _como_numero(propina),
        "total": _como_numero(total),
        "comensales": len(pagos),
        "pagos": [{"comensal": i, "pago": _como_numero(p)} for i, p in enumerate(pagos, start=1)],
        "ajuste_redondeo": _como_numero(ajuste),
    }


def repartir_iguales(cuenta, porcentaje, comensales):
    """RF-10, RF-11, RF-14, RF-15: reparto en partes iguales."""
    cuenta = validar_dinero(cuenta, "cuenta")
    porcentaje = validar_porcentaje(porcentaje)
    comensales = validar_comensales(comensales)
    propina = redondear(cuenta * porcentaje / 100)
    total = cuenta + propina
    pagos = [redondear(total / comensales)] * comensales
    ajuste = total - sum(pagos)            # RF-15: diferencia por redondeo
    pagos[0] += ajuste                     # ... se suma o resta al primer comensal
    return _resultado("iguales", cuenta, porcentaje, propina, total, pagos, ajuste)


def repartir_por_consumo(consumos, porcentaje):
    """RF-10, RF-12, RF-13, RF-14, RF-15: reparto según el consumo de cada comensal."""
    consumos = validar_consumos(consumos)
    porcentaje = validar_porcentaje(porcentaje)
    cuenta = sum(consumos)                                              # RF-12
    propina = redondear(cuenta * porcentaje / 100)                      # RF-10
    total = cuenta + propina
    pagos = [redondear(c + c * porcentaje / 100) for c in consumos]     # RF-13
    ajuste = total - sum(pagos)                                         # RF-15
    pagos[0] += ajuste
    return _resultado("consumo", cuenta, porcentaje, propina, total, pagos, ajuste)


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
        reparto = {"id": ident, **resultado}
        _datos["repartos"][ident] = reparto
    return reparto


def _rechazar_constante(nombre):
    raise ValueError(f"Constante JSON no permitida: {nombre}")


# ----------------------------------------------------------------------------
# Servidor HTTP
# ----------------------------------------------------------------------------
class ManejadorPropinas(BaseHTTPRequestHandler):
    PERMITIDOS = {
        "opciones": "GET",
        "iguales": "POST",
        "consumo": "POST",
        "coleccion": "GET",
        "reparto": "GET",
        "sesion": "GET, DELETE",
    }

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

    def _error(self, estado, mensaje, campo=None, cabeceras=None):
        cuerpo = {"error": mensaje}
        if campo:
            cuerpo["campo"] = campo
        self._responder(estado, cuerpo, cabeceras)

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
        fijas = {"/propinas/opciones": "opciones", "/repartos/iguales": "iguales",
                 "/repartos/consumo": "consumo", "/repartos": "coleccion", "/sesion": "sesion"}
        if ruta in fijas:
            return fijas[ruta], None
        coincidencia = re.fullmatch(r"/repartos/(\d+)", ruta)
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
            return self._error(405, "Método no permitido en esta ruta.", cabeceras={"Allow": permitidos})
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
    def _get_opciones(self, _):
        self._responder(200, {
            "porcentajes_sugeridos": PORCENTAJES_SUGERIDOS,
            "porcentaje_personalizado": {"minimo": int(PORCENTAJE_MINIMO), "maximo": int(PORCENTAJE_MAXIMO)},
            "comensales": {"minimo": COMENSALES_MINIMO, "maximo": COMENSALES_MAXIMO},
        })

    def _crear(self, funcion):
        cuerpo, problema = self._leer_json()
        if problema:
            return self._error(*problema)
        if not isinstance(cuerpo, dict):
            return self._error(400, "El cuerpo debe ser un objeto JSON.")
        try:
            resultado = funcion(cuerpo)
        except ErrorDeValidacion as error:
            return self._error(400, error.mensaje, error.campo)
        reparto = _registrar(resultado)
        self._responder(201, reparto, {"Location": f"/repartos/{reparto['id']}"})

    def _post_iguales(self, _):
        # .get(): un campo ausente llega como None y la validación lo rechaza como "no es número".
        self._crear(lambda c: repartir_iguales(c.get("cuenta"), c.get("porcentaje_propina"),
                                               c.get("comensales")))

    def _post_consumo(self, _):
        self._crear(lambda c: repartir_por_consumo(c.get("consumos"), c.get("porcentaje_propina")))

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

    def _get_sesion(self, _):
        with _candado:
            cantidad = len(_datos["repartos"])
        self._responder(200, {"cuentas_repartidas": cantidad})   # RF-18

    def _delete_sesion(self, _):
        reiniciar_datos()
        self._responder(204)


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
