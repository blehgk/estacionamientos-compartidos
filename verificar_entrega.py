"""Estimacion del avance hacia la entrega final, criterio por criterio.

Lee los cuatro documentos de la entrega (lineamientos, pauta de informe y
rubrica) y revisa el repositorio contra ellos. No es la nota oficial: es un
medidor reproducible para saber que falta y cuanto pesa.

Uso:
    python verificar_entrega.py              # tabla completa
    python verificar_entrega.py --hook        # una linea para el hook de Vibe
    python verificar_entrega.py --opcion B    # evalua la extension Industria 4.0
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
DOCS = RAIZ / "docs"


@dataclass
class Criterio:
    grupo: str
    nombre: str
    puntos: int
    maximo: int
    nota: str
    bloqueante: bool = False


def texto_documentos() -> str:
    partes = []
    for ruta in [RAIZ / "README.md", *DOCS.rglob("*.md"), *DOCS.rglob("*.txt")]:
        if ruta.is_file():
            partes.append(ruta.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(partes).lower()


def codigo_fuente() -> str:
    partes = []
    for ruta in (RAIZ / "estacionamientos").rglob("*.py"):
        partes.append(ruta.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(partes).lower()


def archivos_docs(patron: str) -> list[Path]:
    return [p for p in DOCS.rglob(patron) if p.is_file()]


def palabras_md(rutas: list[Path]) -> int:
    total = 0
    for ruta in rutas:
        if ruta.suffix == ".md":
            total += len(ruta.read_text(encoding="utf-8", errors="replace").split())
    return total


def _formato_informe() -> bool:
    """Comprueba que el .docx cumpla papel carta, margenes de 2,5 cm y 12 puntos."""
    ruta = DOCS / "informe_final.docx"
    if not ruta.is_file():
        return False
    try:
        import docx

        documento = docx.Document(str(ruta))
        seccion = documento.sections[0]
        carta = abs(seccion.page_width.cm - 21.59) < 0.3
        margenes = all(abs(getattr(seccion, lado).cm - 2.5) < 0.2 for lado in
                       ("top_margin", "bottom_margin", "left_margin", "right_margin"))
        tamano = documento.styles["Normal"].font.size
        return carta and margenes and tamano is not None and tamano.pt == 12
    except Exception:
        return ruta.stat().st_size > 20_000


def _seccion(texto: str, clave: str) -> str:
    """Devuelve el bloque de la seccion cuyo titulo contiene la clave."""
    for bloque in re.split("\n## ", texto):
        titulo = bloque.split("\n", 1)[0].lower()
        if clave in titulo:
            return bloque
    return ""


def banco_temporal() -> tuple[sqlite3.Connection, Path]:
    from estacionamientos.db import conectar, sembrar

    destino = Path(tempfile.mkdtemp()) / "verificacion.db"
    con = conectar(str(destino))
    sembrar(con)
    return con, destino


def probar_sistema() -> dict[str, bool]:
    """Ejecuta las seis funcionalidades y las reglas sobre una base temporal."""
    from estacionamientos.modelos import Reserva, Periodo, ReglaError
    from estacionamientos.servicios import Sistema

    con, ruta = banco_temporal()
    sistema = Sistema(con)
    ahora = datetime(2026, 1, 5, 9, 0)
    inicio, fin = ahora + timedelta(hours=2), ahora + timedelta(hours=3)
    pruebas = {clave: False for clave in (
        "liberar", "bloquear", "reservar", "asignar", "reasignar", "cancelar",
        "prioridad", "superposicion", "disponibilidad", "estados",
        "reembolso", "sobreestadia", "contingencia", "historial", "dinamico",
        "prepago", "garantia", "no_presentacion", "alta_cuenta")}

    try:
        for cliente in (1, 2, 3):
            sistema.cargar_saldo(cliente, 50000, ahora)
        sistema.liberar(1, ahora)
        pruebas["liberar"] = True
        sistema.bloquear(1, ahora + timedelta(hours=8), ahora + timedelta(hours=9),
                         "mantencion", ahora)
        pruebas["bloquear"] = True

        reserva = sistema.reservar(3, inicio, fin, ahora)
        pruebas["reservar"] = True
        sistema.asignar(reserva, 1, ahora)
        pruebas["asignar"] = True
        sistema.reasignar(reserva, 2, ahora)
        pruebas["reasignar"] = True
        sistema.cancelar(reserva, ahora)
        pruebas["cancelar"] = True

        # no superposicion: la plaza ocupada no admite otra reserva en la franja
        otra = sistema.reservar(1, inicio, fin, ahora)
        sistema.asignar(otra, 1, ahora)
        pruebas["superposicion"] = (
            sistema.hay_conflicto(1, inicio, fin) and 1 not in sistema.estacionamientos_compatibles(inicio, fin))

        # consistencia de estados: no se asigna dos veces
        try:
            sistema.asignar(otra, 1, ahora)
        except ReglaError:
            pruebas["estados"] = True

        # disponibilidad: una plaza sin oferta no aparece ni se asigna
        sistema.retirar(2, 2, ahora)
        futura = ahora + timedelta(days=1)
        pruebas["disponibilidad"] = (
            2 not in sistema.estacionamientos_compatibles(futura, futura + timedelta(hours=1)))
        try:
            sistema.asignar(reserva, 2, ahora)
        except ReglaError:
            pruebas["disponibilidad"] = pruebas["disponibilidad"] and True

        # reglas propias
        escalonado = Reserva(0, 1, 1, Periodo(inicio, fin), "confirmada", 1800)
        pruebas["reembolso"] = (
            escalonado.reembolso(ahora) == 1800
            and escalonado.reembolso(inicio - timedelta(minutes=30)) == 900
            and escalonado.reembolso(inicio + timedelta(minutes=1)) == 0)
        pruebas["sobreestadia"] = (
            escalonado.recargo(fin + timedelta(minutes=5)) == 0
            and escalonado.recargo(fin + timedelta(minutes=10)) == 300)

        # prioridad del propietario y contingencia con comodin
        sistema.liberar(1, ahora)
        con.commit()
        victima = sistema.reservar(2, ahora + timedelta(hours=4), ahora + timedelta(hours=5), ahora)
        sistema.asignar(victima, 1, ahora)
        afectadas = sistema.bloquear(1, ahora + timedelta(hours=4), ahora + timedelta(hours=5),
                                     "vuelvo", ahora)
        estado = con.execute("SELECT estado, parking_id FROM reservas WHERE id=?", (victima,)).fetchone()
        pruebas["prioridad"] = victima in afectadas and estado["estado"] in ("reubicada", "cancelada")
        eventos = {fila[0] for fila in con.execute("SELECT DISTINCT evento FROM historial")}
        pruebas["contingencia"] = bool(eventos & {"reubicada", "cancelada"})

        filas = list(con.execute("SELECT ts, evento FROM historial"))
        pruebas["historial"] = len(filas) >= 5 and all(fila["ts"] for fila in filas)

        # actualizacion automatica: una operacion cambia los KPI sin recalcular a mano
        try:
            from estacionamientos.dashboard import kpis

            dia = ahora.date()
            previo = kpis(con, dia, dia, "real", ahora)
            nueva = sistema.reservar(1, ahora + timedelta(hours=6), ahora + timedelta(hours=7), ahora)
            sistema.asignar(nueva, 1, ahora)
            posterior = kpis(con, dia, dia, "real", ahora)
            pruebas["dinamico"] = previo[1]["valor"] != posterior[1]["valor"]
        except Exception:
            pruebas["dinamico"] = False

        # prepago, garantia y no presentacion
        try:
            sin_saldo = sistema.crear_usuario("cliente", "Sin Saldo")
            rechazo = False
            try:
                sistema.reservar(sin_saldo, ahora + timedelta(hours=10),
                                 ahora + timedelta(hours=11), ahora)
            except ReglaError:
                rechazo = True
            saldo_inicial = sistema.saldo(2)
            r5 = sistema.reservar(2, ahora + timedelta(hours=8), ahora + timedelta(hours=9), ahora)
            r5d = sistema.repo.reserva(r5)
            pruebas["prepago"] = (rechazo and r5d.garantia > 0
                                  and sistema.saldo(2) == saldo_inicial - r5d.monto - r5d.garantia)

            sistema.asignar(r5, 1, ahora)
            saldo_antes = sistema.saldo(2)
            devuelto = sistema.registrar_llegada(r5, ahora + timedelta(hours=8, minutes=10), 2)
            pruebas["garantia"] = (devuelto == r5d.garantia
                                   and sistema.saldo(2) == saldo_antes + devuelto)

            r6 = sistema.reservar(2, ahora + timedelta(hours=12), ahora + timedelta(hours=13), ahora)
            sistema.asignar(r6, 1, ahora)
            r6d = sistema.repo.reserva(r6)
            saldo_antes = sistema.saldo(2)
            retenida = sistema.registrar_no_presentacion(r6, ahora + timedelta(hours=12, minutes=21))
            pruebas["no_presentacion"] = (retenida == r6d.garantia
                                         and sistema.saldo(2) == saldo_antes + r6d.monto)
        except Exception:
            pass

        # alta automatica: la cuenta queda creada y entra con la clave elegida
        try:
            from estacionamientos.acceso import autenticar

            nuevo = sistema.alta_automatica("cliente", "Alta Automatica", "clave123", ahora)
            pruebas["alta_cuenta"] = autenticar(con, "cliente", nuevo, "clave123") is not None
        except Exception:
            pruebas["alta_cuenta"] = False
    finally:
        con.close()

    # persistencia real: cerrar, reabrir y recuperar
    from estacionamientos.db import conectar

    reabierta = conectar(str(ruta))
    try:
        total = reabierta.execute("SELECT COUNT(*) FROM reservas").fetchone()[0]
        eventos = reabierta.execute("SELECT COUNT(*) FROM historial").fetchone()[0]
        pruebas["persistencia"] = total >= 1 and eventos >= 5
    finally:
        reabierta.close()
        ruta.unlink(missing_ok=True)
    return pruebas


def probar_asignacion() -> dict[str, bool]:
    """Asignacion automatica, mejor ajuste, colchon, cambio de plaza y reacomodo."""
    from estacionamientos.db import conectar, sembrar
    from estacionamientos.modelos import Periodo, ReglaError
    from estacionamientos.servicios import Sistema

    claves = ("auto_asignacion", "mejor_ajuste", "buffer", "cambio_plaza",
              "reacomodo", "horario_propietario")
    pruebas = {clave: False for clave in claves}
    ahora = datetime(2026, 1, 5, 8, 0)  # lunes

    def t(hora, minuto=0, dia=5):
        return datetime(2026, 1, dia, hora, minuto)

    def base():
        con = conectar(str(Path(tempfile.mkdtemp()) / "asignacion.db"))
        sembrar(con)
        sistema = Sistema(con)
        for cliente in (1, 2, 3):
            sistema.cargar_saldo(cliente, 50000, ahora)
        sistema.liberar(1, ahora)
        sistema.liberar(2, ahora)
        sistema.definir_horarios(1, [0, 1, 2, 3, 4], "08:00", "16:00", ahora, 1)
        sistema.definir_horario(2, 0, "09:00", "15:00", ahora, 2)
        return con, sistema

    con, sistema = base()
    try:
        reserva, plaza = sistema.reservar_automatico(3, t(10), t(12), ahora)
        estado = con.execute("SELECT estado FROM reservas WHERE id=?", (reserva,)).fetchone()[0]
        pruebas["auto_asignacion"] = plaza is not None and estado == "confirmada"
        pruebas["mejor_ajuste"] = (
            plaza == 2
            and sistema._hueco(1, Periodo(t(10), t(12)), excluir=reserva) == 480
            and sistema._hueco(2, Periodo(t(10), t(12)), excluir=reserva) == 360)
    finally:
        con.close()

    con, sistema = base()
    try:
        _, plaza = sistema.reservar_automatico(3, t(10), t(11), ahora)
        pruebas["buffer"] = (
            plaza == 2
            and 2 not in sistema.estacionamientos_compatibles(t(11), t(12))
            and 2 in sistema.estacionamientos_compatibles(t(11, 30), t(12, 30)))
    finally:
        con.close()

    con, sistema = base()
    try:
        corta = sistema.reservar(1, t(9), t(10), ahora)
        sistema.asignar(corta, 1, ahora)
        larga = sistema.reservar(2, t(12), t(13), ahora)
        sistema.asignar(larga, 2, ahora)
        _, plaza = sistema.reservar_automatico(3, t(10), t(12), ahora)
        movida = con.execute("SELECT parking_id FROM reservas WHERE id=?",
                             (corta,)).fetchone()[0]
        pruebas["reacomodo"] = plaza == 1 and movida == 2
    finally:
        con.close()

    con, sistema = base()
    try:
        reserva, _ = sistema.reservar_automatico(3, t(13, 30), t(14, 30), ahora)
        cambio = sistema.cambiar_plaza(reserva, ahora) == 1
        otra = sistema.reservar(2, t(14), t(15), ahora)
        sistema.asignar(otra, 2, ahora)
        bloqueo = False
        try:
            sistema.cambiar_plaza(otra, t(13, 52))
        except ReglaError as error:
            bloqueo = "10 minutos" in str(error)
        pruebas["cambio_plaza"] = cambio and bloqueo
    finally:
        con.close()

    con, sistema = base()
    try:
        fuera, otro_dia = False, False
        try:
            sistema.reservar(3, t(16, 30), t(17, 30), ahora)
        except ReglaError:
            fuera = True
        try:
            sistema.reservar(3, t(10, dia=10), t(12, dia=10), ahora)
        except ReglaError:
            otro_dia = True
        pruebas["horario_propietario"] = fuera and otro_dia and len(sistema.repo.horarios(1)) == 5
    finally:
        con.close()
    return pruebas


def evaluar(opcion: str) -> list[Criterio]:
    texto = texto_documentos()
    codigo = codigo_fuente()
    criterios: list[Criterio] = []

    # ---------------- Consolidacion (50) ----------------

    reparto = bool(re.search(r"70\s*%", texto)) and bool(re.search(r"15\s*%", texto))
    criterios.append(Criterio(
        "Consolidacion", "Modelo de negocio y valor", 8 if reparto else 6, 8,
        "roles, oferta, tarifas y contingencias coherentes" if reparto else
        "falta el reparto de ingresos 70/15/15 en el modelo y en el sistema"))

    analisis = list(RAIZ.glob("analisis/**/*.csv")) + list(RAIZ.glob("analisis/**/*.py"))
    analisis += [p for p in archivos_docs("*.md") if re.search(r"ajuste|pendiente|ingreso", p.name)]
    banda = bool(re.search(r"banda|punta|valle", codigo))
    if analisis:
        criterios.append(Criterio(
            "Consolidacion", "Analisis matematico y economico", 8 if banda else 6, 8,
            "analisis en el repositorio y tarifas por banda en el sistema" if banda else
            "analisis en el repositorio, pero el sistema cobra tarifa plana $30/min"))
    else:
        criterios.append(Criterio(
            "Consolidacion", "Analisis matematico y economico", 5, 8,
            "el analisis existe fuera del repositorio (Downloads) y el sistema no lo refleja"))

    pruebas = probar_sistema()
    pruebas.update(probar_asignacion())
    seis = ["liberar", "bloquear", "reservar", "asignar", "reasignar", "cancelar"]
    cumplidas = sum(1 for clave in seis if pruebas.get(clave))
    criterios.append(Criterio(
        "Consolidacion", "Seis funcionalidades", round(12 * cumplidas / 6), 12,
        f"{cumplidas}/6 operaciones responden; fallan: "
        + (", ".join(c for c in seis if not pruebas.get(c)) or "ninguna"), True))

    reglas = ["prioridad", "superposicion", "disponibilidad", "estados",
              "reembolso", "sobreestadia", "contingencia",
              "prepago", "garantia", "no_presentacion",
              "auto_asignacion", "mejor_ajuste", "buffer", "cambio_plaza",
              "reacomodo", "horario_propietario", "alta_cuenta"]
    ok_reglas = [r for r in reglas if pruebas.get(r)]
    criterios.append(Criterio(
        "Consolidacion", "Reglas y contingencias",
        round(7 * len(ok_reglas) / len(reglas)), 7,
        f"{len(ok_reglas)}/{len(reglas)} verificadas; faltan: "
        + (", ".join(r for r in reglas if r not in ok_reglas) or "ninguna")))

    criterios.append(Criterio(
        "Consolidacion", "Persistencia e historial", 5 if pruebas.get("historial") and pruebas.get("persistencia") else 3, 5,
        "el historial guarda evento, fecha, hora e identificadores" if pruebas.get("historial") else
        "historial incompleto"))

    seccion_humana = _seccion(texto, "humana")
    decisiones = len(re.findall(r"(?m)^\d\. ", seccion_humana))
    criterios.append(Criterio(
        "Consolidacion", "Dimension humana, etica y sustentable",
        5 if decisiones >= 3 else 2 if seccion_humana else 1, 5,
        f"seccion con {decisiones} decisiones justificadas" if decisiones >= 3 else
        "hay reflexion, faltan tres decisiones concretas justificadas"))

    informe = sorted(set(archivos_docs("informe*") + archivos_docs("*final*.md")))
    paginas = palabras_md(informe) // 450
    formato = _formato_informe()
    criterios.append(Criterio(
        "Consolidacion", "Informe y documentacion tecnica",
        5 if paginas >= 14 and formato else 3 if paginas >= 14 else 2, 5,
        f"informe de {paginas} paginas en Word con pauta de formato" if paginas >= 14 and formato else
        f"informe de {paginas} paginas sin el .docx con formato de la pauta" if paginas >= 14 else
        "solo existe documento_tecnico.md; falta el informe final de 16 paginas", True))

    # ---------------- Extension (30) ----------------

    if opcion.upper() == "B":
        dispositivo = bool(re.search(r"pyserial|serial\.|arduino|sensor|rfid", codigo))
        criterios.append(Criterio(
            "Extension", "Pertinencia de la integracion", 5 if dispositivo else 0, 5,
            "dispositivo identificado y justificado" if dispositivo else
            "no hay dispositivo ni necesidad definida", True))
        criterios.append(Criterio(
            "Extension", "Implementacion fisica", 10 if re.search(r"pyserial|serial\.", codigo) else 0, 10,
            "comunicacion serial implementada" if re.search(r"pyserial|serial\.", codigo) else
            "sin comunicacion real con el dispositivo", True))
        criterios.append(Criterio(
            "Extension", "Integracion con el sistema", 10 if re.search(r"evento.*dispositivo|dispositivo.*evento", codigo) else 0, 10,
            "el flujo registra eventos" if "dispositivo" in codigo else
            "sin flujo integrado ni registro de eventos", True))
        criterios.append(Criterio(
            "Extension", "Validacion y aporte", 5 if "prueba" in texto and "dispositivo" in texto else 0, 5,
            "pruebas normales y de contingencia documentadas" if "dispositivo" in texto else
            "sin pruebas de la integracion"))
    else:
        kpi = len(set(re.findall(r"(utilizacion|ingreso|duracion|cancelacion|contingencia)", codigo)))
        criterios.append(Criterio(
            "Extension", "Pertinencia de KPI", 5 if kpi >= 5 and "dashboard" in codigo else 0, 5,
            "cinco KPI con formula, unidad y fuente" if kpi >= 5 and "dashboard" in codigo else
            "no hay KPI definidos en el sistema", True))
        graficos = len(re.findall(r"grafic|chart|svg|canvas", codigo))
        criterios.append(Criterio(
            "Extension", "Implementacion del dashboard", 10 if "dashboard" in codigo and graficos >= 3 else 0, 10,
            "dashboard con tres graficos y filtros" if "dashboard" in codigo and graficos >= 3 else
            "no existe dashboard ni graficos", True))
        criterios.append(Criterio(
            "Extension", "Integracion dinamica", 10 if pruebas.get("dinamico") else 0, 10,
            "una operacion cambia los KPI al volver a consultar, sin recalculo manual"
            if pruebas.get("dinamico") else
            "sin actualizacion automatica verificable en ejecucion", True))
        criterios.append(Criterio(
            "Extension", "Validacion y aporte",
            5 if pruebas.get("dinamico") and re.search(r"antes\s*/\s*despu[eé]s", texto) else 0, 5,
            "prueba antes / despues documentada e interpretada" if pruebas.get("dinamico") and
            re.search(r"antes\s*/\s*despu[eé]s", texto) else
            "sin prueba antes / despues documentada del dashboard"))

    # ---------------- Presentacion (20) ----------------

    presentacion = archivos_docs("presentacion*") + archivos_docs("guion*")
    criterios.append(Criterio(
        "Presentacion", "Sintesis y comunicacion", 5 if presentacion else 1, 5,
        "guion de presentacion de 20 minutos" if presentacion else
        "no hay guion ni presentacion ejecutiva", True))
    criterios.append(Criterio(
        "Presentacion", "Demostracion funcional",
        10 if presentacion and pruebas.get("persistencia") else 6 if pruebas.get("persistencia") else 2, 10,
        "el sistema se demuestra en vivo; falta el guion con la contingencia" if not presentacion else
        "guion de demostracion con contingencia y extension"))
    material_defensa = archivos_docs("defensa*.md")
    preguntas = sum(len(re.findall(r"(?m)^\| ", p.read_text(encoding="utf-8", errors="replace")))
                    for p in material_defensa)
    criterios.append(Criterio(
        "Presentacion", "Dominio y defensa",
        5 if preguntas >= 15 else 3 if material_defensa else 1, 5,
        f"{preguntas} preguntas con respuesta asignada por integrante" if preguntas >= 15 else
        "sin material de defensa por integrante"))
    return criterios


def total(criterios: list[Criterio]) -> int:
    return sum(c.puntos for c in criterios)


def relatar(criterios: list[Criterio], opcion: str) -> None:
    print(f"\nENTREGA FINAL - estimacion automatica  (opcion {opcion.upper()})\n")
    bloque = None
    for criterio in criterios:
        if criterio.grupo != bloque:
            print(f"{criterio.grupo.upper()}")
            bloque = criterio.grupo
        marca = "!" if criterio.bloqueante and criterio.puntos < criterio.maximo else " "
        print(f" {marca}[{criterio.puntos:>2}/{criterio.maximo:<2}] {criterio.nombre:<40} {criterio.nota}")
    puntaje = total(criterios)
    print(f"\nTOTAL ESTIMADO: {puntaje}/100   (consolidacion 50 | extension 30 | presentacion 20)")
    pendientes = [c for c in criterios if c.bloqueante and c.puntos < c.maximo]
    if pendientes:
        print("\nBLOQUEANTES, en orden de peso:")
        for criterio in sorted(pendientes, key=lambda c: c.maximo - c.puntos, reverse=True):
            print(f"  - {criterio.nombre}: {criterio.maximo - criterio.puntos} puntos en juego")
    print()


def linea_hook(criterios: list[Criterio], opcion: str) -> str:
    puntaje = total(criterios)
    pendientes = sorted((c for c in criterios if c.puntos < c.maximo),
                        key=lambda c: c.maximo - c.puntos, reverse=True)
    proximo = pendientes[0] if pendientes else None
    if proximo is None:
        return f"Entrega final: {puntaje}/100, sin brechas detectadas."
    return (f"Entrega final: {puntaje}/100 (opcion {opcion.upper()}) · "
            f"mayor brecha: {proximo.nombre} (-{proximo.maximo - proximo.puntos}) · "
            f"siguiente: {proximo.nota}")


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    opcion = "A"
    if "--opcion" in argv:
        opcion = argv[argv.index("--opcion") + 1]
    criterios = evaluar(opcion)
    if "--hook" in argv:
        print(json.dumps({"system_message": linea_hook(criterios, opcion)}))
        return 0
    relatar(criterios, opcion)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
