# Guion de la presentación final (20 minutos + preguntas)

Opción A: dashboard operacional y económico. Todos los integrantes participan.

## Antes de empezar (checklist de 5 minutos)

1. Abrir la carpeta del proyecto y ejecutar `python demo.py` (levanta las tres apps).
2. Verificar las tres URL: usuario 8000, propietario 8001, administrador 8002.
3. Credenciales: Administrador ID 1, Propietario ID 2, Usuario ID 3, clave `1234`.
4. En Administrador → **Dashboard**, pulsar **Generar historial ficticio** con 30
   días y dejarlo cargado. Debe verse el aviso de datos ficticios.
5. Dejar tres pestañas abiertas: Usuario, Propietario y Administrador → Dashboard.
6. Tener a mano una copia de `estacionamientos.db` ya generada, por si falla la
   generación en vivo. El plan B es esa copia, no una captura.
7. Cronómetro visible.

## Reparto del tiempo

| Minutos | Bloque | Quién |
|---|---|---|
| 0:00–3:00 | Síntesis del negocio | Integrante 1 |
| 3:00–9:00 | Sistema consolidado: seis funcionalidades y una contingencia | Integrante 2 |
| 9:00–18:00 | Extensión: dashboard en funcionamiento | Integrante 3 |
| 18:00–20:00 | Conclusiones, limitaciones y cierre | Integrante 1 |

## 0:00–3:00 · Síntesis del negocio

Qué decir, en este orden:

1. El problema en una cifra: **42,47 % de ociosidad**, 7.644,5 estacionamiento-hora
   desocupadas de 18.000, y **90 % de esa ociosidad entre 08:30 y 18:00**.
2. La propuesta: intermediar esa capacidad sin quitarle la plaza al propietario. La
   prioridad del propietario no se negocia; es la condición del modelo.
3. La política: 29 plazas habilitadas, 2.501,4 horas ofrecidas al mes, riesgo de
   retorno 11,18 %, absorbido con 3 comodines.
4. El resultado económico: $2.676.168 al mes con demanda de 60 %; 70 % propietario
   ($1.873.317,6), 15 % administración, 15 % plataforma. El propietario mediano
   recibe $72.626, comparable al arriendo del sector ($70.000–$78.000).
5. Cerrar con la pregunta que abre el sistema: «¿cómo se opera esto sin conflictos?».

No mostrar pantallas todavía. Tres minutos son 400 palabras: dos ideas por minuto.

## 3:00–9:00 · Sistema consolidado

Seis funcionalidades, en este orden, con datos de prueba. Antes de cada una, decir
qué se espera que ocurra; después, señalar el historial.

| Paso | App | Acción | Qué se debe ver |
|---|---|---|---|
| 1 | Propietario | **Ofrecer plaza** (plaza 1) | La plaza pasa a liberada |
| 2 | Propietario | **Bloquear por horario** una franja futura | Bloqueo creado; si afecta una reserva, se reubica |
| 3 | Usuario | **Solicitar reserva** de 2 h | Reserva confirmada sola en la plaza de mejor ajuste, con monto por banda |
| 4 | Administrador | Solo si quedó pendiente: **Asignar** a la plaza 1 | Reserva confirmada |
| 5 | Administrador | **Reasignar** a la plaza 2 | Cambio de plaza, mismo monto |
| 6 | Usuario | **Registrar llegada** de la reserva confirmada | Aviso de garantía devuelta como crédito y saldo restituido |
| 7 | Usuario | **Cancelar** desde Mis reservas | Crédito calculado (100 % con más de 1 h de aviso) |

**Asignación automática (integrante 2, 60 segundos).** El propietario 2 declara
**09:00 a 15:00** en la plaza 2 y el propietario 1 declara **08:00 a 16:00** en la
plaza 1 (ambas acciones en *Mis plazas*). El cliente pide 2 h de 10:00 a 12:00: la
reserva se confirma sola en la **plaza 2**, la ventana de 6 h, y la de 8 h queda
libre para una franja larga. Decirlo así: «la plaza chica para la reserva chica».
Luego **Cambiar de plaza** sobre esa reserva: pasa a la plaza 1 sin costo, porque aún
faltan más de 10 minutos. Cerrar con el colchón: pedir 11:00 a 12:00 sobre la misma
plaza y mostrar que el sistema exige 11:30, porque deja **30 minutos entre usos**.

**Prepago y garantía (integrante 2, 60 segundos).** El cliente 3 parte con
$20.000 de saldo visible en la cabecera. Al solicitar una reserva de 2 h el sistema
descuenta el monto más la garantía (50 %, mínimo $500); decirlo en voz alta con las
cifras en pantalla. Luego, **Registrar llegada**: la garantía vuelve íntegra como
crédito y el saldo sube. Cerrar con la regla: «si el cliente no llega, se retiene la
garantía y el monto se devuelve como crédito; el cliente arriesga la garantía, nunca
el valor del servicio que no usó». Si hay tiempo, mostrar **No presentación** desde
Administrador y el movimiento en el historial.

**Contingencia obligatoria (integrante 2, 90 segundos).** Crear una reserva,
asignarla, y desde Propietario pulsar **Vuelvo ahora** o bloquear la franja en
curso. Resultado esperado: la reserva pasa a `reubicada` en el comodín, o se cancela
con reembolso total si no hay comodín. Señalar dos cosas: el cliente no pierde
dinero y el evento queda en el historial con fecha, hora y valor.

Frase de cierre del bloque: «las seis funcionalidades y la contingencia quedan
registradas en el historial, que es la base del dashboard».

## 9:00–18:00 · Extensión en funcionamiento

1. **Mostrar los valores iniciales** del dashboard con el período de 30 días y el
   filtro «Todos». Leer en voz alta tres KPI: utilización, ingresos y duración
   promedio. Abrir «Fórmula y fuente» en una tarjeta para mostrar que el cálculo
   está explícito.
2. **Mostrar los tres gráficos**: ingresos por día, reservas por banda (destacar la
   concentración en Punta Oficina) y ocupación por hora (señalar la hora de mayor
   ocupación).
3. **Cambiar el filtro**: pasar a «Solo reales» y luego a un rango de una semana.
   Los KPI y los gráficos se recalculan sin tocar nada más.
4. **Realizar una operación válida**: desde Administrador, asignar una reserva
   pendiente; o desde Administrador → Dashboard → Herramientas de demostración,
   generar 5 días de historial. Volver al dashboard.
5. **Verificar el cambio esperado**: los ingresos suben exactamente el monto de la
   reserva (ejemplo de la prueba: de $576.100 a $577.700 con una reserva de 2 h
   nocturnas a $1.600) y la utilización se mueve en la dirección esperada.
6. **Contingencia en el dashboard**: bloquear una franja con reserva confirmada y
   volver al dashboard. El KPI de contingencias deja de ser 0,0 y pasa a 0,3 con un
   evento en 310 reservas.
7. **Interpretar**: «la utilización de 24,4 % dice que no falta demanda, falta
   conversión en la punta; por eso la decisión es concentrar oferta entre 08:00 y
   18:00, no abrir más horas de noche».
8. **Declarar el dato ficticio**: el aviso en pantalla y el filtro de origen separan
   la demostración de las observaciones reales. Es deliberado, no un descuido.

El propietario tiene su propio dashboard con la misma lógica: ingresos y su 70 %,
reservas, horas vendidas, uso de la oferta, próximas reservas y sus bloqueos.

Si el público pregunta cómo se que no está «arreglado»: `python verificar_entrega.py`
recalcula los KPI antes y después de una operación real sobre una base temporal.

## 18:00–20:00 · Conclusiones

1. Viabilidad: cubre el costo operacional del operador ($330.427,56) con margen de
   $70.997,64 por edificio, pero requiere varias comunidades para ser negocio.
2. Lo logrado: seis funcionalidades, dieciséis reglas verificadas, asignación
   automática por mejor ajuste con colchón de 30 minutos, prepago con garantía
   devuelta como crédito, historial auditable, tarifa coherente con el análisis y
   dashboard con cinco KPI y tres gráficos.
3. Limitaciones, dichas sin adornos: el pago es simulado (el saldo se carga desde
   Administrador, no hay pasarela), el reparto se calcula pero no se transfiere, sin
   control de acceso por patente, y cuatro semanas de datos.
4. Proyección: pasarela de pago, lectura de patente y recálculo del nivel de
   confianza con más historial. El dashboard ya mide las tres.
5. Cierre: «el sistema no crea estacionamientos: hace visible y vendible el que ya
   existe».

## Plan B por si algo falla

| Falla | Qué hacer |
|---|---|
| No arranca la demo | Ejecutar cada app por separado; los puertos pueden estar ocupados |
| Se perdió la base | Restaurar la copia de `estacionamientos.db` y reiniciar |
| El dashboard aparece vacío | Generar historial ficticio de 30 días y refrescar |
| Falta tiempo | Saltar los pasos 2 y 5 del sistema; mantener el prepago y la contingencia |
| El cliente no tiene saldo | Cargar saldo desde Administrador (acción **Cargar saldo**) o usar el cliente 3, que parte con $20.000 |
| La franja no cae en ninguna ventana | Declarar el horario en *Mis plazas* o elegir una franja dentro de 08:00–16:00; el rechazo es la regla funcionando |
| Las dos plazas estan ocupadas | El sistema rechaza sin cobrar; mostrar el saldo intacto en la cabecera |
| Pregunta sin respuesta | «No lo medimos; lo dejamos como limitación» y seguir |

## Reglas de la puesta en escena

- Una idea por pantalla: no cambiar de app sin decir por qué.
- Narrar el resultado esperado antes de ejecutar; así un error se explica solo.
- No leer el informe en pantalla; el informe se entrega, la demo se muestra.
- Cada integrante nombra lo que hizo, en una frase, al entrar y al salir de su bloque.
