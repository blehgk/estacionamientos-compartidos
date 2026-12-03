# Goal de revisión estricta — Estacionamientos Compartidos

## Objetivo

Revisar el producto como lo harían 50 clientes orgánicos distintos, desde quienes
no saben nada hasta quienes ya conocen el flujo, y dejar en `copia/` una versión
mejorada, probada y documentada. El repositorio original y GitHub no se tocan.

## Restricciones

- Solo se edita `C:\Users\Zeta\Documents\proyect\copia`.
- No se ejecuta nada contra `estacionamientos.db` del proyecto original.
- No se sube nada a GitHub.
- Las pruebas usan una base SQLite temporal y `ESTACIONAMIENTOS_SIN_TELEGRAM=1`.
- Ningún secreto real se copia, imprime ni guarda.

## Pasos y comprobaciones

| # | Paso | Comprobación de salida |
|---|---|---|
| 1 | Inventario del código, la UI y los documentos | Mapa de módulos, rutas, acciones y reglas |
| 2 | Línea base visual y funcional | Capturas escritorio/móvil, errores de consola, overflow, enlaces y botones |
| 3 | Matriz de 50 personas | Cada persona tiene objetivo, contexto, recorrido y resultado esperado |
| 4 | Simulación de recorridos | 50/50 ejecutadas; cada fallo queda con evidencia |
| 5 | Auditoría de flujos, copy y sobreingeniería | Hallazgos clasificados por severidad y esfuerzo |
| 6 | Correcciones en `copia/` | Cambios acotados, sin romper reglas de negocio |
| 7 | Regresión funcional | Seis funcionalidades, reglas, persistencia y dashboard siguen operativos |
| 8 | Regresión visual | 320, 390, 820 y 1440 px sin overflow; foco y teclado revisados |
| 9 | Revisión final | Informe con antes/después, evidencia y limitaciones |
| 10 | Cierre | Memoria de sesión y estado reproducible |

## Criterios de aceptación

- Ningún flujo primario termina en una pantalla sin salida ni en un error técnico.
- Un usuario nuevo entiende qué es el servicio, cómo obtener cuenta y cómo reservar.
- Un usuario con saldo puede reservar en menos de un minuto y ve costo, plazo y ubicación.
- Un usuario sin saldo sabe exactamente qué hacer para recargar.
- El propietario entiende qué ofrece, cuándo y cuánto recibe.
- El administrador puede resolver las tareas de operación sin ambigüedad.
- Las tablas vacías explican el siguiente paso.
- Los formularios no piden datos que luego ignoran ni ocultan campos obligatorios.
- Los errores se entienden en lenguaje de negocio y conservan lo escrito.
- En móvil se puede llegar a todas las secciones y acciones sin scroll horizontal de página.
- `python verificar_entrega.py` no baja del puntaje base.

## Registro de decisiones

- Se prioriza claridad para clientes nuevos sobre densidad de información.
- Las reglas de negocio existentes se conservan; los cambios de UI no alteran precios,
  plazos, reembolsos ni asignación automática salvo que el hallazgo sea un bug.
- Cuando una función sea dudosa pero forme parte de la rúbrica, se conserva y se
  hace más comprensible en vez de eliminarla.

## Estado final

| Comprobación | Resultado |
|---|---|
| Personas simuladas | 50/50 sin fallas |
| Pruebas de regresión | 4/4 OK |
| `verificar_entrega.py` | 100/100 |
| Capturas de barrido | 28, sin overflow ni errores de consola |
| Capturas de evidencia | 11, en `REVISION/capturas/` |
| Original y GitHub | Sin cambios ni envíos |

El detalle de hallazgos, correcciones y límites está en `REVISION/INFORME_REVISION.md`.
La matriz de personas está en `REVISION/PERSONAS.md` y los resultados en
`REVISION/tests/RESUMEN_PERSONAS.md`.
