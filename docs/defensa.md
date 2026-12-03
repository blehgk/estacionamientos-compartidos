# Material de defensa: preguntas probables y respuestas cortas

Cada integrante debe poder responder cualquier fila. La columna «quién» indica el
responsable natural, no el único.

## Sobre el negocio y el análisis

| Pregunta | Respuesta corta | Quién |
|---|---|---|
| ¿De dónde sale el 42,47 % de ociosidad? | 7.644,5 estacionamiento-hora desocupadas sobre 18.000 de capacidad: 50 plazas × 20 días hábiles × 18 horas × 2 bloques | 1 |
| ¿Qué es un estacionamiento-hora? | Una plaza disponible durante una hora; es la unidad que permite sumar capacidad y convertirla en dinero | 1 |
| ¿Por qué la ociosidad es una oportunidad y no un problema? | Porque el 90 % de esa capacidad ociosa cae entre 08:30 y 18:00, cuando hay demanda en el entorno | 1 |
| ¿Cómo eligen qué plazas ofrecer? | Perfil histórico por bloque, umbral de 85 % de disponibilidad y dos márgenes de erosión de 1 h; resultan 29 plazas | 1 |
| ¿Por qué validan dejando una semana fuera? | Porque medir el riesgo con las mismas semanas que construyen la política da 0 por construcción | 1 |
| ¿El 60 % de demanda es un dato? | No, es un supuesto: no hay registros de demanda en el conjunto de datos. Se reporta sensibilidad entre 40 % y 80 % | 1 |
| ¿El negocio es rentable con un edificio? | Cubre el costo operacional ($330.427,56) con margen de $70.997,64, pero requiere varias comunidades para ser negocio | 1 |
| ¿Por qué 70/15/15 y no otro reparto? | Porque el propietario debe recibir un monto comparable al arriendo ($72.626 contra $70.000–$78.000) y el 15 % de plataforma cubre su costo | 1 |
| ¿Qué pasa si la demanda es 40 %? | El ingreso cae a $1.784.112 y el margen de la plataforma se vuelve negativo; el equilibrio está cerca del 55 % | 1 |

## Sobre el sistema

| Pregunta | Respuesta corta | Quién |
|---|---|---|
| ¿Cómo garantizan que no haya dos reservas en la misma plaza y franja? | Intervalos semiabiertos con 30 minutos de colchón: `inicio < otro.fin + 30` y `fin + 30 > otro.inicio` | 2 |
| ¿Qué pasa si dos clientes piden la misma franja? | Ambos pueden solicitar; la plaza se asigna al confirmar, y la segunda solicitud queda pendiente o se rechaza | 2 |
| ¿Qué ocurre si el propietario vuelve y no hay comodín? | La reserva se cancela con reembolso total y queda como cancelación por bloqueo, distinta de una voluntaria | 2 |
| ¿El cliente pierde dinero si el propietario vuelve? | No: se reubica o se devuelve el 100 %; además se acredita el tiempo no usado | 2 |
| ¿Por qué la tarifa es por banda y no por plaza? | Porque el valor depende de la hora: la misma plaza vale más a las 10:00 que a las 22:00 | 2 |
| ¿Qué cambió respecto de la entrega anterior en tarifas? | Antes se cobraba $30 por minuto en todo horario, equivalente a la banda punta; ahora hay cuatro bandas en `tarifa.py` | 2 |
| ¿Cómo se calcula el reembolso? | 100 % con al menos 1 h de aviso, 50 % entre esa hora y el inicio, 0 % después; una solicitud pendiente devuelve 0 | 2 |
| ¿Cómo se asigna la plaza sin que intervenga Administración? | Al reservar se calcula el hueco libre de cada plaza dentro de la ventana del propietario y se elige el más pequeño que admite la franja | 2 |
| ¿Por qué la de 6 horas y no la de 8? | Porque la reserva es de 2 horas: gastar la ventana de 8 dejaría sin capacidad una franja larga. La regla es «la plaza chica para la reserva chica» | 2 |
| ¿Por qué 30 minutos entre dos usos? | Para que el atraso de un cliente no golpee al siguiente; sin colchón, cualquier demora se convierte en conflicto | 2 |
| ¿Qué pasa si ninguna plaza cabe? | El sistema mueve una reserva cambiable a otra ventana; si aun así no cabe, la solicitud queda pendiente y decide Administración | 2 |
| ¿Por qué el cambio de plaza se corta a los 10 minutos? | Para que el propietario sepa qué esperar y para que el cambio no se use como cancelación encubierta; después la plaza queda fija | 2 |
| ¿Por qué cobran antes y no al salir? | Porque quien reserva y no aparece deja la plaza ociosa y el propietario pierde la venta; el prepago traslada ese riesgo a quien lo causa | 2 |
| ¿Por qué la garantía es 50 % con mínimo de $500? | 50 % cubre una hora perdida sin duplicar el precio; el mínimo evita que una reserva corta quede sin incentivo. Es parámetro en `tarifa.py` | 2 |
| ¿Qué pasa si el cliente no llega? | Se retiene la garantía y el monto se devuelve como crédito, más una no presentación en el historial; el sistema no se queda con el valor del servicio | 2 |
| ¿Y si llega tarde? | Tiene 20 minutos de tolerancia: dentro de ellos la garantía se devuelve íntegra; después se registra la no presentación | 2 |
| ¿Cómo se evita que el prepago excluya a quien no tiene saldo? | El saldo se carga desde Administrador y la garantía vuelve como crédito; aun así el cliente sin liquidez es una limitación declarada, no resuelta | 2 |
| ¿Y la sobreestadía? | Desde el minuto 6 de atraso, $60 por minuto, con 5 minutos de gracia | 2 |
| ¿Por qué SQLite? | Un archivo, sin servidor, suficiente para un prototipo y transparente para auditar; el repositorio aísla el SQL | 2 |
| ¿Cómo prueban que las reglas se cumplen? | `python verificar_entrega.py` ejecuta las seis funcionalidades y diez reglas sobre una base temporal | 2 |
| ¿El historial permite reconstruir una operación? | Sí: cada evento guarda fecha, hora, reserva, plaza, propietario, cliente, franja, estado y valor | 2 |
| ¿Qué pasa si se cae el proceso? | La base persiste en disco; al reiniciar se recuperan reservas, créditos e historial | 2 |
| ¿Quién crea las cuentas? | El alta es automática: la persona elige su clave y la cuenta queda creada al enviar el formulario; el recibo trae el ID | 2 |
| ¿No es un riesgo que cualquiera cree una cuenta? | La cuenta nace sin plazas: no puede ofrecer una plaza ajena ni reservar por otro. Vincular plazas y restablecer claves siguen en Administración | 2 |
| ¿Y si el propietario tiene el mismo horario toda la semana? | Marca **Todos** o varios días y aplica el tramo una sola vez; si un día cambia, lo reemplaza solo para ese día | 2 |

## Sobre el dashboard

| Pregunta | Respuesta corta | Quién |
|---|---|---|
| ¿Los KPI están escritos a mano? | No: se calculan desde `reservas`, `historial` y `bloqueos` en cada consulta | 3 |
| ¿Cómo demuestran que se actualiza solo? | Se consulta, se realiza una operación válida y se vuelve a consultar: los ingresos suben exactamente el monto | 3 |
| ¿Qué significa la utilización de 24,4 %? | Que de las horas ofrecidas solo se vendió esa fracción; el resto es capacidad ofrecida sin demanda | 3 |
| ¿Por qué el denominador es 1.488 horas? | 2 plazas × 31 días × 24 h; se descuentan los bloqueos y se respeta la ventana declarada por cada propietario | 3 |
| ¿El historial ficticio es inventado? | Sí, y está rotulado: `origen = 'ficticio'`, aviso en pantalla y filtro para separarlo. Respeta las reglas del sistema | 3 |
| ¿Cómo garantizan que el ficticio es coherente? | Duraciones de 60 a 120 min, sin solapamientos, precio por banda, cierre con salida; verificado con consulta de solapamientos en 0 | 3 |
| ¿Por qué tres gráficos y no más? | Porque responden a las tres decisiones: cuándo se vende, a qué hora y a qué banda; más gráficos no agregan decisión | 3 |
| ¿Qué pasa si cambio el filtro a inválido? | Cae al rango por defecto sin romper la página | 3 |
| ¿Qué limitación tiene el denominador de utilización? | Usa el estado actual y el horario vigente de cada plaza, no su historia de oferta, porque el esquema guarda un solo estado por plaza | 3 |
| ¿Qué ve el propietario en su dashboard? | Ingresos y su 70 %, reservas, horas vendidas, uso de su oferta, cancelaciones, próximas reservas y estado de sus plazas, con filtros de periodo y plaza | 3 |
| ¿Y si el propietario se equivoca en el nombre o el horario? | Edita nombre y ubicación en Mis plazas; el horario se define por días o se quita, y cada cambio deja un evento en el historial | 2 |

## Sobre ética, límites y proyección

| Pregunta | Respuesta corta | Quién |
|---|---|---|
| ¿Esto no expulsa el estacionamiento de visitas? | Es un riesgo real; por eso el modelo reserva tres plazas comodín para visitas y reubicaciones | 1 |
| ¿Qué datos personales guardan? | Ninguno sensible: no hay patentes ni direcciones; las claves se guardan con sal y hash scrypt | 1 |
| ¿Qué pasa con quien no puede pagar? | El prepago sube la barrera: se mitiga devolviendo la garantía como crédito y todo el monto en una no presentación, pero el cliente sin liquidez sigue siendo una limitación declarada | 1 |
| ¿Qué falta para producción? | Pasarela de pago real que reemplace la carga manual de saldo, control de acceso por patente, despliegue con HTTPS y un plan de operación | 3 |
| ¿Cómo protegen la accesibilidad? | Enlace de salto, ARIA, foco en el resultado, contraste sobre 5:1 y sin scroll horizontal desde 320 px | 3 |
| ¿Qué harían con más tiempo? | Ampliar el historial para recalibrar el nivel de confianza y automatizar la liquidación mensual | 1 |

## Regla de oro

Si no hay dato: «no lo medimos, lo dejamos como limitación». Nunca improvisar una
cifra. Todas las cifras del informe se reproducen con `analisis/programa/` y
`python verificar_entrega.py`.
