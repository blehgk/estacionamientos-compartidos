# Sistema visual y continuidad

## Tesis espacial

La app es una herramienta de operación (**Operate**), no una landing. La lectura
primaria es: título de página → acciones disponibles → datos de la tarea. En las
páginas de consulta, en móvil, los datos pueden ir antes que las acciones para no
obligar a leer formularios antes de ver el estado.

La continuidad no se logra con decoración: se logra con una posición estable, una
anatomía de componente única y un ritmo de espacio repetible.

## Tokens

| Token | Uso |
|---|---|
| `--bg #edf2f7` | Fondo de página, ligeramente azul para separar las tarjetas |
| `--panel #fff` | Tarjetas de datos y de acciones |
| `--panel-2 #f6f9fc` | Cabeceras de tabla, KPI y estados neutros |
| `--line #d6e0e9` | Bordes de 1 px |
| `--text #142433` / `--muted #52677a` | Texto principal y secundario |
| `--accent #1f4e79` | Acción primaria y borde superior de acciones |
| `--radius 12px` / `--radius-sm 8px` | Tarjetas y controles |
| `--shadow` | Una sola sombra suave para tarjetas |

## Componentes

### Banda de acciones

- Rótulo `ACCIONES` en mayúsculas, con una línea fina que completa el ancho.
- Aparece una sola vez y siempre en el mismo lugar de la página.
- No usa acordeones: todas las acciones están visibles.
- En escritorio, rejilla de dos columnas; una acción única se limita a 44 rem.
- Las tarjetas siguen el flujo de uso: primero la acción principal de la página
  y al final las destructivas. Las acciones cortas del mismo momento comparten fila.
- En móvil, una columna. La última acción impar ocupa el ancho completo.

### Tarjeta de acción

- Fondo blanco, borde de 1 px, borde superior de 3 px azul.
- Título, ayuda breve, formulario y botón de ancho completo.
- El botón queda al pie; las tarjetas de una misma fila comparten altura.
- Las acciones destructivas (cancelar, rechazar, vuelvo ahora) cambian el borde
  superior y el botón a ámbar; además piden confirmación.

### Tarjeta de datos

- Misma familia de radio, borde y sombra que la tarjeta de acción.
- Título específico de la tabla, nunca el mismo texto que el título de la página.
- Tabla con cabecera en mayúsculas, números tabulares y celdas de detalle que
  envuelven texto.
- En móvil, cada fila se convierte en una ficha con `data-label` visible.

### Estado

- Píldora con texto y tinte; nunca solo color.
- Confirmada y ofrecida: verde suave.
- En curso y reubicada: azul suave.
- Pendiente, vencida y bloqueo: ámbar suave.
- Cancelada y rechazada: rojo suave.
- Finalizada y sin acceso: gris.

### Vacíos

Panel punteado, texto centrado y, cuando corresponde, un enlace al siguiente paso
(“Reserva tu primera plaza”, “Crea uno en Bloqueos”). No se usa “Sin registros.”

## Reglas de continuidad

1. Una sola banda de acciones por página, sin excepciones por cantidad.
2. Las acciones no se esconden en acordeones; la ayuda está dentro de la tarjeta.
3. No se duplica la ayuda en una segunda tarjeta debajo de la acción.
4. El mismo tipo de acción usa el mismo botón y la misma confirmación.
5. Los títulos de tabla describen el contenido, no repiten el título de la página.
6. Los estados siempre llevan texto; el color es refuerzo.
7. En móvil se conserva el orden de tarea: datos primero en consulta, acciones
   primero en operación. En Mis reservas, si la llegada está disponible, la
   acción sube antes que la tabla.
8. No se anidan tarjetas de acción dentro de otra tarjeta.
