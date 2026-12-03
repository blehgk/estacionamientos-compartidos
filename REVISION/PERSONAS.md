# 50 personas orgánicas simuladas

| # | Persona | Perfil | Escenario |
|---|---|---|---|
| 1 | Ana | Estudiante de 19 años, solo usa el teléfono y nunca ha reservado un estacionamiento. | `alta` |
| 2 | Bruno | Repartidor apurado; elige una clave demasiado corta. | `alta` |
| 3 | Carla | Oficinista que ya usa apps; quiere crear su cuenta y entrar sola. | `alta` |
| 4 | Diego | Olvidó su clave y no recuerda si su ID es el 3. | `alta` |
| 5 | Elena | Persona mayor que usa el acceso de demostración y acepta los valores por defecto. | `reserva` |
| 6 | Félix | Quiere ofrecer su plaza, pero entra a la app de Propietario sin plaza vinculada. | `alta` |
| 7 | Gabriela | Turista que escribe un nombre con símbolos y usa el teléfono. | `alta` |
| 8 | Hugo | Escribe un contacto que no es correo ni teléfono. | `alta` |
| 9 | Inés | Propietaria que crea su cuenta y espera que Administración le vincule una plaza. | `alta` |
| 10 | Javier | Pide recuperar la clave de un ID que no existe. | `alta` |
| 11 | Karen | Usuaria con saldo que reserva una hora en el horario de oficina. | `reserva` |
| 12 | Luis | Intenta reservar para una hora que ya pasó. | `reserva_invalida` |
| 13 | Marta | Quiere reservar tres horas para una reunión larga. | `reserva_invalida` |
| 14 | Nico | Intenta reservar de noche y terminar al día siguiente. | `reserva_invalida` |
| 15 | Olga | Reserva con solo diez minutos de anticipación. | `reserva_invalida` |
| 16 | Pablo | Quiere reservar con más de una semana de anticipación. | `reserva_invalida` |
| 17 | Quique | Intenta reservar dos veces en la misma franja. | `doble_reserva` |
| 18 | Rosa | Reserva dos horas en la banda de la tarde y quiere ver el precio antes de pagar. | `reserva` |
| 19 | Sofía | Reserva y luego cambia a la plaza de mejor ajuste. | `cambiar` |
| 20 | Tomás | Solo usa el teclado y necesita que el formulario se pueda enviar con Enter. | `teclado` |
| 21 | Úrsula | Usa lector de pantalla; revisa etiquetas, foco y campos ocultos. | `accesibilidad` |
| 22 | Valeria | Reserva desde el teléfono y revisa que no haya scroll horizontal. | `reserva` |
| 23 | Willy | Hace doble clic en el botón de reservar por impaciencia. | `doble` |
| 24 | Ximena | Cancela con más de una hora de anticipación. | `cancelar` |
| 25 | Yago | Cancela treinta minutos antes del inicio. | `cancelar` |
| 26 | Zulema | Cuenta nueva sin saldo; pide recarga y luego reserva. | `recarga_y_reserva` |
| 27 | Andrés | Tiene $1.300 y quiere reservar dos horas; no le alcanza. | `reserva_invalida` |
| 28 | Beatriz | Entra con saldo cero y busca qué hacer para recargar. | `no_saldo` |
| 29 | Cristóbal | Pide a Administración que le cargue saldo a su cuenta. | `admin` |
| 30 | Daniela | Intenta reservar cuando no queda ninguna plaza ofrecida. | `reserva_invalida` |
| 31 | Emilio | Llega diez minutos después del inicio y registra su llegada. | `llegada` |
| 32 | Fernanda | Llega veintiún minutos tarde; el sistema ya no le permite registrar llegada. | `tarde` |
| 33 | Gustavo | Sale diez minutos tarde; corresponde recargo por sobreestadía. | `salida` |
| 34 | Hilda | Sale tres minutos tarde, dentro de la tolerancia. | `salida` |
| 35 | Ignacio | Propietario que recupera su plaza durante una reserva en curso. | `owner` |
| 36 | Josefa | Propietaria que bloquea justo la franja de una reserva confirmada. | `owner_block_user` |
| 37 | Kevin | Propietario con una plaza sin oferta que decide publicarla. | `owner` |
| 38 | Laura | Propietaria que declara horario solo de oficina; un usuario intenta reservar de noche. | `owner_schedule_user` |
| 39 | Miguel | Propietario que bloquea una franja y luego la retira. | `owner` |
| 40 | Natalia | Propietaria que corrige el nombre de su plaza sin cambiar la ubicación. | `owner` |
| 41 | Óscar | Propietario que retira el horario declarado y vuelve a ofrecer 24 horas. | `owner` |
| 42 | Paula | Propietaria que escribe un horario con la hora final antes de la inicial. | `owner` |
| 43 | Quintín | Propietario que retira su plaza; un usuario ya no puede reservar. | `owner_retira_user` |
| 44 | Rocío | Propietaria que pulsa Vuelvo ahora sin una reserva en curso. | `owner` |
| 45 | Samuel | Administrador que crea un cliente y le entrega las credenciales. | `admin` |
| 46 | Teresa | Administradora que carga saldo a un cliente sin saldo. | `admin` |
| 47 | Ulises | Administrador que vincula una plaza a un propietario nuevo. | `admin` |
| 48 | Violeta | Administradora que aprueba una recuperación de clave. | `admin` |
| 49 | Walter | Administrador que rechaza una recuperación de clave. | `admin` |
| 50 | Xenia | Administradora que prepara una demo con historial ficticio de siete días. | `admin` |
