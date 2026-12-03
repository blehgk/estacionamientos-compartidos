# -*- coding: utf-8 -*-
"""Cifras definitivas: politica validada fuera de muestra, sin contaminacion."""
import numpy as np, pandas as pd, json
exec(open('modelo.py').read().split('R={}')[0])

TASA=0.60; SPLIT={'Propietarios':.70,'Administración':.15,'Plataforma':.15}
F={}
# ---------------- descriptivo ----------------
F['ociosidad']=float(D.mean()); F['horas_ociosas']=float(D.sum()*.5); F['horas_capacidad']=float(D.size*.5)
i0,i1=BLOQUES.index('08:30'),BLOQUES.index('18:00')
F['oficina']={'disp':float(D[:,:,i0:i1+1,:].mean()),'share':float(D[:,:,i0:i1+1,:].sum()/D.sum()),
  'libres_prom':float(D[:,:,i0:i1+1,:].sum(axis=3).mean()),'libres_min':int(D[:,:,i0:i1+1,:].sum(axis=3).min())}
F['fuera_oficina']=float(np.delete(D,range(i0,i1+1),axis=2).mean())
dh=D.mean(axis=(0,1,3)); dd=D.mean(axis=(0,2,3)); de=D.mean(axis=(0,1,2))
F['pico']=(BLOQUES[int(dh.argmax())],float(dh.max()))
F['dia_max']=(DIAS[int(dd.argmax())],float(dd.max())); F['dia_min']=(DIAS[int(dd.argmin())],float(dd.min()))
F['disp_semana']=[float(x) for x in D.mean(axis=(1,2,3))]
F['estac_disp_min']=float(de.min()); F['estac_disp_max']=float(de.max())
# ---------------- cota superior ----------------
tot=float((D*p[None,None,:,None]).sum())
F['Imax']={'dia':tot/20,'semana':tot/4,'cuatro_sem':tot,'mes':tot/20*22}
# ---------------- politica: fold honesto (score sem1-2, perfil sem1-3, evalua sem4) ----------------
_,per_s,_=simular(ofertable([0]),[1])
irr_s=np.divide(per_s[:,1],np.maximum(per_s[:,0],1))
confiables=[i for i in range(NE) if per_s[i,0]>0 and irr_s[i]<=0.10]
ke=np.zeros(NE,bool); ke[confiables]=True
ofer=ofertable([0,1,2])&ke[None,None,:]
m,per,vend=simular(ofer,[3])
d5=20/5                                                  # 1 semana evaluada -> mes de 22 dias habiles
F['politica']=dict(confiables=len(confiables),
  horas_mes=m['horas']/5*22, bloques_semana=m['bloques'],
  pct_ociosidad_capturada=m['bloques']/int(D[3].sum()),
  pct_capacidad_total=m['bloques']/int(D[3].size),
  reservas_semana=m['reservas'], IRR=m['IRR'], conflictos_semana=m['conflictos'],
  horas_conflicto_mes=m['horas_conflicto']/5*22,
  comodin_max=m['simult_max'], comodin_p99=m['simult_p99'],
  ingreso_potencial_mes=m['ingreso_bruto']/5*22,
  ingreso_esperado_mes=m['ingreso_bruto']/5*22*TASA)
IE=F['politica']['ingreso_esperado_mes']
F['reparto_mes']={k:IE*v for k,v in SPLIT.items()}
F['reparto_anual']={k:IE*v*12 for k,v in SPLIT.items()}
# contraste: sin scoring, mismo fold
m2,_,_=simular(ofertable([0,1,2]),[3])
F['sin_scoring']=dict(IRR=m2['IRR'],ingreso_esperado_mes=m2['ingreso_bruto']/5*22*TASA,comodin_max=m2['simult_max'],
  horas_mes=m2['horas']/5*22)
# ---------------- ingreso por propietario ----------------
ing_e=(vend*p[None,:,None]).sum(axis=(0,1))/5*22*TASA
t_prop=pd.DataFrame({'Estacionamiento':E,'Disponibilidad_historica':de,
  'Horas_ofrecidas_mes':vend.sum(axis=(0,1))*.5/5*22,'Ingreso_bruto_mes':ing_e,
  'Ingreso_propietario_mes':ing_e*.70}).sort_values('Ingreso_bruto_mes',ascending=False)
a=t_prop[t_prop.Ingreso_bruto_mes>0]
F['prop']={'n':int(len(a)),'prom':float(a.Ingreso_propietario_mes.mean()),'med':float(a.Ingreso_propietario_mes.median()),
 'p25':float(a.Ingreso_propietario_mes.quantile(.25)),'p75':float(a.Ingreso_propietario_mes.quantile(.75)),
 'max':float(a.Ingreso_propietario_mes.max()),'min':float(a.Ingreso_propietario_mes.min())}
F['arriendo_mensual_mercado']=(70000,78000)
F['prop_vs_arriendo']=F['prop']['med']/74000
# ---------------- costos operador ----------------
C={'Pasarela de pago (2,5% del bruto)':IE*.025,'Hosting y servicios cloud':60000,
   'Mantención y soporte (10 h/mes)':150000,'Provisión de incidencias y compensaciones':IE*.02}
F['costos_mes']=C; F['costo_total_mes']=sum(C.values())
F['margen_plataforma_mes']=F['reparto_mes']['Plataforma']-F['costo_total_mes']
fijo=210000; varp=.045
F['edificios_breakeven']=fijo/(F['reparto_mes']['Plataforma']-IE*varp)
F['inversion_desarrollo']=(6_000_000,9_000_000)
F['payback_meses']=(F['inversion_desarrollo'][0]/F['margen_plataforma_mes'],F['inversion_desarrollo'][1]/F['margen_plataforma_mes'])
# admin: cuantos gastos comunes cubre
F['admin_anual']=F['reparto_mes']['Administración']*12
# ---------------- demanda ----------------
F['demanda_sens']={r:F['politica']['ingreso_potencial_mes']*r for r in (.4,.5,.6,.7,.8)}
# ---------------- frontera ingreso-riesgo ----------------
fr=[]
for mi in (0,1,2,3):
    for mf in (0,1,2,3):
        for Lm in (2,4,8):
            mm,_,_=simular(ofertable([0,1,2],mi,mf),[3],Lmax=Lm)
            fr.append(dict(margen_inicio_h=mi/2,margen_fin_h=mf/2,duracion_max_h=Lm/2,
              horas_mes=mm['horas']/5*22,ingreso_esperado_mes=mm['ingreso_bruto']/5*22*TASA,
              IRR=mm['IRR'],comodin_max=mm['simult_max']))
t_front=pd.DataFrame(fr)
# niveles por estacionamiento (score honesto)
_,per_a,_=simular(ofertable([0,1,2]),[3])
irr_a=np.divide(per_a[:,1],np.maximum(per_a[:,0],1))
t_irr=pd.DataFrame({'Estacionamiento':E,'Disponibilidad_historica':de,'Reservas_evaluadas':per_a[:,0].astype(int),
  'Conflictos':per_a[:,1].astype(int),'IRR_individual':irr_a,
  'Nivel':['Confiable' if i in confiables else ('Sin oferta' if per_a[i,0]==0 else 'En observación') for i in range(NE)]})
# tablas descriptivas
t_h=pd.DataFrame({'Bloque':BLOQUES,'Disponibilidad':dh,'Banda':[banda(h) for h in BLOQUES],
                  'Precio_bloque':p,'Estac_libres_prom':D.sum(axis=3).mean(axis=(0,1))})
t_d=pd.DataFrame({'Día':DIAS,'Disponibilidad':dd,'Horas_ociosas_promedio_dia':D.sum(axis=(2,3)).mean(axis=0)*.5})
heat=pd.DataFrame(D.mean(axis=(0,3)),index=DIAS,columns=BLOQUES)
for n,t,ix in [('disponibilidad_hora',t_h,False),('disponibilidad_dia',t_d,False),('heatmap',heat,True),
               ('frontera_ingreso_riesgo',t_front,False),('niveles_estacionamiento',t_irr,False),
               ('ingreso_propietario',t_prop,False)]:
    t.to_csv(f'out/{n}.csv',index=ix)
np.save('out/vend_final.npy',vend); np.save('out/heat.npy',D.mean(axis=(0,3)))
np.save('out/dh.npy',dh); np.save('out/precio.npy',p)
json.dump(F,open('out/final.json','w'),ensure_ascii=False,indent=1,default=str)
f=lambda x:f"${x:,.0f}".replace(',','.')
P=F['politica']
print(f"OCIOSIDAD {F['ociosidad']:.2%} = {F['horas_ociosas']:,.0f} h de {F['horas_capacidad']:,.0f}")
print(f"Oficina 08:30-18:00: {F['oficina']['disp']:.1%} libre, {F['oficina']['share']:.1%} de la ociosidad, {F['oficina']['libres_prom']:.1f} libres simult. (min {F['oficina']['libres_min']})")
print(f"Fuera: {F['fuera_oficina']:.1%} | pico {F['pico'][0]} {F['pico'][1]:.1%} | {F['dia_max'][0]} {F['dia_max'][1]:.1%} vs {F['dia_min'][0]} {F['dia_min'][1]:.1%}")
print(f"Rango por estac: {F['estac_disp_min']:.1%} - {F['estac_disp_max']:.1%}")
print(f"\nImax: dia {f(F['Imax']['dia'])} | semana {f(F['Imax']['semana'])} | 4sem {f(F['Imax']['cuatro_sem'])} | mes {f(F['Imax']['mes'])}")
print(f"\nPOLITICA (fold honesto, {P['confiables']} confiables)")
print(f"  {P['horas_mes']:,.0f} h/mes ofrecidas = {P['pct_ociosidad_capturada']:.1%} de la ociosidad / {P['pct_capacidad_total']:.1%} de la capacidad")
print(f"  potencial {f(P['ingreso_potencial_mes'])}/mes -> esperado 60% {f(P['ingreso_esperado_mes'])}/mes")
print(f"  IRR {P['IRR']:.1%} ({P['conflictos_semana']}/{P['reservas_semana']} reservas) | comodin max {P['comodin_max']} p99 {P['comodin_p99']:.0f} | {P['horas_conflicto_mes']:.0f} h/mes de solape")
print(f"  sin scoring: IRR {F['sin_scoring']['IRR']:.1%}, {f(F['sin_scoring']['ingreso_esperado_mes'])}/mes, comodin {F['sin_scoring']['comodin_max']}")
print(f"\nReparto/mes: "+" | ".join(f"{k} {f(v)}" for k,v in F['reparto_mes'].items()))
print(f"Propietario (n={F['prop']['n']}): med {f(F['prop']['med'])} | p25 {f(F['prop']['p25'])} | p75 {f(F['prop']['p75'])} | max {f(F['prop']['max'])} | vs arriendo mensual {F['prop_vs_arriendo']:.0%}")
print(f"Admin: {f(F['reparto_mes']['Administración'])}/mes = {f(F['admin_anual'])}/año")
print(f"Plataforma {f(F['reparto_mes']['Plataforma'])} - costos {f(F['costo_total_mes'])} = margen {f(F['margen_plataforma_mes'])}/mes")
print(f"Breakeven: {F['edificios_breakeven']:.1f} edificios | payback {F['payback_meses'][0]:.0f}-{F['payback_meses'][1]:.0f} meses")
print(f"Demanda: "+" | ".join(f"{int(r*100)}%={f(v)}" for r,v in F['demanda_sens'].items()))
print("\nNiveles:",t_irr.Nivel.value_counts().to_dict())
print("\nFRONTERA (mejores 8 por IRR):")
print(t_front.sort_values('IRR').head(8).to_string(index=False,float_format=lambda x:f'{x:,.3f}'))
