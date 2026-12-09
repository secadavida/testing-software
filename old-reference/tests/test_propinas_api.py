"""Suite de pruebas de la API de propinas (guia Sesion 10).

Tecnicas aplicadas: capas de verificacion, unittest con accesorio fresco,
particion de equivalencia + valores limite, contrato/esquema, propiedades de
metodos (GET seguro, DELETE con mismo efecto, POST no idempotente), tiempo de
respuesta como señal y suite independiente del orden.
Solo biblioteca estandar: unittest + urllib (igual que la guia).
"""

import json
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from collections import namedtuple
from http.server import ThreadingHTTPServer

sys.path.insert(0, ".")
from src.propinas_api import ManejadorPropinas, reiniciar_datos  # noqa: E402

Respuesta = namedtuple("Respuesta", ["estado", "cabeceras", "datos", "segundos"])

_servidor = ThreadingHTTPServer(("127.0.0.1", 0), ManejadorPropinas)
threading.Thread(target=_servidor.serve_forever, daemon=True).start()
BASE_URL = f"http://127.0.0.1:{_servidor.server_address[1]}"


def llamar(metodo, ruta, cuerpo=None, cuerpo_crudo=None, cabeceras=None):
    datos = cuerpo_crudo if cuerpo_crudo is not None else (
        json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None)
    peticion = urllib.request.Request(BASE_URL + ruta, data=datos, method=metodo,
                                      headers={"Content-Type": "application/json", **(cabeceras or {})})
    inicio = time.monotonic()
    try:
        with urllib.request.urlopen(peticion) as respuesta:
            estado, cab = respuesta.status, dict(respuesta.headers)
            crudo = respuesta.read()
    except urllib.error.HTTPError as e:
        estado, cab, crudo = e.code, dict(e.headers), e.read()
    segundos = time.monotonic() - inicio
    return Respuesta(estado, cab, json.loads(crudo.decode("utf-8")) if crudo else None, segundos)


# --- Validador de esquemas minimo (igual idea que la guia Sesion 10) ---
TIPOS = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float)}


def validar_esquema(dato, esquema, ruta="respuesta"):
    errores = []
    tipo = esquema.get("type")
    if tipo:
        ok = isinstance(dato, TIPOS[tipo])
        if tipo in ("integer", "number") and isinstance(dato, bool):
            ok = False
        if not ok:
            return [f"{ruta}: se esperaba '{tipo}' y llego {type(dato).__name__} ({dato!r})"]
    if tipo == "object":
        for campo in esquema.get("required", []):
            if campo not in dato:
                errores.append(f"{ruta}: falta '{campo}'")
        props = esquema.get("properties", {})
        for campo, valor in dato.items():
            if campo in props:
                errores += validar_esquema(valor, props[campo], f"{ruta}.{campo}")
            elif esquema.get("additionalProperties") is False:
                errores.append(f"{ruta}: campo no permitido '{campo}'")
    if tipo == "array":
        if "items" in esquema:
            for i, el in enumerate(dato):
                errores += validar_esquema(el, esquema["items"], f"{ruta}[{i}]")
        if "minItems" in esquema and len(dato) < esquema["minItems"]:
            errores.append(f"{ruta}: muy pocos elementos")
        if "maxItems" in esquema and len(dato) > esquema["maxItems"]:
            errores.append(f"{ruta}: demasiados elementos")
    if tipo == "number":
        if "minimum" in esquema and dato < esquema["minimum"]:
            errores.append(f"{ruta}: {dato} menor que {esquema['minimum']}")
        if "maximum" in esquema and dato > esquema["maximum"]:
            errores.append(f"{ruta}: {dato} mayor que {esquema['maximum']}")
    return errores


ESQUEMA_REPARTO = {
    "type": "object",
    "required": ["id", "tipo", "cuenta", "porcentaje", "propina", "total", "pagos", "comensales"],
    "additionalProperties": False,
    "properties": {
        "id": {"type": "integer"},
        "tipo": {"type": "string"},
        "cuenta": {"type": "number", "minimum": 0.01},
        "porcentaje": {"type": "number", "minimum": 0, "maximum": 50},
        "propina": {"type": "number", "minimum": 0},
        "total": {"type": "number", "minimum": 0.01},
        "pagos": {"type": "array", "items": {"type": "number", "minimum": 0.01}, "minItems": 1, "maxItems": 50},
        "comensales": {"type": "integer"},
        "consumos": {"type": "array", "items": {"type": "number", "minimum": 0.01}},
    },
}
ESQUEMA_LISTA = {"type": "array", "items": ESQUEMA_REPARTO}
ESQUEMA_ERROR = {"type": "object", "required": ["error"], "properties": {"error": {"type": "string"}}}


class Base(unittest.TestCase):
    def setUp(self):
        reiniciar_datos()

    def afirmar_cumple(self, dato, esquema):
        errores = validar_esquema(dato, esquema)
        self.assertEqual(errores, [], "Contrato roto:\n" + "\n".join(errores))


class TestRepartoIguales(Base):
    def test_crear_iguales_capas_completas(self):
        r = llamar("POST", "/api/repartos/iguales",
                   {"cuenta": 100, "porcentaje": 10, "comensales": 2})
        self.assertEqual(r.estado, 201)  # capa 1
        self.assertTrue(r.cabeceras["Content-Type"].startswith("application/json"))  # capa 2
        self.assertIn("Location", r.cabeceras)
        self.assertEqual(r.cabeceras["Location"], f"/api/repartos/{r.datos['id']}")
        self.assertEqual(r.datos["cuenta"], 100)  # capas 3-4: estructura y valores
        self.assertEqual(r.datos["propina"], 10)
        self.assertEqual(r.datos["total"], 110)
        self.assertEqual(r.datos["pagos"], [55.0, 55.0])
        consultado = llamar("GET", r.cabeceras["Location"])  # capa 5: efecto
        self.assertEqual(consultado.estado, 200)
        self.assertEqual(consultado.datos, r.datos)

    def test_datos_validos_representantes(self):
        casos = [
            ("limite inferior porcentaje", {"cuenta": 50, "porcentaje": 0, "comensales": 1}),
            ("representante 10%", {"cuenta": 100, "porcentaje": 10, "comensales": 3}),
            ("representante 15%", {"cuenta": 80, "porcentaje": 15, "comensales": 4}),
            ("representante 20%", {"cuenta": 200, "porcentaje": 20, "comensales": 2}),
            ("limite superior porcentaje", {"cuenta": 60, "porcentaje": 50, "comensales": 2}),
            ("limite comensales 50", {"cuenta": 100, "porcentaje": 10, "comensales": 50}),
            ("personalizado decimal", {"cuenta": 99.99, "porcentaje": 12.5, "comensales": 3}),
        ]
        for desc, cuerpo in casos:
            with self.subTest(caso=desc):
                r = llamar("POST", "/api/repartos/iguales", cuerpo)
                self.assertEqual(r.estado, 201)
                self.assertAlmostEqual(sum(r.datos["pagos"]), r.datos["total"], places=2)


class TestRepartoConsumo(Base):
    def test_crear_consumo_basico(self):
        r = llamar("POST", "/api/repartos/consumo",
                   {"consumos": [20, 30], "porcentaje": 10})
        self.assertEqual(r.estado, 201)
        self.assertEqual(r.datos["cuenta"], 50)
        self.assertEqual(r.datos["propina"], 5)
        self.assertEqual(r.datos["total"], 55)
        self.assertEqual(r.datos["pagos"], [22.0, 33.0])

    def test_suma_pagos_igual_total_con_redondeo(self):
        r = llamar("POST", "/api/repartos/consumo",
                   {"consumos": [10, 10, 10], "porcentaje": 10})
        self.assertEqual(r.estado, 201)
        self.assertEqual(r.datos["pagos"], [11.0, 11.0, 11.0])


class TestRedondeoAjustePrimero(Base):
    def test_iguales_ajusta_al_primero(self):
        r = llamar("POST", "/api/repartos/iguales",
                   {"cuenta": 100, "porcentaje": 10, "comensales": 3})
        self.assertEqual(r.estado, 201)
        self.assertEqual(r.datos["total"], 110)
        self.assertAlmostEqual(sum(r.datos["pagos"]), 110, places=2)
        self.assertEqual(len(r.datos["pagos"]), 3)
        # 110/3 = 36.67 redondeado suma 110.01 -> el primero absorbe -0.01
        self.assertEqual(r.datos["pagos"], [36.66, 36.67, 36.67])


class TestValidacion(Base):
    def test_iguales_rechaza_invalidos(self):
        casos = [
            ("cuenta cero", {"cuenta": 0, "porcentaje": 10, "comensales": 2}),
            ("cuenta negativa", {"cuenta": -5, "porcentaje": 10, "comensales": 2}),
            ("cuenta texto", {"cuenta": "100", "porcentaje": 10, "comensales": 2}),
            ("cuenta booleana", {"cuenta": True, "porcentaje": 10, "comensales": 2}),
            ("cuenta ausente", {"porcentaje": 10, "comensales": 2}),
            ("comensales 0", {"cuenta": 100, "porcentaje": 10, "comensales": 0}),
            ("comensales 51", {"cuenta": 100, "porcentaje": 10, "comensales": 51}),
            ("comensales decimal", {"cuenta": 100, "porcentaje": 10, "comensales": 2.5}),
            ("comensales texto", {"cuenta": 100, "porcentaje": 10, "comensales": "2"}),
            ("porcentaje -1", {"cuenta": 100, "porcentaje": -1, "comensales": 2}),
            ("porcentaje 50.01", {"cuenta": 100, "porcentaje": 50.01, "comensales": 2}),
            ("porcentaje texto", {"cuenta": 100, "porcentaje": "10", "comensales": 2}),
            ("porcentaje booleano", {"cuenta": 100, "porcentaje": True, "comensales": 2}),
            ("cuerpo lista", ["a", "b"]),
        ]
        for desc, cuerpo in casos:
            with self.subTest(caso=desc):
                r = llamar("POST", "/api/repartos/iguales", cuerpo)
                self.assertEqual(r.estado, 400)
                self.assertIn("error", r.datos)
        self.assertEqual(len(llamar("GET", "/api/repartos").datos), 0)

    def test_consumo_rechaza_invalidos(self):
        casos = [
            ("lista vacia", {"consumos": [], "porcentaje": 10}),
            ("51 elementos", {"consumos": [1] * 51, "porcentaje": 10}),
            ("consumo cero", {"consumos": [10, 0], "porcentaje": 10}),
            ("consumo negativo", {"consumos": [10, -3], "porcentaje": 10}),
            ("consumo texto", {"consumos": [10, "x"], "porcentaje": 10}),
            ("no es lista", {"consumos": 100, "porcentaje": 10}),
            ("porcentaje 60", {"consumos": [10, 20], "porcentaje": 60}),
        ]
        for desc, cuerpo in casos:
            with self.subTest(caso=desc):
                r = llamar("POST", "/api/repartos/consumo", cuerpo)
                self.assertEqual(r.estado, 400)

    def test_valores_limite(self):
        # comensales: 1, 50 validos; 0, 51 invalidos
        for n, ok in [(1, True), (2, True), (49, True), (50, True), (0, False), (51, False)]:
            with self.subTest(comensales=n):
                r = llamar("POST", "/api/repartos/iguales",
                           {"cuenta": 100, "porcentaje": 10, "comensales": n})
                self.assertEqual(r.estado, 201 if ok else 400)
        # porcentaje: 0, 50 validos; -0.01, 50.01 invalidos
        reiniciar_datos()
        for p, ok in [(0, True), (50, True), (12.5, True), (-0.01, False), (50.01, False)]:
            with self.subTest(porcentaje=p):
                r = llamar("POST", "/api/repartos/iguales",
                           {"cuenta": 100, "porcentaje": p, "comensales": 2})
                self.assertEqual(r.estado, 201 if ok else 400)

    def test_json_malformado(self):
        r = llamar("POST", "/api/repartos/iguales", cuerpo_crudo=b"{cuenta:")
        self.assertEqual(r.estado, 400)
        self.assertIn("error", r.datos)
        self.assertEqual(len(llamar("GET", "/api/repartos").datos), 0)


class TestContrato(Base):
    def test_todo_cumple_esquema(self):
        a = llamar("POST", "/api/repartos/iguales", {"cuenta": 100, "porcentaje": 10, "comensales": 2})
        b = llamar("POST", "/api/repartos/consumo", {"consumos": [20, 30], "porcentaje": 15})
        self.afirmar_cumple(a.datos, ESQUEMA_REPARTO)
        self.afirmar_cumple(b.datos, ESQUEMA_REPARTO)
        self.afirmar_cumple(llamar("GET", "/api/repartos").datos, ESQUEMA_LISTA)
        self.afirmar_cumple(llamar("GET", "/api/repartos/999").datos, ESQUEMA_ERROR)
        self.afirmar_cumple(
            llamar("POST", "/api/repartos/iguales", {"cuenta": 0, "porcentaje": 10, "comensales": 2}).datos,
            ESQUEMA_ERROR)


class TestGenerales(Base):
    def test_ruta_desconocida_404(self):
        r = llamar("GET", "/api/no-existe")
        self.assertEqual(r.estado, 404)

    def test_metodo_no_permitido_informa_allow(self):
        casos = [
            ("DELETE", "/api/repartos/iguales", "POST"),
            ("GET", "/api/repartos/iguales", "POST"),
            ("POST", "/api/repartos", "GET"),
            ("PUT", "/api/repartos/1", "GET, DELETE"),
            ("PATCH", "/api/repartos/1", "GET, DELETE"),
        ]
        for metodo, ruta, permitidos in casos:
            with self.subTest(peticion=f"{metodo} {ruta}"):
                r = llamar(metodo, ruta, {"cuenta": 1, "porcentaje": 1, "comensales": 1})
                self.assertEqual(r.estado, 405)
                self.assertEqual(r.cabeceras.get("Allow"), permitidos)

    def test_reparto_inexistente_404(self):
        self.assertEqual(llamar("GET", "/api/repartos/999").estado, 404)
        self.assertEqual(llamar("DELETE", "/api/repartos/999").estado, 404)

    def test_cliente_no_impone_id(self):
        r = llamar("POST", "/api/repartos/iguales",
                   {"id": 999, "cuenta": 100, "porcentaje": 10, "comensales": 2})
        self.assertEqual(r.estado, 201)
        self.assertNotEqual(r.datos["id"], 999)
        self.assertEqual(llamar("GET", "/api/repartos/999").estado, 404)

    def test_ciclo_crear_consultar_eliminar(self):
        creado = llamar("POST", "/api/repartos/iguales", {"cuenta": 50, "porcentaje": 20, "comensales": 2})
        ruta = creado.cabeceras["Location"]
        self.assertEqual(llamar("GET", ruta).datos, creado.datos)
        eliminado = llamar("DELETE", ruta)
        self.assertEqual(eliminado.estado, 204)
        self.assertIsNone(eliminado.datos)  # 204 no lleva cuerpo
        self.assertEqual(llamar("DELETE", ruta).estado, 404)
        self.assertEqual(llamar("GET", ruta).estado, 404)

    def test_stats_cuenta_repartos(self):
        self.assertEqual(llamar("GET", "/api/stats").datos, {"cuentas_repartidas": 0})
        llamar("POST", "/api/repartos/iguales", {"cuenta": 10, "porcentaje": 10, "comensales": 1})
        llamar("POST", "/api/repartos/consumo", {"consumos": [5, 5], "porcentaje": 0})
        self.assertEqual(llamar("GET", "/api/stats").datos, {"cuentas_repartidas": 2})


class TestPropiedadesYTiempo(Base):
    def test_get_repetido_no_cambia_estado(self):
        llamar("POST", "/api/repartos/iguales", {"cuenta": 100, "porcentaje": 10, "comensales": 2})
        a = llamar("GET", "/api/repartos").datos
        b = llamar("GET", "/api/repartos").datos
        self.assertEqual(a, b)

    def test_delete_repetido_mismo_estado(self):
        creado = llamar("POST", "/api/repartos/iguales", {"cuenta": 100, "porcentaje": 10, "comensales": 2})
        ruta = creado.cabeceras["Location"]
        antes = llamar("GET", "/api/repartos").datos
        p1 = llamar("DELETE", ruta)
        medio = llamar("GET", "/api/repartos").datos
        p2 = llamar("DELETE", ruta)
        despues = llamar("GET", "/api/repartos").datos
        self.assertEqual((p1.estado, p2.estado), (204, 404))
        self.assertEqual(medio, despues)
        self.assertEqual(len(antes), 1)

    def test_post_repetido_crea_dos(self):
        cuerpo = {"cuenta": 100, "porcentaje": 10, "comensales": 2}
        a = llamar("POST", "/api/repartos/iguales", cuerpo)
        b = llamar("POST", "/api/repartos/iguales", cuerpo)
        self.assertNotEqual(a.datos["id"], b.datos["id"])
        self.assertEqual(len(llamar("GET", "/api/repartos").datos), 2)

    def test_listar_dentro_umbral(self):
        self.assertLess(llamar("GET", "/api/repartos").segundos, 1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
