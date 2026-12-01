"""Genera la GUÍA PARA EXPLICAR EL AVANCE 2 (HTML -> PDF con Microsoft Edge).

    py herramientas/generar_guia.py

Salida: Avances/Avance2_12-24nov/Guia_Exposicion_Avance2.pdf
Las salidas de la demostración se obtienen ejecutando el código del Avance 2.
"""

import html
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AV = os.path.join(RAIZ, "Avances", "Avance2_12-24nov")
COD = os.path.join(AV, "codigo")
DIAG = os.path.join(RAIZ, "docs", "diagramas")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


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


def img(nombre, ancho="100%", pie=""):
    ruta = os.path.join(DIAG, nombre).replace("\\", "/")
    return (f'<figure><img src="file:///{ruta}" style="width:{ancho}"/>'
            + (f"<figcaption>{pie}</figcaption>" if pie else "") + "</figure>")


def pre(texto, clase=""):
    return f'<pre class="{clase}">{html.escape(texto)}</pre>'


def tabla(enc, filas, anchos=None, clase=""):
    col = "".join(f'<col style="width:{a}">' for a in anchos) if anchos else ""
    h = "".join(f"<th>{c}</th>" for c in enc)
    cuerpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas)
    return f'<table class="{clase}"><colgroup>{col}</colgroup><thead><tr>{h}</tr></thead><tbody>{cuerpo}</tbody></table>'


def bloque(titulo, contenido, tipo="decir"):
    return f'<div class="caja {tipo}"><div class="etq">{titulo}</div>{contenido}</div>'


# ================================================================ salidas reales
TRAZA = correr("--traza", "SELECCIONAR", "selecto")
TOKENS = correr("ejemplos/01_tienda.docql", "--tokens", primeras=12)
LEX = correr("ejemplos/errores/02_lexicos.docql", ultimas=12)
SIN = correr("ejemplos/errores/03_sintacticos.docql", "--pila", ultimas=11)
SEM = correr("ejemplos/errores/04_semanticos.docql", ultimas=17)
VARIOS = correr("ejemplos/errores/01_varios_errores.docql", "--pila")
VARIOS = VARIOS[VARIOS.index("Posición"):VARIOS.index("\n\n", VARIOS.index("Posición"))]
SIMB = correr("ejemplos/01_tienda.docql", "--simbolos", ultimas=12)
SINESQ = correr("ejemplos/05_sin_esquema.docql", ultimas=5)
ARBOL = correr("ejemplos/01_tienda.docql", "--arbol")
ARBOL = ARBOL[ARBOL.index("└── SELECCIONAR"):].split("\n\n")[0]

CSS = """
@page { size: Letter; margin: 16mm 15mm 16mm 15mm; }
body { font-family: 'Segoe UI', Calibri, Arial, sans-serif; font-size: 10.6pt; color: #1b1b1b; line-height: 1.42; }
h1 { color: #1F3864; font-size: 19pt; margin: 0 0 6px 0; }
h2 { color: #fff; background: #1F3864; font-size: 13.5pt; padding: 6px 10px; margin: 18px 0 8px 0;
     break-after: avoid; }
h3 { color: #1F3864; font-size: 12pt; margin: 14px 0 5px 0; border-bottom: 1.5px solid #8EAADB; padding-bottom: 2px;
     break-after: avoid; }
h4 { color: #2F5597; font-size: 10.8pt; margin: 10px 0 4px 0; break-after: avoid; }
p { margin: 4px 0 7px 0; text-align: justify; }
ul, ol { margin: 3px 0 7px 0; padding-left: 20px; }
li { margin: 2px 0; }
code { font-family: Consolas, monospace; font-size: 9.4pt; background: #F1F4F9; padding: 0 3px; border-radius: 3px;
       color: #8B1A1A; }
pre { font-family: Consolas, monospace; font-size: 7.9pt; background: #F4F6F9; border: 1px solid #C9D3E3;
      border-left: 4px solid #2F5597; padding: 6px 8px; white-space: pre-wrap; word-break: break-all;
      margin: 5px 0 9px 0; line-height: 1.32; break-inside: avoid; }
pre.cmd { background: #1F2933; color: #E8F0FA; border-left-color: #F4B400; font-size: 9pt; }
table { width: 100%; border-collapse: collapse; margin: 5px 0 10px 0; font-size: 9.2pt; break-inside: auto; }
th { background: #1F3864; color: #fff; text-align: left; padding: 4px 6px; }
td { border: 1px solid #BFCBE0; padding: 3px 6px; vertical-align: top; }
tr { break-inside: avoid; }
tbody tr:nth-child(even) td { background: #F3F6FB; }
figure { margin: 6px 0 10px 0; text-align: center; break-inside: avoid; }
figcaption { font-size: 8.8pt; color: #555; margin-top: 2px; }
.caja { border-radius: 6px; padding: 7px 10px; margin: 7px 0 10px 0; break-inside: avoid; }
.caja .etq { font-weight: 700; font-size: 9.6pt; text-transform: uppercase; letter-spacing: .4px; margin-bottom: 3px; }
.decir { background: #EAF1FB; border-left: 5px solid #2F5597; }
.decir .etq { color: #2F5597; }
.clave { background: #FFF6D6; border-left: 5px solid #BF9000; }
.clave .etq { color: #7F6000; }
.mostrar { background: #E7F3E2; border-left: 5px solid #548235; }
.mostrar .etq { color: #3B5F23; }
.pregunta { background: #FCE9E1; border-left: 5px solid #C55A11; }
.pregunta .etq { color: #A0440A; }
.portada { border: 3px solid #1F3864; padding: 28px 30px; margin-top: 30px; text-align: center; }
.portada .inst { color: #7B3F00; font-weight: 700; font-size: 15pt; }
.portada .esc { color: #4E6B2F; font-weight: 700; font-size: 12.5pt; }
.portada h1 { font-size: 26pt; margin-top: 26px; }
.portada .sub { font-size: 14pt; color: #2F5597; font-weight: 600; }
.portada .datos { margin: 26px auto 0 auto; width: 80%; text-align: left; font-size: 11pt; }
.portada .datos td { border: none; padding: 3px 4px; background: none !important; }
.salto { break-before: page; }
.qa h4 { color: #A0440A; margin-bottom: 1px; }
.qa p { margin-top: 1px; }
.mini { font-size: 9pt; color: #444; }
"""

S = []
w = S.append

# ================================================================ portada
w('''<div class="portada">
<div class="inst">TECNOLÓGICO NACIONAL DE MÉXICO</div>
<div class="esc">INSTITUTO TECNOLÓGICO DE CELAYA</div>
<div class="mini">Departamento de Ingeniería en Sistemas y Computación</div>
<h1>Guía para explicar el Avance 2</h1>
<div class="sub">Proyecto DOCQL — lenguaje de consultas en español traducido a MongoDB</div>
<p style="text-align:center;margin-top:10px">Avance 2 · del 12 al 24 de noviembre de 2026 · versión 0.2</p>
<table class="datos">
<tr><td><b>Asignatura</b></td><td>Lenguajes y Autómatas II</td></tr>
<tr><td><b>Docente</b></td><td>Ricardo González González</td></tr>
<tr><td><b>Equipo</b></td><td>Bautista Rojas Víctor Benjamín<br>Boyzo Rodríguez Alondra Yaneli<br>Hernández Luna Diego Leonardo<br>Zarza Rojas Javier</td></tr>
<tr><td><b>Material</b></td><td><code>Avance2_Memoria_DOCQL.pdf</code> (55 págs.) y la carpeta <code>codigo</code> del avance</td></tr>
</table>
</div>
<h3>Cómo usar esta guía</h3>
<ul>
<li><b>Sección 1</b>: lo que hay que poder decir de memoria (DOCQL en un minuto).</li>
<li><b>Sección 2</b>: qué contiene el Avance 2 y en qué página del documento está cada cosa.</li>
<li><b>Sección 3</b>: orden sugerido para exponer (≈ 15 minutos) y reparto entre los cuatro integrantes.</li>
<li><b>Sección 4</b>: explicación de cada tema con cuadros de colores:
  <span style="background:#EAF1FB;padding:0 4px">qué decir</span>,
  <span style="background:#FFF6D6;padding:0 4px">conceptos clave</span>,
  <span style="background:#E7F3E2;padding:0 4px">qué mostrar</span> y
  <span style="background:#FCE9E1;padding:0 4px">si preguntan…</span></li>
<li><b>Sección 5</b>: guion de la demostración en vivo con los comandos y la salida real esperada.</li>
<li><b>Secciones 6 a 8</b>: preguntas probables con su respuesta, glosario y lista de verificación.</li>
</ul>
''')

# ================================================================ 1. un minuto
w('<h2 class="salto">1. DOCQL en un minuto</h2>')
w(bloque("Qué decir (memorizar)", '''<p>«DOCQL es un lenguaje de consultas <b>con apariencia de SQL y palabras en español</b> que se
<b>traduce a comandos de MongoDB</b>. Por ejemplo, <code>SELECCIONAR nombre DE productos DONDE precio &gt; 100;</code>
se convierte en <code>db.productos.find(...)</code>. Su valor está en que <b>valida antes de ejecutar</b> lo que
MongoDB no valida por no tener esquema: que la colección y el campo existan, que los tipos coincidan y que no se borre
una colección completa por accidente.</p>
<p>El lenguaje emana de <b>dos gramáticas de la jerarquía de Chomsky</b>: una <b>regular (tipo 3)</b> para los
tokens, que reconocemos con un <b>autómata finito determinista de 209 estados</b> carácter por carácter, y una
<b>libre de contexto (tipo 2)</b> para la estructura de las sentencias, que reconocemos con un
<b>analizador descendente recursivo LL(1)</b>. Las reglas que dependen del contexto las valida el
<b>análisis semántico</b> con la <b>tabla de símbolos</b>, y todos los errores se acumulan en una
<b>pila de errores</b>.</p>
<p>En este Avance 2 ya funcionan las <b>tres fases de análisis</b>: léxico, sintáctico y semántico. En el Avance 3 se
agregan el código intermedio (cuádruplos) y la traducción a MongoDB.»</p>'''))
w(img("arquitectura.png", "42%", "Arquitectura general. En el Avance 2 funcionan las tres primeras fases, la tabla de "
      "símbolos y la pila de errores."))

# ================================================================ 2. contenido
w('<h2 class="salto">2. Qué contiene el Avance 2 y dónde está</h2>')
w(tabla(["Tema", "Estado", "Documento (pág.)", "Código"], [
    ["Gramática: tipo de Chomsky y características", "✔ Listo", "5.2 (p. 10)", "—"],
    ["Definición formal G = (N, T, P, S), alfabeto, símbolos, 40 reglas BNF", "✔ Listo", "5.3 (p. 11–13)", "—"],
    ["Subconjunto del lenguaje", "✔ Listo", "5.4 (p. 14)", "—"],
    ["26 diagramas sintácticos + BNF", "✔ Listo", "5.5 (p. 14–20)", "—"],
    ["Palabras reservadas (38) y tokens", "✔ Listo", "5.6 (p. 21)", "<code>tokens.py</code>"],
    ["Autómatas (AFD de 209 estados, tabla δ, trazas, AP)", "✔ Listo", "5.7 (p. 22–29)", "<code>automata.py</code>"],
    ["Estructuras de soporte: tabla de símbolos y pila de errores", "✔ Listo", "5.8 (p. 30–32)",
     "<code>tabla_simbolos.py</code>, <code>errores.py</code>"],
    ["Arquitectura del scanner (A. Lex)", "✔ Listo", "5.9 (p. 33–35)", "<code>lexico.py</code>"],
    ["Análisis léxico y casos de uso", "✔ Listo", "5.10 (p. 36)", "<code>lexico.py</code>"],
    ["Análisis sintáctico, árboles y modo pánico", "✔ Listo", "5.11 (p. 37–40)",
     "<code>sintactico.py</code>, <code>nodos.py</code>"],
    ["<b>Análisis semántico y casos de uso (NUEVO)</b>", "✔ Listo", "<b>5.12 (p. 41–42)</b>", "<code>semantico.py</code>"],
    ["Casos de uso del sistema, pruebas (35) y cronograma", "✔ Listo", "5.13–5.15 (p. 43–46)",
     "<code>tests/test_docql.py</code>"],
    ["Bitácora, incidencias y sesiones con el docente", "✔ Listo", "6 (p. 47–48)", "—"],
    ["Código intermedio (cuádruplos) y traducción a MongoDB", "Avance 3 (1-dic)", "—", "—"],
    ["IDE gráfico y entrega final", "Final (3-dic)", "—", "—"],
], ["44%", "13%", "17%", "26%"]))
w(img("cronograma_etapa3.png", "100%", "Cronograma al corte del Avance 2 (la línea roja es el 24 de noviembre)."))

# ================================================================ 3. orden
w('<h2 class="salto">3. Orden sugerido de la exposición (≈ 15 minutos)</h2>')
w('<p>El reparto sigue las áreas de trabajo de la memoria; ajústenlo como acuerde el equipo.</p>')
w(tabla(["#", "Bloque", "Min.", "Quién (sugerido)", "Apoyo"], [
    ["1", "DOCQL en un minuto y qué trae el avance", "1.5", "Integrante A", "Sección 1, figura de arquitectura"],
    ["2", "Gramática: tipo 3 + tipo 2, G = (N, T, P, S), BNF y un diagrama sintáctico", "2.5", "Integrante A",
     "Documento p. 10–14"],
    ["3", "Autómatas: AFD, palabras reservadas por estados, trazas", "3", "Integrante B",
     "p. 22–29 y <code>--traza</code>"],
    ["4", "Arquitectura del scanner y estructuras de soporte", "2", "Integrante B", "p. 30–35"],
    ["5", "Análisis sintáctico: árboles y modo pánico", "2", "Integrante C", "p. 37–40 y demo"],
    ["6", "Análisis semántico (lo nuevo) y la pila de errores", "3", "Integrante D", "p. 41–42 y demo"],
    ["7", "Pruebas, cronograma, bitácora y siguientes pasos", "1", "Integrante D", "p. 44–48"],
], ["5%", "42%", "7%", "18%", "28%"]))
w(bloque("Consejo", "<p>Abran el PDF del avance y una terminal en la carpeta <code>codigo</code> <b>antes</b> de "
         "entrar. Cada vez que mencionen algo del documento, muestren la página; cada vez que digan «el programa "
         "detecta…», córranlo (sección 5).</p>", "clave"))

# ================================================================ 4. temas
w('<h2 class="salto">4. Explicación de cada tema</h2>')

# 4.1
w("<h3>4.1 El lenguaje DOCQL</h3>")
w(bloque("Qué decir", "<p>Un programa DOCQL es una lista de sentencias que terminan en <code>;</code>. Hay seis: "
         "<code>USAR</code> (elige la base de datos), <code>CREAR COLECCION</code> (con esquema opcional), "
         "<code>INSERTAR EN … VALORES</code>, <code>SELECCIONAR … DE … DONDE … AGRUPAR POR … ORDENAR POR … LIMITE</code>, "
         "<code>ACTUALIZAR … ESTABLECER … DONDE</code> y <code>ELIMINAR DE … DONDE</code>. Las palabras reservadas no "
         "distinguen mayúsculas ni acentos (<code>colección</code> = <code>COLECCION</code>).</p>"))
w(pre(open(os.path.join(COD, "ejemplos", "01_tienda.docql"), encoding="utf-8").read().strip()))

# 4.2
w("<h3>4.2 La gramática y su tipo (sustento formal)</h3>")
w(bloque("Qué decir", "<p>DOCQL tiene <b>dos niveles</b> y cada uno emana de un tipo de gramática distinto:</p>"
         "<ul><li><b>Nivel léxico → gramática regular (tipo 3).</b> Cada token se describe con una expresión regular "
         "(por ejemplo, número = <code>dígito+ (. dígito+)?</code>) y se reconoce con un autómata finito.</li>"
         "<li><b>Nivel sintáctico → gramática libre de contexto (tipo 2).</b> Todas las reglas tienen un solo no "
         "terminal a la izquierda y hay <b>anidamiento</b> (paréntesis en las condiciones, llaves en los documentos) "
         "que un autómata finito no puede contar; se necesita una pila.</li>"
         "<li><b>Reglas de contexto → análisis semántico.</b> «La colección debe existir» o «el tipo debe coincidir» "
         "serían de tipo 1; en lugar de escribir una gramática sensible al contexto (impráctica), se verifican con "
         "la tabla de símbolos.</li></ul>"))
w(bloque("Conceptos clave", tabla(["Tipo", "Gramática", "Reconocedor", "En DOCQL"], [
    ["0", "Sin restricciones", "Máquina de Turing", "No se usa"],
    ["1", "Sensible al contexto", "Autómata linealmente acotado", "Se resuelve en el semántico"],
    ["2", "Libre de contexto", "Autómata de pila", "Análisis sintáctico"],
    ["3", "Regular", "Autómata finito", "Análisis léxico"],
], ["8%", "28%", "32%", "32%"]), "clave"))
w(bloque("Conceptos clave: por qué es LL(1)",
         "<ul><li><b>No ambigua</b>: la precedencia NO &gt; Y &gt; O la fijan tres niveles "
         "(<code>&lt;expresion&gt;</code>, <code>&lt;termino&gt;</code>, <code>&lt;factor&gt;</code>).</li>"
         "<li><b>Sin recursión por la izquierda</b>: <code>&lt;expresion&gt; ::= &lt;expresion&gt; O &lt;termino&gt;</code> "
         "se reescribió como <code>&lt;expresion&gt; ::= &lt;termino&gt; { O &lt;termino&gt; }</code>.</li>"
         "<li><b>Factorizada</b>: <code>CONTAR(*)</code> y <code>CONTAR(campo)</code> quedan en una sola regla.</li>"
         "<li>Con <b>un solo token de anticipación</b> se sabe qué regla usar: cada sentencia empieza con una palabra "
         "reservada distinta.</li></ul>", "clave"))

# 4.3
w("<h3>4.3 Definición formal del lenguaje</h3>")
w(bloque("Qué decir", "<p>La gramática es <b>G = (N, T, P, S)</b>:</p><ul>"
         "<li><b>Σ (alfabeto)</b>: 14 clases de caracteres (letra, dígito, comilla, guion, =, !, &lt;, &gt;, punto, "
         "delimitadores, *, blanco, salto de línea y «otro»).</li>"
         "<li><b>T (terminales)</b>: los tokens — 38 palabras reservadas, IDENTIFICADOR, NUMERO, CADENA, "
         "OP_RELACIONAL, delimitadores, * y -.</li>"
         "<li><b>N (no terminales)</b>: 40, como <code>&lt;programa&gt;</code>, <code>&lt;seleccionar&gt;</code>, "
         "<code>&lt;expresion&gt;</code>, <code>&lt;comparacion&gt;</code>…</li>"
         "<li><b>P</b>: 40 reglas de producción en BNF (documento p. 12–13).</li>"
         "<li><b>S = &lt;programa&gt;</b>.</li></ul>"
         "<p>Cada regla tiene además su <b>diagrama sintáctico</b>: se lee de izquierda a derecha; los óvalos verdes "
         "son terminales (se escriben tal cual) y los rectángulos azules son no terminales (otra regla).</p>"))
w(img("sintaxis/seleccionar.png", "100%", "Diagrama sintáctico de &lt;seleccionar&gt; (documento p. 17)."))
w(img("sintaxis/comparacion.png", "55%", "Diagrama sintáctico de &lt;comparacion&gt;: las cinco formas de una condición."))

# 4.4
w('<h3 class="salto">4.4 Autómatas para la tokenización</h3>')
w(bloque("Qué decir (el punto que más le importa al maestro)",
         "<p>El analizador léxico es un <b>autómata finito determinista</b> M = (Q, Σ, δ, q0, F) con "
         "<b>209 estados</b>. Avanza <b>carácter por carácter</b> con la función de transición δ y el "
         "<b>estado en que se detiene</b> decide qué token es.</p>"
         "<p><b>No</b> leemos la palabra completa para luego preguntar «¿es igual a una palabra reservada?». Las 38 "
         "palabras reservadas forman parte del autómata como <b>caminos de estados</b> (un árbol de prefijos de 190 "
         "estados, q19 a q208): S → q31, SE → q61, SEL → q94… Si una letra no continúa ninguna palabra, el autómata "
         "pasa a <b>q1 (identificador)</b>.</p>"))
w(bloque("Qué mostrar", "<p>La traza del autómata con <code>SELECCIONAR</code> y con <code>selecto</code>: las dos "
         "empiezan igual, pero en la «t» de <i>selecto</i> ya no hay camino de palabra reservada y se va a q1.</p>"
         + pre("py docql.py --traza SELECCIONAR selecto", "cmd") + pre(TRAZA), "mostrar"))
w(img("afd_pr_6.png", "100%", "Autómata de las palabras que inician con S, T, U, V y Y (documento p. 27). "
      "Doble círculo = estado de aceptación; verde = palabra reservada completa."))
w(bloque("Conceptos clave", tabla(["Estados", "Qué reconocen"], [
    ["q0", "Estado inicial"],
    ["q1", "Identificador"],
    ["q2 / q3 / q4", "Número entero / dígitos con punto (no final) / decimal"],
    ["q5 / q6", "Dentro de una cadena (no final) / cadena cerrada"],
    ["q7 / q8", "Signo menos / comentario «-- …» (se ignora)"],
    ["q9–q15", "Operadores = != &lt; &lt;= &gt; &gt;= (q10 = «!» solo, no final)"],
    ["q16 / q17 / q18", "Delimitadores / asterisco / blancos (se ignoran)"],
    ["q19–q208", "Autómata de las 38 palabras reservadas"],
], ["22%", "78%"]) + "<p class='mini'>Si el autómata se bloquea en un estado <b>no final</b> hay error: q3 → E103 "
    "(número mal formado), q5 → E102 (cadena sin cerrar), q10 → E104 ('!' sin '=').</p>", "clave"))
w(bloque("Si preguntan por el nivel sintáctico", "<p>Su reconocedor teórico es un <b>autómata de pila</b> "
         "(documento p. 29): cada «(» o «{» apila un símbolo y cada «)» o «}» lo desapila. En el programa, esa pila es "
         "la pila de llamadas del analizador descendente recursivo.</p>", "pregunta"))

# 4.5
w('<h3 class="salto">4.5 Arquitectura del scanner (A. Lex)</h3>')
w(img("scanner_arquitectura.png", "62%", "Componentes del analizador léxico (documento p. 33)."))
w(bloque("Qué decir", "<ol><li><b>Lector de caracteres</b>: lleva la posición, la línea y la columna.</li>"
         "<li><b>Clasificador</b>: convierte cada carácter en un símbolo de Σ (<code>clase(c)</code>).</li>"
         "<li><b>AFD</b>: aplica δ mientras haya transición (<b>subcadena más larga</b>).</li>"
         "<li><b>Reconocedor de tokens</b>: con el estado final crea el token (tipo, lexema, valor, línea, columna y "
         "estado); descarta blancos y comentarios.</li>"
         "<li><b>Manejador de errores</b>: si el AFD se bloquea en un estado no final, apila E101–E105, descarta el "
         "lexema y sigue.</li>"
         "<li><b>Salida</b>: la lista de tokens (termina en FIN) que consume el analizador sintáctico.</li></ol>"))

# 4.6
w("<h3>4.6 Estructuras de soporte</h3>")
w('<h4>Tabla de símbolos</h4>')
w(bloque("Qué decir", "<p>Es un <b>diccionario de diccionarios</b> (tablas hash) organizado por <b>ámbitos</b>: "
         "«Global» guarda las bases de datos; cada base guarda sus colecciones; cada «base.colección» guarda sus "
         "campos con su <b>tipo</b>; y cada consulta con funciones guarda sus alias. Cada símbolo tiene nombre, "
         "categoría, tipo, ámbito, línea e información adicional. Operaciones: <b>insertar</b>, <b>buscar</b>, "
         "<b>tipo_de</b> y <b>existe</b> (todas O(1) en promedio).</p>"))
w(img("tabla_simbolos.png", "48%", "Estructura de la tabla de símbolos (documento p. 30)."))
w('<h4>Pila de errores</h4>')
w(bloque("Qué decir", "<p>Es una pila (<b>LIFO</b>) donde <b>todas las fases</b> apilan sus errores con código, fase, "
         "línea, columna y mensaje. Los errores <b>no detienen</b> el análisis. Operaciones: <b>apilar</b>, "
         "<b>cima</b> (el sintáctico la usa para no repetir errores en cascada), <b>desapilar</b>, <b>vacía</b> "
         "(decide si se puede generar código; las advertencias no cuentan) y <b>tamaño</b>. Al final se desapila y se "
         "muestra ordenada por línea.</p>"
         "<p>Códigos: <b>E1xx</b> léxicos · <b>E2xx</b> sintácticos · <b>E3xx</b> semánticos · <b>E4xx</b> "
         "traducción (Avance 3) · <b>Wxxx</b> advertencias.</p>"))

# 4.7
w('<h3>4.7 Análisis léxico: qué errores atrapa</h3>')
w(tabla(["Código", "Qué atrapa", "Ejemplo", "Cómo responde"], [
    ["E101", "Carácter fuera del alfabeto", "<code>SELECCIONAR # DE …</code>", "Lo reporta, lo descarta y sigue"],
    ["E102", "Cadena sin comilla de cierre", "<code>\"sin cerrar</code>", "Reporta desde la comilla hasta el fin de línea"],
    ["E103", "Número mal formado", "<code>12.3.4</code>, <code>7.</code>", "Reporta el lexema completo una sola vez"],
    ["E104", "Operador incompleto", "<code>precio ! 5</code>", "Indica que se esperaba «!=»"],
    ["E105", "Identificador que inicia con dígito", "<code>2precio</code>", "Reporta el lexema como inválido"],
], ["10%", "30%", "28%", "32%"]))

# 4.8
w("<h3>4.8 Análisis sintáctico</h3>")
w(bloque("Qué decir", "<p>Es un analizador <b>descendente recursivo</b>: hay <b>una función por cada no terminal</b> "
         "(<code>_seleccionar</code>, <code>_expresion</code>, <code>_termino</code>, <code>_factor</code>…) y una "
         "función <code>_consumir(tipo)</code> que compara el token actual con el esperado. Mientras analiza "
         "construye dos árboles:</p><ul>"
         "<li><b>Árbol de derivación</b>: todos los no terminales y tokens (sirve para demostrar que la cadena "
         "pertenece a la gramática).</li>"
         "<li><b>AST (árbol sintáctico abstracto)</b>: solo lo esencial; es lo que usa el análisis semántico.</li></ul>"
         "<p><b>Modo pánico</b>: si encuentra un token inesperado, apila el error con «se esperaba X y se encontró Y», "
         "descarta tokens hasta el siguiente <code>;</code> (o una palabra que inicia sentencia) y continúa. Así "
         "reporta todos los errores de una sola vez.</p>"))
w(img("derivacion_filtro.png", "62%", "Árbol de derivación de la condición «precio &gt;= 100 Y categoria = \"libros\"»: "
      "el Y queda dentro de &lt;termino&gt; (documento p. 38)."))
w(tabla(["Código", "Qué atrapa", "Ejemplo"], [
    ["E201", "Token faltante o inesperado", "<code>SELECCIONAR * productos DE …</code> → «se esperaba DE»"],
    ["E202", "Sentencia sin «;»", "<code>ELIMINAR DE p DONDE precio &lt; 5</code> (sin ;)"],
    ["E203", "Sentencia no reconocida", "<code>MOSTRAR productos;</code>"],
    ["E204", "Falta un valor", "<code>DONDE precio &gt;;</code>"],
], ["10%", "30%", "60%"]))

# 4.9
w('<h3>4.9 Análisis semántico (lo nuevo de este avance)</h3>')
w(bloque("Qué decir", "<p>La sintaxis puede estar bien y aun así el programa no tener sentido. El analizador "
         "semántico recorre las sentencias <b>en orden</b> (una colección debe declararse antes de usarse):</p><ul>"
         "<li>Con <code>USAR</code> y <code>CREAR COLECCION</code> <b>inserta</b> símbolos en la tabla.</li>"
         "<li>En <code>INSERTAR</code>, <code>SELECCIONAR</code>, <code>ACTUALIZAR</code> y <code>ELIMINAR</code> "
         "<b>busca</b> la colección y los campos y compara tipos con <code>tipo_de</code>.</li>"
         "<li>Si una colección no tiene esquema, acepta cualquier campo y solo da una <b>advertencia</b>, porque "
         "MongoDB admite documentos flexibles.</li>"
         "<li>Analiza solo las sentencias que pasaron el análisis sintáctico, así se reportan los errores de todas "
         "las fases en una ejecución.</li></ul>"))
w(tabla(["Código", "Validación", "Ejemplo que la viola"], [
    ["E301", "Base de datos activa", "<code>SELECCIONAR * DE productos;</code> sin <code>USAR</code> antes"],
    ["E302", "Colección declarada", "<code>SELECCIONAR * DE clientes;</code> (no se creó)"],
    ["E303", "Campo existente", "<code>DONDE stock &gt; 5</code> (no está en el esquema)"],
    ["E304", "Tipos compatibles", "<code>precio = \"barato\"</code>; <code>activo &gt; VERDADERO</code>; FECHA inválida"],
    ["E305", "Operaciones seguras", "<code>ELIMINAR DE productos;</code> sin DONDE (usar TODO si es intencional)"],
    ["E306", "Función válida para el tipo", "<code>SUMA(nombre)</code> con nombre TEXTO"],
    ["E307", "Agrupación coherente", "<code>categoria, SUMA(precio)</code> sin <code>AGRUPAR POR categoria</code>"],
    ["E308", "Límite válido", "<code>LIMITE 0</code>, <code>LIMITE -3</code>, <code>LIMITE 2.5</code>"],
    ["E309", "Duplicados", "Colección o campo declarado dos veces; clave repetida; alias repetido"],
    ["E310", "Rango de ENTRE", "<code>precio ENTRE 50 Y 10</code>"],
    ["W301", "Colección sin esquema (advertencia)", "<code>CREAR COLECCION logs;</code>"],
    ["W302", "Colección creada al insertar (advertencia)", "<code>INSERTAR EN eventos …</code> sin crearla"],
    ["W303", "Operación masiva con TODO (advertencia)", "<code>ELIMINAR DE productos TODO;</code>"],
], ["10%", "32%", "58%"]))
w('<h4>El ejemplo de la propuesta: errores de tres fases</h4>')
w(pre(open(os.path.join(COD, "ejemplos", "errores", "01_varios_errores.docql"), encoding="utf-8").read().strip()))
w(pre(VARIOS))
w(bloque("Qué decir sobre la pila", "<p>El orden de apilado sigue el orden de las fases: primero el léxico apila "
         "<b>E101</b> (línea 5), luego el sintáctico <b>E201</b> (línea 2) y por último el semántico <b>E303</b> "
         "(línea 3) y <b>E305</b> (línea 4). Por eso E305 queda en la <b>cima</b> y E101 en la <b>base</b>. Al final "
         "se desapila y el reporte se ordena por línea. Es exactamente el ejemplo de la propuesta.</p>", "clave"))

# ================================================================ 5. demo
w('<h2>5. Demostración en vivo (guion)</h2>')
w('<p>Abrir una terminal en <code>Avances\\Avance2_12-24nov\\codigo</code>. En Windows se usa <code>py</code> '
  '(no <code>python</code>). Requiere Python 3.10 o superior; no hay que instalar nada.</p>')
pasos = [
    ("Paso 1 · Tokens con el estado del autómata",
     "«Cada lexema trae el estado final del AFD que lo reconoció: USAR terminó en q129, un identificador en q1.»",
     "py docql.py ejemplos/01_tienda.docql --tokens", TOKENS),
    ("Paso 2 · Traza del autómata", "«Aquí se ve el recorrido carácter por carácter.»",
     "py docql.py --traza SELECCIONAR selecto", TRAZA),
    ("Paso 3 · Errores léxicos (y sintácticos en cascada)",
     "«El léxico no se detiene: reporta los 5 errores léxicos; los sintácticos aparecen porque la sentencia quedó "
     "incompleta.»", "py docql.py ejemplos/errores/02_lexicos.docql", LEX),
    ("Paso 4 · Errores sintácticos y modo pánico",
     "«Siete errores en una sola ejecución; la línea 11 se analiza bien aunque la 10 no tenía punto y coma.»",
     "py docql.py ejemplos/errores/03_sintacticos.docql --pila", SIN),
    ("Paso 5 · Árbol sintáctico (AST)", "«Así queda la consulta SELECCIONAR después del análisis sintáctico.»",
     "py docql.py ejemplos/01_tienda.docql --arbol", ARBOL),
    ("Paso 6 · Tabla de símbolos", "«El semántico la llenó con la base, la colección y sus campos con tipo.»",
     "py docql.py ejemplos/01_tienda.docql --simbolos", SIMB),
    ("Paso 7 · Errores semánticos", "«Catorce errores semánticos, uno por cada validación.»",
     "py docql.py ejemplos/errores/04_semanticos.docql", SEM),
    ("Paso 8 · Advertencias (no bloquean)",
     "«Las colecciones sin esquema solo dan advertencia: el programa sigue siendo válido.»",
     "py docql.py ejemplos/05_sin_esquema.docql", SINESQ),
    ("Paso 9 · Pila de tres fases", "«El ejemplo de la propuesta, exacto.»",
     "py docql.py ejemplos/errores/01_varios_errores.docql --pila", VARIOS),
    ("Paso 10 · Pruebas automáticas", "«35 pruebas: autómata, léxico, sintáctico, semántico y pila.»",
     "py -m unittest -v", "Ran 35 tests in 0.05s\n\nOK"),
]
for t, decir, cmd, salida in pasos:
    w('<div style="break-inside: avoid">' + f'<h4>{t}</h4><p><i>{html.escape(decir)}</i></p>' + pre(cmd, "cmd")
      + pre(salida) + "</div>")

# ================================================================ 6. preguntas
w('<h2>6. Preguntas probables y cómo responderlas</h2><div class="qa">')
QA = [
    ("¿De qué gramática emana su lenguaje?",
     "De dos: una regular (tipo 3) para los tokens y una libre de contexto (tipo 2) para las sentencias. Las "
     "restricciones de contexto (tipo 1) no se escriben en la gramática: las valida el análisis semántico."),
    ("¿Por qué no es regular todo el lenguaje?",
     "Porque hay estructuras anidadas (paréntesis en condiciones, llaves en documentos) que requieren contar "
     "aperturas y cierres; un autómata finito no tiene memoria para eso, se necesita un autómata de pila."),
    ("¿Cómo reconocen las palabras reservadas?",
     "Con el propio autómata: cada palabra es un camino de estados desde q0 (árbol de prefijos, q19–q208). El "
     "estado final decide si es palabra reservada o identificador; nunca comparamos el lexema contra una lista."),
    ("¿Cuántos estados tiene su autómata y cuáles son de aceptación?",
     "209: q0–q18 generales y q19–q208 de palabras reservadas. No finales: q0, q3, q5 y q10. Todos los demás "
     "aceptan algún token (los del trie aceptan la palabra o IDENTIFICADOR)."),
    ("¿Qué pasa con «selecto» o «SEL»?",
     "Recorren el camino de SELECCIONAR mientras coincide; en cuanto llega una letra que no continúa la palabra se "
     "pasa a q1 y se aceptan como IDENTIFICADOR."),
    ("¿Qué es la «subcadena más larga»?",
     "El autómata sigue avanzando mientras exista transición y emite el token del último estado; así «>=» es un "
     "solo operador y no «>» seguido de «=»."),
    ("¿Por qué su gramática es LL(1)?",
     "Porque eliminamos la recursión por la izquierda (expresión y término se escriben como repeticiones), "
     "factorizamos CONTAR y cada alternativa empieza con un token distinto: un token de anticipación basta."),
    ("¿Cómo resuelven la precedencia de NO, Y y O?",
     "Con la gramática: <expresion> maneja O, <termino> maneja Y y <factor> maneja NO y los paréntesis. NO se "
     "evalúa primero, luego Y, al final O."),
    ("¿Cómo saben que el Y de ENTRE no es el Y lógico?",
     "La regla <comparacion> ::= <campo> ENTRE <valor> Y <valor> consume ese Y dentro de la comparación; el "
     "parser nunca lo ve como operador lógico."),
    ("¿Qué diferencia hay entre el árbol de derivación y el AST?",
     "El de derivación muestra todos los no terminales y tokens de la gramática; el AST solo guarda lo necesario "
     "para las siguientes fases (por ejemplo, «Comparación >= con campo precio y valor 100»)."),
    ("¿Qué hace el modo pánico?",
     "Al encontrar un error sintáctico, lo apila y descarta tokens hasta el siguiente «;» o una palabra que inicia "
     "sentencia; luego continúa. Así se reportan todos los errores en una ejecución."),
    ("¿Cómo está implementada la tabla de símbolos?",
     "Como un diccionario de diccionarios (tablas hash) por ámbito: Global → bases; base → colecciones; "
     "base.colección → campos con tipo; consulta → alias. Operaciones insertar, buscar, tipo_de y existe."),
    ("¿Por qué una pila para los errores?",
     "Porque cada fase apila en orden y la cima permite saber el último error (para no repetirlo en cascada). Al "
     "final se desapila todo y se ordena por línea; si no quedan errores, se puede pasar a generar código."),
    ("¿Las advertencias impiden traducir?",
     "No. vacia() solo cuenta errores; las advertencias (W301–W303) se muestran, pero el programa es válido."),
    ("¿Qué valida el semántico que MongoDB no valida?",
     "Que la colección y el campo existan, que los tipos coincidan, que las funciones sean válidas para el tipo, "
     "que la agrupación sea coherente y que no se borre o actualice toda una colección sin DONDE."),
    ("¿Por qué ELIMINAR sin DONDE es error?",
     "Para evitar borrar toda la colección por accidente. Si es intencional se escribe la palabra TODO y queda "
     "solo como advertencia (W303)."),
    ("¿Cómo prueban que funciona?",
     "Con 35 pruebas automáticas (unittest) y 9 programas de ejemplo, 4 de ellos con errores de cada fase; además, "
     "todas las salidas del documento se generaron ejecutando el programa."),
    ("¿Qué falta para el final?",
     "Avance 3 (1-dic): código intermedio en cuádruplos y traducción a comandos de MongoDB. Final (3-dic): IDE "
     "gráfico, pruebas integrales y entrega."),
]
for q, a in QA:
    w(f"<h4>{html.escape(q)}</h4><p>{html.escape(a)}</p>")
w("</div>")

# ================================================================ 7. glosario
w('<h2 class="salto">7. Glosario rápido</h2>')
w(tabla(["Término", "Significado en DOCQL"], [
    ["Lexema", "Secuencia de caracteres del programa (por ejemplo «precio»)."],
    ["Token", "Categoría del lexema más sus datos: tipo, valor, línea, columna y estado del AFD."],
    ["AFD", "Autómata finito determinista M = (Q, Σ, δ, q0, F); en DOCQL tiene 209 estados."],
    ["δ (delta)", "Función de transición: dado un estado y un carácter, da el siguiente estado."],
    ["Estado de aceptación", "Estado donde el lexema leído es un token válido (doble círculo)."],
    ["Trie / árbol de prefijos", "Forma de los 190 estados de las palabras reservadas: un estado por prefijo."],
    ["Subcadena más larga", "El scanner avanza mientras pueda; emite el token más largo posible."],
    ["Gramática G = (N, T, P, S)", "No terminales, terminales, reglas de producción y símbolo inicial."],
    ["BNF", "Notación de las reglas: ::= define, | separa alternativas, ε es vacío."],
    ["Diagrama sintáctico", "Dibujo de una regla: óvalos = terminales, rectángulos = no terminales."],
    ["LL(1)", "Se analiza de izquierda a derecha, por la izquierda, con 1 token de anticipación."],
    ["Descendente recursivo", "Una función por no terminal que se llaman entre sí."],
    ["Árbol de derivación", "Árbol con todos los no terminales y tokens de la derivación."],
    ["AST", "Árbol sintáctico abstracto: solo la estructura esencial."],
    ["Modo pánico", "Recuperación: descartar tokens hasta «;» y continuar."],
    ["Tabla de símbolos", "Diccionario por ámbitos con bases, colecciones, campos (con tipo) y alias."],
    ["Ámbito", "Contexto de un símbolo: Global, una base, una colección o una consulta."],
    ["Pila de errores", "Estructura LIFO con los errores de todas las fases (código, fase, línea, columna, mensaje)."],
    ["Advertencia (W)", "Aviso que no impide la traducción."],
    ["Cuádruplo", "(operador, arg1, arg2, resultado): código intermedio del Avance 3."],
], ["28%", "72%"]))

# ================================================================ 8. checklist
w("<h2>8. Lista de verificación antes de la revisión</h2>")
w("<ul>"
  "<li>☐ Llevar <code>Avance2_Memoria_DOCQL.pdf</code> abierto (o impreso) y esta guía.</li>"
  "<li>☐ Probar en la computadora que se usará: <code>py --version</code> (3.10 o superior) y "
  "<code>py -m unittest</code> en la carpeta <code>codigo</code> (debe decir OK).</li>"
  "<li>☐ Tener la terminal abierta en <code>Avances\\Avance2_12-24nov\\codigo</code> y los comandos de la sección 5 "
  "a la mano.</li>"
  "<li>☐ Cada integrante sabe explicar su bloque y al menos tres preguntas de la sección 6.</li>"
  "<li>☐ Todos pueden explicar <b>por qué</b> las palabras reservadas se reconocen con estados del autómata.</li>"
  "<li>☐ Anotar en la bitácora (sección 6 de la memoria) las observaciones del docente de esta revisión.</li>"
  "</ul>")

documento = ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Guía Avance 2 DOCQL</title>'
             f"<style>{CSS}</style></head><body>{''.join(S)}</body></html>")
salida_html = os.path.join(AV, "guia_avance2.html")
with open(salida_html, "w", encoding="utf-8") as f:
    f.write(documento)
salida_pdf = os.path.join(AV, "Guia_Exposicion_Avance2.pdf")
subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={salida_pdf}", "file:///" + salida_html.replace("\\", "/")],
               check=True, capture_output=True)
os.remove(salida_html)
print("Guía:", salida_pdf)
