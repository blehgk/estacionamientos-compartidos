# Documento tecnico: entrega final (opcion A, dashboard): Estacionamientos Compartidos

## 1. Organizacion modular
| Modulo | Responsabilidad |
|---|---|
| `estacionamientos/db.py` | Conexion SQLite, esquema, datos de prueba (`sembrar`), solicitudes de acceso y registro del historial (`registrar`). |
| `estacionamientos/modelos.py` | Clases del dominio: `Periodo`, `Estacionamiento` y `Reserva`, y la excepcion `ReglaError`. Cada entidad aplica las reglas que dependen solo de sus datos (superposicion, reembolso escalonado, recargo por sobreestadia). |
| `estacionamientos/repositorio.py` | Clase `Repositorio`: consulta y actualiza entidades del dominio en SQLite. |
| `estacionamientos/servicios.py` | Clase `Sistema`: las 6 funcionalidades y las reglas que coordinan varias entidades (RN01 a RN05). No usa `input()` ni `print()`; las violaciones lanzan `ReglaError`. |
| `estacionamientos/acciones.py` | Validacion y formatos reutilizados por web, terminal y ensayo de negocio. |
| `estacionamientos/consola.py` | Terminal de Administracion, sin clave en la demo. |
| `estacionamientos/arranque.py` | Levanta las tres apps de la demo en una sola terminal y muestra las tres URL. Se invoca con `python -m estacionamientos.acceso` o `python demo.py`. |
| `estacionamientos/web.py` | Tres apps locales autenticadas, cada una con tres paginas. Tambien se puede iniciar una por rol con `python -m estacionamientos.web usuario`, `propietario` o `administrador`. |
| `estacionamientos/acceso.py` | Credenciales con sal y hash scrypt. `python -m estacionamientos.acceso` inicia la demo; con `--configurar CLAVE` solo cambia la clave de Administrador. |
| `estacionamientos/paneles.py` | Autorizacion de operaciones, solicitudes de acceso y vistas segun rol y cuenta. |
| `estacionamientos/tarifa.py` | Bandas horarias, precio por bloque de 30 minutos y reparto 70/15/15. |
| `estacionamientos/dashboard.py` | Cinco KPI, tres gráficos y reparto de ingresos, calculados en cada consulta. |
| `estacionamientos/ficticio.py` | Genera el historial ficticio de demostracion, marcado con origen `ficticio`. |
| `generar_guias.py` | Genera las tres guias ilustradas en PDF (Usuario, Propietario y Administrador) con portada, pasos, maquetas de las pantallas y contingencias. |
| `main.py` | Punto de entrada de la version de terminal. |

**Clases utilizadas.** `Periodo` (intervalo semiabierto: `se_superpone`, `contiene`, `minutos`), `Estacionamiento` (`es_comodin`, `esta_liberado`), `Reserva` (`reembolso`, `recargo`, `esta_activa`), `Repositorio` (persistencia), `Sistema` (casos de uso del propietario, el cliente y el administrador), `ReglaError` (excepcion de dominio) y `Handler` (servidor web). Las reglas del dominio y el acceso a datos se encuentran en modulos separados, `Sistema` solo coordina y `Repositorio` aisla el SQL, por lo que las interfaces no conocen la base de datos. Cada operacion de `Sistema` recibe la hora (`ahora`), de modo que se prueba sin depender del reloj y la demostracion puede simular horas.

## 2. Funcionalidades
| Usuario | Obligatoria | Propia |
|---|---|---|
| Propietario | `liberar`, `bloquear` | `vuelvo_ahora`, `retirar` |
| Cliente | `reservar`, `cancelar` | Cancelacion con reembolso escalonado (`Sistema.cancelar` y `Reserva.reembolso`) |
| Administrador | `asignar`, `reasignar` | `registrar_salida` (sobreestadia) |

- **Reservar:** valida duracion, anticipacion y que exista un estacionamiento compatible; la reserva queda `pendiente`.
- **Asignar:** el administrador confirma la reserva en un estacionamiento normal, liberado y sin conflicto.
- **Reasignar:** mueve una reserva a otro estacionamiento (incluye comodines) tras verificar que no haya conflicto.
- **Ofrecer plaza:** habilita reservas y conserva los bloqueos. Retirar la oferta deja de aceptar reservas nuevas sin cancelar las ya confirmadas. Retirar un bloqueo elimina la franja seleccionada. Solo lo puede usar su propietario.
- **Bloquear:** solo el propietario del estacionamiento (nunca un comodin); crea un bloqueo; las reservas afectadas se reubican a un comodin libre o, si no hay, se cancelan con reembolso total.
- **Vuelvo ahora:** bloquea desde el momento actual hasta el fin de la reserva, reubica al cliente y acredita el tiempo no utilizado. Los reembolsos descuentan el credito ya abonado por reubicacion.
- **Registrar salida:** cierra una reserva activa desde su hora de inicio y calcula el recargo si supera la tolerancia.

**Justificacion de las funcionalidades propias.** "Vuelvo ahora" permite que el propietario recupere su plaza ante un cambio de planes. El credito escalonado compensa al cliente segun la anticipacion de su aviso. El recargo por sobreestadia ayuda a la administracion a gestionar atrasos que afectan la disponibilidad.

### Paginas web por rol

Cada app expone solo sus rutas y muestra en cada pagina las acciones y tablas de esa tarea. La raiz `/` redirige a la primera pagina.

| App | Ruta | Contenido |
|---|---|---|
| Usuario | `/reservar` | Solicitar reserva en un paso: consulta, asigna y cobra; reglas de la reserva. |
| Usuario | `/reservas` | Tabla de reservas propias y cancelacion con credito calculado. |
| Usuario | `/actividad` | Movimientos de saldo (recargas, pagos, reembolsos, garantías) e historial de reservas. |
| Propietario | `/plazas` | Ofrecer o retirar la oferta de plazas y revisar su estado actual. |
| Propietario | `/bloqueos` | Bloquear por horario, retirar bloqueos y ver los bloqueos vigentes. |
| Propietario | `/actividad` | Reservas de sus plazas, Vuelvo ahora e historial. |
| Propietario | `/dashboard` | Cinco KPI propios (ingresos, reservas, horas vendidas, uso de la oferta, contingencias), dos gráficos, su parte del 70%, próximas reservas, estado de sus plazas y bloqueos. |
| Administrador | `/reservas` | Asignar, reasignar, rechazar, registrar salidas e historial. |
| Administrador | `/plazas` | Vincular plazas, consultar disponibilidad y revisar bloqueos. |
| Administrador | `/cuentas` | Crear clientes y propietarios, aprobar solicitudes, emitir accesos y ver usuarios. |
| Administrador | `/dashboard` | Cinco KPI del periodo, tres gráficos, filtros por fecha y origen, reparto de ingresos y herramientas de demostración para generar historial ficticio. |

### Solicitud de acceso y credenciales

Las apps de Usuario y Propietario exponen `GET/POST /solicitar` sin sesión. El rol lo determina la app y el formulario pide tipo (`alta` o `reset`), nombre, contacto y, según el caso, la clave elegida o el ID de la cuenta. El campo que no corresponde se oculta y se deshabilita en el navegador. **El alta es automática**: `Sistema.alta_automatica` crea la cuenta, emite el acceso y deja la solicitud en `aprobada` con el `usuario_id`; el recibo muestra el ID y un enlace para iniciar sesión. La cuenta nace sin plazas, así que vincular un estacionamiento sigue siendo una acción de Administración. El `reset` queda pendiente, valida que el ID exista y Administración lo aprueba desde **Cuentas** emitiendo una clave nueva. La respuesta muestra la cuenta y la clave en campos separados con botones de copia y el aviso de que la clave no se vuelve a mostrar. La sesión de login usa PRG: un fallo redirige a `/?error=credenciales` y conserva el ID ingresado. El recibo público usa un token no adivinable en la URL; sin token no expone nombre ni contacto.

### Guias ilustradas por rol

`generar_guias.py` produce tres PDF A4 independientes en `docs/guias/`: Usuario (6 paginas), Propietario (6) y Administrador (7). Cada uno tiene portada, pasos numerados, maquetas de las pantallas reales con sus etiquetas, diagramas de flujo y una tabla de contingencias. El contenido se apoya en las mismas reglas de negocio (RN02, RN07, RN09, RN11, RN12, RN14 y RN15) y en la base de demostracion. Se generan con ReportLab, una dependencia solo de documentacion: los PDF ya estan en el repositorio y la aplicacion sigue usando solo la biblioteca estandar.

## 3. Reglas de negocio implementadas
| Regla | Donde |
|---|---|
| RN01 Prioridad del propietario | `Sistema.bloquear` y `Sistema.vuelvo_ahora`: consideran todas las reservas activas, incluidas las reubicadas. |
| RN02 No superposicion y colchon | `Repositorio.hay_conflicto(..., buffer_min)`: intervalos semiabiertos y 30 minutos libres entre dos usos de la misma plaza (`tarifa.BUFFER_MIN`). |
| RN03 Disponibilidad | `Sistema.estacionamientos_compatibles` y `Sistema._apto`: solo `liberado`, dentro del horario declarado, sin bloqueo y con hueco suficiente. |
| RN04 Consistencia de estados | Las operaciones validan el estado antes de modificar la reserva y registran los cambios relevantes en el historial. |
| RN05 (propia) Reembolso escalonado | `Reserva.reembolso`: una solicitud pendiente devuelve 0 porque no tiene cobro; una reserva asignada devuelve 100% con al menos 1 h de aviso, 50% con menos de 1 h y 0% desde el inicio. |
| RN05 (propia) Sobreestadia | `Reserva.recargo`: desde el minuto 6 de atraso, $60 por minuto (`60 × (atraso − 5)`). |
| RN06 Sin superposicion por cliente | `Sistema.reservar` y `Repositorio.cliente_tiene_conflicto`: un cliente no puede tener dos reservas o solicitudes activas en la misma franja. |
| Duracion y anticipacion | `Sistema.reservar`: 60–120 min; 15 min a 7 dias de anticipacion. |
| RN07 (propia) Tarifa por banda | `tarifa.monto`: bloque de 30 min a $600 (Valle AM), $900 (Punta Oficina), $600 (Valle PM) y $400 (Nocturna), alineada con el analisis economico. |
| RN08 (propia) Reparto de ingresos | `tarifa.reparto`: 70% propietario, 15% administracion y 15% plataforma sobre el monto bruto. |
| RN09 (propia) Prepago y garantia | `Sistema.reservar`: exige saldo suficiente y descuenta el monto mas una garantia del 50% (`tarifa.garantia`). La garantia vuelve con la llegada a tiempo y se retiene si no hay llegada. |
| RN10 (propia) No presentacion | `Sistema.registrar_no_presentacion`: pasados 20 minutos desde el inicio y sin llegada, cancela la reserva, retiene la garantia y devuelve el monto como credito. |
| RN11 (propia) Horario del propietario | `Sistema.definir_horarios`, `Sistema.quitar_horarios` y `Repositorio.horarios`: ventana por plaza y dia, con varios dias o la semana completa en un paso; quitar un dia lo cierra, y sin filas la plaza se ofrece 24 h. |
| RN12 (propia) Asignacion automatica y mejor ajuste | `Sistema.reservar_automatico` y `Sistema._hueco`: elige la plaza cuyo hueco libre es el mas pequeno que admite la franja y cobra solo despues de tener plaza; si no hay, rechaza sin cobrar. |
| RN13 (propia) Reacomodo | `Sistema._reacomodar`: si ninguna plaza admite la franja, mueve una reserva cambiable (a mas de 10 minutos del inicio) a otra ventana y registra `reacomodada`. |
| RN14 (propia) Cambio de plaza | `Sistema.cambiar_plaza`: hasta `tarifa.CAMBIO_MIN` (10) minutos antes del inicio, sin costo ni movimiento de saldo. |
| RN16 (propia) Edicion de la plaza | `Sistema.editar_estacionamiento`: el propietario corrige nombre y ubicacion; un campo vacio conserva el valor actual y todo cambio deja el evento `plaza_editada`. |
| RN15 (propia) Alta automatica de cuentas | `Sistema.alta_automatica`: crea la cuenta y emite el acceso en el mismo paso. La cuenta nace sin plazas; vincular una plaza y restablecer la clave siguen en Administracion. |

## 4. Estructura de datos (SQLite, `estacionamientos.db`)
- `propietarios(id, nombre)`
- `clientes(id, nombre, credito)`
- `estacionamientos(id, propietario_id, tipo [normal|comodin], estado [liberado|bloqueado], nombre, ubicacion)`
- `accesos(rol, usuario_id, sal, clave)`: credenciales separadas por rol con hash.
- `solicitudes_acceso(id, tipo [alta|reset], rol, nombre, usuario_id, token, contacto, detalle, estado [pendiente|aprobada|rechazada], creada, resuelta)`: pedidos publicos de cuenta nueva o recuperacion de clave.
- `bloqueos(id, parking_id, inicio, fin, motivo)`
- `horarios(id, parking_id, dia 0-6, desde HH:MM, hasta HH:MM)`: ventana declarada por el propietario; `definir_horario` reemplaza la del dia.
- `reservas(id, parking_id, cliente_id, inicio, fin, estado, monto, garantia, llegada, origen)`; estados: `pendiente`, `confirmada`, `en_curso`, `cerrada`, `cancelada`, `reubicada`; `garantia` guarda el deposito retenido, `llegada` la marca de llegada y `origen` separa `real` de `ficticio`.
- `movimientos(id, ts, cliente_id, reserva_id, tipo, monto, detalle)`: cada movimiento del saldo (recarga, pago de reserva, garantia devuelta, reembolso, devolucion de monto, recargo). El saldo vigente es `clientes.credito`; la suma de movimientos debe coincidir con el.
- `historial(id, ts, evento, reserva_id, parking_id, propietario_id, cliente_id, inicio, fin, estado, valor, detalle, origen)`: una fila por cada creacion, asignacion, reasignacion, bloqueo, liberacion, reubicacion, cancelacion, llegada, no presentacion, «vuelvo ahora» y cierre. Permite reconstruir estacionamiento, propietario, cliente, fecha, hora de inicio y termino, estado y valor para la Entrega 3.

## 5. Limitaciones conocidas
Sin pasarela de pago real (la recarga la registra Administracion y el reparto 70/15/15 se calcula pero no se transfiere), sin cobro automatico de la no presentacion (la registra Administracion) y sin control de acceso por patente. El nivel «En observacion» del propietario tampoco esta implementado. El horario declarado es semanal y de un tramo por dia: no admite excepciones por fecha (para eso esta el bloqueo) ni ventanas que crucen la medianoche. Tampoco hay precio, descripcion o foto por plaza, ni notificaciones automaticas de aprobacion. Las URLs de las apps se configuran con ESTACIONAMIENTOS_URL_USUARIO y ESTACIONAMIENTOS_URL_PROPIETARIO. Las guias se regeneran con `python generar_guias.py`, que requiere ReportLab; el modulo no se importa desde `estacionamientos/`.
