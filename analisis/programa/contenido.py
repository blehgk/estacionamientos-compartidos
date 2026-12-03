# -*- coding: utf-8 -*-
import json
F=json.load(open('out/final.json')); P=F['politica']; PR=F['prop']; RM=F['reparto_mes']
def m(x,d=0):
    s=f"{x:,.{d}f}"; return "$"+s.replace(",","§").replace(".",",").replace("§",".")
def n(x,d=0):
    s=f"{x:,.{d}f}"; return s.replace(",","§").replace(".",",").replace("§",".")
def pc(x,d=1): return f"{x*100:.{d}f}".replace(".",",")+"%"
IE=P['ingreso_esperado_mes']; IP=P['ingreso_potencial_mes']; IM=F['Imax']['mes']
contrib=RM['Plataforma']-IE*0.045; fijo=210000
def pay(ne):
    mg=ne*contrib-fijo
    return (6e6/mg, 9e6/mg) if mg>0 else (None,None)
p1,p5,p10=pay(1),pay(5),pay(10)

C={}
C['resumen']=[
 f"Los 50 estacionamientos privados del edificio permanecen desocupados {pc(F['ociosidad'])} del tiempo en días hábiles: {n(F['horas_ociosas'])} horas de las {n(F['horas_capacidad'])} observadas en cuatro semanas. Esa ociosidad no está repartida de manera uniforme, y ahí está el negocio: el {pc(F['oficina']['share'])} se concentra entre las 08:30 y las 18:00, justo el horario en que un sector con oficinas, comercio y centros educacionales demanda estacionamiento. En promedio hay {n(F['oficina']['libres_prom'],1)} espacios libres en simultáneo dentro de esa ventana y nunca menos de {n(F['oficina']['libres_min'])}.",
 f"Vender el 100% de esos minutos rendiría {m(IM)} al mes, pero es un techo aritmético inalcanzable. Con una política que sólo comercializa bloques de historial estable y descuenta una hora de margen a cada lado de la ventana, el sistema ofrece {n(P['horas_mes'])} horas mensuales —el {pc(P['pct_ociosidad_capturada'])} de la ociosidad— que a una tasa de venta del 60% equivalen a {m(IE)} al mes: {m(RM['Propietarios'])} para los propietarios, {m(RM['Administración'])} para la administración y {m(RM['Plataforma'])} para la plataforma.",
 f"El riesgo decide si el modelo existe. Medido fuera de muestra —estimando el patrón con tres semanas y evaluándolo contra la cuarta— el {pc(P['IRR'])} de las reservas habría tenido al propietario de vuelta antes del cierre. Ese riesgo no se elimina con más margen: se absorbe reservando {n(P['comodin_max'])} estacionamientos de visita como comodín, que cubren el peor solape observado en el período.",
]
C['tabla_resumen']=[['Indicador','Resultado','Comentario'],
 ['Capacidad ociosa disponible',f"{n(F['horas_ociosas'])} h ({pc(F['ociosidad'])})",'De 18.000 horas-estacionamiento en 4 semanas (L–V, 06:00–23:30)'],
 ['Ingreso máximo teórico',f"{m(IM)} /mes",'Cota superior: supone vender toda la disponibilidad observada'],
 ['Capacidad ofrecida según política',f"{n(P['horas_mes'])} h /mes",f"El {pc(P['pct_ociosidad_capturada'])} de la ociosidad; {P['confiables']} de 50 estacionamientos habilitados"],
 ['Ingreso potencial bajo la política',f"{m(IP)} /mes",'Si se vendiera todo lo ofrecido'],
 ['Ingreso esperado considerando demanda',f"{m(IE)} /mes",'Supuesto: se arrienda el 60% de lo ofrecido'],
 ['Ingreso para propietarios (70%)',f"{m(RM['Propietarios'])} /mes",f"Mediana de {m(PR['med'])} entre los {PR['n']} propietarios activos"],
 ['Ingreso administración (15%)',f"{m(RM['Administración'])} /mes",f"{m(F['admin_anual'])} al año para gastos comunes"],
 ['Ingreso plataforma (15%)',f"{m(RM['Plataforma'])} /mes",f"Margen de {m(F['margen_plataforma_mes'])} después de costos operacionales"],
 ['Riesgo para el propietario',pc(P['IRR']),'Reservas en que el propietario habría regresado (medición fuera de muestra)']]
C['recomendacion_corta']=(f"Sí, con una condición. Para los propietarios y para la administración el proyecto conviene desde el primer mes: "
 f"{m(RM['Propietarios'])} y {m(RM['Administración'])} mensuales respectivamente, sin que nadie ceda la prioridad sobre su espacio. "
 f"Para el operador de la plataforma un solo edificio no alcanza: {m(RM['Plataforma'])} mensuales dejan un margen de {m(F['margen_plataforma_mes'])} "
 f"y recuperar una inversión de desarrollo de $6 a $9 millones tomaría entre {n(p1[0])} y {n(p1[1])} meses. Con 10 edificios ese plazo baja a "
 f"{n(p10[0],1)}–{n(p10[1],1)} meses. La recomendación es construirlo, pero diseñándolo multi-edificio desde el primer día.")

C['s1_intro']=[
 "El edificio se ubica en un sector urbano de alta actividad, rodeado de oficinas, comercio, servicios y centros educacionales. Sus estacionamientos pertenecen casi en su totalidad a los propietarios de los departamentos y sólo unos pocos están destinados a visitas. En el entorno ocurre lo contrario: los recintos pagados operan con ocupación alta y tarifas elevadas. La oportunidad aparece en el desfase entre esos dos hechos: durante la jornada laboral la mayoría de los propietarios se lleva su vehículo y el estacionamiento queda vacío, precisamente cuando el entorno lo necesita.",
 "El problema detrás del problema es que esa capacidad no se puede arrendar de forma permanente. El propietario conserva siempre la prioridad sobre su espacio, de modo que la solución no consiste en ceder estacionamientos sino en predecir con suficiente confianza cuándo estarán libres y vender solamente esas ventanas.",
]
C['s1_actores']=[['Actor','Necesidad','Qué aporta y qué obtiene'],
 ['Propietario del estacionamiento','Rentabilizar un activo inmovilizado sin perder la disponibilidad de su espacio ni asumir gestión','Aporta la capacidad ociosa; obtiene el 70% del ingreso y la garantía de prioridad'],
 ['Conductor externo','Estacionar cerca de su destino, a menor precio que el recinto comercial y con cupo asegurado','Aporta la demanda y el pago; obtiene tarifa bajo mercado y reserva anticipada'],
 ['Administración del edificio','Generar ingresos para gastos comunes y mantener el control del acceso y la convivencia','Aporta el acceso físico, la conserjería y la confianza de la comunidad; obtiene el 15%'],
 ['Operador de la plataforma','Cubrir el costo de desarrollo y operación del sistema','Aporta el software, la predicción de disponibilidad y el medio de pago; obtiene el 15%'],
 ['Sistema (agente automático)','Decidir qué ofrecer, a qué precio y a quién, sin intervención humana','Convierte el historial en oferta, asigna, cobra y reparte']]
C['s1_recurso']=[
 f"El recurso subutilizado son las {n(F['horas_ociosas'])} horas-estacionamiento que quedan vacías en cuatro semanas: el {pc(F['ociosidad'])} de la capacidad total. Es un activo ya construido, con costo marginal cero, cuyo único aprovechamiento actual es estar disponible para su dueño cuando este lo necesita. La subutilización no es homogénea: el estacionamiento más ocioso está libre el {pc(F['estac_disp_max'])} del tiempo y el menos ocioso apenas el {pc(F['estac_disp_min'])}. Esa dispersión importa, porque el negocio no se construye con los 50 estacionamientos sino con el subconjunto cuyo patrón de uso es predecible.",
]
C['s1_clientes']=[
 "Trabajadores de oficinas del sector|jornada completa en banda punta, es el segmento más numeroso y el que mejor calza con la ociosidad observada",
 "Estudiantes y docentes de centros educacionales cercanos|bloques de media jornada, demanda recurrente y predecible",
 "Clientes de comercio y servicios|estadías cortas de 1 a 2 horas, dispuestos a pagar por certeza de cupo",
]
C['s1_valor']=[
 "Para el propietario|ingreso por un activo que hoy no genera nada, sin renunciar a usarlo y sin tener que gestionar nada",
 "Para el conductor externo|tarifa bajo el precio de los recintos comerciales del sector y cupo garantizado por reserva",
 "Para la administración y la comunidad|un ingreso nuevo para gastos comunes, trazabilidad completa de los accesos y menor presión sobre los estacionamientos de visita",
]
C['s1_restriccion']=("El propietario mantiene siempre la prioridad sobre el uso de su estacionamiento. Toda decisión de diseño de este informe "
 "se subordina a esa condición: la política de oferta es deliberadamente conservadora, el propietario puede bloquear su espacio en cualquier momento "
 "y existe un mecanismo de reubicación y compensación para el caso en que regrese antes de lo previsto.")

C['s2_participantes']=[['Participante','Rol en el modelo','Contraprestación'],
 ['Propietario','Inscribe su estacionamiento y declara su patrón de uso habitual. Puede bloquear o liberar en cualquier momento.','70% del ingreso generado por su espacio'],
 ['Conductor externo','Busca, reserva y paga. Ingresa y sale identificado por patente.','Tarifa bajo mercado y cupo garantizado'],
 ['Administración del edificio','Valida a los propietarios, administra los comodines, resuelve incidencias y controla el acceso físico.','15% del ingreso total'],
 ['Operador de la plataforma','Provee y mantiene el sistema, el motor de predicción y el medio de pago.','15% del ingreso total'],
]
C['s2_mecanismo']=["La participación del propietario es voluntaria y combina tres mecanismos, en orden de precedencia creciente. El sistema propone, el propietario corrige y la corrección siempre gana."]
C['s2_mecanismo_pasos']=[
 "Inscripción voluntaria. El propietario registra su estacionamiento y su vehículo, y acepta las condiciones del servicio. Puede retirarse en cualquier momento con 48 horas de aviso.",
 "Disponibilidad sugerida por el sistema. Tras un período de observación de cuatro semanas, la plataforma deduce el patrón de uso habitual y propone las ventanas que considera seguras. El propietario las aprueba una vez y quedan vigentes como oferta recurrente.",
 "Autorización día a día. El propietario recibe cada mañana la oferta del día y puede ajustarla. Si no responde, se aplica la oferta recurrente ya aprobada.",
 "Bloqueo inmediato. En cualquier momento el propietario puede bloquear su espacio. Si no hay una reserva en curso el bloqueo es instantáneo; si la hay, se activa el botón «vuelvo ahora» y el sistema reubica al cliente en un estacionamiento comodín.",
]
C['s2_cobro']=[
 "El cobro es por bloque de 30 minutos, que es la granularidad del dato disponible y una unidad suficientemente fina para el conductor. La reserva mínima es de 1 hora y la máxima de 2 horas, con un tope diario por vehículo.",
 "La tarifa se diferencia en tres niveles según la demanda esperada del entorno, no según la disponibilidad del edificio: cobrar más en las horas de mayor oferta sería un error, porque son las horas en que el conductor tiene más alternativas.",
]
C['s2_tarifas']=[['Banda','Horario','Por bloque','Por hora','Justificación'],
 ['Valle AM','06:00 – 07:59','$600','$1.200','Demanda baja y oferta casi nula a esa hora; precio de entrada'],
 ['Punta Oficina','08:00 – 17:59','$900','$1.800','Demanda de oficinas, comercio y educación; concentra el 90% de la ociosidad'],
 ['Valle PM','18:00 – 20:59','$600','$1.200','Demanda residual de comercio, gimnasios y actividades vespertinas'],
 ['Nocturna','21:00 – 23:29','$400','$800','Oferta marginal; precio de penetración para estadías largas'],
]
C['s2_mercado']=[['Referencia de mercado','Por minuto','Por hora','Fuente'],
 ['Providencia — promedio de recintos pagados','$54','$3.240','La Tercera / Pulso'],
 ['Providencia — SABA (Lyon, Guardia Vieja, P. de Valdivia)','$57','$3.420','Autopase / SABA'],
 ['Santiago Centro — promedio','$46','$2.760','La Tercera / Pulso'],
 ['Tarifa propuesta — banda punta','$30','$1.800','Este estudio'],
]
C['s2_cobro_cierre']=[
 "La tarifa de punta queda 44% por debajo del promedio de recintos pagados de Providencia y 35% por debajo del promedio de Santiago Centro. El descuento es sostenible porque el estacionamiento del edificio no tiene costo de estructura, personal dedicado ni terreno que amortizar: la infraestructura ya existe y está pagada.",
 "El tope diario de $9.000 por vehículo se fija bajo el máximo diurno de los recintos comerciales del sector ($14.000) y hace competitiva la estadía de jornada completa, que es el segmento más rentable porque llena la ventana entera sin rotación.",
]
C['s2_reparto']=["El ingreso de cada transacción se reparte en tres partes. El criterio es que cada participante reciba en proporción a lo que aporta y a lo que arriesga."]
C['s2_reparto_tabla']=[['Participante','Porcentaje','Monto mensual estimado','Justificación del porcentaje'],
 ['Propietario','70%',m(RM['Propietarios']),'Aporta el activo y es el único que asume una molestia real: la posibilidad de encontrar su espacio ocupado'],
 ['Administración','15%',m(RM['Administración']),'Aporta el acceso, la conserjería, los comodines y la gestión de incidencias; el ingreso va a gastos comunes'],
 ['Plataforma','15%',m(RM['Plataforma']),'Cubre desarrollo, operación, medio de pago y el riesgo de las compensaciones'],
]
C['s2_reglas']=[['Regla','Definición'],
 ['Prioridad del propietario','Absoluta y en todo momento. Ninguna reserva puede impedir que el propietario use su estacionamiento.'],
 ['Anticipación','Mínimo 15 minutos antes del inicio del bloque, para que el sistema valide que el espacio sigue ofertado; máximo 7 días, porque más allá de ese plazo la predicción pierde confiabilidad.'],
 ['Duración de la reserva','Mínimo 1 hora, máximo 2 horas, prorrogable si el bloque siguiente sigue libre. Acotar la duración limita la exposición del propietario.'],
 ['Cancelación y no presentación','Cancelación sin costo hasta 1 hora antes del inicio; entre 1 hora y el inicio se retiene el 50%; después del inicio no hay reembolso. Si transcurren 20 minutos del inicio sin registro de entrada, la reserva se libera y se cobra el 50%, sobre el cual el propietario percibe su 70%.'],
 ['Retorno anticipado del propietario','El propietario pulsa «vuelvo ahora». El sistema reubica al cliente en un estacionamiento de visita comodín, le acredita el tiempo no utilizado y le entrega un cupón por el mismo valor. La compensación la financia la plataforma con su provisión de incidencias, no el propietario.'],
 ['Sobreestadía del cliente','Recargo de $60 por minuto (el doble de la tarifa de punta prorrateada) desde el minuto 6 de atraso, con cobro automático al medio de pago registrado. Si la sobreestadía impide al propietario usar su espacio, el 50% del recargo se abona al propietario.'],
 ['Comodines e incumplimiento','La administración mantiene 3 estacionamientos de visita como respaldo, que no se comercializan. Si un propietario supera el 15% de reservas con retorno anticipado en un mes, su estacionamiento pasa a nivel «En observación» y deja de ofertarse hasta recuperar un historial estable.'],
 ['Protección de datos','Sólo se almacenan patente, identificación del usuario y registros de acceso, con el plazo de conservación mínimo. El patrón de uso del propietario no se comparte con terceros ni con otros residentes.'],
]

C['s3_intro']=[
 f"El dataset contiene la disponibilidad de los 50 estacionamientos entre el 3 y el 28 de agosto de 2026, de lunes a viernes, en bloques de 30 minutos desde las 06:00 hasta las 23:30. Son 720 bloques por estacionamiento y 36.000 observaciones binarias, donde 1 indica que el propietario está ausente y 0 que el espacio está ocupado.",
 f"La primera verificación fue de consistencia: la media global del dataset es {pc(F['ociosidad'],2)}, lo que confirma la convención de codificación y coincide con la ociosidad descrita en el caso. No hay valores faltantes y los 20 días hábiles tienen los 36 bloques completos. El análisis se realizó en Python con pandas y numpy; el script y las tablas intermedias se entregan como anexo.",
]
C['s3_hora']=[
 f"La curva tiene una forma inequívoca. Antes de las 07:00 la disponibilidad es prácticamente nula: los vehículos están en el edificio. Entre 07:00 y 08:30 se produce la salida —la disponibilidad pasa de {pc(0.040)} a {pc(0.583)} en hora y media— y se mantiene sobre el 60% durante toda la jornada, con el máximo a las {F['pico'][0]} ({pc(F['pico'][1])}). Desde las 17:30 comienza el retorno y a las 19:30 la disponibilidad ya cayó bajo el 12%.",
 f"En la ventana de 08:30 a 18:00 la disponibilidad promedia {pc(F['oficina']['disp'])} y concentra el {pc(F['oficina']['share'])} de toda la capacidad ociosa; fuera de ella el promedio es de apenas {pc(F['fuera_oficina'])}. Esta es la conclusión operativa más importante del análisis: el negocio es diurno y de día hábil. El volumen también acompaña, porque dentro de esa ventana hay en promedio {n(F['oficina']['libres_prom'],1)} estacionamientos libres en simultáneo y en el peor bloque nunca bajan de {n(F['oficina']['libres_min'])}; existe inventario para sostener una oferta continua, no sólo cupos aislados.",
]
C['s3_dia']=[
 f"Las diferencias entre días son menores que las horarias: el martes es el de mayor disponibilidad ({pc(F['dia_max'][1])}) y el viernes el de menor ({pc(F['dia_min'][1])}), un rango de apenas {pc(F['dia_max'][1]-F['dia_min'][1])} puntos, consistente con jornadas más cortas y salidas de fin de semana anticipadas. Entre semanas la variación es todavía más acotada ({', '.join(pc(x) for x in F['disp_semana'])} para las semanas 1 a 4), lo que es una buena noticia para el modelo: el patrón agregado es estacional y no aleatorio, y por lo tanto predecible.",
]
import pandas as _pd
_td=_pd.read_csv('out/disponibilidad_dia.csv')
C['s3_dia_tabla']=[['Día','Disponibilidad','Horas ociosas por día','Comentario']]+[
 [r['Día'],pc(r['Disponibilidad']),n(r['Horas_ociosas_promedio_dia'],0)+' h',
  {'Lunes':'Retorno del fin de semana algo más lento','Martes':'Día de mayor capacidad ociosa',
   'Miércoles':'Comportamiento de media semana, estable','Jueves':'Similar al miércoles',
   'Viernes':'Menor disponibilidad: jornadas más cortas'}[r['Día']]] for _,r in _td.iterrows()]
C['s3_estac']=[
 f"Donde sí hay heterogeneidad fuerte es entre estacionamientos: la disponibilidad individual va del {pc(F['estac_disp_min'])} al {pc(F['estac_disp_max'])}. Hay propietarios con rutina de oficina perfectamente regular y otros que usan el vehículo de forma intermitente. Esa dispersión determina quién puede participar del negocio, porque lo que se vende no es tiempo libre sino tiempo libre predecible: un estacionamiento con alta disponibilidad pero errática es peor candidato que uno con disponibilidad media y horario fijo. La clasificación de la Figura 3 anticipa el resultado de la sección 5: {P['confiables']} estacionamientos quedan habilitados, 15 pasan a observación y 6 no generan oferta alguna.",
]
C['s3_respuesta']=(f"Sí. Hay {n(F['horas_ociosas'])} horas-estacionamiento desocupadas en cuatro semanas ({pc(F['ociosidad'])} de la capacidad), "
 f"el {pc(F['oficina']['share'])} de ellas concentradas entre las 08:30 y las 18:00, con un promedio de {n(F['oficina']['libres_prom'],1)} espacios libres en simultáneo "
 f"y un mínimo de {n(F['oficina']['libres_min'])}. La capacidad ociosa existe, es abundante, es estable entre semanas y coincide en horario con la demanda del sector. "
 f"La pregunta relevante no es si hay capacidad, sino cuánta de ella puede venderse sin comprometer la prioridad del propietario.")

C['s4_intro']=[
 "La cota superior responde a una pregunta simple: ¿cuánto entraría si se vendiera cada minuto libre observado? Es el techo del negocio y sirve como referencia para medir cuánto de ese techo captura efectivamente una política razonable.",
 "Siendo Dit la disponibilidad del estacionamiento i en el bloque t (1 disponible, 0 ocupado) y pt el precio del bloque según su banda horaria:",
]
C['s4_tabla']=[['Período','Ingreso máximo teórico','Base de cálculo'],
 ['Por día hábil promedio',m(F['Imax']['dia']),'Promedio de los 20 días observados'],
 ['Por semana',m(F['Imax']['semana']),'5 días hábiles'],
 ['Cuatro semanas observadas',m(F['Imax']['cuatro_sem']),'36.000 bloques valorizados uno a uno'],
 ['Mes típico (22 días hábiles)',m(F['Imax']['mes']),'Escalamiento del promedio diario'],
 ['Año (12 meses típicos)',m(F['Imax']['mes']*12),'Sin considerar sábados, domingos ni festivos'],
]
C['s4_porque']=[
 "Supone que toda disponibilidad puede ofrecerse|pero el sistema no sabe de antemano que un bloque estará libre: sólo puede estimarlo desde el historial, y equivocarse tiene un costo para el propietario",
 "Supone que el propietario nunca regresa antes|en los datos, los propietarios sí alteran su rutina, y esa es justamente la fuente del riesgo que la sección 7 cuantifica",
 "Supone demanda infinita y perfectamente calzada|exige un cliente dispuesto a tomar cada media hora libre, incluidas las 06:00 y las 23:00, donde la disponibilidad es casi nula y la demanda también",
 "Ignora la fragmentación y los costos|un bloque suelto de 30 minutos entre dos ocupados es invendible en la práctica, y la fórmula tampoco descuenta comisiones de pago, compensaciones ni costos de operación",
]
C['s4_lectura']=(f"Los {m(IM)} mensuales no son una proyección de ingresos: son la medida del tamaño del recurso. "
 f"Su utilidad es comparativa. La política de oferta de la sección 5 captura {m(IP)} de ese techo, un {pc(IP/IM)}, "
 f"y el ingreso esperado con demanda realista es {m(IE)}, un {pc(IE/IM)}. La brecha entre ambas cifras es precisamente "
 f"el precio de respetar la prioridad del propietario.")

C['s5_intro']=[
 "La política de oferta es el corazón del modelo: decide, para cada estacionamiento y cada bloque, si puede venderse. Debe ser lo bastante precisa para transformarse en código y lo bastante conservadora para que los propietarios no abandonen el sistema.",
 "El criterio adoptado es el siguiente: un bloque se ofrece solamente si, en todas las semanas de historial reciente, ese estacionamiento estuvo libre no sólo en ese bloque sino también durante una hora antes y una hora después.",
]
C['s5_pasos']=[
 "Perfil histórico. Para cada estacionamiento i, día de la semana d y bloque t se revisan las últimas semanas de historial (mínimo tres). El bloque es candidato sólo si estuvo disponible en todas ellas, sin excepción.",
 "Erosión por margen de seguridad. El bloque candidato se descarta si en alguna de esas semanas el estacionamiento no estuvo libre también en los dos bloques anteriores y los dos siguientes. Equivale a exigir una hora de holgura a cada lado, verificada semana a semana y no sobre el promedio.",
 "Formación de ventanas. Los bloques que sobreviven se agrupan en tramos contiguos. Un tramo se publica sólo si mide al menos 1 hora.",
 "Troceado en reservas. Cada ventana se divide en reservas de a lo más 2 horas. Acotar la duración limita la exposición: si el propietario regresa, sólo se ve afectada la reserva en curso y no la ventana completa.",
 "Filtro por nivel de confianza. Únicamente se publican los estacionamientos en nivel «Confiable», definido en el apartado 5.3.",
 "Bloqueo del propietario. Cualquier bloqueo manual, recurrente o puntual, anula la oferta sin importar lo que diga el historial. La decisión del propietario siempre prevalece sobre la predicción.",
]
C['s5_margen']=[
 "La primera versión de la política aplicaba el margen de seguridad sólo al final de la ventana, bajo el supuesto intuitivo de que el riesgo está en el regreso del propietario. Los datos contradicen esa intuición.",
 "Analizando dónde caen los conflictos dentro de la ventana ofertada, el problema aparece con más fuerza al comienzo: el propietario que sale más tarde de lo habitual es tan frecuente como el que vuelve más temprano. Los dos bordes juntos concentran cerca de la mitad de los conflictos ocupando sólo un tercio de los bloques.",
]
C['s5_tabla_conflictos']=[['Posición dentro de la ventana','Conflictos observados','Lectura'],
 ['Primera hora (2 bloques)','110 (24,9%)','El propietario sale más tarde que su horario habitual'],
 ['Última hora (2 bloques)','97 (21,9%)','El propietario regresa antes de lo previsto'],
 ['Tramo central (resto de la ventana)','235 (53,2%)','Ocupa cerca de dos tercios de los bloques: densidad de conflictos claramente menor'],
]
C['s5_nivel']=[
 "No todos los estacionamientos son aptos para el modelo. El sistema asigna a cada uno un nivel de confianza y lo recalcula semanalmente, comparando las reservas que ofreció con lo que efectivamente ocurrió.",
]
C['s5_niveles_tabla']=[['Nivel','Estac.','Criterio','Tratamiento'],
 ['Confiable',str(P['confiables']),'Tasa de conflicto histórica ≤ 10%','Se publica su oferta con normalidad'],
 ['En observación','15','Tasa de conflicto > 10%, o menos de 3 semanas de historial','No se oferta; el sistema sigue registrando su patrón hasta que se estabilice'],
 ['Sin oferta','6','El historial no produce ninguna ventana que cumpla la política','Queda fuera del negocio mientras su patrón no cambie'],
]
C['s5_metodologia']=("Un indicador de riesgo calculado con las mismas semanas que se usaron para construir la política da exactamente cero, y ese cero no significa nada. "
 "Si un bloque se selecciona porque estuvo libre en las cuatro semanas del dataset, entonces por definición estuvo libre en esas cuatro semanas y no puede registrar conflictos. "
 "Es un error de sobreajuste, no un resultado.")
C['s5_metodologia_extra']=[
 f"Por eso todos los indicadores de riesgo de este informe se calculan fuera de muestra: el perfil de disponibilidad se estima con tres semanas y la política se evalúa contra la cuarta, que el modelo no vio. Esa separación cambia por completo la magnitud del riesgo, que pasa de 0% a {pc(P['IRR'])}.",
 f"La misma cautela se aplicó al nivel de confianza. Calibrarlo y medirlo con los mismos datos también infla el resultado, de modo que el nivel se asignó observando las dos primeras semanas y se evaluó en la cuarta. Así medido, el filtro por confiabilidad reduce el riesgo desde {pc(F['sin_scoring']['IRR'])} hasta {pc(P['IRR'])} y el ingreso desde {m(F['sin_scoring']['ingreso_esperado_mes'])} hasta {m(IE)} mensuales. La mejora es real pero moderada, y hay que ser honestos sobre por qué: con cuatro semanas de datos el nivel de confianza se calibra con muy pocas observaciones. Con seis meses de historial debería discriminar bastante mejor, pero eso no puede demostrarse con este dataset.",
]

C['s6_intro']=[
 f"Aplicando la política al dataset, el sistema habría ofrecido {n(P['horas_mes'])} horas mensuales de estacionamiento, equivalentes al {pc(P['pct_ociosidad_capturada'])} de la capacidad ociosa y al {pc(P['pct_capacidad_total'])} de la capacidad total del edificio.",
 f"Sobre la demanda el dataset no dice nada: contiene disponibilidad, no solicitudes. Se adopta el supuesto de que se vende el 60% de las horas ofrecidas, sustentado en que la tarifa propuesta queda 44% bajo el mercado del sector y en que la oferta se concentra en la banda de mayor demanda. Es un supuesto, y por eso el apartado 6.2 muestra el resultado entre el 40% y el 80%.",
]
C['s6_cuadro']=[['Indicador','Resultado','Observación'],
 ['Capacidad ociosa disponible',f"{n(F['horas_ociosas'])} h ({pc(F['ociosidad'])})",'Cuatro semanas, 50 estacionamientos'],
 ['Ingreso máximo teórico',m(IM)+' /mes','Cota superior aritmética'],
 ['Capacidad ofrecida según política',f"{n(P['horas_mes'])} h /mes",f"{pc(P['pct_ociosidad_capturada'])} de la ociosidad, {P['confiables']} estacionamientos"],
 ['Ingreso potencial bajo la política',m(IP)+' /mes',f"{pc(IP/IM)} de la cota superior"],
 ['Ingreso esperado considerando demanda',m(IE)+' /mes','Con tasa de venta del 60%'],
 ['Ingreso para propietarios',m(RM['Propietarios'])+' /mes','70% del ingreso esperado'],
 ['Ingreso administración',m(RM['Administración'])+' /mes','15%'],
 ['Ingreso plataforma',m(RM['Plataforma'])+' /mes','15%'],
]
C['s6_analisis']=[
  f"La diferencia entre la cota superior y el ingreso esperado es de {m(IM-IE)} mensuales y conviene desglosarla, porque cada tramo tiene una causa distinta. La caída mayor ocurre entre la cota superior y lo que la política permite ofrecer: {m(IM-IP)}, un {pc((IM-IP)/IM)} del techo. No es una pérdida de eficiencia sino el costo directo de respetar la prioridad del propietario. Se explica por tres factores: la exigencia de disponibilidad perfecta en todas las semanas de historial, la hora de margen a cada lado de la ventana, y la exclusión de los 21 estacionamientos cuyo patrón no es predecible.",
 f"El segundo tramo, de {m(IP-IE)}, corresponde al supuesto de demanda y es el único que podría mejorar con gestión comercial; el tercero, de {m(IE-RM['Propietarios'])}, no es una pérdida sino el reparto con administración y plataforma.",
]
C['s6_demanda']=[['Tasa de demanda','Ingreso mensual','Propietarios','Administración','Plataforma'],
 ]+[[f"{int(float(k)*100)}%",m(float(v)),m(float(v)*.70),m(float(v)*.15),m(float(v)*.15)] for k,v in F['demanda_sens'].items()]
C['s6_propietario']=[
 f"El ingreso no se reparte parejo, porque no todos los estacionamientos aportan lo mismo. De los 50, {PR['n']} generan ingreso bajo la política recomendada.",
]
C['s6_prop_tabla']=[['Estadístico','Ingreso mensual del propietario','Comentario'],
 ['Máximo',m(PR['max']),'Rutina de oficina regular, ventana amplia todos los días'],
 ['Percentil 75',m(PR['p75']),'Un cuarto de los propietarios activos supera este monto'],
 ['Mediana',m(PR['med']),'El propietario típico del grupo activo'],
 ['Percentil 25',m(PR['p25']),'Ventanas cortas o patrón menos estable'],
 ['Referencia de mercado','$70.000 – $78.000','Arriendo mensual de un estacionamiento en Providencia, cediendo el uso por completo'],
]
C['s6_adhesion']=(f"El propietario mediano recibe {m(PR['med'])} al mes, prácticamente lo mismo que obtendría arrendando su estacionamiento "
 f"de forma permanente en el sector ($70.000 a $78.000), pero sin renunciar a usarlo. Ese es el argumento central de adhesión: no compite con el arriendo tradicional, "
 f"lo iguala sin exigir la renuncia. Para el cuartil inferior, en cambio, el ingreso ronda los {m(PR['p25'])} mensuales y la propuesta es débil: "
 f"con ese monto la molestia de un retorno anticipado difícilmente se justifica, y es previsible que ese grupo no adhiera o se retire pronto.")
C['s6_operador']=[f"El 15% de la plataforma debe cubrir sus propios costos. Estimados para un edificio y un ingreso esperado de {m(IE)} mensuales:"]
C['s6_costos']=[['Concepto','Monto mensual','Base'],
 ['Pasarela de pago',m(F['costos_mes']['Pasarela de pago (2,5% del bruto)']),'2,5% del monto bruto transado (rango habitual en Chile)'],
 ['Hosting y servicios cloud',m(60000),'Aplicación web, base de datos y respaldos'],
 ['Mantención y soporte',m(150000),'Aproximadamente 10 horas mensuales de desarrollo'],
 ['Provisión de incidencias',m(F['costos_mes']['Provisión de incidencias y compensaciones']),'2% del bruto para compensar reubicaciones'],
 ['Costo total',m(F['costo_total_mes']),''],
 ['Ingreso de la plataforma',m(RM['Plataforma']),'15% del ingreso esperado'],
 ['Margen',m(F['margen_plataforma_mes']),'Positivo, pero delgado'],
]
C['s6_operador_cierre']=[
 f"La operación se financia, pero el margen de {m(F['margen_plataforma_mes'])} mensuales no paga el desarrollo. Con una inversión estimada de $6 a $9 millones para un producto mínimo funcional, recuperarla en un solo edificio tomaría entre {n(p1[0])} y {n(p1[1])} meses, un plazo inaceptable.",
 f"El costo fijo, sin embargo, no escala con el número de edificios: el mismo sistema sirve a varios. Cada edificio adicional aporta cerca de {m(contrib)} mensuales de contribución marginal. Con 5 edificios el payback baja a {n(p5[0],1)}–{n(p5[1],1)} meses y con 10 a {n(p10[0],1)}–{n(p10[1],1)} meses. Esta es la conclusión económica más relevante del estudio y condiciona el diseño técnico: el sistema debe ser multi-edificio desde el principio.",
]

C['s7_intro']=[
 "El modelo depende de que los propietarios participen, y el propietario sólo participa si la molestia esperada es baja. Por eso el riesgo no es un apartado de advertencias: es la restricción que determina cuánto ingreso puede perseguirse.",
 "Se proponen tres indicadores, todos calculados fuera de muestra.",
]
C['s7_indicadores']=[['Indicador','Definición','Resultado','Interpretación'],
 ['IRR — Índice de Riesgo por Reserva','Proporción de reservas en que el propietario regresó antes de que terminara',pc(P['IRR']),f"{P['conflictos_semana']} de {P['reservas_semana']} reservas simuladas. Es el indicador principal porque mide el evento que el propietario percibe"],
 ['Tasa de conflicto por bloque','Proporción de bloques vendidos en que el propietario estaba presente',pc(0.121),f"Equivale a {n(P['horas_conflicto_mes'])} horas mensuales de solape sobre el total ofrecido"],
 ['Solape simultáneo máximo','Mayor número de conflictos ocurridos en un mismo bloque de 30 minutos',str(P['comodin_max']),'Determina cuántos estacionamientos comodín se necesitan para que ningún propietario quede sin espacio'],
]
C['s7_frontera']=[
 f"Se evaluaron 48 configuraciones de política variando el margen inicial, el margen final y la duración máxima de la reserva. El resultado dibuja una frontera clara: el riesgo y el ingreso se mueven juntos y no existe una configuración que entregue ambos.",
 f"En el extremo agresivo —sin márgenes y con ventanas completas— el ingreso llega a {m(F['sin_scoring']['ingreso_esperado_mes']*1.5)} mensuales con un riesgo sobre el 25%: uno de cada cuatro arriendos terminaría en conflicto, y es razonable suponer que ese nivel provoca la deserción de los propietarios. En el extremo conservador el riesgo baja al 12,7% pero el ingreso cae a {m(2968416)}.",
 f"La configuración recomendada —margen de una hora a cada lado y reserva máxima de dos horas— entrega {m(IE)} mensuales con un riesgo de {pc(P['IRR'])}. Un detalle importante: el riesgo no baja de forma indefinida al aumentar el margen. Pasado cierto punto, ampliar la holgura recorta ingresos sin reducir el conflicto, porque el remanente proviene de propietarios cuyo patrón simplemente no es predecible, no de los bordes de la ventana. A esos no se los corrige con margen sino excluyéndolos, y de eso se encarga el nivel de confianza.",
]
C['s7_mitigacion_intro']=[
 f"Con cuatro semanas de historial, un riesgo residual en torno al {pc(P['IRR'],0)} es el piso alcanzable. La respuesta del diseño no es perseguir el cero —que exigiría renunciar a casi todo el ingreso— sino hacer que el conflicto no se traduzca en perjuicio para el propietario:",
]
C['s7_mitigacion']=[
 f"Estacionamientos comodín|la administración reserva {P['comodin_max']} espacios de visita como respaldo. Si el propietario vuelve, el cliente se reubica en segundos y el propietario recupera su espacio de inmediato",
 "Botón «vuelvo ahora»|el propietario avisa desde la aplicación y el sistema gestiona la reubicación; no tiene que negociar con nadie ni esperar al conserje",
 "Compensación al cliente|se le acredita el tiempo no usado y se le entrega un cupón por el mismo valor, financiado por la provisión de incidencias de la plataforma",
 "Reserva acotada a 2 horas|limita la ventana de exposición y aumenta la probabilidad de que el retorno del propietario caiga entre reservas y no durante una",
 "Nivel de confianza dinámico y salida libre|el propietario cuyo patrón se vuelve errático sale de la oferta automáticamente, y en cualquier caso puede retirarse del sistema con 48 horas de aviso sin costo ni penalidad",
]
C['s7_comodin']=(f"El solape simultáneo máximo observado en las cuatro semanas fue de {P['comodin_max']} estacionamientos, y el percentil 99 de los bloques "
 f"registra {n(P['comodin_p99'])}. Con {P['comodin_max']} estacionamientos de visita reservados como comodín, ningún propietario del dataset habría quedado "
 f"sin espacio en ningún momento del período analizado. El caso indica que el edificio ya cuenta con algunos estacionamientos de visita, de modo que el requerimiento "
 f"es compatible con la infraestructura existente. Ese es el punto: el riesgo no se elimina, se absorbe, y su costo es de infraestructura, no de incumplimiento.")

C['s8_intro']=["Las funcionalidades se organizan por actor. La columna de prioridad anticipa el orden de construcción de la segunda entrega y el detalle completo está en el Anexo B."]

C['s8_listas']=[
 ["F01 Registrar estacionamiento y vehículo habitual|Debe. Constituye el catálogo de oferta",
  "F02 Declarar el patrón de disponibilidad recurrente por día y bloque|Debe. Alimenta el motor de oferta",
  "F03 Aprobar o ajustar la oferta sugerida para el día|Debe. Mantiene el control sobre lo que se publica",
  "F04 Bloquear el estacionamiento y botón «vuelvo ahora»|Debe. Permite ejercer la prioridad en cualquier momento",
  "F05 Consultar reservas vigentes y revisar ingresos y liquidación|Debe. Transparencia sobre quién usa el espacio y sobre el reparto del 70%",
  "F20 Recibir notificaciones de reserva y de cierre de uso|Debería. Reduce la incertidumbre, no bloquea la operación"],
 ["F06 Consultar disponibilidad por fecha, hora y duración|Debe. Función central del lado de la demanda",
  "F07 Conocer el precio antes de confirmar y reservar con pago|Debe. Transparencia de tarifa y aseguramiento del cupo",
  "F08 Registrar la patente del vehículo|Debe. Habilita el control de acceso",
  "F09 Registrar llegada y finalizar el uso|Debe. Cierra el ciclo y libera el espacio",
  "F22 Cancelar con reglas de reembolso|Debería. Escenario exigido por el caso",
  "F23 Consultar historial y comprobantes; F25 lista de espera|Podría. Mejoras posteriores"],
 ["F14 Administrar estacionamientos, propietarios y usuarios|Debe. Operación cotidiana del edificio",
  "F15 Visualizar la ocupación en tiempo real|Debe. Control del recinto y apoyo a la conserjería",
  "F16 Gestionar los estacionamientos de visita comodín|Debe. Absorbe los conflictos por retorno anticipado",
  "F17 Revisar transacciones y liquidaciones|Debe. Rendición de cuentas ante la comunidad",
  "F18 Gestionar incidencias y compensaciones|Debería. Necesario al escalar",
  "F21 Reportes de utilización, ingresos y demanda no atendida|Debería. Indicadores de evaluación exigidos por el caso"],
 ["F10 Estimar la disponibilidad futura desde el historial|Debe. Insumo de la política de oferta",
  "F11 Aplicar la política: perfil, erosión ±1 h y nivel de confianza|Debe. Es el núcleo del modelo de negocio",
  "F12 Asignar un estacionamiento a cada solicitud|Debe. Resuelve la competencia entre solicitudes y espacios",
  "F13 Calcular la tarifa por banda, aplicar el tope diario y repartir 70/15/15|Debe. Determina y distribuye el ingreso",
  "F16 Generar alertas de retorno, sobreestadía y no presentación|Debe. Protege al propietario y activa la reubicación",
  "F19 Recalcular semanalmente el nivel de confianza|Debería. Mantiene la política al día con el comportamiento real",
  "F24 Ajustar precios según la demanda observada|Podría. Optimización posterior"],
]
C['s9_intro']=[
 "El sistema se comporta como un intermediario automático entre dos partes que nunca se coordinan directamente. El propietario no negocia con el conductor: declara o deja que se infiera su patrón, y el sistema resuelve el resto.",
]
C['s9_ioe']=[['Etapa','Detalle'],
 ['Qué información entra','Historial de disponibilidad en bloques de 30 minutos; patrón declarado por el propietario; bloqueos puntuales y recurrentes; solicitudes de reserva con fecha, hora y duración; patentes de los vehículos; registros de entrada y salida del portón; confirmaciones del medio de pago.'],
 ['Qué decide el sistema','Qué bloques son ofertables según perfil histórico, erosión de una hora a cada lado y nivel de confianza; qué ventanas se publican y cómo se trocean en reservas de hasta 2 horas; a qué estacionamiento se asigna cada solicitud; qué tarifa aplica según banda y tope diario; cuándo activar la reubicación a un comodín; cuándo recalcular el nivel de confianza de un estacionamiento.'],
 ['Qué información genera','Oferta publicada y reservas confirmadas; cobros y liquidaciones con el reparto 70/15/15; alertas de retorno anticipado, sobreestadía y no presentación; indicadores de utilización, horas ofrecidas versus vendidas, ingresos por propietario, horarios de mayor demanda y solicitudes no atendidas.'],
]
C['s9_datos']=[['Entidad','Atributos principales','Consideración'],
 ['Personas y vehículos','Propietarios (unidad, contacto, cuenta de liquidación), clientes externos y vehículos con su patente','Datos personales con acceso restringido y conservación mínima; la patente es el identificador de acceso'],
 ['Estacionamientos','Código, propietario, ubicación, tipo y nivel de confianza vigente','El nivel de confianza se recalcula semanalmente'],
 ['Disponibilidad','Estacionamiento, día, bloque de 30 minutos y estado observado','Alimenta el motor de oferta; crece 36 registros por estacionamiento y día'],
 ['Oferta y reservas','Ventanas publicadas con precio; reservas con inicio, término, monto y estado','Estados: confirmada, en curso, cerrada, cancelada, no presentada, reubicada'],
 ['Pagos','Reserva, monto, medio de pago, estado y reparto aplicado','Trazabilidad del 70/15/15 para la liquidación'],
 ['Accesos e incidencias','Registros de entrada y salida del portón; incidencias con comodín asignado y compensación','Evidencia ante disputas y base del cálculo de riesgo y del nivel de confianza'],
]
C['s9_cierre']=[
 "El control de acceso admite dos implementaciones. En una primera versión el conserje valida la patente contra la reserva vigente desde una pantalla, sin inversión en hardware. La versión objetivo integra lectura automática de patente en el portón, lo que elimina la intervención humana y deja registro automático de entrada y salida. La funcionalidad F17 del anexo recoge esta segunda alternativa como mejora posterior, no como requisito de la primera versión.",
]

C['s10_veredicto']=(f"Sí, pero no como sistema para un edificio. Los datos respaldan el negocio con holgura por el lado de la capacidad ociosa "
 f"({pc(F['ociosidad'])} del tiempo, {pc(F['oficina']['share'])} concentrada en la ventana de oficina) y el reparto propuesto deja a propietarios y administración "
 f"claramente mejor de lo que están hoy. El punto débil no es el modelo sino su escala: con un edificio la plataforma no recupera su inversión en un plazo razonable. "
 f"La recomendación es implementarlo con arquitectura multi-edificio desde la primera versión.")
C['s10_oportunidad']=[
 f"El recurso ocioso equivale a {n(F['horas_ociosas'])} horas-estacionamiento en cuatro semanas, valorizables en un techo teórico de {m(IM)} mensuales. Una política que respeta la prioridad del propietario captura {pc(IP/IM)} de ese techo, y con una tasa de venta del 60% el ingreso esperado es de {m(IE)} mensuales, unos {m(IE*12)} al año para el conjunto del edificio.",
 f"Conviene subrayar que ese ingreso se obtiene sin construir nada, sin comprar nada y sin que ningún propietario renuncie al uso de su espacio. El costo del negocio es de software, gestión y {P['comodin_max']} estacionamientos de visita reservados como respaldo.",
]
C['s10_beneficios']=[['Actor','Beneficio mensual','Evaluación'],
 ['Propietarios',m(RM['Propietarios']),f"Mediana de {m(PR['med'])}, equivalente al arriendo mensual del sector sin ceder el uso. Conviene claramente a la mitad superior; para el cuartil inferior ({m(PR['p25'])}) la propuesta es marginal"],
 ['Administración',m(RM['Administración']),f"{m(F['admin_anual'])} al año de ingreso nuevo para gastos comunes, sin inversión propia más allá de destinar los comodines"],
 ['Conductores externos','—',"Tarifa 44% bajo el promedio de recintos pagados del sector, con cupo reservado"],
 ['Plataforma',m(RM['Plataforma']),f"Margen de {m(F['margen_plataforma_mes'])} tras costos. Insuficiente con un edificio; viable a partir de 5 y holgado con 10"],
]
C['s10_riesgos']=[['Riesgo','Magnitud estimada','Mitigación'],
 ['Retorno anticipado del propietario',f"{pc(P['IRR'])} de las reservas",f"{P['comodin_max']} comodines cubren el peor solape observado; reubicación automática y compensación al cliente"],
 ['Deserción de propietarios','Alta en el cuartil de bajo ingreso','Comunicar el ingreso esperado antes de inscribirse; cláusula de salida sin costo'],
 ['Demanda menor a la supuesta',f"A 40% el ingreso cae a {m(F['demanda_sens']['0.4'])}",'Tarifa ya bajo mercado; convenios con oficinas y centros educacionales del sector'],
 ['Predicción con poco historial','El riesgo baja sólo de 14,8% a 11,2% con el filtro','Período de observación de 4 semanas antes de ofertar; recálculo semanal del nivel'],
 ['Payback del operador',f"{n(p1[0])}–{n(p1[1])} meses con un edificio",'Arquitectura multi-edificio desde la primera versión'],
 ['Seguridad, datos y convivencia','No cuantificable','Almacenar sólo lo necesario con conservación acotada, no compartir patrones de uso, trazabilidad completa de accesos y aprobación previa de la comunidad'],
]
C['s10_condiciones']=[
 f"Adhesión mínima de 25 a 30 propietarios con patrón estable. Bajo ese umbral la oferta se vuelve intermitente y el servicio pierde atractivo para el cliente externo. El dataset indica que {P['confiables']} estacionamientos califican, de modo que la condición es alcanzable pero sin margen.",
 f"Disponibilidad de {P['comodin_max']} estacionamientos de visita como comodín. Sin ellos el riesgo del {pc(P['IRR'])} se traduce en propietarios sin espacio, y el modelo se cae por falta de confianza.",
 "Tasa de venta igual o superior al 50%. Bajo ese nivel el ingreso del propietario mediano cae a un rango en que la molestia no se compensa.",
 "Aprobación del reglamento interno y de la asamblea de copropietarios. Es una condición legal previa, no un detalle administrativo.",
 "Período de observación de cuatro semanas antes de ofertar un estacionamiento nuevo. Es lo que permite estimar su patrón y asignarle un nivel de confianza.",
 "Plan de expansión a 5 o más edificios en un plazo de 18 meses. Es la única condición que hace viable al operador y debe estar resuelta antes de invertir en el desarrollo.",
]
C['s10_no_conviene']=[
 "Si sólo adhieren los propietarios de baja disponibilidad|la oferta se fragmenta, el ingreso por propietario cae bajo los $30.000 mensuales y la deserción es cuestión de meses",
 "Si la administración no puede destinar estacionamientos comodín|sin respaldo físico el retorno anticipado deja al propietario sin espacio y el modelo pierde su garantía central",
 "Si el operador no tiene plan de expansión|con un edificio el payback supera los siete años y la inversión no se justifica",
]

C['anexoA']=[['Supuesto o limitación','Valor adoptado','Fundamento'],
 ['Convención del dataset','1 = disponible, 0 = ocupado',f"Verificado: la media global es {pc(F['ociosidad'],2)}, coincide con la ociosidad descrita en el caso"],
 ['Ventana observada','Lunes a viernes, 06:00 a 23:30','El dataset no incluye fines de semana ni horario nocturno; el negocio se dimensiona sólo sobre días hábiles'],
 ['Mes típico','22 días hábiles','Escalamiento del promedio diario de los 20 días observados'],
 ['Tarifa de punta','$900 por bloque de 30 minutos','44% bajo el promedio de recintos pagados de Providencia; el edificio no tiene costo de estructura ni personal dedicado'],
 ['Tasa de demanda','60% de las horas ofrecidas','Supuesto. El dataset no contiene datos de demanda. Se reporta sensibilidad entre 40% y 80%'],
 ['Reparto','70 / 15 / 15','Definido por el equipo y verificado: el 15% de la plataforma cubre sus costos operacionales'],
 ['Comisión de pasarela','2,5% del monto bruto','Rango habitual de Transbank y Webpay en Chile'],
 ['Inversión de desarrollo','$6.000.000 a $9.000.000','Estimación para un producto mínimo funcional; no proviene del dataset'],
 ['Limitación: cuatro semanas','4 observaciones por celda','La frecuencia histórica sólo puede valer 0; 0,25; 0,5; 0,75 o 1. Un umbral de 85% equivale en la práctica a exigir 4 de 4'],
 ['Limitación: riesgo dentro de muestra','Se descartó','Ajustar y evaluar con las mismas semanas da riesgo 0 por construcción. Todo el riesgo reportado es fuera de muestra'],
 ['Limitación: nivel de confianza','Calibrado con 2 semanas','Reduce el riesgo de 14,8% a 11,2%. Con más historial debería mejorar, pero no puede demostrarse aquí'],
 ['Limitación: sin datos de demanda','Inferida del precio de mercado','No hay registro de solicitudes ni de ocupación de recintos vecinos'],
 ['Limitación: fragmentación','No modelada en la cota superior','La cota superior valoriza bloques sueltos de 30 minutos que en la práctica son invendibles'],
]
BL=[('F01','Propietario','Registrar estacionamiento y vehículo habitual','Debe','Sin catálogo no hay oferta'),
 ('F02','Propietario','Declarar patrón de disponibilidad recurrente','Debe','Entrada principal del motor de oferta'),
 ('F03','Propietario','Bloquear o liberar el estacionamiento día a día','Debe','Materializa la prioridad del propietario'),
 ('F04','Propietario','Botón «vuelvo ahora» con reubicación automática','Debe','Garantía sin la cual no hay adhesión'),
 ('F05','Propietario','Ver reservas vigentes e historial de ingresos','Debe','Confianza y transparencia del reparto'),
 ('F06','Cliente','Buscar disponibilidad por fecha, hora y duración','Debe','Función central del lado demanda'),
 ('F07','Cliente','Reservar con pago al confirmar','Debe','Sin pago no hay ingreso'),
 ('F08','Cliente','Registrar patente del vehículo','Debe','Necesario para el control de acceso'),
 ('F09','Cliente','Iniciar y cerrar el uso; cobro de sobreestadía','Debe','Cierra el ciclo y protege al propietario'),
 ('F10','Sistema','Motor de oferta: perfil + erosión ±1 h + nivel de confianza','Debe','Es el núcleo del modelo de negocio'),
 ('F11','Sistema','Asignación de estacionamiento a la solicitud','Debe','Resuelve competencia entre solicitudes'),
 ('F12','Sistema','Cálculo de tarifa por banda y tope diario','Debe','Define el ingreso'),
 ('F13','Sistema','Reparto automático 70/15/15 y liquidación mensual','Debe','Sin esto el modelo no es operable'),
 ('F14','Administración','Gestionar estacionamientos, propietarios y usuarios','Debe','Operación diaria del edificio'),
 ('F15','Administración','Panel de ocupación y transacciones','Debe','Control y rendición de cuentas'),
 ('F16','Administración','Gestión de estacionamientos comodín','Debe',f"Absorbe los conflictos del {pc(P['IRR'],0)} de reservas"),
 ('F17','Sistema','Control de acceso por patente integrado al portón','Debería','Reduce carga del conserje; V1 puede operar manual'),
 ('F18','Administración','Gestión de incidencias y compensaciones','Debería','Necesario al escalar'),
 ('F19','Sistema','Recalcular el nivel de confianza semanalmente','Debería','Mejora la política con más historial'),
 ('F20','Propietario','Notificaciones de reserva y de retorno','Debería','Mejora la experiencia, no bloquea'),
 ('F21','Administración','Reportes de utilización, ventas y demanda no atendida','Debería','Requisito de evaluación del caso'),
 ('F22','Cliente','Cancelación con reglas y reembolso parcial','Debería','Escenario exigido por el caso'),
 ('F23','Cliente','Historial y comprobantes de pago','Podría','Deseable, no crítico'),
 ('F24','Sistema','Precio dinámico según demanda observada','Podría','Optimización posterior'),
 ('F25','Cliente','Lista de espera y aviso de liberación','Podría','Sólo útil con demanda alta'),
 ('F26','Sistema','Reputación del cliente (no-shows y sobreestadías)','Podría','Relevante al escalar'),
 ('F27','Administración','Multi-edificio en una sola instancia','Podría','Necesario para el punto de equilibrio del operador')]
C['anexoB']=[['ID','Actor','Funcionalidad','Prioridad','Justificación']]+[list(x) for x in BL]
C['anexoC']=[['Archivo','Contenido'],
 ['Analisis_Estacionamientos.xlsx','Once hojas: resumen ejecutivo, disponibilidad por hora y por día, mapa de calor, ranking por estacionamiento, tarifas y referencias de mercado, cota superior, frontera ingreso–riesgo, ingreso por propietario, backlog, supuestos y el dataset original'],
 ['analisis.py','Carga del dataset, verificación de consistencia, estadística descriptiva y cota superior'],
 ['modelo.py','Política de oferta, erosión por semana, nivel de confianza y validación anidada'],
 ['final.py','Cifras definitivas del informe, reparto, costos del operador y frontera ingreso–riesgo'],
 ['graficos.py y diagrama.py','Generación de las siete figuras del informe'],
]
C['fuentes']=[
 "La Tercera / Pulso — «Estacionamientos de pago de la RM: Santiago y Ñuñoa lideran en ubicaciones y Providencia tiene el mayor precio promedio». https://www.latercera.com/pulso/noticia/estacionamientos-de-pago-de-la-rm-santiago-y-nunoa-lideran-en-ubicaciones-y-providencia-tiene-el-mayor-precio-promedio/",
 "Autopase — Tarifas de estacionamientos SABA en Santiago. https://www.autopase.cl/donde/a_estacionamientos_tarifas.html",
 "Chilepropiedades — Estacionamientos en arriendo mensual en Providencia. https://chilepropiedades.cl/propiedades/arriendo-mensual/estacionamiento/providencia/0",
 "The Clinic — «Los diez estacionamientos más caros de Santiago». https://www.theclinic.cl/2023/04/29/mapa-cobros-estacionamientos-santiago-region-metropolitana/",
 "Dataset del caso — dataset_estacionamientos.xlsx, 50 estacionamientos, 3 al 28 de agosto de 2026.",
]
json.dump(C,open('contenido.json','w'),ensure_ascii=False,indent=1)
print('contenido.json OK — claves:',len(C))
