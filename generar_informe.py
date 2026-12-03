"""Genera el informe final en Word con el formato que exige la pauta.

Papel carta, margenes de 2,5 cm, Calibri 12, interlineado sencillo, texto
justificado, numeracion de paginas desde la segunda hoja y figuras del analisis.
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt

RAIZ = Path(__file__).resolve().parent
ENTRADA = RAIZ / "docs" / "informe_final.md"
SALIDA = RAIZ / "docs" / "informe_final.docx"
FIGURAS = RAIZ / "analisis" / "programa" / "figuras"

# Figura que se inserta despues de cada subtitulo, en orden de aparicion.
INSERTOS = {
    "3.1 Política de oferta": (
        "fig4_ranking_estacionamientos.png",
        "Figura {n}. Ranking de estacionamientos por disponibilidad histórica y nivel de confianza.",
    ),
    "4.2 Función de disponibilidad": (
        "fig1_disponibilidad_hora.png",
        "Figura {n}. Disponibilidad promedio por bloque horario en los veinte días observados.",
    ),
    "4.3 Pendientes": (
        "fig3_heatmap.png",
        "Figura {n}. Mapa de calor de disponibilidad por día de la semana y bloque horario.",
    ),
    "4.5 Estimación económica y cota superior": (
        "fig5_cascada_ingresos.png",
        "Figura {n}. Cascada desde la cota superior teórica hasta el ingreso de los propietarios.",
    ),
    "4.6 Frontera ingreso–riesgo": (
        "fig6_frontera_ingreso_riesgo.png",
        "Figura {n}. Frontera ingreso–riesgo de las 48 configuraciones evaluadas fuera de muestra.",
    ),
    "5.1 Arquitectura": (
        "fig7_flujo_sistema.png",
        "Figura {n}. Flujo del sistema: propietario, cliente y administración sobre una base común.",
    ),
}


def _fuente(
    parrafo,
    tamano: int = 12,
    negrita: bool = False,
    cursiva: bool = False,
    monoespaciado: bool = False,
):
    for corrida in parrafo.runs:
        corrida.font.size = Pt(tamano)
        corrida.font.bold = negrita or corrida.font.bold
        corrida.font.italic = cursiva or corrida.font.italic
        corrida.font.name = "Consolas" if monoespaciado else "Calibri"


def _trozos(texto: str):
    """Divide el texto en (contenido, negrita, cursiva, codigo)."""
    patron = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\*[^*]+\*)")
    for parte in patron.split(texto):
        if not parte:
            continue
        if parte.startswith("**") and parte.endswith("**"):
            yield parte[2:-2], True, False, False
        elif parte.startswith("`") and parte.endswith("`"):
            yield parte[1:-1], False, False, True
        elif parte.startswith("*") and parte.endswith("*") and len(parte) > 2:
            yield parte[1:-1], False, True, False
        else:
            yield parte, False, False, False


def parrafo(
    doc,
    texto: str,
    tamano: int = 12,
    justificar: bool = True,
    negrita: bool = False,
    cursiva: bool = False,
    espacio: int = 6,
    sangria: bool = False,
):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justificar else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(espacio)
    p.paragraph_format.widow_control = True
    if sangria:
        p.paragraph_format.left_indent = Cm(0.75)
    for contenido, es_negrita, es_cursiva, es_codigo in _trozos(texto):
        corrida = p.add_run(contenido)
        corrida.font.size = Pt(tamano - 1 if es_codigo else tamano)
        corrida.font.name = "Consolas" if es_codigo else "Calibri"
        corrida.font.bold = es_negrita or negrita
        corrida.font.italic = es_cursiva or cursiva
    return p


def tabla(doc, filas: list[list[str]]):
    columnas = max(len(f) for f in filas)
    tabla_doc = doc.add_table(rows=0, cols=columnas)
    tabla_doc.style = "Table Grid"
    for indice, fila in enumerate(filas):
        celdas = tabla_doc.add_row().cells
        fila_doc = tabla_doc.rows[-1]
        tr_pr = fila_doc._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement("w:cantSplit"))
        if indice == 0:
            tr_pr.append(OxmlElement("w:tblHeader"))
        for posicion in range(columnas):
            texto = fila[posicion] if posicion < len(fila) else ""
            celda = celdas[posicion]
            celda.text = ""
            p = celda.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            for contenido, es_negrita, es_cursiva, es_codigo in _trozos(texto):
                corrida = p.add_run(contenido)
                corrida.font.size = Pt(9)
                corrida.font.name = "Consolas" if es_codigo else "Calibri"
                corrida.font.bold = es_negrita or indice == 0
                corrida.font.italic = es_cursiva
    for fila_doc in tabla_doc.rows[:-1]:
        for celda in fila_doc.cells:
            for p in celda.paragraphs:
                p.paragraph_format.keep_with_next = True
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def numero_de_pagina(section):
    section.different_first_page_header_footer = True
    parrafo_pie = section.footer.paragraphs[0]
    parrafo_pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
    campo = OxmlElement("w:fldSimple")
    campo.set(qn("w:instr"), "PAGE")
    corrida = OxmlElement("w:r")
    texto = OxmlElement("w:t")
    texto.text = "1"
    corrida.append(texto)
    campo.append(corrida)
    parrafo_pie._p.append(campo)
    for corrida_pie in parrafo_pie.runs:
        corrida_pie.font.size = Pt(10)
        corrida_pie.font.name = "Calibri"


def portada(doc, lineas: list[str]):
    for _ in range(4):
        doc.add_paragraph()
    parrafo(doc, lineas[0], tamano=20, justificar=False, negrita=True, espacio=12)
    for linea in lineas[1:]:
        parrafo(doc, linea, tamano=12, justificar=False, espacio=10)
    for linea in (
        "Integrantes: Mathias Bravo, Franco Maripil, Vicente Maripil, José Palma",
        "NRC: 14908 · Profesora: Maritza Silva Acuña",
        "Sede: Bellavista",
        "Fecha de entrega: 3 de diciembre de 2026",
    ):
        parrafo(doc, linea, tamano=12, justificar=False, espacio=10)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def main() -> None:
    lineas = ENTRADA.read_text(encoding="utf-8").splitlines()
    doc = Document()
    doc.core_properties.title = (
        "Estacionamientos compartidos en edificios residenciales"
    )
    doc.core_properties.subject = (
        "Informe final. Opción A: dashboard operacional y económico"
    )
    doc.core_properties.author = (
        "Mathias Bravo, Franco Maripil, Vicente Maripil, José Palma"
    )
    doc.core_properties.comments = "Universidad San Sebastián · HEI ICIF 2026"
    seccion = doc.sections[0]
    seccion.page_width, seccion.page_height = Inches(8.5), Inches(11)
    for lado in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(seccion, lado, Cm(2.5))
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.0
    normal.paragraph_format.space_after = Pt(6)
    numero_de_pagina(seccion)

    # portada: todo hasta la primera linea horizontal
    fin_portada = lineas.index("---")
    cabecera = [
        l.strip().lstrip("# ").strip() for l in lineas[:fin_portada] if l.strip()
    ]
    cabecera = [
        l.replace("**", "")
        for l in cabecera
        if not l.lower().startswith(("integrantes", "sección", "seccion", "fecha"))
    ]
    portada(doc, cabecera[:1] + cabecera[1:])

    cuerpo = lineas[fin_portada + 1 :]
    figuras = 0
    pendiente_figura = None
    buffer: list[str] = []

    def volcar() -> None:
        if buffer:
            texto = " ".join(buffer)
            largo = any(len(t) > 24 for t in re.findall(r"`([^`]+)`", texto))
            parrafo(doc, texto, justificar=not largo)
            buffer.clear()

    i = 0
    while i < len(cuerpo):
        linea = cuerpo[i].rstrip()
        if not linea:
            volcar()
            i += 1
            continue
        if linea.startswith("```"):
            volcar()
            i += 1
            while i < len(cuerpo) and not cuerpo[i].startswith("```"):
                parrafo(doc, cuerpo[i], tamano=10, justificar=False, espacio=0)
                for corrida in doc.paragraphs[-1].runs:
                    corrida.font.name = "Consolas"
                i += 1
            i += 1
            continue
        if linea.startswith("## "):
            volcar()
            titulo = linea[3:].strip()
            if titulo.startswith("Anexo A."):
                doc.add_page_break()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_with_next = True
            corrida = p.add_run(titulo)
            corrida.font.size, corrida.font.bold, corrida.font.name = (
                Pt(12),
                True,
                "Calibri",
            )
            i += 1
            continue
        if linea.startswith("### "):
            volcar()
            titulo = linea[4:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            corrida = p.add_run(titulo)
            corrida.font.size, corrida.font.bold, corrida.font.name = (
                Pt(12),
                True,
                "Calibri",
            )
            for clave, (imagen, leyenda) in INSERTOS.items():
                if titulo.startswith(clave) and (FIGURAS / imagen).is_file():
                    figuras += 1
                    doc.add_picture(str(FIGURAS / imagen), width=Cm(14.5))
                    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                    doc.paragraphs[-1].paragraph_format.keep_with_next = True
                    parrafo(
                        doc,
                        leyenda.format(n=figuras),
                        tamano=10,
                        justificar=False,
                        cursiva=True,
                        espacio=10,
                    )
            i += 1
            continue
        if linea.startswith("|"):
            volcar()
            filas = []
            while i < len(cuerpo) and cuerpo[i].startswith("|"):
                celdas = [c.strip() for c in cuerpo[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in celdas):
                    filas.append(celdas)
                i += 1
            if filas:
                tabla(doc, filas)
            continue
        if linea.startswith("- "):
            volcar()
            parrafo(doc, "• " + linea[2:], espacio=2, sangria=True)
            i += 1
            continue
        if re.match(r"^\d+\. ", linea):
            volcar()
            parrafo(doc, linea, espacio=2, sangria=True)
            i += 1
            continue
        if linea.strip() == "---":
            volcar()
            i += 1
            continue
        buffer.append(linea)
        i += 1

    volcar()

    doc.save(SALIDA)
    print(f"informe generado: {SALIDA}")
    print(f"parrafos: {len(doc.paragraphs)} · figuras insertadas: {figuras}")


if __name__ == "__main__":
    main()
