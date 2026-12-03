"""Dashboard operacional y economico: KPI, graficos y reparto de ingresos.

Todo se calcula desde `reservas`, `historial` y `bloqueos` en cada consulta, de
modo que cualquier operacion del sistema se refleja sin reconstruir nada.
"""

from datetime import date, datetime, time, timedelta
from html import escape

from .acciones import clp
from .tarifa import BANDAS, REPARTO, banda, reparto

DIAS_POR_DEFECTO = 30
ORIGENES = (("todos", "Todos"), ("real", "Solo reales"), ("ficticio", "Solo ficticios"))
ESTADOS = {
    "confirmada": "Confirmada",
    "reubicada": "Reubicada",
    "en_curso": "En curso",
    "cerrada": "Finalizada",
    "cancelada": "Cancelada",
    "pendiente": "Pendiente",
    "liberado": "Ofrecida",
    "bloqueado": "Sin oferta",
}
TONOS = {
    "confirmada": "ok",
    "reubicada": "info",
    "en_curso": "info",
    "pendiente": "warn",
    "cancelada": "bad",
    "cerrada": "neutral",
    "liberado": "ok",
    "bloqueado": "neutral",
}


def _pill(valor: str) -> str:
    tono = TONOS.get(valor, "neutral")
    texto = ESTADOS.get(valor, valor)
    return f'<span class="pill pill-{tono}">{escape(texto)}</span>'


def _fecha(texto, por_defecto: date) -> date:
    try:
        return date.fromisoformat(str(texto))
    except (TypeError, ValueError):
        return por_defecto


def ventana(filtros: dict, ahora: datetime) -> tuple[date, date]:
    hasta = _fecha(filtros.get("hasta"), ahora.date())
    desde = _fecha(filtros.get("desde"), hasta - timedelta(days=DIAS_POR_DEFECTO))
    if desde > hasta:
        desde, hasta = hasta, desde
    return desde, hasta


def _rango(desde: date, hasta: date) -> tuple[str, str]:
    inicio = datetime.combine(desde, time.min)
    fin = datetime.combine(hasta + timedelta(days=1), time.min)
    return inicio.isoformat(timespec="minutes"), fin.isoformat(timespec="minutes")


def _condicion(origen: str) -> tuple[str, tuple]:
    return (" AND origen=?", (origen,)) if origen in ("real", "ficticio") else ("", ())


def _horas(texto_inicio: str, texto_fin: str, desde: str, hasta: str) -> float:
    inicio = max(datetime.fromisoformat(texto_inicio), datetime.fromisoformat(desde))
    fin = min(datetime.fromisoformat(texto_fin), datetime.fromisoformat(hasta))
    return max((fin - inicio).total_seconds() / 3600, 0.0)


def _minutos(texto_inicio: str, texto_fin: str) -> int:
    return int(
        (
            datetime.fromisoformat(texto_fin) - datetime.fromisoformat(texto_inicio)
        ).total_seconds()
        // 60
    )


def _tramo_del_dia(inicio: str, fin: str, dia: date) -> tuple[int, int]:
    texto = dia.isoformat()
    desde = 0 if inicio[:10] < texto else int(inicio[11:13]) * 60 + int(inicio[14:16])
    hasta = 1440 if fin[:10] > texto else int(fin[11:13]) * 60 + int(fin[14:16])
    return desde, hasta


def _capacidad_ofrecida(
    con, desde: date, hasta: date, ids: list[int] | None = None
) -> tuple[float, list[float]]:
    """Horas que los propietarios ofrecieron, ya descontados sus bloqueos.

    Usa el horario declarado por cada plaza (24 h si no declaró) y reparte la
    capacidad por hora del día para que la ocupación tenga el mismo denominador.
    """
    if ids is None:
        ids = [
            fila[0]
            for fila in con.execute(
                "SELECT id FROM estacionamientos WHERE tipo='normal' ORDER BY id"
            )
        ]
    por_hora = [0.0] * 24
    if not ids:
        return 0.0, por_hora
    marcas = ",".join("?" * len(ids))
    horarios: dict[int, dict[int, list[tuple[int, int]]]] = {}
    for fila in con.execute(
        f"SELECT parking_id, dia, desde, hasta FROM horarios WHERE parking_id IN ({marcas})",
        ids,
    ):
        horarios.setdefault(fila["parking_id"], {}).setdefault(fila["dia"], []).append(
            (_minutos_hhmm(fila["desde"]), _minutos_hhmm(fila["hasta"]))
        )
    inicio_txt, fin_txt = _rango(desde, hasta)
    bloqueos: dict[int, list[tuple[str, str]]] = {}
    for fila in con.execute(
        f"SELECT parking_id, inicio, fin FROM bloqueos WHERE parking_id IN ({marcas})"
        " AND inicio<? AND fin>?",
        (*ids, fin_txt, inicio_txt),
    ):
        bloqueos.setdefault(fila["parking_id"], []).append(
            (fila["inicio"], fila["fin"])
        )
    total = 0.0
    dia = desde
    while dia <= hasta:
        for plaza in ids:
            tramos = horarios.get(plaza)
            del_dia = (
                tramos.get(dia.weekday(), []) if tramos is not None else [(0, 1440)]
            )
            for a, b in del_dia:
                libres = [(a, b)]
                for bi, bf in bloqueos.get(plaza, []):
                    x, y = _tramo_del_dia(bi, bf, dia)
                    siguientes = []
                    for c, d in libres:
                        if y <= c or x >= d:
                            siguientes.append((c, d))
                            continue
                        if c < x:
                            siguientes.append((c, x))
                        if y < d:
                            siguientes.append((y, d))
                    libres = siguientes
                for c, d in libres:
                    if d <= c:
                        continue
                    horas = (d - c) / 60
                    total += horas
                    for hora in range(c // 60, min(24, (d + 59) // 60)):
                        inicio_hora = max(c, hora * 60)
                        fin_hora = min(d, (hora + 1) * 60)
                        if fin_hora > inicio_hora:
                            por_hora[hora] += (fin_hora - inicio_hora) / 60
        dia += timedelta(days=1)
    return total, por_hora


def kpis(
    con, desde: date, hasta: date, origen: str = "todos", ahora: datetime | None = None
) -> list[dict]:
    """Los cinco indicadores del periodo con formula, unidad y fuente."""
    ahora = ahora or datetime.now()
    inicio, fin = _rango(desde, hasta)
    cond, params = _condicion(origen)
    reservas = con.execute(
        "SELECT estado, inicio, fin, monto FROM reservas"
        f" WHERE inicio>=? AND inicio<?{cond}",
        (inicio, fin, *params),
    ).fetchall()
    activas = [r for r in reservas if r["estado"] != "cancelada"]
    canceladas = len(reservas) - len(activas)
    minutos_vendidos = sum(_minutos(r["inicio"], r["fin"]) for r in activas)
    ingresos = sum(r["monto"] for r in activas)

    ofrecidas, _ = _capacidad_ofrecida(con, desde, hasta)
    vendidas = minutos_vendidos / 60

    cerradas = [r for r in activas if r["estado"] == "cerrada"]
    duracion = (
        (sum(_minutos(r["inicio"], r["fin"]) for r in cerradas) / len(cerradas))
        if cerradas
        else 0
    )

    eventos = con.execute(
        f"SELECT evento, detalle FROM historial WHERE ts>=? AND ts<?{cond}",
        (inicio, fin, *params),
    ).fetchall()
    contingencias = sum(
        1
        for e in eventos
        if e["evento"] in ("reubicada", "vuelvo_ahora", "no_presentacion")
        or (e["evento"] == "cancelada" and "sin comodin" in (e["detalle"] or ""))
    )
    total = len(reservas)

    return [
        {
            "nombre": "Utilización de la capacidad ofrecida",
            "valor": f"{vendidas / ofrecidas * 100:.1f}" if ofrecidas else "0,0",
            "unidad": "%",
            "formula": "horas vendidas / horas ofrecidas x 100",
            "fuente": "reservas + bloqueos + estacionamientos",
            "detalle": f"{vendidas:.1f} h vendidas de {ofrecidas:.1f} h ofrecidas",
        },
        {
            "nombre": "Ingresos del periodo",
            "valor": clp(ingresos),
            "unidad": "CLP",
            "formula": "suma de monto de reservas no canceladas",
            "fuente": "reservas.monto",
            "detalle": f"{len(activas)} reservas cobradas",
        },
        {
            "nombre": "Duración promedio de estadía",
            "valor": f"{duracion:.0f}",
            "unidad": "min",
            "formula": "suma de minutos / reservas cerradas",
            "fuente": "reservas.inicio y reservas.fin",
            "detalle": f"{len(cerradas)} reservas cerradas",
        },
        {
            "nombre": "Tasa de cancelación",
            "valor": f"{canceladas / total * 100:.1f}" if total else "0,0",
            "unidad": "%",
            "formula": "canceladas / reservas del periodo x 100",
            "fuente": "reservas.estado",
            "detalle": f"{canceladas} de {total} reservas",
        },
        {
            "nombre": "Frecuencia de contingencias",
            "valor": f"{contingencias / total * 100:.1f}" if total else "0,0",
            "unidad": "por 100 reservas",
            "formula": "(reubicaciones + cancelaciones sin comodín + no presentaciones) / reservas x 100",
            "fuente": "historial.evento",
            "detalle": f"{contingencias} eventos de {total} reservas",
        },
    ]


def series(con, desde: date, hasta: date, origen: str = "todos") -> dict:
    """Datos de los tres graficos: ingresos por dia, reservas por banda y uso por hora."""
    inicio, fin = _rango(desde, hasta)
    cond, params = _condicion(origen)
    reservas = con.execute(
        "SELECT estado, inicio, fin, monto FROM reservas"
        f" WHERE inicio>=? AND inicio<?{cond}",
        (inicio, fin, *params),
    ).fetchall()
    activas = [r for r in reservas if r["estado"] != "cancelada"]

    dias = []
    cursor = desde
    while cursor <= hasta:
        clave = cursor.isoformat()
        total = sum(r["monto"] for r in activas if r["inicio"][:10] == clave)
        dias.append((cursor.strftime("%d-%m"), total))
        cursor += timedelta(days=1)

    bandas = []
    for nombre, _, _, _ in BANDAS:
        cantidad = sum(
            1 for r in activas if banda(datetime.fromisoformat(r["inicio"])) == nombre
        )
        bandas.append((nombre, cantidad))

    _, capacidad_hora = _capacidad_ofrecida(con, desde, hasta)
    horas = []
    for hora in range(6, 24):
        ocupado = 0.0
        for r in activas:
            tramo_inicio = datetime.fromisoformat(r["inicio"])
            tramo_fin = datetime.fromisoformat(r["fin"])
            dia = tramo_inicio.date()
            borde_inicio = datetime.combine(dia, time(hora))
            borde_fin = borde_inicio + timedelta(hours=1)
            ocupado += max(
                (
                    min(tramo_fin, borde_fin) - max(tramo_inicio, borde_inicio)
                ).total_seconds(),
                0,
            )
        base = capacidad_hora[hora]
        horas.append(
            (f"{hora:02d}", round(ocupado / 3600 / base * 100, 1) if base else 0.0)
        )
    return {"dias": dias, "bandas": bandas, "horas": horas}


def _etiqueta_eje(valor: float, sufijo: str) -> str:
    if sufijo.strip() == "CLP":
        return clp(int(valor))
    return f"{valor:,.0f}".replace(",", ".") + sufijo


def _svg_barras(datos: list[tuple[str, float]], sufijo: str = "") -> str:
    if not datos or max(valor for _, valor in datos) <= 0:
        return '<p class="muted">Sin datos en el periodo.</p>'
    ancho, alto, margen = 620, 190, 64
    tope = max(valor for _, valor in datos)
    paso = (ancho - margen - 8) / len(datos)
    partes = []
    for indice, (etiqueta, valor) in enumerate(datos):
        altura = (alto - 2 * margen) * valor / tope
        x = margen + indice * paso
        y = alto - margen - altura
        partes.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(paso - 4, 2):.1f}" height="{max(altura, 0):.1f}"'
            f' rx="2"><title>{escape(etiqueta)}: {valor:g}{sufijo}</title></rect>'
        )
    saltos = max(len(datos) // 7, 1)
    etiquetas = "".join(
        f'<text x="{margen + i * paso + paso / 2:.1f}" y="{alto - margen + 14}" text-anchor="middle">'
        f"{escape(etiqueta)}</text>"
        for i, (etiqueta, _) in enumerate(datos)
        if i % saltos == 0
    )
    return (
        f'<svg viewBox="0 0 {ancho} {alto}" role="img"'
        f' aria-label="Gráfico de barras: máximo {tope:g}{sufijo}">'
        f'<line x1="{margen}" y1="{alto - margen}" x2="{ancho - 8}" y2="{alto - margen}" class="eje"/>'
        f'<text x="{margen - 4}" y="{margen}" text-anchor="end">{_etiqueta_eje(tope, sufijo)}</text>'
        f'<text x="{margen - 4}" y="{alto - margen}" text-anchor="end">0</text>'
        f"{''.join(partes)}{etiquetas}</svg>"
    )


def _svg_linea(datos: list[tuple[str, float]]) -> str:
    if not datos or max(valor for _, valor in datos) <= 0:
        return '<p class="muted">Sin datos en el periodo.</p>'
    ancho, alto, margen = 620, 190, 34
    tope = max(max(valor for _, valor in datos), 1)
    paso = (ancho - margen - 8) / max(len(datos) - 1, 1)
    puntos = " ".join(
        f"{margen + i * paso:.1f},{alto - margen - (alto - 2 * margen) * valor / tope:.1f}"
        for i, (_, valor) in enumerate(datos)
    )
    marcas = "".join(
        f'<circle cx="{margen + i * paso:.1f}" cy="{alto - margen - (alto - 2 * margen) * valor / tope:.1f}"'
        f' r="2.5"><title>{escape(etiqueta)}:00 · {valor:g}%</title></circle>'
        for i, (etiqueta, valor) in enumerate(datos)
    )
    etiquetas = "".join(
        f'<text x="{margen + i * paso:.1f}" y="{alto - margen + 14}" text-anchor="middle">'
        f"{escape(etiqueta)}</text>"
        for i, (etiqueta, _) in enumerate(datos)
        if i % 3 == 0
    )
    return (
        f'<svg viewBox="0 0 {ancho} {alto}" role="img"'
        f' aria-label="Gráfico de línea: ocupación por hora, máximo {tope:g}%">'
        f'<line x1="{margen}" y1="{alto - margen}" x2="{ancho - 8}" y2="{alto - margen}" class="eje"/>'
        f'<text x="{margen - 4}" y="{margen}" text-anchor="end">{tope:,.0f}%</text>'
        f'<polyline points="{puntos}" fill="none" stroke="currentColor" stroke-width="2"/>'
        f"{marcas}{etiquetas}</svg>"
    )


def _tabla_datos(datos: list[tuple[str, float]], columna: str, sufijo: str = "") -> str:
    if not datos or max(valor for _, valor in datos) <= 0:
        return ""
    filas = "".join(
        f'<tr><td data-label="Periodo">{escape(etiqueta)}</td>'
        f'<td class="num" data-label="{escape(columna)}">{valor:g}{sufijo}</td></tr>'
        for etiqueta, valor in datos
    )
    return (
        f'<details><summary>Ver datos</summary><div class="tabla">'
        f'<table><thead><tr><th scope="col">Periodo</th><th scope="col">{escape(columna)}</th></tr></thead>'
        f"<tbody>{filas}</tbody></table></div></details>"
    )


DIAS_VENTANA = (7, 30, 90)


def _ventana_propietario(filtros: dict, ahora: datetime) -> tuple[date, date]:
    try:
        dias = int(filtros.get("dias", "30"))
    except (TypeError, ValueError):
        dias = 30
    if dias not in DIAS_VENTANA:
        dias = 30
    hasta = ahora.date()
    return hasta - timedelta(days=dias - 1), hasta


def _minutos_hhmm(texto: str) -> int:
    return int(texto[:2]) * 60 + int(texto[3:5])


def _plazas_de(con, propietario_id: int) -> list[int]:
    return [
        fila[0]
        for fila in con.execute(
            "SELECT id FROM estacionamientos WHERE propietario_id=? AND tipo='normal' ORDER BY id",
            (propietario_id,),
        )
    ]


def _filtrar_plaza(plaza, ids: list[int]) -> list[int]:
    try:
        numero = int(plaza)
    except (TypeError, ValueError):
        return ids
    return [numero] if numero in ids else ids


def kpis_propietario(
    con,
    propietario_id: int,
    desde: date,
    hasta: date,
    plaza=None,
    ahora: datetime | None = None,
) -> list[dict]:
    """Cinco indicadores de la operacion del propietario en el periodo."""
    ahora = ahora or datetime.now()
    ids = _filtrar_plaza(plaza, _plazas_de(con, propietario_id))
    vacio = [
        {
            "nombre": nombre,
            "valor": "0",
            "unidad": unidad,
            "formula": formula,
            "fuente": fuente,
            "detalle": "sin plazas vinculadas",
        }
        for nombre, unidad, formula, fuente in (
            (
                "Ingresos del periodo",
                "CLP",
                "suma de montos no cancelados",
                "reservas.monto",
            ),
            (
                "Reservas recibidas",
                "reservas",
                "conteo de reservas no canceladas",
                "reservas.estado",
            ),
            (
                "Horas vendidas",
                "h",
                "horas de reservas no canceladas",
                "reservas.inicio/fin",
            ),
            (
                "Utilización de tu oferta",
                "%",
                "horas vendidas / horas ofrecidas x 100",
                "horarios + reservas",
            ),
            (
                "Cancelaciones y ausencias",
                "casos",
                "canceladas + no presentaciones",
                "reservas + historial",
            ),
        )
    ]
    if not ids:
        return vacio
    marcas = ",".join("?" * len(ids))
    inicio, fin = _rango(desde, hasta)
    filas = con.execute(
        f"SELECT estado, inicio, fin, monto FROM reservas WHERE parking_id IN ({marcas})"
        " AND origen='real' AND inicio>=? AND inicio<?",
        (*ids, inicio, fin),
    ).fetchall()
    activas = [f for f in filas if f["estado"] != "cancelada"]
    canceladas = len(filas) - len(activas)
    ingresos = sum(f["monto"] for f in activas)
    horas = sum(_horas(f["inicio"], f["fin"], inicio, fin) for f in activas)

    ofrecidas, _ = _capacidad_ofrecida(con, desde, hasta, ids)
    utilizacion = horas / ofrecidas * 100 if ofrecidas else 0.0
    ausencias = con.execute(
        f"SELECT COUNT(*) FROM historial WHERE evento='no_presentacion' AND parking_id IN ({marcas})"
        " AND origen='real' AND ts>=? AND ts<?",
        (*ids, inicio, fin),
    ).fetchone()[0]
    contingencias = canceladas + ausencias

    return [
        {
            "nombre": "Ingresos del periodo",
            "valor": clp(ingresos),
            "unidad": "CLP",
            "formula": "suma de montos no cancelados",
            "fuente": "reservas.monto",
            "detalle": (
                f"tu {dict(REPARTO)['Propietario']}%: "
                f"{clp(round(ingresos * dict(REPARTO)['Propietario'] / 100))}"
            ),
        },
        {
            "nombre": "Reservas recibidas",
            "valor": str(len(activas)),
            "unidad": "reservas",
            "formula": "conteo de reservas no canceladas",
            "fuente": "reservas.estado",
            "detalle": f"{canceladas} canceladas en el periodo",
        },
        {
            "nombre": "Horas vendidas",
            "valor": f"{horas:,.1f}".replace(",", "."),
            "unidad": "h",
            "formula": "horas de reservas no canceladas",
            "fuente": "reservas.inicio/fin",
            "detalle": f"{ofrecidas:,.0f} h ofrecidas".replace(",", "."),
        },
        {
            "nombre": "Utilización de tu oferta",
            "valor": f"{utilizacion:.1f}",
            "unidad": "%",
            "formula": "horas vendidas / horas ofrecidas x 100",
            "fuente": "horarios + reservas",
            "detalle": "sobre la ventana que declaraste",
        },
        {
            "nombre": "Cancelaciones y ausencias",
            "valor": str(contingencias),
            "unidad": "casos",
            "formula": "canceladas + no presentaciones",
            "fuente": "reservas + historial",
            "detalle": f"{canceladas} canceladas, {ausencias} sin llegada",
        },
    ]


def series_propietario(
    con, propietario_id: int, desde: date, hasta: date, plaza=None
) -> dict:
    """Dos graficos: ingresos por semana y reservas por banda."""
    ids = _filtrar_plaza(plaza, _plazas_de(con, propietario_id))
    if not ids:
        return {"semanas": [], "bandas": []}
    marcas = ",".join("?" * len(ids))
    inicio, fin = _rango(desde, hasta)
    filas = con.execute(
        f"SELECT estado, inicio, monto FROM reservas WHERE parking_id IN ({marcas})"
        " AND origen='real' AND inicio>=? AND inicio<?",
        (*ids, inicio, fin),
    ).fetchall()
    activas = [f for f in filas if f["estado"] != "cancelada"]

    semanas = []
    cursor = desde
    while cursor <= hasta:
        tope = min(cursor + timedelta(days=6), hasta)
        total = 0
        for f in activas:
            fecha = date.fromisoformat(f["inicio"][:10])
            if cursor <= fecha <= tope:
                total += f["monto"]
        semanas.append((f"{cursor:%d-%m}", total))
        cursor = tope + timedelta(days=1)
    bandas = [
        (
            nombre,
            sum(
                1
                for f in activas
                if banda(datetime.fromisoformat(f["inicio"])) == nombre
            ),
        )
        for nombre, _, _, _ in BANDAS
    ]
    return {"semanas": semanas, "bandas": bandas}


def html_propietario(con, propietario_id: int, ahora: datetime, filtros: dict) -> str:
    """Bloque del dashboard del propietario, listo para insertar en su pagina."""
    desde, hasta = _ventana_propietario(filtros, ahora)
    ids = _plazas_de(con, propietario_id)
    elegidas = _filtrar_plaza(filtros.get("plaza"), ids)
    indicadores = kpis_propietario(
        con, propietario_id, desde, hasta, filtros.get("plaza"), ahora
    )
    datos = series_propietario(con, propietario_id, desde, hasta, filtros.get("plaza"))
    marcas = ",".join("?" * len(elegidas)) if elegidas else "NULL"

    fichas = "".join(
        f'<article class="kpi"><h3>{escape(k["nombre"])}</h3>'
        f'<p class="cifra">{escape(str(k["valor"]))}<small>{escape(k["unidad"])}</small></p>'
        f'<p class="muted">{escape(k["detalle"])}</p>'
        f'<details class="kpi-detalle"><summary>Fórmula y fuente</summary>'
        f"<dl><dt>Fórmula</dt><dd>{escape(k['formula'])}</dd>"
        f"<dt>Fuente</dt><dd>{escape(k['fuente'])}</dd></dl></details></article>"
        for k in indicadores
    )

    opciones = "".join(
        f'<option value="{numero}"{" selected" if numero in elegidas and len(elegidas) == 1 else ""}>'
        f"Plaza #{numero}</option>"
        for numero in ids
    )
    opciones_dias = "".join(
        f'<option value="{dias}"{" selected" if (hasta - desde).days + 1 == dias else ""}>{dias} días</option>'
        for dias in DIAS_VENTANA
    )

    proximas = (
        con.execute(
            f"SELECT inicio, parking_id, estado, monto FROM reservas WHERE parking_id IN ({marcas})"
            " AND origen='real' AND estado IN ('confirmada','reubicada') AND fin>?"
            " ORDER BY inicio LIMIT 6",
            (*elegidas, ahora.isoformat(timespec="minutes")),
        ).fetchall()
        if elegidas
        else []
    )
    filas_proximas = "".join(
        f'<tr><td data-label="Inicio">{escape(f["inicio"][:16].replace("T", " "))}</td>'
        f'<td data-label="Plaza">Plaza #{f["parking_id"]}</td>'
        f'<td data-label="Estado">{_pill(f["estado"])}</td>'
        f'<td class="num" data-label="Monto">{clp(f["monto"])}</td></tr>'
        for f in proximas
    )
    tabla_proximas = (
        '<div class="tabla"><table><thead><tr><th scope="col">Inicio</th><th scope="col">Plaza</th>'
        '<th scope="col">Estado</th><th scope="col">Monto</th></tr></thead>'
        f"<tbody>{filas_proximas}</tbody></table></div>"
        if proximas
        else '<p class="muted">Sin reservas próximas.</p>'
    )

    inicio_txt, fin_txt = _rango(desde, hasta)
    bruto = (
        con.execute(
            f"SELECT COALESCE(SUM(monto),0) FROM reservas WHERE parking_id IN ({marcas})"
            " AND origen='real' AND estado<>'cancelada' AND inicio>=? AND inicio<?",
            (*elegidas, inicio_txt, fin_txt),
        ).fetchone()[0]
        if elegidas
        else 0
    )
    parte_pct = dict(REPARTO)["Propietario"]
    parte = round(bruto * parte_pct / 100)
    filas_plazas = []
    for numero in ids:
        fila = con.execute(
            "SELECT COALESCE(NULLIF(nombre,''), 'Plaza ' || id), COALESCE(ubicacion,''), estado"
            " FROM estacionamientos WHERE id=?",
            (numero,),
        ).fetchone()
        tramos = con.execute(
            "SELECT desde, hasta FROM horarios WHERE parking_id=? AND dia=? ORDER BY desde",
            (numero, ahora.weekday()),
        ).fetchall()
        ventana = ", ".join(f"{t['desde']}–{t['hasta']}" for t in tramos) or "24 h"
        ingresos = con.execute(
            "SELECT COALESCE(SUM(monto),0) FROM reservas"
            " WHERE parking_id=? AND origen='real' AND estado<>'cancelada'"
            " AND inicio>=? AND inicio<?",
            (numero, inicio_txt, fin_txt),
        ).fetchone()[0]
        cantidad = con.execute(
            "SELECT COUNT(*) FROM reservas"
            " WHERE parking_id=? AND origen='real' AND estado<>'cancelada'"
            " AND inicio>=? AND inicio<?",
            (numero, inicio_txt, fin_txt),
        ).fetchone()[0]
        filas_plazas.append(
            f'<tr><td data-label="Plaza">#{numero} · {escape(fila[0])}</td>'
            f'<td data-label="Ubicación">{escape(fila[1] or "—")}</td>'
            f'<td data-label="Estado">{_pill(fila[2])}</td>'
            f'<td data-label="Ventana de hoy">{escape(ventana)}</td>'
            f'<td class="num" data-label="Reservas">{cantidad}</td>'
            f'<td class="num" data-label="Ingresos">{clp(ingresos)}</td></tr>'
        )

    tabla_plazas = (
        '<div class="tabla"><table><thead><tr><th scope="col">Plaza</th>'
        '<th scope="col">Ubicación</th><th scope="col">Estado</th>'
        '<th scope="col">Ventana de hoy</th><th scope="col">Reservas</th>'
        '<th scope="col">Ingresos</th></tr></thead>'
        f"<tbody>{''.join(filas_plazas)}</tbody></table></div>"
        if filas_plazas
        else '<p class="muted sin-datos">Administración aún no te vincula una plaza.</p>'
    )
    bloqueos = (
        con.execute(
            f"SELECT parking_id, inicio, fin, COALESCE(motivo,'') FROM bloqueos"
            f" WHERE parking_id IN ({marcas}) AND fin>? ORDER BY inicio",
            (*elegidas, ahora.isoformat(timespec="minutes")),
        ).fetchall()
        if elegidas
        else []
    )
    filas_bloqueos = "".join(
        f'<tr><td data-label="Plaza">Plaza #{b["parking_id"]}</td>'
        f'<td data-label="Inicio">{escape(b["inicio"][:16].replace("T", " "))}</td>'
        f'<td data-label="Fin">{escape(b["fin"][:16].replace("T", " "))}</td>'
        f'<td data-label="Motivo">{escape(b["motivo"] or "—")}</td></tr>'
        for b in bloqueos
    )
    tabla_bloqueos = (
        '<div class="tabla"><table><thead><tr><th scope="col">Plaza</th><th scope="col">Inicio</th>'
        '<th scope="col">Fin</th><th scope="col">Motivo</th></tr></thead>'
        f"<tbody>{filas_bloqueos}</tbody></table></div>"
        if bloqueos
        else '<p class="muted">Sin bloqueos vigentes.</p>'
    )

    avisos = []
    if not ids:
        avisos.append("Administración aún no te vincula una plaza.")
    sin_oferta = [
        n
        for n in ids
        if con.execute(
            "SELECT estado FROM estacionamientos WHERE id=?", (n,)
        ).fetchone()[0]
        != "liberado"
    ]
    if sin_oferta:
        avisos.append(
            "Plaza sin oferta: "
            + ", ".join(f"#{n}" for n in sin_oferta)
            + ". No recibe reservas nuevas."
        )
    if (
        ids
        and not con.execute(
            f"SELECT 1 FROM horarios WHERE parking_id IN ({marcas}) LIMIT 1",
            tuple(elegidas),
        ).fetchone()
    ):
        avisos.append("Sin horario declarado: tus plazas se ofrecen las 24 horas.")

    lista_avisos = "".join(f'<p class="muted">· {escape(a)}</p>' for a in avisos)

    return f"""<section class="card">
<h2>Tu operación en el periodo</h2>
<p class="muted">Del {desde:%d-%m-%Y} al {hasta:%d-%m-%Y} · {len(elegidas)} plaza(s)</p>
<form method="get" action="/dashboard" class="filtros" aria-label="Filtros de tu dashboard">
<label for="dias">Periodo</label><select id="dias" name="dias">{opciones_dias}</select>
<label for="plaza">Plaza</label><select id="plaza" name="plaza"><option value="">Todas</option>{opciones}</select>
<button>Actualizar</button></form>
{lista_avisos}
<p class="aviso-ayuda"><strong>Tu parte ({parte_pct}%): {clp(parte)}</strong> sobre {clp(bruto)} brutos del periodo. El reparto completo se calcula en Administración.</p>
<div class="kpis">{fichas}</div></section>
<section class="card"><h2>Ingresos por semana</h2>
<figure class="grafico">{_svg_barras(datos["semanas"], " CLP")}
<figcaption>Monto cobrado en tus plazas, agrupado por semana del periodo.</figcaption></figure>
{_tabla_datos(datos["semanas"], "Ingreso (CLP)")}</section>
<section class="card"><h2>Reservas por banda horaria</h2>
<figure class="grafico">{_svg_barras(datos["bandas"])}<figcaption>Cuando se reserva tu plaza: banda
de inicio de cada reserva.</figcaption></figure>
{_tabla_datos(datos["bandas"], "Reservas")}</section>
<section class="card"><h2>Próximas reservas</h2>{tabla_proximas}</section>
<section class="card"><h2>Tus plazas</h2>{tabla_plazas}</section>
<section class="card"><h2>Bloqueos vigentes</h2>{tabla_bloqueos}</section>"""


def html(con, ahora: datetime, filtros: dict) -> str:
    """Bloque completo del dashboard, listo para insertar en la pagina."""
    desde, hasta = ventana(filtros, ahora)
    origen = filtros.get("origen", "todos")
    if origen not in dict(ORIGENES):
        origen = "todos"
    indicadores = kpis(con, desde, hasta, origen, ahora)
    datos = series(con, desde, hasta, origen)
    cond, params = _condicion(origen)
    bruto = sum(
        fila["monto"]
        for fila in con.execute(
            "SELECT monto FROM reservas WHERE estado<>'cancelada' AND inicio>=? AND inicio<?"
            + cond,
            (*_rango(desde, hasta), *params),
        ).fetchall()
    )
    partes = reparto(bruto)

    opciones = "".join(
        f'<option value="{clave}"{" selected" if clave == origen else ""}>{escape(texto)}</option>'
        for clave, texto in ORIGENES
    )
    fichas = "".join(
        f'<article class="kpi"><h3>{escape(k["nombre"])}</h3>'
        f'<p class="cifra">{escape(str(k["valor"]))}<small>{escape(k["unidad"])}</small></p>'
        f'<p class="muted">{escape(k["detalle"])}</p>'
        f'<details class="kpi-detalle"><summary>Fórmula y fuente</summary>'
        f"<dl><dt>Fórmula</dt><dd>{escape(k['formula'])}</dd>"
        f"<dt>Fuente</dt><dd>{escape(k['fuente'])}</dd></dl></details></article>"
        for k in indicadores
    )
    reparto_html = "".join(
        f'<tr><td data-label="Beneficiario">{escape(nombre)}</td>'
        f'<td class="num" data-label="Participación">{parte}%</td>'
        f'<td class="num" data-label="Monto">{clp(partes[nombre])}</td></tr>'
        for nombre, parte in REPARTO
    )
    ficticias = con.execute(
        "SELECT COUNT(*) FROM reservas WHERE origen='ficticio' AND inicio>=? AND inicio<?",
        _rango(desde, hasta),
    ).fetchone()[0]

    aviso_ficticio = (
        f'<p class="aviso-ficticio">Historial ficticio de demostracion: {ficticias} reservas '
        f"generadas para probar el dashboard. No son observaciones reales del caso.</p>"
        if ficticias
        else ""
    )

    return f"""<section class="card">
<h2>Indicadores del periodo</h2>
<p class="muted">Del {desde:%d-%m-%Y} al {hasta:%d-%m-%Y} · origen: {escape(dict(ORIGENES)[origen])}</p>
{aviso_ficticio}
<form method="get" action="/dashboard" class="filtros" aria-label="Filtros del dashboard">
<label for="desde">Desde</label><input id="desde" name="desde" type="date" value="{desde.isoformat()}">
<label for="hasta">Hasta</label><input id="hasta" name="hasta" type="date" value="{hasta.isoformat()}">
<label for="origen">Datos</label><select id="origen" name="origen">{opciones}</select>
<button>Actualizar</button></form>
<div class="kpis">{fichas}</div></section>
<section class="card"><h2>Ingresos por día</h2>
<figure class="grafico">{_svg_barras(datos["dias"], " CLP")}
<figcaption>Monto cobrado por día del periodo, en pesos.</figcaption></figure>
{_tabla_datos(datos["dias"], "Ingreso (CLP)")}</section>
<section class="card"><h2>Reservas por banda horaria</h2>
<figure class="grafico">{_svg_barras(datos["bandas"])}<figcaption>Reservas que comienzan en cada
banda de la politica de precios.</figcaption></figure>
{_tabla_datos(datos["bandas"], "Reservas")}</section>
<section class="card"><h2>Ocupación por hora del día</h2>
<figure class="grafico">{_svg_linea(datos["horas"])}<figcaption>Porcentaje de plazas ocupadas en
cada hora, sobre la capacidad ofrecida del periodo.</figcaption></figure>
{_tabla_datos(datos["horas"], "Ocupación (%)", "%")}</section>
<section class="card"><h2>Reparto de ingresos</h2>
<div class="tabla"><table><thead><tr><th scope="col">Beneficiario</th>
<th scope="col">Participación</th><th scope="col">Monto del periodo</th></tr></thead>
<tbody>{reparto_html}<tr><td data-label="Beneficiario"><strong>Total</strong></td>
<td class="num" data-label="Participación">100%</td>
<td class="num" data-label="Monto"><strong>{clp(bruto)}</strong></td></tr></tbody></table></div>
<p class="muted">Política 70/15/15 declarada en el análisis económico. Se aplica sobre
{clp(bruto)} de reservas no canceladas del periodo.</p></section>"""
