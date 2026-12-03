"""Inicia las tres apps de la demo en una sola terminal."""

from contextlib import closing
from pathlib import Path
from threading import Event, Thread

from estacionamientos.acceso import emitir_acceso
from estacionamientos.db import conectar, sembrar
from estacionamientos.web import serve

RAIZ = Path(__file__).resolve().parent
ADMIN = "admin-demo-2026"
CLIENTE = "cliente-demo-2026"
PROPIETARIO = "propietario-demo-2026"
APPS = (
    ("cliente", "Usuario", "http://localhost:8000", CLIENTE),
    ("propietario", "Propietario", "http://localhost:8001", PROPIETARIO),
    ("admin", "Administrador", "http://localhost:8002", ADMIN),
)


def main() -> None:
    with closing(conectar(str(RAIZ / "estacionamientos.db"))) as con:
        sembrar(con)
        with con:
            for rol, usuario, clave in (
                ("admin", 1, ADMIN),
                ("cliente", 1, CLIENTE),
                ("propietario", 1, PROPIETARIO),
            ):
                try:
                    emitir_acceso(con, rol, usuario, clave)
                except Exception as error:
                    print(f"No se pudo preparar el acceso de {rol}: {error}")

    for rol, _, _, _ in APPS:
        Thread(target=serve, args=(rol,), daemon=True).start()

    print("Demo iniciada. Esta terminal mantiene las tres apps; Ctrl+C para detener.\n")
    for _, etiqueta, url, clave in APPS:
        print(f"{etiqueta:14} {url}   ID 1   clave: {clave}")
    print("\nLa base se crea en esta misma carpeta.")

    try:
        Event().wait()
    except KeyboardInterrupt:
        print("\nDemo detenida.")


if __name__ == "__main__":
    main()
