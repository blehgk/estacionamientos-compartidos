# Documento tecnico: Entrega 2: Estacionamientos Compartidos

## 1. Organizacion modular
| Modulo | Responsabilidad |
|---|---|
| `estacionamientos/db.py` | Conexion SQLite, esquema, datos de prueba (`sembrar`) y registro del historial (`registrar`). |
| `estacionamientos/modelos.py` | Clases del dominio: `Periodo`, `Estacionamiento` y `Reserva`, y la excepcion `ReglaError`. Cada entidad aplica las reglas que dependen solo de sus datos (superposicion, reembolso escalonado, recargo por sobreestadia). |
| `estacionamientos/repositorio.py` | Clase `Repositorio`: consulta y actualiza entidades del dominio en SQLite. |
| `estacionamientos/servicios.py` | Clase `Sistema`: las 6 funcionalidades y las reglas que coordinan varias entidades (RN01 a RN05). No usa `input()` ni `print()`; las violaciones lanzan `ReglaError`. |
| `estacionamientos/acciones.py` | Validacion y formatos reutilizados por web, terminal y ensayo de negocio. |
| `estacionamientos/consola.py` | Terminal autenticada de Administracion. |
| `estacionamientos/web.py` | Tres apps locales autenticadas, cada una con tres paginas. Se inicia una por rol con `python -m estacionamientos.web usuario`, `propietario` o `administrador`. |
| `estacionamientos/acceso.py` | Credenciales con sal y hash scrypt. |
| `estacionamientos/paneles.py` | Autorizacion de operaciones y vistas segun rol y cuenta. |
| `main.py` | Punto de entrada de la version de terminal. |

**Clases utilizadas.** `Periodo` (intervalo semiabierto: `se_superpone`, `contiene`, `minutos`), `Estacionamiento` (`es_comodin`, `esta_liberado`), `Reserva` (`reembolso`, `recargo`, `esta_activa`), `Repositorio` (persistencia), `Sistema` (casos de uso del propietario, el cliente y el administrador), `ReglaError` (excepcion de dominio) y `Handler` (servidor web). Las reglas del dominio y el acceso a datos se encuentran en modulos separados, `Sistema` solo coordina y `Repositorio` aisla el SQL, por lo que las interfaces no conocen la base de datos. Cada operacion de `Sistema` recibe la hora (`ahora`), de modo que se prueba sin depender del reloj y la demostracion puede simular horas.

## 2. Funcionalidades
| Usuario | Obligatoria | Propia |
|---|---|---|
| Propietario | `liberar`, `bloquear` | `vuelvo_ahora` |
| Cliente | `reservar`, `cancelar` | Cancelacion con reembolso escalonado (`Sistema.cancelar` y `Reserva.reembolso`) |
| Administrador | `asignar`, `reasignar` | `registrar_salida` (sobreestadia) |

- **Reservar:** valida duracion, anticipacion y que exista un estacionamiento compatible; la reserva queda `pendiente`.
- **Asignar:** el administrador confirma la reserva en un estacionamiento normal, liberado y sin conflicto.
- **Reasignar:** mueve una reserva a otro estacionamiento (incluye comodines) tras verificar que no haya conflicto.
- **Ofrecer plaza:** habilita reservas y conserva los bloqueos. Retirar un bloqueo elimina la franja seleccionada. Solo lo puede usar su propietario.
- **Bloquear:** solo el propietario del estacionamiento (nunca un comodin); crea un bloqueo; las reservas afectadas se reubican a un comodin libre o, si no hay, se cancelan con reembolso total.
- **Vuelvo ahora:** bloquea desde el momento actual hasta el fin de la reserva, reubica al cliente y acredita el tiempo no utilizado. Los reembolsos descuentan el credito ya abonado por reubicacion.
- **Registrar salida:** cierra una reserva activa desde su hora de inicio y calcula el recargo si supera la tolerancia.

**Justificacion de las funcionalidades propias.** "Vuelvo ahora" permite que el propietario recupere su plaza ante un cambio de planes. El credito escalonado compensa al cliente segun la anticipacion de su aviso. El recargo por sobreestadia ayuda a la administracion a gestionar atrasos que afectan la disponibilidad.

### Paginas web por rol

Cada app expone solo sus rutas y muestra en cada pagina las acciones y tablas de esa tarea. La raiz `/` redirige a la primera pagina.

| App | Ruta | Contenido |
|---|---|---|
| Usuario | `/reservar` | Solicitar reserva, consultar disponibilidad y reglas de la reserva. |
| Usuario | `/reservas` | Tabla de reservas propias y cancelacion con credito calculado. |
| Usuario | `/actividad` | Historial de movimientos y creditos de la cuenta. |
| Propietario | `/plazas` | Ofrecer plazas y revisar su estado actual. |
| Propietario | `/bloqueos` | Bloquear por horario, retirar bloqueos y ver los bloqueos vigentes. |
| Propietario | `/actividad` | Reservas de sus plazas, Vuelvo ahora e historial. |
| Administrador | `/reservas` | Asignar, reasignar, rechazar, registrar salidas e historial. |
| Administrador | `/plazas` | Vincular plazas, consultar disponibilidad y revisar bloqueos. |
| Administrador | `/cuentas` | Crear clientes y propietarios, emitir accesos y ver usuarios. |

## 3. Reglas de negocio implementadas
| Regla | Donde |
|---|---|
| RN01 Prioridad del propietario | `Sistema.bloquear` y `Sistema.vuelvo_ahora`: consideran todas las reservas activas, incluidas las reubicadas. |
| RN02 No superposicion | `Periodo.se_superpone` y `Repositorio.hay_conflicto`: intervalos semiabiertos, una reserva puede empezar justo cuando termina otra. |
| RN03 Disponibilidad | `Sistema.estacionamientos_compatibles` y `Sistema._apto`: solo `liberado`, no bloqueado y sin conflicto. |
| RN04 Consistencia de estados | Las operaciones validan el estado antes de modificar la reserva y registran los cambios relevantes en el historial. |
| RN05 (propia) Reembolso escalonado | `Reserva.reembolso`: 100% si sigue pendiente o con al menos 1 h de aviso, 50% con menos de 1 h de aviso y 0% desde el inicio en reservas asignadas. |
| RN05 (propia) Sobreestadia | `Reserva.recargo`: desde el minuto 6 de atraso, $60 por minuto (`60 × (atraso − 5)`). |
| Duracion y anticipacion | `Sistema.reservar`: 60–120 min; 15 min a 7 dias de anticipacion. Tarifa $30/min. |

## 4. Estructura de datos (SQLite, `estacionamientos.db`)
- `propietarios(id, nombre)`
- `clientes(id, nombre, credito)`
- `estacionamientos(id, propietario_id, tipo [normal|comodin], estado [liberado|bloqueado])`
- `accesos(rol, usuario_id, sal, clave)`: credenciales separadas por rol con hash.
- `bloqueos(id, parking_id, inicio, fin, motivo)`
- `reservas(id, parking_id, cliente_id, inicio, fin, estado, monto)`; estados: `pendiente`, `confirmada`, `en_curso`, `cerrada`, `cancelada`, `reubicada`.
- `historial(id, ts, evento, reserva_id, parking_id, propietario_id, cliente_id, inicio, fin, estado, valor, detalle)`: una fila por cada creacion, asignacion, reasignacion, bloqueo, liberacion, reubicacion, cancelacion, «vuelvo ahora» y cierre. Permite reconstruir estacionamiento, propietario, cliente, fecha, hora de inicio y termino, estado y valor para la Entrega 3.

## 5. Limitaciones conocidas
Sin pagos reales, sin reparto 70/15/15, sin no presentacion a los 20 minutos y sin control de acceso por patente. El nivel «En observacion» del propietario tampoco esta implementado.
