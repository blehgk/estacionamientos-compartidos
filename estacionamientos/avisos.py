"""Avisos de operaciones a un unico chat de Telegram para las tres apps."""
import json
import os
import re
import sys
from contextlib import closing
from datetime import datetime
from html import escape
from pathlib import Path
from threading import Thread
from time import sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO = RAIZ / "telegram.local.json"
OFFSET = RAIZ / "telegram.offset"
TITULOS = {"cliente": "Usuario", "propietario": "Propietario", "admin": "Administrador"}
ICONOS_ROL = {"cliente": "👤", "propietario": "🅿️", "admin": "🛠️"}
ICONOS = {
    "reservar": "📅",
    "cancelar": "❌",
    "publicar": "🟢",
    "retirar": "⚪",
    "bloquear": "🔒",
    "quitar_bloqueo": "🔓",
    "vuelvo_ahora": "🔄",
    "asignar": "✅",
    "reasignar": "🔁",
    "salida": "🚗",
    "rechazar": "🚫",
    "cancelar_reserva": "❌",
    "crear_plaza": "🏗️",
    "crear_cliente": "👤",
    "crear_propietario": "🏢",
    "emitir_acceso": "🔑",
    "aprobar_solicitud": "✅",
    "rechazar_solicitud": "🚫",
}
ACCIONES = {
    "reservar": "Solicitar reserva",
    "cancelar": "Confirmar cancelación",
    "publicar": "Ofrecer plaza",
    "retirar": "Retirar oferta",
    "bloquear": "Bloquear por horario",
    "quitar_bloqueo": "Retirar bloqueo",
    "vuelvo_ahora": "Vuelvo ahora",
    "asignar": "Asignar reserva",
    "reasignar": "Reasignar reserva",
    "salida": "Registrar salida",
    "rechazar": "Rechazar solicitud de reserva",
    "cancelar_reserva": "Cancelar reserva",
    "crear_plaza": "Vincular plaza",
    "crear_cliente": "Crear cliente",
    "crear_propietario": "Crear propietario",
    "emitir_acceso": "Emitir o restablecer acceso",
    "aprobar_solicitud": "Aprobar solicitud de acceso",
    "rechazar_solicitud": "Rechazar solicitud de acceso",
}
CAMPOS = (("inicio", "Inicio"), ("fin", "Fin"), ("plaza", "Plaza"), ("reserva", "Reserva"),
          ("bloqueo", "Bloqueo"), ("propietario", "Propietario"), ("nombre", "Nombre"),
          ("motivo", "Motivo"), ("cuenta", "Cuenta"), ("solicitud", "Solicitud"))
_token = None
_chat = None
_fallo = False
_polling = False


def _leer_config() -> dict:
    datos = {}
    if ARCHIVO.exists():
        try:
            datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            datos = {}
    return {
        "token": os.environ.get("TELEGRAM_BOT_TOKEN", "") or str(datos.get("token", "")),
        "chat_id": os.environ.get("TELEGRAM_CHAT_ID", "") or str(datos.get("chat_id", "")),
    }


def _token_actual() -> str:
    global _token
    if _token is None:
        _token = _leer_config()["token"]
    return _token


def _llamar(token: str, metodo: str, datos: dict | None = None, timeout: int = 8) -> dict:
    cuerpo = urlencode(datos).encode() if datos is not None else None
    peticion = Request(f"https://api.telegram.org/bot{token}/{metodo}", data=cuerpo)
    with urlopen(peticion, timeout=timeout) as respuesta:
        return json.loads(respuesta.read().decode("utf-8"))


def _descubrir_chat(token: str) -> str:
    """Telegram exige que el chat escriba primero al bot; se toma el ultimo chat visto."""
    try:
        datos = _llamar(token, "getUpdates")
    except Exception:
        return ""
    for actualizacion in reversed(datos.get("result", [])):
        mensaje = (actualizacion.get("message") or actualizacion.get("channel_post")
                   or actualizacion.get("edited_message") or actualizacion.get("my_chat_member") or {})
        chat = (mensaje.get("chat") or {}).get("id")
        if chat:
            return str(chat)
    return ""


def _chat_actual(token: str) -> str:
    global _chat
    if _chat is None:
        _chat = _leer_config()["chat_id"] or _descubrir_chat(token)
    return _chat


def _corto(valor: str) -> str:
    texto = str(valor)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", texto):
        return f"{texto[8:10]}-{texto[5:7]} {texto[11:16]}"
    return texto[:60]


def _sin_clave(texto: str) -> str:
    return re.sub(r"Clave:\s*\S+", "Clave: (oculta)", texto)[:400]


def _datos(form: dict | None) -> str:
    partes = []
    for campo, etiqueta in CAMPOS:
        valor = (form or {}).get(campo, "")
        if str(valor).strip():
            partes.append(f"• {etiqueta}: {escape(_corto(valor), quote=False)}")
    return "\n".join(partes)


def _texto(rol: str, usuario: int, nombre: str, accion: str, aviso: str, form: dict | None) -> str:
    icono = ICONOS.get(accion, "🔔")
    cuenta = f"{ICONOS_ROL[rol]} <b>{TITULOS[rol]}</b> · Cuenta <code>{usuario}</code>"
    if nombre and nombre != TITULOS[rol]:
        cuenta += f" · {escape(nombre, quote=False)}"
    lineas = ["🏠 <b>Estacionamientos compartidos</b>",
              cuenta,
              "",
              f"{icono} <b>{escape(ACCIONES.get(accion, accion), quote=False)}</b>",
              "",
              "📋 <b>Resultado</b>",
              f"<blockquote>{escape(_sin_clave(aviso), quote=False)}</blockquote>"]
    datos = _datos(form)
    if datos:
        lineas += ["", "🗓 <b>Datos</b>", f"<blockquote>{datos}</blockquote>"]
    lineas += ["", f"🕒 {datetime.now():%d-%m %H:%M}"]
    return "\n".join(lineas)


def _huella(fila) -> str:
    parking = fila[0] or 0
    inicio = str(fila[1])
    return f"{parking}-{inicio[5:16].replace('-', '').replace('T', '').replace(':', '')}"


def _teclado_solicitud(solicitud_id: int, token: str) -> dict:
    return {"inline_keyboard": [[
        {"text": "✅ Aprobar", "callback_data": f"solicitud:aprobar:{solicitud_id}:{token}"},
        {"text": "❌ Rechazar", "callback_data": f"solicitud:rechazar:{solicitud_id}:{token}"},
    ]]}


def _teclado_reserva(con, aviso: str, form: dict | None) -> dict | None:
    datos = re.search(r"Solicitud (\d+) pendiente", aviso)
    if not datos or con is None:
        return None
    reserva = int(datos.group(1))
    fila_reserva = con.execute("SELECT parking_id, inicio FROM reservas WHERE id=?",
                               (reserva,)).fetchone()
    if fila_reserva is None:
        return None
    huella = _huella(fila_reserva)
    libres = []
    try:
        from .acciones import leer_fecha
        from .servicios import Sistema
        libres = Sistema(con).estacionamientos_compatibles(
            leer_fecha(form["inicio"]), leer_fecha(form["fin"]))
    except Exception:
        libres = []
    fila = [{"text": f"✅ Plaza {plaza}",
             "callback_data": f"reserva:asignar:{reserva}:{plaza}:{huella}"}
            for plaza in libres[:2]]
    fila.append({"text": "❌ Rechazar", "callback_data": f"reserva:rechazar:{reserva}:{huella}"})
    return {"inline_keyboard": [fila]}


def _teclado_acciones(con, aviso: str) -> dict | None:
    datos = re.search(r"Reserva (\d+)", aviso)
    if not datos or con is None:
        return None
    reserva = int(datos.group(1))
    fila_reserva = con.execute("SELECT parking_id, inicio, estado FROM reservas WHERE id=?",
                               (reserva,)).fetchone()
    if fila_reserva is None or fila_reserva[2] not in {"confirmada", "reubicada", "en_curso"}:
        return None
    huella = _huella(fila_reserva)
    botones = [{"text": "🚗 Registrar salida",
                "callback_data": f"reserva:salida:{reserva}:{huella}"},
               {"text": "❌ Cancelar reserva",
                "callback_data": f"reserva:cancelar:{reserva}:{huella}"}]
    return {"inline_keyboard": [botones]}


def _enviar(texto: str, reply_markup: dict | None = None) -> None:
    global _fallo
    token = _token_actual()
    chat = _chat_actual(token) if token else ""
    if not token or not chat:
        return
    datos = {"chat_id": chat, "text": texto, "parse_mode": "HTML",
             "disable_web_page_preview": "true"}
    if reply_markup:
        datos["reply_markup"] = json.dumps(reply_markup)
    try:
        respuesta = _llamar(token, "sendMessage", datos)
        if os.environ.get("ESTACIONAMIENTOS_AVISOS_DEBUG"):
            mensaje = (respuesta.get("result") or {}).get("message_id")
            print(f"Aviso Telegram enviado (mensaje {mensaje}).", file=sys.stderr)
    except Exception:
        if not _fallo:
            _fallo = True
            print("Aviso: no se pudo enviar la notificacion a Telegram.", file=sys.stderr)


def _nombre_cuenta(con, rol: str, usuario: int) -> str:
    if con is None or rol == "admin":
        return TITULOS[rol]
    tabla = "clientes" if rol == "cliente" else "propietarios"
    try:
        fila = con.execute(f"SELECT nombre FROM {tabla} WHERE id=?", (usuario,)).fetchone()
    except Exception:
        return TITULOS[rol]
    return fila[0] if fila else TITULOS[rol]


def notificar(rol: str, usuario: int, accion: str, aviso: str, form: dict | None = None,
              con=None) -> None:
    """Envia el aviso en segundo plano; si Telegram falla, la operacion continua."""
    if not aviso or accion == "disponibilidad" or not _token_actual():
        return
    nombre = _nombre_cuenta(con, rol, usuario)
    texto = _texto(rol, usuario, nombre, accion, aviso, form)
    if accion == "reservar":
        teclado = _teclado_reserva(con, aviso, form)
    elif accion in {"asignar", "reasignar"}:
        teclado = _teclado_acciones(con, aviso)
    else:
        teclado = None
    Thread(target=_enviar, args=(texto, teclado), daemon=True).start()


def notificar_solicitud(solicitud_id: int, tipo: str, rol: str, nombre: str,
                        contacto: str, detalle: str = "", token: str = "") -> None:
    if not _token_actual():
        return
    tipo_texto = "Alta de cuenta" if tipo == "alta" else "Recuperación de clave"
    detalle_lineas = [f"• Tipo: {tipo_texto}",
                      f"• Rol: {TITULOS[rol]}",
                      f"• Nombre: {escape(nombre, quote=False)}",
                      f"• Contacto: {escape(contacto, quote=False)}"]
    if detalle:
        detalle_lineas.append(f"• Mensaje: {escape(detalle[:200], quote=False)}")
    detalle_html = "\n".join(detalle_lineas)
    lineas = ["🏠 <b>Estacionamientos compartidos</b>",
              "🛠️ <b>Administrador</b>",
              "",
              f"🔔 <b>Nueva solicitud de acceso</b> · <code>#{solicitud_id}</code>",
              "",
              "📝 <b>Detalle</b>",
              f"<blockquote>{detalle_html}</blockquote>",
              "",
              f"🕒 {datetime.now():%d-%m %H:%M}"]
    Thread(target=_enviar, args=("\n".join(lineas), _teclado_solicitud(solicitud_id, token)),
           daemon=True).start()


def _leer_offset() -> int:
    try:
        return int(OFFSET.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return 0


def _guardar_offset(valor: int) -> None:
    try:
        OFFSET.write_text(str(valor), encoding="utf-8")
    except OSError:
        pass


def _ejecutar(data: str) -> tuple[bool, str, str]:
    partes = data.split(":")
    if len(partes) < 3:
        return False, "", "Boton invalido."
    tipo, accion = partes[0], partes[1]
    solicitud = None
    token_solicitud = ""
    huella = ""
    try:
        if tipo == "solicitud":
            if len(partes) < 4:
                return False, "", "Boton vencido."
            solicitud = int(partes[2])
            token_solicitud = partes[3]
            if accion == "aprobar":
                panel, titulo = "aprobar_solicitud", "Solicitud aprobada"
            elif accion == "rechazar":
                panel, titulo = "rechazar_solicitud", "Solicitud rechazada"
            else:
                return False, "", "Boton invalido."
            form = {"solicitud": str(solicitud)}
        elif tipo == "reserva":
            reserva = int(partes[2])
            if accion == "asignar":
                if len(partes) < 5:
                    return False, "", "Boton vencido."
                plaza = int(partes[3])
                huella = partes[4]
                panel, titulo = "asignar", "Reserva asignada"
                form = {"reserva": str(reserva), "plaza": str(plaza)}
            elif accion in {"rechazar", "cancelar", "salida"}:
                if len(partes) < 4:
                    return False, "", "Boton vencido."
                huella = partes[3]
                panel = {"rechazar": "rechazar", "cancelar": "cancelar_reserva",
                         "salida": "salida"}[accion]
                titulo = {"rechazar": "Reserva rechazada", "cancelar": "Reserva cancelada",
                          "salida": "Salida registrada"}[accion]
                form = {"reserva": str(reserva)}
            else:
                return False, "", "Boton invalido."
        else:
            return False, "", "Boton invalido."
    except (IndexError, ValueError):
        return False, "", "Boton invalido."

    from .acceso import ADMIN_ID
    from .db import conectar
    from .modelos import ReglaError
    from .paneles import procesar

    ahora = datetime.now().replace(second=0, microsecond=0)
    try:
        with closing(conectar()) as con:
            if tipo == "solicitud":
                fila = con.execute("SELECT token FROM solicitudes_acceso WHERE id=?",
                                   (solicitud,)).fetchone()
                if not fila or fila[0] != token_solicitud:
                    return False, "", "La solicitud ya no esta vigente."
            else:
                fila = con.execute("SELECT parking_id, inicio FROM reservas WHERE id=?",
                                   (reserva,)).fetchone()
                if not fila or _huella(fila) != huella:
                    return False, "", "La reserva ya no esta vigente."
            with con:
                con.execute("BEGIN IMMEDIATE")
                aviso, _ = procesar(con, "admin", ADMIN_ID, panel, form, ahora)
    except ReglaError as error:
        return False, "", str(error)
    except (KeyError, ValueError):
        return False, "", "Revisa los datos de la operacion."
    except Exception:
        return False, "", "No se pudo completar la accion."
    return True, titulo, aviso


def _responder(token: str, consulta_id: str, texto: str) -> None:
    try:
        _llamar(token, "answerCallbackQuery",
                {"callback_query_id": consulta_id, "text": texto[:200]})
    except Exception:
        pass


def _editar(token: str, chat: str, mensaje_id: int, texto: str,
            reply_markup: dict | None = None) -> None:
    try:
        _llamar(token, "editMessageText", {"chat_id": chat, "message_id": mensaje_id,
                                           "text": texto, "parse_mode": "HTML",
                                           "reply_markup": json.dumps(reply_markup or {"inline_keyboard": []})})
    except Exception:
        pass


def _texto_resultado(titulo: str, aviso: str) -> str:
    return ("🏠 <b>Estacionamientos compartidos</b>\n\n"
            f"✅ <b>{escape(titulo, quote=False)}</b>\n"
            f"<blockquote>{escape(_sin_clave(aviso), quote=False)}</blockquote>\n\n"
            "🤖 Acción realizada desde Telegram.")


def _atender(token: str, chat: str, consulta: dict) -> None:
    mensaje = consulta.get("message") or {}
    if str((mensaje.get("chat") or {}).get("id")) != chat:
        _responder(token, consulta.get("id", ""), "No autorizado.")
        return
    data = consulta.get("data", "")
    ok, titulo, aviso = _ejecutar(data)
    _responder(token, consulta.get("id", ""), titulo if ok else aviso)
    if ok and mensaje.get("message_id"):
        teclado = None
        if data.startswith("reserva:asignar"):
            from .db import conectar
            with closing(conectar()) as con:
                teclado = _teclado_acciones(con, aviso)
        _editar(token, chat, mensaje["message_id"], _texto_resultado(titulo, aviso), teclado)


def _poll() -> None:
    token = _token_actual()
    chat = _chat_actual(token)
    if not token or not chat:
        return
    offset = _leer_offset()
    while True:
        try:
            datos = _llamar(token, "getUpdates",
                            {"timeout": 25, "offset": offset,
                             "allowed_updates": json.dumps(["callback_query"])},
                            timeout=35)
        except Exception:
            sleep(5)
            continue
        for actualizacion in datos.get("result", []):
            try:
                consulta = actualizacion.get("callback_query")
                if consulta:
                    _atender(token, chat, consulta)
            except Exception:
                pass
            try:
                offset = max(offset, int(actualizacion.get("update_id", offset)) + 1)
            except (TypeError, ValueError):
                pass
            _guardar_offset(offset)


def iniciar_polling() -> None:
    global _polling
    if _polling or os.environ.get("ESTACIONAMIENTOS_SIN_TELEGRAM") == "1":
        return
    token = _token_actual()
    if not token or not _chat_actual(token):
        return
    _polling = True
    Thread(target=_poll, daemon=True).start()


def enviar_prueba() -> bool:
    token = _token_actual()
    if not token:
        print("Falta el token: define TELEGRAM_BOT_TOKEN o telegram.local.json.")
        return False
    chat = _chat_actual(token)
    if not chat:
        print("No hay chat: abre el bot y envia /start, luego reintenta.")
        return False
    texto = ("🏠 <b>Estacionamientos compartidos</b>\n\n"
             "✅ <b>Prueba de avisos</b>\n"
             "<blockquote>La conexión con Telegram funciona. "
             "Los avisos de Usuario, Propietario y Administrador llegarán a este chat.</blockquote>\n\n"
             f"🕒 {datetime.now():%d-%m %H:%M}")
    try:
        _llamar(token, "sendMessage", {"chat_id": chat, "text": texto,
                                       "parse_mode": "HTML",
                                       "disable_web_page_preview": "true"})
    except Exception:
        print("No se pudo enviar el aviso a Telegram.")
        return False
    print("Aviso enviado.")
    return True


if __name__ == "__main__":
    raise SystemExit(0 if enviar_prueba() else 1)
