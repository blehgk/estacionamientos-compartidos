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

- **Horas ofrecidas** = suma de las horas de la ventana declarada por cada plaza
  normal (24 h si no declaró horario) en el periodo, menos las horas bloqueadas que
  se cruzan con el periodo. Una plaza retirada no se descuenta porque la tabla de
  plazas guarda solo el estado actual; se informa como limitación.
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
("Historial ficticio de demostración") y el filtro **Datos** permite aislarlo. Las
observaciones originales del caso nunca se mezclan: quedan con `origen = 'real'`.
Las vistas operativas del cliente, del propietario y las tablas de reservas del
administrador filtran `origen = 'real'`; el historial ficticio se consulta solo en
el dashboard, donde se puede separar con el filtro.

Con 30 días se generan 309 reservas y 927 eventos de historial, sin
solapamientos (consulta de verificación: 0 filas). El generador deja al menos
30 minutos entre dos usos de la misma plaza.

## 6. Prueba antes / despues

Escenario: 30 días de historial ficticio, del 7 de noviembre al 7 de diciembre de
2026. Periodo del dashboard: ese mismo rango, filtro **Todos**.

| KPI | Antes | Después de una reserva de 2 h (21:00 a 23:00, plaza 1) |
|---|---|---|
| Utilización | 24,4 % | 24,5 % |
| Ingresos | $576.100 | $577.700 |
| Duración promedio | 82 min | 82 min |
| Cancelación | 14,2 % | 14,2 % |
| Contingencias | 0,0 | 0,0 |

La reserva se cobró a $1.600 (cuatro bloques de 30 minutos en banda Nocturna, a
$400). Los ingresos suben exactamente ese monto y la utilización sube una décima
porque el denominador son 1.488 horas ofrecidas. La tasa de cancelación se
mantiene en 14,2 % al redondear.

Segunda prueba, sobre la contingencia: con una reserva confirmada de dos horas en
la plaza 1, se bloquea esa misma franja desde la app del propietario. El sistema
reubica la reserva al comodín y el KPI deja de ser 0,0: pasa a 0,3 con un evento
en 310 reservas. No se tocó ningún archivo ni se recalculó nada a mano: la página
se volvió a consultar.

Interpretación para decidir: la utilización de 24,4 % indica que casi tres cuartas
partes de la capacidad ofrecida no se vende. La lectura útil es concentrar la
oferta y el precio en la banda Punta Oficina antes que abrir plazas en la noche,
donde la demanda del historial ficticio es menor.

## 7. Reparto de ingresos

El dashboard cierra con la politica 70/15/15 sobre el monto bruto del periodo:
70 % propietario, 15 % administracion y 15 % plataforma, con el total a la vista.
Es el mismo porcentaje que declara el analisis economico, ahora calculado por el
sistema.

## 8. Limitaciones

- La capacidad ofrecida usa el horario declarado y el estado actual de cada
  plaza, no su historia de oferta, porque el esquema guarda un solo estado por
  plaza.
- El reparto se calcula y se muestra; no genera transferencias ni pagos.
- La frecuencia de contingencias cuenta reubicaciones, cancelaciones sin comodin y
  no presentaciones; una cancelacion voluntaria o un rechazo administrativo no se
  cuentan como contingencia.
