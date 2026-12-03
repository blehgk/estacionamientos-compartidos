# Estacionamientos compartidos en edificios residenciales

**Informe final — Opción A: dashboard operacional y económico**

Universidad San Sebastián

Proyecto de ciclo básico de Ingeniería Civil Informática · HEI ICIF 2026

Integrantes: Mathias Bravo, Franco Maripil, Vicente Maripil, José Palma · Sección: _(completar)_ · Sede: _(completar)_

Fecha: 3 de diciembre de 2026

---

## I. Resumen ejecutivo

El caso observado corresponde a un edificio con cincuenta estacionamientos en el
que los propietarios ocupan su plaza apenas una fracción del día. Entre el 3 y el
28 de agosto de 2026, en horario de lunes a viernes de 06:00 a 23:30 y en bloques
de treinta minutos, se registraron 36.000 bloques de observación, equivalentes a
18.000 horas de capacidad. De ellas, 7.644,5 horas permanecieron desocupadas: una
ociosidad global de 42,47 %. La concentración es aún más relevante que el
promedio, porque el 90,04 % de esa capacidad ociosa ocurre entre las 08:30 y las
18:00, justo cuando la demanda de estacionamiento en el entorno es mayor.

La oportunidad de negocio consiste en intermediar esa capacidad ociosa sin quitarle
al propietario el control de su plaza. El propietario conserva la prioridad
absoluta: puede liberar, bloquear o recuperar su estacionamiento cuando vuelve, y
el sistema reubica a los clientes afectados. El cliente reserva por franjas de una
a dos horas con al menos quince minutos de anticipación. La administración del
edificio asigna, reasigna y resuelve las contingencias.

La política de oferta recomendada habilita los 29 estacionamientos con nivel de
confianza suficiente, lo que permite ofrecer 2.501,4 horas al mes y capturar el
30,90 % de la ociosidad observada. Con una tasa de demanda supuesta de 60 %, el
ingreso esperado asciende a $2.676.168 mensuales, de los cuales $1.873.317,6
corresponden a los propietarios, $401.425,2 a la administración del edificio y
$401.425,2 a la plataforma. El ingreso mediano por propietario activo, $72.626,
resulta comparable al arriendo mensual de referencia del sector, que se sitúa entre
$70.000 y $78.000.

Sobre esa base se construyó un sistema informático en Python con seis
funcionalidades obligatorias, tres funcionalidades propias verificables, reglas de
prioridad, disponibilidad y no superposición, y persistencia en SQLite con
historial completo. La extensión tecnológica elegida es un dashboard operacional y
económico integrado al sistema, con cinco indicadores definidos por fórmula, unidad
y fuente, tres gráficos, filtros por período y origen de los datos, y cálculo
automático en cada consulta. El dashboard se validó con una prueba antes / después
sobre datos ficticios identificados como tales.

El proyecto es viable como piloto de un edificio: cubre los costos operacionales
del operador, entrega a los propietarios un ingreso comparable al arriendo y
mantiene el riesgo de conflicto en 11,18 % de las reservas, absorbido con tres
plazas comodín. Las limitaciones principales son la ausencia de pagos reales, la
ventana de observación de cuatro semanas y la falta de datos de demanda.

## II. Contexto y propuesta de valor

### 2.1 El problema

Un estacionamiento residencial es un activo con dos propiedades incómodas: es
escaso y está subutilizado. Durante la jornada laboral su propietario no lo usa,
pero tampoco puede ofrecerlo con seguridad, porque volver antes de tiempo es una
posibilidad real y no existe un mecanismo que resuelva el conflicto sin afectarlo.
Del lado de la demanda, quien trabaja o visita el sector paga tarifas de recinto
comercial mientras decenas de plazas permanecen vacías en el mismo block.

El análisis cuantitativo confirma la magnitud: en el período observado hubo en
promedio 34,4 estacionamientos libres simultáneamente, con un mínimo de 11. No se
trata de capacidad marginal ni de horas aisladas; es capacidad estructuralmente
ociosa y predecible.

### 2.2 Actores y sus intereses

| Actor | Interés principal | Riesgo que percibe |
|---|---|---|
| Propietario | Rentabilizar una plaza que no usa, sin perderla | Volver y encontrarla ocupada |
| Cliente | Estacionar cerca, a precio razonable y con certeza | Llegar y no tener plaza |
| Administración del edificio | Orden, trazabilidad y reglas claras | Conflictos, reclamos y uso irregular |
| Plataforma | Operar el servicio y cubrir sus costos | Costos operacionales sin retorno |

La lectura de estos intereses define el diseño: cualquier solución que haga dudar
al propietario fracasa, porque la oferta desaparece. Por eso la regla central no es
la disponibilidad sino la prioridad del propietario, y el resto del sistema se
construye alrededor de ella.

### 2.3 Propuesta de valor

Para el propietario, la propuesta es convertir una plaza inactiva en un ingreso
mensual recurrente, con la garantía de recuperarla cuando la necesite y con
visibilidad del reparto. Para el cliente, es acceder a estacionamiento en un
edificio a una tarifa inferior a la de un recinto comercial, con reserva
confirmada. Para la administración, es una operación con reglas explícitas,
historial auditable y un panel para decidir.

La propuesta se sostiene en tres decisiones concretas:

1. **La prioridad del propietario no se negocia.** Si vuelve, el cliente se
   reubica en un comodín o se le devuelve el dinero. Esa garantía es la condición
   de existencia de la oferta.
2. **La oferta se decide con historia, no con intuición.** Cada plaza tiene un
   perfil de disponibilidad por bloque y un nivel de confianza; solo se ofrece lo
   que el patrón observado respalda.
3. **El reparto es transparente.** Setenta por ciento para el propietario, quince
   por ciento para la administración y quince por ciento para la plataforma,
   calculado y visible en el sistema, no en una planilla aparte.

### 2.4 Alcance del prototipo

El sistema implementado es un prototipo funcional local: tres aplicaciones web
(usuario, propietario y administrador) sobre una base SQLite compartida, más una
terminal administrativa. No procesa pagos reales ni controla el acceso físico por
patente; ambas cosas se declaran como limitaciones y como trabajo futuro.

## III. Modelo de negocio

### 3.1 Política de oferta

No todas las plazas se ofrecen siempre. El análisis construye un perfil histórico
por estacionamiento y bloque de treinta minutos, y solo habilita un bloque cuando
la probabilidad observada de que el propietario esté ausente supera el umbral de
85 %. El perfil se estima con tres semanas y se evalúa en la semana excluida
(validación *leave-one-week-out*), para evitar el riesgo artificial de medir el
modelo con los mismos datos que lo construyeron.

La política incorpora dos márgenes de erosión de una hora, uno al inicio y otro al
final de cada bloque ofrecido, que absorben el adelanto o el atraso del propietario.
El resultado son 29 estacionamientos habilitados, 2.501,4 horas ofrecidas al mes y
un nivel de riesgo de 11,18 % de reservas con retorno del propietario. Ese riesgo
se absorbe con tres plazas comodín de visita.

| Parámetro de la política | Valor |
|---|---|
| Estacionamientos habilitados | 29 de 50 |
| Horas ofrecidas por mes | 2.501,4 |
| Ociosidad efectivamente capturada | 30,90 % |
| Riesgo de retorno del propietario | 11,18 % |
| Plazas comodín necesarias | 3 |
| Margen de erosión | 1 h al inicio y 1 h al final |

### 3.2 Tarifas

La tarifa se define por banda horaria y por bloque de treinta minutos, no por
plaza. La estructura sigue el comportamiento de la disponibilidad: cuando la
ociosidad es alta, el precio baja para inducir demanda; cuando es baja, sube.

| Banda | Horario | Precio por bloque | Equivalente por hora | Justificación |
|---|---|---|---|---|
| Valle AM | 06:00–07:59 | $600 | $1.200 | Baja demanda; casi no hay oferta temprana |
| Punta Oficina | 08:00–17:59 | $900 | $1.800 | Concentra la demanda del entorno y la ociosidad útil |
| Valle PM | 18:00–20:59 | $600 | $1.200 | Demanda residual de comercio y servicios |
| Nocturna | 21:00–23:29 | $400 | $800 | Oferta mínima; precio de penetración |

La banda punta se fijó 44 % bajo el promedio de los recintos pagados de Providencia
($3.240 por hora), sin costo de estructura ni personal dedicado. El sistema aplica
esta tabla bloque por bloque, de modo que una reserva que cruza dos bandas cobra
cada tramo a su precio.

### 3.3 Reparto de ingresos

| Beneficiario | Participación | Monto mensual estimado |
|---|---|---|
| Propietarios | 70 % | $1.873.317,6 |
| Administración del edificio | 15 % | $401.425,2 |
| Plataforma / operador | 15 % | $401.425,2 |
| **Total** | **100 %** | **$2.676.168** |

Con un costo operacional estimado de $330.427,56 mensuales, el margen de la
plataforma por edificio alcanza $70.997,64. El modelo no es rentable por un solo
edificio: requiere varias comunidades sobre la misma operación, lo que se declara
como condición de escalamiento.

### 3.4 Roles y permisos

| Rol | Funciones obligatorias | Funciones propias |
|---|---|---|
| Propietario | Liberar y bloquear su plaza | Recuperar la plaza («vuelvo ahora»), retirar la oferta |
| Cliente | Reservar y cancelar | Cancelación con reembolso escalonado |
| Administración | Asignar y reasignar | Registrar la salida y cobrar sobreestadía |

Cada rol tiene su propia aplicación, su propio inicio de sesión y solo ve las
operaciones de su cuenta. La separación no es cosmética: impide que un cliente
asigne plazas o que un propietario lea las reservas de otro. El alta de cuentas es
automática: la persona elige su clave y la cuenta queda creada al enviar el
formulario. La cuenta nace sin plazas; vincular una plaza y restablecer una clave
siguen en Administración.

### 3.5 Reglas de operación

| Regla | Enunciado | Dónde se aplica |
|---|---|---|
| Prioridad del propietario | Al bloquear, las reservas afectadas se reubican en un comodín o se cancelan con reembolso total | Bloqueo y «vuelvo ahora» |
| No superposición | Una plaza no admite dos reservas en la misma franja; los turnos consecutivos sí se permiten | Toda asignación |
| Colchón y cambio | Entre dos usos quedan 30 minutos libres; el cliente cambia de plaza hasta 10 minutos antes | Reserva y cambio |
| Horario del propietario | El propietario declara su ventana por día; fuera de ella la plaza no se ofrece ni se asigna | Oferta y asignación |
| Mejor ajuste | La reserva va a la plaza cuya ventana libre es la más corta que aún la admite | Asignación automática |
| Disponibilidad | Solo se reserva una plaza ofrecida, liberada y sin bloqueo en la franja | Reserva y asignación |
| Consistencia de estados | Una reserva no se asigna ni se cierra dos veces; cada transición deja registro | Todas las operaciones |
| Reembolso escalonado | 100 % hasta una hora antes, 50 % desde ahí hasta el inicio, 0 % después | Cancelación |
| Sobreestadía | Desde el minuto 6 de atraso se cobran $60 por minuto | Cierre de la reserva |
| Duración y anticipación | Entre 60 y 120 minutos, desde 15 minutos y hasta 7 días antes | Reserva |
| Tarifa por banda | Cada bloque de 30 minutos se cobra según la banda en que comienza | Reserva y reembolso |
| Prepago | Sin saldo suficiente no se reserva; al solicitar se descuentan monto y garantía | Reserva |
| Garantía | 50 % del monto, mínimo $500; vuelve como crédito con la llegada a tiempo | Reserva, llegada y no presentación |
| No presentación | Pasados 20 minutos sin llegada, se retiene la garantía y el monto queda como crédito | Administración |

### 3.6 Contingencias

El sistema reconoce cuatro contingencias y las resuelve sin intervención manual:

1. **El propietario vuelve antes.** Se bloquea la franja desde ese instante hasta
   el fin de la reserva, el cliente se reubica en un comodín libre y, si no hay,
   se cancela con reembolso total. El crédito se acredita en la cuenta del cliente.
2. **No hay comodín disponible.** La reserva se cancela con devolución del 100 % y
   queda registrada como cancelación por bloqueo, distinta de una cancelación
   voluntaria.
3. **Sobreestadía.** Al registrar la salida después del término, el sistema cobra
   el recargo por minuto con cinco minutos de gracia.
4. **Reserva vencida sin asignar.** La asignación y la reasignación rechazan
   reservas cuyo término ya pasó; la administración debe rechazarlas, no moverlas.
5. **El cliente no se presenta.** Pasados veinte minutos desde el inicio, sin
   llegada registrada, la administración cierra la reserva como no presentación: la
   garantía se retiene y el monto de la reserva queda como crédito a favor del
   cliente. La plaza queda libre para el resto de la franja.

### 3.7 Flujo de una reserva

El recorrido completo tiene siete pasos y cada uno deja registro:

1. El propietario ofrece su plaza y declara su horario disponible por día; la
   oferta es un estado explícito, distinto de estar simplemente libre.
2. El cliente envía una franja: el sistema consulta, asigna la plaza de mejor
   ajuste y **descuenta monto y garantía** en el mismo paso; si no hay ventana,
   rechaza sin cobrar.
3. La administración solo interviene en las pendientes: asigna, o reacomoda una
   reserva cambiable para liberar la ventana que falta.
4. Si el propietario vuelve antes, el sistema bloquea la franja, reubica al cliente
   en un comodín o cancela con reembolso, y acredita el tiempo no usado.
5. Si la administración necesita mover la reserva, la reasigna a otra plaza con las
   mismas validaciones.
6. Al terminar, se registra la salida; si hubo atraso, se cobra la sobreestadía.
7. Todo queda en el historial con fecha, hora, plaza, cliente, propietario y valor.

Ese orden importa: primero se cobra y se verifica que exista una ventana declarada;
después se asigna. La asignación automática no elimina la validación del
propietario: la aplica antes, cuando el propietario declara su horario.

### 3.8 Prepago, garantía y no presentación

El riesgo que más daña al modelo no es la falta de demanda: es la plaza que se
reserva y nadie usa. Mientras el cliente no llega, la plaza no se puede vender a
otro, el propietario pierde la renta de esa franja y la administración gasta tiempo
en resolverlo. La respuesta del sistema es económica, no solo técnica: **se paga
antes** y se retiene una garantía.

**Cómo funciona.** El cliente mantiene un saldo a favor. Al solicitar una reserva,
el sistema descuenta el monto y una garantía equivalente al 50 % del monto, con un
mínimo de $500; si el saldo no alcanza para ambos, la solicitud se rechaza con el
detalle de lo que falta. Cuando el cliente registra su llegada dentro de los veinte
minutos siguientes al inicio, o antes del inicio, la garantía vuelve a su saldo como
crédito y el monto queda como pago del uso. Si no se presenta, la garantía se
retiene y el monto se devuelve como crédito: pierde la garantía, no el valor de la
reserva.

**Por qué así.** Tres decisiones sostienen el diseño. La primera es que la garantía
sea la mitad del monto: suficiente para desincentivar el abandono, sin duplicar el
precio de una reserva correcta. La segunda es que se devuelva como crédito y no como
dinero: el cliente la recupera íntegra y el saldo queda dentro del sistema para la
próxima vez. La tercera es que la no presentación devuelva el monto: quien tuvo un
imprevisto no pierde el valor del servicio, solo la garantía que cubrió el riesgo.

**Efectos sobre el negocio.** El operador no persigue pagos: el dinero entra antes
del uso. El propietario no depende de la buena voluntad del cliente para cobrar una
franja perdida. Y el cliente que se comporta bien nunca paga la garantía, porque la
recupera completa. En una reserva de dos horas en banda punta, con monto de $3.600,
la garantía es $1.800; en la misma duración nocturna, con monto de $1.600, es $800.

**Límites.** La recarga la registra la administración porque no hay pasarela de pago
conectada, y la no presentación la marca la administración en lugar de un proceso
automático. Ambas cosas son integrables sin cambiar las reglas: el movimiento de
saldo ya existe y el evento queda en el historial.

### 3.9 Asignación automática, mejor ajuste y colchón de 30 minutos

Cada plaza declara su ventana por día (por ejemplo, lunes 08:00–16:00); fuera de
ella no se ofrece. Sobre la ventana el sistema mide el **hueco**: minutos libres
continuos alrededor de la franja pedida, descontando reservas y bloqueos y ampliando
cada reserva 30 minutos por lado.

Se elige el **hueco más pequeño que todavía admite la reserva**: una reserva de 2
horas va a la ventana de 6 y no a la de 8, que queda libre para una franja larga. El
**colchón de 30 minutos** absorbe un atraso: dos reservas pegadas (10:00–11:00 y
11:00–12:00) no caben en la misma plaza; la segunda debe empezar a las 11:30. Si
ninguna plaza admite la franja, el sistema **reacomoda** una reserva cambiable (a más
de 10 minutos de su inicio) en otra ventana y libera la plaza; queda el evento
`reacomodada`. Si aun así no cabe, rechaza sin cobrar. El cliente puede **cambiar de
plaza** hasta 10 minutos antes, sin costo.

## IV. Análisis matemático y económico

### 4.1 Datos y unidades

El conjunto de datos original contiene 50 estacionamientos observados durante 20
días hábiles, en bloques de treinta minutos entre 06:00 y 23:30. Cada celda indica
si la plaza estaba disponible (1) u ocupada (0). La unidad de trabajo es el
**estacionamiento-hora**: un estacionamiento disponible durante una hora. Esta
unidad es la que permite sumar capacidad, comparar períodos y convertir
disponibilidad en dinero.

| Magnitud | Valor | Unidad |
|---|---|---|
| Estacionamientos observados | 50 | plazas |
| Días hábiles observados | 20 | días |
| Bloques por día | 36 | bloques de 30 min |
| Bloques observados | 36.000 | celdas |
| Capacidad total | 18.000 | estacionamiento-hora |
| Capacidad ociosa | 7.644,5 | estacionamiento-hora |
| Ociosidad global | 42,47 | % |

### 4.2 Función de disponibilidad

La disponibilidad se estima empíricamente por bloque, sin imponer una forma
paramétrica. Para cada bloque $t$ se calcula la proporción de plazas disponibles
sobre el total de observaciones:

**D(t) = (1 / (50 × 20)) · Σ(i = 1…50) Σ(d = 1…20) x(i, d, t)**

donde x(i, d, t) vale 1 si el estacionamiento $i$ está disponible el día $d$ en el
bloque $t$. La curva resultante tiene 36 puntos y un máximo de 0,824 a las 15:30;
el mínimo es 0 a las 06:00.

Se optó por una estimación empírica y no por un ajuste paramétrico porque la
rúbrica admite flexibilidad en el ajuste autodidacta y exige rigor en pendientes,
áreas y unidades. Con 20 observaciones por celda, un ajuste suave aportaría
estética pero no información: la curva ya es estable y monótona en sus tramos
principales.

### 4.3 Pendientes

Las pendientes se leen como diferencias discretas entre bloques consecutivos:
ΔD / Δt con Δt = 0,5 h. Los tres tramos relevantes:

| Tramo | Variación por bloque | Equivalente por hora | Lectura |
|---|---|---|---|
| 07:30 → 08:00 | +0,217 | +0,434 | Entrada de la jornada laboral: la plaza empieza a liberarse |
| 08:00 → 08:30 | +0,170 | +0,340 | Consolidación de la punta de oferta |
| 18:00 → 18:30 | −0,187 | −0,374 | Retorno masivo de propietarios: la oferta se cierra |

La pendiente negativa de las 18:00 es la más importante para el negocio: marca el
momento en que la plaza deja de ser ofrecible, y por eso la banda Punta Oficina
termina a las 17:59. La pendiente positiva de las 07:30 a 08:00 indica que ofrecer
antes de las 08:00 tiene poco sentido, porque la disponibilidad todavía es baja.

### 4.4 Área y capacidad

El área bajo la curva de disponibilidad, integrada en bloques de media hora,
equivale a la capacidad ociosa total:

**A = Σ(t = 1…36) D(t) · 50 · 20 · 0,5 h = 7.644,5 estacionamiento-hora**

Ese valor representa el 42,47 % de las 18.000 estacionamiento-hora de capacidad. La
distinción entre las cuatro capacidades evita el error más común de este tipo de
análisis, que es tratar la capacidad instalada como ingreso:

| Concepto | Valor | Unidad |
|---|---|---|
| Capacidad disponible | 18.000 | estacionamiento-hora observadas |
| Capacidad ofrecible | 2.501,4 | estacionamiento-hora por mes (política) |
| Capacidad utilizada | 60 % de la ofrecible | supuesto de demanda |
| Ingreso esperado | $2.676.168 | CLP por mes |

### 4.5 Estimación económica y cota superior

La cota superior aritmética supone que toda la disponibilidad se ofrece y que toda
hora ofrecida se vende. No es una proyección; es un techo:

**I máx = Σ(t) D(t) · 50 · p(t)**

| Período | Cota superior |
|---|---|
| Día hábil promedio | $662.740 |
| Semana | $3.313.700 |
| Cuatro semanas observadas | $13.254.800 |
| Mes típico (22 días hábiles) | $14.580.280 |
| Año (12 meses típicos) | $174.963.360 |

La cascada desde la cota hasta el ingreso real explica cada caída:

| Etapa | Ingreso mensual | Por qué cae |
|---|---|---|
| Cota teórica | $14.580.280 | Supone vender toda la capacidad |
| Ofrecido por la política | $4.460.280 | Solo se ofrece lo que el patrón respalda |
| Vendido con demanda 60 % | $2.676.168 | No toda hora ofrecida encuentra cliente |
| Propietarios (70 %) | $1.873.317,6 | Después del reparto |

### 4.6 Frontera ingreso–riesgo

La política no es única: se evaluaron 48 configuraciones combinando márgenes de
erosión de 0 a 1,5 horas y duraciones máximas de 1 a 4 horas. Cada configuración se
evaluó fuera de muestra. Un ejemplo del intercambio: la configuración más
conservadora (margen de 1,5 h al inicio y al final, duración máxima 1 h) ofrece
2.776,4 horas al mes, genera $2.968.416 y presenta un riesgo de 12,68 %. Relajar los
márgenes aumenta el ingreso y también el conflicto.

La frontera permite decidir con un criterio explícito: si la administración prioriza
la tranquilidad del propietario, elige el extremo conservador; si prioriza el
ingreso, acepta más reubicaciones. El sistema soporta ambas porque el comodín y la
reubicación son parte del flujo, no un parche.

### 4.7 Sensibilidad y supuestos

| Supuesto | Valor | Origen |
|---|---|---|
| Tasa de demanda | 60 % de las horas ofrecidas | Supuesto; no hay datos de demanda en el dataset |
| Reparto | 70 / 15 / 15 | Definido por el equipo |
| Costo de pasarela de pago | 2,5 % del monto bruto | Rango habitual de Transbank/Webpay |
| Inversión de desarrollo | $6.000.000 a $9.000.000 | Estimación de MVP, no proviene del dataset |
| Costo operacional de la plataforma | $330.427,56 al mes | Estimado sobre la operación del edificio |

La sensibilidad de la demanda se reporta entre 40 % y 80 %. Con 40 %, el ingreso
esperado cae a $1.784.112 y el margen de la plataforma se vuelve negativo; con 80 %,
sube a $3.568.224 y el margen se duplica. El punto de equilibrio operacional se
alcanza cerca del 55 % de demanda.

### 4.8 Limitaciones del análisis

- **Solo cuatro semanas de datos.** Cada celda tiene cuatro observaciones, de modo
  que la probabilidad histórica solo puede tomar valores 0; 0,25; 0,5; 0,75 o 1. El
  umbral de 85 % equivale en la práctica a exigir disponibilidad en las cuatro
  semanas.
- **Riesgo medido fuera de muestra.** Calcular el riesgo con las mismas semanas que
  construyen la política da 0 por construcción; por eso todas las cifras de riesgo
  usan validación dejando una semana fuera.
- **Sin datos de demanda.** La demanda se infiere del precio de mercado y del
  entorno; no hay registros de solicitudes ni de ocupación de recintos vecinos.
- **Scoring con poco historial.** El nivel de confianza se calibra con una o dos
  semanas; con más historial debería mejorar, pero no puede demostrarse con este
  conjunto.
### 4.9 Reproducibilidad

Las cifras de esta sección se obtienen de los scripts incluidos en el repositorio,
en este orden: `analisis.py` carga el conjunto de datos y verifica la consistencia,
`modelo.py` construye la política con validación dejando una semana fuera,
`final.py` produce las cifras definitivas y `excel.py` genera el libro
`Analisis_Estacionamientos.xlsx`. Los gráficos se generan con `graficos.py` y
`diagrama.py`. El detalle está en `analisis/programa/README.md`.

Las cifras del sistema, en cambio, se obtienen ejecutando el propio sistema:
`python verificar_entrega.py` levanta una base temporal, ejecuta las seis
funcionalidades, comprueba las diez reglas y estima el avance contra la rúbrica. No
hay valores escritos a mano en el dashboard: todos se calculan desde la base.

## V. Sistema implementado

### 5.1 Arquitectura

El sistema se organiza en capas con una dependencia en un solo sentido: las
interfaces conocen los servicios, los servicios conocen el dominio y el
repositorio, y el repositorio es el único que conoce SQL. Esta separación permitió
que la terminal administrativa y las tres aplicaciones web compartieran exactamente
las mismas reglas, y que las pruebas se ejecutaran sin levantar ninguna interfaz.

| Módulo | Responsabilidad |
|---|---|
| `modelos.py` | Entidades del dominio: `Periodo`, `Estacionamiento`, `Reserva`, y sus reglas de superposición, reembolso y recargo |
| `repositorio.py` | Traducción entre filas SQLite y entidades; único módulo con SQL de escritura |
| `servicios.py` | Clase `Sistema`: las seis funcionalidades y las reglas que coordinan varias entidades |
| `tarifa.py` | Bandas horarias, precio por bloque de 30 minutos y reparto 70/15/15 |
| `dashboard.py` | Cinco KPI, tres gráficos y reparto, calculados en cada consulta |
| `ficticio.py` | Generación del historial ficticio, marcado con origen propio |
| `paneles.py` | Autorización por rol y cuenta, y composición de cada panel |
| `web.py` | Tres aplicaciones locales con sesiones separadas y páginas por tarea |
| `consola.py` | Terminal administrativa equivalente a la app de Administración |
| `db.py` | Esquema, migraciones, datos de prueba y registro del historial |

Una decisión de diseño explica casi todo lo demás: **cada operación de `Sistema`
recibe la hora como argumento**. No hay llamadas a `datetime.now()` dentro de las
reglas. Eso permite probar una cancelación con una hora antes del inicio, una
sobreestadía de diez minutos o un bloqueo del propietario sin esperar a que ocurra,
y es lo que hace posible la demostración con reloj simulado.

### 5.2 Las seis funcionalidades

| # | Rol | Funcionalidad | Qué valida |
|---|---|---|---|
| 1 | Propietario | Liberar la plaza | Que la plaza sea suya y no sea un comodín |
| 2 | Propietario | Bloquear una franja | Propiedad, orden de fechas y reservas afectadas |
| 3 | Cliente | Reservar | Duración, anticipación, conflicto del cliente, horario del propietario y hueco disponible |
| 4 | Cliente | Cancelar | Estado de la reserva y política de reembolso |
| 5 | Administrador | Asignar | Estado pendiente, plaza liberada, sin conflicto y reserva no vencida |
| 6 | Administrador | Reasignar | Estado confirmado o reubicado, plaza distinta y sin conflicto |

Las seis operaciones se ejecutaron sobre una base temporal en la verificación
automática: las seis responden y las seis rechazan la operación inválida
correspondiente. La asignación doble devuelve «Solo se asignan reservas pendientes
(esta esta confirmada)»; una plaza retirada no aparece en las compatibles.

### 5.3 Funcionalidades propias

No son consultas: cambian estado y tienen reglas propias.

1. **Vuelvo ahora.** El propietario recupera su plaza durante una reserva en curso.
   El sistema bloquea desde ese instante hasta el fin de la reserva, reubica al
   cliente en un comodín o cancela con reembolso total, y acredita el tiempo no
   utilizado en la cuenta del cliente. Descuenta el crédito ya abonado para no
   pagar dos veces el mismo tramo.
2. **Retirar la oferta.** El propietario deja de aceptar reservas nuevas sin
   cancelar las ya confirmadas: protege al cliente que ya reservó y le da al
   propietario una salida distinta de bloquear.
3. **Reembolso escalonado.** 100 % hasta una hora antes, 50 % desde ahí hasta el
   inicio y 0 % después. Una solicitud pendiente devuelve 0 porque no tiene cobro.
4. **Sobreestadía.** Desde el minuto 6 de atraso se cobran $60 por minuto, con cinco
   minutos de gracia, descontados del saldo. Protege al propietario siguiente y
   desincentiva el atraso.
5. **Prepago con garantía.** El cliente paga la reserva y una garantía antes de usar
   la plaza; la garantía se devuelve con la llegada a tiempo y se retiene si no se
   presenta. Es la funcionalidad que convierte el riesgo de abandono en una regla
   económica.
6. **Asignación automática con mejor ajuste y reacomodo.** Elige por hueco mínimo
   dentro del horario declarado, aplica el colchón y, si no cabe, mueve una reserva
   cambiable para abrir la ventana.

### 5.4 Persistencia e historial

La base es un único archivo SQLite con ocho tablas. El historial registra una fila
por cada evento relevante, con marca de tiempo, identificadores, franja, estado,
valor y origen.

| Tabla | Contenido |
|---|---|
| `propietarios`, `clientes` | Titulares de plazas y clientes, con su crédito |
| `estacionamientos` | Plazas normales y comodines, con estado de oferta |
| `bloqueos` | Franjas bloqueadas por el propietario, con motivo |
| `horarios` | Ventana disponible por plaza y día de la semana, declarada por el propietario |
| `reservas` | Franja, estado, monto, garantía, llegada y origen (`real` o `ficticio`) |
| `historial` | Evento, fecha y hora, reserva, plaza, propietario, cliente, franja, estado, valor y origen |
| `accesos` | Credenciales por rol con sal y hash scrypt |
| `solicitudes_acceso` | Altas y recuperaciones de clave, con token y estado |

Los estados de una reserva son `pendiente`, `confirmada`, `en_curso`, `reubicada`,
`cerrada` y `cancelada`. Cada transición deja un evento en el historial, de modo que
la secuencia completa de creación, asignación, reubicación, cancelación y cierre es
reconstruible con fechas, horas e identificadores.

### 5.5 Pruebas ejecutadas

| Prueba | Resultado |
|---|---|
| Seis funcionalidades sobre base temporal | 6 de 6 responden |
| Dieciséis reglas y contingencias | 16 de 16 verificadas |
| Persistencia tras cerrar y reabrir la base | Reservas e historial recuperados |
| Actualización automática de KPI tras una operación | Ingresos cambian de $0 a $1.800 sin recalcular |
| Once páginas de las tres aplicaciones | 11 de 11 responden 200 |
| Aislamiento del dashboard | 404 en Usuario; el propietario ve solo el suyo |
| Acción de generación desde la consola | 58 reservas en 5 días, con aviso de éxito |
| Prepago, garantía y no presentación | Saldo 20.000 → 14.600 al reservar; +1.800 con la llegada; garantía retenida y monto devuelto sin llegada |
| Cuadre del saldo con los movimientos | Suma de movimientos igual a `clientes.credito` |
| Mejor ajuste 8 h contra 6 h | Una reserva de 2 h va a la ventana de 6 h; la de 8 h conserva 480 min de hueco |
| Colchón y reacomodo | 11:00 pegado se rechaza y 11:30 se acepta; la reserva corta se mueve y la nueva entra |
| Cambio de plaza y horario | Se permite a 30 minutos y se rechaza a 8; fuera de la ventana no se reserva |

Estas pruebas se ejecutan con `python verificar_entrega.py`, que además estima el
avance contra la rúbrica y ejecuta el sistema de verdad en lugar de revisar el
código por palabras clave.

La revisión de experiencia de uso se documenta en `REVISION/INFORME_REVISION.md`:
50 de 50 personas simuladas sin fallas, 4 de 4 pruebas de regresión y 28 capturas
de escritorio y móvil sin desbordes.

### 5.6 Interfaces

Son tres aplicaciones web locales, cada una con su sesión y sus páginas: Usuario
(`/reservar`, `/reservas`, `/actividad`), Propietario (`/plazas`, `/bloqueos`,
`/actividad`, `/dashboard`) y Administrador (`/reservas`, `/plazas`, `/cuentas`,
`/dashboard`).
Una cuenta de Usuario solo ve sus reservas; una de Propietario, solo sus plazas. La
terminal administrativa ofrece las mismas operaciones y se usa para el volcado SQL
de la base.

### 5.7 Decisiones de diseño y su justificación

**Lógica separada de la interfaz.** La clase `Sistema` no imprime ni lee datos:
recibe la hora y devuelve resultados o lanza `ReglaError`. Gracias a eso, la web, la
terminal y la verificación automática comparten las mismas reglas sin duplicarlas.

**Una tarea por página.** Cada aplicación divide sus acciones y tablas por tarea, de
modo que cancelar una reserva está en «Mis reservas» y no junto a la solicitud. La
decisión reduce el error de operación en la demo y en el uso real.

**Credenciales visibles una sola vez.** El identificador y la clave se muestran
juntos, con botón de copia y advertencia de que la clave no se vuelve a mostrar. La
clave anterior y sus sesiones quedan invalidadas al restablecer.

**Comodín en lugar de reembolso cuando se puede.** Reubicar al cliente en una plaza
de visita preserva la reserva y el ingreso; cancelar con reembolso total es el
último recurso, cuando no hay comodín libre. El sistema intenta primero lo que
mantiene el servicio.

**El precio se define por banda, no por plaza.** Una plaza no tiene precio propio
porque su valor depende de la hora: la misma plaza vale más a las 10:00 que a las
22:00. Fijarle un precio único desperdiciaría esa información.

## VI. Extensión tecnológica: dashboard operacional y económico

### 6.1 Necesidad y alcance

La administración necesitaba decidir qué plazas ofrecer, en qué horario y a qué
precio, y hasta la entrega anterior solo podía leer tablas de reservas una por una.
El dashboard resume el período en cinco indicadores, tres gráficos y el reparto de
ingresos, dentro de la misma aplicación y la misma base de datos. No es un archivo
aparte ni una planilla: es una página del sistema.

### 6.2 Los cinco indicadores

| Indicador | Definición | Fórmula | Unidad | Fuente |
|---|---|---|---|---|
| Utilización de la capacidad ofrecida | Proporción de horas ofrecidas que se vendieron | horas vendidas / horas de la ventana declarada menos bloqueos × 100 | % | `reservas`, `horarios`, `bloqueos`, `estacionamientos` |
| Ingresos del período | Monto bruto cobrado | suma de `monto` no cancelado | CLP | `reservas.monto` |
| Duración promedio de estadía | Tiempo medio de ocupación | minutos / reservas cerradas | min | `reservas.inicio`, `reservas.fin` |
| Tasa de cancelación | Proporción de solicitudes canceladas | canceladas / reservas × 100 | % | `reservas.estado` |
| Frecuencia de contingencias | Eventos de prioridad del propietario por cada 100 reservas | (reubicaciones + cancelaciones sin comodín + no presentaciones) / reservas × 100 | por 100 reservas | `historial.evento` |

Cada denominador está explícito en la pantalla: horas ofrecidas es la suma de la
ventana declarada por cada plaza normal (24 h si no declaró horario), menos las
horas bloqueadas que se cruzan con el período; reservas del período son las que
comienzan dentro del rango elegido.

### 6.3 Los tres gráficos y los filtros

1. **Ingresos por día**, en barras, con el monto cobrado cada día del período.
2. **Reservas por banda horaria**, en barras, para las cuatro bandas de la política.
3. **Ocupación por hora del día**, en línea, sobre la capacidad ofrecida.

Cada gráfico incluye su tabla de datos en «Ver datos», para que la información no
dependa del color ni de la forma. Los filtros son **Desde**, **Hasta** y **Datos**
(todos, solo reales, solo ficticios); una fecha inválida cae al rango por defecto
sin romper la página.

### 6.4 Historial ficticio

El botón «Generar historial ficticio» está al final del dashboard, dentro de
**Herramientas de demostración**, y crea entre 1 y 90 días de operaciones pasadas
respetando las reglas del sistema: bloques de 30 minutos, duraciones de 60 a 120
minutos, una reserva por plaza y franja, 30 minutos de separación entre usos,
precio por banda y cierre con salida registrada. La semilla es fija, de modo que el
resultado es reproducible, y pide confirmación antes de reemplazar el historial
anterior.

Con 30 días se generan 309 reservas y 927 eventos de historial, con cero
solapamientos. Todo queda con `origen = 'ficticio'`; la pantalla lo advierte con un
aviso visible y el filtro permite aislarlo. Las observaciones originales del caso
nunca se mezclan: quedan con `origen = 'real'`. Las vistas operativas del cliente,
del propietario y las tablas de reservas del administrador filtran `origen = 'real'`;
el historial ficticio se consulta solo en el dashboard, donde se puede separar.

### 6.5 Prueba antes / después

Escenario: 30 días de historial ficticio, del 7 de noviembre al 7 de diciembre de
2026, período del dashboard igual a ese rango y filtro «Todos». Luego se realiza una
reserva válida de dos horas, de 21:00 a 23:00, en la plaza 1, y se vuelve a
consultar la página.

| Indicador | Antes | Después |
|---|---|---|
| Utilización | 24,4 % | 24,5 % |
| Ingresos | $576.100 | $577.700 |
| Duración promedio | 82 min | 82 min |
| Cancelación | 14,2 % | 14,2 % |
| Contingencias | 0,0 | 0,0 |

La reserva se cobró a $1.600, cuatro bloques de treinta minutos en banda Nocturna a
$400 cada uno. Los ingresos suben exactamente ese monto y la utilización sube una
décima porque el denominador son 1.488 horas ofrecidas. La tasa de cancelación se
mantiene en 14,2 % al redondear.

Una segunda prueba aísla la contingencia: con una reserva confirmada de dos horas en
la plaza 1, se bloquea esa misma franja desde la app del propietario. El sistema
reubica la reserva en el comodín y el indicador deja de ser 0,0: pasa a 0,3 con un
evento en 310 reservas. No se modificó ningún archivo ni se recalculó nada a mano:
se volvió a consultar la página.

### 6.6 Interpretación para decidir

La utilización de 24,4 % indica que casi tres cuartas partes de la capacidad
ofrecida no se vende. La lectura útil es concentrar la oferta y el esfuerzo
comercial en la banda Punta Oficina, que es la de mayor demanda en el historial,
antes que abrir plazas en la noche, donde la demanda es menor. Si la administración
quisiera subir el ingreso sin ampliar la oferta, el dashboard muestra dónde está el
margen: no en vender más horas nocturnas, sino en mejorar la conversión de la punta
y ajustar la ventana declarada por cada propietario.

### 6.7 Limitaciones de la extensión

- La capacidad ofrecida usa el estado y el horario actuales de cada plaza, no su
  historia de oferta, porque el esquema guarda un solo estado por plaza.
- El reparto se calcula y se muestra; no genera transferencias ni pagos.
- La frecuencia de contingencias cuenta eventos de prioridad del propietario; un
  rechazo administrativo no se cuenta como contingencia.

## VII. Dimensión humana, ética y sustentable

### 7.1 Impactos identificados

El proyecto automatiza el uso de un bien privado en un espacio compartido, y eso
tiene tres efectos que no son técnicos. Primero, mejora el ingreso de quien ya tiene
una plaza, pero no crea plazas nuevas: no resuelve la falta de estacionamiento, solo
distribuye mejor la existente. Segundo, expone información de terceros: quién tiene
una plaza, cuándo la libera y quién la ocupa. Tercero, puede expulsar usos
informales previos, como el estacionamiento de visitas o de trabajadores del
edificio.

### 7.2 Cuatro decisiones concretas

1. **Accesibilidad como requisito, no como extra.** Las tres aplicaciones incluyen
enlace para saltar al contenido, navegación con nombre, formularios etiquetados,
foco automático en el resultado de cada operación, contraste mayor a 5:1, objetivos
táctiles de 44 píxeles y ausencia de desplazamiento horizontal desde 320 píxeles de
ancho. Se probó con lector de pantalla y con teclado. La decisión importa porque
parte de los clientes potenciales son personas mayores o con discapacidad visual, y
porque un formulario inaccesible excluye sin necesidad.

2. **Minimización y resguardo de datos.** El sistema no guarda patentes, no almacena
direcciones ni teléfonos de clientes y no expone la clave después de emitirla. Las
credenciales se guardan con sal y hash scrypt; el recibo de una solicitud usa un
token no adivinable, de modo que sin ese enlace no se muestra nombre ni contacto.
La decisión reduce el daño de una filtración y evita que el conserje opere con datos
sensibles a la vista.

3. **Reparto visible y reglas que no castigan al cliente por la conducta del
propietario.** El reparto 70/15/15 se calcula y se muestra en el dashboard, y el
reembolso por retorno del propietario es total o proporcional al tiempo no usado,
nunca cero. Si el cliente reservó bien, no puede perder por un cambio de planes
ajeno. La decisión protege la confianza, que es el activo escaso del modelo.

4. **El prepago se comporta como depósito, no como cobro.** Exigir pago anticipado
y garantía puede excluir a quien no tiene liquidez inmediata, sobre todo al cliente
ocasional. Por eso la garantía se devuelve íntegra como crédito con la llegada a
tiempo, la cancelación de una solicitud pendiente devuelve todo, y una no
presentación devuelve el monto aunque retenga la garantía. El cliente arriesga la
garantía, nunca el valor del servicio que no usó.

### 7.3 Dimensión sustentable

El efecto sustentable es indirecto pero medible: cada reserva que se concreta en el
edificio evita que ese vehículo circule buscando estacionamiento en el entorno. La
literatura de movilidad urbana asocia la búsqueda de estacionamiento a una fracción
significativa del tráfico local; el sistema no la elimina, pero la reduce al
garantizar la plaza antes de salir. Además, el modelo aprovecha infraestructura
existente: no requiere construir estacionamientos nuevos, con el costo material y
energético que eso implica.

## VIII. Evolución del proyecto

La versión final consolida las entregas anteriores en lugar de anexarlas. Las
correcciones se hicieron sobre el mismo repositorio y cada una dejó evidencia
verificable.

| Observación o criterio | Corrección aplicada | Evidencia |
|---|---|---|
| Roles y sesiones mezclados | Tres aplicaciones con sesión propia y páginas por tarea | Once páginas responden 200 y el dashboard ajeno devuelve 404 |
| Prioridad del propietario no demostrable | Reubicación a comodín y cancelación con reembolso, con historial | Prueba de bloqueo sobre reserva confirmada: estado `reubicada` y evento registrado |
| Pocas validaciones de entrada | Validación de fechas, identificadores, importes y estados en cada acción | Catorce campos y diez reglas cubiertas por la verificación automática |
| Documentación no reproducible | README reescrito, documento técnico, documento del dashboard y verificador | `python verificar_entrega.py` ejecuta el sistema y estima el puntaje |
| Tarifa plana incoherente con el análisis | Bandas horarias en `tarifa.py`, aplicadas por bloque | Reserva de 2 h nocturnas cobra $1.600 en lugar de $3.600 |
| Reparto de ingresos ausente | Política 70/15/15 calculada y visible en el dashboard | Tabla de reparto con montos del período |
| Sin herramienta de gestión | Dashboard con cinco KPI, tres gráficos y filtros | Prueba antes / después documentada |
| Revisión de experiencia de uso | Flujo de acciones, estados vacíos, móvil y continuidad visual | 50/50 personas, 4/4 regresiones y 28 capturas sin desbordes |

## IX. Conclusiones

El proyecto demuestra que la ociosidad de estacionamientos residenciales es una
oportunidad real y cuantificable: 7.644,5 estacionamiento-hora ociosas en veinte
días hábiles, concentradas donde hay demanda. La política de oferta convierte esa
capacidad en 2.501,4 horas mensuales ofrecibles, con un ingreso esperado de
$2.676.168 y un reparto que entrega al propietario un monto comparable al arriendo
del sector.

El sistema informático sostiene el modelo: las seis funcionalidades operan, las
reglas de prioridad, disponibilidad, no superposición, prepago, garantía y
asignación automática se cumplen, y el historial reconstruye cada operación con
fecha, hora e identificadores. La extensión
elegida aporta lo que faltaba para gestionar: cinco indicadores con fórmula y
fuente, tres gráficos, filtros y cálculo automático, validados con una prueba antes
y después.

La viabilidad económica es positiva por edificio en margen operacional, pero no
alcanza para un solo edificio: el modelo requiere varias comunidades. Las
limitaciones son claras y acotadas: no hay pagos reales, el reparto se calcula pero
no se transfiere, no hay control de acceso por patente y la ventana de observación
de cuatro semanas limita la precisión del riesgo.

Como proyección, el trabajo siguiente es integrar la pasarela de pago, conectar el
control de acceso por patente y ampliar el historial para recalibrar el nivel de
confianza con más datos. El dashboard ya está preparado para las tres cosas: mide
lo que habrá que mover.

## Referencias

HEI ICIF. (2026). *Caso de gestión de estacionamiento* [Documento del curso].
Institución académica.

HEI ICIF. (2026). *Lineamientos de la entrega final* [Documento del curso].
Institución académica.

HEI ICIF. (2026). *Pauta de informe y presentación final* [Documento del curso].
Institución académica.

HEI ICIF. (2026). *Rúbrica de evaluación de la entrega final* [Documento del curso].
Institución académica.

Python Software Foundation. (2026). *Python 3* (Versión 3.10 o superior) [Software].
https://www.python.org

SQLite Consortium. (2025). *SQLite documentation*. https://www.sqlite.org/docs.html

World Wide Web Consortium. (2023). *Web Content Accessibility Guidelines (WCAG) 2.2*.
https://www.w3.org/TR/WCAG22/

Comisión de pasarela de pago: el valor de 2,5 % del monto bruto se tomó como rango
habitual de la industria local (Transbank/Webpay) y se declara como supuesto, no
como dato observado.

## Declaración de uso de herramientas digitales e inteligencia artificial

El equipo utilizó asistentes de inteligencia artificial para revisar redacción,
proponer estructuras de código y detectar inconsistencias entre el análisis y el
sistema. Las decisiones de negocio, las reglas, la interpretación de los resultados
y la validación de cada cifra fueron realizadas y verificadas por los integrantes.
Todas las cifras del informe provienen de `analisis/Analisis_Estacionamientos.xlsx`
y del sistema en `estacionamientos/`, y pueden reproducirse con
`python verificar_entrega.py` y con los scripts de `analisis/programa/`.

_(Ajustar esta declaración a las indicaciones específicas de la asignatura.)_

## Anexo A. Instrucciones de ejecución

Requisitos: Python 3.10 o superior y las librerías estándar. No hay dependencias
externas para el sistema; los scripts de análisis requieren `pandas`, `numpy`,
`openpyxl`, `matplotlib` y `pillow`.

```bash
# 1. Demo completa: las tres apps en una terminal
python demo.py

# 2. Apps por separado, desde la misma carpeta
python -m estacionamientos.web usuario        # http://localhost:8000
python -m estacionamientos.web propietario    # http://localhost:8001
python -m estacionamientos.web administrador  # http://localhost:8002

# 3. Terminal administrativa y volcado de la base
python main.py
python -m estacionamientos.db

# 4. Verificación contra la rúbrica
python verificar_entrega.py
```

Credenciales de la demo: Administrador ID 1, Propietario ID 2 y Usuario ID 3, todas
con la clave `1234`. La base `estacionamientos.db` se crea sola en la carpeta de
ejecución. Para el ensayo con reloj editable, agregar `--simulacion`.

Datos y análisis: `analisis/Analisis_Estacionamientos.xlsx` contiene las diez hojas
del estudio y `analisis/programa/` los scripts y las siete figuras.
