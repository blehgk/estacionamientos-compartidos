"""Capturas finales con datos reales de demostración."""

import os
import sys
import threading
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
os.environ["ESTACIONAMIENTOS_SIN_TELEGRAM"] = "1"

from playwright.sync_api import sync_playwright

from estacionamientos.acceso import emitir_acceso
from estacionamientos.db import conectar, sembrar
from estacionamientos.ficticio import generar
from estacionamientos.servicios import Sistema
from estacionamientos.web import Servidor

BASE = Path(__file__).resolve().parent.parent / "capturas"
BASE.mkdir(exist_ok=True)
TMP = Path(__file__).resolve().parent / ".capturas"
TMP.mkdir(exist_ok=True)
DB = TMP / "estacionamientos.db"
for archivo in (DB, DB.with_suffix(".db-shm"), DB.with_suffix(".db-wal")):
    archivo.unlink(missing_ok=True)
os.chdir(TMP)

AHORA = datetime(2026, 12, 3, 8, 0)
with closing(conectar(str(DB))) as con:
    sembrar(con)
    sistema = Sistema(con)
    reserva = sistema.reservar(
        3, datetime(2026, 12, 3, 10, 0), datetime(2026, 12, 3, 11, 0), AHORA
    )
    sistema.asignar(reserva, 2, AHORA)
    generar(con, AHORA, 7)
    with con:
        for rol, usuario in (("admin", 1), ("propietario", 2), ("cliente", 3)):
            emitir_acceso(con, rol, usuario, "1234")


def servir(rol: str, puerto: int) -> None:
    con = conectar(str(DB))
    servidor = Servidor(("127.0.0.1", puerto), rol, con, False, reloj=lambda: AHORA)
    servidor.serve_forever()


for puerto, rol in enumerate(("cliente", "propietario", "admin"), start=8000):
    threading.Thread(target=servir, args=(rol, puerto), daemon=True).start()
for _ in range(60):
    try:
        for puerto in (8000, 8001, 8002):
            urlopen(f"http://127.0.0.1:{puerto}/", timeout=0.2)
        break
    except Exception:
        time.sleep(0.2)

APPS = {
    "usuario": ("http://127.0.0.1:8000", "3"),
    "propietario": ("http://127.0.0.1:8001", "2"),
    "admin": ("http://127.0.0.1:8002", "1"),
}
errores = []


def login(page, base, usuario):
    page.goto(base, wait_until="networkidle")
    page.fill("#usuario", usuario)
    page.fill("#clave", "1234")
    page.click("button:has-text('Entrar')")
    page.wait_for_load_state("networkidle")


def capturar(page, nombre):
    page.screenshot(path=str(BASE / f"{nombre}.png"), full_page=True)
    overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
    print(nombre, "overflow=", overflow)


with sync_playwright() as pw:
    nav = pw.chromium.launch(channel="chrome", headless=True)
    for nombre, (base, usuario), rutas in (
        ("usuario", APPS["usuario"], ["reservas", "actividad"]),
        ("propietario", APPS["propietario"], ["dashboard"]),
        ("admin", APPS["admin"], ["dashboard", "cuentas", "reservas"]),
    ):
        ctx = nav.new_context(viewport={"width": 1440, "height": 1000}, locale="es-CL")
        page = ctx.new_page()
        page.on(
            "console",
            lambda m: (
                m.type == "error"
                and "Failed to load resource" not in m.text
                and errores.append(m.text)
            ),
        )
        page.on("pageerror", lambda e: errores.append(str(e)))
        login(page, base, usuario)
        for ruta in rutas:
            page.goto(f"{base}/{ruta}", wait_until="networkidle")
            capturar(page, f"{nombre}_{ruta}_datos")
        ctx.close()

    for nombre, ancho, alto in (("movil390", 390, 844), ("movil320", 320, 844)):
        ctx = nav.new_context(
            viewport={"width": ancho, "height": alto}, is_mobile=True, locale="es-CL"
        )
        page = ctx.new_page()
        login(page, APPS["usuario"][0], "3")
        page.goto(APPS["usuario"][0] + "/reservas", wait_until="networkidle")
        capturar(page, f"{nombre}_usuario_reservas")
        ctx.close()

    ctx = nav.new_context(
        viewport={"width": 390, "height": 844}, is_mobile=True, locale="es-CL"
    )
    page = ctx.new_page()
    login(page, APPS["propietario"][0], "2")
    page.goto(APPS["propietario"][0] + "/dashboard", wait_until="networkidle")
    capturar(page, "movil390_propietario_dashboard_datos")
    ctx.close()

    ctx = nav.new_context(
        viewport={"width": 320, "height": 844}, is_mobile=True, locale="es-CL"
    )
    page = ctx.new_page()
    login(page, APPS["admin"][0], "1")
    page.goto(APPS["admin"][0] + "/dashboard", wait_until="networkidle")
    capturar(page, "movil320_admin_dashboard_datos")
    ctx.close()
    nav.close()

print("errores", errores)
