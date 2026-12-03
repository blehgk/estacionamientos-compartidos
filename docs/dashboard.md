# Dashboard operacional y economico (opcion A)

Extension tecnologica de la entrega final. Se abre en la app de Administrador,
pagina **Dashboard** (`/dashboard`), y comparte la misma base SQLite que el resto
del sistema.

## 1. Que resuelve

La administracion necesitaba decidir que plazas ofrecer, en que horario y a que
precio, y hasta ahora solo podia leer tablas de reservas una por una. El dashboard
resume el periodo en cinco indicadores, tres graficos y el reparto de ingresos,
y se recalcula en cada consulta: no hay hojas de calculo ni pasos manuales.

## 2. Los cinco KPI

| KPI | Definicion | Formula | Unidad | Fuente |
|---|---|---|---|---|
| Utilizacion de la capacidad ofrecida | Proporcion de las horas ofrecidas que se vendieron | horas vendidas / horas ofrecidas × 100 | % | `reservas` (inicio, fin), `bloqueos`, `estacionamientos` |
| Ingresos del periodo | Monto bruto cobrado en el periodo | suma de `monto` de reservas no canceladas | CLP | `reservas.monto` |
| Duracion promedio de estadia | Tiempo medio que ocupa un cliente | suma de minutos / reservas cerradas | min | `reservas.inicio`, `reservas.fin` |
| Tasa de cancelacion | Proporcion de solicitudes que se cancelan | canceladas / reservas del periodo × 100 | % | `reservas.estado` |
| Frecuencia de contingencias | Eventos que interrumpen una reserva por cada 100 reservas | (reubicaciones + cancelaciones sin comodin + no presentaciones) / reservas × 100 | por 100 reservas | `historial.evento` |

Denominadores explicitos:

- **Horas ofrecidas** = plazas normales × horas del periodo − horas bloqueadas que
  se cruzan con el periodo. Una plaza retirada no se descuenta porque la tabla de
  plazas guarda solo el estado actual; se informa como limitacion.
- **Reservas del periodo** = reservas cuyo inicio cae dentro del rango elegido.

## 3. Los tres graficos

1. **Ingresos por dia**: barras con el monto cobrado cada dia del periodo.
2. **Reservas por banda horaria**: barras con la cantidad de reservas que comienzan
   en Valle AM, Punta Oficina, Valle PM y Nocturna.
3. **Ocupacion por hora del dia**: linea con el porcentaje de plazas ocupadas en
   cada hora, sobre la capacidad ofrecida.

Cada grafico lleva su tabla de datos en **Ver datos**, para que la informacion no
dependa solo del color o la forma.

## 4. Filtros

- **Desde / Hasta**: rango de fechas del periodo.
- **Datos**: todos, solo reales o solo ficticios (`origen` en `reservas` y `historial`).
- Una fecha invalida cae al rango por defecto sin romper la pagina.

## 5. Historial ficticio

El boton **Generar historial ficticio** (accion `generar_ficticio`) crea entre 1 y
90 dias de operaciones pasadas. Respeta las reglas del sistema: bloques de 30
minutos, duraciones de 60 a 120 minutos, una sola reserva por plaza y franja,
precio por banda, y cierre con salida registrada. La semilla es fija, asi que el
resultado es reproducible.

Todo queda con `origen = 'ficticio'`. El dashboard muestra un aviso visible
("Historial ficticio de demostracion") y el filtro **Datos** permite aislarlo. Las
observaciones originales del caso nunca se mezclan: quedan con `origen = 'real'`.

Con 30 dias se generan 355 reservas y 1.065 eventos de historial, sin
solapamientos (consulta de verificacion: 0 filas).

## 6. Prueba antes / despues

Escenario: 30 dias de historial ficticio, del 2 de noviembre al 2 de diciembre.
Periodo del dashboard: ese mismo rango, filtro **Todos**.

| KPI | Antes | Despues de una reserva de 2 h (21:00 a 23:00, plaza 1) |
|---|---|---|
| Utilizacion | 27,8 % | 27,9 % |
| Ingresos | $663.500 | $665.100 |
| Duracion promedio | 82 min | 82 min |
| Cancelacion | 14,4 % | 14,3 % |
| Contingencias | 0,0 | 0,0 |

La reserva se cobro a $1.600 (cuatro bloques de 30 minutos en banda Nocturna, a
$400). Los ingresos suben exactamente ese monto y la utilizacion sube una decima
porque el denominador son 1.440 horas ofrecidas. La tasa de cancelacion baja
porque agregar una reserva no cancelada cambia el denominador.

Segunda prueba, sobre la contingencia: con una reserva confirmada de dos horas en
la plaza 1, se bloquea esa misma franja desde la app del propietario. El sistema
reubica la reserva al comodin y el KPI pasa de 0,0 a 100,0 (un evento en una
reserva). No se toco ningun archivo ni se recalculo nada a mano: la pagina se
volvio a consultar.

Interpretacion para decidir: la utilizacion de 27,8 % indica que casi tres cuartas
partes de la capacidad ofrecida no se vende, y la hora punta de ocupacion es las
09:00 con 56,5 %. La lectura util es concentrar la oferta y el precio en la banda
Punta Oficina (215 de 305 reservas) antes que abrir plazas en la noche, donde solo
se venden 6.

## 7. Reparto de ingresos

El dashboard cierra con la politica 70/15/15 sobre el monto bruto del periodo:
70 % propietario, 15 % administracion y 15 % plataforma, con el total a la vista.
Es el mismo porcentaje que declara el analisis economico, ahora calculado por el
sistema.

## 8. Limitaciones

- La capacidad ofrecida usa el estado actual de cada plaza, no su historia de
  oferta, porque el esquema guarda un solo estado por plaza.
- El reparto se calcula y se muestra; no genera transferencias ni pagos.
- La frecuencia de contingencias cuenta reubicaciones, cancelaciones sin comodin y
  no presentaciones; una cancelacion voluntaria o un rechazo administrativo no se
  cuentan como contingencia.
