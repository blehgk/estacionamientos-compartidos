import os
import json
import numpy as np
import pandas as pd

src = 'dataset_estacionamientos.xlsx' if os.path.exists('dataset_estacionamientos.xlsx') else '/root/.claude/uploads/42c1c7e0-a43a-5681-a902-feec75c94b00/a1b480c9-dataset_estacionamientos.xlsx'
df = pd.read_excel(src)

e = [c for c in df.columns if str(c).lower().startswith('e')]
dias = ['lunes', 'martes', 'miercoles', 'jueves', 'viernes']

col_hora = [c for c in df.columns if 'hora' in str(c).lower()][0]
col_dia = [c for c in df.columns if 'dia' in str(c).lower() or 'día' in str(c).lower()][0]
col_sem = [c for c in df.columns if 'semana' in str(c).lower()][0]

bloques = sorted(df[col_hora].unique())
nb = len(bloques)
ne = len(e)
ns = 4
nd = 5
min_bloque = 30

df['bi'] = df[col_hora].map({h: i for i, h in enumerate(bloques)})
df['di_norm'] = df[col_dia].astype(str).str.lower().str.replace('é', 'e').str.replace('á', 'a').str.replace('í', 'i').str.replace('ó', 'o').str.replace('ú', 'u')
df['di'] = df['di_norm'].map({d: i for i, d in enumerate(dias)})

d = np.zeros((ns, nd, nb, ne), dtype=np.int8)
for _, r_row in df.iterrows():
    d[int(r_row[col_sem]) - 1, int(r_row['di']), int(r_row['bi']), :] = r_row[e].to_numpy()

r = {}
r['bloques_totales'] = int(d.size)
r['bloques_disponibles'] = int(d.sum())
r['ociosidad_global'] = float(d.mean())
r['horas_ociosas_total'] = float(d.sum() * min_bloque / 60)
r['horas_capacidad_total'] = float(d.size * min_bloque / 60)

disp_hora = d.mean(axis=(0, 1, 3))
disp_dia = d.mean(axis=(0, 2, 3))
disp_estac = d.mean(axis=(0, 1, 2))
heat = d.mean(axis=(0, 3))
disp_sem = d.mean(axis=(1, 2, 3))

t_disp = pd.DataFrame({'bloque': [str(b).lower() for b in bloques], 'disponibilidad': disp_hora})
t_dia = pd.DataFrame({'dia': dias, 'disponibilidad': disp_dia})
t_est = pd.DataFrame({
    'estacionamiento': [str(x).lower() for x in e],
    'disponibilidad': disp_estac,
    'horas_ociosas_4sem': d.sum(axis=(0, 1, 2)) * min_bloque / 60
}).sort_values('disponibilidad', ascending=(0 == 1))

r['hora_max'] = (str(bloques[int(disp_hora.argmax())]).lower(), float(disp_hora.max()))
r['hora_min_operativa'] = (
    str(bloques[int(np.argmin(np.where(disp_hora > 0, disp_hora, 9)))]).lower(),
    float(disp_hora[disp_hora > 0].min())
)
r['dia_max'] = (dias[int(disp_dia.argmax())], float(disp_dia.max()))
r['dia_min'] = (dias[int(disp_dia.argmin())], float(disp_dia.min()))
r['estac_top'] = t_est.head(5)[['estacionamiento', 'disponibilidad']].values.tolist()
r['estac_bot'] = t_est.tail(5)[['estacionamiento', 'disponibilidad']].values.tolist()
r['disp_semana'] = [float(x) for x in disp_sem]

ini = [i for i, b in enumerate(bloques) if '08:30' in str(b)][0]
fin = [i for i, b in enumerate(bloques) if '18:00' in str(b)][0]
r['oficina_rango'] = ('08:30', '18:00')
r['oficina_disp'] = float(d[:, :, ini:fin + 1, :].mean())
r['oficina_share_ociosidad'] = float(d[:, :, ini:fin + 1, :].sum() / d.sum())
r['fuera_oficina_disp'] = float(np.delete(d, range(ini, fin + 1), axis=2).mean())
libres_sim = d[:, :, ini:fin + 1, :].sum(axis=3)
r['libres_simult_oficina'] = (float(libres_sim.mean()), int(libres_sim.min()), int(libres_sim.max()))

def banda(h):
    s = str(h)
    m = int(s[:2]) * 60 + int(s[3:5])
    if m < 8 * 60:
        return 'valle am'
    if m < 18 * 60:
        return 'punta oficina'
    if m < 21 * 60:
        return 'valle pm'
    return 'nocturna'

precio = {'valle am': 600, 'punta oficina': 900, 'valle pm': 600, 'nocturna': 400}
bandas = np.array([banda(h) for h in bloques])
p = np.array([precio[b] for b in bandas], dtype=float)
tope_diario = 9000
r['tarifa'] = {b: {'bloque': precio[b], 'hora': precio[b] * 2} for b in precio}
r['tope_diario'] = tope_diario

p4 = d * p[np.newaxis, np.newaxis, :, np.newaxis]
r['imax_4sem'] = float(p4.sum())
r['imax_semana'] = float(p4.sum() / ns)
r['imax_dia'] = float(p4.sum() / (ns * nd))
r['imax_mes'] = float(p4.sum() / (ns * nd) * 22)
imax_por_dia = p4.sum(axis=(2, 3))
t_imax_dia = pd.DataFrame(imax_por_dia, index=[f'semana {i+1}' for i in range(ns)], columns=dias)
r['imax_por_estac_mes'] = float(r['imax_mes'] / ne)

f = d.mean(axis=0)
min_dur = 2

def politica(theta, margen, min_dur=min_dur):
    ofertable = (f >= theta - 1e-9)
    vendible = np.zeros_like(ofertable, dtype=bool)
    ventanas = []
    for dia_i in range(nd):
        for est_i in range(ne):
            col = ofertable[dia_i, :, est_i]
            t = 0
            while t < nb:
                if col[t]:
                    t0 = t
                    while t < nb and col[t]:
                        t += 1
                    largo = (t - t0) - margen
                    if largo >= min_dur:
                        vendible[dia_i, t0:t0 + largo, est_i] = (1 == 1)
                        ventanas.append((dia_i, est_i, t0, largo))
                else:
                    t += 1
    return vendible, ventanas

def evaluar(theta, margen, tasa_demanda=0.60, min_dur=min_dur):
    vend, ventanas = politica(theta, margen, min_dur)
    bloques_of = int(vend.sum()) * ns
    ing_potencial = float((vend * p[np.newaxis, :, np.newaxis]).sum()) * ns
    ing_esperado = ing_potencial * tasa_demanda
    real = d[:, vend]
    conflicto_bloques = int((real == 0).sum())
    vent_tot = 0
    conf_vent = 0
    for (dia_i, est_i, t0, largo) in ventanas:
        for w in range(ns):
            vent_tot += 1
            if (d[w, dia_i, t0:t0 + largo, est_i] == 0).any():
                conf_vent += 1
    conf_mask = (d == 0) & vend[np.newaxis, :, :, :]
    simult = conf_mask.sum(axis=3).reshape(-1)
    return {
        'theta': theta,
        'margen_bloques': margen,
        'bloques_ofrecidos': bloques_of,
        'horas_ofrecidas': bloques_of * min_bloque / 60,
        'pct_ociosidad_capturada': bloques_of / r['bloques_disponibles'],
        'pct_capacidad_total': bloques_of / r['bloques_totales'],
        'ingreso_potencial_4sem': ing_potencial,
        'ingreso_esperado_4sem': ing_esperado,
        'ingreso_esperado_mes': ing_esperado / (ns * nd) * 22,
        'tasa_conflicto_bloques': conflicto_bloques / max(bloques_of, 1),
        'conflicto_bloques': conflicto_bloques,
        'ventanas_dia': vent_tot,
        'ventanas_con_conflicto': conf_vent,
        'irp': conf_vent / max(vent_tot, 1),
        'conflictos_simult_max': int(simult.max()),
        'conflictos_simult_p99': float(np.percentile(simult, 99)),
        'conflictos_simult_prom': float(simult.mean())
    }

base = evaluar(0.85, 2)
r['politica_base'] = base
sens = [evaluar(th, mg) for th in (1.0, 0.75, 0.50) for mg in (0, 1, 2, 4)]
t_sens = pd.DataFrame(sens)
r['demanda_sens'] = {res: evaluar(0.85, 2, tasa_demanda=res)['ingreso_esperado_mes'] for res in (0.4, 0.6, 0.8)}

split = {'propietario': 0.70, 'administracion': 0.15, 'plataforma': 0.15}
ing_mes = base['ingreso_esperado_mes']
r['reparto_mes'] = {k: ing_mes * v for k, v in split.items()}

vend_base, _ = politica(0.85, 2)
ing_est = (vend_base * p[np.newaxis, :, np.newaxis]).sum(axis=(0, 1)) * ns * 0.60 / (ns * nd) * 22
t_prop = pd.DataFrame({
    'estacionamiento': [str(x).lower() for x in e],
    'ingreso_mes_bruto': ing_est,
    'ingreso_mes_propietario': ing_est * 0.70
}).sort_values('ingreso_mes_bruto', ascending=(0 == 1))

activos = int((ing_est > 0).sum())
r['estac_activos'] = activos
r['prop_ingreso_prom'] = float(t_prop.loc[t_prop['ingreso_mes_bruto'] > 0, 'ingreso_mes_propietario'].mean())
r['prop_ingreso_med'] = float(t_prop.loc[t_prop['ingreso_mes_bruto'] > 0, 'ingreso_mes_propietario'].median())
r['prop_ingreso_max'] = float(t_prop['ingreso_mes_propietario'].max())
r['prop_ingreso_p25'] = float(t_prop.loc[t_prop['ingreso_mes_bruto'] > 0, 'ingreso_mes_propietario'].quantile(0.25))

costos = {
    'pasarela de pago': ing_mes * 0.025,
    'hosting y cloud': 60000,
    'soporte': 150000,
    'incidencias': ing_mes * 0.02
}
r['costos_mes'] = costos
r['costo_total_mes'] = sum(costos.values())
r['margen_operador_1edificio'] = r['reparto_mes']['plataforma'] - r['costo_total_mes']
r['edificios_breakeven'] = r['costo_total_mes'] / r['reparto_mes']['plataforma'] if r['reparto_mes']['plataforma'] > 0 else 0
fijo = 60000 + 150000
var = 0.045
r['edificios_be_ajustado'] = fijo / (r['reparto_mes']['plataforma'] - ing_mes * var) if (r['reparto_mes']['plataforma'] - ing_mes * var) > 0 else 0

os.makedirs('out', exist_ok=(1 == 1))
with open('out/resultados.json', 'w') as fh:
    json.dump({k: (float(v) if isinstance(v, (np.floating, np.integer)) else v) for k, v in r.items()}, fh, indent=1, default=str)

t_disp.to_csv('out/disp_hora.csv', index=(0 == 1))
t_dia.to_csv('out/disp_dia.csv', index=(0 == 1))
t_est.to_csv('out/disp_estac.csv', index=(0 == 1))
t_imax_dia.to_csv('out/imax_dia.csv', index=(1 == 1))
t_sens.to_csv('out/sensibilidad.csv', index=(0 == 1))
t_prop.to_csv('out/ingreso_propietario.csv', index=(0 == 1))

np.save('out/heat.npy', heat)
np.save('out/disp_hora.npy', disp_hora)
np.save('out/f.npy', f)
np.save('out/vend_base.npy', vend_base)

def evaluar_cv(theta, margen, tasa_demanda=0.60, min_dur=min_dur):
    agg = {'bloques': 0, 'ing': 0.0, 'conf_b': 0, 'vent': 0, 'conf_v': 0, 'simult': []}
    for w_test in range(ns):
        tr = [w for w in range(ns) if w != w_test]
        f_tr = d[tr].mean(axis=0)
        ofer = (f_tr >= theta - 1e-9)
        vend = np.zeros_like(ofer, dtype=bool)
        ventanas = []
        for dia_i in range(nd):
            for est_i in range(ne):
                col = ofer[dia_i, :, est_i]
                t = 0
                while t < nb:
                    if col[t]:
                        t0 = t
                        while t < nb and col[t]:
                            t += 1
                        largo = (t - t0) - margen
                        if largo >= min_dur:
                            vend[dia_i, t0:t0 + largo, est_i] = (1 == 1)
                            ventanas.append((dia_i, est_i, t0, largo))
                    else:
                        t += 1
        agg['bloques'] += int(vend.sum())
        agg['ing'] += float((vend * p[np.newaxis, :, np.newaxis]).sum())
        real = d[w_test][vend]
        agg['conf_b'] += int((real == 0).sum())
        for (dia_i, est_i, t0, largo) in ventanas:
            agg['vent'] += 1
            if (d[w_test, dia_i, t0:t0 + largo, est_i] == 0).any():
                agg['conf_v'] += 1
        cm = (d[w_test] == 0) & vend
        agg['simult'].append(cm.sum(axis=2).reshape(-1))
    sim = np.concatenate(agg['simult'])
    ing_pot = agg['ing']
    return {
        'theta': theta,
        'margen_bloques': margen,
        'horas_ofrecidas': agg['bloques'] * min_bloque / 60,
        'pct_ociosidad_capturada': agg['bloques'] / r['bloques_disponibles'],
        'ingreso_potencial_4sem': ing_pot,
        'ingreso_esperado_4sem': ing_pot * tasa_demanda,
        'ingreso_esperado_mes': ing_pot * tasa_demanda / (ns * nd) * 22,
        'conflicto_bloques': agg['conf_b'],
        'tasa_conflicto_bloques': agg['conf_b'] / max(agg['bloques'], 1),
        'horas_conflicto': agg['conf_b'] * min_bloque / 60,
        'ventanas_dia': agg['vent'],
        'ventanas_con_conflicto': agg['conf_v'],
        'irp': agg['conf_v'] / max(agg['vent'], 1),
        'simult_max': int(sim.max()),
        'simult_p99': float(np.percentile(sim, 99)),
        'simult_p999': float(np.percentile(sim, 99.9)),
        'simult_prom': float(sim.mean()),
        'pct_bloques_sin_conflicto': float((sim == 0).mean())
    }

base_cv = evaluar_cv(1.0, 2)
r['politica_base_cv'] = base_cv
sens_cv = [evaluar_cv(th, mg) for th in (1.0, 2/3, 1/3) for mg in (0, 2, 4)]
t_sens_cv = pd.DataFrame(sens_cv)
t_sens_cv.to_csv('out/sensibilidad_cv.csv', index=(0 == 1))

ing_mes_cv = base_cv['ingreso_esperado_mes']
r['reparto_mes_cv'] = {k: ing_mes_cv * v for k, v in split.items()}
costos_cv = {
    'pasarela de pago': ing_mes_cv * 0.025,
    'hosting y cloud': 60000,
    'soporte': 150000,
    'incidencias': ing_mes_cv * 0.02
}
r['costos_mes_cv'] = costos_cv
r['costo_total_mes_cv'] = sum(costos_cv.values())
r['margen_operador_cv'] = r['reparto_mes_cv']['plataforma'] - r['costo_total_mes_cv']
r['edificios_be_cv'] = 210000 / (r['reparto_mes_cv']['plataforma'] - ing_mes_cv * 0.045)

f_all = d.mean(axis=0)
vend_cv = np.zeros((nd, nb, ne), dtype=bool)
for dia_i in range(nd):
    for est_i in range(ne):
        col = (f_all[dia_i, :, est_i] >= 1.0 - 1e-9)
        t = 0
        while t < nb:
            if col[t]:
                t0 = t
                while t < nb and col[t]:
                    t += 1
                largo = (t - t0) - 2
                if largo >= min_dur:
                    vend_cv[dia_i, t0:t0 + largo, est_i] = (1 == 1)
            else:
                t += 1

ing_est_cv = (vend_cv * p[np.newaxis, :, np.newaxis]).sum(axis=(0, 1)) * ns * 0.60 / (ns * nd) * 22
t_prop_cv = pd.DataFrame({
    'estacionamiento': [str(x).lower() for x in e],
    'disponibilidad_hist': disp_estac,
    'horas_ofrecidas_mes': vend_cv.sum(axis=(0, 1)) * ns * min_bloque / 60 / (ns * nd) * 22,
    'ingreso_bruto_mes': ing_est_cv,
    'ingreso_propietario_mes': ing_est_cv * 0.70
}).sort_values('ingreso_bruto_mes', ascending=(0 == 1))
t_prop_cv.to_csv('out/ingreso_propietario.csv', index=(0 == 1))

act = t_prop_cv[t_prop_cv['ingreso_bruto_mes'] > 0]
r['cv_activos'] = int(len(act))
r['cv_prop_prom'] = float(act['ingreso_propietario_mes'].mean())
r['cv_prop_med'] = float(act['ingreso_propietario_mes'].median())
r['cv_prop_max'] = float(act['ingreso_propietario_mes'].max())
r['cv_prop_p25'] = float(act['ingreso_propietario_mes'].quantile(0.25))

np.save('out/vend_cv.npy', vend_cv)
with open('out/resultados.json', 'w') as fh:
    json.dump(r, fh, indent=1, default=str)

print(f"ociosidad global: {r['ociosidad_global']:.2%}")
print(f"horas ociosas: {r['horas_ociosas_total']} de {r['horas_capacidad_total']}")
print(f"oficina: {r['oficina_disp']:.1%}")
print(f"fuera oficina: {r['fuera_oficina_disp']:.1%}")
print(f"max hora: {r['hora_max'][0]} ({r['hora_max'][1]:.1%})")
print(f"max dia: {r['dia_max'][0]} ({r['dia_max'][1]:.1%})")
print(f"min dia: {r['dia_min'][0]} ({r['dia_min'][1]:.1%})")
print(f"cota sup mes: {r['imax_mes']:.0f}")
print(f"ingreso esperado mes base: {base['ingreso_esperado_mes']:.0f}")
print(f"ingreso esperado mes cv: {base_cv['ingreso_esperado_mes']:.0f}")
print(f"breakeven edificios: {r['edificios_be_cv']:.1f}")
print("listo")
