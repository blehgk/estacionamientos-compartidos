# Informe de revisión estricta

## 1. Resumen ejecutivo

Se revisó el producto como una herramienta real, no solo como código: se levantaron
las tres apps sobre bases temporales, se recorrieron los flujos con navegador de
escritorio y móvil, se simularon **50 personas orgánicas** con contextos distintos y
se corrigieron los problemas de UI/UX y de flujo que aparecieron.

Resultado de la copia mejorada:

- **50/50 personas** completaron su recorrido sin fallas.
- **4/4 pruebas de regresión** propias aprobadas.
- **100/100** en `verificar_entrega.py` (se conserva el puntaje base).
- **28 capturas** de barrido y **11 capturas de evidencia** de escritorio, tableta
  y móvil; **0 desbordes horizontales** y **0 errores de consola** en los recorridos
  normales.
- La copia original del repositorio y GitHub **no se tocaron**.

El repositorio original queda intacto. Todo el trabajo vive en
`C:\Users\Zeta\Documents\proyect\copia`.

## 2. Método

1. Inventario de módulos, rutas, acciones y reglas.
2. Línea base visual y funcional con una base SQLite temporal.
3. Matriz de 50 personas: desde quien nunca ha reservado hasta quien ya conoce el
   flujo, incluyendo propietarios, administración, teclado, lector de pantalla,
   móvil de 320 px y errores deliberados.
4. Recorridos con Playwright sobre las tres apps, reloj simulado y base aislada por
   persona.
5. Correcciones acotadas en `copia/`, sin cambiar precios, plazos, reembolsos,
   asignación automática ni el modelo de datos salvo donde había un error.
6. Regresión funcional, visual y de accesibilidad.

La matriz completa está en `REVISION/PERSONAS.md`, los resultados en
`REVISION/tests/RESUMEN_PERSONAS.md` y las capturas en `REVISION/capturas/`:

`usuario_reservas_datos.png`, `usuario_actividad_datos.png`,
`propietario_dashboard_datos.png`, `admin_dashboard_datos.png`,
`admin_cuentas_datos.png`, `admin_reservas_datos.png`,
`movil390_usuario_reservas.png`, `movil320_usuario_reservas.png`,
`movil390_propietario_dashboard_datos.png`, `movil320_admin_dashboard_datos.png` y
`movil320_cuentas.png` (acciones visibles en 320 px).

## 3. Hallazgos y correcciones

| # | Severidad | Hallazgo | Evidencia | Corrección |
|---|---|---|---|---|
| 1 | Crítica | El formulario de historial ficticio pedía días de la semana en vez de cantidad de días: generaba siempre 30 y la persona no podía elegir 7. | `CAMPOS` tenía dos claves `dias`; la segunda pisaba a la primera. | Se separó `dias` (cantidad) de `dias_semana` (horario) y se agregó el campo numérico con valor 30. |
| 2 | Crítica | El administrador no podía registrar una no presentación de una reserva en curso: el formulario solo aparecía para reservas `confirmada`/`reubicada`, nunca para “en curso”. | Persona 32: el botón no existía a los 21 minutos del inicio. | El formulario incluye reservas en curso y sin salida; el servicio sigue validando la tolerancia de 20 minutos. |
| 3 | Alta | El previo de cancelación mostraba “150% del monto” al devolver monto + garantía. | Reserva de $1.800 con garantía de $900: el previo decía 150%. | Ahora muestra “100% del monto ($1.800) + garantía ($900)”. |
| 4 | Alta | Un usuario nuevo sin saldo quedaba en un callejón: el sistema decía “pide una recarga” pero no mostraba su ID ni un camino claro. | Persona 1/28: cuenta nueva con $0. | Aviso de saldo insuficiente en **Reservar**, con el ID visible; el encabezado muestra “Nombre (ID N)”. Se documenta la recarga manual como limitación. |
| 5 | Alta | La reserva no mostraba costo antes de cobrar, no traía horario sugerido y dejaba al usuario en el formulario después de confirmar. | Persona 5/11: campos vacíos y sin monto previo. | Franja sugerida, costo/garantía estimados en vivo, `min`/`max` y redirección a **Mis reservas** con un mensaje que incluye monto, garantía, saldo y ubicación. |
| 6 | Alta | **Mi actividad** no mostraba los movimientos de saldo: recargas, pagos, reembolsos y garantías no aparecían. | Persona 11: la página solo tenía eventos de reserva. | Se separaron **Movimientos de saldo** (con saldo resultante) e **Historial de reservas**. |
| 7 | Alta | El dashboard de Administración tenía una barra lateral de 330 px ocupada por una herramienta de demo; los KPI quedaban en 3+2 y las gráficas se apretaban. | Captura base `admin_dashboard.png`. | El dashboard usa todo el ancho; “Generar historial ficticio” pasó a **Herramientas de demostración** al final y pide confirmación. |
| 8 | Alta | El KPI de utilización ignoraba el horario declarado por el propietario; una plaza abierta solo de 08:00 a 18:00 contaba como 24 h. | Prueba de capacidad: 32 h ofrecidas con horario + bloqueo, no 48 h. | `_capacidad_ofrecida` calcula la ventana declarada (24 h si no hay), descuenta bloqueos y alimenta también la ocupación por hora. |
| 9 | Alta | La duración promedio usaba reservas abiertas cuando no había cerradas y decía “reservas cerradas” sin serlo. | Dashboard base con una reserva futura. | Solo cuenta reservas `cerrada`; si no hay, muestra 0 y “0 reservas cerradas”. |
| 10 | Alta | `demo.py` volvía a emitir las claves de demo en cada arranque, sobrescribiendo una clave de Administrador cambiada. | `arranque.preparar` emitía siempre 1234. | Solo emite acceso si la cuenta no tiene uno; conserva las claves existentes y lo informa en la terminal. |
| 11 | Media | La tabla de reservas del usuario no mostraba ubicación, usaba estados técnicos y no separaba monto de garantía. | Captura base `usuario_reservas.png`. | Columnas Plaza, Ubicación, Horario, Estado, Monto y Garantía; estados humanos (“Confirmada”, “Finalizada”, “En curso”). |
| 12 | Media | Las tablas vacías decían solo “Sin registros”. | Capturas base de Mis reservas y Admin. | Estados vacíos con siguiente paso, por ejemplo “Reserva tu primera plaza” o “Crea la primera cuenta”. |
| 13 | Media | Editar una plaza exigía nombre y ubicación, pero la ayuda decía que dejar vacío conservaba el valor. | Formulario `editar_plaza`. | Los dos campos son opcionales y conservan el valor actual si se dejan vacíos. |
| 14 | Media | Los formularios obligaban a elegir en selectores que tenían una sola opción. | Persona 19/24: reserva única; persona 37: plaza única. | El único valor se preselecciona; el usuario solo confirma. |
| 15 | Media | El alta mostraba a la vez campos de alta y de recuperación, y un selector de rol redundante. | Formulario base `/solicitar`. | El rol lo determina la app; solo se muestra clave (alta) o ID (reset); el otro bloque se oculta y deshabilita. |
| 16 | Media | Una recuperación con ID inexistente se aceptaba y dejaba una solicitud que Administración no podía resolver. | Persona 10. | Se valida el ID antes de crear la solicitud y se explica el error. |
| 17 | Media | El recibo de alta no ofrecía un camino directo para entrar. | Persona 1. | Enlace “Ir a iniciar sesión con mi ID” y enlace copiable para consultar el estado. |
| 18 | Media | Las rutas inexistentes mostraban el 404 técnico del servidor. | `/reservas` en la app de Propietario. | Página 404 propia, con enlace al inicio, y `/solicitar` bloqueado en Administración. |
| 19 | Media | En móvil, las páginas de consulta mostraban primero el formulario de acciones y después los datos. | Captura base `movil_reservas_usuario.png`. | Las páginas de consulta muestran primero los datos; las de acción mantienen el formulario arriba. |
| 20 | Media | Los filtros del dashboard en móvil dejaban etiquetas separadas de sus campos. | Captura 320 base. | Los filtros se apilan en una columna con etiqueta y campo juntos. |
| 21 | Media | La etiqueta “Cuentas y accesos” no cabía bien en la navegación móvil. | Captura 390/320. | Se acortó a **Cuentas**; la descripción de la página explica el resto. |
| 22 | Media | Las gráficas usaban `preserveAspectRatio="none"`, deformando textos, y la de línea inventaba “1%” cuando no había datos. | Capturas base. | Se conserva la proporción, se amplió el margen del eje y sin datos se muestra “Sin datos”. |
| 23 | Media | “Ver datos” se mostraba en gráficos vacíos y abría una tabla sin filas. | Dashboard base. | Solo aparece cuando hay datos. |
| 24 | Media | El dashboard del propietario mostraba el estado crudo `liberado` y no destacaba su parte neta. | Captura base. | Estado “Ofrecida” y aviso “Tu parte (70%)” sobre el bruto del período. |
| 25 | Media | **Cuentas** no mostraba el saldo de los clientes; cargar saldo obligaba a recordarlo o adivinarlo. | Captura base `admin_cuentas.png`. | Columna Saldo y saldo actual en el selector de recarga. |
| 26 | Media | Con solicitudes pendientes, el formulario abierto seguía siendo “Crear cliente”, no “Aprobar solicitud”. | Persona 48. | Si hay solicitudes, se abre la aprobación y se muestra un aviso con la cantidad pendiente. |
| 27 | Baja | El generador ficticio podía dejar dos reservas pegadas sin los 30 minutos de colchón que declara. | `ficticio.py` elegía 0 minutos. | Avance mínimo de 30 minutos y 309 reservas/927 eventos en 30 días. |
| 28 | Baja | Faltaban tildes y algunas frases técnicas en la interfaz visible. | “Operacion”, “graficos”, “credito”, “dia”. | Copy revisado en las pantallas principales; se conservan los identificadores internos en ASCII. |
| 29 | Baja | La barra lateral con formularios largos podía quedar más alta que la ventana. | Formularios de Administración. | `max-height` y desplazamiento interno en escritorio. |
| 30 | Baja | Los KPI mostraban siempre fórmula y fuente, agregando ruido visual. | Dashboard base. | Quedan en “Fórmula y fuente”, cerrado por defecto. |
| 31 | Crítica | El historial ficticio se mezclaba en las vistas del cliente y del propietario: “Mis reservas” mostraba decenas de reservas de demostración y el dashboard del propietario sumaba ingresos ficticios. | Captura con datos: 20+ reservas ficticias en la cuenta del cliente. | Las vistas de cliente/propietario y las tablas operativas del administrador filtran `origen='real'`; el historial ficticio queda en el dashboard, con su aviso y filtro. |
| 32 | Media | Las acciones del panel estaban dentro de acordeones en cascada: había que abrir cada uno para saber qué formulario contenía. | Capturas base de Cuentas y Mis plazas. | Se quitaron los acordeones: todas las acciones se ven en tarjetas; con tres o más se usa una rejilla de ancho completo. Solo queda plegada la herramienta de historial ficticio, que es de demostración. |

## 4. Continuidad visual

La crítica visual encontró que la funcionalidad estaba resuelta, pero el sistema
cambiaba de forma según cuántas acciones tuviera cada página: unas veces las
acciones iban en una barra lateral, otras en una rejilla de ancho completo, y los
mismos formularios se veían como tarjetas dentro de otra tarjeta. Los botones
principales y los destructivos compartían el mismo azul, los estados eran texto
plano y algunos títulos de tabla repetían el título de la página.

Se unificó el sistema visual:

- **Una sola posición para las acciones:** banda “ACCIONES” al inicio de la página,
  con el mismo rótulo, línea y separación en las tres apps.
- **Un solo componente de acción:** tarjeta blanca con borde superior azul, título,
  ayuda, formulario y botón de ancho completo; borde ámbar para acciones
  destructivas (cancelar, rechazar, vuelvo ahora).
- **Rejilla de dos columnas** en escritorio, una columna en móvil; la última tarjeta
  impar ocupa el ancho completo. Una sola acción se limita a 44 rem para no
  convertir un formulario de dos campos en una planilla gigante.
- **Orden por flujo:** la acción principal de la página va primero y las
  destructivas al final; en Mis plazas las dos acciones cortas comparten fila y
  las tarjetas de una misma fila comparten altura. En Reservas, Asignar y
  Registrar salida van antes de Reasignar; en Cuentas, Aprobar solicitud sube
  al primer lugar cuando hay una pendiente.
- **Jerarquía de lectura:** título de página → banda de acciones → datos; en móvil,
  las páginas de consulta pueden mostrar primero los datos.
- **Estados como píldoras** con texto y tinte (confirmada, pendiente, cancelada,
  ofrecida, con acceso/sin acceso), no solo color.
- **Títulos de tabla específicos** (“Reservas de tu cuenta”, “Estado de tus plazas”,
  “Cuentas registradas”) para no repetir el título de la página.
- **Etiquetas móviles en las tablas del dashboard**, que antes se convertían en
  fichas sin nombre de columna.
- Se quitaron las tarjetas de ayuda duplicadas de **Reservar** y **Mis plazas**: la
  explicación breve vive dentro de cada acción, no en un segundo bloque.
- Tokens únicos de radio, borde, sombra, fondo y espaciado; una sola tipografía del
  sistema, sin dependencias externas.

La dirección es la de una herramienta de operación: la acción primero, el dato
después, y la misma anatomía en cada rol. No se agregaron ilustraciones ni fuentes
externas; la continuidad se resolvió con estructura, jerarquía y componentes. El
sistema completo quedó documentado en `REVISION/DISENO.md`.

## 5. Simulación de 50 personas

La matriz cubre:

- **Altas y acceso (1-10, 45-49):** alta instantánea, clave corta, contacto
  inválido, rol de propietario sin plaza, recuperación de clave, ID inexistente,
  aprobación y rechazo, creación de cuentas y recarga.
- **Reservas y pagos (11-28, 30):** reserva válida, precio por banda, fechas
  inválidas, duración, anticipación, doble reserva, doble envío, cambio de plaza,
  cancelación 100% y 50%, llegada, no presentación, salida con y sin recargo,
  saldo insuficiente y recarga.
- **Contingencias (31-36):** llegada a tiempo, llegada tardía, no presentación,
  sobreestadía, “Vuelvo ahora” y bloqueo del propietario con reubicación.
- **Propietario (37-44):** ofrecer, retirar, horario válido e inválido, quitar
  horario, bloquear y retirar bloqueo, editar plaza, recuperar plaza sin reserva.
- **Administración y dashboard (45-50):** crear cliente, cargar saldo, vincular
  plaza, aprobar/rechazar recuperación, generar historial ficticio.
- **Accesibilidad y dispositivo (7, 20-23):** móvil, teclado, lector de pantalla,
  etiquetas, 320 px, doble envío.

Cada persona tiene una base SQLite propia, un reloj simulado y puertos temporales;
no comparte estado con las demás. El detalle de cada recorrido, con su resultado,
está en `REVISION/tests/RESUMEN_PERSONAS.md`.

## 6. Verificación

| Comprobación | Resultado |
|---|---|
| `python REVISION/tests/personas.py` | 50/50 sin fallas |
| `python -m unittest discover -s REVISION/tests` | 4/4 OK |
| `python verificar_entrega.py` | 100/100 (17 páginas en Word) |
| Capturas de escritorio 1440×1000 | Sin desbordes ni errores de consola |
| Capturas móviles 390×844 y 320×844 | Sin desbordes; navegación y tablas legibles |
| Flujo de teclado | Login y reserva con Tab/Enter |
| Contraste y etiquetas | Campos con `label`, foco visible, tablas con nombre |
| Original y GitHub | Sin cambios ni envíos |

## 7. Decisiones y límites

Decisiones:

- Se conservaron las reglas de negocio y las seis funcionalidades; los cambios de
  UI no alteran precios, plazos, reembolsos ni asignación.
- Se mantuvieron las funciones que exige la rúbrica (dashboard, cambio de plaza,
  comodín, historial ficticio) pero se hicieron menos invasivas: el historial
  ficticio queda al final y con confirmación; las acciones secundarias quedan
  cerradas.
- Se priorizó que una persona nueva entienda qué hacer antes que mostrar toda la
  información técnica de una vez.

Límites que siguen existiendo:

- No hay pasarela de pago ni botón de solicitud de recarga dentro de la app: el
  cliente debe pedir la recarga a Administración con su ID.
- No hay búsqueda de ID por correo o teléfono; quien olvida ID y clave necesita
  ayuda de Administración.
- Las cuentas creadas desde Administración nacen con clave `1234` en la demo; en
  una instalación real hay que emitir una clave distinta.
- La terminal administrativa entra sin clave porque es una herramienta local.
- El reparto 70/15/15 se calcula y se muestra, pero no genera transferencias.
- La capacidad ofrecida usa el estado y horario actuales, no un histórico de oferta.
- Las reservas reubicadas a un comodín pueden no atribuirse al propietario original
  en su dashboard; es una limitación del modelo de atribución, no de la UI.

## 8. Cómo reproducir

```bash
cd C:\Users\Zeta\Documents\proyect\copia
python demo.py                 # demo normal
python -m unittest discover -s REVISION/tests
python REVISION/tests/personas.py
python verificar_entrega.py
```

Las pruebas no usan `estacionamientos.db` del proyecto original ni envían Telegram:
cada recorrido crea su propia base temporal con `ESTACIONAMIENTOS_SIN_TELEGRAM=1`.
