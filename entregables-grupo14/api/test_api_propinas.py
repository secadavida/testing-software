"""Suite de pruebas de la API de Propinas y división de cuenta (Grupo 14).

Sigue la guía de la Sesión 10 (unittest + urllib, solo biblioteca estándar):
  - accesorio fresco: cada prueba arranca con reiniciar_datos();
  - verificación por capas: estado, cabeceras, estructura, valores y efectos;
  - técnicas de la Sesión 5: partición de equivalencia, valores límite y transición de estados;
  - prueba de contrato (esquemas), seguridad/robustez, propiedades de los métodos y tiempo.

Cada prueba lleva un identificador en su docstring ([IGU-03], [RED-02]...) que enlaza con la matriz
de trazabilidad del Plan de Pruebas (requisito RF-xx -> caso de prueba).

Ejecución:  python -m unittest test_api_propinas -v      (desde esta carpeta)
"""
import json
import random
import sys
import time
import unittest
import urllib.error
import urllib.request
from collections import namedtuple
from decimal import Decimal
from fractions import Fraction
from math import floor

import servidor_propinas as api

# ----------------------------------------------------------------------------
# Infraestructura de pruebas
# ----------------------------------------------------------------------------
Respuesta = namedtuple("Respuesta", ["estado", "cabeceras", "datos", "segundos"])
_abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}))
BASE_URL = None
_servidor = None


def setUpModule():
    global BASE_URL, _servidor
    _servidor, BASE_URL = api.iniciar_servidor(0)


def tearDownModule():
    _servidor.shutdown()
    _servidor.server_close()


def llamar(metodo, ruta, cuerpo=None, cabeceras=None, cuerpo_crudo=None):
    """Envía una petición y devuelve una Respuesta (los 4xx y 5xx también se devuelven)."""
    encabezados = dict(cabeceras or {})
    datos_envio = None
    if cuerpo is not None:
        datos_envio = json.dumps(cuerpo).encode("utf-8")
        encabezados.setdefault("Content-Type", "application/json")
    if cuerpo_crudo is not None:
        datos_envio = cuerpo_crudo
        encabezados.setdefault("Content-Type", "application/json")
    peticion = urllib.request.Request(BASE_URL + ruta, data=datos_envio, headers=encabezados, method=metodo)
    inicio = time.perf_counter()
    try:
        with _abridor.open(peticion, timeout=5) as r:
            estado, cab, crudo = r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        estado, cab, crudo = e.code, e.headers, e.read()
    segundos = time.perf_counter() - inicio
    texto = crudo.decode("utf-8")
    return Respuesta(estado, cab, json.loads(texto) if texto else None, segundos)


def iguales(cuenta, porcentaje, comensales):
    return llamar("POST", "/api/repartos/iguales",
                  {"cuenta": cuenta, "porcentaje": porcentaje, "comensales": comensales})


def consumo(consumos, porcentaje):
    return llamar("POST", "/api/repartos/consumo", {"consumos": consumos, "porcentaje": porcentaje})


def solo_pagos(respuesta):
    return list(respuesta.datos["pagos"])


def en_centavos(valor):
    """Convierte un número JSON (float de dos decimales) a centavos enteros, sin errores de flotante."""
    return int(Decimal(str(valor)) * 100)


def ejecutar(*clases):
    """Ejecuta las clases de prueba indicadas (como en la guía de la Sesión 10)."""
    cargador = unittest.TestLoader()
    suite = unittest.TestSuite(cargador.loadTestsFromTestCase(c) for c in clases)
    return unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)


class PruebaBase(unittest.TestCase):
    def setUp(self):          # Fase 1, preparar: estado conocido
        api.reiniciar_datos()

    def afirmar_error(self, respuesta, campo):
        """400 con {"error": mensaje} y el mensaje nombra el campo problemático."""
        self.assertEqual(respuesta.estado, 400)
        self.assertIn(campo, respuesta.datos["error"])


# ----------------------------------------------------------------------------
# 1. Opciones de propina y límites  (RF-08, RF-06, RF-09)
# ----------------------------------------------------------------------------
class PruebasOpciones(PruebaBase):
    """El contrato no tiene un endpoint de opciones: RF-08 se prueba con los valores que se aceptan."""

    def test_cada_porcentaje_sugerido_calcula_su_propina(self):
        """[OPC-01] RF-08/10: 0, 10, 15 y 20 % sobre 200 en partes iguales."""
        for pct, propina in [(0, 0.0), (10, 20.0), (15, 30.0), (20, 40.0)]:
            with self.subTest(porcentaje=pct):
                r = iguales(200, pct, 2)
                self.assertEqual((r.estado, r.datos["propina"], r.datos["porcentaje"]), (201, propina, float(pct)))

    def test_cada_porcentaje_sugerido_es_aceptado_en_consumo(self):
        """[OPC-02] RF-08: 0, 10, 15 y 20 % también se aceptan en el reparto según consumo."""
        for pct in (0, 10, 15, 20):
            with self.subTest(porcentaje=pct):
                self.assertEqual(consumo([50, 50], pct).estado, 201)

    def test_entero_y_decimal_equivalentes_dan_el_mismo_reparto(self):
        """[OPC-03] RF-08/09: 10, 10.0 y 10.00 son el mismo porcentaje."""
        cuerpos = [b'{"cuenta": 90, "porcentaje": %s, "comensales": 3}' % t for t in (b"10", b"10.0", b"10.00")]
        resultados = [llamar("POST", "/api/repartos/iguales", cuerpo_crudo=c).datos for c in cuerpos]
        for r in resultados:
            r.pop("id")
        self.assertEqual(resultados[0], resultados[1])
        self.assertEqual(resultados[1], resultados[2])


# ----------------------------------------------------------------------------
# 2. Reparto en partes iguales  (RF-03, RF-05, RF-10, RF-11, RF-14, RF-15, RF-16)
# ----------------------------------------------------------------------------
class PruebasRepartoIguales(PruebaBase):

    def test_reparto_exacto_sin_diferencia_de_redondeo(self):
        """[IGU-01] RF-10/11/16: 90 + 20 % entre 3 -> propina 18, total 108, 36 cada uno."""
        r = iguales(90, 20, 3)
        self.assertEqual(r.estado, 201)
        d = r.datos
        self.assertEqual((d["cuenta"], d["propina"], d["total"]), (90.0, 18.0, 108.0))
        self.assertEqual(solo_pagos(r), [36.0, 36.0, 36.0])
        self.assertEqual(d["tipo"], "iguales")
        self.assertEqual(d["comensales"], 3)

    def test_reparto_con_cada_porcentaje_sugerido(self):
        """[IGU-02] RF-08/10: propina de 0, 10, 15 y 20 % sobre 200 entre 2."""
        casos = [(0, 0.0, 200.0, 100.0), (10, 20.0, 220.0, 110.0),
                 (15, 30.0, 230.0, 115.0), (20, 40.0, 240.0, 120.0)]
        for pct, propina, total, pago in casos:
            with self.subTest(porcentaje=pct):
                d = iguales(200, pct, 2).datos
                self.assertEqual((d["propina"], d["total"]), (propina, total))
                self.assertEqual(d["pagos"], [pago, pago])

    def test_porcentaje_personalizado_con_decimales(self):
        """[IGU-03] RF-09/10: 12.5 % sobre 80 entre 2 -> propina 10, total 90, 45 cada uno."""
        d = iguales(80, 12.5, 2).datos
        self.assertEqual((d["propina"], d["total"]), (10.0, 90.0))
        self.assertEqual(d["pagos"], [45.0, 45.0])

    def test_un_solo_comensal_paga_todo(self):
        """[IGU-04] RF-06/11: 1 comensal (límite inferior) paga cuenta + propina."""
        r = iguales(100, 0, 1)
        self.assertEqual(solo_pagos(r), [100.0])

    def test_diferencia_de_redondeo_negativa_va_al_primer_comensal(self):
        """[IGU-05] RF-15: 100 + 10 % entre 3 -> 36.67*3 = 110.01; el primero paga 36.66."""
        r = iguales(100, 10, 3)
        self.assertEqual(solo_pagos(r), [36.66, 36.67, 36.67])
        self.assertEqual(sum(en_centavos(p) for p in solo_pagos(r)), en_centavos(r.datos["total"]))

    def test_diferencia_de_redondeo_positiva_va_al_primer_comensal(self):
        """[IGU-06] RF-15: 10 + 15 % entre 3 -> total 11.50, base 3.83*3 = 11.49; el primero paga 3.84."""
        r = iguales(10, 15, 3)
        self.assertEqual(r.datos["propina"], 1.5)
        self.assertEqual(solo_pagos(r), [3.84, 3.83, 3.83])

    def test_diferencia_de_redondeo_de_varios_centavos(self):
        """[IGU-07] RF-15: 200 + 20 % entre 7 -> 34.29*7 = 240.03; el primero paga 34.26."""
        r = iguales(200, 20, 7)
        self.assertEqual(solo_pagos(r), [34.26] + [34.29] * 6)

    def test_redondeo_de_la_propina_es_mitad_hacia_arriba(self):
        """[IGU-08] RF-14: 0.05 * 10 % = 0.005 -> 0.01 (con redondeo bancario daría 0.00)."""
        d = iguales(0.05, 10, 1).datos
        self.assertEqual((d["propina"], d["total"]), (0.01, 0.06))

    def test_cuenta_con_tres_decimales_se_redondea(self):
        """[IGU-09] RF-14: una cuenta de 10.005 se trata como 10.01."""
        r = llamar("POST", "/api/repartos/iguales",
                   cuerpo_crudo=b'{"cuenta": 10.005, "porcentaje": 0, "comensales": 1}')
        self.assertEqual(r.estado, 201)
        self.assertEqual(r.datos["cuenta"], 10.01)

    def test_cuenta_minima_con_mas_comensales_que_centavos(self):
        """[IGU-10] RF-15: 0.01 entre 3 -> la base es 0.00 y el ajuste (+0.01) cae en el primero."""
        r = iguales(0.01, 0, 3)
        self.assertEqual(solo_pagos(r), [0.01, 0.0, 0.0])

    def test_cincuenta_comensales_limite_superior(self):
        """[IGU-11] RF-06: 50 comensales es válido; la suma de pagos iguala el total."""
        r = iguales(99.99, 15, 50)
        self.assertEqual(r.estado, 201)
        self.assertEqual(len(solo_pagos(r)), 50)
        self.assertEqual(sum(en_centavos(p) for p in solo_pagos(r)), en_centavos(r.datos["total"]))

    def test_cuenta_en_notacion_cientifica_es_un_numero_valido(self):
        """[IGU-12] RF-03: 1E2 es JSON válido y vale 100."""
        r = llamar("POST", "/api/repartos/iguales",
                   cuerpo_crudo=b'{"cuenta": 1E2, "porcentaje": 0, "comensales": 1}')
        self.assertEqual((r.estado, r.datos["cuenta"]), (201, 100.0))

    # ---- Partición de equivalencia y valores límite: cuenta (RF-04) ----
    def test_cuenta_invalida_responde_400(self):
        """[IGU-20] RF-04: cuenta cero, negativa, que redondea a cero, de otro tipo o ausente -> 400."""
        casos = [("cero", 0), ("justo debajo del mínimo (-0.01)", -0.01), ("negativa", -100),
                 ("positiva que redondea a 0.00", 0.004), ("texto numérico", "100"),
                 ("texto no numérico", "abc"), ("booleano", True), ("nulo", None),
                 ("lista", [100]), ("objeto", {"v": 1}),
                 ("por encima del tope (1e9 + 0.01)", 1000000000.01)]
        for descripcion, valor in casos:
            with self.subTest(caso=descripcion):
                r = iguales(valor, 10, 2)
                self.afirmar_error(r, "cuenta")
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 0)

    def test_mensaje_de_error_de_cuenta_cero_o_negativa(self):
        """[IGU-23] RF-04: el mensaje le dice al usuario que la cuenta debe ser mayor que cero."""
        for valor in (0, -5):
            with self.subTest(cuenta=valor):
                self.assertIn("mayor que cero", iguales(valor, 10, 2).datos["error"])

    def test_cuenta_ausente_responde_400(self):
        """[IGU-21] RF-03/04: sin el campo 'cuenta' -> 400."""
        r = llamar("POST", "/api/repartos/iguales", {"porcentaje": 10, "comensales": 2})
        self.afirmar_error(r, "cuenta")

    def test_cuenta_valida_en_los_limites(self):
        """[IGU-22] RF-04: 0.01 (mínimo), 0.005 (redondea a 0.01), 1, y 1e9 (tope) -> 201."""
        for valor in (0.01, 0.005, 1, 1000000000):
            with self.subTest(cuenta=valor):
                self.assertEqual(iguales(valor, 0, 1).estado, 201)

    # ---- Comensales (RF-05, RF-06) ----
    def test_comensales_invalidos_responden_400(self):
        """[IGU-30] RF-06: 0, 51, negativo, decimal, texto, booleano, nulo -> 400."""
        casos = [("cero", 0), ("negativo", -1), ("justo encima del máximo", 51),
                 ("muy alto", 1000), ("decimal", 2.5), ("entero escrito como decimal", 3.0),
                 ("texto", "3"), ("booleano", True), ("nulo", None)]
        for descripcion, valor in casos:
            with self.subTest(caso=descripcion):
                r = iguales(100, 10, valor)
                self.afirmar_error(r, "comensales")

    def test_comensales_ausente_responde_400(self):
        """[IGU-31] RF-05: sin el campo 'comensales' -> 400."""
        r = llamar("POST", "/api/repartos/iguales", {"cuenta": 100, "porcentaje": 10})
        self.afirmar_error(r, "comensales")

    def test_comensales_validos_en_los_limites(self):
        """[IGU-32] RF-06: 1, 2, 49 y 50 comensales -> 201 (valores límite y vecinos)."""
        for n in (1, 2, 49, 50):
            with self.subTest(comensales=n):
                r = iguales(100, 10, n)
                self.assertEqual(r.estado, 201)
                self.assertEqual(len(r.datos["pagos"]), n)

    # ---- Porcentaje (RF-08, RF-09) ----
    def test_porcentaje_invalido_responde_400(self):
        """[IGU-40] RF-09: fuera de 0-50, de otro tipo o ausente -> 400."""
        casos = [("justo debajo de 0", -0.01), ("negativo", -1), ("justo encima de 50", 50.01),
                 ("muy alto", 100), ("texto", "10"), ("booleano", False), ("nulo", None)]
        for descripcion, valor in casos:
            with self.subTest(caso=descripcion):
                r = iguales(100, valor, 2)
                self.afirmar_error(r, "porcentaje")

    def test_porcentaje_ausente_responde_400(self):
        """[IGU-41] RF-08: sin el campo 'porcentaje' -> 400."""
        r = llamar("POST", "/api/repartos/iguales", {"cuenta": 100, "comensales": 2})
        self.afirmar_error(r, "porcentaje")

    def test_porcentaje_valido_en_los_limites(self):
        """[IGU-42] RF-09: 0, 0.01, 12.5, 49.99 y 50 -> 201."""
        for p in (0, 0.01, 12.5, 49.99, 50):
            with self.subTest(porcentaje=p):
                self.assertEqual(iguales(100, p, 2).estado, 201)

    def test_porcentaje_cincuenta_calcula_la_mitad_de_la_cuenta(self):
        """[IGU-43] RF-10: en el límite superior, 50 % de 100 = 50."""
        d = iguales(100, 50, 1).datos
        self.assertEqual((d["propina"], d["total"]), (50.0, 150.0))

    def test_un_dato_invalido_no_crea_reparto_ni_cuenta(self):
        """[IGU-50] RF-04/RF-18: un intento rechazado no deja efectos."""
        iguales(100, 10, 0)
        self.assertEqual(llamar("GET", "/api/repartos").datos, [])
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 0)


# ----------------------------------------------------------------------------
# 3. Reparto según consumo  (RF-05, RF-07, RF-10, RF-12, RF-13, RF-14, RF-15, RF-16)
# ----------------------------------------------------------------------------
class PruebasRepartoConsumo(PruebaBase):

    def test_reparto_exacto(self):
        """[CON-01] RF-12/13: [30, 70] + 20 % -> cuenta 100, propina 20, total 120, pagan 36 y 84."""
        r = consumo([30, 70], 20)
        self.assertEqual(r.estado, 201)
        d = r.datos
        self.assertEqual((d["cuenta"], d["propina"], d["total"]), (100.0, 20.0, 120.0))
        self.assertEqual(solo_pagos(r), [36.0, 84.0])
        self.assertEqual(d["tipo"], "consumo")

    def test_cuenta_es_la_suma_de_los_consumos(self):
        """[CON-02] RF-12: la cuenta es la suma exacta de los consumos."""
        self.assertEqual(consumo([10, 20.5, 15.25], 0).datos["cuenta"], 45.75)

    def test_cada_comensal_paga_su_consumo_mas_su_propina(self):
        """[CON-03] RF-13: con 0 % cada uno paga exactamente su consumo; con 10 %, consumo * 1.10."""
        self.assertEqual(solo_pagos(consumo([12, 30, 8.5], 0)), [12.0, 30.0, 8.5])
        self.assertEqual(solo_pagos(consumo([100, 50], 10)), [110.0, 55.0])

    def test_diferencia_de_redondeo_en_consumo_va_al_primero(self):
        """[CON-04] RF-15: [10, 20.5, 15.25] + 15 % -> total 52.61, pagos suman 52.62; el primero paga 11.49."""
        r = consumo([10, 20.5, 15.25], 15)
        d = r.datos
        self.assertEqual((d["cuenta"], d["propina"], d["total"]), (45.75, 6.86, 52.61))
        self.assertEqual(solo_pagos(r), [11.49, 23.58, 17.54])

    def test_un_comensal_con_su_consumo(self):
        """[CON-05] RF-05/07: un solo comensal (límite inferior) paga todo con propina."""
        r = consumo([50], 10)
        self.assertEqual((r.datos["total"], solo_pagos(r)), (55.0, [55.0]))

    def test_cincuenta_comensales_limite_superior(self):
        """[CON-06] RF-05: 50 consumos son válidos y la suma de pagos iguala el total."""
        r = consumo([round(1.01 + i * 0.37, 2) for i in range(50)], 15)
        self.assertEqual(r.estado, 201)
        self.assertEqual(len(solo_pagos(r)), 50)
        self.assertEqual(sum(en_centavos(p) for p in solo_pagos(r)), en_centavos(r.datos["total"]))

    def test_los_comensales_se_identifican_por_su_posicion(self):
        """[CON-07] RF-07/16: el consumo i-ésimo corresponde al comensal i (pagos y consumos en el mismo orden)."""
        r = consumo([5, 6, 7], 0)
        self.assertEqual(solo_pagos(r), [5.0, 6.0, 7.0])
        self.assertEqual(r.datos["consumos"], [5.0, 6.0, 7.0])
        self.assertEqual(r.datos["comensales"], 3)

    def test_el_consumo_se_redondea_a_dos_decimales(self):
        """[CON-08] RF-14: 10.005 -> 10.01 y 0.004 se rechaza (redondea a cero)."""
        r = llamar("POST", "/api/repartos/consumo",
                   cuerpo_crudo=b'{"consumos": [10.005], "porcentaje": 0}')
        self.assertEqual((r.estado, r.datos["cuenta"]), (201, 10.01))
        self.assertEqual(consumo([0.004], 0).estado, 400)

    # ---- Particiones de 'consumos' (RF-04, RF-05) ----
    def test_consumos_invalidos_responden_400(self):
        """[CON-20] RF-04/05: lista vacía, >50 elementos, tipo erróneo o elemento inválido -> 400."""
        casos = [("lista vacía", []), ("51 consumos", [1] * 51), ("texto en vez de lista", "10,20"),
                 ("nulo", None), ("número suelto", 10), ("objeto", {"1": 10}),
                 ("un consumo en cero", [10, 0]), ("un consumo negativo", [10, -5]),
                 ("justo debajo del mínimo", [10, -0.01]), ("consumo como texto", [10, "20"]),
                 ("consumo booleano", [True]), ("consumo nulo", [10, None]),
                 ("consumo anidado", [[10]]), ("consumo sobre el tope", [1000000000.01])]
        for descripcion, valor in casos:
            with self.subTest(caso=descripcion):
                r = consumo(valor, 10)
                self.assertEqual(r.estado, 400)
                self.afirmar_error(r, "consumos")

    def test_consumos_ausente_responde_400(self):
        """[CON-21] RF-05: sin el campo 'consumos' -> 400."""
        r = llamar("POST", "/api/repartos/consumo", {"porcentaje": 10})
        self.afirmar_error(r, "consumos")

    def test_error_indica_cual_consumo_es_invalido(self):
        """[CON-22] RF-04/07: el mensaje identifica la posición del consumo inválido."""
        r = consumo([10, 20, -1, 5], 10)
        self.afirmar_error(r, "consumos[2]")

    def test_porcentaje_invalido_en_consumo_responde_400(self):
        """[CON-30] RF-09: mismas reglas de porcentaje que en el reparto igual."""
        for p in (-1, 50.01, "10", None, True):
            with self.subTest(porcentaje=p):
                r = consumo([10, 20], p)
                self.afirmar_error(r, "porcentaje")
        for p in (0, 10, 15, 20, 33.3, 50):
            with self.subTest(porcentaje=p):
                self.assertEqual(consumo([10, 20], p).estado, 201)

    def test_equivalencia_entre_modos_cuando_todos_consumen_igual(self):
        """[CON-40] RF-11/13: si todos consumen lo mismo, ambos modos dan el mismo resultado (relación metamórfica)."""
        por_consumo = consumo([12.34] * 4, 15)
        en_partes = iguales(49.36, 15, 4)
        self.assertEqual(por_consumo.datos["total"], en_partes.datos["total"])
        self.assertEqual(solo_pagos(por_consumo), solo_pagos(en_partes))


    def test_ejemplos_del_contrato_de_la_fase_0(self):
        """[CON-41] RF-13/15: los dos ejemplos numéricos del Contrato (§4) dan exactamente lo documentado."""
        igual = iguales(100, 10, 3)
        self.assertEqual((igual.datos["propina"], igual.datos["total"]), (10.0, 110.0))
        self.assertEqual(solo_pagos(igual), [36.66, 36.67, 36.67])
        cons = consumo([33.33, 33.33, 33.34], 10)
        self.assertEqual((cons.datos["cuenta"], cons.datos["propina"], cons.datos["total"]), (100.0, 10.0, 110.0))
        self.assertEqual(solo_pagos(cons), [36.67, 36.66, 36.67])      # sin ajustar: 36.66, 36.66, 36.67 (suma 109.99)


# ----------------------------------------------------------------------------
# 4. Redondeo e invariantes  (RF-10, RF-14, RF-15) con oráculo independiente
# ----------------------------------------------------------------------------
def mitad_arriba(fraccion):
    """Redondea una Fraction a entero, mitad hacia arriba (oráculo independiente de la API)."""
    return floor(fraccion + Fraction(1, 2))


class PruebasInvariantes(PruebaBase):
    """Cálculo independiente con enteros y fracciones: no comparte código con la API."""

    def oraculo_iguales(self, cuenta_c, pct, n):
        propina_c = mitad_arriba(Fraction(cuenta_c) * pct / 100)
        total_c = cuenta_c + propina_c
        base_c = mitad_arriba(Fraction(total_c, n))
        pagos = [base_c] * n
        pagos[0] += total_c - base_c * n
        return propina_c, total_c, pagos

    def oraculo_consumo(self, consumos_c, pct):
        cuenta_c = sum(consumos_c)
        propina_c = mitad_arriba(Fraction(cuenta_c) * pct / 100)
        total_c = cuenta_c + propina_c
        pagos = [mitad_arriba(c + Fraction(c) * pct / 100) for c in consumos_c]
        pagos[0] += total_c - sum(pagos)
        return cuenta_c, propina_c, total_c, pagos

    def test_iguales_aleatorio_coincide_con_el_oraculo(self):
        """[RED-01] RF-10/11/14/15: 150 repartos aleatorios (semilla fija) coinciden con el cálculo independiente."""
        azar = random.Random(14)
        for _ in range(150):
            cuenta_c = azar.randint(1, 5_000_000)               # hasta 50 000.00
            pct = azar.choice([0, 10, 15, 20, Fraction(125, 10), Fraction(333, 10), 50])
            n = azar.randint(1, 50)
            with self.subTest(cuenta=cuenta_c / 100, pct=float(pct), comensales=n):
                r = llamar("POST", "/api/repartos/iguales", cuerpo_crudo=(
                    f'{{"cuenta": {cuenta_c / 100:.2f}, "porcentaje": {float(pct)}, "comensales": {n}}}'
                ).encode())
                self.assertEqual(r.estado, 201)
                propina_c, total_c, pagos = self.oraculo_iguales(cuenta_c, pct, n)
                self.assertEqual(en_centavos(r.datos["propina"]), propina_c)
                self.assertEqual(en_centavos(r.datos["total"]), total_c)
                self.assertEqual([en_centavos(p) for p in solo_pagos(r)], pagos)
                # Invariante: lo que pagan todos es exactamente el total.
                self.assertEqual(sum(en_centavos(p) for p in solo_pagos(r)), total_c)

    def test_consumo_aleatorio_coincide_con_el_oraculo(self):
        """[RED-02] RF-12/13/14/15: 150 repartos por consumo aleatorios coinciden con el cálculo independiente."""
        azar = random.Random(15)
        for _ in range(150):
            n = azar.randint(1, 50)
            consumos_c = [azar.randint(1, 300_000) for _ in range(n)]
            pct = azar.choice([0, 10, 15, 20, Fraction(125, 10), Fraction(75, 10), 50])
            with self.subTest(comensales=n, pct=float(pct)):
                r = llamar("POST", "/api/repartos/consumo", cuerpo_crudo=(
                    '{"consumos": [' + ", ".join(f"{c / 100:.2f}" for c in consumos_c)
                    + f'], "porcentaje": {float(pct)}}}').encode())
                self.assertEqual(r.estado, 201)
                cuenta_c, propina_c, total_c, pagos = self.oraculo_consumo(consumos_c, pct)
                self.assertEqual(en_centavos(r.datos["cuenta"]), cuenta_c)
                self.assertEqual(en_centavos(r.datos["propina"]), propina_c)
                self.assertEqual(en_centavos(r.datos["total"]), total_c)
                self.assertEqual([en_centavos(p) for p in solo_pagos(r)], pagos)
                self.assertEqual(sum(en_centavos(p) for p in solo_pagos(r)), total_c)

    def test_el_ajuste_de_redondeo_es_pequeno(self):
        """[RED-03] RF-15: el ajuste nunca supera medio centavo por comensal (el redondeo no se acumula)."""
        azar = random.Random(16)
        for _ in range(60):
            n = azar.randint(1, 50)
            r = iguales(round(azar.uniform(0.01, 9999), 2), azar.choice([0, 10, 15, 20]), n)
            pagos = solo_pagos(r)
            ajuste = en_centavos(pagos[0]) - en_centavos(pagos[-1]) if n > 1 else 0   # el primero absorbe el ajuste
            self.assertLessEqual(abs(ajuste), n / 2)

    def test_total_es_cuenta_mas_propina_y_todos_los_valores_tienen_dos_decimales(self):
        """[RED-04] RF-14/16: total = cuenta + propina y ningún valor de dinero tiene más de 2 decimales."""
        casos = [iguales(33.33, 17, 7), consumo([3.33, 4.44, 5.55], 12.5)]
        for r in casos:
            d = r.datos
            self.assertEqual(en_centavos(d["total"]), en_centavos(d["cuenta"]) + en_centavos(d["propina"]))
            for valor in [d["cuenta"], d["propina"], d["total"]] + solo_pagos(r):
                self.assertEqual(Decimal(str(valor)), Decimal(str(valor)).quantize(Decimal("0.01")))

    def test_ningun_pago_es_negativo(self):
        """[RED-05] RF-15: el ajuste al primer comensal no puede dejarlo con un pago negativo."""
        for r in (iguales(0.01, 0, 50), iguales(0.02, 0, 49), consumo([0.01, 0.01, 0.01], 10)):
            self.assertTrue(all(p >= 0 for p in solo_pagos(r)), solo_pagos(r))


# ----------------------------------------------------------------------------
# 5. Sesión: contador, consulta y transición de estados  (RF-16, RF-17, RF-18)
# ----------------------------------------------------------------------------
class PruebasSesion(PruebaBase):

    def test_sesion_nueva_tiene_cero_cuentas(self):
        """[SES-01] RF-18: estado inicial -> 0 cuentas repartidas."""
        r = llamar("GET", "/api/stats")
        self.assertEqual((r.estado, r.datos), (200, {"cuentas_repartidas": 0}))

    def test_cada_reparto_valido_suma_uno_al_contador(self):
        """[SES-02] RF-17/18: tras cada resultado se puede repartir otra cuenta y el contador sube."""
        iguales(100, 10, 2)
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 1)
        consumo([10, 20], 10)
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 2)
        iguales(50, 0, 1)
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 3)

    def test_los_intentos_invalidos_no_cambian_el_contador(self):
        """[SES-03] RF-18: transición inválida -> el estado no cambia."""
        iguales(100, 10, 2)
        iguales(-1, 10, 2)
        consumo([], 10)
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 1)

    def test_delete_elimina_el_reparto_y_baja_el_contador(self):
        """[SES-04] RF-18: DELETE /api/repartos/{id} -> 204 sin cuerpo; luego GET da 404 y el contador baja."""
        iguales(100, 10, 2)
        consumo([5, 5], 0)
        r = llamar("DELETE", "/api/repartos/1")
        self.assertEqual((r.estado, r.datos), (204, None))
        self.assertNotIn("Content-Type", r.cabeceras)
        self.assertEqual(llamar("GET", "/api/repartos/1").estado, 404)
        self.assertEqual([x["id"] for x in llamar("GET", "/api/repartos").datos], [2])
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 1)

    def test_post_indica_location_y_el_reparto_se_puede_consultar(self):
        """[SES-05] RF-16: 201 + Location; GET de esa dirección devuelve el mismo reparto."""
        creado = iguales(120, 10, 4)
        self.assertEqual(creado.estado, 201)
        ubicacion = creado.cabeceras["Location"]
        self.assertEqual(ubicacion, f"/api/repartos/{creado.datos['id']}")
        consultado = llamar("GET", ubicacion)
        self.assertEqual((consultado.estado, consultado.datos), (200, creado.datos))

    def test_lista_de_repartos_conserva_el_orden_de_creacion(self):
        """[SES-06] RF-16/18: GET /api/repartos devuelve todos los repartos en orden."""
        iguales(100, 0, 1)
        consumo([5, 5], 0)
        lista = llamar("GET", "/api/repartos").datos
        self.assertEqual([x["id"] for x in lista], [1, 2])
        self.assertEqual([x["tipo"] for x in lista], ["iguales", "consumo"])

    def test_reparto_inexistente_responde_404(self):
        """[SES-07] RF-16: GET y DELETE de un id que no existe -> 404 con mensaje, sin efectos."""
        iguales(100, 0, 1)
        for metodo in ("GET", "DELETE"):
            for ruta in ("/api/repartos/999", "/api/repartos/0"):
                with self.subTest(peticion=f"{metodo} {ruta}"):
                    r = llamar(metodo, ruta)
                    self.assertEqual(r.estado, 404)
                    self.assertEqual(r.datos, {"error": "Reparto no encontrado."})
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 1)

    def test_identificador_no_numerico_es_una_ruta_desconocida(self):
        """[SES-08] RF-16: /api/repartos/abc y /api/repartos/-1 -> 404."""
        for ruta in ("/api/repartos/abc", "/api/repartos/-1", "/api/repartos/1.5"):
            with self.subTest(ruta=ruta):
                self.assertEqual(llamar("GET", ruta).estado, 404)

    def test_los_ids_son_secuenciales_y_no_se_reutilizan(self):
        """[SES-10] RF-16: el servidor asigna ids 1, 2, 3...; tras eliminar el 2, el siguiente es el 4."""
        self.assertEqual([iguales(10, 0, 1).datos["id"] for _ in range(3)], [1, 2, 3])
        llamar("DELETE", "/api/repartos/2")
        self.assertEqual(iguales(10, 0, 1).datos["id"], 4)

    def test_ciclo_completo_crear_consultar_eliminar(self):
        """[SES-11] RF-16/18: crear -> consultar -> listar -> eliminar -> ya no existe; el contador sigue cada paso."""
        creado = iguales(100, 10, 3)
        self.assertEqual(creado.estado, 201)
        ubicacion = creado.cabeceras["Location"]
        consultado = llamar("GET", ubicacion)
        self.assertEqual((consultado.estado, consultado.datos), (200, creado.datos))
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 1)
        self.assertEqual(llamar("GET", "/api/repartos").datos, [creado.datos])
        self.assertEqual(llamar("DELETE", ubicacion).estado, 204)
        self.assertEqual(llamar("GET", ubicacion).estado, 404)
        self.assertEqual(llamar("GET", "/api/repartos").datos, [])
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 0)

    def test_el_reparto_consultado_no_cambia_si_se_crean_otros(self):
        """[SES-09] RF-16: crear nuevos repartos no altera los anteriores."""
        primero = iguales(100, 10, 3)
        iguales(55, 20, 2)
        self.assertEqual(llamar("GET", "/api/repartos/1").datos, primero.datos)


# ----------------------------------------------------------------------------
# 6. Contrato (esquemas)
# ----------------------------------------------------------------------------
DINERO = {"type": "number", "minimum": 0}
ESQUEMA_REPARTO = {
    "type": "object",
    "required": ["id", "tipo", "cuenta", "porcentaje", "propina", "total", "pagos", "comensales"],
    "additionalProperties": False,
    "properties": {
        "id": {"type": "integer", "minimum": 1},
        "tipo": {"type": "string", "enum": ["iguales", "consumo"]},
        "cuenta": {"type": "number", "minimum": 0.01},
        "porcentaje": {"type": "number", "minimum": 0, "maximum": 50},
        "propina": DINERO,
        "total": {"type": "number", "minimum": 0.01},
        "comensales": {"type": "integer", "minimum": 1, "maximum": 50},
        "pagos": {"type": "array", "minItems": 1, "maxItems": 50, "items": DINERO},
        "consumos": {"type": "array", "minItems": 1, "maxItems": 50, "items": {"type": "number", "minimum": 0.01}},
    },
}
ESQUEMA_LISTA = {"type": "array", "items": ESQUEMA_REPARTO}
ESQUEMA_ERROR = {"type": "object", "required": ["error"], "additionalProperties": False,
                 "properties": {"error": {"type": "string", "minLength": 1}}}
ESQUEMA_SESION = {"type": "object", "required": ["cuentas_repartidas"], "additionalProperties": False,
                  "properties": {"cuentas_repartidas": {"type": "integer", "minimum": 0}}}
TIPOS = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool}


def validar_esquema(dato, esquema, ruta="respuesta"):
    """Validador mínimo de la Sesión 10, ampliado con enum, minItems y maxItems."""
    errores = []
    tipo = esquema.get("type")
    if tipo:
        correcto = isinstance(dato, TIPOS[tipo]) and not (tipo in ("integer", "number") and isinstance(dato, bool))
        if not correcto:
            return [f"{ruta}: se esperaba '{tipo}' y llegó {type(dato).__name__} ({dato!r})"]
    if "enum" in esquema and dato not in esquema["enum"]:
        errores.append(f"{ruta}: {dato!r} no está entre {esquema['enum']}")
    if tipo == "object":
        for campo in esquema.get("required", []):
            if campo not in dato:
                errores.append(f"{ruta}: falta el campo obligatorio '{campo}'")
        propiedades = esquema.get("properties", {})
        for campo, valor in dato.items():
            if campo in propiedades:
                errores += validar_esquema(valor, propiedades[campo], f"{ruta}.{campo}")
            elif esquema.get("additionalProperties") is False:
                errores.append(f"{ruta}: campo no permitido '{campo}'")
    if tipo == "array":
        if len(dato) < esquema.get("minItems", 0):
            errores.append(f"{ruta}: menos de {esquema['minItems']} elementos")
        if "maxItems" in esquema and len(dato) > esquema["maxItems"]:
            errores.append(f"{ruta}: más de {esquema['maxItems']} elementos")
        if "items" in esquema:
            for i, elemento in enumerate(dato):
                errores += validar_esquema(elemento, esquema["items"], f"{ruta}[{i}]")
    if tipo == "string" and len(dato) < esquema.get("minLength", 0):
        errores.append(f"{ruta}: texto más corto que {esquema['minLength']}")
    if tipo in ("integer", "number"):
        if "minimum" in esquema and dato < esquema["minimum"]:
            errores.append(f"{ruta}: {dato} es menor que {esquema['minimum']}")
        if "maximum" in esquema and dato > esquema["maximum"]:
            errores.append(f"{ruta}: {dato} es mayor que {esquema['maximum']}")
    return errores


class PruebasContrato(PruebaBase):

    def afirmar_cumple(self, dato, esquema):
        errores = validar_esquema(dato, esquema)
        self.assertEqual(errores, [], "La respuesta no cumple el contrato:\n" + "\n".join(errores))

    def test_validador_detecta_un_contrato_roto(self):
        """[CTR-00] El validador de esquemas detecta campo faltante, tipo erróneo y campo extra."""
        rota = {"id": "1", "tipo": "otro", "extra": 1}
        errores = validar_esquema(rota, ESQUEMA_REPARTO)
        self.assertGreaterEqual(len(errores), 4)

    def test_reparto_iguales_cumple_el_esquema(self):
        """[CTR-01] RF-16: la respuesta del reparto igual cumple el contrato."""
        self.afirmar_cumple(iguales(100, 10, 3).datos, ESQUEMA_REPARTO)

    def test_reparto_consumo_cumple_el_esquema(self):
        """[CTR-02] RF-16: la respuesta del reparto por consumo cumple el contrato."""
        self.afirmar_cumple(consumo([10, 20, 30], 15).datos, ESQUEMA_REPARTO)

    def test_lista_y_consulta_cumplen_el_esquema(self):
        """[CTR-03] RF-16: GET /api/repartos y GET /api/repartos/{id} cumplen el contrato."""
        iguales(100, 10, 3)
        consumo([5, 6], 0)
        self.afirmar_cumple(llamar("GET", "/api/repartos").datos, ESQUEMA_LISTA)
        self.afirmar_cumple(llamar("GET", "/api/repartos/2").datos, ESQUEMA_REPARTO)

    def test_stats_cumple_el_esquema(self):
        """[CTR-04] RF-18: /api/stats cumple el contrato, con la lista vacía y con repartos."""
        self.afirmar_cumple(llamar("GET", "/api/stats").datos, ESQUEMA_SESION)
        self.afirmar_cumple(llamar("GET", "/api/repartos").datos, ESQUEMA_LISTA)
        iguales(100, 10, 2)
        self.afirmar_cumple(llamar("GET", "/api/stats").datos, ESQUEMA_SESION)

    def test_todas_las_respuestas_de_error_cumplen_el_esquema_de_error(self):
        """[CTR-05] Todo 4xx devuelve exactamente {"error": texto}."""
        casos = [("GET", "/api/repartos/999", None), ("GET", "/no-existe", None),
                 ("DELETE", "/api/repartos", None), ("PATCH", "/api/stats", {"x": 1}),
                 ("POST", "/api/repartos/iguales", {"cuenta": -1, "porcentaje": 10, "comensales": 2}),
                 ("POST", "/api/repartos/consumo", {"consumos": [], "porcentaje": 10}),
                 ("POST", "/api/repartos/iguales", [1, 2, 3])]
        for metodo, ruta, cuerpo in casos:
            with self.subTest(peticion=f"{metodo} {ruta}"):
                r = llamar(metodo, ruta, cuerpo)
                self.assertGreaterEqual(r.estado, 400)
                self.afirmar_cumple(r.datos, ESQUEMA_ERROR)


# ----------------------------------------------------------------------------
# 7. Protocolo HTTP: rutas, métodos, cuerpos  (RF-02 como analogía: rechazar lo que no es una opción válida)
# ----------------------------------------------------------------------------
class PruebasProtocoloHTTP(PruebaBase):

    def test_ruta_desconocida_responde_404(self):
        """[HTT-01] RF-02 (analogía API): una ruta que no existe -> 404 con mensaje de error."""
        for ruta in ("/", "/api", "/repartos", "/api/opciones", "/api/repartos/iguales/1", "/api/stats/1", "/api/Repartos"):
            with self.subTest(ruta=ruta):
                r = llamar("GET", ruta)
                self.assertEqual(r.estado, 404)
                self.assertIn("error", r.datos)

    def test_metodo_no_permitido_responde_405_con_allow(self):
        """[HTT-02] RF-02 (analogía API): un método no admitido -> 405 y cabecera Allow."""
        casos = [("GET", "/api/repartos/iguales", "POST"), ("GET", "/api/repartos/consumo", "POST"),
                 ("PUT", "/api/repartos/iguales", "POST"), ("DELETE", "/api/repartos/consumo", "POST"),
                 ("DELETE", "/api/repartos", "GET"), ("POST", "/api/repartos", "GET"),
                 ("PUT", "/api/repartos/1", "GET, DELETE"), ("PATCH", "/api/repartos/1", "GET, DELETE"),
                 ("POST", "/api/repartos/1", "GET, DELETE"),
                 ("POST", "/api/stats", "GET"), ("PUT", "/api/stats", "GET"), ("DELETE", "/api/stats", "GET")]
        for metodo, ruta, permitidos in casos:
            with self.subTest(peticion=f"{metodo} {ruta}"):
                r = llamar(metodo, ruta, {"x": 1} if metodo in ("POST", "PUT", "PATCH") else None)
                self.assertEqual(r.estado, 405)
                self.assertEqual(r.cabeceras["Allow"], permitidos)

    def test_un_405_no_modifica_el_estado(self):
        """[HTT-03] Un método no permitido no tiene efectos: la sesión sigue igual."""
        iguales(100, 10, 2)
        llamar("DELETE", "/api/repartos")
        llamar("PUT", "/api/repartos/1", {"cuenta": 1})
        llamar("DELETE", "/api/stats")
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 1)

    def test_cuerpos_que_no_son_json_responden_400(self):
        """[HTT-04] RF-04 (analogía API): JSON mal formado, vacío o con constantes no estándar -> 400."""
        casos = [("llaves sin comillas", b"{cuenta:"), ("cuerpo vacío", b""), ("texto plano", b"hola"),
                 ("bytes no UTF-8", b"\xff\xfe\x00"), ("NaN", b'{"cuenta": NaN, "porcentaje": 0, "comensales": 1}'),
                 ("Infinity", b'{"cuenta": Infinity, "porcentaje": 0, "comensales": 1}'),
                 ("-Infinity", b'{"cuenta": -Infinity, "porcentaje": 0, "comensales": 1}')]
        for ruta in ("/api/repartos/iguales", "/api/repartos/consumo"):
            for descripcion, crudo in casos:
                with self.subTest(ruta=ruta, caso=descripcion):
                    r = llamar("POST", ruta, cuerpo_crudo=crudo)
                    self.assertEqual(r.estado, 400)
                    self.assertIn("error", r.datos)
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 0)

    def test_cuerpo_json_que_no_es_objeto_responde_400(self):
        """[HTT-05] Un JSON válido pero que no es un objeto (lista, número, texto, null) -> 400."""
        for valor in ([], [1, 2], 5, "texto", None, True):
            with self.subTest(cuerpo=valor):
                self.assertEqual(llamar("POST", "/api/repartos/iguales", cuerpo_crudo=json.dumps(valor).encode()).estado, 400)

    def test_cuerpo_demasiado_grande_responde_413(self):
        """[HTT-06] API4:2023: un cuerpo mayor que el límite se rechaza con 413 sin procesarlo."""
        grande = b'{"consumos": [' + b"1," * 40000 + b'1], "porcentaje": 0}'
        self.assertGreater(len(grande), api.TAMANO_MAXIMO_CUERPO)
        r = llamar("POST", "/api/repartos/consumo", cuerpo_crudo=grande)
        self.assertEqual(r.estado, 413)
        self.assertIn("error", r.datos)

    def test_cuerpo_en_el_limite_de_tamano_se_procesa(self):
        """[HTT-07] Un cuerpo justo bajo el límite de bytes no se rechaza por tamaño (aunque falle la validación)."""
        relleno = b'{"consumos": [1], "porcentaje": 0, "nota": "' + b"x" * 60000 + b'"}'
        self.assertLess(len(relleno), api.TAMANO_MAXIMO_CUERPO)
        self.assertEqual(llamar("POST", "/api/repartos/consumo", cuerpo_crudo=relleno).estado, 201)

    def test_valor_limite_del_tamano_del_cuerpo(self):
        """[HTT-12] API4:2023, valores límite: exactamente 65 536 bytes se procesa; 65 537 se rechaza con 413."""
        def cuerpo_de(tamano):
            base = b'{"cuenta": 1, "porcentaje": 0, "comensales": 1, "nota": "'
            return base + b"x" * (tamano - len(base) - 2) + b'"}'
        justo, excedido = cuerpo_de(api.TAMANO_MAXIMO_CUERPO), cuerpo_de(api.TAMANO_MAXIMO_CUERPO + 1)
        self.assertEqual((len(justo), len(excedido)), (65536, 65537))
        self.assertEqual(llamar("POST", "/api/repartos/iguales", cuerpo_crudo=justo).estado, 201)
        self.assertEqual(llamar("POST", "/api/repartos/iguales", cuerpo_crudo=excedido).estado, 413)

    def test_anidamiento_extremo_responde_400_y_no_tumba_el_servidor(self):
        """[HTT-08] API4:2023: 60 000 corchetes anidados -> 400 y el servidor sigue vivo."""
        r = llamar("POST", "/api/repartos/iguales", cuerpo_crudo=b"[" * 60000)
        self.assertEqual(r.estado, 400)
        self.assertEqual(llamar("GET", "/api/stats").estado, 200)

    def test_barra_final_y_query_string_no_cambian_la_ruta(self):
        """[HTT-09] /api/repartos/ y /api/repartos?x=1 son la misma colección."""
        iguales(100, 0, 1)
        for ruta in ("/api/repartos/", "/api/repartos?orden=desc", "/api/stats/", "/api/repartos/1/"):
            with self.subTest(ruta=ruta):
                self.assertEqual(llamar("GET", ruta).estado, 200)

    def test_las_respuestas_con_cuerpo_son_json_utf8(self):
        """[HTT-10] Capa de cabeceras: Content-Type application/json; charset=utf-8 en éxito y en error."""
        for r in (llamar("GET", "/api/stats"), iguales(1, 0, 1), iguales(-1, 0, 1), llamar("GET", "/nada")):
            self.assertEqual(r.cabeceras["Content-Type"], "application/json; charset=utf-8")

    def test_content_type_no_json_pero_cuerpo_valido_se_acepta(self):
        """[HTT-11] Documenta el comportamiento: la API valida el cuerpo, no la cabecera Content-Type."""
        r = llamar("POST", "/api/repartos/iguales", cuerpo_crudo=b'{"cuenta": 10, "porcentaje": 0, "comensales": 1}',
                   cabeceras={"Content-Type": "text/plain"})
        self.assertEqual(r.estado, 201)


# ----------------------------------------------------------------------------
# 8. Seguridad y robustez (OWASP API Security Top 10, edición 2023, lo aplicable)
# ----------------------------------------------------------------------------
class PruebasSeguridadYRobustez(PruebaBase):

    def test_el_cliente_no_puede_imponer_campos_calculados(self):
        """[SEG-01] API3:2023: id, total, propina y pagos enviados por el cliente se ignoran."""
        r = llamar("POST", "/api/repartos/iguales", {
            "id": 999, "cuenta": 100, "porcentaje": 10, "comensales": 2,
            "total": 1, "propina": 0, "pagos": [0, 0], "consumos": [1], "tipo": "consumo"})
        self.assertEqual(r.estado, 201)
        self.assertEqual(r.datos["id"], 1)
        self.assertEqual((r.datos["total"], r.datos["propina"]), (110.0, 10.0))
        self.assertEqual(solo_pagos(r), [55.0, 55.0])
        self.assertEqual((r.datos["comensales"], r.datos["tipo"]), (2, "iguales"))
        self.assertNotIn("consumos", r.datos)
        self.assertEqual(llamar("GET", "/api/repartos/999").estado, 404)

    def test_texto_malicioso_en_campos_numericos_se_rechaza_sin_error_interno(self):
        """[SEG-02] Cadenas de inyección/XSS donde va un número -> 400, nunca 5xx; no se reflejan en la respuesta."""
        ataques = ["1; DROP TABLE repartos", "<script>alert(1)</script>", "' OR '1'='1", "${7*7}",
                   "../../etc/passwd", "%s%s%s%n", "\u0000", "9" * 5000]
        for ataque in ataques:
            for campo in ("cuenta", "porcentaje", "comensales"):
                with self.subTest(campo=campo, ataque=ataque[:20]):
                    cuerpo = {"cuenta": 100, "porcentaje": 10, "comensales": 2, campo: ataque}
                    r = llamar("POST", "/api/repartos/iguales", cuerpo)
                    self.assertEqual(r.estado, 400)
                    self.assertNotIn(ataque[:10], json.dumps(r.datos))

    def test_numeros_gigantes_o_con_exponente_extremo_no_rompen_la_api(self):
        """[SEG-03] API4:2023: 1e308, 1e400, 1e-400 y enteros enormes -> 400 controlado."""
        for numero in (b"1e308", b"1e400", b"1E+99999", b"1e-400", b"9" * 300, b"-1e400"):
            with self.subTest(numero=numero[:12]):
                cuerpo = b'{"cuenta": ' + numero + b', "porcentaje": 10, "comensales": 2}'
                r = llamar("POST", "/api/repartos/iguales", cuerpo_crudo=cuerpo)
                self.assertEqual(r.estado, 400)

    def test_fuzz_con_valores_aleatorios_nunca_produce_5xx(self):
        """[SEG-04] Robustez: 300 combinaciones aleatorias de tipos y valores -> solo 201 o 400, nunca 5xx."""
        azar = random.Random(2026)
        valores = [0, 1, -1, 50, 51, 0.5, -0.5, 1e9, 1e12, "", "x", "1", True, False, None, [], [1], {}, {"a": 1},
                   [[1]], 10**30, 2.5, 3.0]
        for i in range(300):
            if azar.random() < 0.5:
                ruta = "/api/repartos/iguales"
                cuerpo = {k: azar.choice(valores) for k in ("cuenta", "porcentaje", "comensales")
                          if azar.random() < 0.9}
            else:
                ruta = "/api/repartos/consumo"
                cuerpo = {"consumos": azar.choice(valores + [[azar.choice(valores) for _ in range(azar.randint(0, 5))]]),
                          "porcentaje": azar.choice(valores)}
            with self.subTest(i=i, ruta=ruta, cuerpo=cuerpo):
                r = llamar("POST", ruta, cuerpo)
                self.assertIn(r.estado, (201, 400))

    def test_los_mensajes_de_error_no_filtran_detalles_internos(self):
        """[SEG-05] API8:2023: ningún error expone trazas, rutas de archivos ni nombres de clases."""
        respuestas = [iguales("x", 10, 2), consumo("x", 10), llamar("GET", "/x"),
                      llamar("POST", "/api/repartos/iguales", cuerpo_crudo=b"{")]
        for r in respuestas:
            texto = json.dumps(r.datos).lower()
            for prohibido in ("traceback", "File \"", ".py", "exception", "decimal", "valueerror"):
                self.assertNotIn(prohibido.lower(), texto)

    def test_los_repartos_no_se_mezclan_entre_peticiones_concurrentes(self):
        """[SEG-06] Concurrencia: 40 peticiones simultáneas -> 40 ids distintos y contador exacto."""
        import threading
        ids, errores = [], []

        def enviar():
            try:
                ids.append(iguales(100, 10, 3).datos["id"])
            except Exception as e:   # noqa: BLE001 - se informa abajo
                errores.append(repr(e))

        hilos = [threading.Thread(target=enviar) for _ in range(40)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        self.assertEqual(errores, [])
        self.assertEqual(sorted(ids), list(range(1, 41)))
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 40)


# ----------------------------------------------------------------------------
# 9. Propiedades de los métodos y tiempo de respuesta
# ----------------------------------------------------------------------------
UMBRAL_SEGUNDOS = 1.0   # en un proyecto real este valor sale de un requisito no funcional


class PruebasPropiedadesYTiempo(PruebaBase):

    def test_get_es_seguro_e_idempotente(self):
        """[PRO-01] GET no modifica nada: dos consultas seguidas dan lo mismo."""
        iguales(100, 10, 2)
        antes = llamar("GET", "/api/repartos").datos
        llamar("GET", "/api/repartos/1")
        llamar("GET", "/api/stats")
        llamar("GET", "/api/OPCIONES")
        self.assertEqual(llamar("GET", "/api/repartos").datos, antes)

    def test_post_repetido_crea_dos_repartos(self):
        """[PRO-02] POST no es idempotente: la misma petición dos veces crea dos repartos distintos."""
        a, b = iguales(100, 10, 2), iguales(100, 10, 2)
        self.assertNotEqual(a.datos["id"], b.datos["id"])
        self.assertEqual({k: v for k, v in a.datos.items() if k != "id"},
                         {k: v for k, v in b.datos.items() if k != "id"})   # mismo cálculo
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 2)

    def test_delete_repetido_deja_el_mismo_estado(self):
        """[PRO-03] DELETE es idempotente en su efecto: 204 y luego 404, pero el estado es el mismo."""
        iguales(100, 10, 2)
        iguales(50, 0, 1)
        primera = llamar("DELETE", "/api/repartos/2")
        estado_tras_una = llamar("GET", "/api/repartos").datos
        segunda = llamar("DELETE", "/api/repartos/2")
        estado_tras_dos = llamar("GET", "/api/repartos").datos
        self.assertEqual((primera.estado, segunda.estado), (204, 404))
        self.assertEqual(estado_tras_una, estado_tras_dos)

    def test_el_calculo_es_determinista(self):
        """[PRO-04] Los mismos datos siempre dan los mismos importes (50 repeticiones)."""
        referencia = solo_pagos(iguales(123.45, 17, 7))
        for _ in range(50):
            self.assertEqual(solo_pagos(iguales(123.45, 17, 7)), referencia)

    def test_respuestas_dentro_del_umbral_de_tiempo(self):
        """[PRO-05] Señal de rendimiento: las operaciones principales responden en menos de 1 s."""
        operaciones = [lambda: iguales(100, 10, 3), lambda: consumo([10] * 50, 15),
                       lambda: llamar("GET", "/api/repartos"), lambda: llamar("GET", "/api/stats")]
        for operacion in operaciones:
            self.assertLess(operacion().segundos, UMBRAL_SEGUNDOS)

    def test_el_orden_de_ejecucion_no_importa(self):
        """[PRO-06] Independencia: el contador de una prueba no depende de las anteriores."""
        self.assertEqual(llamar("GET", "/api/stats").datos["cuentas_repartidas"], 0)


TODAS = (PruebasOpciones, PruebasRepartoIguales, PruebasRepartoConsumo, PruebasInvariantes,
         PruebasSesion, PruebasContrato, PruebasProtocoloHTTP, PruebasSeguridadYRobustez,
         PruebasPropiedadesYTiempo)

if __name__ == "__main__":
    unittest.main(verbosity=2)
