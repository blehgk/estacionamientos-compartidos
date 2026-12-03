"""Acciones y consultas de cada panel autenticado."""
from . import tarifa
from .acceso import emitir_acceso
from .db import resolver_solicitud
from .ficticio import generar
from .acciones import clp, leer_fecha, leer_id
from .modelos import Periodo, ReglaError
from .servicios import Sistema

TITULOS = {"cliente": "Usuario", "propietario": "Propietario", "admin": "Administrador"}
DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")


def _corto(iso: str) -> str:
    return f"{iso[8:10]}-{iso[5:7]} {iso[11:16]}"


def _plaza(f) -> str:
    lugar = f" · {f[5]}" if f[5] else ""
    return f"#{f[0]} · {f[4]}{lugar} · {f[3]}"
PAGINAS = {
    "cliente": (
        ("reservar", "Reservar"),
        ("reservas", "Mis reservas"),
        ("actividad", "Mi actividad"),
    ),
    "propietario": (
        ("plazas", "Mis plazas"),
        ("bloqueos", "Bloqueos"),
        ("actividad", "Actividad"),
        ("dashboard", "Dashboard"),
    ),
    "admin": (
        ("reservas", "Reservas"),
        ("plazas", "Plazas"),
        ("cuentas", "Cuentas y accesos"),
        ("dashboard", "Dashboard"),
    ),
}
DESCRIPCIONES = {
    "cliente": {
        "reservar": "Solicita una plaza de 1 a 2 horas: se asigna sola a la de mejor ajuste.",
        "reservas": "Revisa el estado y el monto de tus reservas, y cancela con su crédito.",
        "actividad": "Movimientos y créditos registrados en tu cuenta.",
    },
    "propietario": {
        "plazas": "Ofrece tus plazas, declara tu horario disponible y revisa su estado.",
        "bloqueos": "Bloquea franjas en que necesitas tu plaza y retira bloqueos puntuales.",
        "actividad": "Reservas en tus plazas, recuperaciones y movimientos registrados.",
        "dashboard": "Tus indicadores: ingresos, reservas, horas vendidas, uso de tu oferta y proximas reservas.",
    },
    "admin": {
        "reservas": "Asigna, reasigna, rechaza y cierra reservas; revisa el historial.",
        "plazas": "Vincula plazas, consulta disponibilidad y revisa los bloqueos.",
        "cuentas": "Crea clientes y propietarios, y emite o restablece sus accesos.",
        "dashboard": "Indicadores del periodo, tres graficos, filtros y reparto de ingresos.",
    },
}
PAGINA_ACCION = {
    "cliente": {
        "reservar": "reservar",
        "prever_cancelacion": "reservas",
        "cancelar": "reservas",
        "registrar_llegada": "reservas",
        "cambiar_plaza": "reservas",
    },
    "propietario": {
        "publicar": "plazas",
        "retirar": "plazas",
        "editar_plaza": "plazas",
        "quitar_horario": "plazas",
        "bloquear": "bloqueos",
        "quitar_bloqueo": "bloqueos",
        "vuelvo_ahora": "actividad",
        "definir_horario": "plazas",
    },
    "admin": {
        "asignar": "reservas",
        "reasignar": "reservas",
        "salida": "reservas",
        "rechazar": "reservas",
        "cancelar_reserva": "reservas",
        "crear_plaza": "plazas",
        "disponibilidad": "plazas",
        "crear_cliente": "cuentas",
        "crear_propietario": "cuentas",
        "emitir_acceso": "cuentas",
        "aprobar_solicitud": "cuentas",
        "rechazar_solicitud": "cuentas",
        "cargar_saldo": "cuentas",
        "generar_ficticio": "dashboard",
        "no_presentacion": "reservas",
    },
}
PRINCIPAL = {
    ("cliente", "reservar"): "reservar",
    ("cliente", "reservas"): "prever_cancelacion",
    ("cliente", "actividad"): None,
    ("propietario", "plazas"): "publicar",
    ("propietario", "bloqueos"): "bloquear",
    ("propietario", "actividad"): "vuelvo_ahora",
    ("propietario", "dashboard"): None,
    ("admin", "reservas"): "asignar",
    ("admin", "plazas"): "crear_plaza",
    ("admin", "cuentas"): "crear_cliente",
    ("admin", "dashboard"): "generar_ficticio",
}
CAMPOS = {
    "inicio": ("Inicio", "datetime-local"), "fin": ("Término", "datetime-local"),
    "plaza": ("Estacionamiento", "select"), "reserva": ("Reserva", "select"),
    "bloqueo": ("Bloqueo", "select"), "propietario": ("Propietario", "select"),
    "nombre": ("Nombre", "text"), "motivo": ("Motivo (opcional)", "text"),
    "cuenta": ("Cuenta", "select"), "solicitud": ("Solicitud de acceso", "select"),
    "plaza_nombre": ("Nombre de la plaza", "text"), "plaza_ubicacion": ("Ubicación", "text"),
    "dias": ("Días de historial ficticio", "number"),
    "monto": ("Monto a cargar (CLP)", "number"),
    "dias": ("Días de la semana", "dias"),
    "desde": ("Disponible desde", "time"),
    "hasta": ("Disponible hasta", "time"),
}
OPCIONES = {
    "cliente": {
        "reservar": ("Solicitar reserva", ("inicio", "fin")),
        "prever_cancelacion": ("Cancelar reserva", ("reserva",)),
        "registrar_llegada": ("Registrar llegada", ("reserva",)),
        "cambiar_plaza": ("Cambiar de plaza (mejor ajuste)", ("reserva",)),
    },
    "propietario": {
        "publicar": ("Ofrecer plaza", ("plaza",)),
        "retirar": ("Retirar oferta", ("plaza",)),
        "editar_plaza": ("Editar datos de la plaza", ("plaza", "plaza_nombre", "plaza_ubicacion")),
        "bloquear": ("Bloquear por horario", ("plaza", "inicio", "fin", "motivo")),
        "quitar_bloqueo": ("Retirar un bloqueo", ("bloqueo",)),
        "vuelvo_ahora": ("Vuelvo ahora", ("plaza",)),
        "definir_horario": ("Definir horario disponible", ("plaza", "dias", "desde", "hasta")),
        "quitar_horario": ("Quitar horario de uno o varios dias", ("plaza", "dias")),
    },
    "admin": {
        "asignar": ("Asignar", ("reserva", "plaza")),
        "reasignar": ("Reasignar", ("reserva", "plaza")),
        "salida": ("Registrar salida", ("reserva",)),
        "crear_cliente": ("Crear cliente", ("nombre",)),
        "crear_propietario": ("Crear propietario", ("nombre",)),
        "crear_plaza": ("Vincular nueva plaza", ("propietario", "plaza_nombre", "plaza_ubicacion")),
        "rechazar": ("Rechazar solicitud", ("reserva",)),
        "cancelar_reserva": ("Cancelar reserva", ("reserva",)),
        "disponibilidad": ("Consultar disponibilidad", ("inicio", "fin")),
        "emitir_acceso": ("Emitir o restablecer acceso", ("cuenta",)),
        "aprobar_solicitud": ("Aprobar solicitud", ("solicitud",)),
        "rechazar_solicitud": ("Rechazar solicitud", ("solicitud",)),
        "generar_ficticio": ("Generar historial ficticio", ("dias",)),
        "cargar_saldo": ("Cargar saldo al cliente", ("cuenta", "monto")),
        "no_presentacion": ("Registrar no presentación", ("reserva",)),
    },
}
ACCIONES_SIN_HORA = {"crear_cliente", "crear_propietario", "emitir_acceso",
                     "aprobar_solicitud", "rechazar_solicitud", "generar_ficticio"}
CONFIRMAR = {
    ("admin", "emitir_acceso"): (
        "¿Restablecer el acceso de la cuenta seleccionada? "
        "La clave anterior dejará de funcionar y se cerrarán sus sesiones."
    ),
    ("admin", "aprobar_solicitud"): "¿Aprobar la solicitud y emitir o restablecer el acceso? Si es una recuperación, la clave anterior dejará de funcionar.",
    ("propietario", "vuelvo_ahora"): "¿Recuperar tu plaza ahora? La reserva en curso se reubicará o cancelará y el crédito no se puede deshacer.",
    ("propietario", "bloquear"): "¿Bloquear esta franja? Las reservas afectadas se reubicarán o cancelarán.",
    ("admin", "rechazar_solicitud"): "¿Rechazar esta solicitud?",
    ("admin", "cancelar_reserva"): "¿Cancelar esta reserva? Se abonará el crédito que corresponda.",
}


def _periodo(form: dict) -> Periodo:
    inicio, fin = leer_fecha(form["inicio"]), leer_fecha(form["fin"])
    if fin <= inicio:
        raise ReglaError("El término debe ser posterior al inicio.")
    return Periodo(inicio, fin)


def _resultado_reservas(sistema: Sistema, ids: list[int]) -> str:
    return " ".join(f"Reserva {r}: {sistema.repo.reserva(r).estado}." for r in ids)


def _operar_usuario(sistema: Sistema, usuario: int, accion: str, form: dict, ahora):
    if accion == "reservar":
        periodo = _periodo(form)
        reserva, plaza = sistema.reservar_automatico(usuario, periodo.inicio, periodo.fin, ahora)
        if plaza is None:
            return (f"Reserva {reserva} pendiente: no hay plaza libre en ese horario. "
                    "Administración puede reacomodar y asignarla."), None
        return (f"Reserva {reserva} confirmada automáticamente en la plaza {plaza} "
                f"(mejor ajuste). Quedan {tarifa.BUFFER_MIN} minutos de colchón entre usos."), None

    if accion == "cambiar_plaza":
        reserva_id = leer_id(form["reserva"])
        nueva = sistema.cambiar_plaza(reserva_id, ahora, usuario)
        return (f"Reserva {reserva_id} cambiada a la plaza {nueva} (mejor ajuste). "
                f"Solo se permite hasta {tarifa.CAMBIO_MIN} minutos antes del inicio."), None

    if accion == "registrar_llegada":
        reserva_id = leer_id(form["reserva"])
        devuelto = sistema.registrar_llegada(reserva_id, ahora, usuario)
        return (f"Llegada registrada. Garantía devuelta como crédito: {clp(devuelto)}."), None

    reserva_id = leer_id(form["reserva"])
    if not sistema.repo.reserva_del_cliente(reserva_id, usuario):
        raise ReglaError("La reserva no esta disponible en tu cuenta.")
    reserva = sistema.repo.reserva(reserva_id)
    importe = sistema.calcular_cancelacion(reserva, ahora)
    if accion == "prever_cancelacion":
        return "", (reserva.id, importe)
    if importe != int(form["importe"]):
        raise ReglaError("El importe cambio. Consulta la cancelacion de nuevo.")
    sistema.cancelar(reserva.id, ahora)
    if reserva.estado == "pendiente":
        return (f"Reserva {reserva.id} cancelada. No se abona crédito porque la solicitud "
                "no tenía cobro."), None
    return f"Reserva {reserva.id} cancelada. Crédito abonado: {clp(importe)}.", None


def _operar_propietario(sistema: Sistema, usuario: int, accion: str, form: dict, ahora) -> str:
    if accion == "quitar_bloqueo":
        sistema.quitar_bloqueo(leer_id(form["bloqueo"]), usuario, ahora)
        return "Bloqueo retirado."

    plaza = leer_id(form["plaza"])
    if accion == "publicar":
        sistema.publicar(plaza, usuario, ahora)
        return f"Estacionamiento {plaza} ofrecido. Se conservaron los bloqueos programados."
    if accion == "retirar":
        sistema.retirar(plaza, usuario, ahora)
        return f"Estacionamiento {plaza} retirado. No se aceptarán nuevas reservas."
    if accion == "editar_plaza":
        nombre, ubicacion = sistema.editar_estacionamiento(
            plaza, ahora, form.get("plaza_nombre", ""), form.get("plaza_ubicacion", ""), usuario)
        detalle = " · ".join(parte for parte in (nombre, ubicacion) if parte) or "sin nombre"
        return f"Estacionamiento {plaza} actualizado: {detalle}."
    if accion == "quitar_horario":
        dias = [indice for indice in range(7) if form.get(f"dia{indice}")]
        if form.get("todos"):
            dias = list(range(7))
        quitados = sistema.quitar_horarios(plaza, dias, ahora, usuario)
        if quitados:
            return (f"Horario retirado en {quitados} dia(s) del estacionamiento {plaza}. "
                    "Si queda sin dias declarados, se ofrece las 24 horas.")
        return f"El estacionamiento {plaza} no tenia horario en esos dias."
    if accion == "definir_horario":
        dias = [indice for indice in range(7) if form.get(f"dia{indice}")]
        if form.get("todos"):
            dias = list(range(7))
        desde, hasta = form["desde"].strip(), form["hasta"].strip()
        elegidos = sistema.definir_horarios(plaza, dias, desde, hasta, ahora, usuario)
        nombres = "todos los dias" if len(elegidos) == 7 else ", ".join(DIAS[d] for d in elegidos)
        return (f"Horario del estacionamiento {plaza} actualizado: "
                f"{nombres}, de {desde} a {hasta}.")

    if accion == "bloquear":
        periodo = _periodo(form)
        if periodo.fin <= ahora:
            raise ReglaError("La franja de bloqueo ya terminó.")
        ids = sistema.bloquear(plaza, periodo.inicio, periodo.fin, form.get("motivo", "").strip(), ahora, usuario)
        resumen = _resultado_reservas(sistema, ids) if ids else "Sin reservas afectadas."
        return f"Bloqueo registrado. {resumen}"

    sistema._propio(plaza, usuario)
    reserva = sistema.repo.reserva_que_cubre(plaza, ahora)
    credito = sistema.vuelvo_ahora(plaza, ahora, usuario)
    resultado = _resultado_reservas(sistema, [reserva.id])
    return f"{resultado} Crédito abonado al cliente: {clp(credito)}."


def _cuenta(texto: str) -> tuple[str, int]:
    rol, _, numero = texto.partition(":")
    if rol not in {"cliente", "propietario"}:
        raise ReglaError("Selecciona una cuenta valida.")
    return rol, leer_id(numero)


def _nombre_cuenta(con, rol: str, usuario: int) -> str:
    tabla = "clientes" if rol == "cliente" else "propietarios"
    fila = con.execute(f"SELECT nombre FROM {tabla} WHERE id=?", (usuario,)).fetchone()
    return fila[0] if fila else f"ID {usuario}"


def _credenciales(rol: str, usuario: int, clave: str, nombre: str, extra: str = "") -> str:
    detalle = f" {extra}" if extra else ""
    return (f"App {TITULOS[rol]}. ID: {usuario}. Clave: {clave}."
            f" Cuenta: {nombre}.{detalle} Copia los datos y entrégalos al titular.")


def operar_admin(con, sistema: Sistema, accion: str, form: dict, ahora) -> str:
    if accion == "generar_ficticio":
        dias = min(max(leer_id(form.get("dias", "30")), 1), 90)
        total = generar(con, ahora, dias)
        return (f"Historial ficticio regenerado: {total} reservas de demostracion en {dias} dias. "
                "Quedan marcadas como ficticias y el dashboard puede aislarlas con el filtro Origen.")

    if accion == "cargar_saldo":
        rol, usuario = _cuenta(form["cuenta"])
        if rol != "cliente":
            raise ReglaError("Solo se carga saldo a un cliente.")
        monto = min(leer_id(form["monto"]), 1_000_000)
        saldo = sistema.cargar_saldo(usuario, monto, ahora, "recarga en Administracion")
        return f"Saldo cargado: {clp(monto)}. Nuevo saldo del cliente {usuario}: {clp(saldo)}."

    if accion == "no_presentacion":
        reserva_id = leer_id(form["reserva"])
        retenida = sistema.registrar_no_presentacion(reserva_id, ahora)
        return (f"No presentación registrada en la reserva {reserva_id}. "
                f"Garantía retenida: {clp(retenida)}. El monto quedó como crédito del cliente.")

    if accion in {"crear_cliente", "crear_propietario"}:
        rol = accion.removeprefix("crear_")
        usuario = sistema.crear_usuario(rol, form["nombre"])
        ids = {"cliente_id" if rol == "cliente" else "propietario_id": usuario}
        sistema.repo.registrar(f"{rol}_creado", ahora, **ids)
        clave = emitir_acceso(con, rol, usuario)
        return _credenciales(rol, usuario, clave, form["nombre"].strip())

    if accion == "emitir_acceso":
        rol, usuario = _cuenta(form["cuenta"])
        nombre = _nombre_cuenta(con, rol, usuario)
        clave = emitir_acceso(con, rol, usuario)
        return _credenciales(rol, usuario, clave, nombre, "Acceso restablecido.")

    if accion in {"aprobar_solicitud", "rechazar_solicitud"}:
        solicitud_id = leer_id(form["solicitud"])
        fila = con.execute(
            "SELECT * FROM solicitudes_acceso WHERE id=? AND estado='pendiente'",
            (solicitud_id,)).fetchone()
        if fila is None:
            raise ReglaError("La solicitud ya fue atendida o no existe.")
        if accion == "rechazar_solicitud":
            if not resolver_solicitud(con, solicitud_id, "rechazada", ahora):
                raise ReglaError("La solicitud ya fue atendida.")
            return f"Solicitud {solicitud_id} rechazada."
        rol = fila["rol"]
        if fila["tipo"] == "alta":
            raise ReglaError("Las cuentas nuevas se crean automáticamente al solicitarlas.")
        else:
            usuario = fila["usuario_id"]
            if not usuario:
                raise ReglaError("La solicitud no indica una cuenta valida.")
            nombre = _nombre_cuenta(con, rol, usuario)
        clave = emitir_acceso(con, rol, usuario)
        if not resolver_solicitud(con, solicitud_id, "aprobada", ahora, usuario):
            raise ReglaError("La solicitud ya fue atendida.")
        estado = "Acceso restablecido." if fila["tipo"] == "reset" else ""
        return _credenciales(rol, usuario, clave, nombre, f"{estado} Contacto: {fila['contacto']}.")

    if accion == "crear_plaza":
        plaza = sistema.crear_estacionamiento(
            leer_id(form["propietario"]), ahora,
            form.get("plaza_nombre", ""), form.get("plaza_ubicacion", ""))
        return f"Estacionamiento {plaza} vinculado. El propietario puede ofrecerlo desde su app."

    reserva = leer_id(form["reserva"])
    if accion == "cancelar_reserva":
        estado = sistema.repo.reserva(reserva).estado
        if estado not in {"pendiente", "confirmada", "reubicada"}:
            raise ReglaError("Solo se cancelan reservas pendientes, confirmadas o reubicadas.")
        credito = sistema.cancelar(reserva, ahora, detalle="cancelacion administrativa")
        return f"Reserva {reserva} cancelada. Crédito abonado: {clp(credito)}."
    if accion == "salida":
        recargo = sistema.registrar_salida(reserva, ahora)
        return f"Reserva {reserva} cerrada. Recargo: {clp(recargo)}."
    if accion == "rechazar":
        if sistema.repo.reserva(reserva).estado != "pendiente":
            raise ReglaError("Solo se rechazan solicitudes pendientes.")
        credito = sistema.cancelar(reserva, ahora, detalle="rechazo administrativo")
        return f"Solicitud {reserva} rechazada. Credito abonado: {clp(credito)}."
    plaza = leer_id(form["plaza"])
    if accion == "asignar":
        sistema.asignar(reserva, plaza, ahora)
        return f"Reserva {reserva} confirmada en la plaza {plaza}."
    sistema.reasignar(reserva, plaza, ahora)
    return f"Reserva {reserva} reasignada a la plaza {plaza}."


def procesar(con, rol: str, usuario: int, accion: str, form: dict, ahora):
    if accion not in OPCIONES[rol] and (rol, accion) != ("cliente", "cancelar"):
        raise ReglaError("Esta accion no esta disponible en tu panel.")
    sistema = Sistema(con, autoconfirmar=False)
    if accion == "disponibilidad":
        periodo = _periodo(form)
        if periodo.inicio < ahora:
            raise ReglaError("Elige una franja futura.")
        libres = sistema.estacionamientos_compatibles(periodo.inicio, periodo.fin)
        if rol == "admin":
            plazas = ", ".join(f"#{p}" for p in libres) or "ninguna"
            return (f"Plazas normales disponibles para {periodo.inicio:%d-%m %H:%M} a "
                    f"{periodo.fin:%H:%M}: {plazas}."), None
        return (f"Plazas compatibles: {len(libres)} para {periodo.inicio:%d-%m %H:%M} a "
                f"{periodo.fin:%H:%M}. La plaza se confirma cuando Administración asigna tu solicitud."), None
    if rol == "cliente":
        return _operar_usuario(sistema, usuario, accion, form, ahora)
    if rol == "propietario":
        return _operar_propietario(sistema, usuario, accion, form, ahora), None
    return operar_admin(con, sistema, accion, form, ahora), None


def _filas(con, sql: str, *args):
    return [tuple(fila) for fila in con.execute(sql, args)]


def _visibles(tablas: list, pagina: str | None) -> list:
    return [(titulo, columnas, filas) for p, titulo, columnas, filas in tablas
            if pagina is None or p == pagina]


def panel_data(con, rol: str, usuario: int, ahora, pagina: str | None = None) -> tuple[str, list, dict]:
    ahora_txt = ahora.isoformat(timespec="minutes")
    tablas, opciones = [], {}
    nombre = TITULOS[rol]
    if rol == "cliente":
        nombre, credito = con.execute("SELECT nombre, credito FROM clientes WHERE id=?", (usuario,)).fetchone()
        reservas = _filas(con, """
            SELECT r.id, r.parking_id, r.inicio, r.fin,
                   CASE WHEN r.estado='pendiente' AND r.fin<=? THEN 'vencida' ELSE r.estado END,
                   r.monto,
                   COALESCE(SUM(CASE WHEN h.evento='cerrada' THEN h.valor END),0) AS recargo,
                   COALESCE(SUM(CASE WHEN h.evento IN ('vuelvo_ahora','cancelada') THEN h.valor END),0) AS credito,
                   MAX(0,r.monto + COALESCE(SUM(CASE WHEN h.evento='cerrada' THEN h.valor END),0)
                       - COALESCE(SUM(CASE WHEN h.evento IN ('vuelvo_ahora','cancelada') THEN h.valor END),0))
            FROM reservas r LEFT JOIN historial h ON h.reserva_id=r.id AND h.cliente_id=r.cliente_id
            WHERE r.cliente_id=? GROUP BY r.id ORDER BY r.id DESC
        """, ahora_txt, usuario)
        tablas.append(("reservas", "Mis reservas", ("#", "Plaza", "Inicio", "Fin", "Estado", "Base",
                                                    "Recargo", "Credito", "Total"), reservas))
        tablas.append(("actividad", "Mi actividad", ("Hora", "Evento", "Reserva", "Plaza", "Valor"), _filas(con,
            "SELECT ts, evento, reserva_id, parking_id, valor FROM historial WHERE cliente_id=? AND reserva_id IS NOT NULL"
            " ORDER BY ts DESC, id DESC LIMIT 50", usuario)))
        opciones["reserva"] = [
            (f[0], f"#{f[0]} · {'Plaza ' + str(f[1]) if f[1] else 'sin plaza'} · "
                   f"{_corto(f[2])} · {f[4]}")
            for f in reservas if f[4] in {"pendiente", "vencida", "confirmada", "reubicada"}
        ]
        opciones["cambiar_plaza_reserva"] = [
            (f[0], f"#{f[0]} · plaza {f[1]} · {_corto(f[2])} · {f[4]}")
            for f in reservas if f[4] in {"confirmada", "reubicada"} and f[1]
        ]
        return f"{nombre} · Saldo disponible: {clp(credito)}", _visibles(tablas, pagina), opciones

    if rol == "propietario":
        nombre = con.execute("SELECT nombre FROM propietarios WHERE id=?", (usuario,)).fetchone()[0]
    plazas = _filas(con, """SELECT e.id, COALESCE(p.nombre, 'Sin propietario'), e.tipo,
        CASE WHEN EXISTS (SELECT 1 FROM bloqueos b WHERE b.parking_id=e.id AND b.inicio<=? AND b.fin>?)
             THEN 'bloqueo activo'
             WHEN EXISTS (SELECT 1 FROM reservas r WHERE r.parking_id=e.id AND r.inicio<=?
                          AND r.fin>? AND r.estado IN ('confirmada','reubicada','en_curso'))
             THEN 'ocupada'
             WHEN EXISTS (SELECT 1 FROM reservas r WHERE r.parking_id=e.id AND r.fin<=?
                          AND r.estado IN ('confirmada','reubicada','en_curso'))
             THEN 'sin salida'
             WHEN e.estado='liberado' THEN 'ofrecida'
             ELSE 'sin oferta' END,
        COALESCE(NULLIF(e.nombre,''), 'Plaza ' || e.id), COALESCE(e.ubicacion,'')
        FROM estacionamientos e LEFT JOIN propietarios p ON p.id=e.propietario_id
        WHERE (?='admin' OR e.propietario_id=?) ORDER BY e.id
    """, ahora_txt, ahora_txt, ahora_txt, ahora_txt, ahora_txt, rol, usuario)
    opciones["plaza"] = [(f[0], _plaza(f)) for f in plazas]
    if rol == "propietario":
        opciones["publicar_plaza"] = [(f[0], _plaza(f))
                                      for f in plazas if f[3] == "sin oferta"]
        opciones["retirar_plaza"] = [(f[0], _plaza(f))
                                     for f in plazas if f[3] != "sin oferta"]
    if rol == "admin":
        tablas.append(("plazas", "Estacionamientos",
                       ("#", "Plaza", "Propietario", "Ubicación", "Tipo", "Estado actual"),
                       [(f[0], f[4], f[1], f[5], f[2], f[3]) for f in plazas]))
    else:
        tablas.append(("plazas", "Mis plazas", ("#", "Plaza", "Ubicación", "Tipo", "Estado actual"),
                       [(f[0], f[4], f[5], f[2], f[3]) for f in plazas]))
    bloqueos = _filas(con, """SELECT b.id,b.parking_id,b.inicio,b.fin,b.motivo FROM bloqueos b
        JOIN estacionamientos e ON e.id=b.parking_id
        WHERE (?='admin' OR e.propietario_id=?) AND b.fin>? ORDER BY b.inicio,b.id
    """, rol, usuario, ahora_txt)
    tablas.append(("bloqueos" if rol == "propietario" else "plazas", "Bloqueos vigentes y futuros", ("#", "Plaza", "Inicio", "Fin", "Motivo"), bloqueos))
    opciones["bloqueo"] = [(f[0], f"#{f[0]} · plaza {f[1]} · {f[2]} a {f[3]}") for f in bloqueos]
    opciones["definir_horario_dia"] = [(str(i), nombre) for i, nombre in enumerate(DIAS)]
    horarios = _filas(con, """SELECT h.parking_id, h.dia, h.desde, h.hasta
        FROM horarios h JOIN estacionamientos e ON e.id=h.parking_id
        WHERE (?='admin' OR e.propietario_id=?) ORDER BY h.parking_id, h.dia, h.desde
    """, rol, usuario)
    if horarios:
        tablas.append(("plazas", "Horario declarado por el propietario",
                       ("Plaza", "Dia", "Desde", "Hasta"),
                       [(f[0], DIAS[f[1]], f[2], f[3]) for f in horarios]))
    if rol == "admin":
        reservas = _filas(con, """SELECT r.id,c.nombre,r.parking_id,r.inicio,r.fin,
            CASE WHEN r.estado='pendiente' AND r.fin<=? THEN 'vencida'
                 WHEN r.estado IN ('confirmada','reubicada','en_curso') AND r.inicio<=? AND r.fin>?
                 THEN 'en curso'
                 WHEN r.estado IN ('confirmada','reubicada','en_curso') AND r.fin<=? THEN 'sin salida'
                 ELSE r.estado END, r.monto
            FROM reservas r JOIN clientes c ON c.id=r.cliente_id ORDER BY r.id DESC
        """, ahora_txt, ahora_txt, ahora_txt, ahora_txt)
        tablas.insert(0, ("reservas", "Reservas", ("#", "Cliente", "Plaza", "Inicio", "Fin", "Estado", "Base"), reservas))
        etiqueta = lambda f: (f"#{f[0]} · {f[1]} · "
                              f"{_corto(f[3])}-{f[4][11:16]} · {f[5]}")
        opciones["asignar_reserva"] = [(f[0], etiqueta(f))
                                      for f in reservas if f[5] == "pendiente"]
        opciones["reasignar_reserva"] = [(f[0], etiqueta(f))
                                        for f in reservas if f[5] in {"confirmada", "reubicada"}]
        opciones["salida_reserva"] = [(f[0], etiqueta(f))
                                     for f in reservas if f[5] in {"confirmada", "reubicada", "en curso", "sin salida"}
                                     and f[3] <= ahora_txt]
        opciones["asignar_plaza"] = [(f[0], _plaza(f))
                                     for f in plazas if f[2] == "normal" and f[3] != "sin oferta"]
        opciones["reasignar_plaza"] = [(f[0], _plaza(f))
                                      for f in plazas if f[3] != "sin oferta"]
        opciones["rechazar_reserva"] = [(f[0], etiqueta(f))
                                       for f in reservas if f[5] in {"pendiente", "vencida"}]
        opciones["cancelar_reserva"] = [(f[0], etiqueta(f))
                                       for f in reservas if f[5] in {"pendiente", "confirmada", "reubicada", "en curso"}]
        opciones["reserva"] = [(f[0], f"#{f[0]} · {f[1]} · {f[5]}")
                               for f in reservas if f[5] not in {"cerrada", "cancelada"}]
        opciones["no_presentacion_reserva"] = [
            (f[0], etiqueta(f)) for f in reservas
            if f[5] in {"confirmada", "reubicada"} and f[3] <= ahora_txt]
        usuarios = _filas(con, """SELECT 'cliente', c.id, c.nombre,
                CASE WHEN a.usuario_id IS NULL THEN 'sin acceso' ELSE 'con acceso' END
            FROM clientes c LEFT JOIN accesos a ON a.rol='cliente' AND a.usuario_id=c.id
            UNION ALL
            SELECT 'propietario', p.id, p.nombre,
                CASE WHEN a.usuario_id IS NULL THEN 'sin acceso' ELSE 'con acceso' END
            FROM propietarios p LEFT JOIN accesos a ON a.rol='propietario' AND a.usuario_id=p.id
            ORDER BY 1, 2""")
        filas_usuarios = [("Usuario" if f[0] == "cliente" else "Propietario", f[1], f[2], f[3])
                          for f in usuarios]
        tablas.append(("cuentas", "Usuarios", ("Rol", "ID", "Nombre", "Acceso"), filas_usuarios))
        opciones["propietario"] = [(f[1], f"{f[1]} · {f[2]}") for f in usuarios if f[0] == "propietario"]
        opciones["cuenta"] = [
            (f"{f[0]}:{f[1]}", f"{'Usuario' if f[0] == 'cliente' else 'Propietario'} · #{f[1]} · {f[2]}")
            for f in usuarios
        ]
        opciones["cargar_saldo_cuenta"] = [
            (f"cliente:{f[1]}", f"Usuario · #{f[1]} · {f[2]}") for f in usuarios if f[0] == "cliente"]
        solicitudes = _filas(con, """SELECT id,tipo,rol,nombre,usuario_id,contacto,estado,creada
            FROM solicitudes_acceso ORDER BY CASE estado WHEN 'pendiente' THEN 0 ELSE 1 END, id DESC LIMIT 30""")
        filas_solicitudes, pendientes = [], []
        for s in solicitudes:
            tipo = "Alta" if s[1] == "alta" else "Clave"
            rol_s = "Usuario" if s[2] == "cliente" else "Propietario"
            cuenta = "nueva" if s[1] == "alta" and not s[4] else f"ID {s[4]}"
            filas_solicitudes.append((s[0], tipo, rol_s, s[3], cuenta, s[5], s[7], s[6]))
            if s[6] == "pendiente":
                pendientes.append((s[0], f"#{s[0]} · {tipo} · {rol_s} · {s[3]} · {cuenta}"))
        tablas.append(("cuentas", "Solicitudes de acceso",
                       ("#", "Tipo", "Rol", "Solicitante", "Cuenta", "Contacto", "Creada", "Estado"),
                       filas_solicitudes))
        opciones["solicitud"] = pendientes
    else:
        reservas = _filas(con, """SELECT r.id,r.parking_id,r.inicio,r.fin,
            CASE WHEN r.estado IN ('confirmada','reubicada','en_curso') AND r.inicio<=? AND r.fin>?
                 THEN 'en curso'
                 WHEN r.estado IN ('confirmada','reubicada','en_curso') AND r.fin<=? THEN 'sin salida'
                 ELSE r.estado END
            FROM reservas r
            WHERE r.parking_id IN (SELECT id FROM estacionamientos WHERE propietario_id=?)
               OR r.id IN (SELECT reserva_id FROM historial WHERE propietario_id=? AND evento='reubicada')
            ORDER BY r.inicio DESC""", ahora_txt, ahora_txt, ahora_txt, usuario, usuario)
        tablas.append(("actividad", "Reservas de mis plazas", ("#", "Plaza", "Inicio", "Fin", "Estado"), reservas))
    historial = _filas(con, """SELECT ts,evento,reserva_id,parking_id,inicio,fin,valor,detalle
        FROM historial WHERE (?='admin' OR propietario_id=?) ORDER BY ts DESC, id DESC LIMIT 50""", rol, usuario)
    tablas.append(("reservas" if rol == "admin" else "actividad", "Historial", ("Hora", "Evento", "Reserva", "Plaza", "Inicio", "Fin", "Valor", "Detalle"), historial))
    return nombre, _visibles(tablas, pagina), opciones
