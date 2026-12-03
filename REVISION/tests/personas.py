#!/usr/bin/env python
"""Simulación de 50 personas orgánicas sobre una copia aislada del sistema.

Cada persona corre en su propia base SQLite, con reloj simulado y las tres apps
en puertos temporales. No toca la base del proyecto ni envía avisos de Telegram.

Uso:
    python REVISION/tests/personas.py
    python REVISION/tests/personas.py --solo 1,2,3
    python REVISION/tests/personas.py --matriz
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import tempfile
import threading
import time
import traceback
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
os.environ["ESTACIONAMIENTOS_SIN_TELEGRAM"] = "1"

from playwright.sync_api import sync_playwright

from estacionamientos.acceso import emitir_acceso
from estacionamientos.db import conectar, crear_solicitud, sembrar
from estacionamientos.modelos import Periodo, ReglaError
from estacionamientos.servicios import Sistema
from estacionamientos.web import Servidor

HORA_BASE = datetime(2026, 12, 7, 8, 0)  # lunes
APPS = ("cliente", "propietario", "admin")
NOMBRE_APP = {
    "cliente": "Usuario",
    "propietario": "Propietario",
    "admin": "Administrador",
}


class Run:
    def __init__(self, persona: dict, indice: int, navegador):
        self.persona = persona
        self.indice = indice
        self.navegador = navegador
        self.hora = [HORA_BASE]
        self.dir = Path(tempfile.mkdtemp(prefix=f"persona_{indice:02d}_"))
        self.db = self.dir / "estacionamientos.db"
        self.base = 18000 + indice * 3
        self.servers: list[tuple[Servidor, sqlite3.Connection, threading.Thread]] = []
        self.contextos = []
        self.errores: list[str] = []
        self.cliente = 3
        self.propietario = 2
        self.plaza = 2
        self.reserva = None
        self.solicitud = None
        self.token = None
        self.bitacora: list[str] = []
        self.preparar()

    # ---------- preparación ----------
    def _acceso(self, con, rol: str, usuario: int, clave: str = "1234") -> None:
        emitir_acceso(con, rol, usuario, clave)
        con.commit()

    def _cliente(self, con, nombre: str, saldo: int = 0) -> int:
        sistema = Sistema(con)
        cid = sistema.crear_usuario("cliente", nombre)
        if saldo:
            sistema.cargar_saldo(cid, saldo, self.hora[0])
        self._acceso(con, "cliente", cid)
        return cid

    def _propietario(self, con, nombre: str, plaza: bool = True, ofertada: bool = True):
        sistema = Sistema(con)
        pid = sistema.crear_usuario("propietario", nombre)
        eid = None
        if plaza:
            eid = sistema.crear_estacionamiento(
                pid, self.hora[0], f"Plaza de {nombre}", "Nivel asignado"
            )
            if ofertada:
                sistema.publicar(eid, pid, self.hora[0])
        self._acceso(con, "propietario", pid)
        return pid, eid

    def _reservar(
        self,
        con,
        cliente: int,
        inicio: datetime,
        fin: datetime,
        plaza: int | None = None,
        pendiente: bool = False,
    ) -> int:
        sistema = Sistema(con)
        rid = sistema.reservar(cliente, inicio, fin, self.hora[0])
        if not pendiente:
            sistema.asignar(rid, plaza or self.plaza, self.hora[0])
        return rid

    def preparar(self) -> None:
        with closing(conectar(str(self.db))) as con:
            sembrar(con)
            for rol, usuario in (("admin", 1), ("propietario", 2), ("cliente", 3)):
                self._acceso(con, rol, usuario)
            pasos = self.persona.get("setup", ["demo"])
            for paso in pasos:
                if paso == "demo":
                    for rol, usuario in (
                        ("admin", 1),
                        ("propietario", 2),
                        ("cliente", 3),
                    ):
                        self._acceso(con, rol, usuario)
                elif paso == "cliente_0":
                    self.cliente = self._cliente(con, "Cliente sin saldo", 0)
                elif paso == "cliente_50k":
                    self.cliente = self._cliente(con, "Cliente con saldo", 50000)
                elif paso == "cliente_1300":
                    self.cliente = self._cliente(con, "Cliente con saldo justo", 1300)
                elif paso == "owner_sin_plaza":
                    self.propietario, _ = self._propietario(
                        con, "Propietario nuevo", plaza=False
                    )
                elif paso == "owner_sin_oferta":
                    self.propietario, self.plaza = self._propietario(
                        con, "Propietario nuevo", plaza=True, ofertada=False
                    )
                elif paso == "owner_ofertada":
                    self.propietario, self.plaza = self._propietario(
                        con, "Propietario nuevo", plaza=True, ofertada=True
                    )
                elif paso == "solo_plaza2":
                    Sistema(con).retirar(1, 1, self.hora[0])
                elif paso == "sin_disponibilidad":
                    Sistema(con).retirar(1, 1, self.hora[0])
                    Sistema(con).retirar(2, 2, self.hora[0])
                elif paso == "reserva_confirmada":
                    self.reserva = self._reservar(
                        con,
                        3,
                        self.hora[0].replace(hour=9, minute=0),
                        self.hora[0].replace(hour=10, minute=0),
                        self.plaza,
                    )
                elif paso == "reserva_pendiente":
                    self.reserva = self._reservar(
                        con,
                        3,
                        self.hora[0].replace(hour=9, minute=0),
                        self.hora[0].replace(hour=10, minute=0),
                        self.plaza,
                        pendiente=True,
                    )
                elif paso == "reset_request":
                    self._acceso(con, "cliente", 3)
                    self.solicitud, self.token = crear_solicitud(
                        con,
                        "reset",
                        "cliente",
                        "Cliente 3",
                        "cliente3@example.com",
                        "Perdí mi clave",
                        self.hora[0],
                        3,
                    )
                elif paso == "horario_plaza2":
                    Sistema(con).definir_horarios(
                        2, list(range(5)), "08:00", "18:00", self.hora[0], 2
                    )
                elif paso == "bloqueo_plaza2":
                    Sistema(con).bloquear(
                        2,
                        self.hora[0].replace(hour=10, minute=0),
                        self.hora[0].replace(hour=11, minute=0),
                        "prueba",
                        self.hora[0],
                        2,
                    )
                else:
                    raise ValueError(f"Paso de preparación desconocido: {paso}")
            con.commit()
        if self.persona.get("clock"):
            self.hora[0] = datetime.fromisoformat(self.persona["clock"])

    # ---------- servidores ----------
    def _servir(self, rol: str, puerto: int) -> None:
        con = conectar(str(self.db))
        servidor = Servidor(
            ("127.0.0.1", puerto), rol, con, False, reloj=lambda: self.hora[0]
        )
        self.servers.append((servidor, con, threading.current_thread()))
        servidor.serve_forever()

    def arrancar(self) -> None:
        for posicion, rol in enumerate(APPS):
            hilo = threading.Thread(
                target=self._servir,
                args=(rol, self.base + posicion),
                daemon=True,
            )
            hilo.start()
        limite = time.monotonic() + 10
        while len(self.servers) < 3 or time.monotonic() < limite:
            if len(self.servers) == 3:
                try:
                    for posicion in range(3):
                        urlopen(
                            f"http://127.0.0.1:{self.base + posicion}/", timeout=0.2
                        )
                    return
                except Exception:
                    pass
            if time.monotonic() > limite:
                raise RuntimeError("Los servidores de la persona no respondieron")
            time.sleep(0.05)

    def cerrar(self) -> None:
        for servidor, con, hilo in self.servers:
            try:
                servidor.shutdown()
                servidor.server_close()
            except Exception:
                pass
            hilo.join(timeout=2)
            try:
                con.close()
            except Exception:
                pass
        for contexto in self.contextos:
            try:
                contexto.close()
            except Exception:
                pass

    # ---------- navegación ----------
    def url(self, app: str) -> str:
        return f"http://127.0.0.1:{self.base + APPS.index(app)}"

    def pagina(self, app: str = "cliente", movil: bool = False):
        contexto = self.navegador.new_context(
            viewport={"width": 390, "height": 844}
            if movil
            else {"width": 1440, "height": 1000},
            is_mobile=movil,
            locale="es-CL",
        )
        self.contextos.append(contexto)
        page = contexto.new_page()
        page.on(
            "console",
            lambda mensaje: (
                mensaje.type == "error"
                and "Failed to load resource" not in mensaje.text
                and self.errores.append(f"console: {mensaje.text}")
            ),
        )
        page.on("pageerror", lambda error: self.errores.append(f"pageerror: {error}"))
        page.on("dialog", lambda dialogo: dialogo.accept())
        return page

    def login(self, page, app: str, usuario, clave: str = "1234") -> None:
        page.goto(self.url(app), wait_until="networkidle")
        page.fill("#usuario", str(usuario))
        page.fill("#clave", clave)
        page.click("button:has-text('Entrar')")
        page.wait_for_load_state("networkidle")

    def abrir(self, page, accion: str) -> None:
        page.evaluate(
            """(accion) => {
                const form = document.querySelector(`form[action='/${accion}']`);
                if (form) {
                    const details = form.closest('details');
                    if (details) details.open = true;
                }
            }""",
            accion,
        )

    def enviar(self, page, accion: str) -> None:
        self.abrir(page, accion)
        page.locator(f"form[action='/{accion}'] button").first.click()
        page.wait_for_load_state("networkidle")

    def texto(self, page) -> str:
        return page.locator("body").inner_text()

    def flash(self, page) -> str:
        aviso = page.locator(".flash")
        return aviso.inner_text() if aviso.count() else ""

    def error(self, page) -> str:
        aviso = page.locator(".flash .error")
        return aviso.inner_text() if aviso.count() else ""

    def q(self, sql: str, *args):
        with closing(sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)) as con:
            con.row_factory = sqlite3.Row
            return con.execute(sql, args).fetchall()

    def saldo(self, cliente: int | None = None) -> int:
        fila = self.q(
            "SELECT credito FROM clientes WHERE id=?", cliente or self.cliente
        )
        return fila[0][0] if fila else 0

    def estado(self, reserva: int | None = None, campo: str = "estado"):
        fila = self.q(
            f"SELECT {campo} FROM reservas WHERE id=?", reserva or self.reserva
        )
        return fila[0][0] if fila else None

    def check(self, condicion, mensaje: str) -> None:
        if not condicion:
            raise AssertionError(mensaje)

    def log(self, mensaje: str) -> None:
        self.bitacora.append(mensaje)

    def cancelar(self, page, porcentaje: str) -> None:
        page.goto(self.url("cliente") + "/reservas", wait_until="networkidle")
        self.enviar(page, "prever_cancelacion")
        texto = page.locator("main").inner_text()
        self.check(
            f"{porcentaje}% del monto" in texto,
            f"El previsto no muestra {porcentaje}% del monto",
        )
        page.locator("form[action='/cancelar'] button").first.click()
        page.wait_for_load_state("networkidle")
        self.check("cancelada" in self.flash(page).lower(), "No canceló")
        self.check(self.estado() == "cancelada", "La reserva no quedó cancelada")


def esc_alta(run: Run) -> None:
    params = run.persona.get("params", {})
    app = run.persona.get("app", "cliente")
    page = run.pagina(app, params.get("movil", False))
    page.goto(run.url(app) + "/solicitar", wait_until="networkidle")
    page.select_option("#tipo", params.get("tipo", "alta"))
    if params.get("clave"):
        page.fill("#clave", params["clave"])
    if params.get("usuario"):
        page.fill("#usuario", params["usuario"])
    page.fill("#nombre", params.get("nombre", "Persona Orgánica"))
    page.fill("#contacto", params.get("contacto", "persona@example.com"))
    page.click("button:has-text('Enviar solicitud')")
    page.wait_for_load_state("networkidle")
    if params.get("error"):
        run.check(
            params["error"] in run.error(page),
            f"Falta error esperado: {params['error']}",
        )
        run.log(f"error mostrado: {run.error(page)[:90]}")
        return
    texto = page.locator("main").inner_text()
    run.check("Solicitud enviada" in texto, "No apareció el recibo")
    if params.get("xss"):
        run.check(
            "<script>alert" not in page.content(), "El nombre se insertó sin escapar"
        )
    if params.get("tipo", "alta") == "alta":
        run.check("Aprobada" in texto, "El alta no quedó aprobada")
        encontrado = re.search(r"ID (\d+)", texto)
        run.check(bool(encontrado), "El recibo no muestra el ID")
        run.cliente = int(encontrado.group(1))
        if params.get("login"):
            run.login(page, app, run.cliente, params["clave"])
            esperado = "/reservar" if app == "cliente" else "/plazas"
            run.check(esperado in page.url, f"Tras el alta no llegó a {esperado}")
            if app == "propietario" and params.get("sin_plaza"):
                run.check(
                    "vincular una plaza" in run.texto(page), "No avisó que falta plaza"
                )
    else:
        run.check("Pendiente" in texto, "La recuperación no quedó pendiente")
    run.log(f"alta/reset correcto: {page.url}")


def esc_login(run: Run) -> None:
    params = run.persona.get("params", {})
    app = run.persona.get("app", "cliente")
    page = run.pagina(app, params.get("movil", False))
    run.login(page, app, params.get("usuario", 3), params.get("clave", "1234"))
    if params.get("error"):
        run.check(params["error"] in run.error(page), "No apareció el error de ingreso")
        run.log(f"error de ingreso: {run.error(page)[:90]}")
        return
    destino = params.get("destino", "/reservar" if app == "cliente" else "/plazas")
    run.check(destino in page.url, f"No llegó a {destino}: {page.url}")
    run.log(f"ingreso correcto: {page.url}")


def esc_reserva(run: Run) -> None:
    params = run.persona.get("params", {})
    app = run.persona.get("app", "cliente")
    page = run.pagina(app, params.get("movil", False))
    run.login(page, app, run.cliente if app == "cliente" else 2)
    page.goto(run.url(app) + "/reservar", wait_until="networkidle")
    inicio = params.get("inicio")
    fin = params.get("fin")
    if inicio:
        page.fill("#reservar-inicio", inicio)
    if fin:
        page.fill("#reservar-fin", fin)
    if params.get("precio"):
        run.check(params["precio"] in run.texto(page), "No se ve el costo esperado")
    if params.get("doble"):
        page.evaluate(
            """() => {
                const form = document.querySelector("form[action='/reservar']");
                form.requestSubmit();
                form.requestSubmit();
            }"""
        )
        page.wait_for_load_state("networkidle")
    else:
        page.locator("form[action='/reservar'] button").first.click()
        page.wait_for_load_state("networkidle")
    if params.get("error"):
        run.check(params["error"] in run.error(page), f"Falta error: {params['error']}")
        run.log(f"rechazo esperado: {run.error(page)[:100]}")
        return
    run.check(
        "confirmada" in run.flash(page).lower() or "Reserva #" in run.flash(page),
        "No confirmó",
    )
    reserva = run.q("SELECT id, monto, garantia FROM reservas ORDER BY id DESC LIMIT 1")
    run.check(bool(reserva), "No se guardó la reserva")
    run.reserva = reserva[0]["id"]
    run.check(run.estado() == "confirmada", "La reserva no quedó confirmada")
    if params.get("monto") is not None:
        run.check(
            reserva[0]["monto"] == params["monto"],
            f"Monto {reserva[0]['monto']} != {params['monto']}",
        )
    saldo = run.saldo()
    run.check(saldo >= 0, "El saldo quedó negativo")
    if params.get("movil"):
        overflow = page.evaluate(
            "document.documentElement.scrollWidth > window.innerWidth"
        )
        run.check(not overflow, "Hay scroll horizontal en móvil")
    if params.get("cancelar"):
        run.cancelar(page, params["cancelar"])
    if params.get("llegada"):
        run.hora[0] = params["llegada"]
        page.goto(run.url(app) + "/reservas", wait_until="networkidle")
        run.enviar(page, "registrar_llegada")
        run.check("Llegada registrada" in run.flash(page), "No registró la llegada")
    run.log(f"reserva ok #{run.reserva}, saldo {saldo}")


def esc_doble_reserva(run: Run) -> None:
    page = run.pagina("cliente")
    run.login(page, "cliente", 3)
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    page.fill("#reservar-inicio", "2026-12-07T10:00")
    page.fill("#reservar-fin", "2026-12-07T11:00")
    page.locator("form[action='/reservar'] button").first.click()
    page.wait_for_load_state("networkidle")
    run.check("Reserva #" in run.flash(page), "No creó la primera reserva")
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    page.fill("#reservar-inicio", "2026-12-07T10:30")
    page.fill("#reservar-fin", "2026-12-07T11:30")
    page.locator("form[action='/reservar'] button").first.click()
    page.wait_for_load_state("networkidle")
    run.check(
        "Ya tienes una reserva" in run.error(page), "Permitió dos reservas superpuestas"
    )


def esc_reserva_invalida(run: Run) -> None:
    params = run.persona.get("params", {})
    page = run.pagina("cliente")
    run.login(page, "cliente", run.cliente)
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    page.fill("#reservar-inicio", params["inicio"])
    page.fill("#reservar-fin", params["fin"])
    page.locator("form[action='/reservar'] button").first.click()
    page.wait_for_load_state("networkidle")
    if params["error"] in run.error(page):
        run.log(f"rechazo: {run.error(page)[:110]}")
        return
    invalido = page.evaluate(
        """() => [...document.querySelectorAll("#reservar-inicio, #reservar-fin")]
        .some((campo) => !campo.validity.valid)"""
    )
    total = run.q("SELECT COUNT(*) FROM reservas")[0][0]
    run.check(invalido and total == 0, f"Falta error: {params['error']}")
    run.log("validación nativa del navegador; no se creó la reserva")


def esc_reserva_y_admin(run: Run) -> None:
    params = run.persona.get("params", {})
    page = run.pagina("cliente")
    run.login(page, "cliente", run.cliente)
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    page.fill("#reservar-inicio", params["inicio"])
    page.fill("#reservar-fin", params["fin"])
    page.locator("form[action='/reservar'] button").first.click()
    page.wait_for_load_state("networkidle")
    run.check("Reserva #" in run.flash(page), "No se creó la reserva")
    run.reserva = run.q("SELECT id FROM reservas ORDER BY id DESC LIMIT 1")[0][0]
    if params.get("admin_saldo") is not None:
        admin = run.pagina("admin")
        run.login(admin, "admin", 1)
        admin.goto(run.url("admin") + "/cuentas", wait_until="networkidle")
        run.abrir(admin, "cargar_saldo")
        admin.select_option("#cargar_saldo-cuenta", f"cliente:{run.cliente}")
        admin.fill("#cargar_saldo-monto", str(params["admin_saldo"]))
        admin.locator("form[action='/cargar_saldo'] button").first.click()
        admin.wait_for_load_state("networkidle")
        run.check("Saldo cargado" in run.flash(admin), "No cargó saldo")
        page.reload(wait_until="networkidle")
        run.check("Saldo disponible" in run.texto(page), "El usuario no ve su saldo")


def esc_cancelar(run: Run) -> None:
    params = run.persona.get("params", {})
    run.hora[0] = datetime.fromisoformat(params["clock"])
    page = run.pagina("cliente")
    run.login(page, "cliente", run.cliente)
    page.goto(run.url("cliente") + "/reservas", wait_until="networkidle")
    run.enviar(page, "prever_cancelacion")
    texto = page.locator("main").inner_text()
    run.check(
        f"{params['porcentaje']}% del monto" in texto,
        "El porcentaje previsto no es el esperado",
    )
    page.locator("form[action='/cancelar'] button").first.click()
    page.wait_for_load_state("networkidle")
    run.check("cancelada" in run.flash(page).lower(), "No confirmó la cancelación")
    run.check(run.estado() == "cancelada", "La reserva no quedó cancelada")
    run.check(
        run.saldo() >= params.get("saldo_minimo", 0), "El saldo no recibió el crédito"
    )
    run.log(f"cancelación {params['porcentaje']}%: saldo {run.saldo()}")


def esc_llegada(run: Run) -> None:
    params = run.persona.get("params", {})
    run.hora[0] = datetime.fromisoformat(params["clock"])
    page = run.pagina("cliente")
    run.login(page, "cliente", run.cliente)
    page.goto(run.url("cliente") + "/reservas", wait_until="networkidle")
    run.enviar(page, "registrar_llegada")
    run.check("Llegada registrada" in run.flash(page), "No registró la llegada")
    run.check("Garantía devuelta" in run.flash(page), "No devolvió la garantía")
    run.log(f"llegada ok, saldo {run.saldo()}")


def esc_tarde(run: Run) -> None:
    params = run.persona.get("params", {})
    run.hora[0] = datetime.fromisoformat(params["clock"])
    page = run.pagina("cliente")
    run.login(page, "cliente", run.cliente)
    page.goto(run.url("cliente") + "/reservas", wait_until="networkidle")
    run.enviar(page, "registrar_llegada")
    run.check(
        "Pasó la tolerancia" in run.error(page), "No avisó que pasó la tolerancia"
    )
    admin = run.pagina("admin")
    run.login(admin, "admin", 1)
    admin.goto(run.url("admin") + "/reservas", wait_until="networkidle")
    run.enviar(admin, "no_presentacion")
    run.check("No presentación" in run.flash(admin), "No registró la no presentación")
    run.check(
        run.saldo() >= params.get("saldo_minimo", 0),
        "No devolvió el monto como crédito",
    )


def esc_salida(run: Run) -> None:
    params = run.persona.get("params", {})
    run.hora[0] = datetime.fromisoformat(params["clock"])
    admin = run.pagina("admin")
    run.login(admin, "admin", 1)
    admin.goto(run.url("admin") + "/reservas", wait_until="networkidle")
    run.enviar(admin, "salida")
    run.check("cerrada" in run.flash(admin).lower(), "No cerró la reserva")
    run.check(params["recargo"] in run.flash(admin), "El recargo no coincide")
    run.check(run.estado() == "cerrada", "La reserva no quedó cerrada")


def esc_cambiar(run: Run) -> None:
    page = run.pagina("cliente")
    run.login(page, "cliente", run.cliente)
    page.goto(run.url("cliente") + "/reservas", wait_until="networkidle")
    antes = run.estado(campo="parking_id")
    run.enviar(page, "cambiar_plaza")
    run.check("cambiada" in run.flash(page).lower(), "No cambió de plaza")
    despues = run.estado(campo="parking_id")
    run.check(antes != despues, "La plaza no cambió")


def esc_owner(run: Run) -> None:
    params = run.persona.get("params", {})
    owner = params.get("owner", run.propietario)
    page = run.pagina("propietario")
    run.login(page, "propietario", owner)
    if params.get("accion") == "publicar":
        page.goto(run.url("propietario") + "/plazas", wait_until="networkidle")
        run.enviar(page, "publicar")
        run.check("ofrecida" in run.flash(page).lower(), "No ofreció la plaza")
    elif params.get("accion") == "retirar":
        page.goto(run.url("propietario") + "/plazas", wait_until="networkidle")
        run.enviar(page, "retirar")
        run.check("retirada" in run.flash(page).lower(), "No retiró la plaza")
    elif params.get("accion") == "horario":
        page.goto(run.url("propietario") + "/plazas", wait_until="networkidle")
        run.abrir(page, "definir_horario")
        page.check("#definir_horario-dias_semana input[name='todos']")
        run.enviar(page, "definir_horario")
        run.check("Horario de la plaza" in run.flash(page), "No definió horario")
    elif params.get("accion") == "quitar_horario":
        page.goto(run.url("propietario") + "/plazas", wait_until="networkidle")
        run.abrir(page, "quitar_horario")
        page.check("#quitar_horario-dias_semana input[name='todos']")
        run.enviar(page, "quitar_horario")
        run.check("Horario retirado" in run.flash(page), "No quitó horario")
    elif params.get("accion") == "editar":
        page.goto(run.url("propietario") + "/plazas", wait_until="networkidle")
        run.abrir(page, "editar_plaza")
        page.fill("#editar_plaza-plaza_nombre", "Plaza renombrada")
        page.locator("form[action='/editar_plaza'] button").first.click()
        page.wait_for_load_state("networkidle")
        run.check("renombrada" in run.texto(page), "No guardó el nombre")
    elif params.get("accion") == "bloquear":
        page.goto(run.url("propietario") + "/bloqueos", wait_until="networkidle")
        run.enviar(page, "bloquear")
        run.check("Bloqueo registrado" in run.flash(page), "No registró el bloqueo")
    elif params.get("accion") == "bloquear_quitar":
        page.goto(run.url("propietario") + "/bloqueos", wait_until="networkidle")
        run.enviar(page, "bloquear")
        run.check("Bloqueo registrado" in run.flash(page), "No registró el bloqueo")
        run.enviar(page, "quitar_bloqueo")
        run.check("Bloqueo retirado" in run.flash(page), "No retiró el bloqueo")
    elif params.get("accion") == "quitar_bloqueo":
        page.goto(run.url("propietario") + "/bloqueos", wait_until="networkidle")
        run.enviar(page, "quitar_bloqueo")
        run.check("Bloqueo retirado" in run.flash(page), "No retiró el bloqueo")
    elif params.get("accion") == "vuelvo":
        page.goto(run.url("propietario") + "/actividad", wait_until="networkidle")
        run.enviar(page, "vuelvo_ahora")
        run.check("Crédito abonado" in run.flash(page), "No acreditó el vuelvo ahora")
    elif params.get("accion") == "vuelvo_error":
        page.goto(run.url("propietario") + "/actividad", wait_until="networkidle")
        run.enviar(page, "vuelvo_ahora")
        run.check(
            "No hay una reserva en curso" in run.error(page),
            "No avisó la falta de reserva",
        )
    elif params.get("accion") == "horario_invalido":
        page.goto(run.url("propietario") + "/plazas", wait_until="networkidle")
        run.abrir(page, "definir_horario")
        page.check("#definir_horario-dias_semana input[name='todos']")
        page.fill("#definir_horario-desde", "18:00")
        page.fill("#definir_horario-hasta", "08:00")
        page.locator("form[action='/definir_horario'] button").first.click()
        page.wait_for_load_state("networkidle")
        run.check(
            "horario debe cumplir" in run.error(page), "No rechazó el horario inválido"
        )
    else:
        raise ValueError(f"Acción de propietario desconocida: {params.get('accion')}")


def esc_admin(run: Run) -> None:
    params = run.persona.get("params", {})
    page = run.pagina("admin")
    run.login(page, "admin", 1)
    accion = params.get("accion")
    if accion == "crear_cliente":
        page.goto(run.url("admin") + "/cuentas", wait_until="networkidle")
        run.abrir(page, "crear_cliente")
        page.fill("#crear_cliente-nombre", params["nombre"])
        page.locator("form[action='/crear_cliente'] button").first.click()
        page.wait_for_load_state("networkidle")
        run.check("Datos de acceso" in run.flash(page), "No mostró credenciales")
        run.check(page.locator("#cred-id").count() == 1, "Falta el ID")
        run.cliente = int(page.locator("#cred-id").input_value())
        clave = page.locator("#cred-clave").input_value()
        user = run.pagina("cliente")
        run.login(user, "cliente", run.cliente, clave)
        run.check("/reservar" in user.url, "El cliente creado no pudo entrar")
    elif accion == "cargar_saldo":
        page.goto(run.url("admin") + "/cuentas", wait_until="networkidle")
        run.abrir(page, "cargar_saldo")
        page.select_option("#cargar_saldo-cuenta", f"cliente:{run.cliente}")
        page.fill("#cargar_saldo-monto", str(params["monto"]))
        page.locator("form[action='/cargar_saldo'] button").first.click()
        page.wait_for_load_state("networkidle")
        run.check("Saldo cargado" in run.flash(page), "No cargó saldo")
        run.check(run.saldo() >= params["monto"], "El saldo no subió")
    elif accion == "crear_plaza":
        page.goto(run.url("admin") + "/plazas", wait_until="networkidle")
        run.abrir(page, "crear_plaza")
        page.select_option("#crear_plaza-propietario", str(run.propietario))
        page.fill("#crear_plaza-plaza_nombre", "Plaza nueva")
        page.fill("#crear_plaza-plaza_ubicacion", "Nivel 2")
        page.locator("form[action='/crear_plaza'] button").first.click()
        page.wait_for_load_state("networkidle")
        run.check("vinculada" in run.flash(page), "No vinculó la plaza")
    elif accion in {"aprobar_reset", "rechazar_reset"}:
        page.goto(run.url("admin") + "/cuentas", wait_until="networkidle")
        run.abrir(
            page,
            "aprobar_solicitud" if accion == "aprobar_reset" else "rechazar_solicitud",
        )
        page.select_option(
            "#aprobar_solicitud-solicitud"
            if accion == "aprobar_reset"
            else "#rechazar_solicitud-solicitud",
            str(run.solicitud),
        )
        page.locator(
            "form[action='/aprobar_solicitud'] button"
            if accion == "aprobar_reset"
            else "form[action='/rechazar_solicitud'] button"
        ).first.click()
        page.wait_for_load_state("networkidle")
        if accion == "aprobar_reset":
            run.check("Datos de acceso" in run.flash(page), "No mostró la nueva clave")
        else:
            run.check("rechazada" in run.flash(page).lower(), "No rechazó la solicitud")
    elif accion == "ficticio":
        page.goto(run.url("admin") + "/dashboard", wait_until="networkidle")
        run.abrir(page, "generar_ficticio")
        page.fill("#generar_ficticio-dias", str(params.get("dias", 7)))
        page.locator("form[action='/generar_ficticio'] button").first.click()
        page.wait_for_load_state("networkidle")
        run.check(
            "Historial ficticio regenerado" in run.flash(page), "No generó historial"
        )
        run.check("Historial ficticio" in run.texto(page), "No avisó que es ficticio")
    elif accion == "asignar":
        page.goto(run.url("admin") + "/reservas", wait_until="networkidle")
        run.abrir(page, "asignar")
        page.select_option("#asignar-reserva", str(run.reserva))
        page.select_option("#asignar-plaza", "2")
        page.locator("form[action='/asignar'] button").first.click()
        page.wait_for_load_state("networkidle")
        run.check("confirmada" in run.flash(page).lower(), "No asignó la reserva")
    elif accion == "reasignar":
        page.goto(run.url("admin") + "/reservas", wait_until="networkidle")
        run.abrir(page, "reasignar")
        page.select_option("#reasignar-reserva", str(run.reserva))
        page.select_option("#reasignar-plaza", "1")
        page.locator("form[action='/reasignar'] button").first.click()
        page.wait_for_load_state("networkidle")
        run.check("reasignada" in run.flash(page).lower(), "No reasignó la reserva")
    else:
        raise ValueError(f"Acción de admin desconocida: {accion}")


def esc_404(run: Run) -> None:
    page = run.pagina("cliente")
    page.goto(run.url("propietario") + "/reservas", wait_until="networkidle")
    run.check(
        "No pudimos abrir esa página" in run.texto(page), "404 no tiene página propia"
    )
    page.goto(run.url("admin") + "/solicitar", wait_until="networkidle")
    run.check(
        "No pudimos abrir esa página" in run.texto(page), "Admin puede abrir solicitar"
    )


def esc_accesibilidad(run: Run) -> None:
    page = run.pagina("cliente")
    page.goto(run.url("cliente"), wait_until="networkidle")
    faltan = page.evaluate(
        """() => [...document.querySelectorAll("input, select")].filter(
            (e) => e.type !== "hidden" && !document.querySelector(`label[for="${e.id}"]`)
        ).map((e) => e.id || e.name)"""
    )
    run.check(not faltan, f"Campos sin etiqueta: {faltan}")
    page.goto(run.url("cliente") + "/solicitar", wait_until="networkidle")
    page.select_option("#tipo", "reset")
    run.check(page.locator("#usuario").is_visible(), "El ID no aparece en recuperación")
    run.check(
        not page.locator("#clave").is_visible(),
        "La clave sigue visible en recuperación",
    )
    run.login(page, "cliente", 3)
    page.goto(run.url("cliente") + "/reservas", wait_until="networkidle")
    run.check(
        page.locator("table").count() >= 1 or page.locator(".sin-datos").count() >= 1,
        "Sin tabla ni estado vacío",
    )
    page.goto(run.url("propietario") + "/reservas", wait_until="networkidle")
    run.check(
        "No pudimos abrir esa página" in run.texto(page), "La ruta ajena no da 404"
    )
    page.goto(run.url("admin") + "/solicitar", wait_until="networkidle")
    run.check(
        "No pudimos abrir esa página" in run.texto(page), "Admin puede abrir solicitar"
    )


def esc_teclado(run: Run) -> None:
    page = run.pagina("cliente")
    page.goto(run.url("cliente"), wait_until="networkidle")
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    page.fill("#usuario", "3")
    page.keyboard.press("Tab")
    page.keyboard.type("1234")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    page.wait_for_url("**/reservar", timeout=5000)
    run.check("/reservar" in page.url, "No pudo entrar solo con teclado")
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    page.fill("#reservar-inicio", "2026-12-07T10:00")
    page.fill("#reservar-fin", "2026-12-07T11:00")
    page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    page.wait_for_url("**/reservas*", timeout=5000)
    run.check("Reserva #" in run.flash(page), "No reservó con teclado")


def esc_doble(run: Run) -> None:
    page = run.pagina("cliente")
    run.login(page, "cliente", 3)
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    page.fill("#reservar-inicio", "2026-12-07T10:00")
    page.fill("#reservar-fin", "2026-12-07T11:00")
    csrf = page.locator("form[action='/reservar'] input[name='csrf']").input_value()
    cookies = "; ".join(
        f"{cookie['name']}={cookie['value']}" for cookie in page.context.cookies()
    )
    datos = urlencode(
        {
            "csrf": csrf,
            "inicio": "2026-12-07T10:00",
            "fin": "2026-12-07T11:00",
        }
    ).encode()

    def enviar():
        solicitud = Request(
            run.url("cliente") + "/reservar",
            data=datos,
            headers={
                "Cookie": cookies,
                "Origin": run.url("cliente"),
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        try:
            urlopen(solicitud, timeout=5).read()
        except Exception:
            pass

    hilos = [threading.Thread(target=enviar) for _ in range(2)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(timeout=5)
    total = run.q("SELECT COUNT(*) FROM reservas")[0][0]
    run.check(total == 1, f"El doble envío creó {total} reservas")


def esc_no_saldo(run: Run) -> None:
    page = run.pagina("cliente")
    run.login(page, "cliente", run.cliente)
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    run.check("Saldo insuficiente" in run.texto(page), "No avisó el saldo insuficiente")
    page.fill("#reservar-inicio", "2026-12-07T10:00")
    page.fill("#reservar-fin", "2026-12-07T11:00")
    page.locator("form[action='/reservar'] button").first.click()
    page.wait_for_load_state("networkidle")
    run.check("Saldo insuficiente" in run.error(page), "No rechazó por saldo")


def esc_recarga_y_reserva(run: Run) -> None:
    page = run.pagina("cliente")
    run.login(page, "cliente", run.cliente)
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    run.check("Saldo insuficiente" in run.texto(page), "No avisó el saldo")
    admin = run.pagina("admin")
    run.login(admin, "admin", 1)
    admin.goto(run.url("admin") + "/cuentas", wait_until="networkidle")
    run.abrir(admin, "cargar_saldo")
    admin.select_option("#cargar_saldo-cuenta", f"cliente:{run.cliente}")
    admin.fill("#cargar_saldo-monto", "5000")
    admin.locator("form[action='/cargar_saldo'] button").first.click()
    admin.wait_for_load_state("networkidle")
    run.check("Saldo cargado" in run.flash(admin), "No cargó saldo")
    page.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    page.fill("#reservar-inicio", "2026-12-07T10:00")
    page.fill("#reservar-fin", "2026-12-07T11:00")
    page.locator("form[action='/reservar'] button").first.click()
    page.wait_for_load_state("networkidle")
    run.check("Reserva #" in run.flash(page), "No reservó después de la recarga")


def esc_owner_schedule_user(run: Run) -> None:
    page = run.pagina("propietario")
    run.login(page, "propietario", 2)
    page.goto(run.url("propietario") + "/plazas", wait_until="networkidle")
    run.abrir(page, "definir_horario")
    page.check("#definir_horario-dias_semana input[name='todos']")
    run.enviar(page, "definir_horario")
    run.check("Horario de la plaza" in run.flash(page), "No definió horario")
    user = run.pagina("cliente")
    run.login(user, "cliente", 3)
    user.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    user.fill("#reservar-inicio", "2026-12-07T19:00")
    user.fill("#reservar-fin", "2026-12-07T20:00")
    user.locator("form[action='/reservar'] button").first.click()
    user.wait_for_load_state("networkidle")
    run.check(
        "No hay estacionamientos disponibles" in run.error(user),
        "Permitió reservar fuera del horario",
    )


def esc_owner_retira_user(run: Run) -> None:
    page = run.pagina("propietario")
    run.login(page, "propietario", 2)
    page.goto(run.url("propietario") + "/plazas", wait_until="networkidle")
    run.enviar(page, "retirar")
    run.check("retirada" in run.flash(page).lower(), "No retiró la oferta")
    user = run.pagina("cliente")
    run.login(user, "cliente", 3)
    user.goto(run.url("cliente") + "/reservar", wait_until="networkidle")
    user.fill("#reservar-inicio", "2026-12-07T10:00")
    user.fill("#reservar-fin", "2026-12-07T11:00")
    user.locator("form[action='/reservar'] button").first.click()
    user.wait_for_load_state("networkidle")
    run.check(
        "No hay estacionamientos disponibles" in run.error(user),
        "Permitió reservar sin oferta",
    )


def esc_owner_block_user(run: Run) -> None:
    page = run.pagina("propietario")
    run.login(page, "propietario", 2)
    page.goto(run.url("propietario") + "/bloqueos", wait_until="networkidle")
    run.enviar(page, "bloquear")
    run.check("Bloqueo registrado" in run.flash(page), "No bloqueó")
    run.check(
        run.estado() in {"reubicada", "cancelada"}, "La reserva afectada no cambió"
    )
    user = run.pagina("cliente")
    run.login(user, "cliente", 3)
    user.goto(run.url("cliente") + "/reservas", wait_until="networkidle")
    run.check(
        "Reubicada" in user.locator("main").inner_text()
        or "Cancelada" in user.locator("main").inner_text(),
        "El usuario no ve el cambio",
    )


PERSONAS = [
    {
        "n": 1,
        "nombre": "Ana",
        "perfil": "Estudiante de 19 años, solo usa el teléfono y nunca ha reservado un estacionamiento.",
        "escenario": "alta",
        "setup": ["demo"],
        "params": {
            "tipo": "alta",
            "clave": "ana1234",
            "nombre": "Ana Pérez",
            "contacto": "ana@example.com",
            "login": True,
        },
    },
    {
        "n": 2,
        "nombre": "Bruno",
        "perfil": "Repartidor apurado; elige una clave demasiado corta.",
        "escenario": "alta",
        "setup": ["demo"],
        "params": {
            "tipo": "alta",
            "clave": "12",
            "nombre": "Bruno Díaz",
            "contacto": "bruno@example.com",
            "error": "4 a 64",
        },
    },
    {
        "n": 3,
        "nombre": "Carla",
        "perfil": "Oficinista que ya usa apps; quiere crear su cuenta y entrar sola.",
        "escenario": "alta",
        "setup": ["demo"],
        "params": {
            "tipo": "alta",
            "clave": "carla2026",
            "nombre": "Carla Soto",
            "contacto": "carla@example.com",
            "login": True,
        },
    },
    {
        "n": 4,
        "nombre": "Diego",
        "perfil": "Olvidó su clave y no recuerda si su ID es el 3.",
        "escenario": "alta",
        "setup": ["demo"],
        "params": {
            "tipo": "reset",
            "usuario": "3",
            "nombre": "Diego Rojas",
            "contacto": "diego@example.com",
        },
    },
    {
        "n": 5,
        "nombre": "Elena",
        "perfil": "Persona mayor que usa el acceso de demostración y acepta los valores por defecto.",
        "escenario": "reserva",
        "setup": ["demo"],
        "params": {},
    },
    {
        "n": 6,
        "nombre": "Félix",
        "perfil": "Quiere ofrecer su plaza, pero entra a la app de Propietario sin plaza vinculada.",
        "escenario": "alta",
        "app": "propietario",
        "setup": ["demo"],
        "params": {
            "tipo": "alta",
            "clave": "felix1234",
            "nombre": "Félix Mora",
            "contacto": "felix@example.com",
            "login": True,
            "sin_plaza": True,
        },
    },
    {
        "n": 7,
        "nombre": "Gabriela",
        "perfil": "Turista que escribe un nombre con símbolos y usa el teléfono.",
        "escenario": "alta",
        "setup": ["demo"],
        "params": {
            "tipo": "alta",
            "clave": "gabriela123",
            "nombre": "<script>alert(1)</script>",
            "contacto": "gabriela@example.com",
            "login": True,
            "movil": True,
            "xss": True,
        },
    },
    {
        "n": 8,
        "nombre": "Hugo",
        "perfil": "Escribe un contacto que no es correo ni teléfono.",
        "escenario": "alta",
        "app": "propietario",
        "setup": ["demo"],
        "params": {
            "tipo": "alta",
            "clave": "hugo1234",
            "nombre": "Hugo Lara",
            "contacto": "hugo",
            "error": "correo válido",
        },
    },
    {
        "n": 9,
        "nombre": "Inés",
        "perfil": "Propietaria que crea su cuenta y espera que Administración le vincule una plaza.",
        "escenario": "alta",
        "app": "propietario",
        "setup": ["demo"],
        "params": {
            "tipo": "alta",
            "clave": "ines1234",
            "nombre": "Inés Vidal",
            "contacto": "ines@example.com",
            "login": True,
            "sin_plaza": True,
        },
    },
    {
        "n": 10,
        "nombre": "Javier",
        "perfil": "Pide recuperar la clave de un ID que no existe.",
        "escenario": "alta",
        "setup": ["demo"],
        "params": {
            "tipo": "reset",
            "usuario": "9999",
            "nombre": "Javier Núñez",
            "contacto": "javier@example.com",
            "error": "No encontramos una cuenta",
        },
    },
    {
        "n": 11,
        "nombre": "Karen",
        "perfil": "Usuaria con saldo que reserva una hora en el horario de oficina.",
        "escenario": "reserva",
        "setup": ["demo"],
        "params": {"inicio": "2026-12-07T10:00", "fin": "2026-12-07T11:00"},
    },
    {
        "n": 12,
        "nombre": "Luis",
        "perfil": "Intenta reservar para una hora que ya pasó.",
        "escenario": "reserva_invalida",
        "setup": ["demo"],
        "params": {
            "inicio": "2026-12-07T07:00",
            "fin": "2026-12-07T08:00",
            "error": "al menos 15 minutos",
        },
    },
    {
        "n": 13,
        "nombre": "Marta",
        "perfil": "Quiere reservar tres horas para una reunión larga.",
        "escenario": "reserva_invalida",
        "setup": ["demo"],
        "params": {
            "inicio": "2026-12-07T10:00",
            "fin": "2026-12-07T13:00",
            "error": "entre 1 y 2 horas",
        },
    },
    {
        "n": 14,
        "nombre": "Nico",
        "perfil": "Intenta reservar de noche y terminar al día siguiente.",
        "escenario": "reserva_invalida",
        "setup": ["demo"],
        "params": {
            "inicio": "2026-12-07T23:00",
            "fin": "2026-12-08T00:30",
            "error": "mismo día",
        },
    },
    {
        "n": 15,
        "nombre": "Olga",
        "perfil": "Reserva con solo diez minutos de anticipación.",
        "escenario": "reserva_invalida",
        "setup": ["demo"],
        "params": {
            "inicio": "2026-12-07T08:10",
            "fin": "2026-12-07T09:10",
            "error": "al menos 15 minutos",
        },
    },
    {
        "n": 16,
        "nombre": "Pablo",
        "perfil": "Quiere reservar con más de una semana de anticipación.",
        "escenario": "reserva_invalida",
        "setup": ["demo"],
        "params": {
            "inicio": "2026-12-15T10:00",
            "fin": "2026-12-15T11:00",
            "error": "máximo de 7 días",
        },
    },
    {
        "n": 17,
        "nombre": "Quique",
        "perfil": "Intenta reservar dos veces en la misma franja.",
        "escenario": "doble_reserva",
        "setup": ["demo"],
        "params": {},
    },
    {
        "n": 18,
        "nombre": "Rosa",
        "perfil": "Reserva dos horas en la banda de la tarde y quiere ver el precio antes de pagar.",
        "escenario": "reserva",
        "setup": ["demo"],
        "params": {
            "inicio": "2026-12-07T18:00",
            "fin": "2026-12-07T20:00",
            "precio": "3.600",
            "monto": 2400,
        },
    },
    {
        "n": 19,
        "nombre": "Sofía",
        "perfil": "Reserva y luego cambia a la plaza de mejor ajuste.",
        "escenario": "cambiar",
        "setup": ["reserva_confirmada"],
        "params": {},
    },
    {
        "n": 20,
        "nombre": "Tomás",
        "perfil": "Solo usa el teclado y necesita que el formulario se pueda enviar con Enter.",
        "escenario": "teclado",
        "setup": ["demo"],
        "params": {},
    },
    {
        "n": 21,
        "nombre": "Úrsula",
        "perfil": "Usa lector de pantalla; revisa etiquetas, foco y campos ocultos.",
        "escenario": "accesibilidad",
        "setup": ["demo"],
        "params": {},
    },
    {
        "n": 22,
        "nombre": "Valeria",
        "perfil": "Reserva desde el teléfono y revisa que no haya scroll horizontal.",
        "escenario": "reserva",
        "setup": ["demo"],
        "params": {
            "inicio": "2026-12-07T10:00",
            "fin": "2026-12-07T11:00",
            "movil": True,
        },
    },
    {
        "n": 23,
        "nombre": "Willy",
        "perfil": "Hace doble clic en el botón de reservar por impaciencia.",
        "escenario": "doble",
        "setup": ["demo"],
        "params": {},
    },
    {
        "n": 24,
        "nombre": "Ximena",
        "perfil": "Cancela con más de una hora de anticipación.",
        "escenario": "cancelar",
        "setup": ["reserva_confirmada"],
        "params": {"clock": "2026-12-07T08:00", "porcentaje": "100"},
    },
    {
        "n": 25,
        "nombre": "Yago",
        "perfil": "Cancela treinta minutos antes del inicio.",
        "escenario": "cancelar",
        "setup": ["reserva_confirmada"],
        "params": {"clock": "2026-12-07T08:30", "porcentaje": "50"},
    },
    {
        "n": 26,
        "nombre": "Zulema",
        "perfil": "Cuenta nueva sin saldo; pide recarga y luego reserva.",
        "escenario": "recarga_y_reserva",
        "setup": ["cliente_0"],
        "params": {},
    },
    {
        "n": 27,
        "nombre": "Andrés",
        "perfil": "Tiene $1.300 y quiere reservar dos horas; no le alcanza.",
        "escenario": "reserva_invalida",
        "setup": ["cliente_1300"],
        "params": {
            "inicio": "2026-12-07T10:00",
            "fin": "2026-12-07T12:00",
            "error": "Saldo insuficiente",
        },
    },
    {
        "n": 28,
        "nombre": "Beatriz",
        "perfil": "Entra con saldo cero y busca qué hacer para recargar.",
        "escenario": "no_saldo",
        "setup": ["cliente_0"],
        "params": {},
    },
    {
        "n": 29,
        "nombre": "Cristóbal",
        "perfil": "Pide a Administración que le cargue saldo a su cuenta.",
        "escenario": "admin",
        "setup": ["cliente_0"],
        "params": {"accion": "cargar_saldo", "monto": 5000},
    },
    {
        "n": 30,
        "nombre": "Daniela",
        "perfil": "Intenta reservar cuando no queda ninguna plaza ofrecida.",
        "escenario": "reserva_invalida",
        "setup": ["sin_disponibilidad"],
        "params": {
            "inicio": "2026-12-07T10:00",
            "fin": "2026-12-07T11:00",
            "error": "No hay estacionamientos disponibles",
        },
    },
    {
        "n": 31,
        "nombre": "Emilio",
        "perfil": "Llega diez minutos después del inicio y registra su llegada.",
        "escenario": "llegada",
        "setup": ["reserva_confirmada"],
        "params": {"clock": "2026-12-07T09:10"},
    },
    {
        "n": 32,
        "nombre": "Fernanda",
        "perfil": "Llega veintiún minutos tarde; el sistema ya no le permite registrar llegada.",
        "escenario": "tarde",
        "setup": ["reserva_confirmada"],
        "params": {"clock": "2026-12-07T09:21", "saldo_minimo": 19000},
    },
    {
        "n": 33,
        "nombre": "Gustavo",
        "perfil": "Sale diez minutos tarde; corresponde recargo por sobreestadía.",
        "escenario": "salida",
        "setup": ["reserva_confirmada"],
        "params": {"clock": "2026-12-07T10:10", "recargo": "$300"},
    },
    {
        "n": 34,
        "nombre": "Hilda",
        "perfil": "Sale tres minutos tarde, dentro de la tolerancia.",
        "escenario": "salida",
        "setup": ["reserva_confirmada"],
        "params": {"clock": "2026-12-07T10:03", "recargo": "$0"},
    },
    {
        "n": 35,
        "nombre": "Ignacio",
        "perfil": "Propietario que recupera su plaza durante una reserva en curso.",
        "escenario": "owner",
        "setup": ["reserva_confirmada"],
        "clock": "2026-12-07T09:10",
        "params": {"accion": "vuelvo"},
    },
    {
        "n": 36,
        "nombre": "Josefa",
        "perfil": "Propietaria que bloquea justo la franja de una reserva confirmada.",
        "escenario": "owner_block_user",
        "setup": ["reserva_confirmada"],
        "params": {},
    },
    {
        "n": 37,
        "nombre": "Kevin",
        "perfil": "Propietario con una plaza sin oferta que decide publicarla.",
        "escenario": "owner",
        "setup": ["owner_sin_oferta"],
        "params": {"accion": "publicar"},
    },
    {
        "n": 38,
        "nombre": "Laura",
        "perfil": "Propietaria que declara horario solo de oficina; un usuario intenta reservar de noche.",
        "escenario": "owner_schedule_user",
        "setup": ["solo_plaza2"],
        "params": {},
    },
    {
        "n": 39,
        "nombre": "Miguel",
        "perfil": "Propietario que bloquea una franja y luego la retira.",
        "escenario": "owner",
        "setup": ["demo"],
        "params": {"accion": "bloquear_quitar"},
    },
    {
        "n": 40,
        "nombre": "Natalia",
        "perfil": "Propietaria que corrige el nombre de su plaza sin cambiar la ubicación.",
        "escenario": "owner",
        "setup": ["demo"],
        "params": {"accion": "editar"},
    },
    {
        "n": 41,
        "nombre": "Óscar",
        "perfil": "Propietario que retira el horario declarado y vuelve a ofrecer 24 horas.",
        "escenario": "owner",
        "setup": ["horario_plaza2"],
        "params": {"accion": "quitar_horario"},
    },
    {
        "n": 42,
        "nombre": "Paula",
        "perfil": "Propietaria que escribe un horario con la hora final antes de la inicial.",
        "escenario": "owner",
        "setup": ["demo"],
        "params": {"accion": "horario_invalido"},
    },
    {
        "n": 43,
        "nombre": "Quintín",
        "perfil": "Propietario que retira su plaza; un usuario ya no puede reservar.",
        "escenario": "owner_retira_user",
        "setup": ["solo_plaza2"],
        "params": {},
    },
    {
        "n": 44,
        "nombre": "Rocío",
        "perfil": "Propietaria que pulsa Vuelvo ahora sin una reserva en curso.",
        "escenario": "owner",
        "setup": ["demo"],
        "params": {"accion": "vuelvo_error"},
    },
    {
        "n": 45,
        "nombre": "Samuel",
        "perfil": "Administrador que crea un cliente y le entrega las credenciales.",
        "escenario": "admin",
        "setup": ["demo"],
        "params": {"accion": "crear_cliente", "nombre": "Samuel Cliente"},
    },
    {
        "n": 46,
        "nombre": "Teresa",
        "perfil": "Administradora que carga saldo a un cliente sin saldo.",
        "escenario": "admin",
        "setup": ["cliente_0"],
        "params": {"accion": "cargar_saldo", "monto": 7000},
    },
    {
        "n": 47,
        "nombre": "Ulises",
        "perfil": "Administrador que vincula una plaza a un propietario nuevo.",
        "escenario": "admin",
        "setup": ["owner_sin_plaza"],
        "params": {"accion": "crear_plaza"},
    },
    {
        "n": 48,
        "nombre": "Violeta",
        "perfil": "Administradora que aprueba una recuperación de clave.",
        "escenario": "admin",
        "setup": ["reset_request"],
        "params": {"accion": "aprobar_reset"},
    },
    {
        "n": 49,
        "nombre": "Walter",
        "perfil": "Administrador que rechaza una recuperación de clave.",
        "escenario": "admin",
        "setup": ["reset_request"],
        "params": {"accion": "rechazar_reset"},
    },
    {
        "n": 50,
        "nombre": "Xenia",
        "perfil": "Administradora que prepara una demo con historial ficticio de siete días.",
        "escenario": "admin",
        "setup": ["demo"],
        "params": {"accion": "ficticio", "dias": 7},
    },
]


ESCENARIOS = {
    "alta": esc_alta,
    "login": esc_login,
    "reserva": esc_reserva,
    "reserva_invalida": esc_reserva_invalida,
    "doble_reserva": esc_doble_reserva,
    "doble": esc_doble,
    "cancelar": esc_cancelar,
    "llegada": esc_llegada,
    "tarde": esc_tarde,
    "salida": esc_salida,
    "cambiar": esc_cambiar,
    "owner": esc_owner,
    "owner_schedule_user": esc_owner_schedule_user,
    "owner_retira_user": esc_owner_retira_user,
    "owner_block_user": esc_owner_block_user,
    "admin": esc_admin,
    "no_saldo": esc_no_saldo,
    "recarga_y_reserva": esc_recarga_y_reserva,
    "teclado": esc_teclado,
    "accesibilidad": esc_accesibilidad,
    "404": esc_404,
}


def fila_matriz() -> str:
    lineas = [
        "| # | Persona | Perfil | Escenario |",
        "|---|---|---|---|",
    ]
    for persona in PERSONAS:
        lineas.append(
            f"| {persona['n']} | {persona['nombre']} | {persona['perfil']} | "
            f"`{persona['escenario']}` |"
        )
    return "\n".join(lineas)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Simula 50 personas orgánicas.")
    parser.add_argument("--solo", default="", help="Números separados por coma.")
    parser.add_argument("--matriz", action="store_true", help="Solo imprime la matriz.")
    args = parser.parse_args(argv)
    if args.matriz:
        print(fila_matriz())
        return 0
    seleccion = (
        {int(parte) for parte in args.solo.split(",") if parte.strip()}
        if args.solo
        else {persona["n"] for persona in PERSONAS}
    )
    resultados = []
    salida = Path(__file__).resolve().parent / "resultados_personas.json"
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(channel="chrome", headless=True)
        for persona in PERSONAS:
            if persona["n"] not in seleccion:
                continue
            run = None
            try:
                run = Run(persona, persona["n"], navegador)
                run.arrancar()
                ESCENARIOS[persona["escenario"]](run)
                if run.errores:
                    raise AssertionError(
                        "Errores de consola: " + " | ".join(run.errores[:3])
                    )
                resultado = {
                    "n": persona["n"],
                    "nombre": persona["nombre"],
                    "perfil": persona["perfil"],
                    "escenario": persona["escenario"],
                    "ok": True,
                    "detalle": " | ".join(run.bitacora),
                }
                print(
                    f"[OK] {persona['n']:>2} {persona['nombre']:<10} {persona['escenario']}"
                )
            except Exception as error:
                detalle = str(error)
                resultado = {
                    "n": persona["n"],
                    "nombre": persona["nombre"],
                    "perfil": persona["perfil"],
                    "escenario": persona["escenario"],
                    "ok": False,
                    "detalle": detalle,
                    "trace": traceback.format_exc(),
                }
                print(f"[FALLA] {persona['n']:>2} {persona['nombre']:<10} {detalle}")
            finally:
                if run:
                    run.cerrar()
            resultados.append(resultado)
        navegador.close()
    salida.write_text(
        json.dumps(resultados, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    fallas = [r for r in resultados if not r["ok"]]
    print(f"\n{len(resultados) - len(fallas)}/{len(resultados)} personas sin fallas.")
    if fallas:
        print("Fallas: " + ", ".join(str(r["n"]) for r in fallas))
    resumen = Path(__file__).resolve().parent / "RESUMEN_PERSONAS.md"
    lineas = [
        "# Simulación de 50 personas orgánicas",
        "",
        f"Resultado: **{len(resultados) - len(fallas)}/{len(resultados)}** sin fallas.",
        "",
        "| # | Persona | Escenario | Resultado | Detalle |",
        "|---|---|---|---|---|",
    ]
    for r in resultados:
        estado = "OK" if r["ok"] else "FALLA"
        detalle = r["detalle"].replace("|", "/").replace("\n", " ")
        lineas.append(
            f"| {r['n']} | {r['nombre']} | `{r['escenario']}` | {estado} | {detalle[:180]} |"
        )
    resumen.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main(sys.argv[1:]))
