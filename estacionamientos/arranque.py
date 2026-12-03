"""Levanta las tres apps de la demo en una sola terminal."""

from contextlib import closing
from pathlib import Path
from threading import Event, Thread

from .acceso import CLAVE_DEMO, credencial, emitir_acceso
from .db import conectar, sembrar
from .web import serve

RAIZ = Path(__file__).resolve().parent.parent
APPS = (
    ("cliente", "Usuario", "http://localhost:8000", 3),
    ("propietario", "Propietario", "http://localhost:8001", 2),
    ("admin", "Administrador", "http://localhost:8002", 1),
)


def preparar(con) -> set[tuple[str, int]]:
    sembrar(con)
    nuevas: set[tuple[str, int]] = set()
    with con:
        for rol, _, _, usuario in APPS:
            try:
                if credencial(con, rol, usuario) is None:
                    emitir_acceso(con, rol, usuario, CLAVE_DEMO)
                    nuevas.add((rol, usuario))
            except Exception as error:
                print(f"No se pudo preparar el acceso de {rol}: {error}")
        # La demo muestra dos ventanas distintas, una por propietario.
        try:
            if credencial(con, "propietario", 1) is None:
                emitir_acceso(con, "propietario", 1, CLAVE_DEMO)
                nuevas.add(("propietario", 1))
        except Exception as error:
            print(f"No se pudo preparar el acceso del propietario 1: {error}")
    return nuevas


def main() -> None:
    with closing(conectar(str(RAIZ / "estacionamientos.db"))) as con:
        nuevas = preparar(con)

    for rol, _, _, _ in APPS:
        Thread(target=serve, kwargs={"rol": rol, "avisar": False}, daemon=True).start()

    print(
        "Demo iniciada. Esta terminal mantiene las tres apps; Ctrl+C para detener.\n",
        flush=True,
    )
    for rol, etiqueta, url, usuario in APPS:
        clave = CLAVE_DEMO if (rol, usuario) in nuevas else "la que ya tenías"
        print(f"{etiqueta:14} {url}   ID {usuario}   clave: {clave}", flush=True)
    print("\nLa base se crea en esta misma carpeta.", flush=True)
    print("Las claves existentes no se sobrescriben al reiniciar la demo.", flush=True)

    try:
        Event().wait()
    except KeyboardInterrupt:
        print("\nDemo detenida.")


if __name__ == "__main__":
    main()
