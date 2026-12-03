"""Historial ficticio de demostracion para el dashboard.

Genera operaciones de dias pasados con las mismas reglas del sistema: bloques de
30 minutos, duraciones de 60 a 120 minutos, una sola reserva por plaza y franja,
precio por banda y cierre con salida registrada. Todo queda con origen
'ficticio' para poder separarlo de las observaciones reales.
"""

import random
from datetime import datetime, time, timedelta

from .db import registrar
from .tarifa import banda, monto

DEMANDA = {"Valle AM": 0.35, "Punta Oficina": 0.6, "Valle PM": 0.4, "Nocturna": 0.12}


def generar(con, ahora: datetime, dias: int = 30, semilla: int = 7) -> int:
    """Reemplaza el historial ficticio anterior por uno nuevo y devuelve el total."""
    rng = random.Random(semilla)
    con.execute("DELETE FROM historial WHERE origen='ficticio'")
    con.execute("DELETE FROM reservas WHERE origen='ficticio'")
    clientes = [fila[0] for fila in con.execute("SELECT id FROM clientes ORDER BY id")]
    plazas = [
        fila[0]
        for fila in con.execute(
            "SELECT id FROM estacionamientos WHERE tipo='normal' ORDER BY id"
        )
    ]
    if not clientes or not plazas:
        return 0

    generadas = 0
    for retroceso in range(dias, 0, -1):
        dia = (ahora - timedelta(days=retroceso)).date()
        fin_de_semana = dia.weekday() >= 5
        for plaza in plazas:
            cursor = datetime.combine(dia, time(6, 30))
            limite = datetime.combine(dia, time(23, 0))
            while cursor < limite:
                probabilidad = DEMANDA.get(banda(cursor), 0.1)
                if fin_de_semana:
                    probabilidad *= 0.45
                if rng.random() > probabilidad:
                    cursor += timedelta(minutes=30)
                    continue
                duracion = rng.choice((60, 60, 90, 120))
                final = cursor + timedelta(minutes=duracion)
                if final > limite:
                    break
                cliente, precio = rng.choice(clientes), monto(cursor, final)
                cancelada = rng.random() < 0.12
                estado = "cancelada" if cancelada else "cerrada"
                fila = con.execute(
                    "INSERT INTO reservas (parking_id, cliente_id, inicio, fin, estado, monto, origen)"
                    " VALUES (?,?,?,?,?,?, 'ficticio')",
                    (
                        plaza,
                        cliente,
                        cursor.isoformat(timespec="minutes"),
                        final.isoformat(timespec="minutes"),
                        estado,
                        precio,
                    ),
                )
                reserva = fila.lastrowid
                inicio, termino = (
                    cursor.isoformat(timespec="minutes"),
                    final.isoformat(timespec="minutes"),
                )
                registrar(
                    con,
                    "creada",
                    cursor - timedelta(minutes=40),
                    reserva_id=reserva,
                    parking_id=plaza,
                    cliente_id=cliente,
                    inicio=inicio,
                    fin=termino,
                    estado="pendiente",
                    valor=precio,
                    origen="ficticio",
                    confirmar=False,
                )
                registrar(
                    con,
                    "asignada",
                    cursor - timedelta(minutes=15),
                    reserva_id=reserva,
                    parking_id=plaza,
                    cliente_id=cliente,
                    inicio=inicio,
                    fin=termino,
                    estado="confirmada",
                    valor=precio,
                    origen="ficticio",
                    confirmar=False,
                )
                if cancelada:
                    registrar(
                        con,
                        "cancelada",
                        cursor - timedelta(minutes=5),
                        reserva_id=reserva,
                        parking_id=plaza,
                        cliente_id=cliente,
                        inicio=inicio,
                        fin=termino,
                        estado="cancelada",
                        valor=0,
                        detalle="cancelacion del cliente",
                        origen="ficticio",
                        confirmar=False,
                    )
                else:
                    salida = final + timedelta(minutes=rng.choice((0, 0, 0, 5, 12, 25)))
                    recargo = 60 * max((salida - final).seconds // 60 - 5, 0)
                    registrar(
                        con,
                        "cerrada",
                        salida,
                        reserva_id=reserva,
                        parking_id=plaza,
                        cliente_id=cliente,
                        inicio=inicio,
                        fin=termino,
                        estado="cerrada",
                        valor=recargo,
                        detalle=f"atraso {(salida - final).seconds // 60} min",
                        origen="ficticio",
                        confirmar=False,
                    )
                generadas += 1
                cursor = final + timedelta(minutes=rng.choice((30, 30, 60, 90)))
    con.commit()
    return generadas
