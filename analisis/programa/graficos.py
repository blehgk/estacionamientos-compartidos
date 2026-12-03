# -*- coding: utf-8 -*-
import numpy as np, pandas as pd, json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

BLUE,ORANGE,AQUA,RED,GREY='#2a78d6','#eb6834','#1baf7a','#e34948','#52514e'
RAMP=['#cde2fb','#9ec5f4','#6da7ec','#3987e5','#256abf','#184f95','#0d366b']
CM=LinearSegmentedColormap.from_list('blues',['#f7fafd']+RAMP)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.edgecolor':'#d5d4cf',
 'axes.linewidth':.8,'axes.labelcolor':'#0b0b0b','text.color':'#0b0b0b','xtick.color':GREY,
 'ytick.color':GREY,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':170,
 'savefig.dpi':170,'savefig.bbox':'tight','axes.grid':True,'grid.color':'#ebeae5',
 'grid.linewidth':.7,'axes.axisbelow':True})
F=json.load(open('out/final.json')); pct=lambda x,_=None:f'{x*100:.0f}%'
pct1=lambda x,_=None:f'{x*100:.1f}%'.replace('.',',')
clp=lambda x,_=None:('$%.1fM'%(x/1e6)).replace('.',',') if x>=1e6 else ('$%dk'%(x/1e3))
th=pd.read_csv('out/disponibilidad_hora.csv'); td=pd.read_csv('out/disponibilidad_dia.csv')
ti=pd.read_csv('out/niveles_estacionamiento.csv'); tf=pd.read_csv('out/frontera_ingreso_riesgo.csv')
heat=np.load('out/heat.npy'); B=list(th.Bloque)

# --- 1. disponibilidad por bloque horario ---
fig,ax=plt.subplots(figsize=(8.4,3.5)); x=np.arange(len(B))
a,b=B.index('08:30'),B.index('18:00')
ax.axvspan(a-.5,b+.5,color=BLUE,alpha=.06,zorder=0)
ax.fill_between(x,th.Disponibilidad,color=BLUE,alpha=.16,zorder=1)
ax.plot(x,th.Disponibilidad,color=BLUE,lw=2,zorder=3,solid_capstyle='round')
mi=int(th.Disponibilidad.idxmax())
ax.plot([mi],[th.Disponibilidad[mi]],'o',ms=8,color=BLUE,mec='#fcfcfb',mew=2,zorder=4)
ax.annotate(f'máx {B[mi]} · {th.Disponibilidad[mi]:.0%}',(mi,th.Disponibilidad[mi]),
  xytext=(6,10),textcoords='offset points',fontsize=8.5,fontweight='bold',color=BLUE)
ax.annotate('ventana 08:30–18:00\n90% de la capacidad ociosa',((a+b)/2,.12),ha='center',
  fontsize=8.5,color='#1c5cab',fontweight='bold')
ax.set_xticks(x[::2]); ax.set_xticklabels(B[::2],rotation=90,fontsize=7.5)
ax.yaxis.set_major_formatter(FuncFormatter(pct)); ax.set_ylim(0,.92); ax.set_xlim(-.5,len(B)-.5)
ax.set_ylabel('Estacionamientos disponibles'); ax.set_xlabel('Bloque de 30 minutos')
ax.set_title('Disponibilidad promedio por bloque horario — 50 estacionamientos, 4 semanas',
  fontsize=10.5,fontweight='bold',pad=10,loc='left')
fig.savefig('fig/fig1_disponibilidad_hora.png'); plt.close()

# --- 2. por dia de la semana ---
fig,ax=plt.subplots(figsize=(5.2,3.1)); x=np.arange(5)
bars=ax.bar(x,td.Disponibilidad,width=.62,color=BLUE,zorder=2)
bars[int(td.Disponibilidad.idxmin())].set_color('#9ec5f4')
for i,v in enumerate(td.Disponibilidad): ax.text(i,v+.012,f'{v:.1%}',ha='center',fontsize=8.5,fontweight='bold')
ax.set_xticks(x); ax.set_xticklabels([d[:3] for d in td['Día']])
ax.yaxis.set_major_formatter(FuncFormatter(pct)); ax.set_ylim(0,.52)
ax.set_ylabel('Disponibilidad promedio')
ax.set_title('Disponibilidad por día de la semana',fontsize=10.5,fontweight='bold',pad=10,loc='left')
fig.savefig('fig/fig2_disponibilidad_dia.png'); plt.close()

# --- 3. heatmap ---
fig,ax=plt.subplots(figsize=(8.4,2.5))
im=ax.imshow(heat,aspect='auto',cmap=CM,vmin=0,vmax=1)
ax.set_yticks(range(5)); ax.set_yticklabels([d[:3] for d in td['Día']])
ax.set_xticks(range(0,len(B),2)); ax.set_xticklabels(B[::2],rotation=90,fontsize=7.5)
ax.grid(False)
cb=fig.colorbar(im,ax=ax,pad=.015,fraction=.03); cb.set_label('Disponibilidad',fontsize=8.5)
cb.ax.yaxis.set_major_formatter(FuncFormatter(pct)); cb.outline.set_visible(False)
ax.set_title('Mapa de calor: disponibilidad por día y bloque horario',fontsize=10.5,fontweight='bold',pad=10,loc='left')
fig.savefig('fig/fig3_heatmap.png'); plt.close()

# --- 4. ranking por estacionamiento + nivel ---
ti=ti.sort_values('Disponibilidad_historica',ascending=True)
COL={'Confiable':BLUE,'En observación':ORANGE,'Sin oferta':'#c3c2b7'}
fig,ax=plt.subplots(figsize=(8.4,5.4)); y=np.arange(len(ti))
ax.barh(y,ti.Disponibilidad_historica,color=[COL[n] for n in ti.Nivel],height=.72,zorder=2)
ax.set_yticks(y); ax.set_yticklabels(ti.Estacionamiento,fontsize=6.8)
ax.xaxis.set_major_formatter(FuncFormatter(pct)); ax.set_xlim(0,.68)
ax.axvline(F['ociosidad'],color=GREY,lw=1.2,ls='--',zorder=3)
ax.text(F['ociosidad']+.006,1,'promedio '+f'{F["ociosidad"]:.1%}'.replace('.',','),fontsize=8,color=GREY,rotation=90,va='bottom')
ax.set_xlabel('Proporción del tiempo disponible (4 semanas)')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(facecolor=COL[k],label=f'{k} ({int((ti.Nivel==k).sum())})') for k in ['Confiable','En observación','Sin oferta']],
  frameon=False,fontsize=8.5,loc='lower right',title='Nivel asignado por la política',title_fontsize=8.5)
ax.set_title('Disponibilidad y clasificación de riesgo por estacionamiento',fontsize=10.5,fontweight='bold',pad=10,loc='left')
fig.savefig('fig/fig4_ranking_estacionamientos.png'); plt.close()

# --- 5. cascada de ingresos ---
P=F['politica']
lab=['Cota superior\nteórica','Ofrecido por\nla política','Vendido\n(demanda 60%)','Propietarios\n(70%)']
val=[F['Imax']['mes'],P['ingreso_potencial_mes'],P['ingreso_esperado_mes'],F['reparto_mes']['Propietarios']]
col=['#cde2fb','#86b6ef','#2a78d6','#184f95']
fig,ax=plt.subplots(figsize=(6.6,3.4)); x=np.arange(4)
ax.bar(x,val,width=.6,color=col,zorder=2)
for i,v in enumerate(val):
    ax.text(i,v+F['Imax']['mes']*.02,f"${v/1e6:.2f}M".replace('.',','),ha='center',fontsize=9,fontweight='bold')
    if i: ax.text(i,v/2,f'−{(1-v/val[i-1]):.0%}',ha='center',fontsize=8.5,color='#fcfcfb',fontweight='bold')
ax.set_xticks(x); ax.set_xticklabels(lab,fontsize=8.5)
ax.yaxis.set_major_formatter(FuncFormatter(clp)); ax.set_ylim(0,F['Imax']['mes']*1.14)
ax.set_ylabel('Ingreso mensual (CLP)')
ax.set_title('De la cota superior al ingreso del propietario',fontsize=10.5,fontweight='bold',pad=10,loc='left')
fig.savefig('fig/fig5_cascada_ingresos.png'); plt.close()

# --- 6. frontera ingreso-riesgo ---
fig,ax=plt.subplots(figsize=(6.6,3.8))
ax.scatter(tf.ingreso_esperado_mes,tf.IRR,s=34,color='#9ec5f4',ec='#fcfcfb',lw=.7,zorder=2,label='Variantes evaluadas')
sel=tf[(tf.margen_inicio_h==1.0)&(tf.margen_fin_h==1.0)&(tf.duracion_max_h==2.0)]
ax.scatter(sel.ingreso_esperado_mes,sel.IRR,s=145,color=ORANGE,ec='#fcfcfb',lw=2,zorder=4,label='Política recomendada')
ax.annotate('margen ±1 h,\nreserva máx. 2 h',(float(sel.ingreso_esperado_mes.iloc[0]),float(sel.IRR.iloc[0])),
  xytext=(-14,-38),textcoords='offset points',fontsize=8.5,fontweight='bold',color='#c4471c',ha='right')
ax.axhline(.15,color=RED,lw=1.1,ls='--',zorder=1)
ax.text(tf.ingreso_esperado_mes.max(),.1565,'umbral de tolerancia supuesto (15%)',fontsize=8,color=RED,ha='right')
ax.xaxis.set_major_formatter(FuncFormatter(clp)); ax.yaxis.set_major_formatter(FuncFormatter(pct))
ax.set_xlabel('Ingreso esperado mensual'); ax.set_ylabel('Riesgo: reservas con retorno del propietario')
ax.legend(frameon=False,fontsize=8.5,loc='upper left')
ax.set_title('Frontera ingreso–riesgo: 48 configuraciones de política',fontsize=10.5,fontweight='bold',pad=10,loc='left')
fig.savefig('fig/fig6_frontera_ingreso_riesgo.png'); plt.close()
print('OK'); import os
for f_ in sorted(os.listdir('fig')): print(' ',f_,f"{os.path.getsize('fig/'+f_)/1024:.0f} KB")
