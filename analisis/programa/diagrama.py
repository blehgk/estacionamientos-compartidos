# -*- coding: utf-8 -*-
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
BLUE,ORANGE,DARK,RED='#2a78d6','#eb6834','#184f95','#e34948'
plt.rcParams.update({'font.family':'DejaVu Sans','figure.dpi':170,'savefig.dpi':170,'savefig.bbox':'tight'})
fig,ax=plt.subplots(figsize=(12.4,5.4)); ax.set_xlim(0,196); ax.set_ylim(-13,64); ax.axis('off')
C={1:39,2:73,3:107,4:141,5:175}; W=31; H=12
def box(c,y,t,col,fc,fs=7.7,w=W):
    x=C[c]-w/2
    ax.add_patch(FancyBboxPatch((x,y),w,H,boxstyle='round,pad=0.45,rounding_size=1.5',fc=fc,ec=col,lw=1.6,zorder=3))
    ax.text(C[c],y+H/2,t,ha='center',va='center',fontsize=fs,fontweight='bold',zorder=4,linespacing=1.4)
def arr(x1,y1,x2,y2,col=DARK,lab=None,lx=0,ly=0,rad=0):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle='-|>',mutation_scale=13,color=col,
        lw=1.5,connectionstyle=f'arc3,rad={rad}',zorder=2,shrinkA=2,shrinkB=2))
    if lab: ax.text((x1+x2)/2+lx,(y1+y2)/2+ly,lab,fontsize=7.3,color='#52514e',ha='center',va='center',
        bbox=dict(fc='#fcfcfb',ec='none',pad=1.8,boxstyle='round'),zorder=5)
for y0,h,n,col in [(46,H,'PROPIETARIO',BLUE),(24,H,'PLATAFORMA',DARK),(2,H,'CLIENTE\nEXTERNO',ORANGE)]:
    ax.add_patch(plt.Rectangle((22,y0-2.5),172,h+5,fc=col,alpha=.035,ec='none',zorder=0))
    ax.text(19,y0+h/2,n,fontsize=7.9,color=col,fontweight='bold',ha='right',va='center',linespacing=1.4)
box(1,46,'Registra estacionamiento\ny patrón de uso',BLUE,'#f2f7fd',7.5)
box(2,46,'Bloquea o libera\n(día a día o recurrente)',BLUE,'#f2f7fd',7.5)
box(4,46,'Recibe aviso de reserva\ny liquidación mensual',BLUE,'#f2f7fd',7.5)
box(1,24,'Historial de\ndisponibilidad\n(bloques de 30 min)',DARK,'#eef4fb',7.5)
box(2,24,'MOTOR DE OFERTA\nperfil + erosión ±1 h\n+ nivel de confianza',DARK,'#d3e4f9',7.5)
box(3,24,'Publica ventanas\nreservables\n(1 a 2 horas)',DARK,'#eef4fb',7.5)
box(4,24,'Cobra, reparte\n70 / 15 / 15\ny liquida',DARK,'#eef4fb',7.5)
box(3,2,'Busca y reserva\n(paga al confirmar)',ORANGE,'#fdf3ee',7.5)
box(4,2,'Acceso por patente\nen el portón',ORANGE,'#fdf3ee',7.5)
box(5,2,'Cierra el uso\n(o paga sobreestadía)',ORANGE,'#fdf3ee',7.5)
arr(C[1]+15.5,52,C[2]-15.5,52,BLUE)
arr(C[2]+15.5,52,C[4]-15.5,52,BLUE)
arr(C[1],46,C[1],36,BLUE,'patrón declarado',20,0)
arr(C[2],46,C[2],36,BLUE,'bloqueo = prioridad',22,0)
arr(C[1]+15.5,30,C[2]-15.5,30); arr(C[2]+15.5,30,C[3]-15.5,30); arr(C[3]+15.5,30,C[4]-15.5,30)
arr(C[3],24,C[3],14,DARK,'oferta visible',-18,0)
arr(C[3]+15.5,8,C[4]-15.5,8,ORANGE); arr(C[4]+15.5,8,C[5]-15.5,8,ORANGE)
arr(C[5],14,C[4]+12,24,ORANGE,rad=-.18)
ax.text(C[5]+1,19,'uso real y cobro final',fontsize=7.3,color='#52514e',ha='center',va='center',zorder=5)
arr(C[4]-4,36,C[4]-4,46,DARK,'liquidación',-15,0)
ax.text(108,62.5,'Flujo de la solución: de la disponibilidad al reparto del ingreso',ha='center',fontsize=11.5,fontweight='bold')
ax.add_patch(FancyBboxPatch((23,-11.6),170,6.6,boxstyle='round,pad=0.4,rounding_size=1.2',fc='#fdecea',ec=RED,lw=1.2,zorder=3))
ax.text(108,-8.3,'EXCEPCIÓN — el propietario vuelve antes de lo previsto\nEl sistema reubica al cliente en uno de los 3 estacionamientos de visita comodín,\n'
    'le acredita el tiempo no usado y compensa al propietario',ha='center',va='center',fontsize=7.3,color='#a3302f',zorder=4,linespacing=1.5)
fig.savefig('fig/fig7_flujo_sistema.png'); print('ok')
