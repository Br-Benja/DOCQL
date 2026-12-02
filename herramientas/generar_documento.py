"""Genera la MEMORIA DEL PROYECTO DOCQL en Word usando el formato de práctica del TecNM.

    py herramientas/generar_documento.py

Toma como plantilla "TNM_CELAYA_FORMATO_PRACTICA_ISC-RGG (3).docx" (encabezados,
logotipos, marca de agua y bloque de datos) y escribe todo el contenido. Las
tablas de tokens, cuádruplos, tabla de símbolos, errores y resultados se obtienen
ejecutando el propio compilador DOCQL, de modo que el documento muestra salidas
reales del programa.
"""

import copy
import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from docql import automata as afd  # noqa: E402
from docql import compilar  # noqa: E402
from docql.errores import CATALOGO  # noqa: E402
from docql.motor import MotorMemoria  # noqa: E402
from docql.tokens import FUNCION_PALABRA, PALABRAS_RESERVADAS  # noqa: E402

import argparse  # noqa: E402

sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
from plan import BITACORA, ACTIVIDADES, ETAPAS, INCIDENCIAS, SESIONES  # noqa: E402

_ap = argparse.ArgumentParser(description="Genera la memoria del proyecto DOCQL")
_ap.add_argument("--etapa", type=int, default=6, choices=sorted(ETAPAS),
                 help="1 = Avance 1 (17-nov), 2 = Avance 2 (19-nov), 3, 4, 5 = documento final")
_ap.add_argument("--plantilla", default=os.path.join(os.path.dirname(RAIZ), "TNM_CELAYA_FORMATO_PRACTICA_ISC-RGG (3).docx"))
_ap.add_argument("--salida", default=None)
ARGS = _ap.parse_args()
E = ARGS.etapa
NOMBRE_ETAPA, CORTE, VERSION = ETAPAS[E]
FINAL = E == 6
CARPETA_AVANCE = {2: "Avance1_12-19nov", 3: "Avance2_12-24nov", 4: "Avance3_12-26nov",
                  5: "Avance4_12nov-01dic"}.get(E, "")
PLANTILLA = ARGS.plantilla
SALIDA = ARGS.salida or (os.path.join(RAIZ, "Memoria_Proyecto_DOCQL.docx") if FINAL else
                         os.path.join(RAIZ, "Avances", CARPETA_AVANCE, f"{NOMBRE_ETAPA.replace(' ', '')}_Memoria_DOCQL.docx"))
os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
MESES = {11: "noviembre", 12: "diciembre"}


def fecha_larga(d):
    return f"{d.day} de {MESES[d.month]} de {d.year}"


def fecha_corta(d):
    return f"{d.day:02d}-{'dic' if d.month == 12 else 'nov'}-{d.year}"


DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
DIAG = os.path.join(RAIZ, "docs", "diagramas")
CAPT = os.path.join(RAIZ, "docs", "capturas")

FUENTE = "Candara"
MONO = "Consolas"
AZUL = "1F3864"
AZUL2 = "2F5597"
ANCHO = 6.45  # pulgadas útiles


def leer(*partes):
    with open(os.path.join(RAIZ, *partes), encoding="utf-8") as f:
        return f.read()


# ============================================================================ documento
doc = Document(PLANTILLA)
body = doc.element.body
tablas = doc.tables
t_datos = tablas[1]
PROTOTIPO = copy.deepcopy(tablas[2]._tbl)

# sectPr de la primera sección (encabezado con logotipos del TecNM e ITC)
primer_sect = None
for p in body.iter(qn("w:sectPr")):
    primer_sect = copy.deepcopy(p)
    break
for t in primer_sect.findall(qn("w:type")):
    primer_sect.remove(t)

# eliminar todo lo que sigue al bloque de datos
hijos = list(body)
corte = hijos.index(t_datos._tbl)
for el in hijos[corte + 1:]:
    body.remove(el)
body.append(primer_sect)


def _texto_celda(celda, texto):
    p = celda.paragraphs[0]
    if p.runs:
        p.runs[0].text = texto
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
    else:
        p.add_run(texto)
    for extra in celda.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)


fila = t_datos.rows[3].cells
_texto_celda(fila[0], "PROYECTO FINAL" if FINAL else f"PROYECTO FINAL\n{NOMBRE_ETAPA.upper()}")
_texto_celda(fila[1], "DOCQL: MEMORIA DEL PROYECTO" + ("" if FINAL else f" ({NOMBRE_ETAPA.upper()})"))
_texto_celda(fila[2], f"12 de noviembre al {fecha_larga(CORTE)}" if CORTE.month == 12 else
             f"12 al {CORTE.day} de noviembre de 2026")
for c in (fila[0], fila[2]):
    c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

# ============================================================================ utilidades
contadores = {"fig": 0, "tab": 0}


def _runs(p, texto, tam=11, color=None, negrita=False, cursiva=False, fuente=FUENTE):
    """Agrega texto con marcas simples: **negrita** y `código`."""
    for parte in re.split(r"(\*\*.+?\*\*|`.+?`)", texto):
        if not parte:
            continue
        if parte.startswith("**"):
            r = p.add_run(parte[2:-2])
            r.bold = True
            r.font.name = fuente
        elif parte.startswith("`"):
            r = p.add_run(parte[1:-1])
            r.font.name = MONO
            r.font.size = Pt(tam - 1.5)
            r.font.color.rgb = RGBColor(0x8B, 0x1A, 0x1A)
            continue
        else:
            r = p.add_run(parte)
            r.font.name = fuente
            r.bold = negrita or None
        r.italic = cursiva or None
        r.font.size = Pt(tam)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
    return p


def _espaciado(p, antes=0, despues=6, interlineado=1.1):
    pf = p.paragraph_format
    pf.space_before = Pt(antes)
    pf.space_after = Pt(despues)
    pf.line_spacing = interlineado


def parrafo(texto, alinear="justificar", tam=11, despues=6, cursiva=False, color=None):
    p = doc.add_paragraph()
    _runs(p, texto, tam=tam, cursiva=cursiva, color=color)
    p.alignment = {"justificar": WD_ALIGN_PARAGRAPH.JUSTIFY, "centro": WD_ALIGN_PARAGRAPH.CENTER,
                   "izq": WD_ALIGN_PARAGRAPH.LEFT}[alinear]
    _espaciado(p, despues=despues)
    return p


def vinetas(items, simbolo="▪", tam=11):
    for it in items:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Inches(0.35)
        pf.first_line_indent = Inches(-0.2)
        r = p.add_run(simbolo + "  ")
        r.font.color.rgb = RGBColor.from_string(AZUL2)
        r.font.size = Pt(tam)
        _runs(p, it, tam=tam)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        _espaciado(p, despues=3)


def _nivel_esquema(p, nivel):
    pPr = p._p.get_or_add_pPr()
    o = OxmlElement("w:outlineLvl")
    o.set(qn("w:val"), str(nivel))
    pPr.append(o)


def titulo2(texto):
    if re.match(r"^5\.\d+ ", texto):
        NUM2[0] += 1
        texto = re.sub(r"^5\.\d+ ", f"5.{NUM2[0]} ", texto)
    p = doc.add_paragraph()
    _runs(p, texto, tam=13.5, color=AZUL, negrita=True)
    _espaciado(p, antes=12, despues=5)
    p.paragraph_format.keep_with_next = True
    _nivel_esquema(p, 1)
    # línea inferior
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "6"), ("space", "1"), ("color", "8EAADB")):
        b.set(qn(f"w:{k}"), v)
    bdr.append(b)
    pPr.append(bdr)
    return p


def titulo3(texto):
    p = doc.add_paragraph()
    _runs(p, texto, tam=12, color=AZUL2, negrita=True)
    _espaciado(p, antes=8, despues=4)
    p.paragraph_format.keep_with_next = True
    _nivel_esquema(p, 2)
    return p


def titulo4(texto):
    p = doc.add_paragraph()
    _runs(p, texto, tam=11, color="404040", negrita=True)
    _espaciado(p, antes=6, despues=3)
    p.paragraph_format.keep_with_next = True
    return p


def seccion(numero, titulo, salto=True):
    """Encabezado de sección con el estilo de la plantilla (barra azul con número)."""
    if salto:
        salto_pagina()
    tbl = copy.deepcopy(PROTOTIPO)
    filas = tbl.findall(qn("w:tr"))
    for f in filas[1:]:
        tbl.remove(f)
    celdas = filas[0].findall(qn("w:tc"))
    for i, (tc, texto) in enumerate(zip(celdas, (str(numero), titulo))):
        ts = list(tc.iter(qn("w:t")))
        if ts:
            ts[0].text = texto
            for t in ts[1:]:
                t.text = ""
        if i == 1:
            p = tc.find(qn("w:p"))
            pPr = p.find(qn("w:pPr"))
            o = OxmlElement("w:outlineLvl")
            o.set(qn("w:val"), "0")
            pPr.append(o)
    body.find(qn("w:sectPr")).addprevious(tbl)
    p = doc.add_paragraph()
    _espaciado(p, despues=2)


def salto_pagina():
    """Agrega el salto de página al último párrafo (evita páginas en blanco)."""
    ultimo = body.find(qn("w:sectPr")).getprevious()
    if ultimo is not None and ultimo.tag == qn("w:p"):
        from docx.text.paragraph import Paragraph
        Paragraph(ultimo, doc._body).add_run().add_break(WD_BREAK.PAGE)
        return
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)
    _espaciado(p, despues=0)


def _sombrear(celda, color):
    tcPr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def _bordes(tabla, color="8EAADB", tam="4"):
    tblPr = tabla._tbl.tblPr
    bordes = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{lado}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), tam)
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), color)
        bordes.append(b)
    tblPr.append(bordes)
    mar = OxmlElement("w:tblCellMar")
    for lado, v in (("left", "70"), ("right", "70"), ("top", "15"), ("bottom", "15")):
        m = OxmlElement(f"w:{lado}")
        m.set(qn("w:w"), v)
        m.set(qn("w:type"), "dxa")
        mar.append(m)
    tblPr.append(mar)


def _ancho_celda(celda, pulgadas):
    tcPr = celda._tc.get_or_add_tcPr()
    w = OxmlElement("w:tcW")
    w.set(qn("w:w"), str(int(pulgadas * 1440)))
    w.set(qn("w:type"), "dxa")
    tcPr.append(w)


def pie_tabla(texto):
    contadores["tab"] += 1
    p = doc.add_paragraph()
    _runs(p, f"**Tabla {contadores['tab']}.** {texto}", tam=9.5, color="404040")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _espaciado(p, antes=4, despues=3)
    p.paragraph_format.keep_with_next = True


def tabla(encabezados, filas, anchos=None, tam=9, mono=(), titulo=None, centrar=(), resaltar=None):
    if titulo:
        pie_tabla(titulo)
    n = len(encabezados)
    anchos = anchos or [ANCHO / n] * n
    escala = min(1.0, ANCHO / sum(anchos))
    anchos = [a * escala for a in anchos]
    t = doc.add_table(rows=1, cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    _bordes(t)
    for i, h in enumerate(encabezados):
        c = t.rows[0].cells[i]
        _sombrear(c, AZUL)
        c.paragraphs[0].text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(tam)
        r.font.name = FUENTE
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        _espaciado(c.paragraphs[0], despues=0, interlineado=1.0)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    trPr.append(th)
    for k, f in enumerate(filas):
        celdas = t.add_row().cells
        for i, v in enumerate(f):
            c = celdas[i]
            p = c.paragraphs[0]
            lineas = str(v).split("\n")
            for j, linea in enumerate(lineas):
                if j:
                    p = c.add_paragraph()
                if i in mono:
                    r = p.add_run(linea)
                    r.font.name = MONO
                    r.font.size = Pt(tam - 0.5)
                else:
                    _runs(p, linea, tam=tam)
                _espaciado(p, despues=0, interlineado=1.0)
                if i in centrar:
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if resaltar and resaltar(k, f):
                _sombrear(c, resaltar(k, f))
            elif k % 2 == 1:
                _sombrear(c, "EEF3FA")
    for fila_t in t.rows:
        for i, c in enumerate(fila_t.cells):
            _ancho_celda(c, anchos[i])
    p = doc.add_paragraph()
    _espaciado(p, despues=4)
    return t


def codigo(texto, tam=8.5, titulo=None):
    if titulo:
        pie_tabla(titulo) if False else None
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _bordes(t, color="BFBFBF")
    c = t.rows[0].cells[0]
    _sombrear(c, "F4F6F9")
    _ancho_celda(c, ANCHO)
    lineas = texto.rstrip("\n").split("\n")
    p = c.paragraphs[0]
    for j, linea in enumerate(lineas):
        if j:
            p = c.add_paragraph()
        r = p.add_run(linea if linea else " ")
        r.font.name = MONO
        r.font.size = Pt(tam)
        r._r.get_or_add_rPr()
        rf = r._r.rPr.find(qn("w:rFonts"))
        if rf is not None:
            rf.set(qn("w:hAnsi"), MONO)
            rf.set(qn("w:cs"), MONO)
        _espaciado(p, despues=0, interlineado=1.0)
    p = doc.add_paragraph()
    _espaciado(p, despues=4)


def figura_ide(ruta, pie, **kw):
    """Capturas del IDE: solo en el documento final (el IDE se termina en la última etapa)."""
    if FINAL:
        return figura(ruta, pie, **kw)


NUM2 = [0]


def tabla_pila(estado, titulo):
    filas = []
    n = len(estado)
    for i, e in enumerate(estado):
        filas.append(["CIMA →" if i == 0 else ("BASE →" if i == n - 1 else ""), e.codigo, e.fase,
                      f"{e.linea}:{e.columna}", e.mensaje])
    tabla(["Posición", "Código", "Fase", "Línea:Col", "Mensaje"], filas, anchos=[0.75, 0.6, 0.9, 0.75, 3.45],
          tam=8.3, resaltar=lambda k, f: "FBE4D5" if k == 0 else None, titulo=titulo)


def figura(ruta, pie, ancho=None, alto_max=8.3):
    from PIL import Image
    with Image.open(ruta) as im:
        w, h = im.size
    if ancho is None:
        if "sintaxis" in ruta:
            ancho = min(ANCHO, w / 2.5 / 96 * 0.85)
        elif "capturas" in ruta:
            ancho = ANCHO
        else:
            ancho = min(ANCHO, w / 216 * 0.9)
    if ancho * h / w > alto_max:
        ancho = alto_max * w / h
    doc.add_picture(ruta, width=Inches(ancho))
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    _espaciado(p, antes=4, despues=2)
    contadores["fig"] += 1
    q = doc.add_paragraph()
    _runs(q, f"**Figura {contadores['fig']}.** {pie}", tam=9.5, color="404040")
    q.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _espaciado(q, despues=8)
    return contadores["fig"]


def indice():
    p = doc.add_paragraph()
    _runs(p, "ÍNDICE", tam=13, color=AZUL, negrita=True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _espaciado(p, antes=6, despues=6)
    p = doc.add_paragraph()
    for tipo, texto in (("begin", None), ("instr", 'TOC \\o "1-2" \\h \\z \\u'), ("separate", None),
                        ("texto", "Haga clic derecho y elija «Actualizar campo» para generar el índice."),
                        ("end", None)):
        r = p.add_run()
        if tipo == "instr":
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = texto
            r._r.append(it)
        elif tipo == "texto":
            r.text = texto
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), tipo)
            r._r.append(fc)


REPO_GIT = "https://github.com/Br-Benja/DOCQL"
VIDEO = "https://youtu.be/1RIZqfzkruw"


def enlace(p, texto, url, tam=10):
    """Agrega a un párrafo un hipervínculo que se puede abrir con clic (Word y PDF)."""
    rid = p.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                           is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rid)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    for etiqueta, attr, valor in (("w:rFonts", "w:ascii", FUENTE), ("w:color", "w:val", "0563C1"),
                                  ("w:u", "w:val", "single"), ("w:sz", "w:val", str(int(tam * 2)))):
        e = OxmlElement(etiqueta)
        e.set(qn(attr), valor)
        if etiqueta == "w:rFonts":
            e.set(qn("w:hAnsi"), valor)
        rpr.append(e)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = texto
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    h.append(r)
    p._p.append(h)


def nota_enlaces(color="E2EFDA", borde="548235"):
    """Recuadro con el repositorio de GitHub y el video demostrativo."""
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _bordes(t, color=borde, tam="6")
    c = t.rows[0].cells[0]
    _sombrear(c, color)
    _ancho_celda(c, ANCHO)
    p = c.paragraphs[0]
    _runs(p, "**Enlaces del proyecto**", tam=10)
    _espaciado(p, antes=2, despues=2)
    for etiqueta, url in (("Repositorio en GitHub (código, ejemplos, pruebas y avances): ", REPO_GIT),
                          ("Video demostrativo (YouTube): ", VIDEO)):
        p = c.add_paragraph()
        _runs(p, "▪ " + etiqueta, tam=10)
        enlace(p, url, url)
        _espaciado(p, despues=2)
    p = doc.add_paragraph()
    _espaciado(p, despues=4)


def nota(texto, color="FFF2CC", borde="BF9000"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    _bordes(t, color=borde, tam="6")
    c = t.rows[0].cells[0]
    _sombrear(c, color)
    _ancho_celda(c, ANCHO)
    _runs(c.paragraphs[0], texto, tam=10)
    c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _espaciado(c.paragraphs[0], antes=2, despues=2)
    p = doc.add_paragraph()
    _espaciado(p, despues=4)


# ============================================================================ datos reales
EJ_TIENDA = leer("ejemplos", "01_tienda.docql")
R_TIENDA = compilar(EJ_TIENDA)
EJ_AGR = leer("ejemplos", "02_agrupacion.docql")
R_AGR = compilar(EJ_AGR)
EJ_ACT = leer("ejemplos", "03_actualizar_eliminar.docql")
R_ACT = compilar(EJ_ACT)
EJ_CLI = leer("ejemplos", "04_clientes.docql")
R_CLI = compilar(EJ_CLI)
ERR_VARIOS = leer("ejemplos", "errores", "01_varios_errores.docql")
R_VARIOS = compilar(ERR_VARIOS)
ERR_LEX = leer("ejemplos", "errores", "02_lexicos.docql")
ERR_SIN = leer("ejemplos", "errores", "03_sintacticos.docql")
ERR_SEM = leer("ejemplos", "errores", "04_semanticos.docql")
ERR_TRA = leer("ejemplos", "errores", "05_traduccion.docql")


PRUEBAS = [
    ("TestAutomata", 1, 5, "Palabras reservadas reconocidas por estados, prefijos como identificadores, mayúsculas y acentos, números."),
    ("TestLexico", 1, 7, "Tokens, operadores, delimitadores, comentarios, valores, posiciones, E101–E105 y recuperación."),
    ("TestPila", 1, 2, "Operaciones de la pila (apilar, cima, desapilar, vacía, tamaño)" ),
    ("TestSintactico", 2, 10, "Programa válido, E201–E204, modo pánico, ENTRE con su Y, precedencia NO > Y > O, árbol de derivación."),
    ("TestSemantico", 3, 11, "E301–E310, W301 y W303, contenido de la tabla de símbolos."),
    ("TestTablaSimbolos", 4, 5, "IDs de las palabras reservadas, IDs que asigna el léxico, roles que registra el "
                                "sintáctico y declaraciones con el mismo ID."),
    ("TestTraduccion", 5, 6, "Cuádruplos de la consulta, find, aggregate, operadores, E401 y script mongosh."),
    ("TestMotor", 5, 2, "Resultados de consultas, agregaciones, actualizaciones y borrados en memoria."),
    ("TestEjemplos", 5, 2, "Todos los ejemplos correctos traducen sin errores y los de errores los reportan."),
]
if E < 3:   # en los primeros avances solo existe la prueba de operaciones de la pila
    PRUEBAS[2] = ("TestPila", 1, 1, "Operaciones de la pila (apilar, cima, desapilar, vacía, tamaño).")
else:
    PRUEBAS[2] = ("TestPila", 1, 2, "Operaciones de la pila y reproducción exacta del ejemplo de la propuesta.")
N_PRUEBAS = sum(n for _, et, n, _ in PRUEBAS if et <= E)


ESQ_CU = "USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO, activo BOOLEANO);\n"

CASOS_ANALIZADOR = {
    "lexico": ("léxico", "cu_lexico.png", [
        ("L3", "E101", "SELECCIONAR # DE productos;"),
        ("L4", "E102", 'INSERTAR EN productos VALORES { nombre: "abc };'),
        ("L5", "E103", "SELECCIONAR * DE productos LIMITE 12.3.4;"),
        ("L6", "E104", "SELECCIONAR * DE productos DONDE precio ! 5;"),
        ("L7", "E105", "SELECCIONAR * DE productos DONDE 2precio > 5;"),
    ]),
    "sintactico": ("sintáctico", "cu_sintactico.png", [
        ("S4", "E201", "SELECCIONAR * productos DE DONDE precio > 100;"),
        ("S5", "E202", "ELIMINAR DE productos DONDE precio < 5\nSELECCIONAR * DE productos;"),
        ("S6", "E203", "MOSTRAR productos;"),
        ("S7", "E204", "SELECCIONAR * DE productos DONDE precio >;"),
        ("S8", "E201", "SELECCIONAR * productos;\nSELECCIONAR nombre DE;\nSELECCIONAR * DE productos;"),
    ]),
    "semantico": ("semántico", "cu_semantico.png", [
        ("M3", "E301", "SELECCIONAR * DE productos;"),
        ("M3", "E302", ESQ_CU + "SELECCIONAR * DE clientes;"),
        ("M3", "E303", ESQ_CU + "SELECCIONAR stock DE productos;"),
        ("M4", "E304", ESQ_CU + 'SELECCIONAR * DE productos DONDE precio = "barato";'),
        ("M5", "E305", ESQ_CU + "ELIMINAR DE productos;"),
        ("M6", "E306", ESQ_CU + "SELECCIONAR SUMA(nombre) ALIAS t DE productos;"),
        ("M6", "E307", ESQ_CU + "SELECCIONAR categoria, SUMA(precio) ALIAS t DE productos;"),
        ("M7", "E308", ESQ_CU + "SELECCIONAR * DE productos LIMITE 0;"),
        ("M7", "E309", ESQ_CU + "CREAR COLECCION productos;"),
        ("M7", "E310", ESQ_CU + "SELECCIONAR * DE productos DONDE precio ENTRE 50 Y 10;"),
        ("M8", "W301", "USAR m; CREAR COLECCION logs; SELECCIONAR nivel DE logs;"),
        ("M8", "W303", ESQ_CU + "ELIMINAR DE productos TODO;"),
    ]),
}


def casos_analizador(clave):
    """Diagrama de casos de uso del analizador y evidencia real de cada error que captura."""
    from docql.errores import PilaErrores
    from docql.lexico import tokenizar
    nombre, imagen, casos = CASOS_ANALIZADOR[clave]
    titulo3(f"Diagrama de casos de uso del analizador {nombre}")
    parrafo(f"El actor (programador) solicita el análisis {nombre}; cada caso «Capturar …» extiende al caso base y "
            "termina apilando el error en la pila de errores. La tabla siguiente es la **evidencia**: para cada caso "
            "se ejecutó el procesador con una entrada mínima y se copió el mensaje que capturó.", tam=10.5)
    figura(os.path.join(DIAG, imagen), f"Diagrama de casos de uso del analizador {nombre}.", ancho=5.6)
    filas = []
    for cu, codigo, entrada in casos:
        if clave == "lexico":
            pila = PilaErrores()
            tokenizar(entrada, pila)
            capturados = pila.ordenados()
        else:
            capturados = compilar(entrada).errores
        mensajes = [str(e) for e in capturados if e.codigo == codigo]
        if clave == "sintactico" and cu == "S8":
            mensajes = [str(e) for e in capturados] + ["(la 3.ª sentencia se analizó sin error: modo pánico)"]
        assert mensajes, (codigo, entrada)
        entrada_vista = entrada.replace(ESQ_CU, "-- (esquema de productos)\n")
        filas.append([cu, codigo, entrada_vista, "\n".join(mensajes)])
    tabla(["CU", "Código", "Entrada de prueba", "Error capturado (salida real del programa)"], filas,
          anchos=[0.4, 0.55, 2.3, 3.2], mono=(2, 3), centrar=(0, 1), tam=7.6,
          titulo=f"Evidencia de captura de errores del analizador {nombre}.")


def numerar(fuente):
    return "\n".join(f"{i:>2}  {l}" for i, l in enumerate(fuente.rstrip("\n").split("\n"), 1))


def sin_comentarios_iniciales(fuente):
    return fuente


# ============================================================================ ÍNDICE
p = doc.add_paragraph()
_espaciado(p, despues=4)
nota("**Memoria del proyecto.** Este documento es el registro paralelo al desarrollo del proyecto final "
     "solicitado por el docente: describe el lenguaje DOCQL, la gramática de la que emana, su alfabeto, sus "
     "reglas de producción y símbolos, el subconjunto implementado, los diagramas sintácticos, los autómatas, "
     "las estructuras base (tabla de símbolos y pila de errores), los casos de uso de cada análisis, el "
     "cronograma y la bitácora de avances, cambios e incidencias. Se actualiza conforme avanza el proyecto.",
     color="DEEAF6", borde="2F5597")
if FINAL:
    nota_enlaces()
if not FINAL:
    pendiente = {2: "el análisis semántico, el código intermedio, la generación de comandos y el IDE",
                 3: "el código intermedio, la generación de comandos y el IDE",
                 4: "el código intermedio, la generación de comandos y el IDE",
                 5: "el IDE, las pruebas integrales y la entrega"}[E]
    nota(f"**{NOMBRE_ETAPA} — versión {VERSION}.** Comprende el trabajo realizado del jueves 12 de noviembre "
         f"(aceptación de la propuesta) al {DIAS_SEMANA[CORTE.weekday()]} "
         f"{fecha_larga(CORTE)}. Las secciones de {pendiente} se agregarán en los siguientes avances, según el "
         "cronograma.", color="E2EFDA", borde="548235")
salto_pagina()
indice()

# ============================================================================ 1. INTRODUCCIÓN
seccion(1, "INTRODUCCIÓN")
parrafo("La materia de Lenguajes y Autómatas II pide diseñar un **lenguaje propio** y construir el software que "
        "lo procesa. El reto no es solo inventar una sintaxis: hay que demostrar que un programa escrito en ese "
        "lenguaje se puede **reconocer** (análisis léxico), **validar en su estructura** (análisis sintáctico), "
        "**validar en su significado** (análisis semántico), **representar** en un lenguaje intermedio y, "
        "finalmente, **procesar** para producir una salida útil.")
parrafo("El equipo eligió la propuesta **DOCQL** (*Document Query Language*): un lenguaje de consultas con "
        "apariencia de SQL y palabras en español que se **traduce a comandos de MongoDB** (`find`, `aggregate`, "
        "`insertOne`, `updateMany`, `deleteMany`). Su valor está en las validaciones previas que MongoDB no hace "
        "por no obligar a tener esquema: tipos de datos, campos existentes y operaciones seguras (no borrar ni "
        "actualizar una colección completa por accidente).")
parrafo("Siguiendo las indicaciones del docente, este documento funciona como **memoria del proyecto** en el "
        "formato de práctica de la institución. En él se establece de qué gramática emana el lenguaje (según la "
        "jerarquía de Chomsky) y sus características, el alfabeto, las reglas de producción en notación BNF, los "
        "símbolos terminales y no terminales, el subconjunto del lenguaje que se implementa, los diagramas "
        "sintácticos de cada sentencia y, sobre todo, los **autómatas** con los que el analizador léxico "
        "reconoce carácter por carácter las palabras reservadas, los identificadores y los números.")
parrafo("También se definen desde el análisis léxico las **estructuras base** —la tabla de símbolos y la pila de "
        "errores—, se documentan los **casos de uso** de cada análisis (qué errores atrapa el analizador léxico, "
        "el sintáctico y el semántico y cómo responde a ellos), y se incluyen el **cronograma** de avance y la "
        "**bitácora** donde se registran los cambios, las mejoras, las incidencias y las sesiones con el docente.")
parrafo("Todas las tablas de tokens, árboles, cuádruplos, tablas de símbolos, mensajes de error y comandos que "
        "aparecen en este documento fueron generados ejecutando el procesador DOCQL implementado "
        f"(versión {VERSION}), por lo que corresponden exactamente a lo que hace el programa.")

# ============================================================================ 2. OBJETIVOS
seccion(2, "OBJETIVOS (COMPETENCIAS)", salto=False)
titulo3("Objetivo general")
parrafo("Diseñar e implementar DOCQL, un lenguaje de consultas pequeño pero completo, de estilo SQL y en español, "
        "definido por una gramática formal, que se analice en sus fases léxica (mediante autómatas finitos), "
        "sintáctica y semántica, se represente en código intermedio (cuádruplos) y se traduzca a comandos de "
        "MongoDB equivalentes, reportando todos los errores con su línea y columna.")
titulo3("Objetivos específicos")
vinetas([
    "Seleccionar y justificar el tipo de gramática (jerarquía de Chomsky) de la que emana el lenguaje y "
    "definirla formalmente: alfabeto, símbolos terminales y no terminales, símbolo inicial y reglas de producción.",
    "Delimitar el subconjunto del lenguaje que se implementa y describir cada sentencia con su notación BNF y su "
    "diagrama sintáctico.",
    "Diseñar los autómatas finitos deterministas que reconocen, carácter por carácter, las palabras reservadas, "
    "los identificadores, los números, las cadenas, los operadores y los delimitadores.",
    "Construir las estructuras base del compilador: la tabla de símbolos y la pila de errores.",
    "Implementar los analizadores léxico, sintáctico (descendente recursivo LL(1) con recuperación en modo "
    "pánico) y semántico, documentando los casos de uso y los errores que atrapa cada uno.",
    "Generar una representación intermedia en cuádruplos y, a partir de ella, los comandos de MongoDB.",
    "Mantener un cronograma y una bitácora del proyecto con los avances, cambios, mejoras e incidencias.",
])
titulo3("Competencias de la asignatura que se desarrollan")
vinetas([
    "Aplica la teoría de lenguajes formales y autómatas para especificar un lenguaje de programación.",
    "Construye analizadores léxicos, sintácticos y semánticos y los integra en un traductor.",
    "Diseña estructuras de datos de apoyo al compilador (tabla de símbolos, pila de errores).",
    "Genera código intermedio y código objeto (comandos de MongoDB) a partir de un programa fuente.",
    "Trabaja en equipo y documenta el proceso de desarrollo de software.",
])

# ============================================================================ 3. MARCO TEÓRICO
seccion(3, "MARCO TEÓRICO REFERENCIAL")
titulo3("3.1 Lenguajes formales y jerarquía de Chomsky")
parrafo("Un **lenguaje formal** es un conjunto de cadenas formadas con los símbolos de un **alfabeto** Σ. Una "
        "**gramática** G = (N, T, P, S) lo describe mediante un conjunto de no terminales N, un conjunto de "
        "terminales T, un conjunto de reglas de producción P y un símbolo inicial S. Noam Chomsky clasificó las "
        "gramáticas en cuatro tipos según la forma de sus reglas; a cada tipo le corresponde una clase de "
        "autómata capaz de reconocer sus lenguajes (Hopcroft, Motwani y Ullman, 2007).")
tabla(["Tipo", "Gramática", "Forma de las reglas", "Autómata que la reconoce", "Uso en un compilador"], [
    ["0", "Sin restricciones", "α → β (α contiene al menos un no terminal)", "Máquina de Turing", "No se usa"],
    ["1", "Sensible al contexto", "αAβ → αγβ, |γ| ≥ 1", "Autómata linealmente acotado",
     "Restricciones de contexto (se resuelven en el análisis semántico)"],
    ["2", "Libre de contexto", "A → γ", "Autómata de pila (AP)", "Análisis sintáctico"],
    ["3", "Regular", "A → aB  |  A → a", "Autómata finito (AFD/AFN)", "Análisis léxico"],
], anchos=[0.45, 1.25, 1.7, 1.45, 1.6], centrar=(0,), titulo="Jerarquía de Chomsky.")
titulo3("3.2 Autómatas finitos y análisis léxico")
parrafo("Un **autómata finito determinista** (AFD) es una quíntupla M = (Q, Σ, δ, q0, F) donde Q es un conjunto "
        "finito de estados, Σ el alfabeto, δ: Q × Σ → Q la función de transición, q0 el estado inicial y F ⊆ Q "
        "el conjunto de estados de aceptación. El autómata lee la entrada carácter por carácter; si al terminar "
        "está en un estado de F, la cadena pertenece al lenguaje. Los lenguajes regulares son exactamente los "
        "que reconoce un AFD, por eso los **componentes léxicos** (identificadores, números, palabras "
        "reservadas, operadores) se especifican con expresiones regulares y se reconocen con un AFD.")
parrafo("El **analizador léxico** recorre el programa fuente con el AFD aplicando el principio de la **subcadena "
        "más larga**: avanza mientras exista transición y, cuando se bloquea, emite el token del último estado "
        "de aceptación. Las palabras reservadas se reconocen con el mismo autómata: cada palabra es un camino "
        "de estados desde q0 (un árbol de prefijos o *trie*), de modo que el estado final indica si el lexema es "
        "una palabra reservada o un identificador (Aho, Lam, Sethi y Ullman, 2008).")
titulo3("3.3 Gramáticas libres de contexto, BNF y diagramas sintácticos")
parrafo("La estructura de las sentencias (paréntesis anidados, listas, documentos entre llaves) no puede "
        "describirse con una gramática regular: requiere una **gramática libre de contexto** (tipo 2), cuyo "
        "reconocedor es un **autómata de pila**. Estas gramáticas se escriben en notación **BNF** (Backus-Naur "
        "Form), donde los no terminales van entre `< >` y las alternativas se separan con `|`; la forma "
        "extendida (EBNF) usa `[ ]` para lo opcional y `{ }` para la repetición. Un **diagrama sintáctico** "
        "(o diagrama de ferrocarril) representa gráficamente cada regla: los terminales se dibujan en rectángulos "
        "redondeados y los no terminales en rectángulos, y las bifurcaciones indican alternativas, opciones y "
        "repeticiones.")
titulo3("3.4 Análisis sintáctico descendente recursivo LL(1)")
parrafo("Un analizador **descendente recursivo** tiene una función por cada no terminal; cada función consume "
        "los terminales de su regla y llama a las funciones de los no terminales que aparecen en ella. Para que "
        "funcione sin retroceso la gramática debe ser **LL(1)**: sin recursión por la izquierda, factorizada y "
        "tal que un solo token de anticipación determine la producción a usar. El resultado es un **árbol de "
        "derivación** (concreto) o un **árbol sintáctico abstracto** (AST) que conserva solo lo esencial.")
titulo3("3.5 Análisis semántico y tabla de símbolos")
parrafo("Las reglas que dependen del contexto —que una colección exista antes de usarse, que el tipo de un valor "
        "coincida con el del campo— no se expresan en la gramática libre de contexto; se verifican en el "
        "**análisis semántico** consultando la **tabla de símbolos**, una estructura (normalmente tablas hash por "
        "ámbito) que guarda cada identificador declarado con su categoría, tipo, ámbito y línea.")
titulo3("3.6 Manejo de errores")
parrafo("Un compilador no debe detenerse en el primer error. En **modo pánico**, el analizador sintáctico descarta "
        "tokens hasta un **símbolo de sincronización** (en DOCQL, el `;`) y continúa con la siguiente sentencia. "
        "Los errores de todas las fases se acumulan en una **pila de errores** (estructura LIFO) con su código, "
        "fase, línea, columna y mensaje; al final se muestran ordenados por línea.")
titulo3("3.7 Código intermedio")
parrafo("El **código intermedio** es una representación independiente de la máquina destino. Una forma común son "
        "los **cuádruplos** (operador, argumento 1, argumento 2, resultado), donde los resultados parciales se "
        "guardan en temporales. Separar el análisis de la generación permite cambiar el destino (por ejemplo, "
        "generar SQL en lugar de MongoDB) sin modificar los analizadores.")
titulo3("3.8 MongoDB")
parrafo("MongoDB es una base de datos **documental**: guarda **documentos** (pares campo:valor, similares a JSON) "
        "dentro de **colecciones**, sin exigir un esquema fijo. Se consulta con métodos del shell `mongosh` como "
        "`find(filtro, proyección)`, `aggregate([etapas])`, `insertOne`, `updateMany` y `deleteMany`, y con "
        "operadores como `$gt`, `$in`, `$regex`, `$and` o `$group`. Opcionalmente, una colección puede validar "
        "sus documentos con `$jsonSchema` (MongoDB, Inc., s. f.).")

# ============================================================================ 4. MATERIALES
seccion(4, "MATERIALES UTILIZADOS")
tabla(["Recurso", "Descripción"], [
    ["Equipo de cómputo", "Computadora personal con Windows 11 (64 bits)."],
    ["Lenguaje de implementación", "Python 3 (probado en 3.10, 3.11 y 3.14). El procesador DOCQL usa solo la "
                                   "biblioteca estándar: no requiere instalar paquetes."],
    *([["Interfaz gráfica", "tkinter (incluido en Python) para el IDE de DOCQL."]] if FINAL else []),
    ["Pruebas", f"Módulo `unittest` de Python ({N_PRUEBAS} pruebas automáticas)."],
    ["Diagramas", "Graphviz (versión WebAssembly) para autómatas y árboles; railroad-diagrams para los diagramas "
                  "sintácticos; Matplotlib para el cronograma. Los diagramas se generan a partir del propio código."],
    ["Base de datos destino", "MongoDB / mongosh (opcional): el script `.js` generado se ejecuta con "
                              "`mongosh archivo.js`. Sin MongoDB se usa el motor en memoria incluido."
                              if E >= 5 else "MongoDB (destino de la traducción; se integra en la entrega final)."],
    *([["Visor de PDF e imágenes", "PyMuPDF y Pillow (`requirements.txt`): muestran la portada con fotos y logos, "
                                   "el documento técnico y el manual de usuario dentro del programa."],
       ["Ejecutable", "PyInstaller: genera `DOCQL.exe`, que funciona sin instalar Python."],
       ["Servidor de base de datos", "MongoDB Community Server 9.0 y MongoDB Shell (mongosh) 2.14, instalados con "
                                     "`winget install MongoDB.Server` y `winget install MongoDB.Shell`."]] if FINAL else []),
    ["Documentación", "Microsoft Word con el formato de práctica del TecNM (este documento)."],
], anchos=[1.8, 4.65], titulo="Recursos de hardware y software.")
ARCHIVOS = [
    (1, "docql/tokens.py", "Tokens", "Palabras reservadas, delimitadores y la clase Token."),
    (1, "docql/automata.py", "AFD léxico", "Alfabeto, estados, función de transición δ, estados finales y autómata de palabras reservadas."),
    (1, "docql/lexico.py", "Analizador léxico", "Recorre el texto con el AFD y genera la lista de tokens."),
    (1, "docql/errores.py", "Pila de errores", "Registro de error y pila con apilar, cima, desapilar, vacía y tamaño."),
    (2, "docql/sintactico.py", "Analizador sintáctico", "Descendente recursivo LL(1); árbol de derivación y AST; modo pánico."),
    (2, "docql/nodos.py", "Árboles", "Nodos del AST y del árbol de derivación."),
    (1, "docql/tabla_simbolos.py", "Tabla de símbolos", "Tablas hash por ámbito con insertar, buscar, tipo_de y existe."
        + (" Palabras reservadas con ID e identificadores (conectada con el léxico y el sintáctico)." if E >= 4 else "")),
    (3, "docql/semantico.py", "Analizador semántico", "Validaciones E301–E310 y advertencias W301–W303."),
    (5, "docql/intermedio.py", "Código intermedio", "Generación de cuádruplos."),
    (5, "docql/generador.py", "Generador final", "Traduce los cuádruplos a comandos de MongoDB (errores E401–E402)."),
    (5, "docql/motor.py", "Motor en memoria", "Ejecuta los cuádruplos sin MongoDB y muestra los documentos."),
    (2, "docql/compilador.py", "Orquestador", "Une las fases y produce los reportes."),
    (6, "docql.py / docql_ide.py", "Interfaz", "Consola de comandos e IDE gráfico (editor, pestañas y consola)."),
    (5, "docql/mongo.py", "Conector MongoDB", "Lee el catálogo del servidor y ejecuta el programa en MongoDB real mediante mongosh."),
    (6, "docql_info.py", "Menú Información", "Portada, visor del documento técnico (PDF) con descarga y Help."),
    (6, "recursos/", "Recursos", "Logos del TecNM y del ITC y fotos del equipo."),
    (6, "docs/Manual_Usuario_DOCQL.pdf", "Manual de usuario", "Manual de usuario con capturas; lo abre la opción Help."),
    (6, "Ejecutable/DOCQL.exe", "Ejecutable", "Programa listo para usarse sin instalar Python."),
    (6, "iniciar_DOCQL.bat / requirements.txt", "Instalación", "Lanzador con Python y dependencias opcionales."),
    (1, "tests/test_docql.py", "Pruebas", f"{N_PRUEBAS} pruebas automáticas."),
    (1, "ejemplos/*.docql", "Programas", "Programas correctos y programas con errores de cada fase."),
    (6, "herramientas/*", "Documentación", "Generadores de diagramas, cronograma, capturas y de este documento."),
    *([(1, "docql.py", "Consola", "Muestra tokens, trazas del AFD" + (", árboles" if E >= 2 else "") + (", tabla de símbolos" if E >= 3 else "") + " y errores.")] if E < 6 else []),
]
tabla(["Archivo", "Componente", "Responsabilidad"], [list(a[1:]) for a in ARCHIVOS if a[0] <= E],
      anchos=[1.8, 1.45, 3.2], mono=(0,), tam=8.5, titulo="Archivos del proyecto (carpeta PROYECTO FINAL)." if FINAL else f"Archivos del código de esta versión (carpeta Avances/{CARPETA_AVANCE}/codigo).")

# ============================================================================ 5. DESARROLLO
seccion(5, "DESARROLLO")
titulo2("5.1 El lenguaje propuesto: DOCQL")
parrafo("DOCQL es un **sublenguaje de consultas** para bases de datos documentales. Quien programa escribe "
        "sentencias con palabras en español (USAR, CREAR COLECCION, INSERTAR, SELECCIONAR, ACTUALIZAR, ELIMINAR) "
        "terminadas en punto y coma, y el procesador las valida y las convierte en el comando de MongoDB "
        "equivalente. DOCQL **no reemplaza** al shell de MongoDB: aporta una sintaxis declarativa, legible y "
        "familiar para quien conoce SQL, más validaciones previas que MongoDB no hace.")
tabla(["Etapa", "Descripción"], [
    ["Entrada", "Programa DOCQL: una o varias sentencias terminadas en `;` (archivo `.docql`)."],
    ["Procesamiento", "Análisis léxico con AFD → análisis sintáctico LL(1) → análisis semántico con tabla de "
                      "símbolos → cuádruplos → generación de comandos. Los errores se acumulan en la pila."],
    ["Salida", "Comandos MongoDB equivalentes (y, opcionalmente, los documentos resultantes al ejecutarlos), o "
               "el reporte de errores ordenado por línea."],
], anchos=[1.3, 5.15], titulo="Modelo entrada–procesamiento–salida.")
figura(os.path.join(DIAG, "arquitectura.png"), "Arquitectura del procesador DOCQL: fases, estructuras base y salidas.",
       ancho=3.0)
titulo3("Ejemplo de uso")
parrafo("El siguiente programa crea una colección con esquema, inserta un documento y consulta los cinco libros "
        "más caros por encima de 100:")
codigo(numerar(EJ_TIENDA))
if E >= 5:
    parrafo("Salida real del procesador:")
    codigo(R_TIENDA.traduccion(), tam=8)
else:
    parrafo("Tokens que reconoce el analizador léxico en la consulta SELECCIONAR (salida real de esta versión): "
            + " ".join(t.tipo for t in R_TIENDA.tokens if t.linea >= 12 and t.tipo != "FIN") + ".", tam=10)
    parrafo("**Salida esperada al terminar el proyecto** (objetivo de la versión final, según la propuesta):",
            tam=10.5)
    codigo(R_TIENDA.traduccion(), tam=8)

# ---------------------------------------------------------------- 5.2 gramática
titulo2("5.2 Selección de la gramática y sus características")
parrafo("DOCQL **emana de dos gramáticas de la jerarquía de Chomsky**, una por cada nivel del lenguaje:")
tabla(["Nivel", "Tipo de Chomsky", "Justificación", "Reconocedor implementado"], [
    ["Léxico", "Tipo 3 — regular",
     "Cada componente léxico (palabra reservada, identificador, número, cadena, operador, delimitador, "
     "comentario) se describe con una expresión regular; no necesita memoria más allá del estado actual.",
     f"AFD de {afd.total_estados()} estados (sección 5.7)."],
    ["Sintáctico", "Tipo 2 — libre de contexto",
     "Todas las reglas tienen un solo no terminal a la izquierda. Hay estructuras anidadas —paréntesis en las "
     "condiciones, llaves en los documentos, corchetes en las listas— que exigen contar aperturas y cierres, "
     "algo que un autómata finito no puede hacer.",
     "Analizador descendente recursivo LL(1) (equivale a un autómata de pila)."],
    ["Semántico", "Restricciones de contexto (tipo 1)",
     "«La colección debe existir», «el tipo del valor debe coincidir con el del campo» dependen del contexto. "
     "No se escriben en la gramática (sería tipo 1, impráctico): se verifican con la tabla de símbolos.",
     "Analizador semántico + tabla de símbolos."],
], anchos=[0.85, 1.25, 2.85, 1.5], titulo="Tipo de gramática por nivel del lenguaje.")
parrafo("No se eligió una gramática **tipo 0** ni **tipo 1** como base porque su reconocimiento requiere una "
        "máquina de Turing o un autómata linealmente acotado, lo que haría el análisis costoso y no determinista; "
        "con la combinación tipo 3 + tipo 2 + validación semántica se obtiene un reconocimiento lineal y "
        "determinista, que es la práctica estándar en compiladores.")
titulo3("Características de la gramática sintáctica")
tabla(["Característica", "Descripción"], [
    ["No ambigua", "Cada programa tiene un único árbol de derivación. La precedencia de los operadores lógicos "
                   "NO > Y > O la fijan los niveles `<factor>`, `<termino>` y `<expresion>`; el Y de "
                   "`ENTRE a Y b` se consume siempre dentro de `<comparacion>`."],
    ["Sin recursión por la izquierda", "La propuesta original tenía `<expresion> ::= <expresion> O <termino>`; "
                                       "se reescribió como repetición: `<expresion> ::= <termino> { O <termino> }`."],
    ["Factorizada", "Las alternativas que empiezan igual se factorizaron; por ejemplo, `CONTAR ( * )` y "
                    "`CONTAR ( <campo> )` quedan como `<funcion> ( ( * | <campo> ) )`."],
    ["LL(1)", "Con un solo token de anticipación se elige siempre la producción: cada sentencia empieza con una "
              "palabra reservada distinta y cada cláusula opcional con la suya (DONDE, AGRUPAR, ORDENAR, LIMITE)."],
    ["Determinista", "El análisis es lineal en el número de tokens; no hay retroceso."],
    ["Insensible a mayúsculas y acentos", "SELECCIONAR, seleccionar y Seleccionar son la misma palabra; COLECCIÓN "
                                          "y LÍMITE se aceptan con acento. Los identificadores sí distinguen mayúsculas."],
], anchos=[1.75, 4.7], titulo="Características de la gramática de DOCQL.")

# ---------------------------------------------------------------- 5.3 definición formal
titulo2("5.3 Definición formal: alfabeto, símbolos y reglas de producción")
parrafo("La gramática sintáctica de DOCQL es **G = (N, T, P, S)** con:")
titulo3("Alfabeto del nivel léxico (Σ)")
parrafo("El alfabeto de entrada son los caracteres del programa fuente. Para el AFD se agrupan en **clases**; "
        "cualquier carácter fuera de estas clases produce el error léxico E101.")
tabla(["Clase (símbolo de Σ)", "Caracteres"], [[k, afd.DESCRIPCION_CLASES[k]] for k in afd.CLASES],
      anchos=[1.8, 4.65], mono=(0,), titulo="Alfabeto Σ del autómata léxico (clases de caracteres).")
titulo3("Símbolos terminales (T)")
parrafo("Los terminales de la gramática sintáctica son los **tokens** que entrega el analizador léxico:")
tabla(["Categoría", "Terminales"], [
    ["Palabras reservadas (38)", ", ".join(PALABRAS_RESERVADAS)],
    ["Identificador", "IDENTIFICADOR — nombres de bases, colecciones, campos y alias"],
    ["Literales", "NUMERO (entero o decimal), CADENA (entre comillas dobles)"],
    ["Operadores relacionales", "OP_RELACIONAL:  =   !=   >   <   >=   <="],
    ["Delimitadores", "(  )  {  }  [  ]  ,  ;  :  ."],
    ["Otros", "*  (ASTERISCO, comodín y CONTAR(*)),  -  (MENOS, números negativos)"],
], anchos=[1.8, 4.65], titulo="Conjunto T de símbolos terminales.")
titulo3("Símbolos no terminales (N) y símbolo inicial (S)")
BNF = """ (1) <programa>         ::= <sentencia> ; <programa> | ε
 (2) <sentencia>        ::= <usar> | <crear> | <insertar> | <seleccionar>
                          | <actualizar> | <eliminar>
 (3) <usar>             ::= USAR IDENTIFICADOR
 (4) <crear>            ::= CREAR COLECCION IDENTIFICADOR ( <lista_campo_tipo> )
                          | CREAR COLECCION IDENTIFICADOR
 (5) <lista_campo_tipo> ::= <campo_tipo> | <campo_tipo> , <lista_campo_tipo>
 (6) <campo_tipo>       ::= <campo> <tipo>
 (7) <tipo>             ::= TEXTO | NUMERO | BOOLEANO | FECHA
 (8) <insertar>         ::= INSERTAR EN IDENTIFICADOR VALORES <lista_docs>
 (9) <lista_docs>       ::= <documento> | <documento> , <lista_docs>
(10) <documento>        ::= { <lista_pares> }
(11) <lista_pares>      ::= <par> | <par> , <lista_pares>
(12) <par>              ::= <campo> : <valor>
(13) <seleccionar>      ::= SELECCIONAR <proyeccion> DE IDENTIFICADOR
                            <filtro> <agrupacion> <orden> <limite>
(14) <proyeccion>       ::= * | <lista_proy>
(15) <lista_proy>       ::= <item_proy> | <item_proy> , <lista_proy>
(16) <item_proy>        ::= <campo> | <funcion> ( <arg_funcion> ) ALIAS IDENTIFICADOR
(17) <arg_funcion>      ::= * | <campo>                (* solo con CONTAR)
(18) <funcion>          ::= SUMA | PROMEDIO | MAXIMO | MINIMO | CONTAR
(19) <filtro>           ::= DONDE <expresion> | ε
(20) <agrupacion>       ::= AGRUPAR POR <lista_campos> | ε
(21) <orden>            ::= ORDENAR POR <lista_orden> | ε
(22) <lista_orden>      ::= <item_orden> | <item_orden> , <lista_orden>
(23) <item_orden>       ::= <campo> <direccion>
(24) <direccion>        ::= ASC | DESC | ε
(25) <limite>           ::= LIMITE <numero> | ε
(26) <actualizar>       ::= ACTUALIZAR IDENTIFICADOR ESTABLECER <lista_asig> <condicion>
(27) <lista_asig>       ::= <asig> | <asig> , <lista_asig>
(28) <asig>             ::= <campo> = <valor>
(29) <condicion>        ::= DONDE <expresion> | TODO | ε
(30) <eliminar>         ::= ELIMINAR DE IDENTIFICADOR <condicion>
(31) <expresion>        ::= <termino> { O <termino> }
(32) <termino>          ::= <factor> { Y <factor> }
(33) <factor>           ::= NO <factor> | ( <expresion> ) | <comparacion>
(34) <comparacion>      ::= <campo> <op> <valor>
                          | <campo> EN [ <lista_valores> ]
                          | <campo> ENTRE <valor> Y <valor>
                          | <campo> PARECIDO CADENA
                          | <campo> EXISTE
(35) <op>               ::= = | != | > | < | >= | <=
(36) <lista_campos>     ::= <campo> | <campo> , <lista_campos>
(37) <lista_valores>    ::= <valor> | <valor> , <lista_valores>
(38) <campo>            ::= IDENTIFICADOR | IDENTIFICADOR . <campo>
(39) <valor>            ::= <numero> | CADENA | VERDADERO | FALSO | NULO
(40) <numero>           ::= NUMERO | - NUMERO"""
NO_TERMINALES = list(dict.fromkeys(re.findall(r"<(\w+)>", BNF)))
parrafo("N = { " + ", ".join(f"<{n}>" for n in NO_TERMINALES) + " }  —  " + f"{len(NO_TERMINALES)} no terminales.")
parrafo("**S = <programa>** (símbolo inicial).")
titulo3("Reglas de producción (P) en notación BNF")
parrafo("Notación: `::=` define, `|` separa alternativas y ε representa la cadena vacía (cláusula ausente). "
        "Las palabras en MAYÚSCULAS y los signos son terminales.")
codigo(BNF, tam=8)
parrafo("Las reglas (31) y (32) se muestran ya transformadas para el análisis descendente (sin recursión por la "
        "izquierda); `{ }` significa «cero o más veces». Respecto a la propuesta se agregaron, como decisiones de "
        "diseño: el esquema opcional en CREAR, varios documentos en INSERTAR (→ `insertMany`), la palabra TODO para "
        "permitir de forma explícita una actualización o borrado masivo, varios criterios en ORDENAR POR, números "
        "negativos y campos anidados con punto.", tam=10.5)
titulo3("Gramática regular del nivel léxico (expresiones regulares)")
tabla(["Token", "Expresión regular", "Estados del AFD"], [
    ["Palabra reservada", "USAR | CREAR | COLECCION | ... | NULO   (sin distinguir mayúsculas ni acentos)",
     "q0 → trie de 190 estados (q19–q208)"],
    ["IDENTIFICADOR", "letra ( letra | dígito )*   donde letra = [A-Za-zÁÉÍÓÚáéíóúÑñÜü_]", "q0 → q1 (y trie → q1)"],
    ["NUMERO", "dígito+ ( . dígito+ )?", "q0 → q2 → q3 → q4"],
    ["CADENA", "\" [^\"\\n]* \"", "q0 → q5 → q6"],
    ["OP_RELACIONAL", "= | != | < | <= | > | >=", "q9, q11, q12, q13, q14, q15"],
    ["Delimitador", "( | ) | { | } | [ | ] | , | ; | : | .", "q16"],
    ["ASTERISCO / MENOS", "* | -", "q17 / q7"],
    ["Comentario (se ignora)", "-- [^\\n]*", "q7 → q8"],
    ["Blancos (se ignoran)", "( espacio | \\t | \\r | \\n )+", "q18"],
], anchos=[1.45, 3.3, 1.7], mono=(1,), tam=8.5, titulo="Gramática regular (tipo 3) de los componentes léxicos.")
parrafo("Como ejemplo de gramática regular, las reglas lineales por la derecha equivalentes al autómata de "
        "números son:  `Q0 → d Q2`,  `Q2 → d Q2 | . Q3 | ε`,  `Q3 → d Q4`,  `Q4 → d Q4 | ε`  (d = dígito). "
        "Cada no terminal corresponde a un estado del AFD y las producciones ε a los estados de aceptación.")

# ---------------------------------------------------------------- 5.4 subconjunto
titulo2("5.4 Subconjunto del lenguaje implementado")
parrafo("DOCQL implementa un subconjunto de lo que ofrece MongoDB, suficiente para aplicar todas las fases de la "
        "materia y para usarse en casos reales de consulta:")
tabla(["Sentencia DOCQL", "Qué hace", "Comando MongoDB generado"], [
    ["USAR bd", "Selecciona la base de datos de trabajo", "use bd"],
    ["CREAR COLECCION c (campo TIPO, ...)", "Crea una colección con esquema (o sin esquema si se omite)",
     "db.createCollection(\"c\", { validator: { $jsonSchema } })"],
    ["INSERTAR EN c VALORES {..}, {..}", "Inserta uno o varios documentos", "insertOne / insertMany"],
    ["SELECCIONAR ... DE c [DONDE] [ORDENAR POR] [LIMITE]", "Consulta sin agrupar", "find(filtro, proyección).sort().limit()"],
    ["SELECCIONAR f(x) ALIAS a ... AGRUPAR POR", "Consulta con funciones de agregación",
     "aggregate([$match, $group, $project, $sort, $limit])"],
    ["ACTUALIZAR c ESTABLECER x = v DONDE ...", "Modifica los documentos que cumplen la condición",
     "updateMany(filtro, { $set: ... })"],
    ["ELIMINAR DE c DONDE ...", "Borra los documentos que cumplen la condición", "deleteMany(filtro)"],
], anchos=[2.3, 1.9, 2.25], mono=(0, 2), tam=8.5, titulo="Sentencias del subconjunto implementado.")
tabla(["Elemento", "Incluido en la versión 1.0"], [
    ["Tipos de datos", "TEXTO, NUMERO (entero y decimal), BOOLEANO, FECHA (\"AAAA-MM-DD\" → ISODate)"],
    ["Operadores relacionales", "=, !=, >, <, >=, <="],
    ["Operadores especiales", "EN [lista], ENTRE a Y b, PARECIDO \"regex\", EXISTE"],
    ["Operadores lógicos", "Y, O, NO, con paréntesis y precedencia NO > Y > O"],
    ["Funciones de agregación", "SUMA, PROMEDIO, MAXIMO, MINIMO, CONTAR(*) y CONTAR(campo), con ALIAS"],
    ["Otros", "Campos anidados (direccion.ciudad), comentarios --, palabras en minúsculas y con acentos"],
    ["Fuera del alcance", "Subconsultas, uniones entre colecciones ($lookup), índices, transacciones, arreglos "
                          "como valores de un documento y documentos anidados literales dentro de INSERTAR"],
], anchos=[1.75, 4.7], titulo="Alcance del subconjunto.")

# ---------------------------------------------------------------- 5.5 diagramas sintácticos
titulo2("5.5 Diagramas sintácticos y notación BNF de cada sentencia")
parrafo("Para cada regla se muestra su diagrama sintáctico (se lee de izquierda a derecha siguiendo las vías; "
        "los rectángulos redondeados verdes son terminales y los rectángulos azules son no terminales) junto con "
        "su notación BNF. Los diagramas se generaron a partir de la misma especificación que implementa el "
        "analizador sintáctico.")
SINT = [
    ("programa", "Programa: secuencia de sentencias terminadas en punto y coma.",
     "<programa> ::= <sentencia> ; <programa> | ε"),
    ("sentencia", "Sentencias del lenguaje.", "<sentencia> ::= <usar> | <crear> | <insertar> | <seleccionar> | <actualizar> | <eliminar>"),
    ("usar", "Sentencia USAR.", "<usar> ::= USAR IDENTIFICADOR"),
    ("crear", "Sentencia CREAR COLECCION (esquema opcional).",
     "<crear> ::= CREAR COLECCION IDENTIFICADOR [ ( <campo> <tipo> { , <campo> <tipo> } ) ]"),
    ("tipo", "Tipos de dato del esquema.", "<tipo> ::= TEXTO | NUMERO | BOOLEANO | FECHA"),
    ("insertar", "Sentencia INSERTAR (uno o varios documentos).",
     "<insertar> ::= INSERTAR EN IDENTIFICADOR VALORES <documento> { , <documento> }"),
    ("documento", "Documento entre llaves.", "<documento> ::= { <campo> : <valor> { , <campo> : <valor> } }"),
    ("seleccionar", "Sentencia SELECCIONAR.",
     "<seleccionar> ::= SELECCIONAR <proyeccion> DE IDENTIFICADOR <filtro> <agrupacion> <orden> <limite>"),
    ("proyeccion", "Proyección.", "<proyeccion> ::= * | <item_proy> { , <item_proy> }"),
    ("item_proy", "Elemento de la proyección.", "<item_proy> ::= <campo> | <funcion> ( * | <campo> ) ALIAS IDENTIFICADOR"),
    ("funcion", "Funciones de agregación.", "<funcion> ::= SUMA | PROMEDIO | MAXIMO | MINIMO | CONTAR"),
    ("filtro", "Cláusula DONDE.", "<filtro> ::= DONDE <expresion> | ε"),
    ("agrupacion", "Cláusula AGRUPAR POR.", "<agrupacion> ::= AGRUPAR POR <campo> { , <campo> } | ε"),
    ("orden", "Cláusula ORDENAR POR.", "<orden> ::= ORDENAR POR <campo> [ASC|DESC] { , <campo> [ASC|DESC] } | ε"),
    ("limite", "Cláusula LIMITE.", "<limite> ::= LIMITE <numero> | ε"),
    ("actualizar", "Sentencia ACTUALIZAR.",
     "<actualizar> ::= ACTUALIZAR IDENTIFICADOR ESTABLECER <campo> = <valor> { , <campo> = <valor> } <condicion>"),
    ("eliminar", "Sentencia ELIMINAR.", "<eliminar> ::= ELIMINAR DE IDENTIFICADOR <condicion>"),
    ("condicion", "Condición de ACTUALIZAR y ELIMINAR.", "<condicion> ::= DONDE <expresion> | TODO | ε"),
    ("expresion", "Expresión lógica (nivel O).", "<expresion> ::= <termino> { O <termino> }"),
    ("termino", "Término (nivel Y).", "<termino> ::= <factor> { Y <factor> }"),
    ("factor", "Factor (nivel NO y paréntesis).", "<factor> ::= NO <factor> | ( <expresion> ) | <comparacion>"),
    ("comparacion", "Comparaciones.",
     "<comparacion> ::= <campo> <op> <valor> | <campo> EN [ <valor> {, <valor>} ] | <campo> ENTRE <valor> Y <valor>\n"
     "                | <campo> PARECIDO CADENA | <campo> EXISTE"),
    ("op", "Operadores relacionales.", "<op> ::= = | != | > | < | >= | <="),
    ("campo", "Campo (admite anidación con punto).", "<campo> ::= IDENTIFICADOR { . IDENTIFICADOR }"),
    ("valor", "Valores literales.", "<valor> ::= <numero> | CADENA | VERDADERO | FALSO | NULO"),
    ("numero", "Número con signo opcional.", "<numero> ::= [ - ] NUMERO"),
]
for nombre, pie, bnf in SINT:
    figura(os.path.join(DIAG, "sintaxis", f"{nombre}.png"), f"Diagrama sintáctico de <{nombre}>. {pie}")
    doc.paragraphs[-1].paragraph_format.space_after = Pt(2)
    p = doc.add_paragraph()
    r = p.add_run(bnf)
    r.font.name = MONO
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor.from_string(AZUL)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _espaciado(p, despues=10)

# ---------------------------------------------------------------- 5.6 palabras y tokens
titulo2("5.6 Palabras reservadas y tokens")
filas = [[p_, f"PR_{p_}", FUNCION_PALABRA[p_]] for p_ in PALABRAS_RESERVADAS]
tabla(["Palabra", "Token", "Función"], filas, anchos=[1.3, 1.6, 3.55], mono=(0, 1), tam=8.5,
      titulo="Las 38 palabras reservadas de DOCQL.")
nota("**Nota de diseño.** ENTRE usa la palabra Y para separar sus límites (`precio ENTRE 10 Y 50`). El analizador "
     "sintáctico consume ese Y dentro de `<comparacion>` y no como operador lógico. Las palabras reservadas no "
     "pueden usarse como identificadores (por ejemplo, un alias no puede llamarse `promedio`).")
tok = compilar('SELECCIONAR nombre DE productos DONDE precio >= 100;').tokens
tabla(["Lexema", "Token", "Categoría", "Línea", "Col.", "Estado final del AFD"] + (["ID TS"] if E >= 4 else []),
      [[t.lexema, t.tipo, t.categoria, t.linea, t.columna, t.estado] + ([t.id_simbolo or "—"] if E >= 4 else [])
       for t in tok if t.tipo != "FIN"],
      anchos=[1.15, 1.4, 1.55, 0.5, 0.45, 1.4] + ([0.5] if E >= 4 else []), mono=(0, 1, 5), centrar=(3, 4, 6), tam=8.5,
      titulo="Tokens reales de «SELECCIONAR nombre DE productos DONDE precio >= 100;».")

# ---------------------------------------------------------------- 5.7 autómatas
titulo2("5.7 Autómatas del analizador léxico")
parrafo("El analizador léxico de DOCQL está implementado como un **autómata finito determinista** que avanza "
        "**paso a paso, carácter por carácter**. En particular, **no** se lee primero una palabra completa para "
        "después preguntar «¿este lexema es igual a una palabra reservada?»: las palabras reservadas forman "
        "parte del propio autómata, como caminos de estados que salen de q0. El **estado** en el que se detiene "
        "el autómata determina si el lexema es una palabra reservada, un identificador, un número, una cadena, "
        "un operador o un delimitador.")
titulo3("Definición formal del AFD")
tabla(["Elemento", "Valor en DOCQL"], [
    ["Q (estados)", f"{afd.total_estados()} estados: q0–q18 (estados generales) y q19–q208 (autómata de las "
                    f"{len(PALABRAS_RESERVADAS)} palabras reservadas)."],
    ["Σ (alfabeto)", "14 clases de caracteres (tabla «Alfabeto Σ del autómata léxico»)."],
    ["δ (transición)", "Tabla de transiciones de la tabla siguiente + transiciones letra por letra del autómata "
                       "de palabras (figuras de esta sección)."],
    ["q0", "Estado inicial."],
    ["F (aceptación)", "q1, q2, q4, q6, q7, q8, q9, q11–q18 y los 190 estados del autómata de palabras. "
                       "No finales: q0, q3, q5, q10."],
], anchos=[1.4, 5.05], titulo="Quíntupla M = (Q, Σ, δ, q0, F).")
figura(os.path.join(DIAG, "afd_general.png"),
       "AFD general del analizador léxico. Los estados con doble círculo son de aceptación (se indica el token "
       "que reconocen); los anaranjados no son finales. El recuadro azul representa el autómata de palabras "
       "reservadas, que se detalla más adelante.", alto_max=8.0)
titulo3("Tabla de transiciones δ (estados generales)")
enc = ["Estado"] + ["letra", "díg.", "\"", "-", "=", "!", "<", ">", ".", "dlm", "*", "esp", "\\n", "otro"] + ["Token aceptado"]
filas = []
for q, f in zip(afd.ESTADOS, afd.tabla_transiciones()):
    acepta = afd.ACEPTACION.get(q, "—") if q in afd.ACEPTACION else "— (no final)"
    acepta = "(se ignora)" if acepta is None else acepta
    filas.append([q] + [x.replace("PR / q1", "PR/q1") for x in f] + [acepta])
tabla(enc, filas, anchos=[0.42, 0.55] + [0.32] * 13 + [1.4], tam=7, centrar=tuple(range(15)), mono=(),
      titulo="Función de transición δ. Celda vacía = sin transición (el autómata se bloquea).")
parrafo("Cuando el autómata se bloquea en un estado **final**, emite el token de ese estado y vuelve a q0 con el "
        "siguiente carácter. Si se bloquea en un estado **no final** apila el error léxico correspondiente: q3 → "
        "E103 (número mal formado, «12.»), q5 → E102 (cadena sin cerrar) y q10 → E104 ('!' sin '='). Si desde q0 "
        "no existe transición para el carácter (por ejemplo # o @) se apila E101 y se descarta ese carácter.", tam=10.5)

titulo3("Autómata de palabras reservadas (reconocimiento carácter por carácter)")
parrafo(f"Las {len(PALABRAS_RESERVADAS)} palabras reservadas forman un **árbol de prefijos** de "
        f"{len(afd.PREFIJOS)} estados (q19 a q208) que sale de q0. Cada transición consume **una letra** (sin "
        "distinguir mayúsculas ni acentos). Reglas del autómata:")
vinetas([
    f"Desde q0, una letra que inicia alguna palabra reservada lleva al primer estado de ese camino (S → {afd.NUMERO_ESTADO['S']}, T → {afd.NUMERO_ESTADO['T']}, ...).",
    f"Si la siguiente letra continúa alguna palabra, se avanza al estado del nuevo prefijo (SE → {afd.NUMERO_ESTADO['SE']}, SEL → {afd.NUMERO_ESTADO['SEL']}, ...).",
    "Si llega una letra o un dígito que **no** continúa ninguna palabra, el autómata pasa a **q1 (identificador)** "
    "y permanece ahí mientras lea letras o dígitos. Esta transición existe en todos los estados del trie y, por "
    "claridad, no se dibuja.",
    "Los estados de palabra completa (en verde) aceptan el token **PR_palabra**; los estados intermedios también "
    "son de aceptación, pero como **IDENTIFICADOR** (por ejemplo «sel» o «dond» son identificadores válidos).",
    f"Un estado de palabra completa puede seguir avanzando: «EN» ({afd.NUMERO_ESTADO['EN']}, PR_EN) continúa hasta "
    f"«ENTRE» ({afd.NUMERO_ESTADO['ENTRE']}, PR_ENTRE) y «DE» ({afd.NUMERO_ESTADO['DE']}) hasta «DESC» "
    f"({afd.NUMERO_ESTADO['DESC']}); «DONDE» ({afd.NUMERO_ESTADO['DONDE']}) es otro camino que sale de D.",
])
pies_pr = {
    "afd_pr_1": "palabras que inician con A y B (ACTUALIZAR, AGRUPAR, ALIAS, ASC, BOOLEANO)",
    "afd_pr_2": "palabras que inician con C y D (COLECCION, CONTAR, CREAR, DE, DESC, DONDE)",
    "afd_pr_3": "palabras que inician con E y F (ELIMINAR, EN, ENTRE, ESTABLECER, EXISTE, FALSO, FECHA)",
    "afd_pr_4": "palabras que inician con I, L, M y N (INSERTAR, LIMITE, MAXIMO, MINIMO, NO, NULO, NUMERO)",
    "afd_pr_5": "palabras que inician con O y P (O, ORDENAR, PARECIDO, POR, PROMEDIO)",
    "afd_pr_6": "palabras que inician con S, T, U, V y Y (SELECCIONAR, SUMA, TEXTO, TODO, USAR, VALORES, VERDADERO, Y)",
}
for nombre, pie in pies_pr.items():
    figura(os.path.join(DIAG, f"{nombre}.png"), f"Autómata de palabras reservadas: {pie}.")
parrafo("La correspondencia completa entre cada estado q19–q208 y el prefijo que representa se incluye en el "
        "Anexo B.", tam=10.5)

titulo3("Autómatas de cada componente léxico")
parrafo("Para analizar cada necesidad por separado, el AFD general se descompone en los siguientes autómatas. "
        "Las cajas rojas indican el error que se reporta cuando el autómata se bloquea en un estado no final.")
for nombre, pie, ancho in [("afd_identificador", "Autómata de identificadores (q0 → q1).", 2.4),
                           ("afd_numero", "Autómata de números enteros y decimales, con los errores E103 y E105.", 5.6),
                           ("afd_cadena", "Autómata de cadenas, con el error E102.", 4.0),
                           ("afd_comentario", "Autómata del signo menos y de los comentarios «-- ...».", 3.4),
                           ("afd_operadores", "Autómata de operadores relacionales, con el error E104.", 3.2),
                           ("afd_delimitadores", "Autómata de delimitadores, comodín y blancos, con el error E101.", 3.0)]:
    figura(os.path.join(DIAG, f"{nombre}.png"), pie, ancho=ancho)

titulo3("Trazas del autómata (salida real)")
parrafo("La opción `--traza` de la consola" + (" (y la pestaña **AFD** del IDE)" if FINAL else "") +
        " muestra el camino que sigue el autómata para un lexema (`py docql.py --traza SELECCIONAR selecto ...`):")
trazas = "\n".join(afd.traza_texto(x) for x in ["SELECCIONAR", "selecto", "Colección", "DE", "DESC", "12.5", "12.",
                                                 '"libros"', ">=", "!x"])
codigo(trazas, tam=7)
parrafo("Obsérvese que «selecto» recorre los estados de SELECCIONAR hasta la «t», donde ya no hay camino de "
        "palabra reservada y pasa a q1, por lo que se acepta como IDENTIFICADOR; «Colección» llega al estado de "
        "palabra completa COLECCION aunque esté en minúsculas y con acento.", tam=10.5)

titulo3("Autómata de pila del nivel sintáctico")
parrafo("El nivel sintáctico es libre de contexto, por lo que su reconocedor teórico es un **autómata de pila**. "
        "El siguiente AP muestra la parte que un AFD no puede resolver: el balanceo de paréntesis en las "
        "condiciones y de llaves en los documentos. Cada apertura apila un símbolo y cada cierre lo desapila; la "
        "cadena se acepta si al final solo queda Z0. En la implementación, la pila del AP es la **pila de "
        "llamadas** del analizador descendente recursivo (cada `( <expresion> )` provoca una llamada recursiva).")
figura(os.path.join(DIAG, "ap_parentesis.png"), "Autómata de pila para el anidamiento de ( ) y { }. Notación de "
       "las transiciones: entrada, cima / nueva cima.")

# ---------------------------------------------------------------- 5.8 estructuras
titulo2("5.8 Estructuras base: tabla de símbolos y pila de errores")
parrafo("Desde el análisis léxico quedaron establecidas las dos estructuras que usan todas las fases.")
titulo3("Tabla de símbolos")
if E >= 4:
    parrafo("La tabla de símbolos está **conectada con las tres fases de análisis** y tiene tres secciones. Cada "
            "entrada tiene un **ID** único que se comparte entre las fases:")
    vinetas([
        "**1) Palabras reservadas (ID 1–38).** Se precargan al crear la tabla, con su token y el estado final del "
        "AFD que las reconoce. El **analizador léxico**, al aceptar una palabra reservada en el autómata, consulta "
        "aquí su ID (`id_palabra`) y lo guarda en el token.",
        "**2) Identificadores (ID 39 en adelante).** Los inserta el **analizador léxico** "
        "(`insertar_identificador`): un registro por lexema distinto con las líneas donde aparece. El **analizador "
        "sintáctico** registra el **rol** con el que se usa cada identificador (`registrar_rol`): base de datos, "
        "colección, campo o alias.",
        "**3) Declaraciones por ámbito.** Las inserta el **analizador semántico** (`insertar`) en tablas hash por "
        "ámbito (Global, base, base.colección y consulta) y las consulta con `buscar` y `tipo_de`. Cada declaración "
        "conserva el **mismo ID** que el léxico le dio al identificador.",
    ])
    figura(os.path.join(DIAG, "tabla_simbolos.png"), "Estructura de la tabla de símbolos y su conexión con los "
           "analizadores léxico, sintáctico y semántico (contenido real de 01_tienda.docql).")
    tabla(["Campo del registro", "Descripción"], [
        ["ID", "Número único: 1–38 palabras reservadas; 39 en adelante identificadores (en orden de aparición)."],
        ["nombre", "Palabra reservada o identificador tal como aparece en el programa."],
        ["categoría", "Palabra reservada, Identificador, Base de datos, Colección, Campo o Alias."],
        ["tipo / token", "Token de la palabra reservada (PR_USAR, ...); TEXTO, NUMERO, BOOLEANO o FECHA en campos y alias."],
        ["ámbito", "Reservadas, Programa (identificadores), Global, la base, la colección o la consulta."],
        ["líneas / apariciones", "Línea de la declaración o líneas donde aparece el identificador."],
        ["rol sintáctico", "Base de datos, colección, campo o alias (lo registra el analizador sintáctico)."],
        ["información adicional", "Estado final del AFD, con/sin esquema, posición del campo, función del alias."],
    ], anchos=[1.7, 4.75], titulo="Campos de cada símbolo.")
    tabla(["Operación", "Fase que la usa", "Uso en DOCQL"], [
        ["id_palabra(token)", "Léxica", "Obtiene el ID de la palabra reservada que aceptó el AFD."],
        ["insertar_identificador(lexema, línea)", "Léxica", "Da de alta el identificador (o agrega la línea) y devuelve su ID."],
        ["registrar_rol(ID, rol)", "Sintáctica", "Anota si el identificador se usa como base, colección, campo o alias."],
        ["insertar(símbolo)", "Semántica", "Declara bases (USAR), colecciones y campos (CREAR) y alias."],
        ["buscar(nombre, ámbito)", "Semántica", "Busca la colección o el campo que usa una sentencia."],
        ["tipo_de(campo, base, colección)", "Semántica / traducción", "Compara tipos en condiciones, asignaciones y funciones."],
        ["existe(nombre, ámbito)", "Semántica", "Detecta colecciones y campos duplicados."],
    ], anchos=[2.2, 1.3, 2.95], mono=(0,), tam=8.5, titulo="Operaciones de la tabla de símbolos y fase que las usa.")
    titulo4("1) Palabras reservadas con su ID (precargadas)")
    pal = R_TIENDA.tabla.filas_palabras()
    mitad = (len(pal) + 1) // 2
    filas_pal = []
    for k in range(mitad):
        a = pal[k]
        b = pal[k + mitad] if k + mitad < len(pal) else ("", "", "", "")
        filas_pal.append([a[0], a[1], a[2], a[3].replace("Estado final del AFD: ", ""),
                          b[0], b[1], b[2], b[3].replace("Estado final del AFD: ", "")])
    tabla(["ID", "Palabra", "Token", "Estado AFD"] * 2, filas_pal,
          anchos=[0.35, 0.95, 1.25, 0.7] * 2, mono=(1, 2, 3, 5, 6, 7), centrar=(0, 4), tam=7.8,
          titulo="Las 38 palabras reservadas en la tabla de símbolos (ID, token y estado final del AFD).")
    titulo4("2) Identificadores y 3) declaraciones del ejemplo principal")
    tabla(["ID", "Lexema", "Rol sintáctico", "Líneas donde aparece"],
          [list(f) for f in R_TIENDA.tabla.filas_identificadores()], anchos=[0.5, 1.5, 1.8, 2.6],
          centrar=(0,), tam=8.5, titulo="Identificadores insertados por el léxico y rol registrado por el sintáctico "
          "(01_tienda.docql).")
    tabla(["ID", "Nombre", "Categoría", "Tipo", "Ámbito", "Línea", "Información adicional"],
          [list(f) for f in R_TIENDA.tabla.filas_declaraciones()], anchos=[0.4, 1.1, 1.1, 0.75, 0.9, 0.45, 1.75],
          centrar=(0, 5), tam=8.5, titulo="Declaraciones insertadas por el semántico (conservan el ID del léxico).")
    titulo4("Recorrido de un identificador por las tres fases")
    sim = R_TIENDA.tabla.identificadores["precio"]
    tabla(["Fase", "Qué ocurre con «precio»", "Resultado en la tabla"], [
        ["Léxica", "El AFD acepta «precio» en q1 (identificador) en la línea 6; el scanner llama a "
                   "insertar_identificador. En las líneas 10, 12, 14 y 15 vuelve a aparecer.",
         f"Identificador ID {sim.id}, líneas {', '.join(map(str, sim.apariciones))}; cada token «precio» lleva el ID {sim.id}."],
        ["Sintáctica", "Aparece dentro de <campo> (en <campo_tipo>, <par>, <proyeccion>, <comparacion> y "
                       "<item_orden>); el parser llama a registrar_rol.", f"Rol: {', '.join(sim.roles)}."],
        ["Semántica", "CREAR COLECCION productos lo declara como campo NUMERO; después, DONDE precio >= 100 lo busca "
                      "y compara con tipo_de.", f"Declaración ID {sim.id}: Campo, NUMERO, ámbito productos; "
                                                 "la comparación con 100 es válida."],
    ], anchos=[1.0, 3.1, 2.35], tam=8.5, titulo="Conexión de la tabla de símbolos con los tres analizadores.")
    r_ts = R_AGR
    tabla(["ID", "Nombre", "Categoría", "Tipo", "Ámbito", "Línea", "Información adicional"],
          [list(f) for f in r_ts.tabla.filas_declaraciones()], anchos=[0.4, 1.45, 1.0, 0.7, 0.85, 0.45, 1.6],
          centrar=(0, 5), tam=8.3, titulo="Declaraciones reales del programa ejemplos/02_agrupacion.docql (incluye alias).")
else:
    parrafo("Se organiza por **ámbitos** y cada ámbito es una **tabla hash** (diccionario de Python): el ámbito "
            "«Global» guarda las bases de datos; el ámbito de cada base guarda sus colecciones; el ámbito "
            "«base.colección» guarda los campos con su tipo; y cada consulta con funciones de agregación tiene un "
            "ámbito con sus alias. La búsqueda, inserción y verificación de existencia son O(1) en promedio.")
    figura(os.path.join(DIAG, "tabla_simbolos.png"), "Estructura de la tabla de símbolos (diccionario de diccionarios).",
           ancho=4.6)
    tabla(["Campo del registro", "Descripción"], [
        ["nombre", "Identificador tal como aparece en el programa."],
        ["categoría", "Base de datos, Colección, Campo o Alias."],
        ["tipo", "TEXTO, NUMERO, BOOLEANO o FECHA (campos y alias); «—» para bases y colecciones."],
        ["ámbito", "Global, la base a la que pertenece la colección, la colección del campo o la consulta del alias."],
        ["línea", "Línea de la declaración (para los mensajes de error)."],
        ["información adicional", "Con/sin esquema y número de campos, posición del campo, función del alias."],
    ], anchos=[1.7, 4.75], titulo="Campos de cada símbolo.")
    tabla(["Operación", "Uso en DOCQL"], [
        ["insertar(símbolo)", "Al procesar USAR, CREAR COLECCION (y cada campo del esquema) y cada ALIAS."],
        ["buscar(nombre, ámbito)", "Al encontrar una colección en DE/EN/ACTUALIZAR o un campo en la proyección, DONDE, "
                                   "ESTABLECER, AGRUPAR POR u ORDENAR POR."],
        ["tipo_de(campo, base, colección)", "Para comprobar la compatibilidad de comparaciones, asignaciones y "
                                            "funciones; también la usa el generador (E401)."],
        ["existe(nombre, ámbito)", "Para detectar colecciones y campos duplicados."],
    ], anchos=[2.1, 4.35], mono=(0,), titulo="Operaciones de la tabla de símbolos.")
    r_ts = R_AGR if E >= 3 else R_TIENDA
    tabla(["Nombre", "Categoría", "Tipo", "Ámbito", "Línea", "Información adicional"],
          [list(f) for f in r_ts.tabla.filas()], anchos=[1.45, 1.0, 0.7, 0.85, 0.45, 2.0], centrar=(4,), tam=8.5,
          titulo="Tabla de símbolos real del programa ejemplos/02_agrupacion.docql." if E >= 3 else
          "Contenido de la tabla de símbolos para el ejemplo principal (01_tienda.docql).")
    if E < 3:
        parrafo("En esta etapa la tabla de símbolos queda definida como estructura base con sus operaciones; el "
                "análisis semántico (Avance 2) la llenará al procesar USAR y CREAR COLECCION y la consultará para "
                "validar colecciones, campos y tipos.", tam=10.5)
titulo3("Pila de errores")
parrafo("Los errores no detienen el análisis. Cada fase **apila** un registro y continúa: el analizador léxico "
        "descarta el lexema inválido, el sintáctico se sincroniza en el siguiente `;` (modo pánico) y el semántico "
        "pasa a la siguiente validación. Al terminar, si la pila contiene **errores** (las advertencias no "
        "cuentan), no se generan cuádruplos ni comandos; la pila se **desapila** para mostrar el reporte ordenado "
        "por línea.")
tabla(["Campo", "Contenido"], [
    ["código", "E1xx léxico, E2xx sintáctico, E3xx semántico, E4xx traducción, Wxxx advertencia."],
    ["fase", "Léxica, Sintáctica, Semántica o Traducción."],
    ["línea, columna", "Posición del token (o carácter) donde se detectó el problema."],
    ["mensaje", "Descripción legible: token esperado y encontrado, identificador involucrado, tipos, etc."],
], anchos=[1.4, 5.05], titulo="Registro de error.")
tabla(["Operación", "Uso"], [
    ["apilar(error)", "La fase que detecta el problema registra el error en la cima."],
    ["cima()", "Consulta el último error; el analizador sintáctico la usa para no repetir el mismo error en cascada."],
    ["desapilar()", "Extrae errores para el reporte final."],
    ["vacia()", "Indica si NO hay errores; decide si se genera código intermedio y se traduce."],
    ["tamaño()", "Total de errores y advertencias del resumen."],
], anchos=[1.4, 5.05], mono=(0,), titulo="Operaciones de la pila de errores.")
tabla(["Código", "Fase", "Situación"], [[c, f, s] for c, (f, s) in CATALOGO.items()],
      anchos=[0.8, 1.3, 4.35], mono=(0,), tam=8.5, titulo="Catálogo completo de errores y advertencias.")

# ---------------------------------------------------------------- arquitectura del scanner
if E >= 2:
    titulo2("5.9 Arquitectura del analizador léxico (scanner)")
    parrafo("El analizador léxico (*scanner*) es la primera fase del procesador: lee el programa fuente carácter "
            "por carácter, lo agrupa en lexemas mediante el AFD de la sección anterior y entrega al analizador "
            "sintáctico una lista de tokens. Está formado por seis componentes, cada uno con una responsabilidad "
            "única, que se implementan en los archivos `docql/lexico.py`, `docql/automata.py`, `docql/tokens.py` y "
            "`docql/errores.py`.")
    if E >= 4:
        parrafo("El reconocedor de tokens está **conectado con la tabla de símbolos**: cuando el AFD acepta una "
                "palabra reservada, el token recibe el ID que esa palabra tiene en la tabla (1–38); cuando acepta un "
                "identificador, el scanner lo inserta en la tabla (o agrega la línea si ya existía) y el token recibe "
                "su ID (39 en adelante).", tam=10.5)
    figura(os.path.join(DIAG, "scanner_arquitectura.png"), "Arquitectura del analizador léxico (scanner) de DOCQL.",
           ancho=4.9)
    tabla(["#", "Componente", "Implementación", "Responsabilidad"], [
        ["1", "Lector de caracteres", "lexico.py: AnalizadorLexico(fuente)\n_car(), _avanzar_hasta()",
         "Mantiene el texto, la posición actual y la línea y columna de cada carácter (para los tokens y los errores)."],
        ["2", "Clasificador de caracteres", "automata.py: clase(c)\nletra_base(c)",
         "Convierte cada carácter en un símbolo del alfabeto Σ (letra, dígito, comilla, ...); para las palabras "
         "reservadas pasa la letra a mayúscula sin acento."],
        ["3", "Autómata finito determinista", "automata.py: mover(estado, c)\nTRANSICIONES, PREFIJOS",
         "Aplica δ desde q0 mientras exista transición (subcadena más larga). Incluye el autómata de palabras "
         "reservadas (q19–q208)."],
        ["4", "Reconocedor de tokens", "automata.py: token_de_estado()\nlexico.py: _crear_token()",
         "Con el estado final decide el token (PR_x, IDENTIFICADOR, NUMERO, ...), calcula su valor y descarta "
         "blancos y comentarios."],
        ["5", "Manejador de errores léxicos", "lexico.py: _error()\nautomata.ERRORES_ESTADO",
         "Si el AFD se bloquea en un estado no final o no hay transición desde q0, apila E101–E105, descarta el "
         "lexema inválido y continúa."],
        ["6", "Salida (interfaz con el parser)", "lexico.py: analizar() → list[Token]\ntokens.py: Token",
         "Entrega la lista de tokens terminada en FIN; el analizador sintáctico la consume un token a la vez."],
    ], anchos=[0.3, 1.45, 2.05, 2.65], centrar=(0,), tam=8.3, titulo="Componentes del scanner.")
    titulo3("Algoritmo del scanner")
    parrafo("El siguiente diagrama de flujo corresponde al método `analizar()` de `docql/lexico.py`. El ciclo "
            "interno («¿Existe δ(estado, c)?») es el recorrido del autómata; las salidas en rojo son la "
            "recuperación de errores, que nunca detiene el análisis.")
    figura(os.path.join(DIAG, "scanner_flujo.png"), "Algoritmo del analizador léxico (subcadena más larga con "
           "recuperación de errores).", ancho=4.6)
    titulo3("Interfaz con el analizador sintáctico")
    tabla(["Campo del token", "Ejemplo", "Uso"], [
        ["tipo", "PR_SELECCIONAR, IDENTIFICADOR, NUMERO", "Símbolo terminal que consume el analizador sintáctico."],
        ["lexema", "precio", "Texto original (nombres de colecciones, campos y alias)."],
        ["valor", "100 (int), 19.99 (float), \"libros\" → libros", "Valor ya convertido para las fases siguientes."],
        ["línea, columna", "14, 7", "Posición para los mensajes de error de todas las fases."],
        ["estado", "q2, q1, q208 (SELECCIONAR)", "Estado final del AFD que reconoció el lexema (evidencia del autómata)."],
    ], anchos=[1.3, 2.45, 2.7], mono=(1,), tam=8.5, titulo="Estructura del token que entrega el scanner.")
    titulo3("Funcionamiento paso a paso")
    entrada = 'DONDE precio >= 100 Y categoria = "libros";'
    parrafo(f"Para la entrada `{entrada}` el scanner produce (salida real del programa):")
    filas_paso = []
    for t in compilar(entrada).tokens:
        if t.tipo == "FIN":
            continue
        pasos, final, ok, tok = afd.recorrido(t.lexema)
        camino = " → ".join([afd.nombre_estado("q0")] + [afd.nombre_estado(sig).split(" ")[0] for _, _, sig in pasos])
        filas_paso.append([t.lexema, camino, afd.nombre_estado(final), t.tipo])
    tabla(["Lexema", "Recorrido de estados", "Estado final", "Token"], filas_paso, anchos=[0.95, 3.0, 1.25, 1.25],
          mono=(0, 1, 2, 3), tam=7.8, titulo="Recorrido del scanner para cada lexema.")

# ---------------------------------------------------------------- 5.9 léxico
titulo2("5.9 Análisis léxico y sus casos de uso")
parrafo("El algoritmo del analizador léxico (archivo `docql/lexico.py`) es:")
vinetas([
    "Desde q0 se aplica δ carácter por carácter mientras exista transición (subcadena más larga).",
    "Al bloquearse en un estado final se crea el token del estado, con su lexema, valor, línea, columna y el "
    "nombre del estado final del AFD. Blancos y comentarios se descartan.",
    "Al bloquearse en un estado no final se apila el error de ese estado; si desde q0 no hay transición se apila "
    "E101. El lexema inválido se descarta y el análisis continúa (nunca se detiene).",
    "Si inmediatamente después de un número aparece otro punto o una letra (12.3.4, 12abc), el lexema completo se "
    "reporta como E103 o E105.",
])
titulo3("Casos de uso del analizador léxico: qué atrapa y cómo responde")
tabla(["Código", "Qué atrapa", "Ejemplo", "Respuesta del analizador"], [
    ["E101", "Carácter fuera del alfabeto", "SELECCIONAR # DE productos;",
     "Apila «carácter '#' no reconocido», descarta el carácter y sigue."],
    ["E102", "Cadena sin comilla de cierre", "{ nombre: \"sin cerrar };",
     "Apila el error con el inicio de la cadena; continúa en la siguiente línea."],
    ["E103", "Número mal formado", "precio > 12.3.4;   precio > 7.;",
     "Consume el lexema completo (12.3.4) y lo reporta una sola vez."],
    ["E104", "Operador incompleto", "precio ! 5",
     "Apila «se esperaba '!='» y continúa con el siguiente carácter."],
    ["E105", "Identificador que inicia con dígito", "DONDE 2precio > 5",
     "Reporta el lexema 2precio como identificador inválido."],
    ["—", "Palabra reservada vs. identificador", "seleccionar / selecto",
     "No es error: el estado final del AFD decide (PR_SELECCIONAR vs. IDENTIFICADOR)."],
], anchos=[0.55, 1.45, 1.85, 2.6], mono=(0, 2), tam=8.5, titulo="Casos de uso del análisis léxico.")
if E >= 4:
    casos_analizador("lexico")
titulo4("Programa de prueba ejemplos/errores/02_lexicos.docql")
codigo(numerar(ERR_LEX), tam=7.5)
if E == 1:
    from docql.errores import PilaErrores
    from docql.lexico import tokenizar
    pila_lex = PilaErrores()
    toks_lex = tokenizar(ERR_LEX, pila_lex)
    estado_lex = pila_lex.estado()
    codigo("\n".join(str(e) for e in pila_lex.ordenados()) +
           f"\n\nTokens válidos reconocidos: {len(toks_lex) - 1}   |   Errores léxicos: {pila_lex.tamano()}", tam=7.2)
    parrafo("El analizador léxico revisó el programa completo y reportó los 5 errores en una sola ejecución; los "
            "lexemas válidos de las mismas líneas sí se convirtieron en tokens. Estado final de la pila:", tam=10.5)
    tabla_pila(estado_lex, "Estado real de la pila de errores después del análisis léxico.")
else:
    r = compilar(ERR_LEX)
    codigo(r.reporte_errores(), tam=7.2)
    parrafo("Los errores sintácticos que aparecen después de cada error léxico son **en cascada**: al descartarse "
            "el lexema inválido, la sentencia queda incompleta. Aun así el procesador revisó el programa completo y "
            "reportó los 10 problemas en una sola ejecución.", tam=10.5)
figura_ide(os.path.join(CAPT, "ide_tokens.png"), "Pestaña Tokens del IDE: lexema, token, categoría, posición y "
       "estado final del AFD de cada componente léxico.")
figura_ide(os.path.join(CAPT, "ide_automata.png"), "Pestaña AFD del IDE: recorrido del autómata para el lexema "
       "SELECCIONAR (aceptado como PR_SELECCIONAR) y tabla de transiciones.")

# ---------------------------------------------------------------- 5.10 sintáctico
if E >= 2:
    titulo2("5.10 Análisis sintáctico y sus casos de uso")
    parrafo("El analizador sintáctico (archivo `docql/sintactico.py`) es **descendente recursivo**: una función por no "
            "terminal (`_seleccionar`, `_proyeccion`, `_expresion`, `_termino`, `_factor`, `_comparacion`, ...) y la "
            "función `_consumir(tipo)` que compara el token actual con el esperado. Mientras analiza construye dos "
            "árboles: el **árbol de derivación**, con todos los no terminales y tokens, y el **AST**, que usan las "
            "fases siguientes.")
    figura(os.path.join(DIAG, "derivacion_seleccionar.png"),
           "Árbol de derivación de «SELECCIONAR nombre, precio DE productos DONDE precio >= 100 Y categoria = \"libros\" "
           "ORDENAR POR precio DESC LIMITE 5» (nivel superior).")
    figura(os.path.join(DIAG, "derivacion_proyeccion.png"), "Subárbol de <proyeccion> del árbol anterior.", ancho=3.4)
    figura(os.path.join(DIAG, "derivacion_filtro.png"), "Subárbol de <filtro>: la precedencia de Y queda dentro de "
           "<termino>.")
    figura(os.path.join(DIAG, "derivacion_orden.png"), "Subárbol de <orden>.", ancho=3.0)
    figura(os.path.join(DIAG, "derivacion_eliminar.png"), "Árbol de derivación de «ELIMINAR DE productos DONDE "
           "precio < 10 O NO categoria = \"libros\"»: O queda en <expresion> y NO en <factor>.")
    figura(os.path.join(DIAG, "ast_seleccionar.png"), "Árbol sintáctico abstracto (AST) de la consulta SELECCIONAR "
           "del ejemplo principal.")
    titulo3("Recuperación de errores (modo pánico)")
    parrafo("Cuando un token no coincide con lo esperado, se apila un error E2xx con el token esperado y el "
            "encontrado; luego se **descartan tokens** hasta el siguiente `;` o hasta una palabra que inicia "
            "sentencia (USAR, CREAR, INSERTAR, SELECCIONAR, ACTUALIZAR, ELIMINAR) y el análisis continúa. Antes de "
            "apilar se consulta `cima()` para no repetir un error en la misma posición.")
    titulo3("Casos de uso del analizador sintáctico: qué atrapa y cómo responde")
    tabla(["Código", "Qué atrapa", "Ejemplo", "Mensaje / respuesta"], [
        ["E201", "Falta un token o hay uno inesperado", "SELECCIONAR * productos DE ...",
         "«se esperaba DE y se encontró el identificador 'productos'»; sincroniza en ';'."],
        ["E201", "Tipo inválido en el esquema", "CREAR COLECCION v (total DINERO);",
         "«se esperaba un tipo (TEXTO, NUMERO, BOOLEANO o FECHA)»."],
        ["E201", "Función sin ALIAS", "SELECCIONAR SUMA(precio) DE p;", "«se esperaba ALIAS (toda función debe tener un alias)»."],
        ["E201", "Paréntesis sin cerrar", "DONDE (precio > 5 Y ... ;", "«se esperaba ')' para cerrar la condición»."],
        ["E201", "'*' en una función distinta de CONTAR", "SUMA(*) ALIAS t", "«solo CONTAR admite '*'»."],
        ["E202", "Sentencia sin ';'", "ELIMINAR DE p DONDE precio < 5\nSELECCIONAR ...",
         "«se esperaba ';' al final de la sentencia»; la siguiente sentencia sí se analiza."],
        ["E203", "Sentencia no reconocida", "MOSTRAR productos;", "Indica las seis palabras con que puede iniciar una sentencia."],
        ["E204", "Falta un valor literal", "DONDE precio >;", "«se esperaba un valor (número, cadena, VERDADERO, FALSO o NULO)»."],
    ], anchos=[0.55, 1.55, 2.0, 2.35], mono=(0, 2), tam=8.5, titulo="Casos de uso del análisis sintáctico.")
    if E >= 4:
        casos_analizador("sintactico")
    titulo4("Programa de prueba ejemplos/errores/03_sintacticos.docql")
    codigo(numerar(ERR_SIN), tam=7.2)
    r_sin = compilar(ERR_SIN)
    codigo(r_sin.reporte_errores(), tam=7.2)
    if E == 2:
        parrafo("Cada error se apiló con su posición y el analizador se sincronizó en el siguiente `;`; la "
                "sentencia de la línea 11 se analizó correctamente aunque la anterior no tenía `;`.", tam=10.5)
        tabla_pila(r_sin.estado_pila, "Estado real de la pila de errores del programa de errores sintácticos.")
    figura_ide(os.path.join(CAPT, "ide_derivacion.png"), "Pestaña Derivación del IDE con el árbol de derivación del programa.")

# ---------------------------------------------------------------- 5.11 semántico
if E >= 3:
    titulo2("5.11 Análisis semántico y sus casos de uso")
    parrafo("El analizador semántico (archivo `docql/semantico.py`) recorre las sentencias **en orden**, porque una "
            "colección o un campo deben declararse antes de usarse. Con USAR y CREAR COLECCION **inserta** símbolos "
            "en la tabla; en el resto de las sentencias los **busca** y compara tipos con `tipo_de`. Si una colección "
            "no tiene esquema, acepta cualquier campo y emite solo una advertencia, porque MongoDB admite documentos "
            "flexibles.")
    titulo3("Casos de uso del analizador semántico: qué atrapa y cómo responde")
    tabla(["Código", "Validación", "Ejemplo que la viola", "Respuesta"], [
        ["E301", "Base de datos activa", "SELECCIONAR * DE productos; (sin USAR)", "No analiza la sentencia; pide usar USAR."],
        ["E302", "Colección declarada", "SELECCIONAR * DE clientes;", "«la colección 'clientes' no existe en la base 'tienda'»."],
        ["E303", "Campo existente", "DONDE stock > 5", "«el campo 'stock' no existe en 'productos'»."],
        ["E304", "Tipos compatibles", "precio = \"barato\";  activo > VERDADERO", "Indica el tipo del campo y el del valor u operador."],
        ["E305", "Operaciones seguras", "ELIMINAR DE productos;", "Exige DONDE o la palabra TODO."],
        ["E306", "Función válida para el tipo", "SUMA(nombre) con nombre TEXTO", "SUMA y PROMEDIO requieren NUMERO."],
        ["E307", "Agrupación coherente", "categoria, SUMA(precio) sin AGRUPAR POR", "Todo campo simple debe estar en AGRUPAR POR."],
        ["E308", "Límite válido", "LIMITE 0;  LIMITE -3;  LIMITE 2.5;", "LIMITE debe ser entero mayor que cero."],
        ["E309", "Declaraciones duplicadas", "CREAR COLECCION v (total NUMERO, total NUMERO);", "Colección, campo, clave, alias o asignación repetidos."],
        ["E310", "Rango de ENTRE", "precio ENTRE 50 Y 10", "«rango de ENTRE invertido»."],
        ["W301", "Colección sin esquema", "CREAR COLECCION logs;", "Advertencia: no se validan sus campos (sí se traduce)."],
        ["W302", "Colección no declarada en INSERTAR", "INSERTAR EN eventos ...", "Advertencia: MongoDB la creará sin esquema."],
        ["W303", "Operación masiva intencional", "ELIMINAR DE productos TODO;", "Advertencia: afectará a todos los documentos."],
    ], anchos=[0.55, 1.45, 2.25, 2.2], mono=(0,), tam=8.3, titulo="Casos de uso del análisis semántico.")
    if E >= 4:
        casos_analizador("semantico")
    titulo4("Programa de prueba ejemplos/errores/04_semanticos.docql")
    codigo(numerar(ERR_SEM), tam=6.8)
    codigo(compilar(ERR_SEM).reporte_errores(), tam=6.8)
    titulo3("Programa con errores de varias fases y estado de la pila")
    parrafo("Este programa reproduce el ejemplo de la propuesta. La primera línea declara la colección para que el "
            "resto conserve los mismos números de línea:")
    codigo(numerar(ERR_VARIOS), tam=7.5)
    filas = []
    n = len(R_VARIOS.estado_pila)
    for i, e in enumerate(R_VARIOS.estado_pila):
        filas.append(["CIMA →" if i == 0 else ("BASE →" if i == n - 1 else ""), e.codigo, e.fase, f"{e.linea}:{e.columna}", e.mensaje])
    tabla(["Posición", "Código", "Fase", "Línea:Col", "Mensaje"], filas, anchos=[0.75, 0.6, 0.9, 0.75, 3.45],
          tam=8.5, resaltar=lambda k, f: "FBE4D5" if k == 0 else None, titulo="Estado final real de la pila de errores.")
    parrafo("Orden en que se apilaron: el analizador léxico registró E101 (línea 5); el sintáctico, E201 (línea 2) y se "
            "sincronizó en `;`; el semántico, E303 (línea 3) y E305 (línea 4). Como la pila no está vacía, no se "
            "generaron cuádruplos ni comandos y se mostraron los 4 errores ordenados por línea.", tam=10.5)
    figura(os.path.join(DIAG, "pila_errores.png"), "Pila de errores del programa anterior.", ancho=2.4)
    figura_ide(os.path.join(CAPT, "ide_pila.png"), "Pestaña Pila de errores del IDE (doble clic en un error lleva a su línea).")
    if E >= 5:
        figura(os.path.join(DIAG, "flujo.png"), "Flujo del procesamiento y decisión con la pila de errores.", ancho=3.0)

# ---------------------------------------------------------------- 5.12 intermedio
if E >= 5:
    titulo2("5.12 Código intermedio: cuádruplos")
    parrafo("Cada sentencia validada se traduce a cuádruplos (operador, argumento 1, argumento 2, resultado). Los "
            "temporales t1, t2… guardan condiciones parciales; r1, r2… resultados intermedios de la consulta; "
            "d1, d2… documentos; e1… esquemas y s1… conjuntos de asignaciones.")
    tabla(["Operador", "Arg 1", "Arg 2", "Resultado", "Significado"], [
        ["USAR", "base", "—", "—", "Selecciona la base"],
        ["CAMPO", "campo", "tipo", "e", "Agrega un campo al esquema e"],
        ["CREATE", "colección", "e | —", "—", "Crea la colección"],
        ["PAR", "campo", "valor", "d", "Agrega campo:valor al documento d"],
        ["INSERT", "colección", "d | [d…]", "—", "Inserta documentos"],
        ["CMP_EQ … CMP_LE", "campo", "valor", "t", "Comparación =, !=, >, >=, <, <="],
        ["CMP_IN / CMP_BETWEEN", "campo", "[lista] / [a, b]", "t", "EN / ENTRE"],
        ["CMP_LIKE / CMP_EXISTS", "campo", "\"patrón\" / —", "t", "PARECIDO / EXISTE"],
        ["AND / OR / NOT", "t1", "t2 / —", "t", "Operadores lógicos"],
        ["FIND / AGGR", "colección", "t | —", "r", "Inicia consulta simple / con agregación"],
        ["GROUP", "r", "[campos] | —", "r'", "Agrupa"],
        ["SUM AVG MAX MIN COUNT", "r", "campo | *", "alias", "Función de agregación"],
        ["PROJ / SORT / LIMIT", "r", "campos / campo dir / n", "r'", "Proyección, orden y límite"],
        ["SET", "campo", "valor", "s", "Asignación de ACTUALIZAR"],
        ["UPDATE / DELETE", "colección", "t | TODO", "s / —", "Actualiza / elimina"],
    ], anchos=[1.55, 0.85, 1.25, 0.75, 2.05], mono=(0,), tam=8.3, titulo="Operadores del código intermedio.")
    filas = [list(q.fila()) for q in R_TIENDA.cuadruplos]
    tabla(["#", "Operador", "Arg 1", "Arg 2", "Resultado"], filas, anchos=[0.4, 1.2, 1.4, 2.0, 1.0], mono=(1, 2, 3, 4),
          centrar=(0,), tam=8.5, titulo="Cuádruplos reales del programa ejemplos/01_tienda.docql.")
    parrafo("El generador recorre la lista: las comparaciones y AND/OR/NOT se combinan en el documento de filtro "
            "(`{ $and: [...] }`) y FIND, PROJ, SORT y LIMIT se encadenan como `find(filtro, proyección).sort().limit()`. "
            "Para una consulta con agregación los cuádruplos son:", tam=10.5)
    r = compilar("USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO);\n"
                 "SELECCIONAR categoria, SUMA(precio) ALIAS total DE productos AGRUPAR POR categoria ORDENAR POR total DESC;")
    codigo("SELECCIONAR categoria, SUMA(precio) ALIAS total DE productos AGRUPAR POR categoria ORDENAR POR total DESC;\n\n"
           + "\n".join(str(q) for q in r.cuadruplos if q.sentencia == 2) + "\n\n=> " + r.comandos[-1][2], tam=8)
    figura_ide(os.path.join(CAPT, "ide_cuadruplos.png"), "Pestaña Cuádruplos del IDE.")

    # ---------------------------------------------------------------- 5.13 generador
    titulo2("5.13 Generación de comandos MongoDB")
    tabla(["Operador DOCQL", "Operador MongoDB"], [
        ["=  /  !=", "igualdad implícita { campo: v }  /  $ne"],
        [">  >=  <  <=", "$gt  $gte  $lt  $lte"],
        ["EN [a, b]", "$in"], ["ENTRE a Y b", "$gte y $lte combinados"], ["PARECIDO \"txt\"", "$regex"],
        ["EXISTE", "$exists: true"], ["Y  /  O  /  NO", "$and  /  $or  /  $nor"],
        ["SUMA PROMEDIO MAXIMO MINIMO CONTAR", "$sum  $avg  $max  $min  $sum: 1"],
        ["TEXTO NUMERO BOOLEANO FECHA", "bsonType string, number, bool, date (FECHA → ISODate)"],
    ], anchos=[2.6, 3.85], mono=(0, 1), tam=8.5, titulo="Correspondencia de operadores y tipos.")
    titulo3("Ejemplos de traducción (salida real)")
    codigo(numerar(EJ_ACT), tam=7.5)
    codigo(R_ACT.traduccion(), tam=7.2)
    titulo4("Campos anidados, fechas, PARECIDO, EN y EXISTE (ejemplos/04_clientes.docql)")
    codigo(numerar(EJ_CLI), tam=7.2)
    codigo("\n\n".join(c for _, _, c in R_CLI.comandos[3:]), tam=7.2)
    titulo3("Errores de traducción")
    parrafo("La única fase que puede fallar después del análisis semántico es la traducción: si PARECIDO se aplica a un "
            "campo que no es TEXTO (E401) o si el patrón no es una expresión regular válida (E402).")
    codigo(numerar(ERR_TRA) + "\n\n" + compilar(ERR_TRA).reporte_errores(), tam=7.2)
    titulo3("Ejecución en un servidor MongoDB real")
    parrafo("Además del motor en memoria, el programa se ejecuta en un **servidor MongoDB real**: el módulo "
            "`docql/mongo.py` toma el script de `mongosh` que produce el generador (el mismo de *Exportar .js*) y "
            "lo ejecuta con el shell oficial (`mongosh <URI> --file script.js`). Así se crean de verdad la base de "
            "datos, las colecciones con su validador `$jsonSchema` y los documentos. En el IDE se usa el botón "
            "**🍃 MongoDB (F7)** (menú MongoDB: ejecutar, probar conexión y configurar la dirección del servidor); "
            "en la consola de comandos, la opción `--mongo [URI]`.")
    vinetas([
        "Antes de cada sentencia el script imprime «> línea N: comando», de modo que la salida del servidor queda "
        "asociada a la sentencia DOCQL que la produjo.",
        "Cada sentencia se protege con `try/catch`: si MongoDB rechaza una, se muestra «ERROR de MongoDB» y las "
        "demás continúan.",
        "`CREAR COLECCION` comprueba si la colección ya existe para que el programa pueda ejecutarse más de una vez.",
    ])
    EVID = os.path.join(RAIZ, "docs", "mongodb")
    if os.path.exists(os.path.join(EVID, "resumen.json")):
        import json as _json
        res = _json.load(open(os.path.join(EVID, "resumen.json"), encoding="utf-8"))
        parrafo(f"**Pruebas con servidor real.** Los cinco programas de ejemplo se ejecutaron en **MongoDB "
                f"{res['servidor']}** (instalado localmente, `mongodb://localhost:27017`) partiendo de bases vacías "
                "antes de cada uno (`herramientas/probar_mongo.py`):")
        tabla(["Programa", "Sentencias", "Errores de MongoDB"],
              [[k, v["sentencias"], v["errores_mongodb"]] for k, v in res["ejemplos"].items()],
              anchos=[3.0, 1.5, 1.95], mono=(0,), centrar=(1, 2), tam=8.5,
              titulo="Ejecución de los ejemplos en el servidor MongoDB real.")
        filas_est = []
        for ejemplo, bases in res["estado"].items():
            for base, cols in bases.items():
                for col, info in cols.items():
                    filas_est.append([ejemplo, f"{base}.{col}", info["documentos"],
                                      ", ".join(info["validador"]) if info["validador"] else "(sin esquema)"])
        tabla(["Programa", "Base.colección creada", "Documentos", "Campos del validador $jsonSchema"], filas_est,
              anchos=[1.9, 1.4, 0.85, 2.3], mono=(0, 1), centrar=(2,), tam=8.3,
              titulo="Lo que quedó en el servidor después de cada programa (getCollectionInfos() y countDocuments()).")
        parrafo("Salida real de `mongosh` para el ejemplo principal (01_tienda.docql):", tam=10.5)
        codigo(open(os.path.join(EVID, "01_tienda.txt"), encoding="utf-8").read(), tam=7.2)
        parrafo("Salida real de las consultas con agregación (02_agrupacion.docql, a partir de la línea 14):", tam=10.5)
        texto = open(os.path.join(EVID, "02_agrupacion.txt"), encoding="utf-8").read()
        codigo(texto[texto.index("> línea 14"):], tam=7.2)
        valid = open(os.path.join(EVID, "validacion.txt"), encoding="utf-8").read().strip()
        parrafo("El **validador** que DOCQL genera con `CREAR COLECCION` también actúa en el servidor: al intentar "
                "insertar directamente en `mongosh` un documento con tipos incorrectos (`nombre: 1, precio: \"x\"`) "
                f"MongoDB lo rechaza: «{valid[:160]}».", tam=10.5)
    titulo4("Consultar datos que ya están en el servidor")
    parrafo("Un programa puede solo **consultar** (o insertar, actualizar y borrar) colecciones creadas antes, sin "
            "volver a escribir `CREAR COLECCION`. Al presionar F7, DOCQL primero lee del servidor las bases y "
            "colecciones existentes con su esquema `$jsonSchema` (`mongo.leer_catalogo()`) y las registra en la "
            "**tabla de símbolos** como declaraciones del servidor; después el análisis semántico valida el programa "
            "contra ellas (colección y campos existentes, tipos) y la consulta se ejecuta en MongoDB. El resultado "
            "aparece en la pestaña **Resultados** y en la consola.")
    if os.path.exists(os.path.join(EVID, "consulta_separada.txt")):
        codigo(leer("ejemplos", "mongodb", "01_insertar_alumnos.docql").strip() + "\n\n" +
               leer("ejemplos", "mongodb", "02_consultar_alumnos.docql").strip(), tam=7.2)
        parrafo("Sin el catálogo del servidor, el segundo programa produciría E302 (colección no declarada). Con "
                "el catálogo, la tabla de símbolos queda así (las declaraciones vienen del servidor) y MongoDB "
                "regresa (salida real):", tam=10.5)
        codigo(open(os.path.join(EVID, "consulta_separada_simbolos.txt"), encoding="utf-8").read().split("3) ")[-1]
               .strip(), tam=7.2)
        codigo(open(os.path.join(EVID, "consulta_separada.txt"), encoding="utf-8").read().strip(), tam=7.2)
    figura_ide(os.path.join(CAPT, "ide_mongodb.png"), "Consulta ejecutada en el servidor MongoDB real desde el IDE "
               "(F7): la pestaña Resultados muestra los documentos que regresa MongoDB.")
    titulo4("Script generado (Exportar .js)")
    codigo(R_TIENDA.script_mongosh(), tam=7.2)

    # ---------------------------------------------------------------- 5.14 motor
    titulo2("5.14 Motor de ejecución en memoria")
    parrafo("Para demostrar el caso de uso CU-07 sin instalar MongoDB se implementó un **motor en memoria** "
            "(`docql/motor.py`) que **interpreta los cuádruplos** directamente: cada colección es una lista de "
            "documentos y cada temporal de condición se convierte en un predicado. Simula `find`, `sort`, `limit`, "
            "`aggregate` con `$group`, `updateMany` y `deleteMany`, con el mismo formato de salida que `mongosh`.")
    salida = MotorMemoria().ejecutar(R_AGR.cuadruplos)
    codigo("\n".join(f"> sentencia {i + 1} (línea {l})\n{s}\n" for i, l, s in salida if i >= 3), tam=7.5)
    figura_ide(os.path.join(CAPT, "ide_resultados.png"), "Pestaña Resultados del IDE (F6: traducir y ejecutar).")

# ---------------------------------------------------------------- 5.15 IDE
if E >= 6:
    titulo2("5.15 Interfaz de usuario")
    parrafo("La interfaz gráfica (`docql_ide.py`, o `DOCQL.exe`) reúne en una sola ventana el editor del programa, "
            "las pestañas de cada fase, la **tabla de símbolos** y una **consola** en la parte inferior donde se "
            "muestran los errores del análisis o el resultado de las consultas. El menú **Información** despliega "
            "la portada del proyecto, este documento técnico y el manual de usuario.")
    figura_ide(os.path.join(CAPT, "ide_principal.png"), "Ventana principal: editor, pestañas, consola con el "
               "resultado de la consulta y botón «Información».")
    tabla(["Elemento", "Función"], [
        ["Menú Archivo", "Nuevo; **Abrir archivo (.docql / .txt)** para modificarlo en el editor; **Cargar archivo de "
                         "texto y analizar** (lo abre, lo analiza y lo ejecuta); Guardar / Guardar como (.docql o "
                         ".txt); Ejemplos; Exportar script para mongosh."],
        ["Editor", "Programa fuente con números de línea, resaltado de sintaxis hecho con el propio analizador léxico "
                   "y marcas en rojo en las líneas con error."],
        ["Barra de botones", "Abrir, Guardar, Traducir (F5), Traducir y ejecutar (F6), Exportar .js, **Tabla de "
                             "símbolos** y la lista desplegable **ⓘ Información**."],
        ["Pestañas", "Traducción, Tokens, Derivación, AST, Símbolos, Cuádruplos, Pila de errores, Resultados y AFD."],
        ["Consola", "Registra cada análisis con la hora y el archivo, el resumen por fase y, según el caso, los errores "
                    "(rojo), las advertencias (amarillo), los comandos traducidos o el **resultado de cada consulta** "
                    "(verde)."],
        ["Menú Ver", "Tabla de símbolos, Pila de errores, Limpiar consola, Palabras reservadas y Catálogo de errores."],
        ["Información ▾", "Lista desplegable con **Portada del proyecto**, **Documento técnico (PDF)** y **Help — "
                          "Manual de usuario** (F1)."],
    ], anchos=[1.5, 4.95], tam=8.5, titulo="Elementos de la interfaz.")
    titulo3("Consola: errores y resultado de la consulta")
    figura_ide(os.path.join(CAPT, "ide_pila.png"), "Programa con errores de tres fases: la consola los lista con "
               "su código, línea y columna, y la pestaña Pila de errores muestra la pila.")
    figura_ide(os.path.join(CAPT, "ide_resultados.png"), "Resultado de las consultas de 02_agrupacion.docql en la "
               "consola (F6).")
    titulo3("Tabla de símbolos")
    figura_ide(os.path.join(CAPT, "ide_simbolos.png"), "Tabla de símbolos: declaraciones, identificadores con su rol "
               "y palabras reservadas con su ID.")
    titulo3("Menú Información")
    figura_ide(os.path.join(CAPT, "info_menu.png"), "Lista desplegable del botón Información.")
    figura(os.path.join(CAPT, "info_portada.png"), "Portada del proyecto: logos del TecNM y del ITC, materia, "
           "docente y equipo.", ancho=5.4)
    figura(os.path.join(CAPT, "info_pdf.png"), "Documento técnico dentro del programa (página, zoom, descarga y "
           "visor externo).", ancho=5.4)
    figura(os.path.join(CAPT, "info_help.png"), "Help: manual de usuario dentro del programa.", ancho=5.4)
    titulo3("Uso desde la consola de comandos")
    tabla(["Comando", "Resultado"], [
        ["py docql.py ejemplos/01_tienda.docql", "Traducción y resumen"],
        ["py docql.py ARCHIVO --todo", "Tokens, árbol de derivación, AST, tabla de símbolos, cuádruplos, pila, traducción y ejecución"],
        ["py docql.py ARCHIVO --tokens | --derivacion | --arbol | --simbolos | --cuadruplos | --pila", "Solo el reporte indicado"],
        ["py docql.py ARCHIVO --ejecutar", "Ejecuta en el motor en memoria"],
        ["py docql.py ARCHIVO --script salida.js", "Script para mongosh"],
        ["py docql.py --traza SELECCIONAR selecto 12.5", "Recorrido del AFD para cada lexema"],
        ["py -m unittest -v", f"Ejecuta las {N_PRUEBAS} pruebas automáticas"],
    ], anchos=[3.4, 3.05], mono=(0,), tam=8.5, titulo="Uso desde la consola.")

# ---------------------------------------------------------------- 5.16 casos de uso
titulo2("5.16 Casos de uso del sistema")
figura(os.path.join(DIAG, "casos_uso.png"), "Diagrama de casos de uso del sistema DOCQL.", ancho=5.0)
tabla(["ID", "Caso de uso", "Actor", "Descripción"], [
    ["CU-01", "Escribir o cargar programa", "Usuario", "Escribe sentencias en el editor o abre un archivo .docql."],
    ["CU-02", "Ver tokens", "Usuario", "Consulta lexema, token, categoría, línea, columna y estado del AFD."],
    ["CU-03", "Validar estructura", "Usuario", "Obtiene el árbol de derivación/AST o el error con el token esperado."],
    ["CU-04", "Validar significado", "Usuario", "Revisa colecciones, campos y tipos; consulta la tabla de símbolos."],
    ["CU-05", "Ver código intermedio", "Usuario", "Muestra los cuádruplos de cada sentencia."],
    ["CU-06", "Generar comando MongoDB", "Usuario", "Obtiene los comandos equivalentes listos para copiar o exportar."],
    ["CU-07", "Ejecutar", "Usuario, Servidor MongoDB", "Ejecuta en el motor en memoria (F6) o en el servidor MongoDB real (F7) y muestra los documentos."],
    ["CU-08", "Consultar pila de errores", "Usuario", "Revisa errores y advertencias con su línea; navega hasta ellos."],
    ["CU-09", "Recorrer el AFD", "Usuario", "Escribe un lexema y observa paso a paso los estados del autómata."],
    *([["CU-10", "Consultar información", "Usuario", "Abre la portada, el documento técnico en PDF (y lo descarga) "
                                                   "o el manual de usuario desde la lista desplegable Información."]]
      if FINAL else []),
], anchos=[0.6, 1.6, 1.3, 2.95], mono=(0,), tam=8.5, titulo="Casos de uso del sistema.")
tabla(["Elemento", "Descripción (CU-06 Generar comando MongoDB)"], [
    ["Actor principal", "Usuario (estudiante o desarrollador que conoce SQL)."],
    ["Precondición", "Existe un programa DOCQL en el editor."],
    ["Flujo principal", "1. El usuario pulsa Traducir (F5). 2. El sistema ejecuta los análisis léxico, sintáctico y "
                        "semántico (CU-02, CU-03, CU-04). 3. Genera los cuádruplos (CU-05). 4. Traduce cada cuádruplo "
                        "a MongoDB. 5. Muestra los comandos y «Sentencias traducidas: n | Errores: 0»."],
    ["Flujo alterno", "2a. Si la pila de errores no queda vacía, no traduce y muestra la pila (CU-08)."],
    ["Postcondición", "Los comandos quedan disponibles para copiarse, exportarse o ejecutarse (CU-07)."],
], anchos=[1.4, 5.05], titulo="Caso de uso detallado CU-06.")

# ---------------------------------------------------------------- 5.17 pruebas
titulo2("5.17 Pruebas")
parrafo(f"Esta versión incluye **{N_PRUEBAS} pruebas automáticas** (`tests/test_docql.py`) que se ejecutan con "
        f"`py -m unittest {'-v' if FINAL else ' '.join('tests.test_docql.' + g for g, et_, _, _ in PRUEBAS if et_ <= E)}`. "
        f"Todas pasan en la versión {VERSION}.")
tabla(["Grupo", "Pruebas", "Qué verifica"], [[g, str(n), q] for g, et, n, q in PRUEBAS if et <= E],
      anchos=[1.3, 0.7, 4.45], mono=(0,), centrar=(1,), tam=8.5, titulo="Pruebas automáticas.")
_ignorar = [
    ["TestAutomata", "5", "Palabras reservadas reconocidas por estados, prefijos como identificadores, mayúsculas y acentos, números."],
    ["TestLexico", "7", "Tokens, operadores, delimitadores, comentarios, valores, posiciones, E101–E105 y recuperación."],
    ["TestSintactico", "10", "Programa válido, E201–E204, modo pánico, ENTRE con su Y, precedencia NO > Y > O, árbol de derivación."],
    ["TestSemantico", "11", "E301–E310, W301 y W303, contenido de la tabla de símbolos."],
    ["TestPila", "2", "Operaciones de la pila y reproducción exacta del ejemplo de la propuesta."],
    ["TestTraduccion", "6", "Cuádruplos de la consulta, find, aggregate, operadores, E401 y script mongosh."],
    ["TestMotor", "2", "Resultados de consultas, agregaciones, actualizaciones y borrados en memoria."],
    ["TestEjemplos", "2", "Todos los ejemplos correctos traducen sin errores y los de errores los reportan."],
]
EJEMPLOS = [
    (1, "01_tienda.docql", "4 sentencias traducidas, 0 errores (ejemplo principal de la propuesta)"),
    (5, "02_agrupacion.docql", "6 traducidas: insertMany y tres agregaciones"),
    (5, "03_actualizar_eliminar.docql", "8 traducidas, 1 advertencia (W303 por TODO)"),
    (5, "04_clientes.docql", "6 traducidas: minúsculas con acentos, FECHA, campos anidados, PARECIDO, EN, EXISTE"),
    (3, "05_sin_esquema.docql", "6 traducidas, 2 advertencias (W301, W302)"),
    (3, "errores/01_varios_errores.docql", "4 errores de tres fases (ejemplo de la pila de la propuesta)"),
    (1, "errores/02_lexicos.docql", "5 errores léxicos" + ("" if E == 1 else " (y 5 sintácticos en cascada)")),
    (2, "errores/03_sintacticos.docql", "7 errores sintácticos"),
    (3, "errores/04_semanticos.docql", "14 errores semánticos"),
    (5, "errores/05_traduccion.docql", "2 errores de traducción"),
    (1, "01_tienda.docql (análisis léxico)", f"Programa sin errores léxicos: {len(R_TIENDA.tokens) - 1} tokens"),
    (2, "01_tienda.docql … 05_sin_esquema.docql (análisis sintáctico)", "Todos los programas correctos se analizan sin errores sintácticos"),
]
EJEMPLOS = [e for e in EJEMPLOS if not (FINAL and "(análisis" in e[1])]
if E < 5:
    EJEMPLOS = [e for e in EJEMPLOS if e[1] != "01_tienda.docql"]
    if E >= 2:
        EJEMPLOS = [e for e in EJEMPLOS if "(análisis léxico)" not in e[1]]
tabla(["Programa", "Resultado"], [list(e[1:]) for e in EJEMPLOS if e[0] <= E],
      anchos=[2.4, 4.05], mono=(0,), tam=8.5, titulo="Programas de prueba de esta versión.")

# ---------------------------------------------------------------- 5.18 cronograma
titulo2("5.18 Cronograma")
parrafo("El proyecto se desarrolla del **jueves 12 de noviembre** (aceptación de la propuesta) al **martes 1 de "
        "diciembre de 2026** (entrega final), con entregas parciales de la memoria en cada avance. El 21 de noviembre "
        "la entrega final se había movido al 3 de diciembre; el 26 de noviembre se fijó para el martes 1 de diciembre "
        f"y el cronograma se ajustó. La línea roja marca el corte de esta versión ({fecha_larga(CORTE)}).")
figura(os.path.join(DIAG, f"cronograma_etapa{E}.png"), "Cronograma del proyecto (diagrama de Gantt).")


def _estado_act(ini, fin):
    return "Completado" if fin <= CORTE else ("En curso" if ini <= CORTE else "Pendiente")


DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


def _f(d):
    return f"{DIAS[d.weekday()]} {d.day}"


tabla(["#", "Actividad", "Inicio", "Fin", "Estado"],
      [[i, a, _f(ini), _f(fin), _estado_act(ini, fin)] for i, (a, ini, fin, _) in enumerate(ACTIVIDADES, 1)],
      anchos=[0.35, 3.6, 0.75, 0.75, 1.0], centrar=(0, 2, 3, 4), tam=8.5,
      resaltar=lambda k, f: "E2EFDA" if f[4] == "Completado" else ("DEEAF6" if f[4] == "En curso" else None),
      titulo="Actividades del cronograma y su estado al corte de esta versión.")
tabla(["Entrega", "Fecha", "Contenido de la memoria"], [
    ["Avance 1", "jue 19-nov", "Gramática, alfabeto, símbolos, BNF, subconjunto, diagramas sintácticos, autómatas, "
                               "tabla de símbolos, pila de errores, arquitectura del scanner, análisis léxico y "
                               "análisis sintáctico con sus casos de uso (primera revisión en cubículo)."],
    ["Avance 2", "mar 24-nov", "+ análisis semántico, tabla de símbolos completa y casos de uso semánticos."],
    ["Avance 3", "jue 26-nov", "+ IDs en la tabla de símbolos, conexión con el léxico y el sintáctico, casos de "
                               "uso de los tres analizadores con captura de errores."],
    ["Final", "mar 1-dic", "+ código intermedio, comandos MongoDB, motor en memoria, interfaz con consola y tabla de "
                           "símbolos, menú Información (portada, PDF técnico, Help), manual de usuario y ejecutable."],
], anchos=[0.9, 1.0, 4.55], tam=8.5, resaltar=lambda k, f: "FFF2CC" if f[0] == (NOMBRE_ETAPA if not FINAL else "Final") else None,
      titulo="Entregas parciales de la memoria.")
tabla(["Área", "Responsabilidad"], [
    ["Especificación y analizador léxico", "Tabla de tokens, expresiones regulares, autómatas y errores léxicos."],
    ["Analizador sintáctico", "Funciones del descendente recursivo, recuperación de errores y mensajes de token esperado."],
    ["Análisis semántico y tabla de símbolos", "Tabla de símbolos, validaciones de significado y pila de errores."],
    ["Código intermedio, generador y pruebas", "Cuádruplos, generación de comandos, casos de prueba y evidencias."],
    ["Bitácora del proyecto", "Registro diario de avances, cambios, mejoras, incidencias y sesiones con el docente."],
], anchos=[2.4, 4.05], titulo="Áreas de trabajo del equipo (revisión cruzada entre todos).")

# ============================================================================ 6. BITÁCORA
seccion(6, "BITÁCORA DE INCIDENCIAS")
parrafo("La bitácora es la **memoria del proyecto**: registra día a día los avances, los cambios, las mejoras, las "
        "incidencias y su solución, así como las sesiones con el docente. Se llena conforme avanza el proyecto.")
tabla(["Dato", "Valor"], [
    ["Proyecto", "DOCQL — lenguaje de consultas en español traducido a MongoDB"],
    ["Responsable del registro", "Bautista Rojas Víctor Benjamín (revisión: todo el equipo)"],
    ["Responsable de las incidencias", "Hernández Luna Diego Leonardo"],
    ["Versión actual", f"DOCQL {VERSION} — {NOMBRE_ETAPA} ({fecha_larga(CORTE)})"],
], anchos=[2.0, 4.45], titulo="Datos de la bitácora.")
titulo3("Registro de avances")
tabla(["Fecha", "Avance / actividad", "Cambios y mejoras", "Incidencias"],
      [[fecha_corta(d), av, cm, inc] for d, av, cm, inc in BITACORA if d <= CORTE],
      anchos=[0.85, 2.3, 2.0, 1.3], tam=8.3, titulo="Bitácora de avances.")
titulo3("Incidencias registradas y solución")
parrafo("**Responsable de las incidencias:** Hernández Luna Diego Leonardo.", tam=10.5)
tabla(["#", "Fecha", "Incidencia", "Causa", "Solución"],
      [[n, f"{d.day:02d}-nov", inc, causa, sol] for n, d, inc, causa, sol in INCIDENCIAS if d <= CORTE],
      anchos=[0.3, 0.55, 1.85, 1.75, 2.0], centrar=(0,), tam=8, titulo="Incidencias y su solución (a cargo de Hernández Luna Diego Leonardo).")
titulo3("Sesiones con el docente")
tabla(["Fecha", "Medio", "Elementos presentados", "Indicaciones / acuerdos"],
      [[fecha_corta(d), m, el, ind] for d, m, el, ind in SESIONES if d <= CORTE],
      anchos=[1.2, 1.0, 1.45, 2.8], tam=8.3, titulo="Registro de sesiones con el docente.")

# ============================================================================ 7. OBSERVACIONES
seccion(7, "OBSERVACIONES", salto=False)
OBS = [
    (1, "DOCQL emana de una gramática **regular (tipo 3)** en el nivel léxico y de una gramática **libre de contexto "
        "(tipo 2)** en el nivel sintáctico; las restricciones dependientes del contexto se resolverán con la tabla de "
        "símbolos en el análisis semántico."),
    (1, f"El analizador léxico es un **AFD de {afd.total_estados()} estados** que reconoce carácter por carácter las "
        "palabras reservadas, los identificadores y los números; ninguna parte del código compara un lexema completo "
        "contra una lista de palabras."),
    (1, "La gramática se transformó a **LL(1)** (sin recursión izquierda y factorizada), lo que permite un analizador "
        "descendente recursivo sin retroceso; la precedencia NO > Y > O la fija la propia gramática."),
    (1, "Las estructuras base (tabla de símbolos por ámbitos y pila de errores) quedaron definidas desde el análisis "
        "léxico y ya registran los errores E1xx con línea y columna."),
    (2, "El analizador sintáctico construye el árbol de derivación y el AST, y gracias al modo pánico reporta todos "
        "los errores sintácticos de un programa en una sola ejecución."),
    (3, "La **pila de errores** permite reportar en una sola ejecución errores de todas las fases; el ejemplo de la "
        "propuesta se reproduce exactamente (E305, E303, E201, E101)."),
    (4, "La tabla de símbolos está **conectada con las tres fases**: las palabras reservadas tienen ID (1–38), "
        "el léxico asigna el ID a cada token e inserta los identificadores, el sintáctico registra su rol y el "
        "semántico conserva ese ID en las declaraciones."),
    (5, "El generador trabaja **solo con los cuádruplos**, por lo que podría producir otro destino (por ejemplo SQL) "
        "sin cambiar los analizadores; el motor en memoria también los interpreta directamente."),
    (5, "Las agregaciones (la parte más arriesgada según la propuesta) quedaron implementadas, junto con EN, ENTRE, "
        "PARECIDO, EXISTE, campos anidados, FECHA y paréntesis."),
    (6, "La interfaz permite cargar o modificar archivos de texto, ver la tabla de símbolos y leer en una **consola** "
        "los errores o el resultado de las consultas; el menú **Información** reúne la portada, este documento "
        "técnico (con descarga) y el manual de usuario."),
    (6, "Los programas se ejecutaron en un **servidor MongoDB real**: los cinco ejemplos crean sus bases, colecciones "
        "(con validador $jsonSchema) y documentos sin errores, y el validador generado rechaza documentos con tipos "
        "incorrectos. Con el catálogo del servidor también se consultan colecciones creadas antes y el resultado "
        "regresa al IDE."),
]
SIGUIENTE = {
    2: "Siguiente avance (martes 24-nov): analizador semántico, tabla de símbolos completa y casos de uso semánticos.",
    3: "Siguiente avance (jueves 26-nov): IDs en la tabla de símbolos, conexión con el léxico y el sintáctico y casos "
       "de uso de los tres analizadores.",
    4: "Entrega final (martes 1-dic): código intermedio (cuádruplos), generador de comandos MongoDB, motor en memoria, "
       "interfaz con consola y menú Información, manual de usuario y ejecutable.",
    6: "Pendiente: registrar en la bitácora las observaciones del docente en la entrega final.",
}
vinetas([t for et, t in OBS if et <= E] + [SIGUIENTE[E]], simbolo="➢")

# ============================================================================ 8. ANEXOS
seccion(8, "ANEXOS")
titulo2("Anexo A. Manual de uso")
if FINAL:
    parrafo("El manual de usuario completo (con capturas) está en `docs/Manual_Usuario_DOCQL.pdf` y se "
            "abre desde el programa en **Información → Help** (o con F1). El código fuente está en el "
            "repositorio de GitHub y la demostración completa en el video:", tam=10.5)
    nota_enlaces()
    parrafo("Resumen:", tam=10.5)
    codigo("""EJECUTABLE (sin instalar nada)
    Ejecutable\\DOCQL.exe                 doble clic

CON PYTHON 3.10 O SUPERIOR (en Windows usar el comando  py )
    py -m pip install -r requirements.txt  (solo para ver PDF e imágenes en Información)
    iniciar_DOCQL.bat                     doble clic, o bien:  py docql_ide.py

IDE GRÁFICO
    py docql_ide.py                       abre el editor con un ejemplo
    py docql_ide.py ejemplos/02_agrupacion.docql
    F5  traducir      F6  traducir y ejecutar en memoria      F1  manual de usuario
    Archivo → Abrir / Cargar archivo de texto y analizar (.docql o .txt)
    Información ▾  Portada · Documento técnico (PDF) · Help

CONSOLA
    py docql.py ejemplos/01_tienda.docql
    py docql.py ejemplos/01_tienda.docql --todo
    py docql.py ejemplos/01_tienda.docql --script tienda.js
    mongosh tienda.js                     (con MongoDB instalado)
    py docql.py ejemplos/01_tienda.docql --mongo      (ejecuta en mongodb://localhost:27017)

MONGODB (servidor real)
    winget install MongoDB.Server         servidor (queda como servicio de Windows)
    winget install MongoDB.Shell          mongosh
    En el IDE: botón «MongoDB (F7)»; menú MongoDB → Probar / Configurar conexión
    py docql.py --traza SELECCIONAR selecto 12.5

PRUEBAS
    py -m unittest -v

REGENERAR DIAGRAMAS Y ESTE DOCUMENTO (opcional)
    py herramientas/generar_diagramas.py
    node herramientas/render.mjs          (requiere npm install @hpcc-js/wasm-graphviz
                                           @resvg/resvg-js railroad-diagrams)
    py -3.11 herramientas/cronograma.py   (requiere matplotlib)
    py herramientas/capturas_ide.py
    py herramientas/generar_documento.py  (requiere python-docx)
    py herramientas/generar_manual.py     (manual de usuario)
    py -m PyInstaller DOCQL.spec          (ejecutable)""", tam=8)

else:
    codigo("""REQUISITO: Python 3.10 o superior (en Windows usar el comando  py ).
No se necesita instalar paquetes.

CONSOLA (en esta versión)
    py docql.py ejemplos/01_tienda.docql --tokens
        tabla de tokens con el estado final del AFD
    py docql.py ejemplos/errores/02_lexicos.docql --tokens
        tokens y errores léxicos
    py docql.py --traza SELECCIONAR selecto 12.5
        recorrido del AFD para cada lexema""" + ("""
    py docql.py ejemplos/01_tienda.docql --derivacion --arbol
        árbol de derivación y AST
    py docql.py ejemplos/errores/03_sintacticos.docql
        errores sintácticos con modo pánico""" if E >= 2 else "") + ("""
    py docql.py ejemplos/02_agrupacion.docql --simbolos
        tabla de símbolos
    py docql.py ejemplos/errores/04_semanticos.docql --pila
        errores semánticos y pila de errores
    py docql.py ejemplos/errores/01_varios_errores.docql --pila
        errores de tres fases (ejemplo de la propuesta)""" if E >= 3 else "") + """

PRUEBAS
    py -m unittest """ + " \\\n        ".join("tests.test_docql." + g for g, et, _, _ in PRUEBAS if et <= E), tam=8)

titulo2("Anexo B. Estados del autómata de palabras reservadas")
parrafo("Cada estado q19–q208 representa el prefijo leído desde q0. Los marcados con ★ son de palabra completa y "
        "aceptan PR_palabra; el resto acepta IDENTIFICADOR. Desde cualquiera de ellos, una letra o dígito que no "
        "continúa el prefijo lleva a q1.", tam=10)
items = [(afd.NUMERO_ESTADO[p_], p_ + (" ★" if p_ in afd.PALABRAS else "")) for p_ in afd.PREFIJOS]
COLS = 4
filas_b = []
alto = (len(items) + COLS - 1) // COLS
for i in range(alto):
    fila_b = []
    for k in range(COLS):
        j = k * alto + i
        fila_b += list(items[j]) if j < len(items) else ["", ""]
    filas_b.append(fila_b)
tabla(["Estado", "Prefijo"] * COLS, filas_b, anchos=[0.55, 1.05] * COLS, mono=tuple(range(8)), tam=7.5,
      titulo="Estados q19–q208 y su prefijo.")

titulo2("Anexo C. Código fuente del analizador léxico")
parrafo("Se incluye completo el analizador léxico y la función de transición del autómata, que son el núcleo de lo "
        "solicitado por el docente. El resto del código está en la carpeta del proyecto.", tam=10)
lex = leer("docql", "lexico.py")
codigo(lex, tam=7)
aut = leer("docql", "automata.py")
inicio = aut.index("# ===================================================================== δ")
fin = aut.index("def es_final")
codigo("# docql/automata.py (fragmento)\n" + aut[aut.index("TRANSICIONES = {"):aut.index("ACEPTACION = {")] +
       aut[inicio:fin], tam=7)

if FINAL:
    titulo2("Anexo D. Programa completo con todas las salidas")
r_todo = compilar("USAR tienda;\nCREAR COLECCION productos (nombre TEXTO, precio NUMERO);\n"
                  "SELECCIONAR nombre DE productos DONDE precio > 100 O NO nombre EXISTE;")
if FINAL:
  codigo("Programa:\n" + numerar(r_todo.fuente) + "\n\nTOKENS\n" + r_todo.reporte_tokens() + "\n\nÁRBOL DE DERIVACIÓN\n" +
       r_todo.reporte_derivacion() + "\n\nAST\n" + r_todo.reporte_arbol() + "\n\nTABLA DE SÍMBOLOS\n" +
       r_todo.reporte_simbolos() + "\n\nCUÁDRUPLOS\n" + r_todo.reporte_cuadruplos() + "\n\n" + r_todo.traduccion(),
       tam=6.8)

# ============================================================================ 9. REFERENCIAS
seccion(9, "REFERENCIAS")
for ref in [
    "Aho, A. V., Lam, M. S., Sethi, R. y Ullman, J. D. (2008). *Compiladores: principios, técnicas y herramientas* "
    "(2.ª ed.). Pearson Educación.",
    "Hopcroft, J. E., Motwani, R. y Ullman, J. D. (2007). *Introducción a la teoría de autómatas, lenguajes y "
    "computación* (3.ª ed.). Pearson Educación.",
    "Louden, K. C. (2004). *Construcción de compiladores: principios y práctica*. Thomson.",
    "MongoDB, Inc. (s. f.). *MongoDB Manual*. https://www.mongodb.com/docs/manual/",
    "MongoDB, Inc. (s. f.). *Schema Validation ($jsonSchema)*. https://www.mongodb.com/docs/manual/core/schema-validation/",
    "Python Software Foundation. (s. f.). *Documentación de Python 3: tkinter y unittest*. https://docs.python.org/3/",
    "Atkins, T. (s. f.). *railroad-diagrams* [Software]. https://github.com/tabatkins/railroad-diagrams",
    "Graphviz. (s. f.). *Graph Visualization Software*. https://graphviz.org/",
]:
    p = doc.add_paragraph()
    for parte in re.split(r"(\*.+?\*)", ref):
        if parte.startswith("*"):
            r = p.add_run(parte[1:-1])
            r.italic = True
        else:
            r = p.add_run(parte)
        r.font.name = FUENTE
        r.font.size = Pt(11)
    pf = p.paragraph_format
    pf.left_indent = Inches(0.4)
    pf.first_line_indent = Inches(-0.4)
    _espaciado(p, despues=6)

# pie de página: "Página X de Y" como párrafo simple (sin cuadro de texto) para que Word lo actualice
pie = doc.sections[0].footer
pie.is_linked_to_previous = False
for el in list(pie._element):
    pie._element.remove(el)
pp = pie.add_paragraph()
pp.alignment = WD_ALIGN_PARAGRAPH.CENTER


def _campo(parrafo, instruccion, valor):
    for tipo, texto in (("begin", None), ("instr", instruccion), ("separate", None), ("texto", valor), ("end", None)):
        r = parrafo.add_run()
        r.font.name = FUENTE
        r.font.size = Pt(10)
        r.bold = True
        if tipo == "instr":
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = f" {instruccion} "
            r._r.append(it)
        elif tipo == "texto":
            r.text = valor
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), tipo)
            r._r.append(fc)


for texto, campo in (("Página ", "PAGE"), (" de ", "NUMPAGES")):
    r = pp.add_run(texto)
    r.font.name = FUENTE
    r.font.size = Pt(10)
    _campo(pp, campo, "1")

doc.core_properties.title = "DOCQL - Memoria del proyecto"
doc.core_properties.subject = "Lenguajes y Autómatas II"
doc.core_properties.author = "Bautista Rojas, Boyzo Rodríguez, Hernández Luna, Zarza Rojas"
doc.save(SALIDA)
print("Documento:", SALIDA, "| figuras:", contadores["fig"], "| tablas:", contadores["tab"])
