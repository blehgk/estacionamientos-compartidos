# -*- coding: utf-8 -*-
"""Politica de oferta con scoring de confiabilidad + validacion anidada."""
import numpy as np, pandas as pd, json
SRC='/root/.claude/uploads/42c1c7e0-a43a-5681-a902-feec75c94b00/a1b480c9-dataset_estacionamientos.xlsx'
df=pd.read_excel(SRC,sheet_name='Disponibilidad')
E=[c for c in df.columns if c.startswith('E')]; DIAS=['Lunes','Martes','Miércoles','Jueves','Viernes']
BLOQUES=sorted(df['Hora'].unique()); NB,NE,NS,ND=len(BLOQUES),len(E),4,5
df['bi']=df['Hora'].map({h:i for i,h in enumerate(BLOQUES)}); df['di']=df['Día'].map({d:i for i,d in enumerate(DIAS)})
D=np.zeros((NS,ND,NB,NE),dtype=np.int8)
for _,r in df.iterrows(): D[int(r['Semana'])-1,int(r['di']),int(r['bi']),:]=r[E].to_numpy()
def banda(h):
    m=int(h[:2])*60+int(h[3:])
    return 'Valle AM' if m<480 else 'Punta Oficina' if m<1080 else 'Valle PM' if m<1260 else 'Nocturna'
PRECIO={'Valle AM':600,'Punta Oficina':900,'Valle PM':600,'Nocturna':400}
p=np.array([PRECIO[banda(h)] for h in BLOQUES],float)

def erosion(m,a,b):
    o=m.copy()
    for k in range(1,a+1):
        s=np.zeros_like(m); s[:,k:,:]=m[:,:-k,:]; o&=s
    for k in range(1,b+1):
        s=np.zeros_like(m); s[:,:-k or None,:]=m[:,k:,:]; o&=s
    return o

def ofertable(weeks,m_ini=2,m_fin=2):
    o=np.ones((ND,NB,NE),bool)
    for w in weeks: o&=erosion(D[w].astype(bool),m_ini,m_fin)
    return o

def simular(ofer,weeks_test,Lmax=4,min_dur=2):
    """Trocea ventanas en reservas y mide conflicto contra la realidad de weeks_test."""
    vend=np.zeros((ND,NB,NE),bool); slots=[]
    for d in range(ND):
        for e in range(NE):
            col=ofer[d,:,e]; t=0
            while t<NB:
                if col[t]:
                    t0=t
                    while t<NB and col[t]: t+=1
                    s=t0
                    while s<t:
                        L=min(Lmax,t-s)
                        if L<min_dur: break
                        vend[d,s:s+L,e]=True; slots.append((d,e,s,L)); s+=L
                else: t+=1
    res=conf=0; per=np.zeros((NE,2)); cb=0; sim=[]
    for w in weeks_test:
        for (d,e,s,L) in slots:
            res+=1; per[e,0]+=1
            if (D[w,d,s:s+L,e]==0).any(): conf+=1; per[e,1]+=1
        cb+=int((D[w][vend]==0).sum()); sim.append(((D[w]==0)&vend).sum(axis=2).reshape(-1))
    nb=int(vend.sum())*len(weeks_test); s=np.concatenate(sim)
    return dict(bloques=nb,horas=nb*0.5,ingreso_bruto=float((vend*p[None,:,None]).sum())*len(weeks_test),
        reservas=res,conflictos=conf,IRR=conf/max(res,1),tasa_conf_bloq=cb/max(nb,1),
        horas_conflicto=cb*0.5,simult_max=int(s.max()),simult_p99=float(np.percentile(s,99)),
        activos=int((per[:,0]>0).sum())), per, vend

R={}
# --- A. politica sin scoring, validacion leave-one-week-out ---
acc={'bloques':0,'ing':0.0,'res':0,'conf':0,'cb':0,'h':0.0,'sm':0}
for wt in range(NS):
    m,_,_=simular(ofertable([w for w in range(NS) if w!=wt]),[wt])
    for a,b in [('bloques','bloques'),('res','reservas'),('conf','conflictos')]: acc[a]+=m[b]
    acc['ing']+=m['ingreso_bruto']; acc['h']+=m['horas']; acc['cb']+=m['horas_conflicto']; acc['sm']=max(acc['sm'],m['simult_max'])
R['P2_sin_scoring']=dict(horas_ofrecidas=acc['h'],ingreso_bruto_4sem=acc['ing'],reservas=acc['res'],
    IRR=acc['conf']/acc['res'],horas_conflicto=acc['cb'],simult_max=acc['sm'],
    pct_ociosidad=acc['bloques']/int(D.sum()),ingreso_esperado_mes=acc['ing']*0.60/20*22)

# --- B. con scoring, validacion ANIDADA (sem 1-2 puntuan, sem 3-4 evaluan) ---
_,per_score,_=simular(ofertable([0]),[1])                 # perfil sem1, conflictos observados sem2
irr_s=np.divide(per_score[:,1],np.maximum(per_score[:,0],1))
conf_ok=[i for i in range(NE) if per_score[i,0]>0 and irr_s[i]<=0.10]
sin_hist=[i for i in range(NE) if per_score[i,0]==0]
ofer=ofertable([0,1,2]); ke=np.zeros(NE,bool); ke[conf_ok]=True
m_nest,per_n,vend_n=simular(ofer&ke[None,None,:],[3])
R['P3_scoring_anidada']=dict(m_nest,estac_confiables=len(conf_ok),estac_sin_historial=len(sin_hist),
    pct_ociosidad=m_nest['bloques']/int(D[3].sum()),ingreso_esperado_mes=m_nest['ingreso_bruto']*0.60/5*22)
# mismo fold sin scoring, para comparar en igualdad de condiciones
m_ns,_,_=simular(ofer,[3])
R['P2_mismo_fold']=dict(m_ns,ingreso_esperado_mes=m_ns['ingreso_bruto']*0.60/5*22)

# --- C. politica recomendada aplicada a las 4 semanas (para cifras de negocio) ---
_,per_all,_=simular(ofertable([0,1,2]),[3])
irr_all=np.divide(per_all[:,1],np.maximum(per_all[:,0],1))
t_irr=pd.DataFrame({'Estacionamiento':E,'Disponibilidad_hist':D.mean(axis=(0,1,2)),
    'Reservas_evaluadas':per_all[:,0],'Conflictos':per_all[:,1],'IRR_individual':irr_all})
conf_final=[i for i in range(NE) if per_all[i,0]>0 and irr_all[i]<=0.10]
t_irr['Nivel']=np.where(t_irr.index.isin(conf_final),'Confiable',
              np.where(t_irr.Reservas_evaluadas==0,'Sin oferta','En observación'))
ke2=np.zeros(NE,bool); ke2[conf_final]=True
m_fin,per_f,vend_f=simular(ofertable([0,1,2])&ke2[None,None,:],[0,1,2,3])
ing_bruto_mes=m_fin['ingreso_bruto']/20*22*0.60
R['RECOMENDADA']=dict(m_fin,estac_confiables=len(conf_final),
    horas_ofrecidas_mes=m_fin['horas']/20*22,
    ingreso_potencial_mes=m_fin['ingreso_bruto']/20*22,
    ingreso_esperado_mes=ing_bruto_mes,
    pct_ociosidad_capturada=m_fin['bloques']/int(D.sum()))
R['reparto_mes']={'Propietarios':ing_bruto_mes*.70,'Administración':ing_bruto_mes*.15,'Plataforma':ing_bruto_mes*.15}
ing_e=(vend_f*p[None,:,None]).sum(axis=(0,1))*NS/20*22*0.60
t_prop=pd.DataFrame({'Estacionamiento':E,'Horas_ofrecidas_mes':vend_f.sum(axis=(0,1))*NS/2/20*22,
    'Ingreso_bruto_mes':ing_e,'Ingreso_propietario_mes':ing_e*0.70}).sort_values('Ingreso_bruto_mes',ascending=False)
a=t_prop[t_prop.Ingreso_bruto_mes>0]
R['prop']={'n':int(len(a)),'prom':float(a.Ingreso_propietario_mes.mean()),'med':float(a.Ingreso_propietario_mes.median()),
    'p25':float(a.Ingreso_propietario_mes.quantile(.25)),'p75':float(a.Ingreso_propietario_mes.quantile(.75)),'max':float(a.Ingreso_propietario_mes.max())}
# --- D. cota superior y demanda ---
R['Imax']={'dia':float((D*p[None,None,:,None]).sum()/20),'semana':float((D*p[None,None,:,None]).sum()/4),
    '4sem':float((D*p[None,None,:,None]).sum()),'mes':float((D*p[None,None,:,None]).sum()/20*22)}
R['demanda_sens']={r:R['RECOMENDADA']['ingreso_potencial_mes']*r for r in (0.4,0.5,0.6,0.7,0.8)}
# --- E. frontera ingreso-riesgo ---
front=[]
for mi in (0,1,2,3):
    for mf in (0,1,2,3):
        for Lm in (2,4,8):
            mm,_,_=simular(ofertable([0,1,2],mi,mf),[3],Lmax=Lm)
            front.append(dict(m_ini_h=mi/2,m_fin_h=mf/2,Lmax_h=Lm/2,IRR=mm['IRR'],
                ing_mes=mm['ingreso_bruto']*0.60/5*22,horas=mm['horas'],simult_max=mm['simult_max']))
t_front=pd.DataFrame(front)
for n,t in [('irr_por_estacionamiento',t_irr),('ingreso_propietario',t_prop),('frontera',t_front)]:
    t.to_csv(f'out/{n}.csv',index=False)
np.save('out/vend_final.npy',vend_f)
json.dump(R,open('out/modelo.json','w'),ensure_ascii=False,indent=1,default=str)
f=lambda x:f"${x:,.0f}".replace(',','.')
print("A) P2 sin scoring, leave-one-week-out:")
for k,v in R['P2_sin_scoring'].items(): print(f"   {k:24s} {v:,.3f}" if isinstance(v,float) else f"   {k:24s} {v:,}")
print(f"\nB) VALIDACION ANIDADA (scoring con sem1-2, evaluacion en sem4 -- sin contaminacion):")
print(f"   confiables {R['P3_scoring_anidada']['estac_confiables']}/50 | sin historial {R['P3_scoring_anidada']['estac_sin_historial']}")
print(f"   con scoring : IRR {m_nest['IRR']:.3f} | {m_nest['reservas']} reservas | {f(R['P3_scoring_anidada']['ingreso_esperado_mes'])}/mes | comodin max {m_nest['simult_max']}")
print(f"   sin scoring : IRR {m_ns['IRR']:.3f} | {m_ns['reservas']} reservas | {f(R['P2_mismo_fold']['ingreso_esperado_mes'])}/mes | comodin max {m_ns['simult_max']}")
print(f"   -> el scoring reduce el riesgo {(1-m_nest['IRR']/m_ns['IRR'])*100:.0f}% y el ingreso {(1-R['P3_scoring_anidada']['ingreso_esperado_mes']/R['P2_mismo_fold']['ingreso_esperado_mes'])*100:.0f}%")
print(f"\nC) RECOMENDADA: {len(conf_final)} confiables | {R['RECOMENDADA']['horas_ofrecidas_mes']:,.0f} h/mes ofrecidas ({R['RECOMENDADA']['pct_ociosidad_capturada']:.1%} de la ociosidad)")
print(f"   IRR {m_fin['IRR']:.3f} | comodin max {m_fin['simult_max']} p99 {m_fin['simult_p99']:.0f}")
print(f"   Imax mes {f(R['Imax']['mes'])} -> potencial politica {f(R['RECOMENDADA']['ingreso_potencial_mes'])} -> esperado 60% {f(R['RECOMENDADA']['ingreso_esperado_mes'])}")
print(f"   Reparto: "+" | ".join(f"{k} {f(v)}" for k,v in R['reparto_mes'].items()))
print(f"   Propietario: n={R['prop']['n']} prom {f(R['prop']['prom'])} med {f(R['prop']['med'])} p25 {f(R['prop']['p25'])} p75 {f(R['prop']['p75'])} max {f(R['prop']['max'])}")
print("\nNiveles:", t_irr.Nivel.value_counts().to_dict())
