"""Regresiones puntuales de la revisión, sin dependencias externas."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import date, datetime

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, RAIZ)

from estacionamientos.acceso import autenticar, emitir_acceso
from estacionamientos.arranque import preparar
from estacionamientos.dashboard import _svg_linea, kpis, kpis_propietario
from estacionamientos.db import conectar, sembrar
from estacionamientos.modelos import ReglaError
from estacionamientos.paneles import panel_data
from estacionamientos.servicios import Sistema


class Regresion(unittest.TestCase):
    def test_capacidad_respeta_horario_y_bloqueo(self):
        with tempfile.TemporaryDirectory() as carpeta:
            con = conectar(os.path.join(carpeta, "capacidad.db"))
            try:
                sembrar(con)
                sistema = Sistema(con)
                ahora = datetime(2026, 12, 7, 9, 0)
                sistema.definir_horario(2, 0, "08:00", "18:00", ahora, 2)
                sistema.bloquear(
                    2,
                    datetime(2026, 12, 7, 10, 0),
                    datetime(2026, 12, 7, 12, 0),
                    "prueba",
                    ahora,
                    2,
                )
                indicadores = kpis(
                    con, date(2026, 12, 7), date(2026, 12, 7), "real", ahora
                )
                self.assertIn("32.0 h ofrecidas", indicadores[0]["detalle"])
            finally:
                con.close()

    def test_claves_existentes_no_se_sobrescriben(self):
        with tempfile.TemporaryDirectory() as carpeta:
            con = conectar(os.path.join(carpeta, "claves.db"))
            try:
                sembrar(con)
                emitir_acceso(con, "admin", 1, "clave-propia")
                con.commit()
                preparar(con)
                self.assertIsNotNone(autenticar(con, "admin", 1, "clave-propia"))
                self.assertIsNone(autenticar(con, "admin", 1, "1234"))
            finally:
                con.close()

    def test_grafico_vacio_no_inventa_datos(self):
        self.assertIn("Sin datos", _svg_linea([("06", 0.0), ("07", 0.0)]))

    def test_ficticio_no_aparece_en_vistas_del_cliente_ni_del_propietario(self):
        with tempfile.TemporaryDirectory() as carpeta:
            con = conectar(os.path.join(carpeta, "ficticio.db"))
            try:
                sembrar(con)
                ahora = datetime(2026, 12, 7, 8, 0)
                sistema = Sistema(con)
                real = sistema.reservar(
                    3,
                    datetime(2026, 12, 7, 10, 0),
                    datetime(2026, 12, 7, 11, 0),
                    ahora,
                )
                sistema.asignar(real, 2, ahora)
                con.execute(
                    "INSERT INTO reservas (parking_id, cliente_id, inicio, fin, estado,"
                    " monto, garantia, origen) VALUES (2, 3, ?, ?, 'confirmada', 1800, 900, 'ficticio')",
                    ("2026-12-07T12:00", "2026-12-07T13:00"),
                )
                con.execute(
                    "INSERT INTO historial (ts, evento, reserva_id, parking_id, cliente_id,"
                    " inicio, fin, estado, valor, origen) VALUES (?, 'cerrada', 2, 2, 3,"
                    " '2026-12-07T12:00', '2026-12-07T13:00', 'cerrada', 0, 'ficticio')",
                    ("2026-12-07T13:00",),
                )
                con.commit()
                _, tablas, _ = panel_data(con, "cliente", 3, ahora)
                mis_reservas = next(
                    t for t in tablas if t[0] == "Reservas de tu cuenta"
                )
                self.assertEqual(len(mis_reservas[2]), 1)
                indicadores = kpis_propietario(
                    con, 2, date(2026, 12, 7), date(2026, 12, 7), None, ahora
                )
                self.assertEqual(indicadores[1]["valor"], "1")
                _, tablas_owner, _ = panel_data(con, "propietario", 2, ahora)
                reservas_owner = next(
                    t for t in tablas_owner if t[0] == "Reservas de mis plazas"
                )
                self.assertEqual(len(reservas_owner[2]), 1)
                _, tablas_admin, _ = panel_data(con, "admin", 1, ahora)
                reservas_admin = next(
                    t for t in tablas_admin if t[0] == "Reservas registradas"
                )
                self.assertEqual(len(reservas_admin[2]), 1)
            finally:
                con.close()


if __name__ == "__main__":
    unittest.main()
