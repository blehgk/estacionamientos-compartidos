# Simulación de 50 personas orgánicas

Resultado: **50/50** sin fallas.

| # | Persona | Escenario | Resultado | Detalle |
|---|---|---|---|---|
| 1 | Ana | `alta` | OK | alta/reset correcto: http://127.0.0.1:18003/reservar |
| 2 | Bruno | `alta` | OK | error mostrado: No se pudo: Elige una clave de 4 a 64 caracteres. |
| 3 | Carla | `alta` | OK | alta/reset correcto: http://127.0.0.1:18009/reservar |
| 4 | Diego | `alta` | OK | alta/reset correcto: http://127.0.0.1:18012/solicitar?accion=ok-1-Bfo4vQ26FzcR6UncBb6QffQH |
| 5 | Elena | `reserva` | OK | reserva ok #1, saldo 17300 |
| 6 | Félix | `alta` | OK | alta/reset correcto: http://127.0.0.1:18019/plazas |
| 7 | Gabriela | `alta` | OK | alta/reset correcto: http://127.0.0.1:18021/reservar |
| 8 | Hugo | `alta` | OK | error mostrado: No se pudo: Escribe un correo válido o un teléfono de al menos 6 dígitos. |
| 9 | Inés | `alta` | OK | alta/reset correcto: http://127.0.0.1:18028/plazas |
| 10 | Javier | `alta` | OK | error mostrado: No se pudo: No encontramos una cuenta con ese número. Revisa el ID o solicita una cuenta n |
| 11 | Karen | `reserva` | OK | reserva ok #1, saldo 17300 |
| 12 | Luis | `reserva_invalida` | OK | validación nativa del navegador; no se creó la reserva |
| 13 | Marta | `reserva_invalida` | OK | rechazo: No se pudo: La reserva debe durar entre 1 y 2 horas. |
| 14 | Nico | `reserva_invalida` | OK | rechazo: No se pudo: La reserva debe comenzar y terminar el mismo día. |
| 15 | Olga | `reserva_invalida` | OK | validación nativa del navegador; no se creó la reserva |
| 16 | Pablo | `reserva_invalida` | OK | validación nativa del navegador; no se creó la reserva |
| 17 | Quique | `doble_reserva` | OK |  |
| 18 | Rosa | `reserva` | OK | reserva ok #1, saldo 16400 |
| 19 | Sofía | `cambiar` | OK |  |
| 20 | Tomás | `teclado` | OK |  |
| 21 | Úrsula | `accesibilidad` | OK |  |
| 22 | Valeria | `reserva` | OK | reserva ok #1, saldo 17300 |
| 23 | Willy | `doble` | OK |  |
| 24 | Ximena | `cancelar` | OK | cancelación 100%: saldo 20000 |
| 25 | Yago | `cancelar` | OK | cancelación 50%: saldo 19100 |
| 26 | Zulema | `recarga_y_reserva` | OK |  |
| 27 | Andrés | `reserva_invalida` | OK | rechazo: No se pudo: Saldo insuficiente: la reserva cuesta $3.600 y la garantía $1.800, y tu saldo es $1.300. Pide una  |
| 28 | Beatriz | `no_saldo` | OK |  |
| 29 | Cristóbal | `admin` | OK |  |
| 30 | Daniela | `reserva_invalida` | OK | rechazo: No se pudo: No hay estacionamientos disponibles para ese periodo. |
| 31 | Emilio | `llegada` | OK | llegada ok, saldo 18200 |
| 32 | Fernanda | `tarde` | OK |  |
| 33 | Gustavo | `salida` | OK |  |
| 34 | Hilda | `salida` | OK |  |
| 35 | Ignacio | `owner` | OK |  |
| 36 | Josefa | `owner_block_user` | OK |  |
| 37 | Kevin | `owner` | OK |  |
| 38 | Laura | `owner_schedule_user` | OK |  |
| 39 | Miguel | `owner` | OK |  |
| 40 | Natalia | `owner` | OK |  |
| 41 | Óscar | `owner` | OK |  |
| 42 | Paula | `owner` | OK |  |
| 43 | Quintín | `owner_retira_user` | OK |  |
| 44 | Rocío | `owner` | OK |  |
| 45 | Samuel | `admin` | OK |  |
| 46 | Teresa | `admin` | OK |  |
| 47 | Ulises | `admin` | OK |  |
| 48 | Violeta | `admin` | OK |  |
| 49 | Walter | `admin` | OK |  |
| 50 | Xenia | `admin` | OK |  |
