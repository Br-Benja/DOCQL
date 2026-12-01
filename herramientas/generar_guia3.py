"""Genera la GUÍA PARA EXPLICAR EL AVANCE 3 (HTML -> PDF con Microsoft Edge).

    py herramientas/generar_guia3.py

Salida: Avances/Avance3_12-26nov/Guia_Exposicion_Avance3.pdf
Las salidas de la demostración se obtienen ejecutando el código del Avance 3.
Usa el mismo estilo (CSS) que la guía del Avance 2 (herramientas/generar_guia.py).
"""

import html
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AV = os.path.join(RAIZ, "Avances", "Avance3_12-26nov")
COD = os.path.join(AV, "codigo")
DIAG = os.path.join(RAIZ, "docs", "diagramas")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# mismo estilo que la guía del Avance 2
_fuente_guia2 = open(os.path.join(RAIZ, "herramientas", "generar_guia.py"), encoding="utf-8").read()
CSS = re.search(r'CSS = """(.*?)"""', _fuente_guia2, re.S).group(1)

sys.path.insert(0, COD)
from docql import compilar  # noqa: E402  (código del Avance 3)
from docql.errores import PilaErrores  # noqa: E402
from docql.lexico import tokenizar  # noqa: E402


def correr(*args, ultimas=None, primeras=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "docql.py", *args], cwd=COD, capture_output=True, text=True,
                       encoding="utf-8", env=env)
    lineas = r.stdout.rstrip("\n").split("\n")
    if primeras:
        lineas = lineas[:primeras]
    if ultimas:
        lineas = lineas[-ultimas:]
    return "\n".join(lineas)


def seccion_salida(texto, inicio, fin=None):
    i = texto.index(inicio)
    j = texto.index(fin, i) if fin else len(texto)
    return texto[i:j].rstrip()


def img(nombre, ancho="100%", pie=""):
    ruta = os.path.join(DIAG, nombre).replace("\\", "/")
    return (f'<figure><img src="file:///{ruta}" style="width:{ancho}"/>'
            + (f"<figcaption>{pie}</figcaption>" if pie else "") + "</figure>")


def pre(texto, clase=""):
    return f'<pre class="{clase}">{html.escape(texto)}</pre>'


def tabla(enc, filas, anchos=None):
    col = "".join(f'<col style="width:{a}">' for a in anchos) if anchos else ""
    h = "".join(f"<th>{c}</th>" for c in enc)
    cuerpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas)
    return f'<table><colgroup>{col}</colgroup><thead><tr>{h}</tr></thead><tbody>{cuerpo}</tbody></table>'


def bloque(titulo, contenido, tipo="decir"):
    return f'<div class="caja {tipo}"><div class="etq">{titulo}</div>{contenido}</div>'


def c(texto):
    return f"<code>{html.escape(texto)}</code>"


# ================================================================ salidas reales (Avance 3)
TOKENS = correr("ejemplos/01_tienda.docql", "--tokens", primeras=14)
SIMB = correr("ejemplos/01_tienda.docql", "--simbolos")
SIMB_PAL = "\n".join(seccion_salida(SIMB, "1) PALABRAS").split("\n")[:10]) + "\n...\n" + \
    "\n".join(seccion_salida(SIMB, "1) PALABRAS", "\n\n2)").split("\n")[-2:])
SIMB_ID = seccion_salida(SIMB, "2) IDENTIFICADORES", "\n\n3)")
SIMB_DEC = seccion_salida(SIMB, "3) DECLARACIONES", "\n\n")
AGR = correr("ejemplos/02_agrupacion.docql", "--simbolos")
AGR_ID = seccion_salida(AGR, "2) IDENTIFICADORES", "\n\n3)")
LEX = correr("ejemplos/errores/02_lexicos.docql", ultimas=12)
SIN = correr("ejemplos/errores/03_sintacticos.docql", "--pila", ultimas=11)
SEM = correr("ejemplos/errores/04_semanticos.docql", ultimas=17)
VARIOS = correr("ejemplos/errores/01_varios_errores.docql", "--pila")
VARIOS = VARIOS[VARIOS.index("Posición"):VARIOS.index("\n\n", VARIOS.index("Posición"))]
TRAZA = correr("--traza", "SELECCIONAR", "selecto")
N_PRUEBAS = re.search(r"Ran (\d+) tests", subprocess.run(
    [sys.executable, "-m", "unittest"], cwd=COD, capture_output=True, text=True, encoding="utf-8",
    env=dict(os.environ, PYTHONIOENCODING="utf-8")).stderr).group(1)

R = compilar(open(os.path.join(COD, "ejemplos", "01_tienda.docql"), encoding="utf-8").read())
PRECIO = R.tabla.identificadores["precio"]

ESQ = "USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO, activo BOOLEANO);\n"
EVIDENCIA = {
    "léxico": [("E101", "SELECCIONAR # DE productos;"), ("E102", 'INSERTAR EN p VALORES { nombre: "abc };'),
               ("E103", "SELECCIONAR * DE p LIMITE 12.3.4;"), ("E104", "SELECCIONAR * DE p DONDE precio ! 5;"),
               ("E105", "SELECCIONAR * DE p DONDE 2precio > 5;")],
    "sintáctico": [("E201", "SELECCIONAR * productos DE DONDE precio > 100;"),
                   ("E202", "ELIMINAR DE productos DONDE precio < 5\nSELECCIONAR * DE productos;"),
                   ("E203", "MOSTRAR productos;"), ("E204", "SELECCIONAR * DE productos DONDE precio >;")],
    "semántico": [("E301", "SELECCIONAR * DE productos;"), ("E302", ESQ + "SELECCIONAR * DE clientes;"),
                  ("E303", ESQ + "SELECCIONAR stock DE productos;"),
                  ("E304", ESQ + 'SELECCIONAR * DE productos DONDE precio = "barato";'),
                  ("E305", ESQ + "ELIMINAR DE productos;"),
                  ("E306", ESQ + "SELECCIONAR SUMA(nombre) ALIAS t DE productos;"),
                  ("E307", ESQ + "SELECCIONAR categoria, SUMA(precio) ALIAS t DE productos;"),
                  ("E308", ESQ + "SELECCIONAR * DE productos LIMITE 0;"),
                  ("E309", ESQ + "CREAR COLECCION productos;"),
                  ("E310", ESQ + "SELECCIONAR * DE productos DONDE precio ENTRE 50 Y 10;")],
}


def evidencia(nombre):
    filas = []
    for codigo, entrada in EVIDENCIA[nombre]:
        if nombre == "léxico":
            pila = PilaErrores()
            tokenizar(entrada, pila)
            errores = pila.ordenados()
        else:
            errores = compilar(entrada).errores
        msg = next(e.mensaje for e in errores if e.codigo == codigo)
        filas.append([f"<b>{codigo}</b>", c(entrada.replace(ESQ, "(esquema) ")), html.escape(msg)])
    return tabla(["Código", "Entrada de prueba", "Mensaje real que captura"], filas, ["10%", "42%", "48%"])


S = []
w = S.append

# ================================================================ portada
w(f'''<div class="portada">
<div class="inst">TECNOLÓGICO NACIONAL DE MÉXICO</div>
<div class="esc">INSTITUTO TECNOLÓGICO DE CELAYA</div>
<div class="mini">Departamento de Ingeniería en Sistemas y Computación</div>
<h1>Guía para explicar el Avance 3</h1>
<div class="sub">Proyecto DOCQL — lenguaje de consultas en español traducido a MongoDB</div>
<p style="text-align:center;margin-top:10px">Avance 3 · del 12 al 26 de noviembre de 2026 · versión 0.3</p>
<table class="datos">
<tr><td><b>Asignatura</b></td><td>Lenguajes y Autómatas II</td></tr>
<tr><td><b>Docente</b></td><td>Ricardo González González</td></tr>
<tr><td><b>Equipo</b></td><td>Bautista Rojas Víctor Benjamín<br>Boyzo Rodríguez Alondra Yaneli<br>Hernández Luna Diego Leonardo<br>Zarza Rojas Javier</td></tr>
<tr><td><b>Material</b></td><td><code>Avance3_Memoria_DOCQL.pdf</code> (60 págs.) y la carpeta <code>codigo</code> del avance ({N_PRUEBAS} pruebas)</td></tr>
</table>
</div>
<h3>Cómo usar esta guía</h3>
<ul>
<li><b>Sección 1</b>: DOCQL en un minuto (actualizado con la tabla de símbolos conectada).</li>
<li><b>Sección 2</b>: <b>lo que pidió el maestro el 24 de noviembre y cómo se atendió</b> — es lo que más se va a revisar.</li>
<li><b>Sección 3</b>: qué contiene el Avance 3 y en qué página del documento está cada cosa.</li>
<li><b>Sección 4</b>: orden sugerido para exponer (≈ 15 minutos).</li>
<li><b>Sección 5</b>: explicación de cada tema con cuadros de colores:
  <span style="background:#EAF1FB;padding:0 4px">qué decir</span>,
  <span style="background:#FFF6D6;padding:0 4px">conceptos clave</span>,
  <span style="background:#E7F3E2;padding:0 4px">qué mostrar</span> y
  <span style="background:#FCE9E1;padding:0 4px">si preguntan…</span></li>
<li><b>Secciones 6 a 8</b>: demostración en vivo con la salida real, preguntas probables y lista de verificación.</li>
</ul>
''')

# ================================================================ 1
w('<h2 class="salto">1. DOCQL en un minuto</h2>')
w(bloque("Qué decir (memorizar)", '''<p>«DOCQL es un lenguaje de consultas <b>con apariencia de SQL y palabras en español</b> que se
<b>traduce a comandos de MongoDB</b>, y que <b>valida antes de ejecutar</b> lo que MongoDB no valida: que las colecciones
y los campos existan, que los tipos coincidan y que no se borre una colección completa por accidente.</p>
<p>Emana de una <b>gramática regular (tipo 3)</b> para los tokens, que reconocemos con un <b>autómata finito
determinista de 209 estados</b> carácter por carácter, y de una <b>gramática libre de contexto (tipo 2)</b> para las
sentencias, que reconocemos con un <b>analizador descendente recursivo LL(1)</b>. El <b>análisis semántico</b> valida
las reglas de contexto y todos los errores se acumulan en una <b>pila de errores</b>.</p>
<p>En este Avance 3 la <b>tabla de símbolos quedó conectada con las tres fases</b>: las <b>38 palabras reservadas
tienen ID (1 a 38)</b>; el <b>léxico</b> le pone a cada token su ID y da de alta los identificadores (ID 39 en
adelante); el <b>sintáctico</b> anota con qué rol se usa cada identificador; y el <b>semántico</b> declara las
colecciones y campos conservando ese mismo ID. Además, cada analizador tiene su <b>diagrama de casos de uso</b> con la
evidencia de los errores que captura.»</p>'''))
w(img("arquitectura.png", "52%", "Arquitectura actualizada: flechas continuas y la tabla de símbolos conectada con el "
      "léxico, el sintáctico y el semántico (documento p. 8)."))

# ================================================================ 2
w('<h2 class="salto">2. Observaciones del 24 de noviembre y cómo se atendieron</h2>')
w("<p>En la revisión del Avance 2 el maestro pidió cuatro cambios. Esta tabla es la respuesta directa; conviene "
  "presentarla al inicio.</p>")
w(tabla(["#", "Lo que pidió", "Cómo quedó", "Dónde está"], [
    ["1", "Darle el <b>ID a las palabras reservadas</b>; en la tabla de símbolos debe estar el ID.",
     "Las 38 palabras reservadas se <b>precargan</b> en la tabla con su ID (1–38), su token y el estado final del "
     "AFD que las reconoce. Los identificadores reciben ID 39 en adelante.",
     "Doc. p. 30–32 · <code>tabla_simbolos.py</code> · <code>--simbolos</code>"],
    ["2", "Arreglar la imagen de los 3 analizadores: la <b>flecha punteada ponerla normal</b>.",
     "Se redibujó la arquitectura con <b>todas las flechas continuas</b> (también el diagrama del scanner). Cada "
     "analizador tiene su flecha a la tabla de símbolos y a la pila de errores.",
     "Doc. p. 8 y p. 34"],
    ["3", "Poner <b>casos de uso de los 3 analizadores</b> donde se vea que capturan los errores.",
     "Un <b>diagrama de casos de uso por analizador</b> (léxico, sintáctico y semántico) y una tabla de "
     "<b>evidencia</b>: cada error con su entrada de prueba y el mensaje real que capturó el programa.",
     "Doc. p. 37–38, 42–43, 44–45"],
    ["4", "<b>Conectar la tabla de símbolos</b> con el analizador léxico y el sintáctico.",
     "Conexión <b>en el código</b>: el léxico asigna el ID a cada token e inserta los identificadores; el "
     "sintáctico registra el rol de cada identificador; el semántico conserva el ID.",
     "Doc. p. 30–33 · <code>lexico.py</code>, <code>sintactico.py</code>, <code>compilador.py</code>"],
], ["4%", "28%", "46%", "22%"]))
w(bloque("Qué decir", "<p>«Atendimos las cuatro observaciones. La más importante es la conexión de la tabla de "
         "símbolos: <b>no es solo un dibujo</b>, está en el código. Se crea <b>una sola tabla</b> al inicio y se le "
         "pasa a los tres analizadores; por eso el ID que el léxico le da a <i>precio</i> es el mismo que aparece en "
         "su declaración del semántico.»</p>"))

# ================================================================ 3
w('<h2 class="salto">3. Qué contiene el Avance 3 y dónde está</h2>')
w(tabla(["Tema", "Estado", "Documento (pág.)", "Código"], [
    ["Gramática (tipo de Chomsky) y características", "✔", "5.2 (p. 10)", "—"],
    ["Definición formal G = (N, T, P, S), alfabeto, símbolos y BNF", "✔", "5.3 (p. 10–13)", "—"],
    ["Subconjunto y 26 diagramas sintácticos", "✔", "5.4–5.5 (p. 14–19)", "—"],
    ["Palabras reservadas y tokens (con columna ID TS)", "✔", "5.6 (p. 20–21)", "<code>tokens.py</code>"],
    ["Autómatas (AFD de 209 estados, tabla δ, trazas, AP)", "✔", "5.7 (p. 21–29)", "<code>automata.py</code>"],
    ["<b>Tabla de símbolos con IDs y conexión con las 3 fases (NUEVO)</b>", "✔", "<b>5.8 (p. 30–33)</b>",
     "<code>tabla_simbolos.py</code>"],
    ["Pila de errores", "✔", "5.8 (p. 33–34)", "<code>errores.py</code>"],
    ["Arquitectura del scanner (conectado con la tabla)", "✔", "5.9 (p. 34–36)", "<code>lexico.py</code>"],
    ["Análisis léxico + <b>casos de uso con evidencia (NUEVO)</b>", "✔", "5.10 (p. 37–39)", "<code>lexico.py</code>"],
    ["Análisis sintáctico + <b>casos de uso con evidencia (NUEVO)</b>", "✔", "5.11 (p. 39–43)",
     "<code>sintactico.py</code>"],
    ["Análisis semántico + <b>casos de uso con evidencia (NUEVO)</b>", "✔", "5.12 (p. 44–46)",
     "<code>semantico.py</code>"],
    ["Casos de uso del sistema, pruebas y cronograma", "✔", "5.13–5.15 (p. 47–50)",
     "<code>tests/test_docql.py</code>"],
    ["Bitácora, incidencias y sesiones (incluye la revisión del 24-nov)", "✔", "6 (p. 51–53)", "—"],
    ["Código intermedio y traducción a MongoDB", "Avance 4 (1-dic)", "—", "—"],
    ["IDE gráfico y entrega final", "Final (3-dic)", "—", "—"],
], ["46%", "13%", "17%", "24%"]))
w(img("cronograma_etapa4.png", "100%", "Cronograma al corte del Avance 3 (línea roja: 26 de noviembre)."))

# ================================================================ 4
w("<h2>4. Orden sugerido de la exposición (≈ 15 minutos)</h2>")
w(tabla(["#", "Bloque", "Min.", "Quién (sugerido)", "Apoyo"], [
    ["1", "DOCQL en un minuto y las 4 observaciones atendidas", "2", "Integrante A", "Secciones 1 y 2"],
    ["2", "Repaso: gramática, autómata y scanner", "2", "Integrante A", "Doc. p. 10–36"],
    ["3", "Tabla de símbolos con IDs: sus tres secciones", "2.5", "Integrante B", "Doc. p. 30–32 y <code>--simbolos</code>"],
    ["4", "Conexión con el léxico y el sintáctico (recorrido de <i>precio</i>)", "2.5", "Integrante B",
     "Doc. p. 33 y <code>--tokens</code>"],
    ["5", "Arquitectura con flechas normales", "1", "Integrante C", "Doc. p. 8"],
    ["6", "Casos de uso de los 3 analizadores con la evidencia", "3.5", "Integrantes C y D", "Doc. p. 37–46 y demo"],
    ["7", "Pruebas, cronograma y siguiente avance", "1.5", "Integrante D", "Doc. p. 48–50"],
], ["5%", "44%", "7%", "17%", "27%"]))
w(bloque("Consejo", "<p>Lleven la tabla de la sección 2 lista para mostrarla primero: así el maestro ve de inmediato "
         "que se atendió todo lo que pidió. Después, cada vez que digan «el programa hace…», córranlo (sección 6).</p>",
         "clave"))

# ================================================================ 5
w('<h2 class="salto">5. Explicación de cada tema</h2>')
w("<h3>5.1 Repaso rápido de lo que ya estaba</h3>")
w(tabla(["Tema", "Idea central (decirlo en una frase)"], [
    ["Gramática", "Nivel léxico <b>regular (tipo 3)</b>; nivel sintáctico <b>libre de contexto (tipo 2)</b>; las "
                  "reglas de contexto las valida el semántico con la tabla de símbolos."],
    ["Definición formal", "G = (N, T, P, S): 40 no terminales, los tokens como terminales, 40 reglas BNF y "
                          "S = &lt;programa&gt;. La gramática es <b>LL(1)</b> (sin recursión izquierda, factorizada)."],
    ["Autómata", "AFD de <b>209 estados</b>: q0–q18 generales y q19–q208 para las 38 palabras reservadas. El "
                 "<b>estado final</b> decide el token; nunca se compara el lexema con una lista."],
    ["Scanner", "Lector → clasificador de caracteres → AFD → reconocedor de tokens (con ID) → lista de tokens; "
                "los errores van a la pila."],
    ["Sintáctico", "Descendente recursivo: una función por no terminal; construye árbol de derivación y AST; "
                   "<b>modo pánico</b> (se sincroniza en «;»)."],
    ["Semántico", "Recorre las sentencias en orden y valida E301–E310 (y advertencias W301–W303)."],
    ["Pila de errores", "LIFO; todas las fases apilan; se desapila al final ordenada por línea."],
], ["18%", "82%"]))
w(bloque("Qué mostrar", pre("py docql.py --traza SELECCIONAR selecto", "cmd") + pre(TRAZA), "mostrar"))

w('<h3 class="salto">5.2 La tabla de símbolos con IDs (observación 1)</h3>')
w(bloque("Qué decir", "<p>La tabla tiene <b>tres secciones</b> y cada entrada tiene un <b>ID único</b>:</p><ol>"
         "<li><b>Palabras reservadas (ID 1–38).</b> Se <b>precargan</b> al crear la tabla, antes de leer el "
         "programa, con su token y el estado final del autómata que las reconoce (por ejemplo, USAR es ID 1 y la "
         "reconoce q129; SELECCIONAR es ID 7 y la reconoce q208).</li>"
         "<li><b>Identificadores (ID 39 en adelante).</b> Los da de alta el analizador léxico conforme los "
         "encuentra; si un nombre se repite, conserva su ID y solo se agrega la línea.</li>"
         "<li><b>Declaraciones por ámbito.</b> Las inserta el semántico (bases, colecciones, campos con su tipo y "
         "alias) y conservan el ID del identificador.</li></ol>"))
w(img("tabla_simbolos.png", "100%", "Las tres secciones de la tabla y qué analizador llena cada una (doc. p. 31)."))
w(bloque("Qué mostrar", pre("py docql.py ejemplos/01_tienda.docql --simbolos", "cmd") + pre(SIMB_PAL), "mostrar"))
w(bloque("Conceptos clave: operaciones y quién las usa", tabla(["Operación", "Fase", "Para qué"], [
    [c("id_palabra(token)"), "Léxica", "Obtener el ID de la palabra reservada que aceptó el AFD."],
    [c("insertar_identificador(lexema, línea)"), "Léxica", "Dar de alta el identificador (o agregar la línea) y "
                                                            "devolver su ID."],
    [c("registrar_rol(ID, rol)"), "Sintáctica", "Anotar si se usa como base, colección, campo o alias."],
    [c("insertar / buscar / existe"), "Semántica", "Declarar y buscar bases, colecciones, campos y alias; detectar "
                                                    "duplicados."],
    [c("tipo_de(campo, base, colección)"), "Semántica", "Comparar tipos en condiciones, asignaciones y funciones."],
], ["38%", "14%", "48%"]), "clave"))

w('<h3 class="salto">5.3 Conexión con el analizador léxico (observación 4)</h3>')
w(bloque("Qué decir", "<p>Cuando el autómata termina de reconocer un lexema, el scanner consulta la tabla:</p><ul>"
         "<li>Si el estado final es de una <b>palabra reservada</b>, el token recibe el ID de esa palabra "
         "(<code>id_palabra</code>).</li>"
         "<li>Si es un <b>identificador</b> (estado q1 o un prefijo del trie), el scanner lo <b>inserta</b> en la "
         "tabla o, si ya estaba, agrega la línea; el token recibe su ID.</li>"
         "<li>Números, cadenas, operadores y delimitadores no van a la tabla (ID «—»).</li></ul>"))
w(pre('''# docql/lexico.py — al aceptar un lexema en el AFD
if self.tabla is not None:          # conexión con la tabla de símbolos
    if tok.tipo.startswith("PR_"):
        tok.id_simbolo = self.tabla.id_palabra(tok.tipo)
    elif tok.tipo == "IDENTIFICADOR":
        tok.id_simbolo = self.tabla.insertar_identificador(tok.lexema, linea)'''))
w(bloque("Qué mostrar: la columna «ID TS» de los tokens",
         pre("py docql.py ejemplos/01_tienda.docql --tokens", "cmd") + pre(TOKENS), "mostrar"))

w("<h3>5.4 Conexión con el analizador sintáctico (observación 4)</h3>")
w(bloque("Qué decir", "<p>El parser sabe <b>en qué regla</b> aparece cada identificador, así que registra su "
         "<b>rol</b>: en <code>&lt;usar&gt;</code> es <i>base de datos</i>; después de DE, EN o ACTUALIZAR es "
         "<i>colección</i>; dentro de <code>&lt;campo&gt;</code> es <i>campo</i>; después de ALIAS es <i>alias</i>. "
         "Usa el ID que el léxico guardó en el token, por eso no tiene que volver a buscar el nombre.</p>"))
w(pre('''# docql/sintactico.py
def _identificador(self, rol, esperado):
    """Consume un IDENTIFICADOR y registra su rol en la tabla de símbolos."""
    tok = self._consumir("IDENTIFICADOR", esperado)
    if self.tabla is not None and tok.id_simbolo:
        self.tabla.registrar_rol(tok.id_simbolo, rol)
    return tok

# ejemplos de uso dentro de las reglas
base = self._identificador("base de datos", "el nombre de la base de datos")   # <usar>
col  = self._identificador("colección", "el nombre de la colección")           # <crear>, <seleccionar>, ...
alias = self._identificador("alias", "el nombre del alias")                    # <item_proy>'''))
w(bloque("Qué mostrar: sección 2 de la tabla (identificadores con su rol)", pre(SIMB_ID), "mostrar"))

w('<h3 class="salto">5.5 Recorrido de un identificador por las tres fases</h3>')
w(bloque("Qué decir (ejemplo para explicar la conexión)", tabla(["Fase", "Qué pasa con «precio»", "En la tabla"], [
    ["Léxica", "El AFD lo acepta en q1 en la línea 6; el scanner llama a insertar_identificador. Vuelve a aparecer "
               "en otras líneas.", f"ID <b>{PRECIO.id}</b>, líneas {', '.join(map(str, PRECIO.apariciones))}"],
    ["Sintáctica", "Aparece dentro de &lt;campo&gt; (en el esquema, el documento, la proyección, la condición y el "
                   "orden); el parser llama a registrar_rol.", f"Rol: <b>{', '.join(PRECIO.roles)}</b>"],
    ["Semántica", "CREAR COLECCION lo declara como campo NUMERO; luego DONDE precio &gt;= 100 lo busca y compara "
                  "con tipo_de.", f"Declaración ID <b>{PRECIO.id}</b>: Campo, NUMERO, ámbito productos"],
], ["14%", "58%", "28%"])))
w(bloque("Qué mostrar: sección 3 (declaraciones con el mismo ID)", pre(SIMB_DEC), "mostrar"))

w("<h3>5.6 Arquitectura con flechas normales (observación 2)</h3>")
w(bloque("Qué decir", "<p>«Antes las relaciones con la tabla y la pila estaban punteadas; ahora todas son flechas "
         "normales y cada una dice qué intercambian: el léxico <i>consulta el ID de la palabra reservada e inserta "
         "el identificador</i>, el sintáctico <i>registra el rol</i>, el semántico <i>declara, busca y compara "
         "tipos</i>, y cada fase apila sus errores E1xx, E2xx, E3xx.»</p>"))
w(img("scanner_arquitectura.png", "58%", "Arquitectura del scanner: el reconocedor de tokens intercambia el ID con "
      "la tabla de símbolos (doc. p. 34)."))

# ================================================================ casos de uso
w('<h3 class="salto">5.7 Casos de uso de los 3 analizadores con captura de errores (observación 3)</h3>')
w(bloque("Qué decir", "<p>«Cada analizador tiene su diagrama: el <b>actor</b> (programador) usa el caso base "
         "(reconocer tokens, validar la estructura o validar el significado); los casos <b>«Capturar …»</b> lo "
         "<b>extienden</b> y terminan <b>apilando</b> el error. Debajo de cada diagrama pusimos la <b>evidencia</b>: "
         "una entrada mínima por error y el mensaje que de verdad dio el programa.»</p>"))
for clave, nombre, pag in (("lexico", "léxico", "37–38"), ("sintactico", "sintáctico", "42–43"),
                           ("semantico", "semántico", "44–45")):
    w(f"<h4>Analizador {nombre} (doc. p. {pag})</h4>")
    w(img(f"cu_{clave}.png", "88%", f"Diagrama de casos de uso del analizador {nombre}."))
    w(evidencia(nombre))
w(bloque("Si preguntan «¿y el modo pánico?»", "<p>Es el caso S8 del sintáctico: con tres sentencias, dos con error "
         "y la última correcta, el parser reporta los dos E201 y analiza la tercera sin problema porque se "
         "sincroniza en el «;».</p>", "pregunta"))

# ================================================================ 6 demo
w('<h2 class="salto">6. Demostración en vivo (guion)</h2>')
w("<p>Terminal abierta en <code>Avances\\Avance3_12-26nov\\codigo</code> (en VS Code: <b>Archivo → Abrir "
  "carpeta</b> y <b>Terminal → Nueva terminal</b>). En Windows se usa <code>py</code>.</p>")
pasos = [
    ("Paso 1 · Palabras reservadas con ID", "«Las 38 palabras reservadas están precargadas con su ID y el estado del "
     "autómata que las reconoce.»", "py docql.py ejemplos/01_tienda.docql --simbolos", SIMB_PAL),
    ("Paso 2 · Tokens con su ID", "«Cada token trae su ID de la tabla: USAR es 1, tienda es 39.»",
     "py docql.py ejemplos/01_tienda.docql --tokens", TOKENS),
    ("Paso 3 · Identificadores con su rol", "«El léxico los insertó con sus líneas y el sintáctico anotó el rol.»",
     "py docql.py ejemplos/01_tienda.docql --simbolos", SIMB_ID),
    ("Paso 4 · Declaraciones con el mismo ID", "«El semántico declara la colección y los campos y conserva el ID.»",
     "py docql.py ejemplos/01_tienda.docql --simbolos", SIMB_DEC),
    ("Paso 5 · Alias en la tabla", "«Los alias de las funciones también entran a la tabla con su ID.»",
     "py docql.py ejemplos/02_agrupacion.docql --simbolos", AGR_ID),
    ("Paso 6 · Errores del léxico", "«El léxico captura los 5 tipos de error y sigue leyendo.»",
     "py docql.py ejemplos/errores/02_lexicos.docql", LEX),
    ("Paso 7 · Errores del sintáctico", "«Siete errores en una ejecución gracias al modo pánico.»",
     "py docql.py ejemplos/errores/03_sintacticos.docql --pila", SIN),
    ("Paso 8 · Errores del semántico", "«Catorce errores semánticos, uno por validación.»",
     "py docql.py ejemplos/errores/04_semanticos.docql", SEM),
    ("Paso 9 · Pila de tres fases", "«El ejemplo de la propuesta: E305 en la cima, E101 en la base.»",
     "py docql.py ejemplos/errores/01_varios_errores.docql --pila", VARIOS),
    ("Paso 10 · Pruebas", f"«{N_PRUEBAS} pruebas, incluidas 5 nuevas de la tabla de símbolos conectada.»",
     "py -m unittest -v", f"Ran {N_PRUEBAS} tests\n\nOK"),
]
for t, decir, cmd, salida in pasos:
    w('<div style="break-inside: avoid">' + f"<h4>{t}</h4><p><i>{html.escape(decir)}</i></p>" + pre(cmd, "cmd")
      + pre(salida) + "</div>")

# ================================================================ 7 preguntas
w('<h2 class="salto">7. Preguntas probables y cómo responderlas</h2><div class="qa">')
QA = [
    ("¿Por qué las palabras reservadas están en la tabla si ya las reconoce el autómata?",
     "El autómata las reconoce; la tabla les da un identificador único (ID 1–38) que viaja en el token. Así todas "
     "las fases se refieren a ellas por ID, y la tabla documenta qué estado del AFD reconoce cada una."),
    ("¿Cuándo se cargan las palabras reservadas?",
     "Al crear la tabla, antes de leer el programa. Por eso siempre tienen los IDs 1 a 38 y los identificadores "
     "empiezan en 39."),
    ("¿El léxico busca el lexema en la tabla para saber si es palabra reservada?",
     "No. Eso lo decide el estado final del autómata. Solo después de que el AFD aceptó la palabra reservada, el "
     "léxico pide su ID a la tabla."),
    ("¿Qué pasa si un identificador aparece varias veces?",
     "Conserva el mismo ID; la tabla solo agrega la línea a su lista de apariciones."),
    ("¿Qué guarda el sintáctico en la tabla?",
     "El rol con el que se usa cada identificador: base de datos, colección, campo o alias, según la regla en que "
     "aparece."),
    ("¿Por qué «total» aparece con rol «alias, campo»?",
     "Porque se declara como alias (después de ALIAS) y luego se usa en ORDENAR POR, que sintácticamente es la "
     "posición de un <campo>. El semántico es quien resuelve que en ese lugar se refiere al alias."),
    ("¿Cómo saben que es la misma tabla en las tres fases?",
     "El compilador crea una sola TablaSimbolos y se la pasa al léxico, al sintáctico y al semántico; por eso el ID "
     "de la declaración coincide con el ID del token (por ejemplo, precio = 42 en todas)."),
    ("¿Qué diferencia hay entre la sección de identificadores y la de declaraciones?",
     "Identificadores: todos los nombres que aparecen en el programa (los inserta el léxico). Declaraciones: los "
     "que el semántico declaró con su categoría, tipo y ámbito. Una colección usada sin declararse aparece como "
     "identificador pero no como declaración, y por eso se reporta E302."),
    ("¿Qué es un caso de uso «extiende»?",
     "Un comportamiento que se agrega al caso base en una situación especial: capturar un error extiende al caso "
     "«reconocer tokens» o «validar la estructura» solo cuando aparece ese error."),
    ("¿Cómo demuestran que cada analizador captura sus errores?",
     "Con la tabla de evidencia de cada analizador (entrada mínima y mensaje real) y con las pruebas automáticas, "
     "que verifican el código de cada error."),
    ("¿Por qué cambiaron las flechas punteadas?",
     "Por indicación del docente: ahora todas las relaciones son flechas normales y llevan una etiqueta con lo que "
     "se intercambia (ID, rol, declaraciones, errores)."),
    ("¿El tipo de un campo lo pone el léxico?",
     "No. El léxico solo da de alta el nombre; el tipo lo conoce el semántico al procesar CREAR COLECCION."),
    ("¿Qué falta para el final?",
     "Avance 4 (1-dic): código intermedio en cuádruplos y traducción a MongoDB. Final (3-dic): IDE gráfico, pruebas "
     "integrales y entrega."),
]
for q, a in QA:
    w(f"<h4>{html.escape(q)}</h4><p>{html.escape(a)}</p>")
w("</div>")

# ================================================================ 8 checklist
w("<h2>8. Lista de verificación antes de la revisión</h2>")
w("<ul>"
  "<li>☐ Llevar <code>Avance3_Memoria_DOCQL.pdf</code> abierto y esta guía.</li>"
  "<li>☐ Tener a la mano la tabla de la sección 2 (las 4 observaciones atendidas).</li>"
  f"<li>☐ Probar <code>py -m unittest</code> en la carpeta <code>codigo</code> (debe decir OK, {N_PRUEBAS} pruebas).</li>"
  "<li>☐ Ensayar los pasos 1 a 4 de la demo: son los que muestran la tabla conectada.</li>"
  "<li>☐ Todos pueden explicar el recorrido de <i>precio</i> por las tres fases.</li>"
  "<li>☐ Anotar en la bitácora las observaciones del docente de esta revisión.</li>"
  "</ul>")

documento = ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Guía Avance 3 DOCQL</title>'
             f"<style>{CSS}</style></head><body>{''.join(S)}</body></html>")
salida_html = os.path.join(AV, "guia_avance3.html")
with open(salida_html, "w", encoding="utf-8") as f:
    f.write(documento)
salida_pdf = os.path.join(AV, "Guia_Exposicion_Avance3.pdf")
subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={salida_pdf}", "file:///" + salida_html.replace("\\", "/")],
               check=True, capture_output=True)
os.remove(salida_html)
print("Guía:", salida_pdf)
