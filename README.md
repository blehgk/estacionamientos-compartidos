# Estacionamientos compartidos

Prototipo en Python para compartir estacionamientos de un edificio: el propietario libera su espacio cuando no lo usa, el cliente lo reserva y el sistema le asigna sola la plaza de mejor ajuste. El administrador puede intervenir, reasignar o cerrar casos excepcionales. Proyecto de ciclo básico de Ingeniería Civil Informática (entrega final, opción A: dashboard).

La aplicación usa solo la librería estándar de Python (3.10 o superior) y SQLite. Los generadores de informe y guías usan `python-docx` y `reportlab`, pero no son necesarios para ejecutar el sistema.

## Inicio rapido para una demo

Desde la carpeta del proyecto:

```bash
python demo.py
```

Abre las tres apps en una sola terminal. En una base nueva deja credenciales conocidas:

| App | Direccion | ID | Clave |
| --- | --- | --- | --- |
| Usuario | `http://localhost:8000` | 3 | `1234` |
| Propietario | `http://localhost:8001` | 2 | `1234` |
| Administrador | `http://localhost:8002` | 1 | `1234` |

Cada rol tiene su propia cuenta de demo: ID **1** Administrador, ID **2** Propietario e ID **3** Usuario, todas con la clave `1234` en una base nueva. El Propietario 1 (ID **1** en la app de Propietario) tambien tiene acceso con la misma clave, para mostrar las dos ventanas de la demo del mejor ajuste. La cuenta de Usuario de la demo (`Cliente 3`) no tiene reservas al inicio y trae un saldo de demostracion de $20.000 para pagar la primera reserva y su garantia.

Si la base ya existe y una cuenta tiene clave, la demo **no la sobrescribe**: se conserva la clave que hayas configurado. Para volver a las claves de la tabla, borra `estacionamientos.db` o emite un acceso nuevo desde Administración.

Mantén esa terminal abierta mientras uses la demo; presiona `Ctrl+C` para detener las tres apps. La base se crea sola en la misma carpeta. Las cuentas que se crean o restablecen desde Administración también quedan con la clave `1234`, para no tener que copiar claves largas durante la presentación. Para una instalacion real, cambia la clave de Administrador con `python -m estacionamientos.acceso --configurar TU-CLAVE` (mínimo 4 caracteres).

Para reiniciar la demo desde cero (sin reservas ni cuentas creadas), detén las apps, borra `estacionamientos.db` y ejecuta de nuevo `python demo.py`.

## Iniciar las tres aplicaciones

Desde la carpeta del proyecto (o `codigo/` dentro del ZIP), un solo comando levanta las tres apps en la misma terminal y muestra las tres URL juntas:

```bash
python -m estacionamientos.acceso
```

Es el mismo arranque que `python demo.py`: prepara el Administrador con ID 1, el Propietario con ID 2 y el Usuario con ID 3. En una base nueva quedan con clave `1234`; si ya tenían clave, se conserva. La terminal queda ocupada hasta `Ctrl+C`. Si solo quieres cambiar la clave de Administrador, sin iniciar las apps:

```bash
python -m estacionamientos.acceso --configurar mi-clave
```

Tambien puedes iniciar cada app por separado, siempre desde **la misma carpeta**:

| Aplicacion | Comando | Direccion local |
| --- | --- | --- |
| Usuario | `python -m estacionamientos.web usuario` | `http://localhost:8000` |
| Propietario | `python -m estacionamientos.web propietario` | `http://localhost:8001` |
| Administrador | `python -m estacionamientos.web administrador` | `http://localhost:8002` |

Cada app tiene su propio inicio de sesion. Una cuenta de Usuario solo ve sus reservas y movimientos. Una cuenta de Propietario solo opera sus plazas y ve su propio dashboard, con sus ingresos y su parte del reparto. La terminal administrativa se abre con `python main.py` y entra directo, sin pedir clave.

Las apps de Usuario y Propietario se organizan en tres páginas; la de Administrador suma **Dashboard**. Todas usan una barra de navegación propia. La raíz `/` abre la primera página y cada app responde solo sus rutas:

| Aplicacion | Paginas |
| --- | --- |
| Usuario | `/reservar`, `/reservas`, `/actividad` |
| Propietario | `/plazas`, `/bloqueos`, `/actividad`, `/dashboard` |
| Administrador | `/reservas`, `/plazas`, `/cuentas`, `/dashboard` |

Así cada página muestra solo las acciones y tablas de su tarea. Por ejemplo, cancelar una reserva está en **Mis reservas**, no junto a la solicitud; y las cuentas de acceso no se mezclan con la asignación de plazas.

## Sistema visual

La interfaz sigue una idea simple: **acción primero, dato después**. Cada página con acciones usa la misma banda **ACCIONES** al inicio, con tarjetas visibles, sin acordeones en cascada:

- Dos columnas de acciones en escritorio y una en móvil; una acción sola se limita a 44 rem. Las tarjetas siguen el flujo de uso: la acción principal primero y las destructivas al final; en Mis plazas, las dos acciones cortas comparten la primera fila.
- Tarjetas con el mismo radio, borde y sombra; borde superior azul para una acción normal y ámbar para una acción destructiva (cancelar, rechazar, vuelvo ahora).
- Botones de ancho completo dentro de cada tarjeta; los destructivos usan el mismo ámbar y piden confirmación.
- Estados como píldoras con texto y tinte: confirmada, pendiente, cancelada, ofrecida, con acceso, etc. El color nunca es la única señal.
- Títulos de tabla específicos (“Reservas de tu cuenta”, “Estado de tus plazas”, “Cuentas registradas”) para no repetir el título de la página.
- En móvil, las tablas se convierten en fichas con etiquetas; las páginas de consulta muestran primero los datos y después las acciones, salvo Mis reservas cuando la llegada está disponible: esa acción sube al inicio.

El detalle de tokens, componentes y reglas está en `REVISION/DISENO.md`. Las capturas de evidencia están en `REVISION/capturas/`.

### Solicitar acceso o recuperar la clave

La pantalla de ingreso de Usuario y Propietario incluye **Solicita acceso**. Alli se pide una cuenta nueva o se recupera la clave. El rol lo determina la app desde la que se entra (Usuario o Propietario), y el formulario muestra solo los campos del caso: clave para un alta, ID para una recuperación. **El alta es automatica**: al enviar, la cuenta queda creada y el recibo muestra el ID y un enlace para iniciar sesión; no hay cola de aprobacion. La cuenta nace sin plazas: si es propietario, Administracion debe vincular el estacionamiento. La recuperacion de clave si queda pendiente, porque hay que acreditar identidad, y el sistema avisa si el ID no existe antes de enviar la solicitud.

Al aprobar un restablecimiento, la app muestra la cuenta y la clave en un bloque aparte, con botones **Copiar** y el aviso de que la clave no se vuelve a mostrar. La cuenta se elige por nombre, no por ID, y el restablecimiento pide confirmacion. El recibo de la solicitud usa un enlace con token; sin ese enlace no muestra nombre ni contacto.

Si usas puertos distintos a 8000/8001, inicia la app de Administrador con ESTACIONAMIENTOS_URL_USUARIO y ESTACIONAMIENTOS_URL_PROPIETARIO para que el bloque de credenciales muestre las direcciones correctas.

Las tres comparten `estacionamientos.db` en la carpeta de ejecucion. Si no existe, el programa la crea con tres clientes (el ID 3 es la cuenta de Usuario de la demo), dos propietarios, dos plazas normales y un comodin. La base existente se conserva: al iniciar solo se agregan los datos de prueba que falten y la tabla de accesos, sin sobrescribir nada. Para entrar con las fichas existentes, emite sus claves desde Administrador.

Para un ensayo local, agrega `--simulacion` a los comandos de las apps o a `python main.py`. Aparecera el campo de hora de operacion para avanzar el reloj de un caso. El modo normal usa el reloj del servidor.

## Guias ilustradas por rol

Tres PDF independientes, uno por tipo de usuario, con portada, pasos numerados, maquetas ilustrativas de las pantallas, diagramas y una sección de contingencias. Sirven para entregar a cada rol y para ensayar la demo sin abrir la app.

| Guia | Archivo | Paginas | Contenido |
| --- | --- | --- | --- |
| Usuario | `docs/guias/guia_usuario.pdf` | 6 | Entrar, reservar en un paso, llegar / cambiar / cancelar, saldo y creditos, que pasa si. |
| Propietario | `docs/guias/guia_propietario.pdf` | 6 | Entrar, ofrecer plaza y horario, bloquear o recuperar, dashboard, que pasa si. |
| Administrador | `docs/guias/guia_administrador.pdf` | 7 | Entrar, cuentas, plazas, reservas, dashboard y reparto, que pasa si. |

Se regeneran con `python generar_guias.py`, que requiere `reportlab`. Los PDF ya estan en el repositorio: la app sigue funcionando solo con la biblioteca estandar. Las guias usan la base de demostracion: ID 3 Usuario, ID 2 Propietario (dueno de la Plaza 2), ID 1 Administrador y clave `1234`.

## Como comprobar que los datos se guardan en SQLite

1. Desde Administrador, crea un cliente y copia el ID y la clave que devuelve.
2. Entra en Usuario con esos datos, carga saldo desde Administrador y solicita una reserva; anota su número. La reserva se confirma sola y aparece en Administrador y en Mis reservas.
3. Deten los procesos con **Ctrl+C** y vuelve a iniciarlos desde la misma carpeta. Entra con las mismas credenciales y comprueba que sigan visibles la reserva y sus movimientos.
4. Para revisar desde la terminal, ejecuta `python main.py` y elige **Ver estado** (entra directo, sin clave).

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
| Usuario | **Reservar:** muestra una franja sugerida y el costo estimado; al enviar consulta y reserva en un paso, descuenta monto y garantía y lleva a **Mis reservas**. **Mis reservas:** muestra plaza, ubicación, horario, estado, monto y garantía; permite registrar la llegada, cambiar de plaza y revisar el crédito antes de cancelar. **Mi actividad:** separa movimientos de saldo (recargas, pagos, reembolsos, garantías) del historial de reservas. |
| Propietario | **Mis plazas:** ofrece o retira la oferta, edita el nombre y la ubicación, define el horario por días y quita días declarados. **Bloqueos:** bloquea por horario y retira una franja puntual. **Reservas y actividad:** usa Vuelvo ahora y revisa reservas e historial. **Dashboard:** ingresos, reservas, horas vendidas, uso de su oferta, su parte del 70% y próximas reservas. |
| Administrador | **Reservas:** asigna, reasigna o cancela, registra salidas y no presentaciones, incluidas las reservas en curso. **Plazas:** vincula plazas y revisa disponibilidad y bloqueos. **Cuentas:** crea cuentas, muestra el saldo de cada cliente, carga saldo, aprueba recuperaciones de clave y restablece accesos. |

### Alta de un cliente o propietario

En Administrador, elige **Crear cliente** o **Crear propietario**. En la terminal son las opciones **4** y **5**. Copia el ID y la clave que se muestran una sola vez y entregalos al titular para que entre a su app. Si se pierde la clave, usa **Emitir o restablecer acceso**. La anterior y sus sesiones quedan invalidadas.

Tambien puedes recibir solicitudes desde **Solicita acceso**. Las altas se crean solas y no llegan a la cola; las recuperaciones de clave aparecen en **Cuentas** y se aprueban o rechazan ahi.

Para un propietario, usa luego **Vincular nueva plaza**, selecciona su ficha e indica nombre y ubicacion. En su app aparecera la plaza como **sin oferta** hasta que el propietario la ofrezca. **Ofrecer plaza** conserva las franjas de bloqueo. **Retirar un bloqueo** elimina solamente el intervalo seleccionado.

## Que puedes probar en la demo

Con las cuentas de demo (ID 1 Administrador, ID 2 Propietario, ID 3 Usuario; clave `1234`) puedes recorrer el circuito completo desde el navegador:

| App | Prueba | Resultado esperado |
| --- | --- | --- |
| Usuario | Entra con ID 3 y clave `1234`; en **Reservar** revisa la franja sugerida y el costo estimado, y envía. | La reserva queda confirmada sola en la plaza de mejor ajuste, muestra monto, garantía, saldo y ubicación, y lleva a **Mis reservas**. Si no hay ventana, se rechaza sin cobrar. |
| Usuario | Intenta reservar menos de 1 hora, más de 2 horas, con menos de 15 minutos o con el término antes del inicio. | El navegador o el servidor rechazan el formulario con el motivo: duración, anticipación o fechas. |
| Usuario | En **Mis reservas**, revisa el estado, la ubicación y la garantía; en **Mi actividad**, los movimientos. | Cada reserva muestra plaza, ubicación, horario, estado, monto y garantía; los pagos, reembolsos y garantías aparecen como movimientos con saldo resultante. |
| Usuario | Cancela una reserva confirmada con más de 1 hora de anticipación. | El previo muestra 100% del monto + garantía; devuelve el crédito y el saldo sube en **Mi actividad**. |
| Administrador | Con ID 1, en **Reservas** asigna una solicitud pendiente a la plaza 1 y luego reasígnala a la plaza 2. | La reserva queda confirmada y el cliente ve el cambio. |
| Propietario | Con ID 2, en **Mis plazas** retira la oferta de la plaza 2 y vuelve a ofrecerla. | Mientras está retirada, la plaza deja de aparecer en la disponibilidad del Usuario. |
| Propietario | En **Bloqueos** bloquea una franja futura y luego retira ese bloqueo. | El bloqueo aparece en la tabla y se puede eliminar solo ese intervalo. |
| Administrador | Crea un cliente, un propietario y una plaza; emite o restablece un acceso. | Muestra ID y clave una sola vez, con botones de copia; el acceso anterior deja de servir. |
| Usuario o Propietario | Usa **Solicita acceso**: el alta se crea al instante. Para **Perdí mi clave**, aprueba o rechaza desde **Cuentas**. | El recibo queda con token; sin ese enlace no muestra nombre ni contacto. |
| Cualquiera | Escribe una clave incorrecta, abre una página de otra app o envía un formulario sin sesión. | Vuelve al ingreso con el error, o recibe una página 404 propia con enlace al inicio. |
| Cualquiera | Abre la app en un teléfono de 320 a 390 px. | Sin scroll horizontal de página; las tablas se convierten en fichas y las acciones quedan después de los datos en las páginas de consulta. |

Los formularios de cada acción aparecen cuando hay datos compatibles: por ejemplo, **Cancelar reserva** se muestra al tener una reserva y **Registrar salida** cuando hay una reserva en curso. Para probar la sobreestadía y los reembolsos del 50% y 0%, inicia las apps con `--simulacion` y usa el campo **Hora de la operación**.

## Pruebas y revisión

La copia incluye una revisión de UI/UX con evidencia reproducible:

| Comprobación | Resultado |
|---|---|
| Personas orgánicas simuladas | **50/50** sin fallas |
| Pruebas de regresión | **4/4** aprobadas |
| `verificar_entrega.py` | **100/100** |
| Capturas de barrido | **28**, sin overflow ni errores de consola |
| Capturas de evidencia | **11**, en `REVISION/capturas/` |

```bash
python -m unittest discover -s REVISION/tests -p "test_*.py"
python REVISION/tests/personas.py
python verificar_entrega.py
```

El informe completo está en `REVISION/INFORME_REVISION.md`, la matriz de personas en `REVISION/PERSONAS.md`, los resultados en `REVISION/tests/RESUMEN_PERSONAS.md` y el sistema visual en `REVISION/DISENO.md`. Las pruebas usan bases SQLite temporales, no tocan `estacionamientos.db` y no envían Telegram.

### Recorrido completo de una persona sin cuenta

Usuario que quiere reservar:

1. Entra a `http://localhost:8000` y elige **Solicita acceso**.
2. Completa nombre, contacto y la clave que usará; la cuenta queda creada al instante y el recibo muestra el ID y un enlace para entrar.
3. Pide a Administración que cargue saldo a tu ID (el recibo lo muestra; sin saldo no se puede reservar).
4. Entra con ese ID y tu clave, elige una franja y envía. La reserva se confirma sola en la plaza de mejor ajuste; no hace falta que Administración la asigne.

Propietario que quiere ofrecer su plaza:

1. Entra a `http://localhost:8001` y elige **Solicita acceso** (el formulario ya viene como Propietario).
2. La cuenta se crea al instante; en Administrador → **Plazas**, vincula una plaza a ese propietario.
3. En Propietario → **Mis plazas**, ofrece la plaza.
4. Desde ese momento aparece en la disponibilidad de los usuarios y se puede reservar.

La cuenta la puede crear cualquier persona, pero nace sin plazas: el propietario necesita que Administración le vincule una plaza y el restablecimiento de clave sigue siendo manual para acreditar identidad. Si el bot de Telegram está configurado, avisa de cada recuperación de clave; el recibo con enlace sirve para seguir el estado.

### Dashboard de Administración

La página **Dashboard** resume el periodo en cinco KPI, tres gráficos y el reparto de ingresos:

| KPI | Fórmula | Unidad |
| --- | --- | --- |
| Utilización de la capacidad ofrecida | horas vendidas / horas de la ventana declarada menos bloqueos x 100 | % |
| Ingresos del periodo | suma de montos no cancelados | CLP |
| Duración promedio de estadía | minutos / reservas cerradas | min |
| Tasa de cancelación | canceladas / reservas x 100 | % |
| Frecuencia de contingencias | (reubicaciones + cancelaciones sin comodín + no presentaciones) / reservas x 100 | por 100 reservas |

Los gráficos son ingresos por día, reservas por banda horaria y ocupación por hora. Los filtros son **Desde**, **Hasta** y **Datos** (todos, reales o ficticios). Todo se calcula en cada consulta: al asignar, cancelar o generar datos, los indicadores y los gráficos cambian sin reconstruir nada.

**Generar historial ficticio** vive al final del dashboard, dentro de **Herramientas de demostración**, y crea entre 1 y 90 días de operaciones con las mismas reglas del sistema. Pide confirmación antes de reemplazar el historial anterior. Queda marcado con `origen = 'ficticio'`, el dashboard lo advierte en pantalla y el filtro permite separarlo de las observaciones reales.

El detalle de cada KPI, la prueba antes / despues y sus limitaciones estan en `docs/dashboard.md`.

## Avisos por Telegram

Las tres apps comparten un único bot. El token se lee de `telegram.local.json` (ignorado por git) o de `TELEGRAM_BOT_TOKEN`, y el chat de `TELEGRAM_CHAT_ID`. No compartas `telegram.local.json`: contiene el token. Si no hay chat configurado, se usa el último chat que haya escrito al bot: ábrelo y envía `/start` una vez. Para probar el envío:

```bash
python -m estacionamientos.avisos
```

Se avisa de solicitudes de acceso nuevas, reservas solicitadas, asignaciones, reasignaciones, cancelaciones, salidas, bloqueos, ofertas y cambios de cuentas. La clave de acceso nunca se envía: aparece como `Clave: (oculta)`. Los avisos salen en segundo plano; si Telegram no responde, la operación sigue igual. Cada mensaje usa el formato HTML del bot: encabezado, acción con emoji, resultado en cita y datos en viñetas.

Los avisos de recuperación de clave traen **✅ Aprobar** y **❌ Rechazar**. Los de una reserva nueva traen **✅ Plaza 1**, **✅ Plaza 2** (las disponibles) y **❌ Rechazar**. Los de una reserva ya asignada traen **🚗 Registrar salida** y **❌ Cancelar reserva**; si pulsas salida antes del inicio, el bot avisa que todavía no corresponde. Al pulsar, el bot ejecuta la misma operación que el panel, con las mismas reglas y el historial; el mensaje se actualiza y los botones desaparecen. Solo el chat configurado puede usarlos, y la app de Administración debe estar corriendo para escuchar las pulsaciones.

No se envían correos, SMS ni notificaciones push a los usuarios: el aviso llega al chat configurado de Administración, y cada usuario ve el estado al abrir su app.

## Reglas de negocio

- El propietario tiene prioridad: al bloquear, las reservas afectadas se reubican a un comodin o, si no hay, se cancelan con reembolso total.
- Un estacionamiento no admite dos reservas superpuestas y deja **30 minutos libres entre dos usos** (`tarifa.BUFFER_MIN`), para que un atraso no afecte al siguiente. Al confirmar un turno que ya comienza, la salida de la ocupacion anterior debe quedar registrada.
- Un cliente tampoco puede tener dos reservas o solicitudes activas en la misma franja.
- Solo se reserva un estacionamiento ofrecido, dentro del horario que declaro el propietario y sin bloqueos para la franja solicitada. La asignacion y reasignacion rechazan reservas vencidas.
- **Asignacion automatica:** al solicitar, el sistema elige la plaza de **mejor ajuste** (la ventana libre mas corta que admite la franja) y solo entonces descuenta monto y garantia. Si ninguna plaza alcanza, intenta **reacomodar** una reserva cambiable; si aun asi no cabe, rechaza sin cobrar. Una solicitud `pendiente` queda solo para el flujo manual de Administracion.
- **Horario del propietario:** cada plaza declara su ventana por dia de la semana y puede aplicar el mismo tramo a varios dias de una vez (o a toda la semana con **Todos**). Fuera de ella no se ofrece; sin horario declarado se ofrece las 24 horas.
- **Cambio de plaza:** el cliente cambia de plaza sin costo hasta **10 minutos antes** del inicio (`tarifa.CAMBIO_MIN`); despues queda fija.
- Duracion de 1 a 2 horas, con anticipacion de 15 minutos a 7 dias.
- Tarifa por bloque de 30 minutos segun la banda horaria: $600 Valle AM (06:00-07:59), $900 Punta Oficina (08:00-17:59), $600 Valle PM (18:00-20:59) y $400 Nocturna (21:00-23:29).
- Reparto de ingresos 70% propietario, 15% administracion y 15% plataforma, calculado en el dashboard.
- Prepago: la reserva se paga por adelantado desde el saldo del cliente. Al solicitar se descuentan el monto y una garantia del 50% del monto, con un minimo de $500. Sin saldo suficiente no se puede reservar.
- Garantia: si el cliente registra su llegada dentro de los 20 minutos desde el inicio (o antes), la garantia vuelve a su saldo como credito. Si no se presenta, la garantia se retiene y el monto de la reserva queda como credito.
- Cancelacion: una solicitud pendiente devuelve el monto y la garantia completos, porque todavia no hubo uso. Una reserva asignada devuelve la garantia mas el 100% del monto hasta 1 hora antes, el 50% desde ahi hasta el inicio y el 0% despues.
- Recargas: sin pasarela de pago, Administracion registra la recarga a favor del cliente y queda en la tabla `movimientos`.
- Sobreestadia: desde el minuto 6 de atraso, $60 por minuto, que se descuenta del saldo.
- No presentacion: pasados los 20 minutos sin llegada, Administracion registra la no presentacion; la reserva se cancela y el saldo queda a favor del cliente salvo la garantia.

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
| `estacionamientos/consola.py` | Terminal de Administracion, sin clave en la demo. |
| `estacionamientos/avisos.py` | Avisos de operaciones a un chat de Telegram, en segundo plano. |
| `estacionamientos/arranque.py` | Levanta las tres apps de la demo en una sola terminal y muestra las tres URL. |
| `estacionamientos/web.py` | Tres aplicaciones web locales, con páginas por tarea, navegación propia y sesiones separadas. |
| `estacionamientos/tarifa.py` | Bandas horarias, precio por bloque de 30 minutos y reparto 70/15/15. |
| `estacionamientos/dashboard.py` | Cinco KPI, tres gráficos y reparto de ingresos, calculados en cada consulta. |
| `estacionamientos/ficticio.py` | Genera el historial ficticio de demostracion, marcado como tal. |
| `verificar_entrega.py` | Mide el avance contra la rubrica: ejecuta el sistema y estima el puntaje. |
| `generar_informe.py` | Convierte `docs/informe_final.md` en `docs/informe_final.docx` con la pauta de formato; el PDF final se exporta desde Word. |
| `generar_guias.py` | Genera las tres guias ilustradas en PDF a partir de las pantallas y reglas del sistema. |
| `docs/guias/` | Una guia por rol: Usuario, Propietario y Administrador (6, 6 y 7 paginas). |
| `analisis/` | Datos originales, scripts y figuras del analisis economico. |
| `docs/documento_tecnico.md` | Modulos, funcionalidades, reglas de negocio y estructura de datos. |
| `docs/dashboard.md` | KPI, gráficos, filtros, historial ficticio y prueba antes / después. |
| `docs/informe_final.md`, `.docx` y `.pdf` | Informe final de nueve secciones, con formato de la pauta. |
| `docs/guion_presentacion.md` | Guion de la presentacion de 20 minutos, con plan B. |
| `docs/defensa.md` | Cuarenta preguntas probables con respuesta asignada por integrante. |
| `REVISION/DISENO.md` | Tokens, componentes y reglas de continuidad visual. |
| `REVISION/INFORME_REVISION.md` | Hallazgos, correcciones, verificación y límites de la revisión. |
| `REVISION/PERSONAS.md` | Matriz de las 50 personas simuladas y sus recorridos. |
| `REVISION/capturas/` | Capturas de escritorio y móvil con datos de demostración. |
| `REVISION/tests/` | Pruebas de regresión y simulación de las 50 personas. |

Cada operacion relevante queda en la tabla `historial` con estacionamiento, propietario, cliente, fecha, horas, estado, valor y origen. El origen separa las operaciones reales de las del historial ficticio de demostracion.

## Decisiones de diseño

- **Logica separada de la interfaz:** asi la terminal y la web comparten las mismas reglas.
- **Una tarea por página:** cada app divide sus acciones y tablas en tres páginas para que se entienda de inmediato qué se puede hacer en cada una.
- **Acciones a la vista:** cada página usa la misma banda “Acciones” al inicio, con tarjetas visibles y una rejilla de dos columnas en escritorio; sin acordeones en cascada. Las acciones destructivas se distinguen con un borde y botón ámbar.
- **Ayuda en la acción:** la explicación breve vive dentro de cada tarjeta; se quitaron las tarjetas de ayuda duplicadas de Reservar y Mis plazas.
- **Solicitud de acceso pública:** quien no tiene cuenta puede pedirla desde el ingreso sin depender de que un administrador adivine sus datos.
- **Credenciales visibles una sola vez:** el ID y la clave se muestran separados, con botones de copia y la advertencia de que la clave no se vuelve a mostrar.
- **Costo antes de pagar:** la reserva muestra una franja sugerida, el monto, la garantía y el total; el cobro ocurre solo al enviar.
- **Ciclo de oferta:** el propietario puede ofrecer o retirar la oferta de una plaza; las reservas ya confirmadas se mantienen.
- **Operaciones administrativas compartidas:** la terminal y la app de Administrador usan el mismo servicio y las mismas reglas.
- **Tema claro y sobrio en la web:** es una herramienta de trabajo con tablas y formularios, y se pidió una presentación profesional.
- **Estado legible:** los estados se muestran como píldoras con texto y tinte, y las tablas usan títulos específicos para no repetir el de la página.
- **Estados vacíos con siguiente paso:** las tablas explican qué hacer cuando no hay datos, en vez de mostrar solo “Sin registros”.
- **Web accesible por teclado y lector de pantalla:** enlace para saltar al contenido, navegación con nombre, formularios con nombre propio, título distinto por rol, foco visible y contraste mayor a 5:1. Sin scroll horizontal de página desde 320 px; en móvil las tablas se convierten en fichas y las páginas de consulta muestran primero los datos.
- **Datos ficticios aislados:** el historial de demostración solo se muestra en el dashboard; las vistas de cliente, propietario y las tablas operativas de Administración filtran `origen = 'real'`.
- **Errores con salida:** las rutas inexistentes muestran una página 404 propia con enlace al inicio, en vez del error técnico del servidor.
- **Claves existentes preservadas:** al reiniciar la demo no se sobrescriben las claves ya configuradas.
- **Modo de simulación:** permite ensayar fechas, cancelaciones y sobreestadías con un reloj editable.

## Limitaciones

- No incluye pagos reales ni el control de acceso por patente.
- El pago es simulado: la recarga la registra Administración porque no hay pasarela conectada. La app muestra el ID que el cliente debe pedir para recargar, pero no tiene un botón de solicitud de recarga.
- La plaza no tiene precio propio, descripción ni foto; la tarifa se define por banda horaria, no por plaza.
- El reparto 70/15/15 se calcula y se muestra; no genera transferencias ni pagos.
- Las cuentas creadas desde Administración nacen con clave `1234` para la demo; en una instalación real hay que emitir una clave distinta. Las cuentas creadas por la persona eligen su propia clave.
- Si una persona olvida el ID y la clave, no hay búsqueda por correo o teléfono: necesita recordar el ID para pedir la recuperación.
- La terminal administrativa (`python main.py`) entra directo, sin clave, porque es una herramienta local de la demo.
- No hay correo, SMS ni notificaciones push a los usuarios: los avisos importantes llegan a un chat de Telegram configurado, y la entrega de credenciales depende del contacto indicado.
- Las apps escuchan solo en `127.0.0.1`. Para uso remoto hacen falta un despliegue con HTTPS y un plan de operación.
