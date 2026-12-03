"""Genera las tres guias ilustradas de la entrega: Usuario, Propietario y Administrador.

Cada guia es un PDF A4 independiente con portada, pasos numerados, maquetas de las
pantallas reales, diagramas de flujo y una seccion de contingencias. Se regenera con:

    python generar_guias.py

Los archivos quedan en docs/guias/.
"""

from __future__ import annotations

import os

from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

ANCHO, ALTO = A4
M = 46.0
DER = ANCHO - M
CUERPO = 9.4
INTER = 13.4

TINTA = HexColor("#16232f")
GRIS = HexColor("#55677a")
GRIS_CLARO = HexColor("#8797a8")
LINEA = HexColor("#d7e0e8")
SUAVE = HexColor("#f4f7fa")
BLANCO = colors.white
AVISO = HexColor("#a95d12")
AVISO_F = HexColor("#fdf4e7")
VERDE = HexColor("#2e7d5b")
VERDE_F = HexColor("#e9f3ee")

PALETAS = {
    "usuario": ("#1f6f8b", "#e8f2f6", "#14505f"),
    "propietario": ("#2e7d5b", "#e9f3ee", "#1f5c42"),
    "admin": ("#6d4a8f", "#efeaf5", "#503469"),
}


def _color(hexa: str) -> HexColor:
    return HexColor(hexa)


def envolver(texto: str, fuente: str, tam: float, ancho: float) -> list[str]:
    """Divide el texto en lineas que caben en el ancho dado."""
    lineas: list[str] = []
    for bloque in texto.split("\n"):
        palabras = bloque.split()
        actual = ""
        for palabra in palabras:
            prueba = f"{actual} {palabra}".strip()
            if stringWidth(prueba, fuente, tam) <= ancho or not actual:
                actual = prueba
            else:
                lineas.append(actual)
                actual = palabra
        lineas.append(actual)
    return lineas


class Guia:
    """Lienzo A4 con helpers de maqueta, tablas e iconos."""

    def __init__(self, ruta: str, rol: str, titulo: str, total: int) -> None:
        self.ruta = ruta
        self.rol = rol
        self.total = total
        self.n = 0
        color, tinte, oscuro = PALETAS[rol]
        self.color = _color(color)
        self.tinte = _color(tinte)
        self.oscuro = _color(oscuro)
        self.c = canvas.Canvas(ruta, pagesize=A4, pageCompression=1)
        self.c.setTitle(titulo)
        self.c.setAuthor("Equipo Estacionamientos compartidos")
        self.c.setSubject("Guía ilustrada de uso de la aplicación")
        self.c.setKeywords("estacionamientos compartidos, guía, demo, " + rol)
        self.c.setCreator("generar_guias.py")

    # ------------------------------------------------------------------ base
    def y(self, valor: float) -> float:
        return ALTO - valor

    def texto(self, x, y, s, tam=10, fuente="Helvetica", color=TINTA, alinear="izq"):
        c = self.c
        c.setFont(fuente, tam)
        c.setFillColor(color)
        if alinear == "der":
            c.drawRightString(x, self.y(y), s)
        elif alinear == "centro":
            c.drawCentredString(x, self.y(y), s)
        else:
            c.drawString(x, self.y(y), s)

    def parrafo(
        self,
        x,
        y,
        ancho,
        s,
        tam=CUERPO,
        inter=INTER,
        fuente="Helvetica",
        color=TINTA,
        alinear="izq",
    ):
        lineas = envolver(s, fuente, tam, ancho)
        for i, linea in enumerate(lineas):
            if alinear == "centro":
                self.texto(
                    x + ancho / 2, y + i * inter, linea, tam, fuente, color, "centro"
                )
            else:
                self.texto(x, y + i * inter, linea, tam, fuente, color)
        return y + len(lineas) * inter

    def linea(self, x1, y1, x2, y2, color=LINEA, grosor=0.8):
        c = self.c
        c.setStrokeColor(color)
        c.setLineWidth(grosor)
        c.line(x1, self.y(y1), x2, self.y(y2))

    def caja(
        self, x, y, w, h, relleno=BLANCO, borde=LINEA, radio=9, grosor=0.8, sombra=True
    ):
        c = self.c
        if sombra:
            c.setFillColor(HexColor("#e9eef3"))
            c.roundRect(x + 1.2, self.y(y + h) - 2.2, w, h, radio, stroke=0, fill=1)
        c.setFillColor(relleno)
        c.setStrokeColor(borde)
        c.setLineWidth(grosor)
        c.roundRect(x, self.y(y + h), w, h, radio, stroke=1, fill=1)

    def badge(self, x, y, numero, tam=20, relleno=None, color_texto=BLANCO):
        relleno = relleno or self.color
        c = self.c
        c.setFillColor(relleno)
        c.circle(x + tam / 2, self.y(y + tam / 2), tam / 2, stroke=0, fill=1)
        self.texto(
            x + tam / 2,
            y + tam / 2 + 3.4,
            str(numero),
            9.2,
            "Helvetica-Bold",
            color_texto,
            "centro",
        )

    def chip(
        self, x, y, etiqueta, relleno=None, color_texto=None, tam=7.8, alto=18, pad=7
    ):
        relleno = relleno or self.tinte
        color_texto = color_texto or self.oscuro
        ancho = stringWidth(etiqueta, "Helvetica-Bold", tam) + pad * 2
        c = self.c
        c.setFillColor(relleno)
        c.roundRect(x, self.y(y + alto), ancho, alto, alto / 2, stroke=0, fill=1)
        self.texto(
            x + ancho / 2,
            y + alto / 2 + 2.7,
            etiqueta,
            tam,
            "Helvetica-Bold",
            color_texto,
            "centro",
        )
        return ancho

    def flecha(self, x1, y1, x2, y2, color=None, grosor=1.2):
        color = color or self.color
        c = self.c
        c.setStrokeColor(color)
        c.setLineWidth(grosor)
        c.line(x1, self.y(y1), x2, self.y(y2))
        signo = 1 if x2 >= x1 else -1
        c.line(x2, self.y(y2), x2 - 4 * signo, self.y(y2 - 3))
        c.line(x2, self.y(y2), x2 - 4 * signo, self.y(y2 + 3))

    # --------------------------------------------------------------- pagina
    def pagina(self, titulo: str = "") -> None:
        if self.n:
            self.c.showPage()
        self.n += 1
        if titulo:
            clave = f"p{self.n}"
            self.c.bookmarkPage(clave)
            self.c.addOutlineEntry(f"{self.n}. {titulo}", clave, level=0)

    def pie(self) -> None:
        self.linea(M, 792, DER, 792, LINEA, 0.7)
        self.texto(
            M,
            805,
            f"Guía del {self.rotulo()} · v1.1 · diciembre de 2026",
            7.3,
            color=GRIS_CLARO,
        )
        self.texto(
            DER, 805, f"{self.n} / {self.total}", 7.3, color=GRIS_CLARO, alinear="der"
        )

    def rotulo(self) -> str:
        return {
            "usuario": "Usuario",
            "propietario": "Propietario",
            "admin": "Administrador",
        }[self.rol]

    def cabecera(self, seccion: str) -> None:
        self.texto(M, 42, seccion.upper(), 7.2, "Helvetica-Bold", self.color)
        self.texto(
            DER,
            42,
            "ESTACIONAMIENTOS COMPARTIDOS",
            7.2,
            "Helvetica-Bold",
            GRIS_CLARO,
            "der",
        )
        self.linea(M, 54, DER, 54, LINEA, 0.7)

    def titulo(self, seccion: str, titulo: str, entrada: str = "") -> float:
        self.cabecera(seccion)
        self.texto(M, 104, titulo, 21, "Helvetica-Bold", TINTA)
        if not entrada:
            return 126
        return self.parrafo(M, 130, 486, entrada, 9.8, 14.2, color=GRIS) + 14

    # --------------------------------------------------------------- bloques
    def paso(self, x, y, numero, titulo, texto, ancho=240, tam_titulo=11.2):
        self.badge(x, y - 1, numero, 22)
        self.texto(x + 32, y + 10, titulo, tam_titulo, "Helvetica-Bold", TINTA)
        return self.parrafo(x + 32, y + 26, ancho - 32, texto, 8.9, 12.6, color=GRIS)

    def nota(self, x, y, ancho, texto, titulo=None, tono="aviso", icono="alerta"):
        color_borde = AVISO if tono == "aviso" else self.color
        fondo = AVISO_F if tono == "aviso" else self.tinte
        lineas = envolver(texto, "Helvetica", 8.7, ancho - 62)
        alto = 16 + (13 if titulo else 0) + len(lineas) * 12.2
        self.caja(x, y, ancho, alto, fondo, color_borde, 8, 0.7, sombra=False)
        self.c.setFillColor(color_borde)
        self.c.roundRect(x, self.y(y + alto), 3.2, alto, 1.6, stroke=0, fill=1)
        self.dibujar_icono(icono, x + 14, y + 13, 15, color_borde, 1.5)
        actual = y + 19
        if titulo:
            self.texto(x + 38, actual, titulo, 8.9, "Helvetica-Bold", color_borde)
            actual += 13
        self.parrafo(x + 38, actual, ancho - 50, texto, 8.7, 12.2, color=TINTA)
        return alto

    def tarjeta_icono(self, x, y, w, h, icono, titulo, texto, color=None, tam=9.9):
        color = color or self.color
        self.caja(x, y, w, h)
        self.c.setFillColor(self.tinte)
        self.c.roundRect(x + 14, self.y(y + 14 + 28), 28, 28, 8, stroke=0, fill=1)
        self.dibujar_icono(icono, x + 21, y + 21, 14, color, 1.5)
        self.texto(x + 14, y + 60, titulo, 10.6, "Helvetica-Bold", TINTA)
        self.parrafo(x + 14, y + 76, w - 28, texto, 8.6, 12.1, color=GRIS)

    def cierre_demo(self, y, pasos):
        self.texto(
            M, y, f"TU DEMO EN {len(pasos)} PASOS", 7.2, "Helvetica-Bold", self.color
        )
        ancho = (DER - M - (len(pasos) - 1) * 8) / len(pasos)
        for i, (titulo, texto) in enumerate(pasos):
            x = M + i * (ancho + 8)
            self.caja(x, y + 10, ancho, 84, SUAVE, LINEA, 7, sombra=False)
            self.badge(x + 10, y + 18, i + 1, 16, self.color)
            self.texto(x + 10, y + 46, titulo, 7.9, "Helvetica-Bold", TINTA)
            self.parrafo(x + 10, y + 58, ancho - 20, texto, 6.9, 9.2, color=GRIS)

    def tabla(
        self,
        x,
        y,
        w,
        columnas,
        filas,
        pesos=None,
        tam=8.2,
        alto_cab=21,
        resaltar=None,
        alto_min=22,
    ):
        pesos = pesos or [1] * len(columnas)
        suma = sum(pesos)
        anchos = [w * p / suma for p in pesos]
        self.c.setFillColor(self.tinte)
        self.c.rect(x, self.y(y + alto_cab), w, alto_cab, stroke=0, fill=1)
        self.c.setStrokeColor(self.color)
        self.c.setLineWidth(1.1)
        self.c.line(x, self.y(y + alto_cab), x + w, self.y(y + alto_cab))
        cx = x
        for i, col in enumerate(columnas):
            self.texto(cx + 6, y + 14, col, 7.5, "Helvetica-Bold", self.oscuro)
            cx += anchos[i]
        actual = y + alto_cab
        for indice, fila in enumerate(filas):
            lineas_celda = []
            for i, celda in enumerate(fila):
                lineas_celda.append(
                    envolver(
                        str(celda),
                        "Helvetica" if i else "Helvetica-Bold",
                        tam,
                        anchos[i] - 12,
                    )
                )
            alto = max(alto_min, max(len(l) for l in lineas_celda) * 10.6 + 10)
            if indice % 2:
                self.c.setFillColor(SUAVE)
                self.c.rect(x, self.y(actual + alto), w, alto, stroke=0, fill=1)
            if resaltar is not None and indice == resaltar:
                self.c.setFillColor(self.tinte)
                self.c.rect(x, self.y(actual + alto), w, alto, stroke=0, fill=1)
            cx = x
            for i, lineas in enumerate(lineas_celda):
                for j, linea in enumerate(lineas):
                    self.texto(
                        cx + 6,
                        actual + 13 + j * 10.5,
                        linea,
                        tam,
                        "Helvetica-Bold" if i == 0 else "Helvetica",
                        TINTA if i == 0 else GRIS,
                    )
                cx += anchos[i]
            self.c.setStrokeColor(LINEA)
            self.c.setLineWidth(0.5)
            self.c.line(x, self.y(actual + alto), x + w, self.y(actual + alto))
            actual += alto
        self.c.setStrokeColor(LINEA)
        self.c.setLineWidth(0.6)
        self.c.roundRect(x, self.y(actual), w, actual - y, 2, stroke=1, fill=0)
        return actual

    # -------------------------------------------------------------- maquetas
    def navegador(self, x, y, w, h, url):
        self.caja(x, y, w, h, BLANCO, LINEA, 8)
        c = self.c
        camino = c.beginPath()
        camino.roundRect(x, self.y(y + h), w, h, 8)
        c.saveState()
        c.clipPath(camino, stroke=0, fill=0)
        c.setFillColor(SUAVE)
        c.rect(x, self.y(y + 26), w, 26, stroke=0, fill=1)
        c.restoreState()
        for i in range(3):
            c.setFillColor(HexColor("#c3ced9"))
            c.circle(x + 13 + i * 7, self.y(y + 13), 2.2, stroke=0, fill=1)
        c.setFillColor(BLANCO)
        c.roundRect(x + 42, self.y(y + 21), w - 54, 15, 7, stroke=0, fill=1)
        self.texto(x + 50, y + 16, url, 6.9, "Helvetica", GRIS)
        self.linea(x, y + 26, x + w, y + 26, LINEA, 0.6)
        return x + 11, y + 37, w - 22

    def campo(self, x, y, w, etiqueta, valor, tenue=False, alto=21):
        self.texto(x, y + 6.5, etiqueta, 7.1, "Helvetica-Bold", GRIS)
        self.c.setFillColor(BLANCO)
        self.c.setStrokeColor(LINEA)
        self.c.setLineWidth(0.7)
        self.c.roundRect(x, self.y(y + 11 + alto), w, alto, 4, stroke=1, fill=1)
        self.texto(
            x + 7,
            y + 11 + alto / 2 + 3.2,
            valor,
            9.0,
            "Helvetica",
            GRIS_CLARO if tenue else TINTA,
        )
        return y + 11 + alto + 9

    def seleccion(self, x, y, w, etiqueta, valor, alto=21):
        siguiente = self.campo(x, y, w, etiqueta, valor, alto=alto)
        c = self.c
        cx, cy = x + w - 13, y + 11 + alto / 2
        c.setStrokeColor(GRIS)
        c.setLineWidth(1)
        c.line(cx - 3.5, self.y(cy - 1.6), cx, self.y(cy + 2))
        c.line(cx, self.y(cy + 2), cx + 3.5, self.y(cy - 1.6))
        return siguiente

    def boton(self, x, y, w, texto, principal=True, alto=22, tam=9.0):
        c = self.c
        if principal:
            c.setFillColor(self.color)
            c.setStrokeColor(self.color)
        else:
            c.setFillColor(BLANCO)
            c.setStrokeColor(self.color)
        c.setLineWidth(0.9)
        c.roundRect(x, self.y(y + alto), w, alto, 5, stroke=1, fill=1)
        self.texto(
            x + w / 2,
            y + alto / 2 + 3.2,
            texto,
            tam,
            "Helvetica-Bold",
            BLANCO if principal else self.color,
            "centro",
        )

    def casilla(self, x, y, activo, etiqueta, tam=8.2, ancho_caja=11):
        c = self.c
        c.setStrokeColor(self.color if activo else HexColor("#b9c7d5"))
        c.setLineWidth(0.9)
        c.setFillColor(self.color if activo else BLANCO)
        c.roundRect(
            x, self.y(y + ancho_caja), ancho_caja, ancho_caja, 2.5, stroke=1, fill=1
        )
        if activo:
            c.setStrokeColor(BLANCO)
            c.setLineWidth(1.3)
            c.line(x + 2.6, self.y(y + 5.6), x + 4.8, self.y(y + 8.2))
            c.line(x + 4.8, self.y(y + 8.2), x + 8.6, self.y(y + 2.8))
        self.texto(x + ancho_caja + 5, y + 8.2, etiqueta, tam, "Helvetica", TINTA)

    # ---------------------------------------------------------------- graficos
    def barras_v(self, x, y, w, h, valores, etiquetas, color=None, formato="{:,.0f}"):
        color = color or self.color
        c = self.c
        base = y + h - 18
        techo = y + 12
        alto_util = base - techo
        maximo = max(valores) or 1
        paso = w / len(valores)
        ancho_barra = min(paso * 0.56, 26)
        for i, valor in enumerate(valores):
            bx = x + paso * i + (paso - ancho_barra) / 2
            bh = max(3, valor / maximo * alto_util)
            c.setFillColor(color if i == len(valores) - 1 else self.tinte)
            c.roundRect(bx, self.y(base), ancho_barra, bh, 2.5, stroke=0, fill=1)
            self.texto(
                bx + ancho_barra / 2,
                base - bh - 4,
                formato.format(valor).replace(",", "."),
                6.4,
                "Helvetica-Bold",
                GRIS,
                "centro",
            )
            self.texto(
                x + paso * i + paso / 2,
                base + 11,
                etiquetas[i],
                6.4,
                "Helvetica",
                GRIS_CLARO,
                "centro",
            )
        self.linea(x, base, x + w, base, HexColor("#b9c7d5"), 0.8)

    def barras_h(self, x, y, w, datos, color=None, ancho_etiqueta=78):
        color = color or self.color
        maximo = max(v for _, v in datos) or 1
        alto = 22
        for i, (etiqueta, valor) in enumerate(datos):
            fy = y + i * alto
            self.texto(x, fy + 11, etiqueta, 7.4, "Helvetica", GRIS)
            bx = x + ancho_etiqueta
            disponible = w - ancho_etiqueta - 34
            c = self.c
            c.setFillColor(SUAVE)
            c.roundRect(bx, self.y(fy + 14), disponible, 8, 4, stroke=0, fill=1)
            c.setFillColor(color)
            c.roundRect(
                bx,
                self.y(fy + 14),
                max(4, valor / maximo * disponible),
                8,
                4,
                stroke=0,
                fill=1,
            )
            self.texto(x + w, fy + 11, str(valor), 7.4, "Helvetica-Bold", TINTA, "der")
        return y + len(datos) * alto

    def dona(self, x, y, tam, partes):
        c = self.c
        cx, cy = x + tam / 2, y + tam / 2
        inicio = 90
        colores = [self.color, HexColor("#8fb3c9"), HexColor("#c9d6e2")]
        for i, (_, valor) in enumerate(partes):
            extension = -360 * valor / 100
            c.setFillColor(colores[i % len(colores)])
            c.setStrokeColor(BLANCO)
            c.setLineWidth(1.5)
            c.wedge(
                cx - tam / 2,
                self.y(y + tam),
                cx + tam / 2,
                self.y(y),
                inicio,
                extension,
                stroke=1,
                fill=1,
            )
            inicio += extension
        c.setFillColor(BLANCO)
        c.circle(cx, self.y(cy), tam * 0.27, stroke=0, fill=1)
        self.texto(
            cx, cy + 2.5, "70/15/15", 9.2, "Helvetica-Bold", self.color, "centro"
        )
        self.texto(cx, cy + 13, "reparto", 6.4, "Helvetica", GRIS, "centro")

    # ------------------------------------------------------------------ iconos
    def dibujar_icono(self, nombre, x, y, s, color=None, grosor=1.6):
        c = self.c
        color = color or self.color
        c.setStrokeColor(color)
        c.setFillColor(color)
        c.setLineWidth(grosor)
        c.setLineCap(1)
        c.setLineJoin(1)

        def p(u, v):
            return x + u * s, self.y(y + v * s)

        if nombre == "auto":
            c.setFillColor(colors.white)
            c.setStrokeColor(color)
            c.roundRect(
                x + 0.12 * s,
                self.y(y + 0.62 * s),
                0.76 * s,
                0.2 * s,
                3,
                stroke=1,
                fill=0,
            )
            camino = c.beginPath()
            camino.moveTo(*p(0.28, 0.62))
            camino.lineTo(*p(0.36, 0.36))
            camino.lineTo(*p(0.66, 0.36))
            camino.lineTo(*p(0.74, 0.62))
            c.drawPath(camino, stroke=1, fill=0)
            for u in (0.3, 0.7):
                c.setFillColor(color)
                c.circle(*p(u, 0.68), 0.075 * s, stroke=0, fill=1)
                c.setFillColor(colors.white)
                c.circle(*p(u, 0.68), 0.032 * s, stroke=0, fill=1)
        elif nombre == "casa":
            camino = c.beginPath()
            camino.moveTo(*p(0.1, 0.48))
            camino.lineTo(*p(0.5, 0.16))
            camino.lineTo(*p(0.9, 0.48))
            c.drawPath(camino, stroke=1, fill=0)
            c.rect(
                x + 0.2 * s, self.y(y + 0.84 * s), 0.6 * s, 0.36 * s, stroke=1, fill=0
            )
            c.rect(
                x + 0.44 * s, self.y(y + 0.84 * s), 0.13 * s, 0.19 * s, stroke=1, fill=0
            )
        elif nombre == "panel":
            for u, v in ((0.22, 0.2), (0.46, 0.5), (0.7, 0.3)):
                c.line(*p(0.12, v), *p(0.88, v))
                c.setFillColor(colors.white)
                c.circle(*p(u, v), 0.055 * s, stroke=1, fill=1)
        elif nombre == "calendario":
            c.roundRect(
                x + 0.14 * s,
                self.y(y + 0.78 * s),
                0.72 * s,
                0.6 * s,
                3,
                stroke=1,
                fill=0,
            )
            c.line(*p(0.14, 0.3), *p(0.86, 0.3))
            c.line(*p(0.32, 0.14), *p(0.32, 0.26))
            c.line(*p(0.68, 0.14), *p(0.68, 0.26))
            for u in (0.28, 0.5, 0.72):
                c.setFillColor(color)
                c.circle(*p(u, 0.48), 0.022 * s, stroke=0, fill=1)
        elif nombre == "reloj":
            c.circle(x + 0.5 * s, self.y(y + 0.5 * s), 0.34 * s, stroke=1, fill=0)
            c.line(*p(0.5, 0.5), *p(0.5, 0.3))
            c.line(*p(0.5, 0.5), *p(0.66, 0.58))
        elif nombre == "moneda":
            c.circle(x + 0.5 * s, self.y(y + 0.5 * s), 0.36 * s, stroke=1, fill=0)
            self.texto(
                x + 0.5 * s,
                y + 0.5 * s + 0.13 * s,
                "$",
                0.4 * s,
                "Helvetica-Bold",
                color,
                "centro",
            )
        elif nombre == "llave":
            c.circle(x + 0.3 * s, self.y(y + 0.32 * s), 0.16 * s, stroke=1, fill=0)
            c.line(*p(0.41, 0.43), *p(0.78, 0.8))
            c.line(*p(0.68, 0.7), *p(0.78, 0.6))
            c.line(*p(0.74, 0.76), *p(0.84, 0.66))
        elif nombre == "escudo":
            camino = c.beginPath()
            camino.moveTo(*p(0.5, 0.12))
            camino.lineTo(*p(0.84, 0.28))
            camino.lineTo(*p(0.8, 0.62))
            camino.lineTo(*p(0.5, 0.86))
            camino.lineTo(*p(0.2, 0.62))
            camino.lineTo(*p(0.16, 0.28))
            camino.close()
            c.drawPath(camino, stroke=1, fill=0)
            c.line(*p(0.34, 0.48), *p(0.46, 0.6))
            c.line(*p(0.46, 0.6), *p(0.68, 0.36))
        elif nombre == "grafico":
            c.line(*p(0.12, 0.84), *p(0.12, 0.18))
            c.line(*p(0.12, 0.84), *p(0.9, 0.84))
            for u, alto in ((0.26, 0.28), (0.46, 0.46), (0.66, 0.36)):
                c.rect(
                    x + u * s,
                    self.y(y + 0.84 * s),
                    0.12 * s,
                    alto * s,
                    stroke=0,
                    fill=1,
                )
        elif nombre == "pin":
            camino = c.beginPath()
            camino.moveTo(*p(0.5, 0.86))
            camino.curveTo(*p(0.22, 0.56), *p(0.16, 0.38), *p(0.5, 0.12))
            camino.curveTo(*p(0.84, 0.38), *p(0.78, 0.56), *p(0.5, 0.86))
            c.drawPath(camino, stroke=1, fill=0)
            c.circle(x + 0.5 * s, self.y(y + 0.38 * s), 0.09 * s, stroke=0, fill=1)
        elif nombre == "check":
            c.setLineWidth(grosor * 1.3)
            c.line(*p(0.18, 0.52), *p(0.42, 0.76))
            c.line(*p(0.42, 0.76), *p(0.84, 0.24))
        elif nombre == "alerta":
            camino = c.beginPath()
            camino.moveTo(*p(0.5, 0.12))
            camino.lineTo(*p(0.94, 0.86))
            camino.lineTo(*p(0.06, 0.86))
            camino.close()
            c.drawPath(camino, stroke=1, fill=0)
            c.line(*p(0.5, 0.38), *p(0.5, 0.62))
            c.circle(*p(0.5, 0.73), 0.035 * s, stroke=0, fill=1)
        elif nombre == "persona":
            c.circle(x + 0.5 * s, self.y(y + 0.3 * s), 0.17 * s, stroke=1, fill=0)
            camino = c.beginPath()
            camino.moveTo(*p(0.16, 0.9))
            camino.curveTo(*p(0.18, 0.56), *p(0.82, 0.56), *p(0.84, 0.9))
            c.drawPath(camino, stroke=1, fill=0)
        elif nombre == "flecha":
            c.line(*p(0.12, 0.5), *p(0.84, 0.5))
            c.line(*p(0.66, 0.3), *p(0.86, 0.5))
            c.line(*p(0.86, 0.5), *p(0.66, 0.7))
        elif nombre == "salida":
            c.rect(
                x + 0.14 * s, self.y(y + 0.8 * s), 0.4 * s, 0.6 * s, stroke=1, fill=0
            )
            c.line(*p(0.5, 0.5), *p(0.9, 0.5))
            c.line(*p(0.74, 0.32), *p(0.9, 0.5))
            c.line(*p(0.9, 0.5), *p(0.74, 0.68))

    # ------------------------------------------------------------------ portada
    def portada(self, titulo1, titulo2, subtitulo, puntos, acceso, nota):
        c = self.c
        c.setFillColor(self.color)
        c.rect(0, self.y(468), ANCHO, 468, stroke=0, fill=1)
        c.saveState()
        c.setFillColor(BLANCO)
        c.setFillAlpha(0.09)
        c.circle(ANCHO - 60, self.y(130), 155, stroke=0, fill=1)
        c.setFillAlpha(1)
        c.restoreState()

        self.texto(
            M, 50, f"GUÍA DEL {self.rotulo().upper()}", 7.6, "Helvetica-Bold", BLANCO
        )
        c.setStrokeColor(BLANCO)
        c.setStrokeAlpha(0.5)
        c.setLineWidth(0.6)
        c.line(M, 60, M + 96, 60)
        c.setStrokeAlpha(1)
        self.texto(
            DER, 50, "v1.1  ·  DICIEMBRE DE 2026", 7.2, "Helvetica", BLANCO, "der"
        )

        c.setFillColor(colors.white)
        c.setFillAlpha(0.14)
        c.roundRect(M, self.y(96 + 82), 82, 82, 16, stroke=0, fill=1)
        c.setFillAlpha(1)
        c.setStrokeColor(BLANCO)
        c.setLineWidth(1.4)
        c.roundRect(M, self.y(96 + 82), 82, 82, 16, stroke=1, fill=0)
        self.dibujar_icono(
            {"usuario": "auto", "propietario": "casa", "admin": "panel"}[self.rol],
            M + 18,
            96 + 18,
            46,
            BLANCO,
            1.7,
        )

        self.texto(M, 250, titulo1, 34, "Helvetica-Bold", BLANCO)
        self.texto(M, 290, titulo2, 34, "Helvetica-Bold", BLANCO)
        self.parrafo(M, 330, 400, subtitulo, 11.2, 16.4, color=BLANCO)

        self.texto(M, 512, "EN ESTA GUÍA", 7.4, "Helvetica-Bold", self.color)
        actual = 532
        for numero, (titulo, detalle) in enumerate(puntos, start=1):
            self.badge(M, actual, numero, 18, self.tinte, self.oscuro)
            self.texto(M + 27, actual + 9, titulo, 9.8, "Helvetica-Bold", TINTA)
            self.parrafo(M + 27, actual + 21, 440, detalle, 8.6, 11.8, color=GRIS)
            actual += 42

        c.setFillColor(self.tinte)
        c.roundRect(M, self.y(660 + 104), DER - M, 104, 10, stroke=0, fill=1)
        self.texto(
            M + 16, 682, "TU ACCESO DE DEMOSTRACIÓN", 7.2, "Helvetica-Bold", self.oscuro
        )
        self.texto(M + 16, 703, acceso[0], 11.2, "Helvetica-Bold", self.color)
        self.chip(M + 16, 713, f"ID {acceso[1]}", BLANCO, self.oscuro, 7.4, 17)
        self.chip(M + 78, 713, f"Clave {acceso[2]}", BLANCO, self.oscuro, 7.4, 17)
        self.texto(
            DER - 16,
            703,
            "Abre esta dirección en el navegador",
            7.4,
            "Helvetica",
            GRIS,
            "der",
        )
        self.parrafo(M + 16, 740, DER - M - 32, nota, 7.8, 10.4, color=GRIS)

    # ------------------------------------------------------------------- fin
    def guardar(self):
        self.c.save()


# --------------------------------------------------------------------------- USUARIO
def guia_usuario(ruta: str) -> None:
    g = Guia(ruta, "usuario", "Guía del Usuario", 6)
    g.pagina("Portada")
    g.portada(
        "Guía del",
        "Usuario",
        "Reserva una plaza de 1 a 2 horas en un solo paso, llega dentro de los 20 minutos "
        "y revisa tu saldo y tus créditos.",
        [
            (
                "Reservar sin elegir plaza",
                "La app asigna sola la plaza de mejor ajuste y cobra monto y garantía.",
            ),
            (
                "Llegar, cambiar o cancelar",
                "Tienes 20 minutos de tolerancia y puedes cambiar de plaza hasta 10 minutos antes.",
            ),
            (
                "Seguir tu saldo",
                "Mis reservas y Mi actividad muestran cada cobro, devolución y recargo.",
            ),
        ],
        ("http://localhost:8000", "3", "1234"),
        "Si pierdes la clave, en /solicitar eliges «Perdí mi clave» y Administración restablece el "
        "acceso. La guía usa la base de demostración: cliente 3 con saldo inicial de $20.000. "
        "Las cifras de las maquetas son ejemplos; la demo parte con los datos de prueba.",
    )
    g.pie()

    g.pagina("Entrar en tres pasos")
    y = g.titulo(
        "Paso 1 · Entrar",
        "Entrar en tres pasos",
        "La app del Usuario se abre en el navegador, en http://localhost:8000. No se instala nada: "
        "basta con que las tres apps estén andando (python demo.py) en la misma carpeta del proyecto.",
    )
    y = max(y, 168)
    g.paso(
        M,
        y + 4,
        1,
        "Abre la dirección",
        "Escribe localhost:8000 en el navegador. Verás la pantalla «Iniciar sesión».",
        240,
    )
    g.paso(
        M,
        y + 82,
        2,
        "Escribe tu ID y tu clave",
        "El ID se muestra al crear la cuenta o te lo entrega Administración. En la demo: 3 y 1234.",
        240,
    )
    g.paso(
        M,
        y + 160,
        3,
        "Pulsa Entrar",
        "La cabecera muestra tu nombre y tu saldo disponible; el menú queda arriba.",
        240,
    )

    ix, iy, iw = g.navegador(302, 160, 247, 286, "localhost:8000/ingresar")
    g.texto(ix, iy + 14, "Iniciar sesión", 13.5, "Helvetica-Bold", TINTA)
    yy = g.parrafo(
        ix,
        iy + 31,
        iw,
        "Ingresa con el ID y la clave que te entregó Administración.",
        7.4,
        10.2,
        color=GRIS,
    )
    g.parrafo(
        ix,
        yy + 3,
        iw,
        "¿No tienes cuenta o perdiste tu clave? Solicita acceso.",
        7.2,
        10,
        color=g.color,
    )
    yy = g.campo(ix, yy + 26, iw, "Número de cuenta", "3")
    yy = g.campo(ix, yy, iw, "Clave", "••••")
    g.boton(ix, yy + 4, iw, "Entrar")
    g.texto(
        ix,
        yy + 46,
        "Acceso de demostración: ID 3 · clave 1234",
        7.0,
        "Helvetica",
        GRIS_CLARO,
    )

    g.texto(M, 512, "TU MENÚ", 7.4, "Helvetica-Bold", g.color)
    for i, (titulo, texto) in enumerate(
        (
            ("Reservar", "Solicita la franja; la app consulta, asigna y cobra."),
            ("Mis reservas", "Estado, monto y cancelación con su crédito."),
            ("Mi actividad", "Movimientos y créditos de tu cuenta."),
        )
    ):
        x = M + i * 170
        g.caja(x, 528, 158, 84)
        g.texto(x + 13, 550, titulo, 10.4, "Helvetica-Bold", TINTA)
        g.parrafo(x + 13, 565, 132, texto, 8.2, 11.4, color=GRIS)
        if i == 0:
            g.c.setFillColor(g.color)
            g.c.roundRect(x, g.y(528 + 84), 158, 3.4, 1.7, stroke=0, fill=1)

    g.nota(
        M,
        632,
        DER - M,
        "En /solicitar eliges «Quiero una cuenta nueva», tu clave y tus datos. La cuenta se crea al "
        "enviar el formulario y nace sin plazas; si eres propietario, Administración vincula tu "
        "estacionamiento después.",
        "Cuenta nueva sin pasar por Administración",
        "info",
        "persona",
    )
    g.texto(
        M,
        742,
        "Si la app no abre, revisa que la terminal siga mostrando las tres direcciones.",
        7.5,
        "Helvetica-Oblique",
        GRIS_CLARO,
    )
    g.pie()

    g.pagina("Reservar en un solo paso")
    y = g.titulo(
        "Paso 2 · Reservar",
        "Reservar en un solo paso",
        "Eliges la franja y la app hace el resto: consulta la disponibilidad, asigna la plaza de mejor "
        "ajuste y descuenta el monto y la garantía. No tienes que escoger plaza.",
    )
    y = max(y, 166)

    ix, iy, iw = g.navegador(M, y, 292, 232, "localhost:8000/reservar")
    g.texto(ix, iy + 12, "Solicitar reserva", 12.5, "Helvetica-Bold", TINTA)
    g.parrafo(
        ix,
        iy + 28,
        iw,
        "De 60 a 120 minutos, desde 15 minutos y hasta 7 días antes.",
        7.2,
        9.8,
        color=GRIS,
    )
    f1 = iy + 54
    yy = g.campo(ix, f1, iw, "Inicio", "20-11-2026 15:00")
    g.badge(ix + iw - 24, f1 - 2, 1, 16, g.color)
    f2 = yy
    yy = g.campo(ix, f2, iw, "Término", "20-11-2026 17:00")
    g.badge(ix + iw - 24, f2 - 2, 2, 16, g.color)
    g.boton(ix, yy + 2, iw, "Solicitar reserva")
    g.badge(ix + iw - 24, yy + 3, 3, 16, BLANCO, g.color)

    g.texto(360, y + 4, "QUÉ SIGNIFICA CADA CAMPO", 7.2, "Helvetica-Bold", g.color)
    g.badge(360, y + 18, 1, 18, g.color)
    g.texto(386, y + 31, "Inicio", 9.6, "Helvetica-Bold", TINTA)
    g.parrafo(
        386,
        y + 45,
        158,
        "Desde 15 minutos y hasta 7 días antes. La reserva dura entre 60 y "
        "120 minutos.",
        8.0,
        11.2,
        color=GRIS,
    )
    g.badge(360, y + 92, 2, 18, g.color)
    g.texto(386, y + 105, "Término", 9.6, "Helvetica-Bold", TINTA)
    g.parrafo(
        386,
        y + 119,
        158,
        "Posterior al inicio. Se cobra por bloque de 30 minutos según la "
        "banda horaria.",
        8.0,
        11.2,
        color=GRIS,
    )
    g.badge(360, y + 166, 3, 18, g.color)
    g.texto(386, y + 179, "Solicitar reserva", 9.6, "Helvetica-Bold", TINTA)
    g.parrafo(
        386,
        y + 193,
        158,
        "Consulta, asigna y cobra en el mismo paso: monto más el 50 % de garantía.",
        8.0,
        11.2,
        color=GRIS,
    )

    g.nota(
        M,
        456,
        DER - M,
        "Si no hay plaza libre en esa franja, la reserva queda pendiente y no se cobra nada. "
        "Administración puede reacomodarla o rechazarla; tú ves el motivo en Mis reservas.",
        "Sin plaza no hay cobro",
        "aviso",
        "alerta",
    )

    g.texto(M, 548, "LO QUE HACE LA APP POR TI", 7.4, "Helvetica-Bold", g.color)
    for i, (icono, titulo, texto) in enumerate(
        (
            (
                "auto",
                "Mejor ajuste",
                "Compara las plazas cuya ventana calza con tu franja y elige la que deja menos hueco.",
            ),
            (
                "reloj",
                "Colchón de 30 min",
                "Entre dos usos de la misma plaza quedan 30 minutos para entrar y salir.",
            ),
            (
                "moneda",
                "Cobro atómico",
                "Monto y garantía se descuentan solo si la plaza se asigna; si falla, no se cobra.",
            ),
        )
    ):
        g.tarjeta_icono(M + i * 170, 562, 158, 106, icono, titulo, texto)

    g.caja(M, 690, DER - M, 44, SUAVE, LINEA, 7, sombra=False)
    g.texto(M + 14, 707, "EJEMPLO EN HORA PUNTA", 7.0, "Helvetica-Bold", g.color)
    g.texto(
        M + 14,
        722,
        "15:00 a 17:00 = 4 bloques de $900: base $3.600 + garantía $1.800 = $5.400. "
        "Al llegar a tiempo, la garantía vuelve como crédito.",
        7.8,
        "Helvetica",
        GRIS,
    )
    g.pie()

    g.pagina("Llegar, cambiar y cancelar")
    y = g.titulo(
        "Paso 3 · Durante la reserva",
        "Llegar, cambiar y cancelar",
        "Tu reserva tiene cuatro momentos. La app te acompaña en cada uno y deja registro en Mi actividad.",
    )
    y = max(y, 164)

    nodos = (
        (96, "Reservas", "La app confirma la plaza y el monto."),
        (224, "Llegas", "Registra tu llegada dentro de los 20 minutos."),
        (352, "Usas la plaza", "De 1 a 2 horas, con 30 minutos de colchón."),
        (480, "Sales", "Administración cierra la reserva y cobra el recargo."),
    )
    g.linea(96, y + 50, 480, y + 50, HexColor("#c5d2de"), 1.4)
    for x, titulo, detalle in nodos:
        g.c.setFillColor(BLANCO)
        g.c.setStrokeColor(g.color)
        g.c.setLineWidth(1.6)
        g.c.circle(x, g.y(y + 50), 5.2, stroke=1, fill=1)
        g.c.setFillColor(g.color)
        g.c.circle(x, g.y(y + 50), 2.2, stroke=0, fill=1)
        g.texto(x, y + 34, titulo, 8.6, "Helvetica-Bold", TINTA, "centro")
        g.parrafo(x - 52, y + 72, 104, detalle, 7.4, 10.2, color=GRIS, alinear="centro")

    tarjetas = (
        (
            "check",
            "Registrar llegada",
            "En Mis reservas, dentro de los 20 minutos desde el inicio. La garantía vuelve a tu saldo "
            "como crédito; si llegas antes, también.",
        ),
        (
            "auto",
            "Cambiar de plaza",
            "Hasta 10 minutos antes del inicio y sin costo. La app te mueve a la plaza de mejor ajuste "
            "disponible.",
        ),
        (
            "flecha",
            "Cancelar reserva",
            "100 % hasta 1 hora antes; 50 % desde ahí; 0 % al inicio. Una solicitud pendiente no genera "
            "crédito.",
        ),
    )
    for i, (icono, titulo, texto) in enumerate(tarjetas):
        g.tarjeta_icono(M + i * 170, y + 104, 158, 132, icono, titulo, texto)

    g.nota(
        M,
        y + 250,
        DER - M,
        "Si no llegas, Administración registra la no presentación: se retiene la garantía y el monto "
        "de la reserva queda como crédito. No pierdes todo, pero tampoco recuperas la garantía.",
        "Si no llegas",
        "aviso",
        "alerta",
    )

    g.caja(M, y + 320, DER - M, 86)
    g.texto(M + 16, y + 342, "CHECKLIST DEL DÍA", 7.4, "Helvetica-Bold", g.color)
    for i, texto in enumerate(
        (
            "Llega dentro de los 20 minutos y registra la llegada.",
            "Si necesitas otra plaza, cámbiala antes de los 10 minutos.",
            "Revisa en Mi actividad que el crédito aparezca.",
        )
    ):
        g.dibujar_icono("check", M + 18, y + 354 + i * 16, 9, VERDE, 1.4)
        g.texto(M + 33, y + 363 + i * 16, texto, 8.4, "Helvetica", GRIS)

    g.texto(M, 620, "LAS CIFRAS QUE DEBES RECORDAR", 7.2, "Helvetica-Bold", g.color)
    for i, (valor, texto) in enumerate(
        (
            ("60–120 min", "Duración de la reserva"),
            ("20 min", "Tolerancia de llegada"),
            ("10 min", "Para cambiar de plaza"),
            ("30 min", "Colchón entre usos"),
        )
    ):
        x = M + i * 127
        g.caja(x, 632, 117, 62, BLANCO, LINEA, 7, sombra=False)
        g.texto(x + 10, 656, valor, 12.6, "Helvetica-Bold", g.color)
        g.parrafo(x + 10, 670, 97, texto, 6.9, 9.2, color=GRIS)
    g.pie()

    g.pagina("Tu saldo y tu historial")
    y = g.titulo(
        "Paso 4 · Tu cuenta",
        "Tu saldo y tu historial",
        "La cabecera muestra tu saldo disponible. Cada reserva descuenta el monto y la garantía; cada "
        "devolución entra como crédito y queda en Mi actividad.",
    )
    y = max(y, 164)

    g.texto(M, y + 2, "MIS RESERVAS", 7.4, "Helvetica-Bold", g.color)
    y = g.tabla(
        M,
        y + 10,
        310,
        ("#", "Plaza", "Horario", "Estado", "Monto", "Garantía"),
        (
            ("12", "Plaza 1", "20-11 15:00", "Confirmada", "$3.600", "$1.800"),
            ("11", "Plaza 2", "19-11 09:00", "Finalizada", "$1.800", "$0"),
            ("10", "—", "18-11 18:00", "Cancelada", "$1.200", "$0"),
        ),
        (0.35, 0.9, 1.45, 0.95, 0.8, 0.8),
        7.4,
        resaltar=0,
    )
    g.texto(
        M,
        y + 14,
        "La tabla separa monto y garantía; la garantía se devuelve al registrar la llegada.",
        7.2,
        "Helvetica-Oblique",
        GRIS_CLARO,
    )

    g.texto(378, 198, "CÓMO SE LEE EL MONTO", 7.2, "Helvetica-Bold", g.color)
    conceptos = (
        ("Monto", "Precio de la franja según la banda horaria."),
        ("Garantía", "50 % del monto, mínimo $500; vuelve al llegar."),
        ("Recargo", "$60 por minuto desde el minuto 6 de atraso."),
        ("Crédito", "Devolución por llegada, cancelación o reubicación."),
    )
    for i, (nombre, detalle) in enumerate(conceptos):
        yy = 214 + i * 48
        g.texto(378, yy + 9, nombre, 8.8, "Helvetica-Bold", TINTA)
        g.parrafo(378, yy + 21, 168, detalle, 7.6, 10.4, color=GRIS)

    g.texto(M, 420, "MOVIMIENTOS DE SALDO", 7.4, "Helvetica-Bold", g.color)
    g.caja(M, 432, 300, 138)
    eventos = (
        ("Hoy 15:02", "Garantía devuelta", "+$1.800"),
        ("Hoy 14:58", "Pago de reserva", "−$5.400"),
        ("Ayer 18:20", "Recarga de saldo", "+$20.000"),
    )
    for i, (hora, evento, valor) in enumerate(eventos):
        yy = 452 + i * 38
        g.c.setFillColor(g.color if i == 0 else HexColor("#b9c7d5"))
        g.c.circle(M + 16, g.y(yy + 4), 3.2, stroke=0, fill=1)
        g.texto(M + 28, yy + 7, evento, 8.6, "Helvetica-Bold", TINTA)
        g.texto(M + 28, yy + 20, hora, 7.4, "Helvetica", GRIS_CLARO)
        g.texto(M + 284, yy + 7, valor, 8.8, "Helvetica-Bold", g.color, "der")

    g.nota(
        366,
        432,
        183,
        "El saldo se carga en Administración: la app no pide tarjeta. Si te quedas sin saldo, pide "
        "una recarga antes de reservar.",
        "Sin pasarela de pago",
        "info",
        "moneda",
    )

    g.texto(M, 600, "CÓMO SE FORMA EL TOTAL", 7.2, "Helvetica-Bold", g.color)
    cajas = (
        ("Monto", "$3.600", BLANCO, TINTA),
        ("Garantía", "$1.800", BLANCO, TINTA),
        ("Total reservado", "$5.400", g.color, BLANCO),
        ("Crédito al cancelar", "$5.400", VERDE_F, VERDE),
        ("Pagado", "$0", SUAVE, TINTA),
    )
    for i, (etiqueta, valor, fondo, color_texto) in enumerate(cajas):
        x = M + i * 100
        g.caja(
            x,
            612,
            84,
            64,
            fondo,
            g.color if i == 2 else LINEA,
            7,
            0.8 if i == 2 else 0.6,
            sombra=False,
        )
        g.texto(
            x + 9, 630, etiqueta, 6.6, "Helvetica-Bold", color_texto if i == 2 else GRIS
        )
        g.texto(x + 9, 654, valor, 12.4, "Helvetica-Bold", color_texto)
    for x, signo in ((138, "+"), (238, "="), (338, "–"), (438, "=")):
        g.texto(x, 650, signo, 12, "Helvetica-Bold", GRIS, "centro")

    g.parrafo(
        M,
        696,
        DER - M,
        "Ejemplo con la franja de 15:00 a 17:00. Si cancelas antes de la hora, el crédito cubre "
        "el total y el pago neto queda en $0. Si no llegas, se retiene la garantía y el monto "
        "vuelve como crédito.",
        7.8,
        10.6,
        color=GRIS,
    )
    g.pie()

    g.pagina("Qué pasa si")
    y = g.titulo(
        "Cierre · Contingencias",
        "Qué pasa si...",
        "Las seis situaciones que más aparecen durante la demo, con la acción concreta que debes tomar.",
    )
    y = max(y, 164)
    y = g.tabla(
        M,
        y,
        DER - M,
        ("Si te pasa esto", "Qué hacer"),
        (
            (
                "No hay plaza en esa franja",
                "La reserva queda pendiente y sin cobro. Administración puede reacomodarla o rechazarla.",
            ),
            (
                "Llegas después de 20 minutos",
                "Administración puede registrar la no presentación: retiene la garantía y deja el monto como crédito.",
            ),
            (
                "Quieres otra plaza",
                "Usa Cambiar de plaza hasta 10 minutos antes del inicio; después, la plaza queda fija.",
            ),
            (
                "Cancelas",
                "100 % hasta 1 hora antes, 50 % desde ahí y 0 % al inicio. El crédito aparece en Mi actividad.",
            ),
            (
                "Te quedas más tiempo",
                "La salida cobra $60 por minuto desde el minuto 6 de atraso.",
            ),
            (
                "Olvidaste la clave",
                "En /solicitar elige «Perdí mi clave»; Administración revisa y restablece el acceso.",
            ),
        ),
        (0.85, 2.2),
        8.4,
        alto_min=27,
    )
    y += 20

    g.caja(M, y, 290, 170)
    g.texto(M + 16, y + 22, "ANTES DE ENTRAR", 7.4, "Helvetica-Bold", g.color)
    for i, texto in enumerate(
        (
            "Ten a mano tu ID y tu clave.",
            "Comprueba que las tres apps estén andando.",
            "Revisa tu saldo en la cabecera.",
            "Elige una franja realista, de 1 a 2 horas.",
        )
    ):
        g.dibujar_icono("check", M + 18, y + 38 + i * 30, 10, VERDE, 1.5)
        g.texto(M + 34, y + 47 + i * 30, texto, 8.4, "Helvetica", GRIS)

    g.caja(366, y, 183, 170, g.tinte, g.color, 9, 0.6, sombra=False)
    g.texto(382, y + 22, "ACCESO DE DEMO", 7.2, "Helvetica-Bold", g.oscuro)
    g.texto(382, y + 44, "localhost:8000", 10.4, "Helvetica-Bold", g.color)
    g.chip(382, y + 56, "ID 3", BLANCO, g.oscuro)
    g.chip(440, y + 56, "Clave 1234", BLANCO, g.oscuro)
    g.parrafo(
        382,
        y + 94,
        150,
        "La base de demostración trae $20.000 de saldo para la primera reserva.",
        7.6,
        10.4,
        color=GRIS,
    )

    g.caja(M, y + 210, DER - M, 86, SUAVE, LINEA, 8, sombra=False)
    g.texto(M + 16, y + 232, "TU PAPEL EN LA DEMO", 7.2, "Helvetica-Bold", g.color)
    g.parrafo(
        M + 16,
        y + 248,
        DER - M - 32,
        "Muestra una reserva confirmada, el cambio de plaza y una cancelación con crédito. Cierra "
        "en Mi actividad para probar que cada movimiento quedó registrado.",
        8.3,
        11.6,
        color=GRIS,
    )
    g.pie()
    g.guardar()


# ----------------------------------------------------------------------- PROPIETARIO
def guia_propietario(ruta: str) -> None:
    g = Guia(ruta, "propietario", "Guía del Propietario", 6)
    g.pagina("Portada")
    g.portada(
        "Guía del",
        "Propietario",
        "Ofrece tu plaza, declara los días y horas en que está disponible y sigue tus ingresos, "
        "reservas y utilización desde el dashboard.",
        [
            (
                "Publicar y retirar tu oferta",
                "Tú decides cuándo la plaza acepta reservas nuevas.",
            ),
            (
                "Horario por día",
                "Marca los días y la ventana; «Todos» aplica el mismo horario a la semana.",
            ),
            (
                "Dashboard de 5 KPI",
                "Ingresos, reservas, horas, utilización y contingencias, con filtros.",
            ),
        ],
        ("http://localhost:8001", "2", "1234"),
        "El Propietario 1 (ID 1) es dueño de la Plaza 1 y también tiene acceso, para la demo de dos ventanas. "
        "Una cuenta nueva nace sin plazas: Administración vincula el estacionamiento. "
        "Las cifras de las maquetas son ejemplos.",
    )
    g.pie()

    g.pagina("Entrar y leer tus plazas")
    y = g.titulo(
        "Paso 1 · Entrar",
        "Entrar y leer tus plazas",
        "La app del Propietario se abre en http://localhost:8001. Cada propietario ve solo sus plazas, "
        "sus reservas y su dashboard.",
    )
    y = max(y, 168)
    g.paso(
        M,
        y + 4,
        1,
        "Abre localhost:8001",
        "Es una app distinta de la del Usuario: misma base, otra ventana.",
        240,
    )
    g.paso(
        M,
        y + 78,
        2,
        "Escribe tu ID y tu clave",
        "En la demo: ID 2 y clave 1234, dueño de la Plaza 2. El ID 1 es el otro propietario.",
        240,
    )
    g.paso(
        M,
        y + 152,
        3,
        "Entra y revisa Mis plazas",
        "Verás el estado de cada plaza y si tiene horario declarado.",
        240,
    )

    ix, iy, iw = g.navegador(302, 160, 247, 300, "localhost:8001/ingresar")
    g.texto(ix, iy + 14, "Iniciar sesión", 13.5, "Helvetica-Bold", TINTA)
    yy = g.parrafo(
        ix,
        iy + 31,
        iw,
        "Ingresa con el ID y la clave que te entregó Administración.",
        7.4,
        10.2,
        color=GRIS,
    )
    yy = g.campo(ix, yy + 30, iw, "Número de cuenta", "2")
    yy = g.campo(ix, yy, iw, "Clave", "••••")
    g.boton(ix, yy + 4, iw, "Entrar")
    g.texto(
        ix,
        yy + 46,
        "Acceso de demostración: ID 2 · clave 1234",
        7.0,
        "Helvetica",
        GRIS_CLARO,
    )

    g.texto(M, 500, "CÓMO LEER EL ESTADO DE UNA PLAZA", 7.4, "Helvetica-Bold", g.color)
    y = g.tabla(
        M,
        512,
        DER - M,
        ("Estado", "Qué significa"),
        (
            ("Ofrecida", "Acepta reservas dentro del horario declarado."),
            (
                "Sin oferta",
                "No aparece en Asignar ni acepta reservas nuevas; las ya confirmadas se mantienen.",
            ),
            ("Ocupada", "Tiene una reserva en curso en este momento."),
            ("Bloqueo activo", "Franja que bloqueaste y que está vigente ahora."),
            ("Sin salida", "La reserva terminó y Administración aún no la cierra."),
        ),
        (0.55, 2.5),
        8.4,
    )
    g.nota(
        M,
        y + 18,
        DER - M,
        "Si no ves una plaza en tu cuenta, pide a Administración que la vincule: una cuenta nueva "
        "nace sin plazas y la vinculación no la publica.",
        "Plaza nueva, sin oferta",
        "info",
        "pin",
    )

    g.texto(M, 746, "TU MENÚ", 6.8, "Helvetica-Bold", g.color)
    x = M + 52
    for texto in ("Mis plazas", "Bloqueos", "Reservas y actividad", "Dashboard"):
        ancho = g.chip(x, 735, texto, g.tinte, g.oscuro, 6.8, 17, 6)
        x += ancho + 6
    g.pie()

    g.pagina("Ofrecer y declarar horario")
    y = g.titulo(
        "Paso 2 · Tu oferta",
        "Ofrecer y declarar horario",
        "Tu oferta tiene dos piezas: el estado de la plaza y la ventana en que se puede reservar. Las "
        "dos se administran en Mis plazas.",
    )
    y = max(y, 166)

    g.caja(M, y, 230, 196)
    g.badge(M + 16, y + 16, 1, 20)
    g.texto(M + 42, y + 30, "Ofrecer la plaza", 10.6, "Helvetica-Bold", TINTA)
    yy = g.seleccion(M + 16, y + 48, 198, "Plaza", "#2 · Plaza 2 · Nivel -1")
    g.boton(M + 16, yy + 4, 198, "Ofrecer plaza")
    g.parrafo(
        M + 16,
        yy + 38,
        198,
        "Retirar oferta deja de aceptar reservas nuevas; las confirmadas "
        "se mantienen y los bloqueos programados se conservan.",
        7.8,
        10.8,
        color=GRIS,
    )

    g.caja(300, y, 249, 196)
    g.badge(316, y + 16, 2, 20)
    g.texto(342, y + 30, "Declarar el horario", 10.6, "Helvetica-Bold", TINTA)
    dias = ("L", "M", "X", "J", "V", "S", "D")
    for i, dia in enumerate(dias):
        x = 316 + i * 24
        activo = i < 5
        g.c.setFillColor(g.color if activo else BLANCO)
        g.c.setStrokeColor(g.color if activo else HexColor("#b9c7d5"))
        g.c.setLineWidth(0.8)
        g.c.roundRect(x, g.y(y + 62 + 20), 20, 20, 4, stroke=1, fill=1)
        g.texto(
            x + 10,
            y + 76,
            dia,
            7.8,
            "Helvetica-Bold",
            BLANCO if activo else GRIS,
            "centro",
        )
    g.chip(316 + 7 * 24 + 4, y + 63, "Todos", g.tinte, g.oscuro, 6.8, 18, 6)
    g.texto(316, y + 92, "Desde", 7.1, "Helvetica-Bold", GRIS)
    g.c.setFillColor(BLANCO)
    g.c.setStrokeColor(LINEA)
    g.c.roundRect(316, g.y(y + 118), 96, 20, 4, stroke=1, fill=1)
    g.texto(323, y + 111, "08:00", 8.8, "Helvetica", TINTA)
    g.texto(424, y + 92, "Hasta", 7.1, "Helvetica-Bold", GRIS)
    g.c.setFillColor(BLANCO)
    g.c.setStrokeColor(LINEA)
    g.c.roundRect(424, g.y(y + 118), 96, 20, 4, stroke=1, fill=1)
    g.texto(431, y + 111, "16:00", 8.8, "Helvetica", TINTA)
    g.boton(316, y + 132, 204, "Definir horario disponible")
    g.texto(
        316,
        y + 170,
        "Sin horario declarado: se ofrece las 24 horas.",
        7.2,
        "Helvetica",
        GRIS_CLARO,
    )

    g.nota(
        M,
        y + 212,
        230,
        "Marca uno o varios días. «Todos» aplica la misma ventana a la semana completa.",
        "Atajo de la semana",
        "info",
        "calendario",
    )
    g.nota(
        300,
        y + 212,
        249,
        "Quitar el horario de días puntuales: si no queda ningún día, la plaza vuelve a 24 horas; "
        "si quedan otros, los retirados se cierran.",
        "Quitar horario",
        "aviso",
        "reloj",
    )

    g.texto(
        M, y + 300, "CÓMO SE VE UNA SEMANA DECLARADA", 7.4, "Helvetica-Bold", g.color
    )
    base = y + 316
    g.linea(M, base + 48, DER, base + 48, LINEA, 0.8)
    for i, dia in enumerate(("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")):
        x = M + i * 71
        g.texto(x + 30, base + 60, dia, 7.6, "Helvetica-Bold", GRIS, "centro")
        if i < 5:
            g.c.setFillColor(g.tinte)
            g.c.roundRect(x + 4, g.y(base + 44), 52, 30, 4, stroke=0, fill=1)
            g.texto(
                x + 30, base + 30, "08–16", 7.2, "Helvetica-Bold", g.oscuro, "centro"
            )
        else:
            g.texto(
                x + 30, base + 30, "sin ventana", 7.0, "Helvetica", GRIS_CLARO, "centro"
            )

    g.caja(M, y + 396, DER - M, 60, SUAVE, LINEA, 7, sombra=False)
    g.texto(M + 14, y + 414, "EJEMPLO", 6.8, "Helvetica-Bold", g.color)
    g.parrafo(
        M + 14,
        y + 430,
        DER - M - 28,
        "Lunes de 08:00 a 16:00 deja 8 horas de ventana: caben cuatro reservas de 2 horas, con "
        "30 minutos de colchón entre usos. Fuera de la ventana la plaza no se ofrece ni se asigna.",
        8.0,
        10.8,
        color=GRIS,
    )

    g.texto(
        M,
        660,
        "CÓMO SE ACOMODAN DOS RESERVAS EN ESA VENTANA",
        7.2,
        "Helvetica-Bold",
        g.color,
    )
    bx, bw = M, DER - M
    g.c.setFillColor(SUAVE)
    g.c.roundRect(bx, g.y(688 + 22), bw, 22, 4, stroke=0, fill=1)
    g.c.setFillColor(g.color)
    g.c.roundRect(bx + 62.5, g.y(688 + 22), 125, 22, 3, stroke=0, fill=1)
    g.c.setFillColor(g.tinte)
    g.c.roundRect(bx + 218.75, g.y(688 + 22), 125, 22, 3, stroke=0, fill=1)
    g.texto(bx + 125, 703, "09:00–11:00", 6.6, "Helvetica-Bold", BLANCO, "centro")
    g.texto(bx + 281, 703, "11:30–13:30", 6.6, "Helvetica-Bold", g.oscuro, "centro")
    for hora in (8, 10, 12, 14, 16):
        x = bx + (hora - 8) / 8 * bw
        g.texto(
            x,
            726,
            f"{hora:02d}:00",
            6.4,
            "Helvetica",
            GRIS_CLARO,
            "izq" if hora == 8 else ("der" if hora == 16 else "centro"),
        )
    g.linea(bx + 187.5, 714, bx + 187.5, 734, AVISO, 0.8)
    g.linea(bx + 218.75, 714, bx + 218.75, 734, AVISO, 0.8)
    g.texto(bx + 203, 746, "colchón 30 min", 6.2, "Helvetica-Bold", AVISO, "centro")
    g.pie()

    g.pagina("Bloquear o recuperar")
    y = g.titulo(
        "Paso 3 · Cuando necesitas la plaza",
        "Bloquear o recuperar",
        "No hace falta retirar la oferta: bloqueas una franja o recuperas la plaza durante una reserva. "
        "La app reacomoda a los clientes afectados.",
    )
    y = max(y, 166)

    g.caja(M, y, 244, 204)
    g.badge(M + 16, y + 16, 1, 20)
    g.texto(M + 42, y + 30, "Bloquear por horario", 10.6, "Helvetica-Bold", TINTA)
    g.seleccion(M + 16, y + 46, 212, "Plaza", "#2 · Plaza 2")
    g.c.setFillColor(BLANCO)
    g.c.setStrokeColor(LINEA)
    g.c.setLineWidth(0.7)
    g.c.roundRect(M + 16, g.y(y + 118), 102, 20, 4, stroke=1, fill=1)
    g.c.roundRect(M + 126, g.y(y + 118), 102, 20, 4, stroke=1, fill=1)
    g.texto(M + 16, y + 92, "Desde", 7.1, "Helvetica-Bold", GRIS)
    g.texto(M + 126, y + 92, "Hasta", 7.1, "Helvetica-Bold", GRIS)
    g.texto(M + 23, y + 111, "20-11 15:00", 8.2, "Helvetica", TINTA)
    g.texto(M + 133, y + 111, "20-11 17:00", 8.2, "Helvetica", TINTA)
    g.texto(M + 16, y + 134, "Motivo (opcional): «Uso propio»", 7.4, "Helvetica", GRIS)
    g.boton(M + 16, y + 144, 212, "Bloquear por horario")
    g.parrafo(
        M + 16,
        y + 178,
        212,
        "Las reservas afectadas se reubican o se cancelan con reembolso.",
        7.3,
        9.8,
        color=GRIS,
    )

    g.caja(300, y, 249, 204)
    g.badge(316, y + 16, 2, 20)
    g.texto(342, y + 30, "Vuelvo ahora", 10.6, "Helvetica-Bold", TINTA)
    g.parrafo(
        316,
        y + 50,
        217,
        "Recupera tu plaza durante una reserva en curso: reubica o cancela la "
        "reserva y abona el crédito que corresponda. No se puede deshacer.",
        8.0,
        11.0,
        color=GRIS,
    )
    g.seleccion(316, y + 104, 217, "Plaza", "#2 · Plaza 2 · Ocupada")
    g.boton(316, y + 156, 217, "Vuelvo ahora", principal=False)
    g.texto(
        316,
        y + 190,
        "Solo con reserva en curso; si no, usa Bloquear.",
        7.2,
        "Helvetica",
        GRIS_CLARO,
    )

    g.texto(
        M, y + 220, "QUÉ PASA CON LA RESERVA AFECTADA", 7.4, "Helvetica-Bold", g.color
    )
    fy = y + 234
    g.caja(M, fy, 132, 54, SUAVE, LINEA, 7, sombra=False)
    g.texto(M + 66, fy + 24, "Reserva", 8.8, "Helvetica-Bold", TINTA, "centro")
    g.texto(M + 66, fy + 38, "en la franja", 8.8, "Helvetica-Bold", TINTA, "centro")
    g.flecha(M + 140, fy + 27, M + 174, fy + 27)
    g.caja(M + 182, fy, 132, 54, SUAVE, LINEA, 7, sombra=False)
    g.texto(M + 248, fy + 24, "¿Comodín", 8.8, "Helvetica-Bold", TINTA, "centro")
    g.texto(M + 248, fy + 38, "libre?", 8.8, "Helvetica-Bold", TINTA, "centro")
    g.linea(M + 314, fy + 27, M + 330, fy + 27, GRIS, 1)
    g.linea(M + 330, fy + 8, M + 330, fy + 54, GRIS, 1)
    g.linea(M + 330, fy + 8, M + 338, fy + 8, GRIS, 1)
    g.linea(M + 330, fy + 54, M + 338, fy + 54, GRIS, 1)
    g.caja(M + 338, fy - 12, 160, 40, VERDE_F, VERDE, 6, 0.6, sombra=False)
    g.texto(
        M + 346, fy + 12, "Sí: reubicada en el comodín", 7.6, "Helvetica-Bold", VERDE
    )
    g.caja(M + 338, fy + 34, 160, 40, AVISO_F, AVISO, 6, 0.6, sombra=False)
    g.texto(M + 346, fy + 58, "No: cancelada y crédito", 7.6, "Helvetica-Bold", AVISO)

    g.texto(M, 520, "BLOQUEOS VIGENTES Y FUTUROS", 7.4, "Helvetica-Bold", g.color)
    g.tabla(
        M,
        532,
        DER - M,
        ("#", "Plaza", "Inicio", "Fin", "Motivo"),
        (
            ("4", "2", "20-11 15:00", "20-11 17:00", "Uso propio"),
            ("5", "2", "22-11 09:00", "22-11 12:00", "Trámite"),
        ),
        (0.4, 0.6, 1.3, 1.3, 1.5),
        7.9,
    )
    g.nota(
        M,
        630,
        DER - M,
        "Cada bloqueo y cada recuperación queda en Reservas y actividad y en el historial. "
        "Retira un bloqueo puntual desde la tabla de Bloqueos.",
        "Todo queda registrado",
        "info",
        "reloj",
    )
    g.pie()

    g.pagina("Tu dashboard")
    y = g.titulo(
        "Paso 4 · Tus números",
        "Tu dashboard",
        "El dashboard resume tu oferta y tu operación. Filtra por 7, 30 o 90 días y, si tienes varias "
        "plazas, por plaza.",
    )
    y = max(y, 164)

    kpis = (
        ("Ingresos del periodo", "$186.400", "tu 70 %: $130.480"),
        ("Reservas recibidas", "42", "reservas no canceladas"),
        ("Horas vendidas", "63,5 h", "suma de las franjas"),
        ("Utilización de tu oferta", "38,2 %", "horas vendidas / ofrecidas"),
        ("Cancelaciones y ausencias", "3", "2 canceladas, 1 sin llegada"),
    )
    for i, (nombre, valor, detalle) in enumerate(kpis):
        x = M + i * 101
        g.caja(x, y, 95, 72)
        g.parrafo(x + 9, y + 14, 78, nombre, 6.7, 8.6, color=GRIS)
        g.texto(x + 9, y + 46, valor, 14.5, "Helvetica-Bold", g.color)
        g.parrafo(x + 9, y + 58, 80, detalle, 6.2, 8.0, color=GRIS_CLARO)

    fy = y + 86
    g.chip(M, fy, "7 días", g.color, BLANCO, 7.0, 17)
    g.chip(M + 54, fy, "30 días", g.tinte, g.oscuro, 7.0, 17)
    g.chip(M + 112, fy, "90 días", g.tinte, g.oscuro, 7.0, 17)
    g.texto(M + 170, fy + 12, "Plaza: todas", 7.6, "Helvetica", GRIS)
    g.texto(
        DER, fy + 12, "cifras de ejemplo", 6.4, "Helvetica-Oblique", GRIS_CLARO, "der"
    )

    g.texto(M, fy + 34, "INGRESOS POR SEMANA", 7.2, "Helvetica-Bold", g.color)
    g.barras_v(
        M,
        fy + 44,
        286,
        146,
        (38, 52, 47, 61, 44, 58),
        ("S1", "S2", "S3", "S4", "S5", "S6"),
    )
    g.texto(348, fy + 34, "RESERVAS POR BANDA", 7.2, "Helvetica-Bold", g.color)
    g.barras_h(
        348,
        fy + 50,
        201,
        (("Punta oficina", 19), ("Valle AM", 9), ("Valle PM", 10), ("Nocturna", 4)),
        ancho_etiqueta=62,
    )

    g.texto(M, fy + 210, "PRÓXIMAS RESERVAS", 7.2, "Helvetica-Bold", g.color)
    g.tabla(
        M,
        fy + 220,
        DER - M,
        ("Plaza", "Inicio", "Fin", "Estado", "Monto"),
        (
            ("Plaza 2", "20-11 15:00", "20-11 17:00", "confirmada", "$3.600"),
            ("Plaza 2", "21-11 09:00", "21-11 11:00", "confirmada", "$2.400"),
        ),
        (1.0, 1.15, 1.15, 1.0, 0.9),
        7.9,
    )
    g.texto(
        M,
        fy + 302,
        "Los KPI se recalculan al consultar; el 70 % es tu parte del reparto 70/15/15.",
        7.2,
        "Helvetica-Oblique",
        GRIS_CLARO,
    )

    g.texto(M, 610, "QUÉ MIRAR EN CADA FILTRO", 7.2, "Helvetica-Bold", g.color)
    for i, (titulo, texto) in enumerate(
        (
            ("7 días", "Operación de la semana: qué se vendió y qué quedó libre."),
            ("30 días", "Cierre del mes: ingresos, utilización y ausencias."),
            ("90 días", "Tendencia: compara bandas y estacionalidad."),
        )
    ):
        x = M + i * 170
        g.caja(x, 622, 158, 72, SUAVE, LINEA, 7, sombra=False)
        g.texto(x + 12, 642, titulo, 9.2, "Helvetica-Bold", TINTA)
        g.parrafo(x + 12, 656, 134, texto, 7.0, 9.4, color=GRIS)
    g.pie()

    g.pagina("Qué pasa si")
    y = g.titulo(
        "Cierre · Contingencias",
        "Qué pasa si...",
        "Las situaciones que más aparecen al administrar tus plazas y la respuesta concreta.",
    )
    y = max(y, 164)
    y = g.tabla(
        M,
        y,
        DER - M,
        ("Si te pasa esto", "Qué hacer"),
        (
            (
                "No aparecen reservas",
                "Revisa que la plaza esté ofrecida y que la franja caiga dentro del horario declarado.",
            ),
            (
                "Quieres cerrar un día completo",
                "Quita el horario de ese día o bloquéalo; si no queda ningún día, la plaza vuelve a 24 horas.",
            ),
            (
                "Una reserva ocupa tu plaza",
                "Bloquear reubica o cancela; «Vuelvo ahora» recupera durante el uso.",
            ),
            (
                "El ingreso no coincide",
                "Revisa el filtro de días, el de plaza y el reparto del 70 %.",
            ),
            (
                "Tu plaza no aparece en Asignar",
                "Está sin oferta o bloqueada; ofrécela de nuevo desde Mis plazas.",
            ),
            (
                "Cambiaste el nombre",
                "Editar datos conserva lo que dejes vacío; el cambio se ve al instante.",
            ),
        ),
        (0.85, 2.2),
        8.4,
        alto_min=27,
    )
    y += 20

    g.caja(M, y, 300, 175)
    g.texto(M + 16, y + 22, "BUENAS PRÁCTICAS", 7.4, "Helvetica-Bold", g.color)
    for i, texto in enumerate(
        (
            "Declara horarios reales: fuera de ellos no se asigna.",
            "Bloquea con motivo: queda en el historial.",
            "Revisa el dashboard antes de la presentación.",
            "No retires la oferta con reservas confirmadas.",
        )
    ):
        g.dibujar_icono("check", M + 18, y + 38 + i * 30, 10, VERDE, 1.5)
        g.parrafo(M + 34, y + 47 + i * 30, 250, texto, 8.0, 10.8, color=GRIS)

    g.caja(360, y, 189, 175, g.tinte, g.color, 9, 0.6, sombra=False)
    g.texto(376, y + 22, "ACCESO DE DEMO", 7.2, "Helvetica-Bold", g.oscuro)
    g.texto(376, y + 44, "localhost:8001", 10.2, "Helvetica-Bold", g.color)
    g.chip(376, y + 56, "ID 2", BLANCO, g.oscuro)
    g.chip(432, y + 56, "Clave 1234", BLANCO, g.oscuro)
    g.parrafo(
        376,
        y + 94,
        158,
        "El Propietario 1 (ID 1) es dueño de la Plaza 1 y también tiene acceso.",
        7.6,
        10.4,
        color=GRIS,
    )
    g.cierre_demo(
        572,
        (
            ("Ofrece", "Pulsa Ofrecer plaza y muestra el estado ofrecida."),
            ("Horario", "Declara L-V de 08:00 a 16:00."),
            ("Bloquea", "Bloquea una franja y explica la reubicación."),
            ("Dashboard", "Cierra con los KPI del periodo."),
        ),
    )
    g.parrafo(
        M,
        692,
        DER - M,
        "Con estos cuatro pasos cubres la demo del Propietario: oferta, horario, contingencia y "
        "resultados. Si algo no calza, revisa primero el estado de la plaza en Mis plazas.",
        7.8,
        10.6,
        color=GRIS,
    )
    g.pie()
    g.guardar()


# -------------------------------------------------------------------------- ADMIN
def guia_admin(ruta: str) -> None:
    g = Guia(ruta, "admin", "Guía del Administrador", 7)
    g.pagina("Portada")
    g.portada(
        "Guía del",
        "Administrador",
        "Coordina cuentas, plazas y reservas, y controla el reparto de ingresos desde un solo panel.",
        [
            (
                "Cuentas",
                "Crea clientes y propietarios, emite claves y resuelve solicitudes.",
            ),
            (
                "Plazas y reservas",
                "Vincula plazas, asigna, reasigna, rechaza y cierra reservas.",
            ),
            (
                "Dashboard y reparto",
                "Cinco KPI, tres gráficos, filtros y la política 70/15/15.",
            ),
        ],
        ("http://localhost:8002", "1", "1234"),
        "Aquí puedes crear cuentas con el nombre, emitir o restablecer accesos y resolver las altas "
        "que llegan solas desde /solicitar. La clave se muestra una sola vez. "
        "Las cifras de las maquetas son ejemplos.",
    )
    g.pie()

    g.pagina("Entrar y tu mapa de trabajo")
    y = g.titulo(
        "Paso 1 · Entrar",
        "Entrar y tu mapa de trabajo",
        "El panel del Administrador se abre en http://localhost:8002. Es la vista de coordinación: no "
        "reserva, pero resuelve lo que la operación necesita.",
    )
    y = max(y, 168)
    g.paso(
        M,
        y + 4,
        1,
        "Abre localhost:8002",
        "Es la tercera app; comparte la base con Usuario y Propietario.",
        240,
    )
    g.paso(
        M,
        y + 78,
        2,
        "Escribe ID 1 y clave 1234",
        "El Administrador solo tiene la cuenta ID 1.",
        240,
    )
    g.paso(
        M,
        y + 152,
        3,
        "Recorre las cuatro pestañas",
        "Reservas, Plazas, Cuentas, Dashboard.",
        240,
    )

    ix, iy, iw = g.navegador(302, 160, 247, 280, "localhost:8002/ingresar")
    g.texto(ix, iy + 14, "Iniciar sesión", 13.5, "Helvetica-Bold", TINTA)
    yy = g.parrafo(
        ix,
        iy + 31,
        iw,
        "Ingresa con tu ID y clave de Administración.",
        7.4,
        10.2,
        color=GRIS,
    )
    yy = g.campo(ix, yy + 30, iw, "Número de cuenta", "1")
    yy = g.campo(ix, yy, iw, "Clave", "••••")
    g.boton(ix, yy + 4, iw, "Entrar")
    g.texto(
        ix,
        yy + 46,
        "Acceso de demostración: ID 1 · clave 1234",
        7.0,
        "Helvetica",
        GRIS_CLARO,
    )

    g.texto(M, 490, "TUS CUATRO PESTAÑAS", 7.4, "Helvetica-Bold", g.color)
    tabs = (
        (
            "Reservas",
            "Asignar, reasignar, rechazar, cancelar, salida y no presentación.",
        ),
        ("Plazas", "Vincular plazas, consultar disponibilidad y revisar bloqueos."),
        (
            "Cuentas",
            "Crear cuentas, emitir accesos, cargar saldo y resolver solicitudes.",
        ),
        (
            "Dashboard",
            "KPI, tres gráficos, reparto y generación de historial ficticio.",
        ),
    )
    for i, (titulo, texto) in enumerate(tabs):
        x = M + i * 127
        g.caja(x, 502, 117, 116)
        g.texto(x + 12, 524, titulo, 9.6, "Helvetica-Bold", TINTA)
        g.parrafo(x + 12, 540, 93, texto, 7.6, 10.4, color=GRIS)
        g.c.setFillColor(g.color)
        g.c.roundRect(x, g.y(502 + 116), 117, 3.2, 1.6, stroke=0, fill=1)

    g.nota(
        M,
        638,
        DER - M,
        "Puedes crear la cuenta con el nombre o dejar que nazca en /solicitar. En los dos casos el "
        "acceso se emite una sola vez y la cuenta nueva no trae plazas.",
        "Dos caminos para la misma cuenta",
        "info",
        "persona",
    )
    g.pie()

    g.pagina("Cuentas")
    y = g.titulo(
        "Paso 2 · Personas",
        "Cuentas",
        "Crear una cuenta es un paso; entregar el acceso es otro. La clave se muestra una sola vez y "
        "reemplaza la anterior.",
    )
    y = max(y, 164)

    flujo = (
        ("Crear cliente o propietario", "Nombre y listo"),
        ("La app emite la clave", "Acceso nuevo"),
        ("Copiar ID y clave", "Se muestran una vez"),
        ("Entregar al titular", "Por el contacto"),
    )
    for i, (titulo, detalle) in enumerate(flujo):
        x = M + i * 127
        g.caja(x, y, 113, 58, g.tinte, g.color, 7, 0.6, sombra=False)
        g.parrafo(x + 8, y + 18, 97, titulo, 7.8, 9.8, color=g.oscuro)
        g.texto(x + 8, y + 47, detalle, 6.8, "Helvetica", GRIS)
        if i < 3:
            g.flecha(x + 116, y + 29, x + 123, y + 29)

    cy = y + 76
    g.tarjeta_icono(
        M,
        cy,
        244,
        108,
        "persona",
        "Crear cuenta",
        "Cliente o propietario con nombre. Nace con acceso; el propietario, sin plazas.",
    )
    g.tarjeta_icono(
        302,
        cy,
        244,
        108,
        "llave",
        "Emitir acceso",
        "Reemplaza la clave anterior y cierra las sesiones abiertas de esa cuenta.",
    )
    g.tarjeta_icono(
        M,
        cy + 118,
        244,
        108,
        "moneda",
        "Cargar saldo",
        "Recarga en CLP a un cliente. Es el reemplazo del pago real mientras no hay pasarela.",
    )
    g.tarjeta_icono(
        302,
        cy + 118,
        244,
        108,
        "check",
        "Resolver solicitudes",
        "Altas: se aprueban solas al enviar. Reset: tú decides aprobar o rechazar.",
    )

    by = cy + 250
    g.caja(M, by, 244, 120)
    g.texto(M + 14, by + 20, "Datos de acceso", 10.4, "Helvetica-Bold", TINTA)
    g.texto(M + 14, by + 34, "Guarda estos datos ahora.", 7.2, "Helvetica-Bold", AVISO)
    g.texto(M + 14, by + 48, "La clave no se vuelve a mostrar.", 7.2, "Helvetica", GRIS)
    g.chip(M + 14, by + 60, "ID 7", g.tinte, g.oscuro)
    g.chip(M + 72, by + 60, "Clave 1234", g.tinte, g.oscuro)
    g.texto(M + 14, by + 98, "http://localhost:8000", 8.6, "Helvetica-Bold", g.color)
    g.texto(
        M + 14,
        by + 112,
        "Copia el enlace y entrégalo con el ID y la clave.",
        6.8,
        "Helvetica",
        GRIS_CLARO,
    )

    g.texto(302, by + 2, "SOLICITUDES DE ACCESO", 7.2, "Helvetica-Bold", g.color)
    g.tabla(
        302,
        by + 12,
        247,
        ("Tipo", "Rol", "Estado"),
        (
            ("Alta", "Usuario", "aprobada"),
            ("Clave", "Propietario", "pendiente"),
            ("Alta", "Propietario", "aprobada"),
        ),
        (0.7, 1.0, 1.0),
        7.6,
        alto_min=19,
    )

    g.nota(
        M,
        by + 136,
        DER - M,
        "Si la clave se pierde, emite un acceso nuevo: la anterior deja de funcionar y se cierran "
        "sus sesiones. No hay forma de recuperar la clave original.",
        "La clave no se repite",
        "aviso",
        "llave",
    )
    g.texto(
        M,
        742,
        "En la demo, las cuentas creadas o restablecidas desde Administración usan la clave 1234.",
        7.6,
        "Helvetica-Oblique",
        GRIS_CLARO,
    )
    g.pie()

    g.pagina("Plazas y disponibilidad")
    y = g.titulo(
        "Paso 3 · Plazas",
        "Plazas y disponibilidad",
        "Una plaza nace sin oferta. Vincularla no la publica: el propietario decide cuándo ofrecerla.",
    )
    y = max(y, 164)

    pasos = (
        (
            "Vincular nueva plaza",
            "Elige propietario, nombre y ubicación. Queda sin oferta.",
        ),
        ("El propietario la ofrece", "Desde su app, la plaza pasa a ofrecida."),
        (
            "Consultar disponibilidad",
            "Inicio y término: la app lista las plazas normales libres.",
        ),
    )
    for i, (titulo, texto) in enumerate(pasos):
        x = M + i * 170
        g.caja(x, y, 158, 88, BLANCO, LINEA, 8)
        g.badge(x + 14, y + 14, i + 1, 18)
        g.texto(x + 40, y + 27, titulo, 8.8, "Helvetica-Bold", TINTA)
        g.parrafo(x + 14, y + 48, 132, texto, 7.6, 10.4, color=GRIS)

    g.texto(M, y + 108, "ESTADOS Y REGLAS", 7.4, "Helvetica-Bold", g.color)
    y = g.tabla(
        M,
        y + 120,
        DER - M,
        ("Concepto", "Qué debes saber"),
        (
            ("Sin oferta", "No aparece en Asignar ni acepta reservas nuevas."),
            (
                "Ofrecida",
                "Acepta reservas dentro del horario que declaró el propietario.",
            ),
            (
                "Comodín",
                "Solo se usa para reubicar reservas; no se asigna directamente.",
            ),
            (
                "Bloqueo",
                "Franja del propietario; la app reubica o cancela las reservas afectadas.",
            ),
            ("Horario", "Sin días declarados la plaza se ofrece las 24 horas."),
        ),
        (0.62, 2.5),
        8.4,
    )
    g.nota(
        M,
        y + 18,
        DER - M,
        "Vincular una plaza a un propietario no la publica. Si la necesitas para una demo, pide al "
        "propietario que pulse «Ofrecer plaza» o hazlo con su cuenta.",
        "Vincular no es publicar",
        "aviso",
        "pin",
    )

    my = 510
    ix, iy, iw = g.navegador(M, my, 244, 250, "localhost:8002/plazas")
    g.texto(ix, iy + 11, "Vincular nueva plaza", 10.4, "Helvetica-Bold", TINTA)
    yy = g.campo(ix, iy + 24, iw, "Propietario", "#2 · Propietario 2", alto=18)
    yy = g.campo(ix, yy - 2, iw, "Nombre de la plaza", "Plaza 3", alto=18)
    yy = g.campo(ix, yy - 2, iw, "Ubicación", "Nivel -2", alto=18)
    g.boton(ix, yy - 2, iw, "Vincular nueva plaza", alto=19, tam=8.2)
    g.texto(
        ix,
        yy + 32,
        "La plaza queda sin oferta hasta que el propietario la publique.",
        6.9,
        "Helvetica",
        GRIS_CLARO,
    )

    g.caja(302, my, 247, 250)
    g.texto(316, my + 20, "Consultar disponibilidad", 10.0, "Helvetica-Bold", TINTA)
    g.texto(316, my + 36, "Franja: 20-11 15:00 a 17:00", 7.6, "Helvetica", GRIS)
    g.texto(316, my + 56, "Plazas normales disponibles", 7.4, "Helvetica-Bold", g.color)
    g.chip(316, my + 64, "#1", g.tinte, g.oscuro)
    g.chip(352, my + 64, "#2", g.tinte, g.oscuro)
    g.texto(316, my + 100, "El comodín no aparece en la lista:", 7.2, "Helvetica", GRIS)
    g.texto(
        316, my + 114, "solo se usa al reasignar una reserva.", 7.2, "Helvetica", GRIS
    )
    g.boton(316, my + 130, 100, "Consultar", principal=False, alto=18, tam=7.6)
    g.texto(
        316,
        my + 164,
        "Consulta sin reservar: solo informa qué",
        7.0,
        "Helvetica",
        GRIS_CLARO,
    )
    g.texto(
        316,
        my + 176,
        "plazas admiten la franja completa.",
        7.0,
        "Helvetica",
        GRIS_CLARO,
    )
    g.pie()

    g.pagina("Reservas: asignar y cerrar")
    y = g.titulo(
        "Paso 4 · Reservas",
        "Reservas: asignar y cerrar",
        "El ciclo de una reserva tiene un camino corto. Cada acción deja historial y cambia el estado "
        "que ves en la tabla.",
    )
    y = max(y, 164)

    fy = y + 4
    g.caja(M, fy, 104, 52, g.tinte, g.color, 6, 0.6, sombra=False)
    g.texto(M + 52, fy + 24, "Pendiente", 8.4, "Helvetica-Bold", g.oscuro, "centro")
    g.texto(M + 52, fy + 38, "sin plaza", 6.8, "Helvetica", GRIS, "centro")
    g.flecha(M + 108, fy + 26, M + 138, fy + 26)
    g.texto(M + 123, fy + 18, "asignar", 6.4, "Helvetica-Bold", g.color, "centro")
    g.caja(M + 142, fy, 104, 52, g.tinte, g.color, 6, 0.6, sombra=False)
    g.texto(M + 194, fy + 24, "Confirmada", 8.4, "Helvetica-Bold", g.oscuro, "centro")
    g.texto(M + 194, fy + 38, "con plaza", 6.8, "Helvetica", GRIS, "centro")
    g.flecha(M + 250, fy + 26, M + 280, fy + 26)
    g.texto(M + 265, fy + 18, "salida", 6.4, "Helvetica-Bold", g.color, "centro")
    g.caja(M + 284, fy, 104, 52, VERDE_F, VERDE, 6, 0.6, sombra=False)
    g.texto(M + 336, fy + 24, "Cerrada", 8.4, "Helvetica-Bold", VERDE, "centro")
    g.texto(M + 336, fy + 38, "con recargo", 6.8, "Helvetica", GRIS, "centro")

    g.caja(M + 400, fy - 4, 103, 60, SUAVE, LINEA, 6, 0.6, sombra=False)
    g.texto(M + 412, fy + 10, "Ramas", 7.2, "Helvetica-Bold", GRIS)
    for i, texto in enumerate(("reasignar", "rechazar", "cancelar", "no presentación")):
        g.texto(M + 412, fy + 22 + i * 9, "· " + texto, 6.6, "Helvetica", GRIS)

    g.texto(M, fy + 78, "RESERVAS DEL PERIODO", 7.2, "Helvetica-Bold", g.color)
    ty = g.tabla(
        M,
        fy + 88,
        DER - M,
        ("#", "Cliente", "Plaza", "Inicio", "Fin", "Estado"),
        (
            ("128", "Cliente 3", "1", "20-11 15:00", "20-11 17:00", "confirmada"),
            ("127", "Cliente 2", "2", "20-11 09:00", "20-11 11:00", "pendiente"),
            ("126", "Cliente 1", "—", "19-11 18:00", "19-11 20:00", "cancelada"),
        ),
        (0.4, 1.0, 0.5, 1.1, 1.1, 1.0),
        7.9,
        resaltar=1,
    )

    g.texto(M, ty + 20, "ACCIONES DEL DÍA A DÍA", 7.4, "Helvetica-Bold", g.color)
    acciones = (
        (
            "Asignar",
            "Solo pendientes, a una plaza normal ofrecida y libre en toda la franja.",
        ),
        (
            "Reasignar",
            "Confirmadas o reubicadas a otra plaza compatible; puede usar comodín.",
        ),
        (
            "Registrar salida",
            "Cierra desde el inicio; recargo de $60 por minuto desde el minuto 6.",
        ),
        (
            "No presentación",
            "Retiene la garantía y deja el monto de la reserva como crédito.",
        ),
    )
    for i, (titulo, texto) in enumerate(acciones):
        x = M + (i % 2) * 259
        yy = ty + 32 + (i // 2) * 66
        g.caja(x, yy, 244, 60, BLANCO, LINEA, 7, sombra=False)
        g.texto(x + 12, yy + 18, titulo, 8.8, "Helvetica-Bold", TINTA)
        g.parrafo(x + 12, yy + 30, 220, texto, 7.3, 9.8, color=GRIS)

    g.texto(
        M,
        ty + 178,
        "«Sin salida» avisa que la reserva terminó y nadie la cerró: regístrala desde "
        "Registrar salida.",
        7.2,
        "Helvetica-Oblique",
        GRIS_CLARO,
    )

    ry = ty + 202
    g.texto(M, ry, "REGLAS QUE NO SE NEGOCIAN", 7.2, "Helvetica-Bold", g.color)
    for i, (titulo, texto) in enumerate(
        (
            ("Salida desde el inicio", "No se cierra antes de la hora de inicio."),
            ("Recargo desde el minuto 6", "$60 por minuto de atraso."),
            ("No presentación", "Solo después de los 20 minutos."),
        )
    ):
        x = M + i * 170
        g.caja(x, ry + 10, 158, 62, SUAVE, LINEA, 7, sombra=False)
        g.texto(x + 12, ry + 28, titulo, 8.2, "Helvetica-Bold", TINTA)
        g.parrafo(x + 12, ry + 40, 134, texto, 7.2, 9.8, color=GRIS)

    g.texto(M, 660, "ESTADOS QUE VERÁS EN LA TABLA", 7.0, "Helvetica-Bold", g.color)
    for i, estado in enumerate(
        (
            "pendiente",
            "vencida",
            "confirmada",
            "reubicada",
            "en curso",
            "sin salida",
            "cerrada",
            "cancelada",
        )
    ):
        x = M + (i % 4) * 127
        yy = 674 + (i // 4) * 30
        g.caja(x, yy, 117, 24, SUAVE, LINEA, 5, 0.6, sombra=False)
        g.texto(x + 10, yy + 16, estado, 7.5, "Helvetica-Bold", GRIS)
    g.texto(
        M,
        752,
        "La tabla se ordena por número de reserva; «sin salida» es el estado que exige acción.",
        7.1,
        "Helvetica-Oblique",
        GRIS_CLARO,
    )
    g.pie()

    g.pagina("Dashboard y reparto")
    y = g.titulo(
        "Paso 5 · Tus números",
        "Dashboard y reparto",
        "El dashboard mide la operación completa y separa la ficción de los datos reales. Filtra por "
        "fechas y por origen antes de sacar conclusiones.",
    )
    y = max(y, 164)

    kpis = (
        ("Utilización de la capacidad", "42,7 %", "horas vendidas / ofrecidas"),
        ("Ingresos del periodo", "$1.284.600", "reservas no canceladas"),
        ("Duración promedio", "96 min", "reservas cerradas"),
        ("Tasa de cancelación", "5,8 %", "18 de 309 reservas"),
        ("Frecuencia de contingencias", "7,6", "por 100 reservas"),
    )
    for i, (nombre, valor, detalle) in enumerate(kpis):
        x = M + i * 101
        g.caja(x, y, 95, 72)
        g.parrafo(x + 9, y + 14, 78, nombre, 6.5, 8.4, color=GRIS)
        g.texto(x + 9, y + 45, valor, 13.4, "Helvetica-Bold", g.color)
        g.parrafo(x + 9, y + 57, 80, detalle, 6.0, 7.8, color=GRIS_CLARO)

    fy = y + 84
    g.chip(M, fy, "Últimos 30 días", g.color, BLANCO, 6.8, 17)
    g.chip(M + 104, fy, "Origen: todos", g.tinte, g.oscuro, 6.8, 17)
    g.chip(M + 186, fy, "Actualizar", g.tinte, g.oscuro, 6.8, 17)
    g.texto(
        DER, fy + 12, "cifras de ejemplo", 6.4, "Helvetica-Oblique", GRIS_CLARO, "der"
    )

    g.texto(M, fy + 34, "INGRESOS POR DÍA", 7.0, "Helvetica-Bold", g.color)
    g.barras_v(
        M,
        fy + 44,
        286,
        130,
        (28, 41, 36, 52, 47, 61, 44),
        ("L", "M", "X", "J", "V", "S", "D"),
    )

    g.texto(352, fy + 34, "REPARTO 70/15/15", 7.0, "Helvetica-Bold", g.color)
    g.dona(
        370,
        fy + 48,
        84,
        (("Propietario", 70), ("Administración", 15), ("Plataforma", 15)),
    )
    for i, (nombre, parte, monto) in enumerate(
        (
            ("Propietario", "70 %", "$899.220"),
            ("Administración", "15 %", "$192.690"),
            ("Plataforma", "15 %", "$192.690"),
        )
    ):
        g.c.setFillColor((g.color, HexColor("#8fb3c9"), HexColor("#c9d6e2"))[i])
        g.c.rect(462, g.y(fy + 52 + i * 26), 7, 7, stroke=0, fill=1)
        g.texto(
            474, fy + 59 + i * 26, f"{nombre}  {parte}", 6.8, "Helvetica-Bold", TINTA
        )
        g.texto(474, fy + 69 + i * 26, monto, 6.8, "Helvetica", GRIS)

    g.texto(M, fy + 190, "RESERVAS POR BANDA", 7.0, "Helvetica-Bold", g.color)
    g.barras_h(
        M,
        fy + 202,
        232,
        (("Punta oficina", 148), ("Valle AM", 71), ("Valle PM", 84), ("Nocturna", 52)),
        ancho_etiqueta=66,
    )

    g.texto(300, fy + 190, "OCUPACIÓN POR HORA", 7.0, "Helvetica-Bold", g.color)
    valores = (12, 18, 44, 52, 48, 61, 66, 40, 22, 14)
    g.linea(300, fy + 296, 532, fy + 296, HexColor("#b9c7d5"), 0.8)
    puntos = []
    for i, valor in enumerate(valores):
        px = 302 + i * 23
        py = fy + 296 - valor * 1.05
        puntos.append((px, py))
    g.c.setStrokeColor(g.color)
    g.c.setLineWidth(1.6)
    camino = g.c.beginPath()
    camino.moveTo(puntos[0][0], g.y(puntos[0][1]))
    for px, py in puntos[1:]:
        camino.lineTo(px, g.y(py))
    g.c.drawPath(camino, stroke=1, fill=0)
    for i, (px, py) in enumerate(puntos):
        g.c.setFillColor(g.color)
        g.c.circle(px, g.y(py), 2.2, stroke=0, fill=1)
        if i % 2 == 0:
            g.texto(
                px, fy + 310, f"{6 + i * 2}h", 5.8, "Helvetica", GRIS_CLARO, "centro"
            )

    g.caja(M, fy + 326, DER - M, 56, SUAVE, LINEA, 7, sombra=False)
    g.texto(M + 14, fy + 344, "HISTORIAL FICTICIO", 6.8, "Helvetica-Bold", g.color)
    g.parrafo(
        M + 14,
        fy + 358,
        DER - M - 28,
        "El filtro Origen separa las reservas ficticias de las reales. Generar historial "
        "regenera la demostración y las marca como ficticias.",
        7.6,
        10.2,
        color=GRIS,
    )

    g.texto(M, fy + 402, "CÓMO LEER EL REPARTO", 6.8, "Helvetica-Bold", g.color)
    g.parrafo(
        M,
        fy + 414,
        DER - M,
        "Se aplica sobre los ingresos brutos del periodo filtrado: 70 % propietario, 15 % "
        "administración y 15 % plataforma. Cambiar el filtro de fechas cambia ambos lados del "
        "cuadro; no hay cálculos manuales.",
        7.6,
        10.2,
        color=GRIS,
    )
    g.pie()

    g.pagina("Qué pasa si")
    y = g.titulo(
        "Cierre · Contingencias",
        "Qué pasa si...",
        "Las situaciones que más aparecen al coordinar la operación y la respuesta concreta.",
    )
    y = max(y, 164)
    y = g.tabla(
        M,
        y,
        DER - M,
        ("Si te pasa esto", "Qué hacer"),
        (
            (
                "Una reserva quedó pendiente",
                "Asígnala a una plaza normal ofrecida y libre; si no hay, reacomoda o rechaza.",
            ),
            (
                "El cliente no llegó",
                "Registra la no presentación: retiene la garantía y deja el monto como crédito.",
            ),
            (
                "La plaza está sin salida",
                "Registra la salida; el recargo corre desde el minuto 6 de atraso.",
            ),
            (
                "No aparece una plaza en Asignar",
                "Está sin oferta, bloqueada o no es normal; revisa Plazas.",
            ),
            (
                "Se perdió una clave",
                "Emite o restablece acceso: la clave anterior deja de funcionar y se cierran sus sesiones.",
            ),
            (
                "El dashboard no cuadra",
                "Revisa fechas y origen; el historial ficticio se puede aislar.",
            ),
            (
                "El propietario pide su plaza",
                "Que bloquee la franja o use «Vuelvo ahora» si hay una reserva en curso.",
            ),
        ),
        (0.85, 2.3),
        8.3,
        alto_min=25,
    )
    y += 18

    g.caja(M, y, 300, 150)
    g.texto(M + 16, y + 22, "CHECKLIST DE CIERRE", 7.4, "Helvetica-Bold", g.color)
    for i, texto in enumerate(
        (
            "Las tres apps responden en 8000, 8001 y 8002.",
            "Cada rol entra con su ID y clave 1234.",
            "Hay una reserva pendiente para mostrar Asignar.",
            "El dashboard tiene datos y filtros funcionando.",
        )
    ):
        g.dibujar_icono("check", M + 18, y + 38 + i * 28, 9, VERDE, 1.4)
        g.parrafo(M + 33, y + 46 + i * 28, 250, texto, 7.9, 10.6, color=GRIS)

    g.caja(360, y, 189, 150, g.tinte, g.color, 9, 0.6, sombra=False)
    g.texto(376, y + 22, "ACCESO DE DEMO", 7.2, "Helvetica-Bold", g.oscuro)
    g.texto(376, y + 44, "localhost:8002", 10.2, "Helvetica-Bold", g.color)
    g.chip(376, y + 56, "ID 1", BLANCO, g.oscuro)
    g.chip(432, y + 56, "Clave 1234", BLANCO, g.oscuro)
    g.parrafo(
        376,
        y + 94,
        158,
        "Misma base que Usuario y Propietario: lo que hagas aquí se ve allá.",
        7.4,
        10.2,
        color=GRIS,
    )
    g.cierre_demo(
        570,
        (
            ("Cuentas", "Revisa una cuenta y su acceso."),
            ("Vincula", "Crea una plaza para el propietario."),
            ("Asigna", "Toma una reserva pendiente."),
            ("Ausencia", "Registra una no presentación."),
            ("Dashboard", "Cierra con el reparto 70/15/15."),
        ),
    )
    g.parrafo(
        M,
        690,
        DER - M,
        "Con este recorrido cubres los cuatro frentes del panel: personas, plazas, reservas y "
        "números. Si algo no calza, revisa primero el estado de la reserva y el origen del dato.",
        7.8,
        10.6,
        color=GRIS,
    )
    g.pie()
    g.guardar()


def main() -> None:
    carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "guias")
    os.makedirs(carpeta, exist_ok=True)
    trabajos = (
        ("guia_usuario.pdf", guia_usuario),
        ("guia_propietario.pdf", guia_propietario),
        ("guia_administrador.pdf", guia_admin),
    )
    for nombre, constructor in trabajos:
        ruta = os.path.join(carpeta, nombre)
        constructor(ruta)
        print(f"{nombre}: {os.path.getsize(ruta) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
