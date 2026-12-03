# Estacionamientos compartidos

Prototipo en Python para compartir estacionamientos de un edificio: el propietario libera su espacio cuando no lo usa, el cliente lo reserva y el administrador asigna y reasigna. Proyecto de ciclo basico de Ingenieria Civil Informatica (Entrega 2).

Usa solo la libreria estandar de Python (3.10 o superior) y SQLite. No hay nada que instalar.

## Inicio rapido para una demo

Desde la carpeta del proyecto:

```bash
python demo.py
```

Abre las tres apps en una sola terminal y deja credenciales conocidas:

| App | Direccion | ID | Clave |
| --- | --- | --- | --- |
| Usuario | `http://localhost:8000` | 1 | `cliente-demo-2026` |
| Propietario | `http://localhost:8001` | 1 | `propietario-demo-2026` |
| Administrador | `http://localhost:8002` | 1 | `admin-demo-2026` |

Mantén esa terminal abierta mientras uses la demo; presiona `Ctrl+C` para detener las tres apps. La base se crea sola en la misma carpeta. Para una instalacion real, usa `python -m estacionamientos.acceso` y elige tu propia clave de Administrador.

## Iniciar las tres aplicaciones

Desde la carpeta del proyecto (o `codigo/` dentro del ZIP), configura el acceso de Administrador una vez. El comando pide la clave sin mostrarla. El ID del administrador es **1**.

```bash
python -m estacionamientos.acceso
```

Ejecuta cada app en una terminal distinta, siempre desde **la misma carpeta**:

| Aplicacion | Comando | Direccion local |
| --- | --- | --- |
| Usuario | `python -m estacionamientos.web usuario` | `http://localhost:8000` |
| Propietario | `python -m estacionamientos.web propietario` | `http://localhost:8001` |
| Administrador | `python -m estacionamientos.web administrador` | `http://localhost:8002` |

Cada app tiene su propio inicio de sesion. Una cuenta de Usuario solo ve sus reservas y movimientos. Una cuenta de Propietario solo opera sus plazas. La terminal administrativa se abre con `python main.py` y pide la clave de Administrador.

Cada app se organiza en tres paginas con una barra de navegacion propia. La raiz `/` abre la primera pagina y cada app responde solo sus rutas:

| Aplicacion | Paginas |
| --- | --- |
| Usuario | `/reservar`, `/reservas`, `/actividad` |
| Propietario | `/plazas`, `/bloqueos`, `/actividad` |
| Administrador | `/reservas`, `/plazas`, `/cuentas` |

Asi cada pagina muestra solo las acciones y tablas de su tarea. Por ejemplo, cancelar una reserva esta en **Mis reservas**, no junto a la solicitud; y las cuentas de acceso no se mezclan con la asignacion de plazas.

### Solicitar acceso o recuperar la clave

La pantalla de ingreso de Usuario y Propietario incluye **Solicita acceso**. Alli se puede pedir una cuenta nueva o recuperar la clave. El formulario toma por defecto el rol de la app desde la que se abre, valida el correo o telefono de contacto y, al enviar, muestra un recibo con el numero de solicitud, rol, nombre, contacto y estado. La solicitud queda pendiente y aparece en **Administrador → Cuentas y accesos**, donde se aprueba o rechaza.

Al aprobar un alta o un restablecimiento, la app muestra el ID y la clave en un bloque aparte, con botones **Copiar** y el aviso de que la clave no se vuelve a mostrar. La cuenta se elige por nombre, no por ID, y el restablecimiento pide confirmacion. El recibo de la solicitud usa un enlace con token; sin ese enlace no muestra nombre ni contacto.

Si usas puertos distintos a 8000/8001, inicia la app de Administrador con ESTACIONAMIENTOS_URL_USUARIO y ESTACIONAMIENTOS_URL_PROPIETARIO para que el bloque de credenciales muestre las direcciones correctas.

Las tres comparten `estacionamientos.db` en la carpeta de ejecucion. Si no existe, el programa la crea con dos clientes, dos propietarios, dos plazas normales y un comodin. Para entrar con las fichas existentes, emite sus claves desde Administrador. La base existente se conserva y recibe la tabla de accesos al iniciar una app.

Para un ensayo local, agrega `--simulacion` a los comandos de las apps o a `python main.py`. Aparecera el campo de hora de operacion para avanzar el reloj de un caso. El modo normal usa el reloj del servidor.

## Como comprobar que los datos se guardan en SQLite

1. Desde Administrador, crea un cliente y copia el ID y la clave que devuelve.
2. Entra en Usuario con esos datos, solicita una reserva y anota su numero. En Administrador aparece la solicitud pendiente y se puede asignar.
3. Deten los procesos con **Ctrl+C** y vuelve a iniciarlos desde la misma carpeta. Entra con las mismas credenciales y comprueba que sigan visibles la reserva y sus movimientos.
4. Para revisar desde la terminal, ejecuta `python main.py`, ingresa como Administrador y elige **Ver estado**.

### Mostrar toda la base de datos

Desde la misma carpeta en la que ejecutas la app, usa:

```bash
python -m estacionamientos.db
```

Muestra la estructura y todos los registros en formato SQL, incluido el historial completo. Abre el archivo SQLite en modo de solo lectura. Inicia la app antes de consultarla por primera vez. El volcado contiene hashes de acceso y datos de los usuarios. Mantenlo como material de Administracion.

### Consultar SQLite directamente

Ejecuta este comando desde la carpeta que contiene `estacionamientos.db`. Abre la base en modo de solo lectura y muestra el numero de reserva, cliente, estacionamiento y estado:

```bash
python -c "import sqlite3; db=sqlite3.connect('file:estacionamientos.db?mode=ro', uri=True); print(db.execute('SELECT id, cliente_id, parking_id, estado FROM reservas ORDER BY id').fetchall()); db.close()"
```

En una reserva pendiente, el estacionamiento aparece como `None` porque todavia no tiene plaza asignada.

## Que hace cada rol

| Aplicacion | Flujo por paginas |
| --- | --- |
| Usuario | **Reservar:** consulta disponibilidad y solicita. **Mis reservas:** sigue la confirmacion y revisa el monto antes de cancelar. **Mi actividad:** ve base, recargo, credito y total de sus reservas. |
| Propietario | **Mis plazas:** ofrece o retira la oferta de sus plazas. **Bloqueos:** bloquea por horario y retira una franja puntual. **Reservas y actividad:** usa Vuelvo ahora y revisa reservas e historial. |
| Administrador | **Reservas:** asigna, reasigna o cancela, resuelve pendientes sin plaza y registra salidas. **Plazas:** vincula plazas y revisa disponibilidad y bloqueos. **Cuentas y accesos:** crea clientes y propietarios, aprueba solicitudes, emite accesos y restablece claves. |

### Alta de un cliente o propietario

En Administrador, elige **Crear cliente** o **Crear propietario**. En terminal, son las opciones **4** y **5** luego de ingresar. Copia el ID y la clave que se muestran una sola vez y entregalos al titular para que entre a su app. Si se pierde la clave, usa **Emitir o restablecer acceso**. La anterior y sus sesiones quedan invalidadas.

Tambien puedes recibir una solicitud desde **Solicita acceso** en la app de Usuario o Propietario. En **Cuentas y accesos** aparece la tabla de solicitudes pendientes; usa **Aprobar solicitud** para crear la cuenta o restablecer la clave, o **Rechazar solicitud** para descartarla.

Para un propietario, usa luego **Vincular nueva plaza**, selecciona su ficha e indica nombre y ubicacion. En su app aparecera la plaza como **sin oferta** hasta que el propietario la ofrezca. **Ofrecer plaza** conserva las franjas de bloqueo. **Retirar un bloqueo** elimina solamente el intervalo seleccionado.

## Reglas de negocio

- El propietario tiene prioridad: al bloquear, las reservas afectadas se reubican a un comodin o, si no hay, se cancelan con reembolso total.
- Un estacionamiento no admite dos reservas superpuestas. Se pueden programar turnos consecutivos. Al confirmar un turno que ya comienza, la salida de la ocupacion anterior debe quedar registrada.
- Un cliente tampoco puede tener dos reservas o solicitudes activas en la misma franja.
- Solo se reserva un estacionamiento ofrecido y sin bloqueos para la franja solicitada. Una solicitud pendiente requiere confirmacion de Administracion. La asignacion y reasignacion rechazan reservas vencidas.
- Duracion de 1 a 2 horas, con anticipacion de 15 minutos a 7 dias. Tarifa de $30 por minuto.
- Cancelacion: una solicitud pendiente no genera credito porque todavia no tiene cobro. Una reserva asignada devuelve el 100% hasta 1 hora antes, 50% desde ahi hasta el inicio y 0% despues.
- Sobreestadia: desde el minuto 6 de atraso, $60 por minuto.

## Estructura

| Ruta | Contenido |
|---|---|
| `estacionamientos/modelos.py` | Clases del dominio (`Periodo`, `Estacionamiento`, `Reserva`) y sus reglas. |
| `estacionamientos/repositorio.py` | Clase `Repositorio`: acceso a SQLite. |
| `estacionamientos/servicios.py` | Clase `Sistema`: las funcionalidades de cada rol. No imprime ni lee datos. |
| `estacionamientos/db.py` | Esquema SQLite, datos de prueba e historial de operaciones. |
| `estacionamientos/paneles.py` | Operaciones y consultas limitadas a cada rol y cuenta. |
| `estacionamientos/acceso.py` | Configuracion de Administrador, emision de accesos y verificacion de credenciales. |
| `estacionamientos/acciones.py` | Validacion y formato reutilizados por la web, la terminal y el ensayo de negocio. |
| `estacionamientos/consola.py` | Terminal autenticada de Administracion. |
| `estacionamientos/web.py` | Tres aplicaciones web locales, cada una con tres paginas, navegacion propia y sesiones separadas. |
| `docs/documento_tecnico.md` | Modulos, funcionalidades, reglas de negocio y estructura de datos. |

Cada operacion relevante queda en la tabla `historial` con estacionamiento, propietario, cliente, fecha, horas, estado y valor, lista para analizar en la siguiente entrega.

## Decisiones de diseño

- **Logica separada de la interfaz:** asi la terminal y la web comparten las mismas reglas.
- **Una tarea por pagina:** cada app divide sus acciones y tablas en tres paginas para que se entienda de inmediato que se puede hacer en cada una.
- **Solicitud de acceso publica:** quien no tiene cuenta puede pedirla desde el ingreso sin depender de que un administrador adivine sus datos.
- **Credenciales visibles una sola vez:** el ID y la clave se muestran separados, con botones de copia y la advertencia de que la clave no se vuelve a mostrar.
- **Ciclo de oferta:** el propietario puede ofrecer o retirar la oferta de una plaza; las reservas ya confirmadas se mantienen.
- **Operaciones administrativas compartidas:** la terminal y la app de Administrador usan el mismo servicio y las mismas reglas.
- **Tema claro y sobrio en la web:** es una herramienta de trabajo con tablas y formularios, y se pidio una presentacion profesional.
- **Web accesible por teclado y lector de pantalla:** enlace para saltar al contenido, navegacion con nombre, formularios con nombre propio, titulo distinto por rol, foco automatico en el resultado de cada operacion y contraste mayor a 5:1. Sin scroll horizontal desde 320 px de ancho.
- **Modo de simulacion:** permite ensayar fechas, cancelaciones y sobreestadias con un reloj editable.

## Limitaciones

- No incluye pagos reales ni el control de acceso por patente.
- No hay aplicacion automatica del credito: el saldo se muestra, pero no se descuenta al reservar.
- La plaza no tiene precio propio, descripcion ni foto; la tarifa es la regla fija de $30 por minuto.
- No hay notificaciones automaticas: la aprobacion y la entrega de credenciales dependen del contacto indicado.
- Las apps escuchan solo en `127.0.0.1`. Para uso remoto hacen falta un despliegue con HTTPS y un plan de operacion.
