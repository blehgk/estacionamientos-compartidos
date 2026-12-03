import sqlite3
from contextlib import closing
from datetime import datetime
from secrets import token_urlsafe

ESQUEMA = """
CREATE TABLE IF NOT EXISTS propietarios (
    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, credito INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS estacionamientos (
    id INTEGER PRIMARY KEY, propietario_id INTEGER,
    tipo TEXT NOT NULL CHECK (tipo IN ('normal','comodin')),
    estado TEXT NOT NULL CHECK (estado IN ('liberado','bloqueado')),
    nombre TEXT, ubicacion TEXT);
CREATE TABLE IF NOT EXISTS bloqueos (
    id INTEGER PRIMARY KEY, parking_id INTEGER NOT NULL,
    inicio TEXT NOT NULL, fin TEXT NOT NULL, motivo TEXT);
CREATE TABLE IF NOT EXISTS horarios (
    id INTEGER PRIMARY KEY, parking_id INTEGER NOT NULL,
    dia INTEGER NOT NULL CHECK (dia BETWEEN 0 AND 6),
    desde TEXT NOT NULL, hasta TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reservas (
    id INTEGER PRIMARY KEY, parking_id INTEGER, cliente_id INTEGER NOT NULL,
    inicio TEXT NOT NULL, fin TEXT NOT NULL, estado TEXT NOT NULL, monto INTEGER NOT NULL,
    garantia INTEGER NOT NULL DEFAULT 0, llegada TEXT,
    origen TEXT NOT NULL DEFAULT 'real');
CREATE TABLE IF NOT EXISTS movimientos (
    id INTEGER PRIMARY KEY, ts TEXT NOT NULL, cliente_id INTEGER NOT NULL, reserva_id INTEGER,
    tipo TEXT NOT NULL, monto INTEGER NOT NULL, detalle TEXT);
CREATE TABLE IF NOT EXISTS accesos (
    rol TEXT NOT NULL CHECK (rol IN ('admin','cliente','propietario')),
    usuario_id INTEGER NOT NULL,
    sal BLOB NOT NULL, clave BLOB NOT NULL,
    PRIMARY KEY (rol, usuario_id));
CREATE TABLE IF NOT EXISTS solicitudes_acceso (
    id INTEGER PRIMARY KEY,
    tipo TEXT NOT NULL CHECK (tipo IN ('alta','reset')),
    rol TEXT NOT NULL CHECK (rol IN ('cliente','propietario')),
    nombre TEXT NOT NULL,
    usuario_id INTEGER,
    token TEXT,
    contacto TEXT NOT NULL,
    detalle TEXT,
    estado TEXT NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente','aprobada','rechazada')),
    creada TEXT NOT NULL,
    resuelta TEXT);
CREATE TABLE IF NOT EXISTS historial (
    id INTEGER PRIMARY KEY, ts TEXT NOT NULL, evento TEXT NOT NULL,
    reserva_id INTEGER, parking_id INTEGER, propietario_id INTEGER, cliente_id INTEGER,
    inicio TEXT, fin TEXT, estado TEXT, valor INTEGER NOT NULL DEFAULT 0, detalle TEXT,
    origen TEXT NOT NULL DEFAULT 'real');
"""


def conectar(ruta: str = "estacionamientos.db") -> sqlite3.Connection:
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    columnas = {fila[1] for fila in con.execute("PRAGMA table_info(solicitudes_acceso)")}
    if "token" not in columnas:
        con.execute("ALTER TABLE solicitudes_acceso ADD COLUMN token TEXT")
    columnas_plazas = {fila[1] for fila in con.execute("PRAGMA table_info(estacionamientos)")}
    for columna in ("nombre", "ubicacion"):
        if columna not in columnas_plazas:
            con.execute(f"ALTER TABLE estacionamientos ADD COLUMN {columna} TEXT")
    for tabla in ("reservas", "historial"):
        columnas_tabla = {fila[1] for fila in con.execute(f"PRAGMA table_info({tabla})")}
        if "origen" not in columnas_tabla:
            con.execute(f"ALTER TABLE {tabla} ADD COLUMN origen TEXT NOT NULL DEFAULT 'real'")
    columnas_reservas = {fila[1] for fila in con.execute("PRAGMA table_info(reservas)")}
    for columna, definicion in (("garantia", "INTEGER NOT NULL DEFAULT 0"), ("llegada", "TEXT")):
        if columna not in columnas_reservas:
            con.execute(f"ALTER TABLE reservas ADD COLUMN {columna} {definicion}")
    con.commit()
    return con


def sembrar(con) -> None:
    with con:
        con.execute("BEGIN IMMEDIATE")
        con.executemany(
            "INSERT OR IGNORE INTO propietarios (id, nombre) VALUES (?, ?)",
            [(1, "Propietario 1"), (2, "Propietario 2")],
        )
        con.executemany(
            "INSERT OR IGNORE INTO clientes (id, nombre) VALUES (?, ?)",
            [(1, "Cliente 1"), (2, "Cliente 2"), (3, "Cliente 3")],
        )
        # Saldo de demostracion para la cuenta de Usuario de la demo (ID 3).
        # Se entrega una sola vez, para que una recarga real no se repita.
        if not con.execute(
            "SELECT 1 FROM movimientos WHERE cliente_id=3 AND tipo='recarga' LIMIT 1"
        ).fetchone():
            con.execute("UPDATE clientes SET credito = credito + 20000 WHERE id=3")
            con.execute(
                "INSERT INTO movimientos (ts, cliente_id, tipo, monto, detalle)"
                " VALUES (?, 3, 'recarga', 20000, ?)",
                (datetime.now().isoformat(timespec="minutes"), "saldo inicial de demostracion"))
        con.executemany(
            "INSERT OR IGNORE INTO estacionamientos (id, propietario_id, tipo, estado, nombre, ubicacion)"
            " VALUES (?, ?, ?, 'liberado', ?, ?)",
            [(1, 1, "normal", "Plaza 1", "Nivel -1"),
             (2, 2, "normal", "Plaza 2", "Nivel -1"),
             (3, None, "comodin", "Comodín", "Reubicaciones")],
        )


def registrar(con, evento: str, ahora: datetime, reserva_id=None, parking_id=None,
              cliente_id=None, inicio=None, fin=None, estado=None, valor=0, detalle="",
              propietario_id=None, confirmar=True, origen="real") -> None:
    propietario = propietario_id
    if propietario is None and parking_id is not None:
        fila = con.execute(
            "SELECT propietario_id FROM estacionamientos WHERE id=?", (parking_id,)
        ).fetchone()
        propietario = fila["propietario_id"] if fila else None
    con.execute(
        "INSERT INTO historial (ts, evento, reserva_id, parking_id, propietario_id, cliente_id,"
        " inicio, fin, estado, valor, detalle, origen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (ahora.isoformat(timespec="minutes"), evento, reserva_id, parking_id, propietario,
         cliente_id, inicio, fin, estado, valor, detalle, origen),
    )
    if confirmar:
        con.commit()


def crear_solicitud(con, tipo: str, rol: str, nombre: str, contacto: str,
                    detalle: str, ahora: datetime,
                    usuario_id: int | None = None) -> tuple[int, str]:
    token = token_urlsafe(18)
    with con:
        fila = con.execute(
            "INSERT INTO solicitudes_acceso"
            " (tipo, rol, nombre, usuario_id, token, contacto, detalle, creada)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (tipo, rol, nombre, usuario_id, token, contacto, detalle,
             ahora.isoformat(timespec="minutes")))
    return fila.lastrowid, token


def resolver_solicitud(con, solicitud_id: int, estado: str, ahora: datetime,
                       usuario_id: int | None = None) -> bool:
    fila = con.execute(
        "UPDATE solicitudes_acceso SET estado=?, resuelta=?, usuario_id=COALESCE(?, usuario_id)"
        " WHERE id=? AND estado='pendiente'",
        (estado, ahora.isoformat(timespec="minutes"), usuario_id, solicitud_id))
    return fila.rowcount > 0


def consultar(con) -> dict[str, list[tuple]]:
    """Datos de solo lectura que muestran la terminal y la web."""
    def filas(sql):
        return [tuple(r) for r in con.execute(sql)]
    return {
        "reservas": filas("SELECT id, cliente_id, parking_id, inicio, fin, estado, monto FROM reservas ORDER BY id DESC"),
        "estacionamientos": filas("SELECT id, propietario_id, tipo, estado FROM estacionamientos ORDER BY id"),
        "creditos": filas("SELECT id, credito FROM clientes ORDER BY id"),
        "historial": filas("SELECT ts, evento, reserva_id, parking_id, inicio, fin, valor, detalle FROM historial ORDER BY id DESC LIMIT 50"),
    }


if __name__ == "__main__":
    try:
        with closing(sqlite3.connect("file:estacionamientos.db?mode=ro", uri=True)) as con:
            con.execute("BEGIN")
            for linea in con.iterdump():
                print(linea)
    except sqlite3.Error as error:
        raise SystemExit(f"No se pudo leer estacionamientos.db en la carpeta actual: {error}") from error
