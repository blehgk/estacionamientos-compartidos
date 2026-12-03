# Análisis de datos — Estacionamientos Compartidos

Scripts que producen todas las cifras y figuras del informe. Requieren Python 3
con pandas, numpy, openpyxl, matplotlib y pillow.

## Orden de ejecución

| Script | Qué hace |
|---|---|
| `analisis.py` | Carga el dataset, verifica la consistencia (1 = disponible), estadística descriptiva, cota superior y primera versión de la política |
| `modelo.py` | Política de oferta con erosión por semana, nivel de confianza y validación anidada |
| `final.py` | Cifras definitivas del informe: política validada fuera de muestra, reparto, costos del operador y frontera ingreso–riesgo |
| `graficos.py` | Figuras 1 a 5 |
| `diagrama.py` | Figura 6 (flujo del sistema) |
| `excel.py` | Genera `Analisis_Estacionamientos.xlsx` |
| `contenido.py` + `informe.js` | Generan el informe en Word |

```bash
python3 analisis.py && python3 modelo.py && python3 final.py
python3 graficos.py && python3 diagrama.py && python3 excel.py
```

## Nota metodológica importante

Los indicadores de riesgo **no** se calculan con las mismas semanas que se usan
para construir la política. Hacerlo da riesgo 0 por construcción: si un bloque se
selecciona porque estuvo libre en las 4 semanas del dataset, no puede registrar
conflictos en esas mismas 4 semanas.

Todas las cifras de riesgo del informe usan validación *leave-one-week-out*: el
perfil se estima con 3 semanas y se evalúa contra la semana excluida. El nivel de
confianza se calibra con las semanas 1–2 y se evalúa en la semana 4.

## Carpetas

- `figuras/` — las 7 figuras en PNG a 170 dpi
- `tablas_csv/` — tablas intermedias y `final.json` con todas las cifras
