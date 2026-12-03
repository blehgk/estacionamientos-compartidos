# -*- coding: utf-8 -*-
import pandas as pd, numpy as np, json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, ScatterChart, Reference, Series
from openpyxl.formatting.rule import ColorScaleRule

F=json.load(open('out/final.json')); P=F['politica']
NAV,LIGHT,MID='184F95','EEF4FB','D3E4F9'
H=Font(bold=True,color='FFFFFF',size=10); HF=PatternFill('solid',fgColor=NAV)
T=Font(bold=True,size=13,color=NAV); SUB=Font(bold=True,size=10,color=NAV)
thin=Side(style='thin',color='D5D4CF'); BOX=Border(thin,thin,thin,thin)
wb=Workbook(); wb.remove(wb.active)
M='#,##0'; CLP='"$"#,##0'; PC='0.0%'

def sheet(name,title):
    ws=wb.create_sheet(name); ws['A1']=title; ws['A1'].font=T; ws.sheet_view.showGridLines=False
    ws.freeze_panes='A4'; return ws
def table(ws,df,r0,c0=1,fmts=None,width=None):
    for j,col in enumerate(df.columns):
        c=ws.cell(r0,c0+j,col); c.font=H; c.fill=HF; c.alignment=Alignment(horizontal='center',wrap_text=True); c.border=BOX
    for i,(_,row) in enumerate(df.iterrows()):
        for j,col in enumerate(df.columns):
            v=row[col]; c=ws.cell(r0+1+i,c0+j, v.item() if hasattr(v,'item') else v); c.border=BOX
            if fmts and col in fmts: c.number_format=fmts[col]
    for j,col in enumerate(df.columns):
        ws.column_dimensions[get_column_letter(c0+j)].width=(width or {}).get(col, max(11,min(24,len(str(col))+3)))
    return r0+1+len(df)

# ---------------- 1 RESUMEN ----------------
ws=sheet('Resumen','Estacionamientos compartidos — resumen ejecutivo')
ws['A2']='Caso HEI ICIF · 50 estacionamientos · 3 al 28 de agosto de 2026 (L–V, 06:00–23:30, bloques de 30 min)'
ws['A2'].font=Font(italic=True,size=9,color='52514E')
blocks=[('CAPACIDAD OCIOSA',[
  ('Bloques observados (50 estac. × 720 bloques)',F['horas_capacidad']*2,M),
  ('Horas de capacidad total',F['horas_capacidad'],M),
  ('Horas desocupadas (propietario ausente)',F['horas_ociosas'],M),
  ('Ociosidad global',F['ociosidad'],PC),
  ('Disponibilidad en ventana 08:30–18:00',F['oficina']['disp'],PC),
  ('Ociosidad concentrada en esa ventana',F['oficina']['share'],PC),
  ('Disponibilidad fuera de esa ventana',F['fuera_oficina'],PC),
  ('Estacionamientos libres en simultáneo (promedio)',F['oficina']['libres_prom'],'0.0'),
  ('Estacionamientos libres en simultáneo (mínimo)',F['oficina']['libres_min'],M)]),
 ('COTA SUPERIOR TEÓRICA (Imax)',[
  ('Por día',F['Imax']['dia'],CLP),('Por semana',F['Imax']['semana'],CLP),
  ('Cuatro semanas observadas',F['Imax']['cuatro_sem'],CLP),('Mes típico (22 días hábiles)',F['Imax']['mes'],CLP)]),
 ('POLÍTICA DE OFERTA RECOMENDADA',[
  ('Estacionamientos habilitados (nivel Confiable)',P['confiables'],M),
  ('Horas ofrecidas por mes',P['horas_mes'],M),
  ('Ociosidad efectivamente capturada',P['pct_ociosidad_capturada'],PC),
  ('Ingreso potencial mensual (100% vendido)',P['ingreso_potencial_mes'],CLP),
  ('Ingreso esperado mensual (demanda 60%)',P['ingreso_esperado_mes'],CLP),
  ('Riesgo: reservas con retorno del propietario',P['IRR'],PC),
  ('Estacionamientos de visita comodín necesarios',P['comodin_max'],M)]),
 ('DISTRIBUCIÓN DEL INGRESO MENSUAL',[
  ('Propietarios (70%)',F['reparto_mes']['Propietarios'],CLP),
  ('Administración del edificio (15%)',F['reparto_mes']['Administración'],CLP),
  ('Plataforma / operador (15%)',F['reparto_mes']['Plataforma'],CLP),
  ('Ingreso mediano por propietario activo',F['prop']['med'],CLP),
  ('Propietarios que generan ingreso',F['prop']['n'],M),
  ('Costo operacional de la plataforma',F['costo_total_mes'],CLP),
  ('Margen de la plataforma (un edificio)',F['margen_plataforma_mes'],CLP)])]
r=4
for tit,rows in blocks:
    ws.cell(r,1,tit).font=SUB; ws.cell(r,1).fill=PatternFill('solid',fgColor=MID)
    ws.cell(r,2).fill=PatternFill('solid',fgColor=MID); r+=1
    for lab,val,fm in rows:
        ws.cell(r,1,lab).border=BOX
        c=ws.cell(r,2,float(val) if not isinstance(val,str) else val); c.number_format=fm; c.border=BOX
        c.font=Font(bold=True); r+=1
    r+=1
ws.column_dimensions['A'].width=52; ws.column_dimensions['B'].width=17

# ---------------- 2 DISPONIBILIDAD POR HORA ----------------
th=pd.read_csv('out/disponibilidad_hora.csv')
ws=sheet('Disp por hora','Disponibilidad promedio por bloque horario')
end=table(ws,th,4,fmts={'Disponibilidad':PC,'Precio_bloque':CLP,'Estac_libres_prom':'0.0'},
          width={'Bloque':10,'Disponibilidad':15,'Banda':15,'Precio_bloque':14,'Estac_libres_prom':18})
ch=LineChart(); ch.title='Disponibilidad promedio por bloque de 30 minutos'; ch.height=8.5; ch.width=21
ch.y_axis.numFmt='0%'; ch.y_axis.title='Disponibilidad'; ch.x_axis.title='Bloque'
ch.add_data(Reference(ws,min_col=2,min_row=4,max_row=end),titles_from_data=True)
ch.set_categories(Reference(ws,min_col=1,min_row=5,max_row=end))
ch.series[0].graphicalProperties.line.solidFill='2A78D6'; ch.series[0].graphicalProperties.line.width=24000
ch.series[0].smooth=False; ws.add_chart(ch,'H4')

# ---------------- 3 DÍA Y MAPA DE CALOR ----------------
td=pd.read_csv('out/disponibilidad_dia.csv')
ws=sheet('Disp por día','Disponibilidad por día de la semana y mapa de calor')
end=table(ws,td,4,fmts={'Disponibilidad':PC,'Horas_ociosas_promedio_dia':'#,##0.0'},
          width={'Día':13,'Disponibilidad':15,'Horas_ociosas_promedio_dia':26})
ch=BarChart(); ch.type='col'; ch.title='Disponibilidad por día'; ch.height=7.5; ch.width=11
ch.y_axis.numFmt='0%'; ch.legend=None
ch.add_data(Reference(ws,min_col=2,min_row=4,max_row=end),titles_from_data=True)
ch.set_categories(Reference(ws,min_col=1,min_row=5,max_row=end))
ch.series[0].graphicalProperties.solidFill='2A78D6'; ws.add_chart(ch,'F4')
hm=pd.read_csv('out/heatmap.csv',index_col=0)
r0=end+3; ws.cell(r0,1,'Mapa de calor — disponibilidad por día y bloque').font=SUB
ws.cell(r0+1,1,'Día')
for j,col in enumerate(hm.columns):
    c=ws.cell(r0+1,2+j,col); c.font=Font(bold=True,size=8); c.alignment=Alignment(textRotation=90,horizontal='center')
    ws.column_dimensions[get_column_letter(2+j)].width=5.4
for i,(ix,row) in enumerate(hm.iterrows()):
    ws.cell(r0+2+i,1,ix).font=Font(bold=True)
    for j,v in enumerate(row):
        c=ws.cell(r0+2+i,2+j,float(v)); c.number_format='0%'; c.font=Font(size=7); c.alignment=Alignment(horizontal='center')
rng=f'B{r0+2}:{get_column_letter(1+len(hm.columns))}{r0+1+len(hm)}'
ws.conditional_formatting.add(rng,ColorScaleRule(start_type='num',start_value=0,start_color='FFFFFF',
    mid_type='num',mid_value=0.5,mid_color='9EC5F4',end_type='num',end_value=1,end_color='0D366B'))

# ---------------- 4 POR ESTACIONAMIENTO ----------------
ti=pd.read_csv('out/niveles_estacionamiento.csv').sort_values('Disponibilidad_historica',ascending=False)
ws=sheet('Por estacionamiento','Disponibilidad y nivel de riesgo por estacionamiento')
ws['A2']='IRR individual = proporción de reservas simuladas en que el propietario regresó durante la reserva (validación fuera de muestra)'
ws['A2'].font=Font(italic=True,size=9,color='52514E')
end=table(ws,ti,4,fmts={'Disponibilidad_historica':PC,'IRR_individual':PC},
    width={'Estacionamiento':16,'Disponibilidad_historica':20,'Reservas_evaluadas':18,'Conflictos':12,'IRR_individual':15,'Nivel':16})
for i in range(5,end):
    n=ws.cell(i,6).value
    ws.cell(i,6).fill=PatternFill('solid',fgColor={'Confiable':'DCEAFA','En observación':'FDEAE0','Sin oferta':'F0EFEC'}[n])

# ---------------- 5 TARIFAS ----------------
ws=sheet('Tarifas','Política de cobro y referencias de mercado')
tar=pd.DataFrame([('Valle AM','06:00–07:59',600,1200,'Baja demanda; casi no hay oferta a esa hora'),
 ('Punta Oficina','08:00–17:59',900,1800,'Demanda de oficinas, comercio y servicios; concentra la ociosidad'),
 ('Valle PM','18:00–20:59',600,1200,'Demanda residual de comercio y gimnasios'),
 ('Nocturna','21:00–23:29',400,800,'Oferta mínima; precio de penetración')],
 columns=['Banda','Horario','Precio por bloque 30 min','Precio por hora','Justificación'])
end=table(ws,tar,4,fmts={'Precio por bloque 30 min':CLP,'Precio por hora':CLP},
  width={'Banda':16,'Horario':15,'Precio por bloque 30 min':16,'Precio por hora':14,'Justificación':62})
ws.cell(end+2,1,'Tope diario por vehículo').font=Font(bold=True)
c=ws.cell(end+2,2,9000); c.number_format=CLP; c.font=Font(bold=True)
ws.cell(end+3,1,'Reserva mínima / máxima').font=Font(bold=True); ws.cell(end+3,2,'1 h / 2 h')
r=end+5; ws.cell(r,1,'REFERENCIAS DE MERCADO (Santiago, 2023–2026)').font=SUB
mk=pd.DataFrame([('Providencia — promedio recintos pagados','$54/min','$3.240','La Tercera / Pulso'),
 ('Providencia — SABA (Lyon, Guardia Vieja, P. de Valdivia)','$57/min','$3.420','Autopase / SABA'),
 ('Santiago Centro — promedio','$46/min','$2.760','La Tercera / Pulso'),
 ('Las Condes — promedio','$48/min','$2.880','La Tercera / Pulso'),
 ('Tope diurno SABA (07:30–19:30)','—','$14.000','Autopase / SABA'),
 ('Arriendo mensual estacionamiento Providencia','—','$70.000–$78.000','Chilepropiedades'),
 ('TARIFA PROPUESTA — banda punta','$30/min','$1.800','Este estudio')],
 columns=['Referencia','Por minuto','Por hora / mes','Fuente'])
table(ws,mk,r+1,width={'Referencia':50,'Por minuto':13,'Por hora / mes':18,'Fuente':24})

# ---------------- 6 COTA SUPERIOR ----------------
ws=sheet('Cota superior','Cota superior de ingresos — Imax = Σi Σt Dit · pt')
ws['A2']='Supone que toda la disponibilidad puede ofrecerse y que toda hora ofrecida se vende. Es un techo aritmético, no una proyección.'
ws['A2'].font=Font(italic=True,size=9,color='52514E')
cs=pd.DataFrame([('Por día hábil promedio',F['Imax']['dia']),('Por semana',F['Imax']['semana']),
 ('Cuatro semanas observadas',F['Imax']['cuatro_sem']),('Mes típico (22 días hábiles)',F['Imax']['mes']),
 ('Año (12 meses típicos)',F['Imax']['mes']*12)],columns=['Período','Ingreso máximo teórico'])
end=table(ws,cs,4,fmts={'Ingreso máximo teórico':CLP},width={'Período':34,'Ingreso máximo teórico':24})
r=end+2; ws.cell(r,1,'DESCOMPOSICIÓN HASTA EL INGRESO REAL').font=SUB
casc=pd.DataFrame([('Cota superior teórica',F['Imax']['mes'],''),
 ('Ofrecido por la política de oferta',P['ingreso_potencial_mes'],'La política sólo ofrece bloques con alta probabilidad de seguir libres'),
 ('Vendido con demanda del 60%',P['ingreso_esperado_mes'],'No toda hora ofrecida encuentra un cliente'),
 ('Ingreso de los propietarios (70%)',F['reparto_mes']['Propietarios'],'Después del reparto con administración y plataforma')],
 columns=['Etapa','Ingreso mensual','Por qué cae'])
table(ws,casc,r+1,fmts={'Ingreso mensual':CLP},width={'Etapa':34,'Ingreso mensual':16,'Por qué cae':66})

# ---------------- 7 SENSIBILIDAD / FRONTERA ----------------
tf=pd.read_csv('out/frontera_ingreso_riesgo.csv').sort_values('IRR')
ws=sheet('Frontera riesgo','Frontera ingreso–riesgo: 48 configuraciones de política')
ws['A2']='Cada fila es una variante de la política evaluada fuera de muestra (perfil con 3 semanas, evaluación en la semana excluida).'
ws['A2'].font=Font(italic=True,size=9,color='52514E')
end=table(ws,tf,4,fmts={'horas_mes':M,'ingreso_esperado_mes':CLP,'IRR':PC},
  width={'margen_inicio_h':16,'margen_fin_h':14,'duracion_max_h':16,'horas_mes':13,'ingreso_esperado_mes':20,'IRR':10,'comodin_max':14})
sc=ScatterChart(); sc.title='Ingreso esperado vs riesgo para el propietario'; sc.height=9; sc.width=15
sc.x_axis.title='Ingreso esperado mensual'; sc.y_axis.title='Riesgo (IRR)'; sc.y_axis.numFmt='0%'; sc.style=13; sc.legend=None
s=Series(Reference(ws,min_col=6,min_row=5,max_row=end),Reference(ws,min_col=5,min_row=5,max_row=end))
s.marker.symbol='circle'; s.marker.size=7; s.graphicalProperties.line.noFill=True
s.marker.graphicalProperties.solidFill='2A78D6'; sc.series.append(s); ws.add_chart(sc,'J4')
r=end+3; ws.cell(r,1,'SENSIBILIDAD A LA TASA DE DEMANDA (política recomendada)').font=SUB
ds=pd.DataFrame([(f'{int(float(k)*100)}% de lo ofrecido',float(v),float(v)*.70,float(v)*.15) for k,v in F['demanda_sens'].items()],
  columns=['Tasa de demanda','Ingreso mensual','Propietarios (70%)','Cada uno: admin y plataforma (15%)'])
table(ws,ds,r+1,fmts={'Ingreso mensual':CLP,'Propietarios (70%)':CLP,'Cada uno: admin y plataforma (15%)':CLP},
  width={'Tasa de demanda':22,'Ingreso mensual':17,'Propietarios (70%)':19,'Cada uno: admin y plataforma (15%)':30})

# ---------------- 8 INGRESO POR PROPIETARIO ----------------
tp=pd.read_csv('out/ingreso_propietario.csv')
ws=sheet('Ingreso propietario','Ingreso mensual estimado por propietario (política recomendada, demanda 60%)')
end=table(ws,tp,4,fmts={'Horas_ofrecidas_mes':'#,##0.0','Ingreso_bruto_mes':CLP,'Ingreso_propietario_mes':CLP},
  width={'Estacionamiento':16,'Horas_ofrecidas_mes':20,'Ingreso_bruto_mes':18,'Ingreso_propietario_mes':22})
r=end+2
for lab,v in [('Propietarios que generan ingreso',F['prop']['n']),('Promedio',F['prop']['prom']),('Mediana',F['prop']['med']),
  ('Percentil 25',F['prop']['p25']),('Percentil 75',F['prop']['p75']),('Máximo',F['prop']['max']),
  ('Referencia: arriendo mensual del sector','$70.000 – $78.000')]:
    ws.cell(r,1,lab).font=Font(bold=True)
    c=ws.cell(r,2,v if isinstance(v,str) else float(v))
    if not isinstance(v,str) and lab!='Propietarios que generan ingreso': c.number_format=CLP
    r+=1

# ---------------- 9 BACKLOG ----------------
ws=sheet('Backlog','Listado priorizado de funcionalidades — base para la segunda entrega')
BL=[('F01','Propietario','Registrar estacionamiento y vehículo habitual','Debe','Alta','Sin el catálogo no hay oferta'),
 ('F02','Propietario','Declarar patrón de disponibilidad recurrente (día y bloque)','Debe','Alta','Entrada principal del motor de oferta'),
 ('F03','Propietario','Bloquear o liberar el estacionamiento día a día','Debe','Media','Materializa la prioridad del propietario'),
 ('F04','Propietario','Botón "vuelvo ahora" con reubicación automática del cliente','Debe','Alta','Garantía sin la cual no hay adhesión'),
 ('F05','Propietario','Ver reservas vigentes e historial de ingresos','Debe','Media','Confianza y transparencia del reparto'),
 ('F06','Cliente','Buscar disponibilidad por fecha, hora y duración','Debe','Alta','Función central del lado demanda'),
 ('F07','Cliente','Reservar con pago al confirmar','Debe','Alta','Sin pago no hay ingreso'),
 ('F08','Cliente','Registrar patente del vehículo','Debe','Baja','Necesario para el control de acceso'),
 ('F09','Cliente','Iniciar y cerrar el uso; cobro de sobreestadía','Debe','Media','Cierra el ciclo y protege al propietario siguiente'),
 ('F10','Sistema','Motor de oferta: perfil histórico + erosión ±1 h + nivel de confianza','Debe','Alta','Es el núcleo del modelo de negocio'),
 ('F11','Sistema','Asignación de estacionamiento a la solicitud','Debe','Media','Resuelve competencia entre solicitudes'),
 ('F12','Sistema','Cálculo de tarifa por banda horaria y tope diario','Debe','Media','Define el ingreso'),
 ('F13','Sistema','Reparto automático 70 / 15 / 15 y liquidación mensual','Debe','Media','Sin esto el modelo no es operable'),
 ('F14','Administración','Gestionar estacionamientos, propietarios y usuarios','Debe','Media','Operación diaria del edificio'),
 ('F15','Administración','Panel de ocupación y transacciones','Debe','Media','Control y rendición de cuentas'),
 ('F16','Administración','Gestión de estacionamientos de visita comodín','Debe','Media','Absorbe los conflictos del 11% de reservas'),
 ('F17','Sistema','Control de acceso por patente (LPR) integrado al portón','Debería','Alta','Reduce carga del conserje; puede operar manual en V1'),
 ('F18','Administración','Gestión de incidencias y compensaciones','Debería','Media','Necesario al escalar'),
 ('F19','Sistema','Recalcular el nivel de confianza semanalmente','Debería','Media','Mejora la política con más historial'),
 ('F20','Propietario','Notificaciones push de reserva y de retorno','Debería','Baja','Mejora la experiencia, no bloquea'),
 ('F21','Administración','Reportes: utilización, horas vendidas, demanda no atendida','Debería','Media','Requisito de evaluación del caso'),
 ('F22','Cliente','Cancelación con reglas y reembolso parcial','Debería','Baja','Escenario exigido por el caso'),
 ('F23','Cliente','Historial y comprobantes de pago','Podría','Baja','Deseable, no crítico'),
 ('F24','Sistema','Precio dinámico según demanda observada','Podría','Alta','Optimización posterior'),
 ('F25','Cliente','Lista de espera y notificación de liberación','Podría','Media','Sólo útil con demanda alta'),
 ('F26','Sistema','Reputación del cliente (no-shows y sobreestadías)','Podría','Media','Relevante al escalar'),
 ('F27','Administración','Multi-edificio en una sola instancia','Podría','Alta','Necesario para el punto de equilibrio del operador')]
bl=pd.DataFrame(BL,columns=['ID','Actor','Funcionalidad','Prioridad','Complejidad','Justificación'])
end=table(ws,bl,4,width={'ID':7,'Actor':17,'Funcionalidad':60,'Prioridad':12,'Complejidad':13,'Justificación':56})
for i in range(5,end):
    ws.cell(i,4).fill=PatternFill('solid',fgColor={'Debe':'DCEAFA','Debería':'FDEAE0','Podría':'F0EFEC'}[ws.cell(i,4).value])
    ws.cell(i,3).alignment=Alignment(wrap_text=True,vertical='top'); ws.cell(i,6).alignment=Alignment(wrap_text=True,vertical='top')

# ---------------- 10 SUPUESTOS ----------------
ws=sheet('Supuestos','Supuestos y limitaciones del análisis')
sp=pd.DataFrame([
 ('Convención del dataset','1 = disponible (propietario ausente), 0 = ocupado','Verificado: la media global del dataset es 42,47%, coincide con la ociosidad reportada en el caso'),
 ('Ventana observada','L–V, 06:00–23:30','El dataset no contiene sábados, domingos ni horario nocturno; el negocio se dimensiona sólo sobre días hábiles'),
 ('Mes típico','22 días hábiles','Escalamiento de las 4 semanas observadas (20 días)'),
 ('Tarifa','$900 por bloque de 30 min en banda punta','44% bajo el promedio de recintos pagados de Providencia ($3.240/h); sin costo de estructura ni personal dedicado'),
 ('Tasa de demanda','60% de las horas ofrecidas se venden','Supuesto; no hay datos de demanda en el dataset. Se reporta sensibilidad entre 40% y 80%'),
 ('Reparto','70% propietario / 15% administración / 15% plataforma','Definido por el equipo; se verifica que el 15% de la plataforma cubra sus costos'),
 ('Costo de pasarela de pago','2,5% del monto bruto','Rango habitual de Transbank/Webpay en Chile'),
 ('Inversión de desarrollo','$6.000.000 – $9.000.000','Estimación para un MVP; no proviene del dataset'),
 ('LIMITACIÓN — sólo 4 semanas','Cada celda (estacionamiento, día, bloque) tiene 4 observaciones','La probabilidad histórica sólo puede tomar los valores 0; 0,25; 0,5; 0,75; 1. El umbral de 85% equivale en la práctica a exigir 4 de 4'),
 ('LIMITACIÓN — riesgo dentro de muestra','Ajustar y evaluar la política con las mismas 4 semanas da riesgo 0 por construcción','Todos los indicadores de riesgo de este informe se calculan fuera de muestra: el perfil se estima con 3 semanas y se evalúa en la semana excluida'),
 ('LIMITACIÓN — scoring con poco historial','El nivel de confianza se calibra con 1–2 semanas','Reduce el riesgo de 14,8% a 11,2%. Con más historial debería mejorar, pero no puede demostrarse con este dataset'),
 ('LIMITACIÓN — sin datos de demanda','No hay información de solicitudes ni de ocupación de recintos vecinos','La demanda se infiere del precio de mercado y de la descripción del entorno en el caso')],
 columns=['Supuesto / limitación','Valor adoptado','Fundamento'])
table(ws,sp,4,width={'Supuesto / limitación':32,'Valor adoptado':46,'Fundamento':82})
for i in range(5,5+len(sp)):
    for j in (1,2,3): ws.cell(i,j).alignment=Alignment(wrap_text=True,vertical='top')

# ---------------- 11 DATOS ----------------
raw=pd.read_excel('/root/.claude/uploads/42c1c7e0-a43a-5681-a902-feec75c94b00/a1b480c9-dataset_estacionamientos.xlsx',sheet_name='Disponibilidad')
ws=wb.create_sheet('Datos originales'); ws.sheet_view.showGridLines=False
for j,c in enumerate(raw.columns):
    cc=ws.cell(1,1+j,c); cc.font=H; cc.fill=HF; cc.border=BOX
for i,(_,row) in enumerate(raw.iterrows()):
    for j,c in enumerate(raw.columns):
        v=row[c]; ws.cell(2+i,1+j, v if not hasattr(v,'item') else v.item())
ws.freeze_panes='E2'; ws.column_dimensions['A'].width=19
wb.save('Analisis_Estacionamientos.xlsx'); print('OK', len(wb.sheetnames),'hojas:',wb.sheetnames)
