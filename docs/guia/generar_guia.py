#!/usr/bin/env python3
"""
Genera docs/guia/guia_proyecto.pdf.

La guía tiene dos partes:
  1. Tablas esenciales del proyecto: vocabulario, tokens, categorías
     gramaticales, tipos, precedencia, ISA, memoria, artefactos y métricas.
  2. Recorrido fase por fase usando el mismo programa de Euclides.

Requiere reportlab:  uv pip install --python .venv/bin/python reportlab
Uso:                 .venv/bin/python docs/guia/generar_guia.py
"""
import os
import re
from datetime import date

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    BaseDocTemplate, CondPageBreak, Frame, Image as RLImage, KeepTogether,
    NextPageTemplate, PageBreak, PageTemplate, Paragraph, Preformatted, Spacer,
    Table, TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

from PIL import Image as PILImage, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "guia_proyecto.pdf")

# ------------------------------------------------------------------ página
PAGE_W, PAGE_H = letter
MARGEN = 1.55 * cm
FRAME_W = PAGE_W - 2 * MARGEN
FRAME_H = PAGE_H - 2 * MARGEN - 0.75 * cm

NAVY = colors.HexColor("#0B2545")
AZUL = colors.HexColor("#13315C")
ACENTO = colors.HexColor("#2F6690")
GRIS = colors.HexColor("#5C677D")
GRIS_CLARO = colors.HexColor("#EEF2F7")
GRIS_LINEA = colors.HexColor("#C7D2DF")
VERDE = colors.HexColor("#2A6F4E")

# ------------------------------------------------------------------ estilos
body = ParagraphStyle(
    "body", fontName="Helvetica", fontSize=9.3, leading=12.4,
    alignment=TA_JUSTIFY, spaceAfter=4.5, textColor=colors.HexColor("#1B1B1B"),
)
body_left = ParagraphStyle("body_left", parent=body, alignment=TA_LEFT)
small = ParagraphStyle("small", parent=body, fontSize=7.7, leading=9.6, spaceAfter=2.5)
tiny = ParagraphStyle("tiny", parent=body, fontSize=6.9, leading=8.3, spaceAfter=0)
caption = ParagraphStyle(
    "caption", parent=body, fontName="Helvetica-Oblique", fontSize=7.5,
    leading=9.2, textColor=GRIS, spaceBefore=2, spaceAfter=7,
)
h1 = ParagraphStyle(
    "H1", fontName="Helvetica-Bold", fontSize=16, leading=19,
    textColor=NAVY, spaceBefore=4, spaceAfter=8,
)
h2 = ParagraphStyle(
    "H2", fontName="Helvetica-Bold", fontSize=12.2, leading=15,
    textColor=AZUL, spaceBefore=11, spaceAfter=5,
)
h3 = ParagraphStyle(
    "H3", fontName="Helvetica-Bold", fontSize=10.2, leading=12.5,
    textColor=ACENTO, spaceBefore=8, spaceAfter=3,
)
toc_h = ParagraphStyle(
    "TOCHeading", fontName="Helvetica-Bold", fontSize=16, leading=19,
    textColor=NAVY, spaceAfter=10,
)
toc1 = ParagraphStyle(
    "TOC1", fontName="Helvetica-Bold", fontSize=10, leading=14,
    textColor=NAVY, leftIndent=0, firstLineIndent=0, spaceBefore=3,
)
toc2 = ParagraphStyle(
    "TOC2", fontName="Helvetica", fontSize=9, leading=12,
    textColor=colors.HexColor("#222222"), leftIndent=16, firstLineIndent=0,
)
th = ParagraphStyle(
    "TH", fontName="Helvetica-Bold", fontSize=7.3, leading=8.9,
    textColor=colors.white, alignment=TA_LEFT,
)
td = ParagraphStyle("TD", parent=small, fontSize=7.3, leading=9.0)
tdc = ParagraphStyle("TDC", parent=td, alignment=TA_CENTER)
td_code = ParagraphStyle(
    "TDCode", fontName="Courier", fontSize=6.9, leading=8.5,
    textColor=colors.HexColor("#152238"),
)
code_style = ParagraphStyle(
    "Code", fontName="Courier", fontSize=7.0, leading=8.5,
    textColor=colors.HexColor("#12263A"), backColor=colors.HexColor("#F4F6F9"),
    borderColor=GRIS_LINEA, borderWidth=0.4, borderPadding=5,
    leftIndent=3, rightIndent=3, spaceBefore=3, spaceAfter=7,
)
cover_title = ParagraphStyle(
    "CoverTitle", fontName="Helvetica-Bold", fontSize=27, leading=31,
    textColor=colors.white, alignment=TA_LEFT, spaceAfter=10,
)
cover_sub = ParagraphStyle(
    "CoverSub", fontName="Helvetica", fontSize=12.5, leading=16,
    textColor=colors.HexColor("#D9E6F2"), alignment=TA_LEFT,
)
cover_small = ParagraphStyle(
    "CoverSmall", fontName="Helvetica", fontSize=9, leading=12,
    textColor=colors.white, alignment=TA_LEFT,
)
bullet = ParagraphStyle(
    "Bullet", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=3,
)


# ------------------------------------------------------------------ helpers
def esc(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def md(text: str, style=body) -> Paragraph:
    """Markdown mínimo: `codigo` y **negrita**."""
    s = esc(text)
    codigos = []

    def guardar(m):
        codigos.append(m.group(1))
        return f"\x00{len(codigos) - 1}\x00"

    s = re.sub(r"`([^`]+)`", guardar, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    for i, codigo in enumerate(codigos):
        s = s.replace(f"\x00{i}\x00", f'<font name="Courier" size="8">{codigo}</font>')
    return Paragraph(s, style)


def P(text: str, style=body) -> Paragraph:
    return md(text, style)


def B(text: str) -> Paragraph:
    return Paragraph(esc(text), bullet, bulletText="-")


def code(text: str, size=7.0) -> Preformatted:
    st = ParagraphStyle("CodeTmp", parent=code_style, fontSize=size, leading=size * 1.22)
    return Preformatted(text.strip("\n"), st)


def cell(text: str, style=td) -> Paragraph:
    return md(text, style)


def header(text: str) -> Paragraph:
    return md(text, th)


def make_table(rows, widths, header_row=True, font=7.3, repeat=1, align_center=None,
               extra_style=None):
    """rows: lista de filas con strings o flowables. Las celdas string se
    convierten con `cell`."""
    data = []
    for i, row in enumerate(rows):
        out = []
        for j, value in enumerate(row):
            if isinstance(value, Paragraph):
                out.append(value)
            elif i == 0 and header_row:
                out.append(header(value))
            else:
                st = tdc if (align_center and j in align_center) else td
                out.append(cell(value, st))
        data.append(out)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY if header_row else colors.white),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font),
        ("GRID", (0, 0), (-1, -1), 0.3, GRIS_LINEA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 2.6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS_CLARO]),
    ]
    if extra_style:
        style += extra_style
    t = Table(data, colWidths=widths, repeatRows=repeat if header_row else 0)
    t.setStyle(TableStyle(style))
    return t


def section(title: str):
    return [CondPageBreak(4.5 * cm), Paragraph(esc(title), h1)]


def subsection(title: str):
    return [CondPageBreak(3.2 * cm), Paragraph(esc(title), h2)]


def caption_line(text: str):
    return md(text, caption)


# ------------------------------------------------------------------ plantilla
class GuiaDocTemplate(BaseDocTemplate):
    def __init__(self, filename, **kw):
        BaseDocTemplate.__init__(self, filename, **kw)
        cover_frame = Frame(MARGEN, MARGEN, FRAME_W, FRAME_H, id="cover",
                            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        normal_frame = Frame(MARGEN, MARGEN, FRAME_W, FRAME_H, id="normal",
                             leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="Cover", frames=[cover_frame], onPage=self._cover),
            PageTemplate(id="Normal", frames=[normal_frame], onPage=self._normal),
        ])

    def _cover(self, canvas, doc):
        canvas.saveState()
        canvas.setFillColor(NAVY)
        canvas.rect(0, PAGE_H - 9.4 * cm, PAGE_W, 9.4 * cm, stroke=0, fill=1)
        canvas.setFillColor(ACENTO)
        canvas.rect(0, 0, PAGE_W, 0.55 * cm, stroke=0, fill=1)
        canvas.setFillColor(colors.HexColor("#D9E6F2"))
        canvas.setFont("Helvetica", 8)
        canvas.drawString(MARGEN, 1.0 * cm, "Sistema de Procesamiento del Lenguaje - DUOX / DUOS")
        canvas.drawRightString(PAGE_W - MARGEN, 1.0 * cm, "Grupo F - LP02-DUOX")
        canvas.restoreState()

    def _normal(self, canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GRIS)
        canvas.drawString(MARGEN, PAGE_H - 1.05 * cm,
                          "SPL DUOX/DUOS - Guía integral del proyecto")
        canvas.drawRightString(PAGE_W - MARGEN, PAGE_H - 1.05 * cm,
                               "Grupo F - LP02-DUOX")
        canvas.setStrokeColor(GRIS_LINEA)
        canvas.setLineWidth(0.4)
        canvas.line(MARGEN, PAGE_H - 1.22 * cm, PAGE_W - MARGEN, PAGE_H - 1.22 * cm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GRIS)
        canvas.drawCentredString(PAGE_W / 2, 0.82 * cm, str(doc.page))
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style = flowable.style.name
            text = flowable.getPlainText()
            text = text.replace("`", "")
            if style == "H1" and text != "Contenido":
                self.notify("TOCEntry", (0, text, self.page))
            elif style == "H2":
                self.notify("TOCEntry", (1, text, self.page))


# ------------------------------------------------------- imágenes del AST
IMAGENES = os.path.join(AQUI, "imagenes")
FONT_REG = "/home/kolmogorov/.local/share/fonts/lato/Lato-Regular.ttf"
FONT_BOLD = "/home/kolmogorov/.local/share/fonts/lato/Lato-Bold.ttf"
FONT_MONO = ("/home/kolmogorov/.local/share/fonts/CascadiaCove/CascadiaCove/"
             "CaskaydiaCoveNerdFontMono-Regular.ttf")


def _fnt(size, bold=False, mono=False):
    ruta = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    try:
        return ImageFont.truetype(ruta, size)
    except OSError:
        return ImageFont.load_default()


def _lienzo():
    ancho, alto = 1600, 1050
    img = PILImage.new("RGB", (ancho, alto), (255, 255, 255))
    return img, ImageDraw.Draw(img)


def _titulo_paso(d, numero, titulo, subtitulo):
    d.text((60, 32), f"Paso {numero}", font=_fnt(56, True), fill=(47, 102, 144))
    d.text((60, 92), titulo, font=_fnt(52, True), fill=(11, 37, 69))
    d.text((60, 150), subtitulo, font=_fnt(34), fill=(92, 103, 125))


def _nodo_ast(d, cx, cy, w, h, linea1, linea2=None, interno=True, nuevo=False):
    relleno = (11, 37, 69) if interno else (232, 240, 248)
    texto = (255, 255, 255) if interno else (11, 37, 69)
    d.rounded_rectangle(
        [cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2],
        radius=22, fill=relleno, outline=(47, 102, 144), width=4,
    )
    if linea2:
        d.text((cx, cy - 22), linea1, font=_fnt(56, True), fill=texto, anchor="mm")
        d.text((cx, cy + 30), linea2, font=_fnt(36, False, True),
               fill=(217, 230, 242) if interno else (92, 103, 125), anchor="mm")
    else:
        d.text((cx, cy), linea1, font=_fnt(56, True), fill=texto, anchor="mm")
    if nuevo:
        d.rounded_rectangle(
            [cx + w // 2 - 106, cy - h // 2 - 20, cx + w // 2 + 8, cy - h // 2 + 28],
            radius=12, fill=(42, 111, 78),
        )
        d.text((cx + w // 2 - 49, cy - h // 2 + 4), "nuevo",
               font=_fnt(26, True), fill=(255, 255, 255), anchor="mm")


def _arista(d, x1, y1, x2, y2, etiqueta=None):
    d.line([x1, y1, x2, y2], fill=(150, 165, 185), width=6)
    if etiqueta:
        mx, my = (x1 + x2) // 2, (y1 + y2) // 2
        d.text((mx + 18, my), etiqueta, font=_fnt(32, False, True),
               fill=(92, 103, 125), anchor="lm")


def _pie_paso(d, texto):
    d.text((60, 1002), texto, font=_fnt(34), fill=(92, 103, 125))


def generar_imagenes_ast():
    """Cuatro PNG con la construcción del AST de `b = a % b;`."""
    os.makedirs(IMAGENES, exist_ok=True)

    # Paso 1: tokens.
    img, d = _lienzo()
    _titulo_paso(d, 1, "Flujo de tokens",
                 "El lexer entrega seis tokens; el parser los consume de izquierda a derecha.")
    toks = [("b", "ID"), ("=", "OP_ASSIGN"), ("a", "ID"),
            ("%", "OP_MOD"), ("b", "ID"), (";", "SEMI")]
    x0, bw, gap, cy, bh = 55, 220, 31, 520, 180
    for i, (lexema, tipo) in enumerate(toks):
        x = x0 + i * (bw + gap)
        d.rounded_rectangle([x, cy - bh // 2, x + bw, cy + bh // 2],
                            radius=18, fill=(232, 240, 248),
                            outline=(47, 102, 144), width=4)
        d.text((x + bw // 2, cy - 30), lexema, font=_fnt(68, True, True),
               fill=(11, 37, 69), anchor="mm")
        d.text((x + bw // 2, cy + 48), tipo, font=_fnt(30, True, True),
               fill=(47, 102, 144), anchor="mm")
    _pie_paso(d, "Cada caja es un token: lexema arriba y tipo abajo.")
    img.save(os.path.join(IMAGENES, "ast_paso1.png"))

    # Paso 2: hojas.
    img, d = _lienzo()
    _titulo_paso(d, 2, "Hojas del árbol",
                 "Cada identificador se reduce a un nodo Ident; todavía no hay operadores.")
    for cx, etiqueta, nombre in [(300, "destino", "b"), (800, "izq", "a"), (1300, "der", "b")]:
        _nodo_ast(d, cx, 530, 340, 150, f'Ident("{nombre}")', interno=False)
        d.text((cx, 660), etiqueta, font=_fnt(34, True, True),
               fill=(92, 103, 125), anchor="mm")
    _pie_paso(d, "Los tres nombres quedan como hojas listas para combinarse.")
    img.save(os.path.join(IMAGENES, "ast_paso2.png"))

    # Paso 3: subárbol de la expresión.
    img, d = _lienzo()
    _titulo_paso(d, 3, "Se reduce a % b",
                 "El operador % une las hojas a y b en un nodo Binaria.")
    _nodo_ast(d, 800, 300, 470, 170, 'Binaria("%")', interno=True, nuevo=True)
    _nodo_ast(d, 500, 740, 340, 150, 'Ident("a")', interno=False)
    _nodo_ast(d, 1100, 740, 340, 150, 'Ident("b")', interno=False)
    _arista(d, 800, 385, 500, 665, "izq")
    _arista(d, 800, 385, 1100, 665, "der")
    _pie_paso(d, "La subexpresión a % b ya es un subárbol con raíz Binaria.")
    img.save(os.path.join(IMAGENES, "ast_paso3.png"))

    # Paso 4: asignación completa.
    img, d = _lienzo()
    _titulo_paso(d, 4, "Se reduce b = ...",
                 "La asignación toma el destino b y el subárbol de la expresión.")
    _nodo_ast(d, 800, 300, 600, 170, 'Asignacion("=")', interno=True, nuevo=True)
    _nodo_ast(d, 300, 620, 340, 150, 'Ident("b")', interno=False)
    _nodo_ast(d, 1100, 620, 470, 150, 'Binaria("%")', interno=True)
    _nodo_ast(d, 930, 890, 340, 130, 'Ident("a")', interno=False)
    _nodo_ast(d, 1300, 890, 340, 130, 'Ident("b")', interno=False)
    _arista(d, 800, 385, 300, 545, "destino")
    _arista(d, 800, 385, 1100, 545, "expr")
    _arista(d, 1100, 695, 930, 825, "izq")
    _arista(d, 1100, 695, 1300, 825, "der")
    _pie_paso(d, "La sentencia completa queda como una Asignacion con dos hijos.")
    img.save(os.path.join(IMAGENES, "ast_paso4.png"))


# ------------------------------------------------------------------ contenido
def portada():
    story = []
    story.append(Spacer(1, 0.25 * cm))
    box = Table(
        [[[
            Paragraph("Guía integral del SPL<br/>DUOX / DUOS", cover_title),
            Spacer(1, 0.15 * cm),
            Paragraph("Tablas esenciales y recorrido fase por fase<br/>con el algoritmo de Euclides", cover_sub),
            Spacer(1, 0.35 * cm),
            Paragraph("Compiladores y Lenguajes de Programación<br/>Taller 1 y Taller 2 - Grupo F", cover_small),
        ]]],
        colWidths=[FRAME_W],
        rowHeights=[8.9 * cm],
    )
    box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 26),
        ("RIGHTPADDING", (0, 0), (-1, -1), 26),
        ("TOPPADDING", (0, 0), (-1, -1), 18),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 18),
    ]))
    story.append(box)
    story.append(Spacer(1, 0.9 * cm))

    datos = [
        ["Documento", "Guía de estudio y referencia técnica del proyecto LP02-DUOX."],
        ["Alcance", "Preprocesador, compilador DUOXC, ensamblador/enlazador, cargador, emulador DUOS, FPU y bibliotecas."],
        ["Ejemplo conductor", "`euclides_mcd(252, 105) = 21`, el mismo en todas las fases."],
        ["Fuentes", "`README.md`, `docs/`, `AnalizadorLexico/`, `compilador/`, `compilador YACC/`, `src/lp02_duox/`."],
        ["Versión", "1.1 del SPL + Taller 2 (incisos a-e)."],
    ]
    story.append(make_table(datos, [3.2 * cm, FRAME_W - 3.2 * cm], header_row=False, font=8.2))
    story.append(Spacer(1, 0.8 * cm))
    story.append(Paragraph(
        "La primera parte concentra lo que hay que tener a mano: palabras reservadas, "
        "tokens, categorías gramaticales, tipos, precedencia, ISA, memoria y artefactos. "
        "La segunda parte explica qué hace cada fase, qué hace nuestra implementación y "
        "cómo se transforma el mismo programa de Euclides hasta imprimir 21.",
        body))
    story.append(NextPageTemplate("Normal"))
    story.append(PageBreak())
    return story


def contenido():
    story = [Paragraph("Contenido", toc_h)]
    toc = TableOfContents()
    toc.levelStyles = [toc1, toc2]
    toc.dotsMinLevel = 0
    story.append(toc)
    story.append(PageBreak())
    return story


def seccion_tablas():
    story = []
    story += section("1. Tablas esenciales del proyecto")
    story.append(P("Esta sección reúne el vocabulario y las convenciones que se usan en el resto "
                   "de la guía. Los códigos numéricos de token son los de "
                   "`AnalizadorLexico/duoxc.l`; los mnemónicos y opcodes son los de "
                   "`docs/ISA_CPU.md`. Las tablas no sustituyen a los documentos originales: "
                   "los resumen para consulta rápida."))

    story += subsection("1.1 Cadena de procesamiento")
    filas = [
        ["#", "Fase", "Entrada", "Salida", "Implementación principal"],
        ["1", "Preprocesador", "`.dx` o `.asm`", "Texto sin directivas", "`preprocesador/src/pp.l` (FLEX + C)"],
        ["2", "Análisis léxico", "Texto limpio", "Flujo de tokens", "`AnalizadorLexico/duoxc.l`, `compilador/lexico.py`, `compilador YACC/duoxc.l`"],
        ["3", "Análisis sintáctico", "Tokens", "AST", "`compilador/sintactico.py` (PLY), `compilador YACC/duoxc.y` (Bison)"],
        ["4", "Análisis semántico", "AST", "AST decorado + tabla", "`compilador/semantico.py`, `compilador YACC/semantico.c`"],
        ["5", "Generación de código", "AST decorado", "`.asm` DUOS", "`compilador/generador.py`, `compilador YACC/generador.c`"],
        ["6", "Ensamblador y enlace", "`.asm`", "`.hex`, `.lst`, `.sym`", "`src/lp02_duox/ensamblador.py` + `biblioteca.py`"],
        ["7", "Cargador", "`.hex` o bytes", "RAM desde `0x1000`", "`src/lp02_duox/cargador.py`"],
        ["8", "CPU y FPU", "RAM inicializada", "Salida y estado final", "`emuladorDuos.py`, `instrucciones.py`, `fpu.lib`, `mate.lib`"],
        ["9", "Interfaz", "Máquina", "Consola o visor", "`ejecutar.py`, `interfaz.py`, `visor.py`"],
    ]
    story.append(make_table(filas, [0.7 * cm, 3.1 * cm, 2.5 * cm, 3.3 * cm, FRAME_W - 9.6 * cm]))
    story.append(caption_line("Tabla 1. Cadena única del SPL. La versión 1.1 dejó un solo preprocesador, un solo ensamblador y un solo cargador."))

    story.append(P("**Dos frentes equivalentes del compilador.** `compilador/` es la implementación "
                   "didáctica en Python con PLY: expone `--tokens`, `--ast` y `--tabla`, y es la "
                   "que se usa en esta guía para mostrar el frente del compilador. "
                   "`compilador YACC/` es la entrega en C99 + FLEX + Bison: genera el `.asm` "
                   "que se ensambla y ejecuta. Ambas respetan el mismo léxico, la misma gramática "
                   "y el mismo modelo de ejecución. En las fases 2 a 5 los tokens, el AST y la tabla "
                   "de símbolos se muestran con el frente PLY; el `.asm`, el listado, el mapa de "
                   "memoria y la traza de ejecución provienen del frente YACC."))

    story += subsection("1.2 Palabras reservadas (38)")
    kw = [
        ("if", 258, "Abre una bifurcación condicional."),
        ("elif", 259, "Rama condicional intermedia."),
        ("else", 260, "Rama alternativa por defecto."),
        ("fi", 261, "Cierra el bloque if/elif/else."),
        ("while", 262, "Bucle con condición previa."),
        ("do", 263, "Inicia el cuerpo de while o for."),
        ("done", 264, "Cierra el cuerpo de un bucle."),
        ("for", 265, "Bucle sobre colección o rango."),
        ("in", 266, "Pertenencia en for."),
        ("break", 267, "Sale del bucle activo."),
        ("continue", 268, "Salta a la siguiente iteración."),
        ("return", 269, "Retorna de una función o procedimiento."),
        ("int", 270, "Entero con signo de 64 bits."),
        ("float", 271, "IEEE 754 binary64."),
        ("char", 272, "Carácter de 8 bits."),
        ("bool", 273, "Booleano 0/1."),
        ("string", 274, "Cadena terminada en nulo."),
        ("void", 275, "Ausencia de tipo de retorno."),
        ("struct", 276, "Define un TDA."),
        ("array", 277, "Arreglo unidimensional."),
        ("matrix", 278, "Matriz bidimensional."),
        ("true", 279, "Literal booleano verdadero (1)."),
        ("false", 280, "Literal booleano falso (0)."),
        ("null", 281, "Puntero nulo (0)."),
        ("print", 282, "Imprime sin salto de línea."),
        ("println", 283, "Imprime con salto de línea."),
        ("input", 284, "Lee un valor de consola."),
        ("func", 285, "Función con valor de retorno."),
        ("proc", 286, "Procedimiento sin retorno."),
        ("asm", 287, "Bloque de ensamblador inline."),
        ("interrupt", 288, "Califica un manejador de interrupción."),
        ("halt", 289, "Detiene el núcleo actual."),
        ("and", 290, "Conjunción lógica en palabra."),
        ("or", 291, "Disyunción lógica en palabra."),
        ("not", 292, "Negación lógica en palabra."),
        ("sizeof", 295, "Tamaño en bytes de un tipo."),
    ]
    filas = [["Lexema", "Token", "ID", "Rol"]] + [[f"`{k}`", f"`TOKEN_KW_{k.upper()}`", str(i), r] for k, i, r in kw]
    story.append(make_table(filas, [2.0 * cm, 4.4 * cm, 1.0 * cm, FRAME_W - 7.4 * cm], align_center=[2]))
    story.append(caption_line("Tabla 2. Palabras reservadas. `true`, `false` y `null` son literales especiales, aunque el lexer las clasifique como palabras clave."))

    story += subsection("1.3 Identificadores y literales")
    filas = [
        ["Token", "ID", "Ejemplo", "Descripción"],
        ["`TOKEN_ID`", "300", "`factorial`, `_temp`, `Punto2D`", "Nombre definido por el usuario."],
        ["`TOKEN_LIT_INT`", "301", "`0`, `42`, `1000`", "Entero decimal."],
        ["`TOKEN_LIT_HEX`", "302", "`0x1000`, `0xFFFF`", "Entero hexadecimal."],
        ["`TOKEN_LIT_BIN`", "303", "`0b1010`, `0b110011`", "Entero binario."],
        ["`TOKEN_LIT_FLOAT`", "304", "`3.14159`, `2.5e-3`, `.5`, `1.`", "Flotante IEEE 754 binary64."],
        ["`TOKEN_LIT_CHAR`", "305", "`'a'`, `'\\n'`, `'\\x41'`", "Carácter con escapes."],
        ["`TOKEN_LIT_STR`", "306", "`\"Hola\\n\"`, `\"\"`", "Cadena literal."],
        ["`TOKEN_ID_TIPO`", "307", "`Punto2D` tras `struct Punto2D`", "Identificador ya registrado como tipo."],
    ]
    story.append(make_table(filas, [3.0 * cm, 1.0 * cm, 4.7 * cm, FRAME_W - 8.7 * cm], align_center=[1]))
    story.append(caption_line("Tabla 3. Identificadores y literales. `ID_TIPO` es el ajuste del Taller 2 para distinguir `T * x;` de una multiplicación."))

    story += subsection("1.4 Operadores y delimitadores")
    filas = [
        ["Categoría", "Lexemas", "Tokens", "IDs"],
        ["Aritméticos", "`+` `-` `*` `/` `%` `**`", "`PLUS` `MINUS` `MUL` `DIV` `MOD` `POW`", "310-315"],
        ["Relacionales", "`==` `!=` `<` `>` `<=` `>=`", "`EQ` `NEQ` `LT` `GT` `LE` `GE`", "320-325"],
        ["Lógicos", "`&&` `||` `!` `and` `or` `not`", "`LAND` `LOR` `LNOT` + KW", "330-332, 290-292"],
        ["Bits", "`&` `|` `^` `~` `<<` `>>`", "`BAND` `BOR` `BXOR` `BNOT` `SHL` `SHR`", "335-340"],
        ["Asignación", "`=` `+=` `-=` `*=` `/=` `%=`", "`ASSIGN` `PLUS_EQ` `MINUS_EQ` `MUL_EQ` `DIV_EQ` `MOD_EQ`", "345-350"],
        ["Acceso", "`.` `->` `[` `]` `&`", "`DOT` `ARROW` `LBRACKET` `RBRACKET` `AMP`", "355-359"],
    ]
    story.append(make_table(filas, [2.2 * cm, 4.5 * cm, 6.1 * cm, FRAME_W - 12.8 * cm], align_center=[3]))
    story.append(caption_line("Tabla 4. Operadores. El prefijo `TOKEN_OP_` se omite en la columna de tokens."))

    filas = [
        ["Token", "ID", "Lexema", "Uso"],
        ["`TOKEN_LPAREN` / `TOKEN_RPAREN`", "360 / 361", "`(` `)`", "Parámetros, argumentos y agrupación."],
        ["`TOKEN_LBRACE` / `TOKEN_RBRACE`", "362 / 363", "`{` `}`", "Cuerpos, structs y bloques asm."],
        ["`TOKEN_SEMI`", "364", "`;`", "Termina sentencias y declaraciones."],
        ["`TOKEN_COMMA`", "365", "`,`", "Separa argumentos, parámetros y campos."],
        ["`TOKEN_COLON`", "366", "`:`", "Tipo de retorno y tipos de parámetro."],
        ["`TOKEN_DCOLON`", "367", "`::`", "Constantes y nombres cualificados."],
        ["`TOKEN_ARROW_FAT`", "368", "`=>`", "Reservado para una construcción futura."],
        ["`TOKEN_AT`", "369", "`@`", "Anotaciones y mnemónicos `@asm_*`."],
    ]
    story.append(make_table(filas, [5.2 * cm, 1.6 * cm, 2.2 * cm, FRAME_W - 9.0 * cm], align_center=[1, 2]))
    story.append(caption_line("Tabla 5. Delimitadores y puntuación."))

    story += subsection("1.5 Categorías gramaticales")
    filas = [
        ["Categoría", "Contenido"],
        ["`Terminales_Palabras_Clave`", "Control de flujo, tipos, subprogramas, E/S, memoria, CPU y literales especiales."],
        ["`Terminal_Identificador`", "`ID` e `ID_TIPO`."],
        ["`Terminales_Literales`", "Entero decimal, hexadecimal, binario, flotante, carácter y cadena."],
        ["`Terminales_Operadores`", "Aritméticos, relacionales, lógicos, de bits, asignación y acceso."],
        ["`Terminales_Delimitadores`", "Paréntesis, llaves, corchetes, `;`, `,`, `:`, `::`, `=>`, `@`."],
        ["`Terminales_Ensamblador_Inline`", "48 tokens `@asm_*`, uno por instrucción nativa."],
        ["`Elementos_No_Gramaticales`", "Espacios, saltos de línea y comentarios `//` y `/* ... */`; el lexer los elimina."],
    ]
    story.append(make_table(filas, [5.0 * cm, FRAME_W - 5.0 * cm]))
    story.append(caption_line("Tabla 6. Clasificación de terminales usada por el analizador sintáctico."))

    story += subsection("1.6 Esqueleto de la gramática E-BNF")
    filas = [
        ["No terminal", "Producción (resumen)"],
        ["`program`", "`{ topLevelItem }`"],
        ["`topLevelItem`", "anotación, `struct`, rutina, declaración o sentencia."],
        ["`typeSpec`", "`{ 'array' | 'matrix' } baseType`"],
        ["`routineDefinition`", "`[ 'interrupt' ] ( functionDefinition | procedureDefinition )`"],
        ["`statement`", "bloque, `if`, `while`, `for`, `print`, `asm`, `break`, `continue`, `return`, `halt`, expresión o vacío."],
        ["`expression`", "`assignmentExpression`; 14 niveles de precedencia."],
        ["`primaryExpression`", "literal, nombre, constructor, `( expr )`, `sizeof`, `input`; `malloc(bytes)` y `free(p)` son llamadas normales."],
        ["`asmOpcode`", "`@asm_NOP` ... `@asm_DI` (48 alternativas)."],
    ]
    story.append(make_table(filas, [4.0 * cm, FRAME_W - 4.0 * cm]))
    story.append(caption_line("Tabla 7. Resumen de la gramática completa. Son 69 producciones en `docs/gramatica_duoxc.md`."))

    story += subsection("1.7 Mnemónicos inline (48)")
    filas = [
        ["Categoría", "Tokens `@asm_*`", "Rango"],
        ["Aritmética y lógica", "`NOP` `SUM` `SUB` `MUL` `DIV` `MOD` `AND` `OR` `XOR` `NOT` `SHL` `SHR`", "400-411"],
        ["Pila y memoria", "`PUSH` `POP` `DUP` `SWAP` `LOAD` `STORE` `LOAD_OFF` `STORE_OFF` `LOAD_IMM`", "412-420"],
        ["Control de flujo", "`JMP` `JZ` `JNZ` `JGT` `JLT` `CALL` `RET` `HALT`", "421-428"],
        ["Concurrencia", "`GET_CORE` `LOCK` `UNLOCK` `CORE_START` `CORE_YIELD`", "429-433"],
        ["E/S y red", "`IN_PORT` `OUT_PORT` `NET_SEND` `NET_RECV` `NET_STAT` `OUT`", "434-439"],
        ["Sistema", "`CACHE_FLUSH` `MEM_COPY` `SET_FLAGS` `GET_FLAGS` `INT` `IRET` `EI` `DI`", "440-447"],
    ]
    story.append(make_table(filas, [2.9 * cm, FRAME_W - 5.9 * cm, 3.0 * cm], align_center=[2]))
    story.append(caption_line("Tabla 8. Tokens del ensamblador inline. Cada uno se escribe como `@asm_MNEM` dentro de `asm { ... }`."))

    story += subsection("1.8 Tipos y representación")
    filas = [
        ["Tipo", "Representación en DUOS", "Tamaño"],
        ["`int`", "Complemento a dos, palabra de 64 bits.", "8 bytes"],
        ["`float`", "Patrón IEEE 754 binary64; lo opera el FPU.", "8 bytes"],
        ["`char`", "Código 0-255 en una palabra.", "8 bytes"],
        ["`bool`", "0 o 1.", "8 bytes"],
        ["`string`", "Dirección de `[largo | c0 | c1 | ...]`.", "8 bytes (la dirección)"],
        ["`T*`", "Dirección; `null` es 0.", "8 bytes"],
        ["`struct T`", "Campos contiguos en orden de declaración.", "suma de campos"],
        ["`array T v[n]`", "`[capacidad | longitud | e0 ... e(n-1)]`.", "16 + 8n"],
        ["`matrix T m[f][c]`", "`[filas | columnas | a00 ...]` por filas.", "16 + 8fc"],
    ]
    story.append(make_table(filas, [3.0 * cm, FRAME_W - 5.4 * cm, 2.4 * cm], align_center=[2]))
    story.append(caption_line("Tabla 9. Modelo de datos del compilador. Los encabezados de arreglos y matrices coinciden con `estructuras.lib`."))

    story += subsection("1.9 Precedencia y asociatividad")
    filas = [
        ["Nivel", "Operadores / construcciones", "Asociatividad"],
        ["1", "`f(...)`, `a[...]`, `a.m`, `a->m`", "izquierda"],
        ["2", "`+ - ! not ~ & *` unarios", "derecha"],
        ["3", "`**`", "derecha"],
        ["4", "`* / %`", "izquierda"],
        ["5", "`+ -`", "izquierda"],
        ["6", "`<< >>`", "izquierda"],
        ["7", "`< > <= >=`", "izquierda"],
        ["8", "`== !=`", "izquierda"],
        ["9", "`&`", "izquierda"],
        ["10", "`^`", "izquierda"],
        ["11", "`|`", "izquierda"],
        ["12", "`&&`, `and`", "izquierda"],
        ["13", "`||`, `or`", "izquierda"],
        ["14", "`= += -= *= /= %=`", "derecha"],
    ]
    story.append(make_table(filas, [1.2 * cm, FRAME_W - 4.0 * cm, 2.8 * cm], align_center=[0, 2]))
    story.append(caption_line("Tabla 10. De mayor a menor precedencia. `-2**2` se interpreta como `-(2**2)`; `2**-1` es válido. La declaración operativa del parser PLY está en la tabla 18."))

    story += subsection("1.10 ISA nativa de DUOS (48 instrucciones)")
    isa = [
        ("Aritmética y lógica", "NOP", "0x00", "Tipo 0", "No hace nada."),
        ("", "SUM", "0x01", "Tipo 0", "TOS <- TOS + NOS; actualiza Z N C V."),
        ("", "SUB", "0x02", "Tipo 0", "TOS <- NOS - TOS; actualiza Z N C V."),
        ("", "MUL", "0x03", "Tipo 0", "TOS <- TOS * NOS; actualiza Z N."),
        ("", "DIV", "0x04", "Tipo 0", "TOS <- TOS // NOS; detiene si NOS = 0."),
        ("", "MOD", "0x05", "Tipo 0", "TOS <- TOS % NOS; detiene si NOS = 0."),
        ("", "AND", "0x06", "Tipo 0", "TOS <- TOS & NOS."),
        ("", "OR", "0x07", "Tipo 0", "TOS <- TOS | NOS."),
        ("", "XOR", "0x08", "Tipo 0", "TOS <- TOS ^ NOS."),
        ("", "NOT", "0x09", "Tipo 0", "TOS <- ~TOS."),
        ("", "SHL", "0x0A", "Tipo 0", "TOS <- (NOS << TOS) mod 2^64."),
        ("", "SHR", "0x0B", "Tipo 0", "TOS <- NOS >> TOS (lógico)."),
        ("Pila y memoria", "PUSH", "0x10", "Tipo 1", "NOS <- TOS; TOS <- inmediato."),
        ("", "POP", "0x11", "Tipo 0", "TOS <- NOS; NOS <- 0."),
        ("", "DUP", "0x12", "Tipo 0", "NOS <- TOS."),
        ("", "SWAP", "0x13", "Tipo 0", "Intercambia TOS y NOS."),
        ("", "LOAD", "0x14", "Tipo 1", "NOS <- TOS; TOS <- MEM[dir]."),
        ("", "STORE", "0x15", "Tipo 1", "MEM[dir] <- TOS."),
        ("", "LOAD_OFF", "0x16", "Tipo 0", "Desapila offset; TOS <- MEM[BP + offset]."),
        ("", "STORE_OFF", "0x17", "Tipo 0", "Desapila offset y valor; MEM[BP + offset] <- valor."),
        ("", "LOAD_IMM", "0x18", "Tipo 1", "TOS <- inmediato (alias LDI)."),
        ("Control de flujo", "JMP", "0x20", "Tipo 1", "PC <- dir."),
        ("", "JZ", "0x21", "Tipo 1", "Salta si Z = 1."),
        ("", "JNZ", "0x22", "Tipo 1", "Salta si Z = 0."),
        ("", "JGT", "0x23", "Tipo 1", "Salta si Z = 0 y N = V."),
        ("", "JLT", "0x24", "Tipo 1", "Salta si N != V."),
        ("", "CALL", "0x25", "Tipo 1", "Apila PC + 9 y salta."),
        ("", "RET", "0x26", "Tipo 0", "PC <- desapila de la pila de memoria."),
        ("", "HALT", "0x27", "Tipo 0", "Detiene el núcleo actual."),
        ("Concurrencia", "GET_CORE", "0x30", "Tipo 0", "Empuja CORE_ID."),
        ("", "LOCK", "0x31", "Tipo 0", "LOCK <- 1."),
        ("", "UNLOCK", "0x32", "Tipo 0", "LOCK <- 0."),
        ("", "CORE_START", "0x33", "Tipo 1", "Arranca el núcleo 1 en dir; SP = BP = 0xF800."),
        ("", "CORE_YIELD", "0x34", "Tipo 0", "Fuerza el cambio de turno."),
        ("E/S y red", "IN_PORT", "0x40", "Tipo 0", "Lee un puerto y empuja su valor."),
        ("", "OUT_PORT", "0x41", "Tipo 0", "Escribe valor en puerto."),
        ("", "NET_SEND", "0x42", "Tipo 0", "Envía MEM[dir .. dir+largo) al NIC."),
        ("", "NET_RECV", "0x43", "Tipo 0", "Copia un paquete recibido a MEM[dir]."),
        ("", "NET_STAT", "0x44", "Tipo 0", "Empuja bytes pendientes."),
        ("", "OUT", "0x45", "Tipo 0", "Escribe chr(TOS & 0xFF) en consola."),
        ("Sistema", "CACHE_FLUSH", "0x50", "Tipo 0", "Sin efecto: no hay caché modelada."),
        ("", "MEM_COPY", "0x51", "Tipo 2", "Copia n palabras de origen a destino."),
        ("", "SET_FLAGS", "0x52", "Tipo 0", "Actualiza C Z N V LOCK."),
        ("", "GET_FLAGS", "0x53", "Tipo 0", "Empuja el estado de las banderas."),
        ("", "INT", "0x54", "Tipo 0", "PC <- MEM[vector * 8]; apila PC+1 y PSW.I."),
        ("", "IRET", "0x55", "Tipo 0", "Restaura PSW.I y PC."),
        ("", "EI", "0x56", "Tipo 0", "I <- 1."),
        ("", "DI", "0x57", "Tipo 0", "I <- 0."),
    ]
    filas = [["Categoría", "Mnemónico", "Opcode", "Formato", "Efecto"]] + [list(x) for x in isa]
    story.append(make_table(filas, [2.2 * cm, 2.5 * cm, 1.4 * cm, 1.5 * cm, FRAME_W - 7.6 * cm], align_center=[2, 3]))
    story.append(caption_line("Tabla 11. Repertorio completo. Tipo 0 = 1 byte; Tipo 1 = 1 + 8 bytes; Tipo 2 = 1 + 16 bytes; operandos big-endian."))

    story += subsection("1.11 Registros, banderas y memoria")
    filas = [
        ["Elemento", "Tamaño", "Función"],
        ["`PC`", "64 bits", "Dirección de la siguiente instrucción."],
        ["`SP`", "64 bits", "Tope de la pila de memoria; crece hacia direcciones menores."],
        ["`BP`", "64 bits", "Base del marco; la usan `LOAD_OFF` y `STORE_OFF`."],
        ["`TOS` / `NOS`", "64 bits", "Pila de dos registros para operar."],
        ["`PSW`", "64 bits", "Banderas `C Z N V I LOCK` y `CORE_ID` (bits 8-15)."],
    ]
    story.append(make_table(filas, [2.7 * cm, 2.0 * cm, FRAME_W - 4.7 * cm]))
    story.append(caption_line("Tabla 12. Registros. Cada núcleo tiene su propio juego; RAM, puertos y NIC son compartidos."))

    filas = [
        ["Zona", "Rango", "Uso"],
        ["Vectores", "`0x0000-0x00F8`", "0 teclado, 1 print; 2-7 `mate`; 16-29 FPU; 8-15 y 30-31 libres."],
        ["ISR y llamada al sistema", "`0x0100`, `0x0200`", "Retorno de teclado e impresión."],
        ["Programa", "`0x1000-0xEFFF`", "Código, datos y bibliotecas enlazadas."],
        ["Pilas", "`0xF000-0xFFFF`", "Núcleo 0 desde `0xFFFF`; núcleo 1 desde `0xF800`; 2 KB cada una."],
        ["RAM", "64 KB", "Direcciones de 16 bits; palabra de 64 bits."],
    ]
    story.append(make_table(filas, [3.5 * cm, 3.0 * cm, FRAME_W - 6.5 * cm]))
    story.append(caption_line("Tabla 13. Mapa de memoria de la máquina emulada."))

    story += subsection("1.12 Artefactos, bibliotecas y métricas")
    filas = [
        ["Artefacto", "Contenido", "Produce", "Consume"],
        ["`.dx`", "Fuente DUOXC.", "Editor", "Preprocesador / compilador."],
        ["`.asm`", "Ensamblador DUOS.", "Generador de código", "Ensamblador."],
        ["`.hex`", "Código máquina hexadecimal.", "Ensamblador", "Cargador / emulador."],
        ["`.lst`", "Listado dirección + bytes + fuente.", "Ensamblador", "Depuración y visor."],
        ["`.sym`", "Tabla de símbolos y bibliotecas.", "Ensamblador", "Depuración y visor."],
        ["`.lib`", "Interfaz + código precompilado + reubicación.", "`ensamblador.py --bibliotecas`", "Enlace."],
        ["`.pp.asm`", "Salida intermedia del preprocesador.", "Preprocesador", "Ensamblador."],
    ]
    story.append(make_table(filas, [1.7 * cm, 6.3 * cm, 4.1 * cm, FRAME_W - 12.1 * cm]))
    story.append(caption_line("Tabla 14. Artefactos que aparecen durante la cadena."))

    filas = [
        ["Biblioteca", "Fuente", "Código", "Contenido"],
        ["`macros.lib`", "`macros.inc`", "0 bytes", "47 macros y 20 constantes; interfaz del FPU."],
        ["`fpu.lib`", "`fpu.asm`", "13.960 bytes", "FPU IEEE 754 (FADD ... FHEX, PRINTU); requiere `macros`."],
        ["`mate.lib`", "`mate.inc`", "7.030 bytes", "40 instrucciones matemáticas y sus subrutinas; requiere `macros` y `fpu`."],
        ["`estructuras.lib`", "`estructuras.inc`", "0 bytes", "Listas y matrices de la Tarea 29; requiere `macros`."],
    ]
    story.append(make_table(filas, [3.1 * cm, 3.2 * cm, 2.2 * cm, FRAME_W - 8.5 * cm]))
    story.append(caption_line("Tabla 15. Bibliotecas precompiladas. Las macros viajan como texto y se expanden en el programa que las usa."))

    filas = [
        ["Métrica", "Valor"],
        ["Palabras reservadas", "38 códigos (258-295)"],
        ["Tokens léxicos", "300-447, incluidos 48 `@asm_*`"],
        ["Producciones de la gramática", "69"],
        ["Instrucciones nativas", "48"],
        ["Palabra / RAM / núcleos", "64 bits / 64 KB / 2"],
        ["Operaciones de `mate`", "40"],
        ["Prueba léxica", "760 tokens, 274 líneas, 80 símbolos, 0 errores"],
        ["Gramática", "13/13 programas con los mismos terminales"],
        ["Compilador", "23 casos de prueba"],
        ["Euclides compilado", "3.862 bytes, 0x1000-0x1F15, 1.541 instrucciones"],
    ]
    story.append(make_table(filas, [5.6 * cm, FRAME_W - 5.6 * cm]))
    story.append(caption_line("Tabla 16. Números de referencia del proyecto."))
    story.append(PageBreak())
    return story


def seccion_fases():
    story = []
    story += section("2. Guía fase por fase con el algoritmo de Euclides")
    story.append(P("El mismo programa se sigue en todas las fases. Calcula el máximo común divisor "
                   "de 252 y 105 con el algoritmo de Euclides y debe imprimir 21. Se elige porque "
                   "solo usa enteros, un ciclo y una llamada: deja ver con claridad el flujo de "
                   "tokens, el AST, la tabla de símbolos, el código, el ensamblado y la ejecución."))

    fuente = r"""
// ============================================================================
// PRUEBA 1: ALGORITMO DE EUCLIDES (Máximo Común Divisor - MCD)
// Lenguaje: DUOXC (.dx) - Taller #02 (Requerimiento explícito)
// ============================================================================

func euclides_mcd(int a, int b) : int {
    while b != 0 do
        int temp = b;
        b = a % b;
        a = temp;
    done
    return a;
}

proc main() {
    int num1 = 252;
    int num2 = 105;
    int mcd = euclides_mcd(num1, num2);

    println("MCD de 252 y 105:");
    print(mcd); // Resultado esperado: 21
    println("");
}
"""
    story.append(code(fuente, 7.2))
    story.append(caption_line("Fuente 1. `compilador YACC/pruebas/prueba1_euclides.dx`, el programa conductor de la guía."))

    # ---------------------------------------------------------------- fase 1
    story += subsection("Fase 1. Preprocesador: texto antes que sintaxis")
    story.append(P("**Teoría.** El preprocesador es un filtro textual. No entiende tipos ni "
                   "expresiones: incluye archivos, sustituye macros y decide qué bloques se "
                   "compilan. Su salida debe ser texto válido para la fase siguiente. Los "
                   "errores típicos son includes inexistentes, macros con aridad distinta y "
                   "condicionales sin cerrar."))
    story.append(P("**Nuestra implementación.** `preprocesador/src/pp.l` (FLEX) con `macros.c` y "
                   "`main.c` (C99). Reconoce directivas ancladas al inicio de línea, sin distinguir "
                   "mayúsculas: `#include`, `.INCLUDE`, `#define` de objeto y con parámetros, "
                   "`#undef`, `#ifdef`, `#ifndef`, `#else`, `#endif` y `#error`. Busca includes en el "
                   "directorio del archivo y en los `-I`; acepta `-D`, `-o` y `-m` (marcas "
                   "`#linea` para conservar archivo y línea). Si el include pide `x` y existe `x.lib`, "
                   "no copia texto: emite `.BIBLIOTECA \"x.lib\"` una sola vez para que el ensamblador "
                   "la enlace. Límites: 256 marcos, 128 condicionales, 32 niveles de include y 64 "
                   "macros expandiéndose a la vez."))
    story.append(P("**Euclides en esta fase.** El fuente no tiene directivas, así que la salida es "
                   "el mismo texto. Para ver la sustitución se usa esta variante controlada del "
                   "mismo programa; el resto del archivo no cambia."))
    story.append(code(r"""
#define A 252
#define B 105
...
int num1 = A;
int num2 = B;
""", 7.2))
    story.append(code(r"""
int num1 = 252;
int num2 = 105;
""", 7.2))
    story.append(P("En el frente PLY, el `.asm` generado lleva `#include <macros>`; el preprocesador "
                   "lo convierte en `.BIBLIOTECA \".../macros.lib\"` y el ensamblador la enlaza. "
                   "Ese es el mismo mecanismo, ya en la fase 6."))

    # ---------------------------------------------------------------- fase 2
    story += subsection("Fase 2. Análisis léxico: de caracteres a tokens")
    story.append(P("**Teoría.** El lexer convierte una cadena de caracteres en una secuencia de "
                   "tokens. Cada token lleva tipo, lexema y línea. Las reglas se escriben con "
                   "expresiones regulares y se implementan con un autómata finito determinista; "
                   "ante varias reglas gana la coincidencia más larga y, si empatan, la primera. "
                   "Espacios, saltos y comentarios se descartan."))
    story.append(P("**Nuestra implementación.** `AnalizadorLexico/duoxc.l` (FLEX) define 38 palabras "
                   "reservadas, identificadores, literales decimales/hex/binarios/flotantes, "
                   "caracteres y cadenas con escapes, operadores, delimitadores y los 48 "
                   "mnemónicos `@asm_*` (400-447). Los códigos empiezan en 258 para Bison/Yacc. "
                   "La tabla de símbolos es un arreglo de 512 `Simbolo` con nombre, categoría, tipo, "
                   "ámbito, línea de declaración, apariciones y líneas de uso. `TOKEN_ID_TIPO` (307) "
                   "se emite cuando el nombre ya fue declarado con `struct`. El frente PLY "
                   "(`compilador/lexico.py`) reproduce las mismas reglas."))
    story.append(P("**Euclides en esta fase.** El programa produce 78 tokens y 0 errores léxicos. "
                   "Este es el comienzo real del flujo:"))
    filas = [
        ["Línea", "Lexema", "Token", "ID"],
        ["6", "`func`", "`KW_FUNC`", "285"],
        ["6", "`euclides_mcd`", "`ID`", "300"],
        ["6", "`(`", "`LPAREN`", "360"],
        ["6", "`int`", "`KW_INT`", "270"],
        ["6", "`a`", "`ID`", "300"],
        ["6", "`,`", "`COMMA`", "365"],
        ["6", "`int`", "`KW_INT`", "270"],
        ["6", "`b`", "`ID`", "300"],
        ["6", "`)`", "`RPAREN`", "361"],
        ["6", "`:`", "`COLON`", "366"],
        ["6", "`int`", "`KW_INT`", "270"],
        ["6", "`{`", "`LBRACE`", "362"],
        ["7", "`while`", "`KW_WHILE`", "262"],
        ["7", "`b`", "`ID`", "300"],
        ["7", "`!=`", "`OP_NEQ`", "321"],
        ["7", "`0`", "`LIT_INT`", "301"],
        ["7", "`do`", "`KW_DO`", "263"],
    ]
    story.append(make_table(filas, [1.4 * cm, 4.2 * cm, 4.2 * cm, 1.4 * cm], align_center=[0, 3]))
    story.append(caption_line("Tabla 17. Primeros tokens de Euclides. En la línea 9, `%` es `OP_MOD` (314). En este programa no aparece `ID_TIPO`."))
    story.append(P("El resumen real del analizador es `78 tokens, 0 errores léxicos`; la tabla de "
                   "símbolos del lexer no se usa aquí para tipar, solo para reconocer nombres y "
                   "contextos."))

    # ---------------------------------------------------------------- fase 3
    story += subsection("Fase 3. Análisis sintáctico: de tokens a AST")
    story.append(P("**Teoría.** El parser comprueba que la secuencia de tokens pertenece a la "
                   "gramática libre de contexto. Un parser LALR(1) usa una pila, una tabla de "
                   "estados y reducciones; cuando reduce una producción ejecuta una acción "
                   "semántica que construye un nodo del árbol de sintaxis abstracta (AST). La "
                   "precedencia y la asociatividad resuelven la ambigüedad de las expresiones. "
                   "La recuperación de errores permite informar varios errores en una pasada."))
    story.append(P("**Nuestra implementación.** La gramática E-BNF completa está en "
                   "`docs/gramatica_duoxc.md` (69 producciones). `compilador/sintactico.py` usa PLY "
                   "y construye el AST en `arbol.py`; `compilador YACC/duoxc.y` usa Bison y "
                   "`ast.c`. `ID_TIPO` evita la ambigüedad de `T * x;`. Las reglas `error ';'` "
                   "descartan hasta el siguiente `;` y siguen."))
    story.append(P("**Precedencia del parser.** El frente PLY la declara en la tupla "
                   "`precedence` de `compilador/sintactico.py`; el frente Bison la codifica en la "
                   "jerarquía de no terminales de `duoxc.y`. De menor a mayor (1 = menor, "
                   "12 = mayor):"))
    filas = [
        ["Nivel", "Tokens", "Operadores", "Asociatividad"],
        ["1", "`KW_OR`, `OP_LOR`", "`or`, `||`", "izquierda"],
        ["2", "`KW_AND`, `OP_LAND`", "`and`, `&&`", "izquierda"],
        ["3", "`KW_NOT`", "`not`", "derecha"],
        ["4", "`OP_EQ`, `OP_NEQ`, `OP_LT`, `OP_GT`, `OP_LE`, `OP_GE`", "`==` `!=` `<` `>` `<=` `>=`", "no asociativa"],
        ["5-7", "`OP_BOR`, `OP_BXOR`, `OP_BAND`", "`|` `^` `&`", "izquierda, en ese orden"],
        ["8", "`OP_SHL`, `OP_SHR`", "`<<` `>>`", "izquierda"],
        ["9", "`OP_PLUS`, `OP_MINUS`", "`+` `-`", "izquierda"],
        ["10", "`OP_MUL`, `OP_DIV`, `OP_MOD`", "`*` `/` `%`", "izquierda"],
        ["11", "`UNARIO`", "`+` `-` `~` `!` `&` `*` unarios", "derecha"],
        ["12", "`OP_POW`", "`**`", "derecha"],
    ]
    tabla_prec = make_table(filas, [1.1 * cm, 5.5 * cm, 4.2 * cm, FRAME_W - 10.8 * cm], align_center=[0])
    tabla_prec.setStyle(TableStyle([
        ("TOPPADDING", (0, 0), (-1, -1), 1.6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6),
    ]))
    story.append(KeepTogether([
        tabla_prec,
        caption_line("Tabla 18. Precedencia declarada al analizador sintáctico PLY (`UNARIO` = pseudo-token de `%prec`)."),
    ]))
    story.append(P("En la tabla, los niveles 5-7 agrupan `|`, `^` y `&` en ese orden. Las "
                   "comparaciones son `nonassoc` y `not` queda por debajo de ellas; la asignación y "
                   "los operadores postfijos se resuelven por la forma de las producciones "
                   "`assignmentExpression`, `postfixExpression` y `postfixOperator`, no por una "
                   "entrada de precedencia. La tabla 10 de la sección 1.9 da la vista completa de "
                   "la E-BNF."))
    story.append(P("**Construcción visual del AST.** Para no perderse en el programa completo, se "
                   "usa la sentencia `b = a % b;`, que es la línea 9 de Euclides. El parser reduce de "
                   "abajo hacia arriba: primero reconoce las hojas, después la expresión `%` y al "
                   "final la asignación. El `;` solo cierra la sentencia."))
    def par_ast(nombres):
        filas_img = []
        for nombre in nombres:
            ruta = os.path.join(IMAGENES, nombre)
            filas_img.append([RLImage(ruta, width=12.0 * cm, height=7.875 * cm)])
        tabla = Table(filas_img, colWidths=[FRAME_W])
        tabla.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        return tabla

    story.append(KeepTogether([par_ast(["ast_paso1.png", "ast_paso2.png"])]))
    story.append(CondPageBreak(15.5 * cm))
    story.append(KeepTogether([
        par_ast(["ast_paso3.png", "ast_paso4.png"]),
        caption_line("Figura 1. Construcción del AST de `b = a % b;` en cuatro pasos. Los nodos internos van en azul oscuro; las hojas, en azul claro; el nodo nuevo de cada paso lleva la marca verde."),
    ]))
    story.append(P("**Euclides en esta fase.** El AST real, decorado con tipos, es este extracto:"))
    ast = r"""
Programa()
  .decls:
    Funcion(clase='func', nombre='euclides_mcd')
      .params:
        Param(nombre='a') -> Tipo int
        Param(nombre='b') -> Tipo int
      .tipo_ret: Tipo int
      .cuerpo:
        Mientras()
          .cond:
            Binaria(op='!=') : bool
              .izq: Ident(nombre='b') : int
              .der: Literal(valor=0, clase='int') : int
          .cuerpo:
            DeclVar(nombre='temp') : int
              .init: Ident(nombre='b') : int
            Asignacion(op='=')
              .destino: Ident(nombre='b') : int
              .expr: Binaria(op='%') : int
                .izq: Ident(nombre='a') : int
                .der: Ident(nombre='b') : int
            Asignacion(op='=')
              .destino: Ident(nombre='a') : int
              .expr: Ident(nombre='temp') : int
        Retornar()
          .expr: Ident(nombre='a') : int
    Funcion(clase='proc', nombre='main')
      .tipo_ret: Tipo void
      .cuerpo:
        DeclVar(nombre='num1') : int  init: Literal(252)
        DeclVar(nombre='num2') : int  init: Literal(105)
        DeclVar(nombre='mcd') : int
          .init: Llamada(nombre='euclides_mcd')
            .args: Ident(num1) : int, Ident(num2) : int
        Imprimir(salto=True)  args: Literal('MCD de 252 y 105:')
        Imprimir(salto=False) args: Ident('mcd') : int
        Imprimir(salto=True)  args: Literal('')
"""
    story.append(code(ast, 6.9))
    story.append(caption_line("AST 1. Extracto de `python3 compilador/duoxc.py ... --ast`. El árbol ya trae el tipo de cada expresión."))

    # ---------------------------------------------------------------- fase 4
    story += subsection("Fase 4. Análisis semántico: nombres, tipos y marcos")
    story.append(P("**Teoría.** El análisis semántico responde: ¿existe el nombre?, ¿en qué ámbito?, "
                   "¿qué tipo tiene?, ¿es asignable?, ¿los argumentos coinciden con la firma?, "
                   "¿el `return` corresponde a una función? También calcula el tamaño de los "
                   "marcos y decide qué llamadas son recursivas. Se necesitan dos pasadas porque "
                   "una función o un `struct` puede usarse antes de declararse."))
    story.append(P("**Nuestra implementación.** `compilador YACC/semantico.c` hace dos pasadas: "
                   "structs, firmas y globales primero; cuerpos, tipos, lvalues, ciclos y retornos "
                   "después. `tabla_simbolos.c` mantiene una pila de ámbitos y desplazamientos. "
                   "`compilador/semantico.py` hace cinco pasadas equivalentes. Reglas: `int` a "
                   "`float` es implícito; `float` a `int` requiere `int(...)`; `array` y `matrix` "
                   "se pasan por referencia; `struct` y escalares por valor; `break` y `continue` "
                   "solo dentro de ciclos."))
    story.append(P("**Euclides en esta fase.** La tabla real del frente PLY queda así:"))
    filas = [
        ["Ámbito", "Nombre", "Categoría", "Tipo", "Ubicación"],
        ["global", "`euclides_mcd`", "función", "`(int,int) -> int`", "`dx_f_euclides_mcd`"],
        ["global", "`main`", "procedimiento", "`() -> void`", "`dx_f_main`"],
        ["`euclides_mcd`", "`a`", "parámetro", "`int`", "marco +8"],
        ["`euclides_mcd`", "`b`", "parámetro", "`int`", "marco +16"],
        ["`euclides_mcd`", "`temp`", "local", "`int`", "marco +24"],
        ["`main`", "`num1`", "local", "`int`", "marco +8"],
        ["`main`", "`num2`", "local", "`int`", "marco +16"],
        ["`main`", "`mcd`", "local", "`int`", "marco +24"],
    ]
    story.append(make_table(filas, [2.5 * cm, 3.0 * cm, 2.4 * cm, 3.3 * cm, FRAME_W - 11.2 * cm]))
    story.append(caption_line("Tabla 19. Tabla de símbolos de Euclides. `euclides_mcd` no es recursiva, así que usa un marco estático."))
    story.append(P("Comprobaciones concretas: `b != 0` es `bool`; `a % b` exige dos enteros; la "
                   "llamada `euclides_mcd(num1, num2)` tiene dos argumentos `int` para dos "
                   "parámetros `int`; `return a` es válido porque la rutina es `func int`; `main` "
                   "es el punto de entrada."))

    # ---------------------------------------------------------------- fase 5
    story += subsection("Fase 5. Generación de código: del AST al ensamblador DUOS")
    story.append(P("**Teoría.** La generación dirigida por la sintaxis recorre el AST y emite "
                   "código. Como DUOS solo tiene dos registros de trabajo (`TOS` y `NOS`), una "
                   "expresión anidada no cabe en registros: el generador produce código de tres "
                   "direcciones, guarda cada subexpresión en un temporal de memoria y usa "
                   "etiquetas para ciclos y saltos. Cada rutina tiene un marco con parámetros, "
                   "locales y temporales; la convención de llamada fija dónde va el valor de "
                   "retorno."))
    story.append(P("**Nuestra implementación.** `compilador/generador.py` y "
                   "`compilador YACC/generador.c` emiten `.asm`. Usan `dx_FP` (marco), `dx_SPS` "
                   "(pila de marcos), `dx_HEAP` (montículo), `dx_R1`/`dx_R2` (temporales), "
                   "`dx_RV` (retorno) y rutinas de soporte como `dx_rt_mods`, "
                   "`dx_rt_print_int` y `dx_rt_print_str`. El acceso al marco se hace con "
                   "`LOAD_OFF`/`STORE_OFF` y `BP = 0xFFFF`; la variante PLY usa direcciones "
                   "estáticas `dx_m_<rutina>+offset` cuando la rutina no es recursiva."))
    story.append(P("**Euclides en esta fase.** Extracto real del `.asm` generado por el frente YACC:"))
    asm = r"""
dx_while_1:
    LOAD dx_FP
    PUSH 16
    SUM
    PUSH 65535
    SUB
    LOAD_OFF              ; b
    PUSH 0
    SUB                   ; Z = (b == 0)
    JZ dx_done_2
    ...
    LOAD dx_FP
    PUSH 80
    SUM
    PUSH 65535
    SUB
    LOAD_OFF              ; a
    STORE dx_R1
    LOAD dx_FP
    PUSH 88
    SUM
    PUSH 65535
    SUB
    LOAD_OFF              ; b
    STORE dx_R2
    CALL dx_rt_mods       ; dx_RV = a % b
    LOAD dx_RV
    ...
    JMP dx_while_1
"""
    story.append(KeepTogether([
        code(asm, 7.0),
        caption_line("ASM 1. Ciclo de Euclides. `dx_rt_mods` implementa `%` con signo y detecta división entre cero; el resultado vuelve en `dx_RV`."),
    ]))
    story.append(P("La llamada desde `main` y el área de datos también son directas: se cargan "
                   "`252` y `105`, se pasan a `dx_f_euclides_mcd`, se recoge `dx_RV` y se imprimen "
                   "la cadena y el entero con las rutinas de soporte. La salida real del programa "
                   "es `MCD de 252 y 105:` seguida de `21`."))

    # ---------------------------------------------------------------- fase 6
    story += subsection("Fase 6. Ensamblador y enlazador: de .asm a .hex")
    story.append(P("**Teoría.** El ensamblador traduce mnemónicos a bytes. En dos pasadas: la "
                   "primera avanza el contador de ubicación y registra etiquetas; la segunda "
                   "resuelve referencias hacia adelante y emite el código. Las macros se expanden "
                   "antes de contar. Un enlazador coloca bibliotecas, reubica direcciones propias "
                   "y resuelve referencias externas."))
    story.append(P("**Nuestra implementación.** `src/lp02_duox/ensamblador.py` pasa el fuente por "
                   "el preprocesador, lo tokeniza con PLY (`lexico_asm.py`), expande macros, carga "
                   "bibliotecas `.lib` (`biblioteca.py`), hace dos pasos y escribe `.hex`, `.lst` "
                   "y `.sym`. Reconoce las 48 instrucciones, `.WORD`, `.DOUBLE`, `.VAR`, `.EQU`, "
                   "`.BIBLIOTECA`, `REUBICA` y `EXTREF`. Los formatos son 1, 9 y 17 bytes, con "
                   "operandos big-endian. `macros.lib` aporta 47 macros; `fpu.lib`, `mate.lib` y "
                   "`estructuras.lib` se enlazan después del programa."))
    story.append(P("**Euclides en esta fase.** El binario real ocupa 3.862 bytes, de `0x1000` a "
                   "`0x1F15`, y tiene 34 entradas en `.sym`. Estas filas del listado muestran los "
                   "formatos:"))
    filas = [
        ["Dirección", "Bytes", "Fuente", "Lectura"],
        ["`1000`", "`10 00 00 00 00 00 00 1F 16`", "`PUSH dx_fin_programa`", "Opcode 0x10 + 8 bytes."],
        ["`102D`", "`25 00 00 00 00 00 00 16 5C`", "`CALL dx_f_main`", "Opcode 0x25 + destino."],
        ["`1036`", "`27`", "`HALT`", "Tipo 0: 1 byte."],
        ["`107A`", "`14 00 00 00 00 00 00 1D 86`", "`LOAD dx_FP`", "Opcode 0x14 + dirección."],
        ["`1152`", "`22 00 00 00 00 00 00 11 6D`", "`JNZ dx_cmp_t_3`", "Salto condicional."],
        ["`1362`", "`25 00 00 00 00 00 00 1D 69`", "`CALL dx_rt_mods`", "Llamada a rutina de soporte."],
        ["`15A4`", "`20 00 00 00 00 00 00 10 7A`", "`JMP dx_while_1`", "Salto absoluto al ciclo."],
    ]
    story.append(make_table(filas, [1.5 * cm, 5.0 * cm, 4.6 * cm, FRAME_W - 11.1 * cm], align_center=[0]))
    story.append(caption_line("Tabla 20. Extracto del listado. Cada instrucción de tipo 1 ocupa 9 bytes; las aritméticas de tipo 0 ocupan 1."))
    filas = [
        ["Símbolo", "Dirección", "Clase"],
        ["`dx_inicio`", "`0x1000`", "código"],
        ["`dx_f_euclides_mcd`", "`0x1037`", "código"],
        ["`dx_while_1`", "`0x107A`", "código"],
        ["`dx_done_2`", "`0x15AD`", "código"],
        ["`dx_f_main`", "`0x165C`", "código"],
        ["`dx_rt_mods`", "`0x1D69`", "código"],
        ["`dx_FP`", "`0x1D86`", "dato"],
        ["`dx_fin_programa`", "`0x1F16`", "código"],
    ]
    story.append(make_table(filas, [5.0 * cm, 3.0 * cm, FRAME_W - 8.0 * cm]))
    story.append(caption_line("Tabla 21. Subconjunto de `.sym` para Euclides. El binario no enlaza bibliotecas porque el generador emite sus propias rutinas de impresión y módulo."))

    # ---------------------------------------------------------------- fase 7
    story += subsection("Fase 7. Cargador: el binario llega a RAM")
    story.append(P("**Teoría.** El cargador toma la imagen ya enlazada y la copia en memoria. No "
                   "resuelve símbolos: eso ya lo hizo el enlazador. Deja el `PC` en el punto de "
                   "entrada y prepara las pilas y los núcleos. El programa debe caber en la RAM y "
                   "no invadir la zona de pila."))
    story.append(P("**Nuestra implementación.** `src/lp02_duox/cargador.py` copia bytes o el texto "
                   "de un `.hex` desde `0x1000`, comprueba que quepan en los 64 KB, pone "
                   "`PC = 0x1000` y reinicia los núcleos. `EmuladorDUOS` hereda de `Cargador`, así "
                   "que hay una sola implementación. El cargador no toca las bibliotecas: ya "
                   "vienen pegadas al binario."))
    story.append(P("**Euclides en esta fase.** La imagen queda así:"))
    filas = [
        ["Zona", "Rango en Euclides", "Contenido"],
        ["Vectores y mini-SO", "`0x0000-0x0FFF`", "Teclado, impresión, FPU si se enlaza."],
        ["Código y datos", "`0x1000-0x1F15`", "3.862 bytes: inicio, `euclides_mcd`, `main`, rutinas y datos."],
        ["Datos del programa", "`0x1D86-0x1F15`", "`dx_FP`, `dx_SPS`, `dx_HEAP`, `dx_RV`, buffers y cadenas."],
        ["Fin de imagen", "`0x1F16`", "`dx_fin_programa`: valor inicial de `dx_SPS`."],
        ["Pila", "`0xF000-0xFFFF`", "Crece hacia abajo; `SP` inicial en `0xFFFF`."],
    ]
    story.append(make_table(filas, [3.6 * cm, 3.6 * cm, FRAME_W - 7.2 * cm]))
    story.append(caption_line("Tabla 22. Mapa de la imagen de Euclides. `dx_HEAP = 61440 = 0xF000`; el montículo del compilador crece hacia abajo."))
    story.append(P("Al cargar, `PC = 0x1000` apunta a `PUSH dx_fin_programa` (`0x1F16`), que inicializa "
                   "la pila de marcos antes de llamar a `main`."))

    # ---------------------------------------------------------------- fase 8
    story += subsection("Fase 8. CPU y FPU: ejecución del programa")
    story.append(P("**Teoría.** El ciclo de instrucción es fetch-decode-execute: se lee el opcode "
                   "en `PC`, se decodifica el formato, se ejecutan los operandos y se actualiza el "
                   "estado. DUOS es una máquina de pila: `TOS` y `NOS` forman una pila de dos "
                   "registros y las operaciones dejan el resultado en `TOS`. Las banderas `Z`, "
                   "`N`, `C` y `V` permiten los saltos condicionales. Las interrupciones y los dos "
                   "núcleos completan el modelo."))
    story.append(P("**Nuestra implementación.** `src/lp02_duox/emuladorDuos.py` y "
                   "`instrucciones.py` implementan las 48 instrucciones, los dos núcleos, los "
                   "puertos de E/S, el NIC loopback y las interrupciones. El FPU IEEE 754 se "
                   "invoca por los vectores 16-29 de `fpu.lib`; `mate.lib` usa los vectores 2-7 "
                   "para raíz, exponencial, logaritmo, seno, coseno y MCM. `visor.py` muestra "
                   "registros, PSW, pila, variables y la próxima instrucción."))
    story.append(P("**Euclides en esta fase.** La traza de alto nivel del ciclo es:"))
    filas = [
        ["Iteración", "`a`", "`b`", "`b != 0`", "`a % b`", "Nuevo `(a, b)`"],
        ["0", "252", "105", "verdadero", "42", "(105, 42)"],
        ["1", "105", "42", "verdadero", "21", "(42, 21)"],
        ["2", "42", "21", "verdadero", "0", "(21, 0)"],
        ["3", "21", "0", "falso", "-", "retorna 21"],
    ]
    story.append(make_table(filas, [2.2 * cm, 1.7 * cm, 1.7 * cm, 3.3 * cm, 2.2 * cm, FRAME_W - 11.1 * cm], align_center=[0, 1, 2, 3, 4]))
    story.append(caption_line("Tabla 23. Iteraciones reales leídas del marco de `euclides_mcd` durante la ejecución."))
    story.append(P("En el primer ciclo, `LOAD b` deja 105 en `TOS`; `PUSH 0` corre 105 a `NOS` y "
                   "deja 0 en `TOS`; `SUB` calcula 105 y deja `Z = 0`, así que `JZ` no salta. "
                   "Luego se cargan `b` y `a`, `dx_rt_mods` calcula 42 y el bloque actualiza "
                   "`a = 105`, `b = 42`. El proceso se repite hasta que `b = 0`. La ejecución "
                   "completa tarda 1.541 instrucciones y produce:"))
    story.append(code("MCD de 252 y 105:\n21", 7.4))
    story.append(P("Euclides no usa `float`: por eso el binario generado no enlaza `fpu.lib`. El "
                   "FPU se describe en la tabla 15 y en `docs/ISA_CPU.md`; los programas con "
                   "`float` lo usan a través de `INT` y de las rutinas de `fpu.lib` y `mate.lib`."))

    # ---------------------------------------------------------------- fase 9
    story += subsection("Fase 9. Verificación: cómo saber que la cadena funciona")
    story.append(P("**Teoría.** Cada fase se prueba con entradas que cubren lo válido y lo "
                   "inválido: tokens, programas aceptados y rechazados, tipos, instrucciones, "
                   "bibliotecas y comparación contra una referencia. La trazabilidad importa: un "
                   "resultado debe poder reproducirse con un comando."))
    story.append(P("**Nuestra implementación.** `probar_todo.py` ejecuta gramática, analizador "
                   "léxico, preprocesador, ISA, bibliotecas, FPU y Tarea 29. `--largo` agrega "
                   "Herón y Brun contra Python. El compilador tiene 23 casos; la gramática "
                   "comprueba 13/13 programas; `mate` alcanza 40/40 operaciones; la ISA prueba "
                   "las 48 instrucciones."))
    filas = [
        ["Comando", "Qué verifica", "Resultado de referencia"],
        ["`python3 probar_todo.py`", "Todas las fases y bibliotecas.", "Todo OK."],
        ["`python3 probar_todo.py --largo`", "Además Herón y Brun contra Python.", "Dentro de tolerancia."],
        ["`python3 docs/pruebas_gramatica/validar_gramatica.py`", "Completitud, aceptación y rechazo de la gramática.", "13/13 programas."],
        ["`cd AnalizadorLexico && make test`", "Tokens y tabla de símbolos de `test_programa.dx`.", "760 tokens, 80 símbolos, 0 errores."],
        ["`cd AnalizadorLexico && make gramatica`", "Tokens contra terminales de la E-BNF.", "13/13 programas."],
        ["`cd compilador && python3 pruebas/ejecutar_pruebas.py`", "Compilador PLY: válidos y errores.", "23 casos."],
        ["`cd compilador YACC && make test`", "Los 5 programas de prueba del frente C.", "5 `.asm` generados."],
        ["`python3 src/lp02_duox/pruebas/prueba_isa.py`", "Las 48 instrucciones nativas.", "48/48."],
        ["`python3 src/lp02_duox/ejecutar.py asm/prueba_mate.asm`", "Las 40 operaciones de `mate`.", "40/40."],
        ["`python3 tarea29/correr.py tarea29/pruebas/mezclas.asm`", "Listas, matrices y límites.", "Coincide con `resultados/`."],
    ]
    story.append(make_table(filas, [7.4 * cm, 6.0 * cm, FRAME_W - 13.4 * cm], align_center=[]))
    story.append(caption_line("Tabla 24. Pruebas principales. Euclides es el caso corto que se usa en el visor y en esta guía."))
    story.append(P("Con Euclides, la verificación mínima es: compilar, ensamblar, ejecutar y comprobar "
                   "que la salida sea `MCD de 252 y 105:` y `21`. Si el resultado cambia, el "
                   "problema está en la fase que produjo el artefacto anterior, no en la CPU."))
    return story


def apendices():
    story = []
    story += section("Apéndice A. Comandos de referencia")
    filas = [
        ["Objetivo", "Comando"],
        ["Ver tokens de Euclides", "`python3 compilador/duoxc.py 'compilador YACC/pruebas/prueba1_euclides.dx' --tokens`"],
        ["Ver AST decorado", "`python3 compilador/duoxc.py 'compilador YACC/pruebas/prueba1_euclides.dx' --ast`"],
        ["Ver tabla de símbolos", "`python3 compilador/duoxc.py 'compilador YACC/pruebas/prueba1_euclides.dx' --tabla`"],
        ["Compilar con YACC", "`cd 'compilador YACC' && ./duoxc_compiler pruebas/prueba1_euclides.dx pruebas/salida_euclides.asm`"],
        ["Ensamblar y ejecutar", "`python3 src/lp02_duox/ejecutar.py pruebas/salida_euclides.asm --consola`"],
        ["Ver en el visor", "`python3 src/lp02_duox/ejecutar.py asm/clasicos/euclides.asm --visor`"],
        ["Preprocesar", "`./preprocesador/pp -I directorio archivo.asm`"],
        ["Recompilar bibliotecas", "`python3 src/lp02_duox/ensamblador.py --bibliotecas`"],
        ["Probar todo", "`python3 probar_todo.py`"],
        ["Regenerar esta guía", "`python3 docs/guia/generar_guia.py`"],
    ]
    story.append(make_table(filas, [5.0 * cm, FRAME_W - 5.0 * cm], header_row=True))
    story.append(caption_line("Tabla 25. Comandos útiles. En Windows se usa `py` en lugar de `python3`."))

    story += subsection("Apéndice B. Glosario mínimo")
    filas = [
        ["Término", "Significado"],
        ["Token", "Unidad léxica: tipo + lexema + línea."],
        ["Lexema", "Texto exacto que produjo el token."],
        ["AST", "Árbol de sintaxis abstracta; nodos con atributos semánticos."],
        ["LALR(1)", "Familia de parsers ascendentes que usan un token de anticipación."],
        ["E-BNF", "Notación extendida de Backus-Naur usada para la gramática."],
        ["Marco", "Celdas de una rutina: parámetros, locales y temporales."],
        ["Reubicación", "Ajuste de una dirección propia al mover una biblioteca."],
        ["`EXTREF`", "Referencia a un símbolo de otra biblioteca."],
        ["`TOS` / `NOS`", "Registros que forman la pila de trabajo de DUOS."],
        ["binary64", "Formato IEEE 754 de doble precisión usado por `float`."],
    ]
    story.append(make_table(filas, [3.4 * cm, FRAME_W - 3.4 * cm]))
    story.append(caption_line("Tabla 26. Vocabulario mínimo para leer el resto de la documentación."))
    story.append(Spacer(1, 0.4 * cm))
    story.append(P(
        "Documento generado con `docs/guia/generar_guia.py`. Las tablas y los artefactos de "
        "Euclides se obtuvieron de los archivos del repositorio y de la ejecución real del "
        "compilador y del emulador.", caption))
    return story


def build():
    generar_imagenes_ast()
    story = []
    story += portada()
    story += contenido()
    story += seccion_tablas()
    story += seccion_fases()
    story += apendices()
    doc = GuiaDocTemplate(
        SALIDA,
        pagesize=letter,
        leftMargin=MARGEN,
        rightMargin=MARGEN,
        topMargin=MARGEN,
        bottomMargin=MARGEN,
        title="Guía integral del SPL DUOX/DUOS",
        author="Grupo F - LP02-DUOX",
        subject="Tablas esenciales y recorrido fase por fase con el algoritmo de Euclides",
    )
    doc.multiBuild(story)
    print(f"PDF generado: {SALIDA}")
    print(f"Páginas: {doc.page}")


if __name__ == "__main__":
    build()
