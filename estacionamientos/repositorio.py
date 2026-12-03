"""Acceso a datos: traduce entre filas SQLite y las entidades del dominio."""
from datetime import datetime, timedelta

from .db import registrar
from .modelos import ESTADOS_ACTIVOS, Estacionamiento, Periodo, ReglaError, Reserva

EN_ACTIVOS = ",".join(repr(e) for e in ESTADOS_ACTIVOS)


class Repositorio:
    def __init__(self, con, autoconfirmar: bool = True):
        self.con = con
        self.autoconfirmar = autoconfirmar

    @staticmethod
    def _reserva(fila) -> Reserva:
        return Reserva(fila["id"], fila["parking_id"], fila["cliente_id"],
                       Periodo.desde_texto(fila["inicio"], fila["fin"]), fila["estado"],
                       fila["monto"], fila["garantia"], fila["llegada"])

    @staticmethod
    def _estacionamiento(fila) -> Estacionamiento:
        return Estacionamiento(fila["id"], fila["propietario_id"], fila["tipo"], fila["estado"])

    def crear_usuario(self, tipo: str, nombre: str) -> int:
        consultas = {
            "cliente": "INSERT INTO clientes (nombre) VALUES (?)",
            "propietario": "INSERT INTO propietarios (nombre) VALUES (?)",
        }
        fila = self.con.execute(consultas[tipo], (nombre,))
        self.confirmar()
        return fila.lastrowid

    def existe_cliente(self, cliente_id: int) -> bool:
        return self.con.execute("SELECT 1 FROM clientes WHERE id=?", (cliente_id,)).fetchone() is not None

    def crear_estacionamiento(self, propietario_id: int, nombre: str = "", ubicacion: str = "") -> int:
        fila = self.con.execute(
            "INSERT INTO estacionamientos (propietario_id, tipo, estado, nombre, ubicacion)"
            " SELECT id, 'normal', 'bloqueado', ?, ? FROM propietarios WHERE id=?",
            (nombre, ubicacion, propietario_id))
        if not fila.rowcount:
            raise ReglaError("No existe ese propietario.")
        return fila.lastrowid

    def quitar_bloqueo(self, bloqueo_id: int, propietario_id: int, ahora: datetime):
        fila = self.con.execute(
            "SELECT b.* FROM bloqueos b JOIN estacionamientos e ON e.id=b.parking_id"
            " WHERE b.id=? AND e.propietario_id=? AND b.fin>?",
            (bloqueo_id, propietario_id, ahora.isoformat(timespec="minutes"))).fetchone()
        if fila is None:
            raise ReglaError("El bloqueo vigente no existe para tus plazas.")
        self.con.execute("DELETE FROM bloqueos WHERE id=?", (bloqueo_id,))
        return fila

    def ultimo_movimiento(self, reserva_id: int) -> str | None:
        return self.con.execute("SELECT MAX(ts) FROM historial WHERE reserva_id=?", (reserva_id,)).fetchone()[0]

    def ocupacion_sin_cierre(self, parking_id: int, reserva_id: int, inicio: str) -> bool:
        return self.con.execute(
            f"SELECT 1 FROM reservas WHERE parking_id=? AND id<>? AND estado IN ({EN_ACTIVOS})"
            " AND fin<=? LIMIT 1", (parking_id, reserva_id, inicio)
        ).fetchone() is not None

    def estacionamiento(self, parking_id: int) -> Estacionamiento:
        fila = self.con.execute("SELECT * FROM estacionamientos WHERE id=?", (parking_id,)).fetchone()
        if fila is None:
            raise ReglaError(f"No existe el estacionamiento {parking_id}.")
        return self._estacionamiento(fila)

    def estacionamientos(self, tipo: str, solo_liberados: bool = False) -> list[Estacionamiento]:
        filtro = " AND estado='liberado'" if solo_liberados else ""
        filas = self.con.execute(f"SELECT * FROM estacionamientos WHERE tipo=?{filtro} ORDER BY id", (tipo,))
        return [self._estacionamiento(f) for f in filas]

    def reserva_del_cliente(self, reserva_id: int, cliente_id: int) -> bool:
        return self.con.execute("SELECT 1 FROM reservas WHERE id=? AND cliente_id=?",
                                (reserva_id, cliente_id)).fetchone() is not None

    def reserva(self, reserva_id: int) -> Reserva:
        fila = self.con.execute("SELECT * FROM reservas WHERE id=?", (reserva_id,)).fetchone()
        if fila is None:
            raise ReglaError(f"No existe la reserva {reserva_id}.")
        return self._reserva(fila)

    def cliente_tiene_conflicto(self, cliente_id: int, periodo: Periodo) -> bool:
        inicio, fin = periodo.textos()
        return self.con.execute(
            "SELECT 1 FROM reservas WHERE cliente_id=? AND estado NOT IN ('cancelada','cerrada')"
            " AND inicio < ? AND fin > ?", (cliente_id, fin, inicio)).fetchone() is not None

    def hay_conflicto(self, parking_id: int, periodo: Periodo, excluir_reserva: int | None = None,
                      buffer_min: int = 0) -> bool:
        inicio, fin = periodo.textos()
        if buffer_min:
            desde = (periodo.inicio - timedelta(minutes=buffer_min)).isoformat(timespec="minutes")
            hasta = (periodo.fin + timedelta(minutes=buffer_min)).isoformat(timespec="minutes")
        else:
            desde, hasta = inicio, fin
        reservas = self.con.execute(
            f"SELECT 1 FROM reservas WHERE parking_id=? AND estado IN ({EN_ACTIVOS})"
            " AND id IS NOT ? AND inicio < ? AND fin > ?",
            (parking_id, excluir_reserva, hasta, desde)).fetchone()
        bloqueos = self.con.execute(
            "SELECT 1 FROM bloqueos WHERE parking_id=? AND inicio < ? AND fin > ?",
            (parking_id, fin, inicio)).fetchone()
        return reservas is not None or bloqueos is not None

    def reservas_en_conflicto(self, parking_id: int, periodo: Periodo,
                              buffer_min: int = 0, excluir_reserva: int | None = None) -> list[Reserva]:
        inicio, fin = periodo.textos()
        if buffer_min:
            desde = (periodo.inicio - timedelta(minutes=buffer_min)).isoformat(timespec="minutes")
            hasta = (periodo.fin + timedelta(minutes=buffer_min)).isoformat(timespec="minutes")
        else:
            desde, hasta = inicio, fin
        filas = self.con.execute(
            f"SELECT * FROM reservas WHERE parking_id=? AND estado IN ({EN_ACTIVOS})"
            " AND id IS NOT ? AND inicio < ? AND fin > ?",
            (parking_id, excluir_reserva, hasta, desde))
        return [self._reserva(f) for f in filas]

    def reservas_del_dia(self, parking_id: int, dia, excluir_reserva: int | None = None):
        desde = dia.isoformat()
        hasta = (dia + timedelta(days=1)).isoformat()
        return list(self.con.execute(
            f"SELECT inicio, fin FROM reservas WHERE parking_id=? AND estado IN ({EN_ACTIVOS})"
            " AND id IS NOT ? AND inicio < ? AND fin > ?",
            (parking_id, excluir_reserva, hasta, desde)))

    def bloqueos_del_dia(self, parking_id: int, dia):
        desde = dia.isoformat()
        hasta = (dia + timedelta(days=1)).isoformat()
        return list(self.con.execute(
            "SELECT inicio, fin FROM bloqueos WHERE parking_id=? AND inicio < ? AND fin > ?",
            (parking_id, hasta, desde)))

    def horarios(self, parking_id: int):
        return list(self.con.execute(
            "SELECT dia, desde, hasta FROM horarios WHERE parking_id=? ORDER BY dia, desde",
            (parking_id,)))

    def tiene_horario(self, parking_id: int) -> bool:
        return self.con.execute(
            "SELECT 1 FROM horarios WHERE parking_id=? LIMIT 1", (parking_id,)).fetchone() is not None

    def datos_estacionamiento(self, parking_id: int) -> tuple[str, str]:
        fila = self.con.execute("SELECT nombre, ubicacion FROM estacionamientos WHERE id=?",
                                (parking_id,)).fetchone()
        return (fila["nombre"] or "", fila["ubicacion"] or "") if fila else ("", "")

    def actualizar_estacionamiento(self, parking_id: int, nombre: str, ubicacion: str) -> None:
        self.con.execute("UPDATE estacionamientos SET nombre=?, ubicacion=? WHERE id=?",
                         (nombre, ubicacion, parking_id))

    def quitar_horarios(self, parking_id: int, dias: list[int]) -> int:
        if not dias:
            return 0
        marcas = ",".join("?" * len(dias))
        fila = self.con.execute(
            f"DELETE FROM horarios WHERE parking_id=? AND dia IN ({marcas})",
            (parking_id, *dias))
        return fila.rowcount

    def reemplazar_horario(self, parking_id: int, dia: int, desde: str, hasta: str) -> None:
        self.con.execute("DELETE FROM horarios WHERE parking_id=? AND dia=?", (parking_id, dia))
        self.con.execute(
            "INSERT INTO horarios (parking_id, dia, desde, hasta) VALUES (?,?,?,?)",
            (parking_id, dia, desde, hasta))

    def reserva_que_cubre(self, parking_id: int, momento: datetime) -> Reserva | None:
        texto = momento.isoformat(timespec="minutes")
        fila = self.con.execute(
            f"SELECT * FROM reservas WHERE parking_id=? AND estado IN ({EN_ACTIVOS})"
            " AND inicio <= ? AND fin > ?", (parking_id, texto, texto)).fetchone()
        return self._reserva(fila) if fila else None

    def crear_reserva(self, cliente_id: int, periodo: Periodo, monto: int,
                      garantia: int = 0, origen: str = "real") -> int:
        inicio, fin = periodo.textos()
        cur = self.con.execute(
            "INSERT INTO reservas (parking_id, cliente_id, inicio, fin, estado, monto,"
            " garantia, origen) VALUES (NULL, ?, ?, ?, 'pendiente', ?, ?, ?)",
            (cliente_id, inicio, fin, monto, garantia, origen))
        return cur.lastrowid

    def guardar(self, reserva: Reserva) -> None:
        self.con.execute(
            "UPDATE reservas SET parking_id=?, estado=?, garantia=?, llegada=? WHERE id=?",
            (reserva.parking_id, reserva.estado, reserva.garantia, reserva.llegada, reserva.id))

    def credito_por_reubicacion(self, reserva_id: int) -> int:
        return self.con.execute(
            "SELECT COALESCE(SUM(valor), 0) FROM historial WHERE reserva_id=? AND evento='vuelvo_ahora'",
            (reserva_id,),
        ).fetchone()[0]

    def saldo(self, cliente_id: int) -> int:
        fila = self.con.execute("SELECT credito FROM clientes WHERE id=?", (cliente_id,)).fetchone()
        return fila[0] if fila else 0

    def mover(self, cliente_id: int, monto: int, tipo: str, ahora: datetime,
              reserva_id: int | None = None, detalle: str = "") -> None:
        """Aplica un movimiento al saldo y lo deja registrado."""
        self.con.execute("UPDATE clientes SET credito = credito + ? WHERE id=?", (monto, cliente_id))
        self.con.execute(
            "INSERT INTO movimientos (ts, cliente_id, reserva_id, tipo, monto, detalle)"
            " VALUES (?,?,?,?,?,?)",
            (ahora.isoformat(timespec="minutes"), cliente_id, reserva_id, tipo, monto, detalle))

    def agregar_bloqueo(self, parking_id: int, periodo: Periodo, motivo: str) -> None:
        inicio, fin = periodo.textos()
        self.con.execute("INSERT INTO bloqueos (parking_id, inicio, fin, motivo) VALUES (?,?,?,?)",
                         (parking_id, inicio, fin, motivo))

    def quitar_bloqueos_vigentes(self, parking_id: int, desde: datetime) -> None:
        self.con.execute("DELETE FROM bloqueos WHERE parking_id=? AND fin > ?",
                         (parking_id, desde.isoformat(timespec="minutes")))

    def marcar_liberado(self, parking_id: int) -> None:
        self.con.execute("UPDATE estacionamientos SET estado='liberado' WHERE id=?", (parking_id,))

    def marcar_bloqueado(self, parking_id: int) -> None:
        self.con.execute("UPDATE estacionamientos SET estado='bloqueado' WHERE id=?", (parking_id,))

    def registrar(self, evento: str, ahora: datetime, **datos) -> None:
        registrar(self.con, evento, ahora, confirmar=self.autoconfirmar, **datos)

    def confirmar(self) -> None:
        if self.autoconfirmar:
            self.con.commit()
