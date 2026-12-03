"""Reglas de negocio: las 6 funcionalidades del sistema, expresadas sobre las entidades del dominio."""

from datetime import datetime, timedelta

from . import tarifa
from .acceso import emitir_acceso
from .modelos import Estacionamiento, Periodo, ReglaError, Reserva
from .repositorio import Repositorio

DURACION_MIN, DURACION_MAX = 60, 120
ANTICIPACION_MIN = timedelta(minutes=15)
ANTICIPACION_MAX = timedelta(days=7)

__all__ = ["Sistema", "ReglaError"]


def _pesos(valor: int) -> str:
    return "$" + f"{int(valor):,}".replace(",", ".")


class Sistema:
    """Operaciones del propietario, el cliente y el administrador sobre una base de datos."""

    def __init__(self, con, autoconfirmar: bool = True):
        self.repo = Repositorio(con, autoconfirmar)

    # consultas de disponibilidad

    def hay_conflicto(
        self,
        parking_id: int,
        inicio: datetime,
        fin: datetime,
        excluir_reserva: int | None = None,
    ) -> bool:
        return self.repo.hay_conflicto(
            parking_id,
            Periodo(inicio, fin),
            excluir_reserva,
            buffer_min=tarifa.BUFFER_MIN,
        )

    def estacionamientos_compatibles(
        self, inicio: datetime, fin: datetime
    ) -> list[int]:
        return self._compatibles(Periodo(inicio, fin))

    def _ofertadas(self) -> list[Estacionamiento]:
        return self.repo.estacionamientos("normal", solo_liberados=True)

    def _compatibles(self, periodo: Periodo) -> list[int]:
        return [plaza for _, plaza in self._candidatos(periodo)]

    def _propio(self, parking_id: int, propietario_id: int | None) -> Estacionamiento:
        e = self.repo.estacionamiento(parking_id)
        if e.es_comodin:
            raise ReglaError("Los comodines no tienen propietario.")
        if propietario_id is not None and e.propietario_id != propietario_id:
            raise ReglaError("Ese estacionamiento pertenece a otro propietario.")
        return e

    def _apto(self, parking_id: int, reserva: Reserva, permitir_comodin: bool) -> None:
        e = self.repo.estacionamiento(parking_id)
        if not e.esta_liberado:
            raise ReglaError("El estacionamiento no está liberado.")
        if e.es_comodin and not permitir_comodin:
            raise ReglaError("Los comodines solo se usan como reubicación.")
        if self._hueco(parking_id, reserva.periodo, excluir=reserva.id) is None:
            raise ReglaError("El estacionamiento no está disponible en ese horario.")

    def _comodin_libre(self, reserva: Reserva) -> int | None:
        for c in self.repo.estacionamientos("comodin"):
            if not self.repo.hay_conflicto(
                c.id, reserva.periodo, excluir_reserva=reserva.id
            ):
                return c.id
        return None

    def _registrar(
        self, evento: str, ahora: datetime, reserva: Reserva, **datos
    ) -> None:
        inicio, fin = reserva.periodo.textos()
        datos.setdefault("parking_id", reserva.parking_id)
        datos.setdefault("estado", reserva.estado)
        self.repo.registrar(
            evento,
            ahora,
            reserva_id=reserva.id,
            cliente_id=reserva.cliente_id,
            inicio=inicio,
            fin=fin,
            **datos,
        )

    def _validar_secuencia(self, reserva: Reserva, ahora: datetime) -> None:
        ultimo = self.repo.ultimo_movimiento(reserva.id)
        if ultimo and ahora < datetime.fromisoformat(ultimo).replace(tzinfo=None):
            raise ReglaError("La hora es anterior al último movimiento de la reserva.")

    def _validar_asignacion(
        self, reserva: Reserva, plaza: int, ahora: datetime
    ) -> None:
        self._validar_secuencia(reserva, ahora)
        if ahora >= reserva.periodo.fin:
            raise ReglaError("La reserva ya venció.")

        if ahora >= reserva.periodo.inicio and self.repo.ocupacion_sin_cierre(
            plaza, reserva.id, reserva.periodo.inicio.isoformat(timespec="minutes")
        ):
            raise ReglaError(
                "La plaza tiene una reserva anterior sin salida registrada."
            )

    def _credito_pendiente(self, reserva: Reserva, monto: int) -> int:
        return max(0, monto - self.repo.credito_por_reubicacion(reserva.id))

    # cliente

    def _validar_reserva(
        self, cliente_id: int, periodo: Periodo, ahora: datetime
    ) -> tuple[int, int]:
        """Reglas comunes a la reserva manual y automatica; devuelve monto y garantia."""
        if not self.repo.existe_cliente(cliente_id):
            raise ReglaError(f"No existe el cliente {cliente_id}.")
        if not DURACION_MIN <= periodo.minutos <= DURACION_MAX:
            raise ReglaError("La reserva debe durar entre 1 y 2 horas.")
        if periodo.inicio.date() != periodo.fin.date():
            raise ReglaError("La reserva debe comenzar y terminar el mismo día.")
        anticipacion = periodo.inicio - ahora
        if anticipacion < ANTICIPACION_MIN:
            raise ReglaError(
                "La reserva debe comenzar al menos 15 minutos después de ahora."
            )
        if anticipacion > ANTICIPACION_MAX:
            raise ReglaError(
                "La reserva puede solicitarse con un máximo de 7 días de anticipación."
            )
        if self.repo.cliente_tiene_conflicto(cliente_id, periodo):
            raise ReglaError("Ya tienes una reserva o solicitud en esa franja.")
        if not any(self._cubre(e.id, periodo) for e in self._ofertadas()):
            raise ReglaError("No hay estacionamientos disponibles para ese periodo.")
        monto = tarifa.monto(periodo.inicio, periodo.fin)
        deposito = tarifa.garantia(monto)
        saldo = self.repo.saldo(cliente_id)
        if saldo < monto + deposito:
            raise ReglaError(
                f"Saldo insuficiente: la reserva cuesta {_pesos(monto)} y la garantía "
                f"{_pesos(deposito)}, y tu saldo es {_pesos(saldo)}. "
                "Pide una recarga en Administración."
            )
        return monto, deposito

    def _crear_y_cobrar(
        self,
        cliente_id: int,
        periodo: Periodo,
        monto: int,
        deposito: int,
        ahora: datetime,
    ) -> int:
        reserva_id = self.repo.crear_reserva(cliente_id, periodo, monto, deposito)
        self.repo.mover(
            cliente_id,
            -(monto + deposito),
            "pago_reserva",
            ahora,
            reserva_id,
            f"monto {monto} + garantia {deposito}",
        )
        self._registrar(
            "creada",
            ahora,
            Reserva(
                reserva_id, None, cliente_id, periodo, "pendiente", monto, deposito
            ),
            valor=monto,
        )
        return reserva_id

    def reservar(
        self, cliente_id: int, inicio: datetime, fin: datetime, ahora: datetime
    ) -> int:
        if fin <= inicio:
            raise ReglaError("El término debe ser posterior al inicio.")
        periodo = Periodo(inicio, fin)
        monto, deposito = self._validar_reserva(cliente_id, periodo, ahora)
        if not self._candidatos(periodo):
            raise ReglaError("No hay plaza libre en esa franja: no se cobra nada.")
        return self._crear_y_cobrar(cliente_id, periodo, monto, deposito, ahora)

    def saldo(self, cliente_id: int) -> int:
        return self.repo.saldo(cliente_id)

    def cargar_saldo(
        self, cliente_id: int, monto: int, ahora: datetime, detalle: str = "recarga"
    ) -> int:
        """Registra una recarga, o el reembolso manual de Administracion."""
        if not self.repo.existe_cliente(cliente_id):
            raise ReglaError(f"No existe el cliente {cliente_id}.")
        if monto <= 0:
            raise ReglaError("El monto debe ser positivo.")
        self.repo.mover(cliente_id, monto, "recarga", ahora, None, detalle)
        return self.repo.saldo(cliente_id)

    def registrar_llegada(
        self, reserva_id: int, ahora: datetime, cliente_id: int | None = None
    ) -> int:
        """El cliente llega a la hora o antes: la garantia vuelve como credito."""
        r = self.repo.reserva(reserva_id)
        if cliente_id is not None and r.cliente_id != cliente_id:
            raise ReglaError("La reserva no está en tu cuenta.")
        if r.estado not in ("confirmada", "reubicada"):
            raise ReglaError(f"No se registra llegada de una reserva {r.estado}.")
        if r.llego:
            raise ReglaError("La llegada ya estaba registrada.")
        if ahora < r.periodo.inicio - timedelta(hours=2):
            raise ReglaError("Faltan más de dos horas para el inicio de la reserva.")
        limite = r.periodo.inicio + timedelta(minutes=tarifa.TOLERANCIA_LLEGADA_MIN)
        if ahora > limite:
            raise ReglaError(
                f"Pasó la tolerancia de {tarifa.TOLERANCIA_LLEGADA_MIN} minutos. "
                "Administración debe registrar la no presentación."
            )
        r.llegada = ahora.isoformat(timespec="minutes")
        self.repo.guardar(r)
        if r.garantia:
            self.repo.mover(
                r.cliente_id,
                r.garantia,
                "garantia_devuelta",
                ahora,
                r.id,
                "llegada a tiempo",
            )
        self._registrar(
            "llegada", ahora, r, valor=r.garantia, detalle="garantía devuelta"
        )
        return r.garantia

    def calcular_cancelacion(self, reserva: Reserva, ahora: datetime) -> int:
        if reserva.estado not in ("pendiente", "confirmada", "reubicada"):
            raise ReglaError(f"No se puede cancelar una reserva {reserva.estado}.")
        self._validar_secuencia(reserva, ahora)
        if reserva.estado == "pendiente":
            total = reserva.monto + reserva.garantia
        else:
            total = reserva.garantia + reserva.reembolso(ahora)
        return self._credito_pendiente(reserva, total)

    def cancelar(self, reserva_id: int, ahora: datetime, detalle: str = "") -> int:
        r = self.repo.reserva(reserva_id)
        devuelto = self.calcular_cancelacion(r, ahora)
        r.estado = "cancelada"
        self.repo.guardar(r)
        self.repo.mover(
            r.cliente_id,
            devuelto,
            "reembolso",
            ahora,
            r.id,
            detalle or "cancelación del cliente",
        )
        self._registrar("cancelada", ahora, r, valor=devuelto, detalle=detalle)
        return devuelto

    # propietario

    def liberar(
        self, parking_id: int, ahora: datetime, propietario_id: int | None = None
    ) -> None:
        """Deja el estacionamiento disponible y quita sus bloqueos que siguen vigentes."""
        self._propio(parking_id, propietario_id)
        self.repo.quitar_bloqueos_vigentes(parking_id, ahora)
        self.repo.marcar_liberado(parking_id)
        self.repo.registrar("liberado", ahora, parking_id=parking_id, estado="liberado")

    def publicar(self, parking_id: int, propietario_id: int, ahora: datetime) -> None:
        self._propio(parking_id, propietario_id)
        self.repo.marcar_liberado(parking_id)
        self.repo.registrar("liberado", ahora, parking_id=parking_id, estado="liberado")

    def retirar(self, parking_id: int, propietario_id: int, ahora: datetime) -> None:
        """Deja de aceptar reservas nuevas; las reservas ya confirmadas se mantienen."""
        self._propio(parking_id, propietario_id)
        self.repo.marcar_bloqueado(parking_id)
        self.repo.registrar(
            "retirado", ahora, parking_id=parking_id, estado="bloqueado"
        )

    def quitar_bloqueo(
        self, bloqueo_id: int, propietario_id: int, ahora: datetime
    ) -> None:
        b = self.repo.quitar_bloqueo(bloqueo_id, propietario_id, ahora)
        self.repo.registrar(
            "bloqueo_retirado",
            ahora,
            parking_id=b["parking_id"],
            inicio=b["inicio"],
            fin=b["fin"],
            detalle=b["motivo"] or "",
        )

    def bloquear(
        self,
        parking_id: int,
        inicio: datetime,
        fin: datetime,
        motivo: str,
        ahora: datetime,
        propietario_id: int | None = None,
    ) -> list[int]:
        """El propietario tiene prioridad: reubica las reservas afectadas o las cancela con reembolso total."""
        original = self._propio(parking_id, propietario_id)
        if fin <= inicio:
            raise ReglaError("El término debe ser posterior al inicio.")
        periodo = Periodo(inicio, fin)
        afectadas = self.repo.reservas_en_conflicto(parking_id, periodo)
        for reserva in afectadas:
            self._validar_secuencia(reserva, ahora)
        self.repo.agregar_bloqueo(parking_id, periodo, motivo)
        ini, fi = periodo.textos()
        self.repo.registrar(
            "bloqueado",
            ahora,
            parking_id=parking_id,
            inicio=ini,
            fin=fi,
            estado="bloqueado",
            detalle=motivo,
        )
        for r in afectadas:
            comodin = self._comodin_libre(r)
            if comodin is not None:
                r.parking_id, r.estado = comodin, "reubicada"
                self.repo.guardar(r)
                self._registrar(
                    "reubicada",
                    ahora,
                    r,
                    parking_id=parking_id,
                    propietario_id=original.propietario_id,
                    detalle=f"desde {parking_id} a {comodin}: {motivo}",
                )
            else:
                r.estado = "cancelada"
                devuelto = self._credito_pendiente(r, r.monto + r.garantia)
                self.repo.guardar(r)
                self.repo.mover(
                    r.cliente_id, devuelto, "reembolso", ahora, r.id, "sin comodin"
                )
                self._registrar(
                    "cancelada", ahora, r, valor=devuelto, detalle="sin comodin"
                )
        self.repo.confirmar()
        return [r.id for r in afectadas]

    def vuelvo_ahora(
        self, parking_id: int, ahora: datetime, propietario_id: int | None = None
    ) -> int:
        self._propio(parking_id, propietario_id)
        r = self.repo.reserva_que_cubre(parking_id, ahora)
        if r is None:
            raise ReglaError(
                "No hay una reserva en curso en ese estacionamiento. Usa Bloquear para impedir reservas."
            )
        self.bloquear(
            parking_id, ahora, r.periodo.fin, "vuelvo ahora", ahora, propietario_id
        )
        r = self.repo.reserva(r.id)
        if r.estado == "cancelada":  # sin comodin: bloquear ya abono el saldo
            return self._credito_pendiente(r, r.monto + r.garantia)
        credito = self._credito_pendiente(
            r, tarifa.monto(ahora, r.periodo.fin) + r.garantia
        )
        self.repo.mover(
            r.cliente_id, credito, "credito_reubicacion", ahora, r.id, "vuelvo ahora"
        )
        self._registrar("vuelvo_ahora", ahora, r, parking_id=parking_id, valor=credito)
        return credito

    # asignacion automatica, horario del propietario y cambio de plaza

    @staticmethod
    def _minutos_hora(texto: str) -> int:
        return int(texto[:2]) * 60 + int(texto[3:5])

    @staticmethod
    def _tramo_del_dia(inicio: str, fin: str, dia) -> tuple[int, int]:
        texto = dia.isoformat()
        desde = (
            0 if inicio[:10] < texto else int(inicio[11:13]) * 60 + int(inicio[14:16])
        )
        hasta = 1440 if fin[:10] > texto else int(fin[11:13]) * 60 + int(fin[14:16])
        return desde, hasta

    def _tramos(self, parking_id: int, dia: int) -> list[tuple[int, int]] | None:
        """Franjas declaradas por el propietario para ese dia; None si no declaro horario."""
        filas = self.repo.horarios(parking_id)
        if not filas:
            return None
        return sorted(
            (self._minutos_hora(f["desde"]), self._minutos_hora(f["hasta"]))
            for f in filas
            if f["dia"] == dia
        )

    def _cubre(self, parking_id: int, periodo: Periodo) -> bool:
        """El horario declarado del propietario admite la franja (sin mirar ocupacion)."""
        if periodo.inicio.date() != periodo.fin.date():
            return False
        tramos = self._tramos(parking_id, periodo.inicio.weekday())
        if tramos is None:
            return True
        objetivo = (
            periodo.inicio.hour * 60 + periodo.inicio.minute,
            periodo.fin.hour * 60 + periodo.fin.minute,
        )
        return any(a <= objetivo[0] and objetivo[1] <= b for a, b in tramos)

    def _hueco(
        self, parking_id: int, periodo: Periodo, excluir: int | None = None
    ) -> int | None:
        """Minutos libres continuos alrededor de la franja, dentro del horario declarado.

        Es la medida del mejor ajuste: se elige la plaza cuyo hueco sea el mas pequeno
        que aun admite la reserva, para no gastar la ventana larga en una reserva corta.
        """
        inicio, fin = periodo.inicio, periodo.fin
        if fin.date() != inicio.date():
            return None
        tramos = self._tramos(parking_id, inicio.weekday())
        if tramos is None:
            tramos = [(0, 1440)]
        objetivo = (inicio.hour * 60 + inicio.minute, fin.hour * 60 + fin.minute)
        if not any(a <= objetivo[0] and objetivo[1] <= b for a, b in tramos):
            return None
        ocupados = []
        for fila in self.repo.reservas_del_dia(parking_id, inicio.date(), excluir):
            a, b = self._tramo_del_dia(fila["inicio"], fila["fin"], inicio.date())
            ocupados.append((a - tarifa.BUFFER_MIN, b + tarifa.BUFFER_MIN))
        for fila in self.repo.bloqueos_del_dia(parking_id, inicio.date()):
            a, b = self._tramo_del_dia(fila["inicio"], fila["fin"], inicio.date())
            ocupados.append((a, b))
        for a, b in tramos:
            libres = [(a, b)]
            for x, y in ocupados:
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
                if c <= objetivo[0] and objetivo[1] <= d:
                    return d - c
        return None

    def _candidatos(
        self, periodo: Periodo, excluir: int | None = None
    ) -> list[tuple[int, int]]:
        candidatos = []
        for e in self._ofertadas():
            hueco = self._hueco(e.id, periodo, excluir)
            if hueco is None:
                continue
            if self.repo.hay_conflicto(
                e.id, periodo, excluir_reserva=excluir, buffer_min=tarifa.BUFFER_MIN
            ):
                continue
            candidatos.append((hueco, e.id))
        return sorted(candidatos)

    def _elegir(self, periodo: Periodo, excluir: int | None = None) -> int | None:
        candidatos = self._candidatos(periodo, excluir)
        return candidatos[0][1] if candidatos else None

    def _movible(self, reserva: Reserva, ahora: datetime) -> bool:
        if (
            reserva.estado not in ("confirmada", "reubicada")
            or reserva.parking_id is None
        ):
            return False
        if self.repo.estacionamiento(reserva.parking_id).es_comodin:
            return False
        return reserva.periodo.inicio - ahora >= timedelta(minutes=tarifa.CAMBIO_MIN)

    def _reacomodar(self, reserva: Reserva, ahora: datetime) -> int | None:
        """Libera una plaza moviendo una reserva cambiable a otra ventana compatible."""
        plazas = [e.id for e in self._ofertadas()]
        for plaza in plazas:
            for victima in self.repo.reservas_en_conflicto(
                plaza,
                reserva.periodo,
                buffer_min=tarifa.BUFFER_MIN,
                excluir_reserva=reserva.id,
            ):
                if not self._movible(victima, ahora):
                    continue
                for destino in plazas:
                    if destino == plaza:
                        continue
                    if (
                        self._hueco(destino, victima.periodo, excluir=victima.id)
                        is None
                    ):
                        continue
                    origen = victima.parking_id
                    victima.parking_id = destino
                    self.repo.guardar(victima)
                    if (
                        self._hueco(plaza, reserva.periodo, excluir=reserva.id)
                        is not None
                    ):
                        self._registrar(
                            "reacomodada",
                            ahora,
                            victima,
                            valor=victima.monto,
                            detalle=f"desde {origen} a {destino}",
                        )
                        return plaza
                    victima.parking_id = origen
                    self.repo.guardar(victima)
        return None

    def asignar_automatico(self, reserva_id: int, ahora: datetime) -> int | None:
        """Confirma en la plaza de mejor ajuste; si no cabe, reacomoda las movibles."""
        r = self.repo.reserva(reserva_id)
        if r.estado != "pendiente":
            raise ReglaError(
                f"Solo se asignan reservas pendientes (esta está {r.estado})."
            )
        self._validar_secuencia(r, ahora)
        if ahora >= r.periodo.fin:
            raise ReglaError("La reserva ya venció.")
        plaza = self._elegir(r.periodo)
        detalle = "asignacion automatica"
        if plaza is None:
            plaza = self._reacomodar(r, ahora)
            detalle = "asignacion automatica con reacomodo"
        if plaza is None:
            return None
        r.parking_id, r.estado = plaza, "confirmada"
        self.repo.guardar(r)
        self._registrar("asignada", ahora, r, valor=r.monto, detalle=detalle)
        return plaza

    def reservar_automatico(
        self, cliente_id: int, inicio: datetime, fin: datetime, ahora: datetime
    ) -> tuple[int, int]:
        """Reserva y confirma en la misma operacion; si no hay plaza no se cobra nada."""
        if fin <= inicio:
            raise ReglaError("El término debe ser posterior al inicio.")
        periodo = Periodo(inicio, fin)
        self._validar_reserva(cliente_id, periodo, ahora)
        plaza = self._elegir(periodo)
        if plaza is None:
            plaza = self._reacomodar(
                Reserva(0, None, cliente_id, periodo, "pendiente", 0, 0), ahora
            )
            if plaza is None:
                raise ReglaError(
                    "No hay plaza disponible para esa franja: no se cobra nada. "
                    "Prueba otra hora o pide una recarga cuando se libere una ventana."
                )
        reserva_id = self.reservar(cliente_id, inicio, fin, ahora)
        self.asignar_automatico(reserva_id, ahora)
        return reserva_id, plaza

    def cambiar_plaza(
        self, reserva_id: int, ahora: datetime, cliente_id: int | None = None
    ) -> int:
        """Cambia a la plaza de mejor ajuste hasta CAMBIO_MIN minutos antes del inicio."""
        r = self.repo.reserva(reserva_id)
        if cliente_id is not None and r.cliente_id != cliente_id:
            raise ReglaError("La reserva no está en tu cuenta.")
        if r.estado not in ("confirmada", "reubicada"):
            raise ReglaError(f"No se cambia la plaza de una reserva {r.estado}.")
        limite = r.periodo.inicio - timedelta(minutes=tarifa.CAMBIO_MIN)
        if ahora > limite:
            raise ReglaError(
                f"El cambio de plaza se permite hasta {tarifa.CAMBIO_MIN} minutos antes del inicio."
            )
        alternativas = [
            (h, p)
            for h, p in self._candidatos(r.periodo, excluir=r.id)
            if p != r.parking_id
        ]
        if not alternativas:
            raise ReglaError("No hay otra plaza disponible para ese horario.")
        origen = r.parking_id
        r.parking_id = alternativas[0][1]
        self.repo.guardar(r)
        self._registrar(
            "cambio_plaza",
            ahora,
            r,
            valor=r.monto,
            detalle=f"desde {origen} a {r.parking_id} (mejor ajuste)",
        )
        return r.parking_id

    def editar_estacionamiento(
        self,
        parking_id: int,
        ahora: datetime,
        nombre: str = "",
        ubicacion: str = "",
        propietario_id: int | None = None,
    ) -> tuple[str, str]:
        """El propietario corrige el nombre y la ubicacion de su plaza."""
        self._propio(parking_id, propietario_id)
        actual_nombre, actual_ubicacion = self.repo.datos_estacionamiento(parking_id)
        nombre = nombre.strip()[:60] or actual_nombre
        ubicacion = ubicacion.strip()[:80] or actual_ubicacion
        if not all(c.isprintable() for c in nombre + ubicacion):
            raise ReglaError(
                "El nombre y la ubicacion no admiten caracteres de control."
            )
        if len(nombre) == 1:
            raise ReglaError(
                "El nombre debe tener al menos 2 caracteres o quedar vacio."
            )
        self.repo.actualizar_estacionamiento(parking_id, nombre, ubicacion)
        detalle = (
            " · ".join(parte for parte in (nombre, ubicacion) if parte) or "sin nombre"
        )
        self.repo.registrar(
            "plaza_editada", ahora, parking_id=parking_id, detalle=detalle
        )
        return nombre, ubicacion

    def quitar_horarios(
        self, parking_id: int, dias, ahora: datetime, propietario_id: int | None = None
    ) -> int:
        """Retira la ventana declarada de esos dias; sin filas la plaza vuelve a 24 h."""
        self._propio(parking_id, propietario_id)
        dias = sorted({int(dia) for dia in dias})
        if not dias:
            raise ReglaError("Marca al menos un día para quitar.")
        if any(not 0 <= dia <= 6 for dia in dias):
            raise ReglaError("El día debe estar entre 0 (lunes) y 6 (domingo).")
        quitados = self.repo.quitar_horarios(parking_id, dias)
        if quitados:
            self.repo.registrar(
                "horario_retirado",
                ahora,
                parking_id=parking_id,
                detalle="dias " + ", ".join(str(d) for d in dias),
            )
        return quitados

    def definir_horarios(
        self,
        parking_id: int,
        dias,
        desde: str,
        hasta: str,
        ahora: datetime,
        propietario_id: int | None = None,
    ) -> list[int]:
        """Aplica la misma ventana a varios dias de la semana en un solo paso."""
        dias = sorted({int(dia) for dia in dias})
        if not dias:
            raise ReglaError("Marca al menos un día de la semana.")
        if any(not 0 <= dia <= 6 for dia in dias):
            raise ReglaError("El día debe estar entre 0 (lunes) y 6 (domingo).")
        for dia in dias:
            self.definir_horario(parking_id, dia, desde, hasta, ahora, propietario_id)
        return dias

    def definir_horario(
        self,
        parking_id: int,
        dia: int,
        desde: str,
        hasta: str,
        ahora: datetime,
        propietario_id: int | None = None,
    ) -> None:
        """El propietario declara su ventana disponible para un dia de la semana."""
        self._propio(parking_id, propietario_id)
        try:
            a, b = self._minutos_hora(desde), self._minutos_hora(hasta)
            datetime.strptime(desde, "%H:%M")
            datetime.strptime(hasta, "%H:%M")
        except ValueError as error:
            raise ReglaError("Usa horas en formato HH:MM.") from error
        if not 0 <= dia <= 6:
            raise ReglaError("El día debe estar entre 0 (lunes) y 6 (domingo).")
        if not 0 <= a < b <= 1440:
            raise ReglaError(
                "El horario debe cumplir desde < hasta dentro del mismo día."
            )
        self.repo.reemplazar_horario(parking_id, dia, desde, hasta)
        self.repo.registrar(
            "horario_definido",
            ahora,
            parking_id=parking_id,
            estado="disponible",
            detalle=f"día {dia} de {desde} a {hasta}",
        )

    # administrador
    def crear_usuario(self, tipo: str, nombre: str) -> int:
        nombre = nombre.strip()
        if not nombre.isprintable() or not any(letra.isalpha() for letra in nombre):
            raise ReglaError("Escribe un nombre válido.")
        return self.repo.crear_usuario(tipo, nombre)

    def alta_automatica(
        self, rol: str, nombre: str, clave: str, ahora: datetime
    ) -> int:
        """Crea la cuenta y su acceso en el mismo paso, sin cola de aprobacion.

        La cuenta nace sin plazas: vincular una plaza sigue siendo potestad de
        Administracion, que es donde esta el riesgo real.
        """
        if rol not in ("cliente", "propietario"):
            raise ReglaError("El tipo de cuenta debe ser cliente o propietario.")
        usuario = self.crear_usuario(rol, nombre)
        emitir_acceso(self.repo.con, rol, usuario, clave)
        self.repo.registrar(
            "cuenta_creada",
            ahora,
            cliente_id=usuario if rol == "cliente" else None,
            propietario_id=usuario if rol == "propietario" else None,
            detalle=f"alta automatica de {rol}",
        )
        return usuario

    def crear_estacionamiento(
        self,
        propietario_id: int,
        ahora: datetime,
        nombre: str = "",
        ubicacion: str = "",
    ) -> int:
        nombre = nombre.strip()[:60]
        ubicacion = ubicacion.strip()[:80]
        plaza = self.repo.crear_estacionamiento(propietario_id, nombre, ubicacion)
        self.repo.registrar(
            "plaza_creada",
            ahora,
            parking_id=plaza,
            estado="bloqueado",
            detalle=" · ".join(parte for parte in (nombre, ubicacion) if parte),
        )
        return plaza

    def asignar(self, reserva_id: int, parking_id: int, ahora: datetime) -> None:
        r = self.repo.reserva(reserva_id)
        if r.estado != "pendiente":
            raise ReglaError(
                f"Solo se asignan reservas pendientes (esta está {r.estado})."
            )
        self._validar_asignacion(r, parking_id, ahora)
        self._apto(parking_id, r, permitir_comodin=False)
        r.parking_id, r.estado = parking_id, "confirmada"
        self.repo.guardar(r)
        self._registrar("asignada", ahora, r, valor=r.monto)

    def reasignar(
        self, reserva_id: int, nuevo_parking_id: int, ahora: datetime
    ) -> None:
        r = self.repo.reserva(reserva_id)
        if r.estado not in ("confirmada", "reubicada"):
            raise ReglaError(f"No se puede reasignar una reserva {r.estado}.")
        if nuevo_parking_id == r.parking_id:
            raise ReglaError("La reserva ya está en ese estacionamiento.")
        self._validar_asignacion(r, nuevo_parking_id, ahora)
        self._apto(nuevo_parking_id, r, permitir_comodin=True)
        origen = r.parking_id
        r.parking_id = nuevo_parking_id
        self.repo.guardar(r)
        self._registrar(
            "reasignada", ahora, r, valor=r.monto, detalle=f"desde {origen}"
        )

    def registrar_no_presentacion(self, reserva_id: int, ahora: datetime) -> int:
        """Sin llegada tras la tolerancia: se retiene la garantia y el monto queda a favor."""
        r = self.repo.reserva(reserva_id)
        if r.estado not in ("confirmada", "reubicada"):
            raise ReglaError(
                f"No se registra no presentación de una reserva {r.estado}."
            )
        if r.llego:
            raise ReglaError(
                "El cliente sí registró llegada: no corresponde la no presentación."
            )
        limite = r.periodo.inicio + timedelta(minutes=tarifa.TOLERANCIA_LLEGADA_MIN)
        if ahora < limite:
            raise ReglaError(
                f"Todavía está dentro de la tolerancia de {tarifa.TOLERANCIA_LLEGADA_MIN} minutos."
            )
        r.estado = "cancelada"
        self.repo.guardar(r)
        if r.monto:
            self.repo.mover(
                r.cliente_id,
                r.monto,
                "devolucion_monto",
                ahora,
                r.id,
                "no presentación: monto devuelto como crédito",
            )
        self._registrar(
            "no_presentacion",
            ahora,
            r,
            valor=r.garantia,
            detalle="garantía retenida; monto devuelto como crédito",
        )
        return r.garantia

    def registrar_salida(self, reserva_id: int, ahora: datetime) -> int:
        r = self.repo.reserva(reserva_id)
        if not r.esta_activa:
            raise ReglaError(f"No se puede cerrar una reserva {r.estado}.")
        if ahora < r.periodo.inicio:
            raise ReglaError(
                "No se puede registrar la salida antes del inicio de la reserva."
            )
        self._validar_secuencia(r, ahora)
        recargo = r.recargo(ahora)
        r.estado = "cerrada"
        self.repo.guardar(r)
        if recargo:
            self.repo.mover(
                r.cliente_id,
                -recargo,
                "recargo",
                ahora,
                r.id,
                f"atraso {r.atraso_minutos(ahora)} min",
            )
        self._registrar(
            "cerrada",
            ahora,
            r,
            valor=recargo,
            detalle=f"atraso {r.atraso_minutos(ahora)} min",
        )
        return recargo
