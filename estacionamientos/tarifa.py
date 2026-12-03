"""Tarifa por banda horaria: una sola fuente para el sistema y el dashboard.

Los precios vienen del analisis cuantitativo del caso (bloques de 30 minutos):
Valle AM $600, Punta Oficina $900, Valle PM $600 y Nocturna $400. Antes el
sistema cobraba $30 por minuto, que equivale a la banda punta en todo horario y
contradecia el analisis.
"""
from datetime import datetime, timedelta

BLOQUE_MIN = 30
BANDAS = (
    ("Valle AM", 6 * 60, 8 * 60, 600),
    ("Punta Oficina", 8 * 60, 18 * 60, 900),
    ("Valle PM", 18 * 60, 21 * 60, 600),
    ("Nocturna", 21 * 60, 23 * 60 + 30, 400),
)
FUERA_DE_BANDA = 400
REPARTO = (("Propietario", 70), ("Administracion", 15), ("Plataforma", 15))
GARANTIA_PORCENTAJE = 50
GARANTIA_MINIMA = 500
TOLERANCIA_LLEGADA_MIN = 20
BUFFER_MIN = 30          # separacion minima entre dos usos de la misma plaza
CAMBIO_MIN = 10          # el cliente cambia de plaza hasta 10 min antes del inicio


def _minutos(momento: datetime) -> int:
    return momento.hour * 60 + momento.minute


def banda(momento: datetime) -> str:
    """Nombre de la banda vigente en ese instante."""
    minuto = _minutos(momento)
    for nombre, desde, hasta, _ in BANDAS:
        if desde <= minuto < hasta:
            return nombre
    return "Fuera de banda"


def precio_bloque(momento: datetime) -> int:
    """Precio del bloque de 30 minutos que comienza en ese instante."""
    minuto = _minutos(momento)
    for _, desde, hasta, precio in BANDAS:
        if desde <= minuto < hasta:
            return precio
    return FUERA_DE_BANDA


def monto(inicio: datetime, fin: datetime) -> int:
    """Cobra cada bloque de 30 minutos segun la banda en que comienza.

    Un bloque parcial se cobra completo, igual que en el analisis.
    """
    total = 0
    cursor = inicio
    while cursor < fin:
        total += precio_bloque(cursor)
        cursor += timedelta(minutes=BLOQUE_MIN)
    return total


def garantia(monto_reserva: int) -> int:
    """Garantia que se retiene al reservar.

    Es la mitad del monto, en multiplos de 100 y con un minimo de $500. Se
    devuelve como credito si el cliente llega a tiempo o antes, y se retiene si
    no se presenta.
    """
    mitad = monto_reserva * GARANTIA_PORCENTAJE // 100
    redondeada = -(-mitad // 100) * 100
    return max(redondeada, GARANTIA_MINIMA)


def reparto(monto_bruto: int) -> dict[str, int]:
    """Divide el monto segun la politica 70/15/15, redondeando al peso."""
    return {nombre: monto_bruto * parte // 100 for nombre, parte in REPARTO}
