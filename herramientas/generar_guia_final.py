"""Genera la GUÍA PARA LA EXPOSICIÓN FINAL del proyecto DOCQL (HTML -> PDF con Microsoft Edge).

    py herramientas/generar_guia_final.py

Salida: Guia_Exposicion_Final.pdf (carpeta PROYECTO FINAL).
Las salidas de la demostración se obtienen ejecutando el programa final; la salida de MongoDB
real se toma de docs/mongodb/ (py herramientas/probar_mongo.py).
"""

import html
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from docql import compilar  # noqa: E402
from docql.motor import MotorMemoria  # noqa: E402

DIAG = os.path.join(RAIZ, "docs", "diagramas")
CAPT = os.path.join(RAIZ, "docs", "capturas")
EVID = os.path.join(RAIZ, "docs", "mongodb")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CSS = re.search(r'CSS = """(.*?)"""', open(os.path.join(RAIZ, "herramientas", "generar_guia.py"),
                                           encoding="utf-8").read(), re.S).group(1)
CSS += """
.equipo { display:flex; justify-content:center; gap:26px; margin-top:18px; }
.equipo div { text-align:center; font-size:10pt; }
.equipo img { width:92px; height:92px; border-radius:50%; object-fit:cover; border:3px solid #1F3864; }
.logos { display:flex; justify-content:space-between; align-items:center; }
"""


def ruta_url(*p):
    return "file:///" + os.path.join(*p).replace("\\", "/")


def img(ruta, ancho="100%", pie=""):
    return (f'<figure><img src="{ruta_url(ruta)}" style="width:{ancho};border:1px solid #BFCBE0"/>'
            + (f"<figcaption>{pie}</figcaption>" if pie else "") + "</figure>")


def pre(t, clase=""):
    return f'<pre class="{clase}">{html.escape(t)}</pre>'


def tabla(enc, filas, anchos=None):
    col = "".join(f'<col style="width:{a}">' for a in anchos) if anchos else ""
    h = "".join(f"<th>{c}</th>" for c in enc)
    cuerpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas)
    return f'<table><colgroup>{col}</colgroup><thead><tr>{h}</tr></thead><tbody>{cuerpo}</tbody></table>'


def caja(titulo, contenido, tipo="decir"):
    return f'<div class="caja {tipo}"><div class="etq">{titulo}</div>{contenido}</div>'


def c(t):
    return f"<code>{html.escape(t)}</code>"


def leer(*p):
    with open(os.path.join(RAIZ, *p), encoding="utf-8") as f:
        return f.read()


# ================================================================ datos reales
R = compilar(leer("ejemplos", "01_tienda.docql"))
R_AGR = compilar(leer("ejemplos", "02_agrupacion.docql"))
R_ERR = compilar(leer("ejemplos", "errores", "01_varios_errores.docql"))
N_PRUEBAS = re.search(r"Ran (\d+) tests", subprocess.run(
    [sys.executable, "-m", "unittest"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
    env=dict(os.environ, PYTHONIOENCODING="utf-8")).stderr).group(1)
TOKENS = "\n".join(R.reporte_tokens().split("\n")[:9])
CUAD = "\n".join(str(q) for q in R.cuadruplos if q.sentencia == 3)
FIND = R.comandos[-1][2]
MOTOR = MotorMemoria()
SAL_MOTOR = [s for _, _, s in MOTOR.ejecutar(R_AGR.cuadruplos)][3]
MONGO_01 = open(os.path.join(EVID, "01_tienda.txt"), encoding="utf-8").read().strip() \
    if os.path.exists(os.path.join(EVID, "01_tienda.txt")) else "(ejecute herramientas/probar_mongo.py)"
PILA = R_ERR.reporte_pila()
CONSULTA = open(os.path.join(EVID, "consulta_separada.txt"), encoding="utf-8").read().strip() \
    if os.path.exists(os.path.join(EVID, "consulta_separada.txt")) else "(ejecute herramientas/probar_mongo.py)"
N_PAG_MEMORIA = None
try:
    import pymupdf
    N_PAG_MEMORIA = len(pymupdf.open(os.path.join(RAIZ, "Memoria_Proyecto_DOCQL.pdf")))
    N_PAG_MANUAL = len(pymupdf.open(os.path.join(RAIZ, "docs", "Manual_Usuario_DOCQL.pdf")))
except Exception:
    N_PAG_MANUAL = None

S = []
w = S.append
EQUIPO = [("bautista", "Bautista Rojas", "Víctor Benjamín"), ("boyzo", "Boyzo Rodríguez", "Alondra Yaneli"),
          ("hernandez", "Hernández Luna", "Diego Leonardo"), ("zarza", "Zarza Rojas", "Javier")]

# ================================================================ portada
fotos = "".join(f'<div><img src="{ruta_url(RAIZ, "recursos", "fotos", k + ".jpg")}"/><br><b>{a}</b><br>{n}</div>'
                for k, a, n in EQUIPO if os.path.exists(os.path.join(RAIZ, "recursos", "fotos", k + ".jpg")))
w(f'''<div class="portada">
<div class="logos"><img src="{ruta_url(RAIZ, "recursos", "logos", "tecnm.png")}" style="height:66px"/>
<img src="{ruta_url(RAIZ, "recursos", "logos", "itc.png")}" style="height:80px"/></div>
<div class="inst">TECNOLÓGICO NACIONAL DE MÉXICO</div>
<div class="esc">INSTITUTO TECNOLÓGICO DE CELAYA</div>
<div class="mini">Ingeniería en Sistemas Computacionales · Lenguajes y Autómatas II · Docente: Ricardo González González</div>
<h1>Guía para la exposición final</h1>
<div class="sub">DOCQL 1.0 — lenguaje de consultas en español traducido a MongoDB</div>
<p style="text-align:center;margin-top:8px">Entrega final · martes 1 de diciembre de 2026</p>
<div class="equipo">{fotos}</div>
</div>
<h3>Cómo usar esta guía</h3>
<ul>
<li><b>1.</b> DOCQL en un minuto · <b>2.</b> qué se entrega · <b>3.</b> lo que pidió el docente y dónde está.</li>
<li><b>4.</b> Orden de la exposición (≈ 20 minutos) · <b>5.</b> explicación de cada tema con cuadros de colores:
  <span style="background:#EAF1FB;padding:0 4px">qué decir</span>,
  <span style="background:#FFF6D6;padding:0 4px">conceptos clave</span>,
  <span style="background:#E7F3E2;padding:0 4px">qué mostrar</span> y
  <span style="background:#FCE9E1;padding:0 4px">si preguntan…</span></li>
<li><b>6.</b> Preparación y guion de la demostración en vivo (incluye MongoDB real) · <b>7.</b> plan B si algo falla.</li>
<li><b>8.</b> Preguntas probables · <b>9.</b> lista de verificación.</li>
</ul>''')

# ================================================================ 1
w('<h2 class="salto">1. DOCQL en un minuto</h2>')
w(caja("Qué decir (memorizar)", '''<p>«DOCQL es un lenguaje de consultas <b>con apariencia de SQL y palabras en
español</b> que se <b>traduce a comandos de MongoDB</b> y que <b>valida antes de ejecutar</b> lo que MongoDB no
valida: que existan las colecciones y los campos, que coincidan los tipos y que no se borre una colección completa por
accidente.</p>
<p>Emana de una <b>gramática regular (tipo 3)</b> para los tokens, reconocidos por un <b>autómata finito
determinista de 209 estados</b> carácter por carácter, y de una <b>gramática libre de contexto (tipo 2)</b> para las
sentencias, reconocidas por un <b>analizador descendente recursivo LL(1)</b>. El <b>análisis semántico</b> usa la
<b>tabla de símbolos</b>, conectada con las tres fases, y todos los errores se acumulan en una <b>pila de
errores</b>. Un programa válido se convierte en <b>cuádruplos</b> (código intermedio) y de ahí en <b>comandos de
MongoDB</b>, que se pueden ejecutar en un motor en memoria o <b>en un servidor MongoDB real</b>, donde se crean de
verdad la base, las colecciones con su esquema y los documentos.»</p>'''))
w(img(os.path.join(DIAG, "arquitectura.png"), "44%", "Arquitectura: fases, tabla de símbolos y pila de errores."))

# ================================================================ 2
w('<h2 class="salto">2. Qué se entrega</h2>')
w(tabla(["Entregable", "Archivo / carpeta", "Para qué"], [
    ["Programa", c("Ejecutable/DOCQL.exe"), "Interfaz completa; no requiere instalar Python."],
    ["Documento técnico", c("Memoria_Proyecto_DOCQL.pdf") + (f" ({N_PAG_MEMORIA} págs.)" if N_PAG_MEMORIA else ""),
     "Memoria en formato de práctica del TecNM (también .docx)."],
    ["Manual de usuario", c("docs/Manual_Usuario_DOCQL.pdf") + (f" ({N_PAG_MANUAL} págs.)" if N_PAG_MANUAL else ""),
     "Lo abre Información → Help (F1)."],
    ["Código fuente", c("docql/") + ", " + c("docql_ide.py") + ", " + c("docql_info.py") + ", " + c("docql.py"),
     "Léxico, sintáctico, semántico, tabla de símbolos, pila, cuádruplos, generador, motor y conector MongoDB."],
    ["Pruebas", c("tests/test_docql.py"), f"{N_PRUEBAS} pruebas automáticas (una usa el servidor MongoDB real)."],
    ["Ejemplos", c("ejemplos/"), "5 programas correctos y 5 con errores de cada fase."],
    ["Avances", c("Avances/"), "Avances 1 (19-nov), 2 (24-nov) y 3 (26-nov) con su código y guías."],
    ["Evidencia MongoDB", c("docs/mongodb/"), "Salida real del servidor para cada ejemplo."],
], ["18%", "40%", "42%"]))

# ================================================================ 3
w("<h2>3. Lo que pidió el docente y dónde está</h2>")
w(tabla(["Fecha", "Lo que pidió", "Dónde está"], [
    ["12-nov (audio)", "Gramática (tipo de Chomsky) y sus características, alfabeto, reglas de producción, símbolos, "
                       "subconjunto, diagramas sintácticos y BNF, cronograma, memoria en formato de práctica, casos "
                       "de uso por análisis, tabla de símbolos, pila de errores y autómatas carácter por carácter.",
     "Memoria 5.2–5.8 (p. 11–35), 5.10–5.12, cronograma (p. 69) y bitácora (p. 71)."],
    ["17-nov (agenda)", "Sustento formal, definición formal, estructuras de soporte, generación de lexemas, "
                        "autómatas de tokenización y arquitectura del scanner.", "Memoria 5.2–5.10 (p. 11–41)."],
    ["24-nov (revisión)", "ID de las palabras reservadas en la tabla de símbolos; flechas normales en el diagrama; "
                          "casos de uso de los 3 analizadores con captura de errores; tabla conectada con el léxico y "
                          "el sintáctico.", "Memoria 5.8 (p. 32–35), arquitectura (p. 8), casos de uso (p. 39–49)."],
    ["26-nov (entrega)", "Menú para modificar o cargar un archivo de texto; tabla de símbolos visible; consola con "
                         "errores o resultado de la consulta; botón Información desplegable con portada (logos, "
                         "docente, fotos), PDF técnico con descarga y Help.", "Programa y memoria 5.15 Interfaz (p. 60–66)."],
    ["Final", "Que se cree la base de datos.", "Botón MongoDB (F7): servidor real (memoria p. 56–58)."],
], ["14%", "54%", "32%"]))

# ================================================================ 4
w('<h2 class="salto">4. Orden de la exposición (≈ 20 minutos)</h2>')
w("<p>Reparto sugerido por áreas; ajústenlo como acuerde el equipo. La columna «Apoyo» indica qué paso de la demostración (sección 6) acompaña cada bloque.</p>")
w(tabla(["#", "Bloque", "Min.", "Quién", "Apoyo"], [
    ["1", "Presentación: Información → Portada; DOCQL en un minuto", "2", "Integrante A", "Sección 1, demo paso 1"],
    ["2", "Gramática: tipo 3 + tipo 2, G = (N,T,P,S), BNF y un diagrama sintáctico", "2.5", "Integrante A",
     "Memoria p. 11–22"],
    ["3", "Autómata y scanner: palabras reservadas por estados; pestaña AFD", "3", "Integrante B", "Demo pasos 2–3"],
    ["4", "Tabla de símbolos conectada y pila de errores", "2.5", "Integrante B", "Demo pasos 4 y 7"],
    ["5", "Análisis sintáctico y semántico: árboles, modo pánico, validaciones", "2.5", "Integrante C", "Demo paso 7"],
    ["6", "Código intermedio y traducción a MongoDB", "2", "Integrante C", "Demo paso 5"],
    ["7", "Ejecución: motor en memoria (F6) y MongoDB real (F7) + mongosh", "3", "Integrante D", "Demo pasos 6 y 8"],
    ["8", "Interfaz: cargar .txt, consola, Información (PDF y Help); pruebas y cierre", "2.5", "Integrante D",
     "Demo pasos 9–10"],
], ["4%", "50%", "6%", "15%", "25%"]))

# ================================================================ 5
w('<h2 class="salto">5. Explicación de cada tema</h2>')
w("<h3>5.1 Gramática y definición formal</h3>")
w(caja("Qué decir", "<p>Nivel léxico: <b>gramática regular (tipo 3)</b>, cada token es una expresión regular y lo "
       "reconoce un autómata finito. Nivel sintáctico: <b>libre de contexto (tipo 2)</b>, porque hay anidamiento "
       "(paréntesis, llaves, corchetes) que requiere una pila. Las reglas de contexto («la colección debe existir», "
       "«el tipo debe coincidir») las valida el <b>semántico</b> con la tabla de símbolos. G = (N, T, P, S): 40 no "
       "terminales, los tokens como terminales, 40 reglas BNF y S = &lt;programa&gt;. Es <b>LL(1)</b>: sin "
       "recursión izquierda y factorizada.</p>"))
w("<h3>5.2 Autómata y scanner</h3>")
w(caja("Qué decir", "<p>AFD de <b>209 estados</b>: q0–q18 generales y q19–q208 para las 38 palabras reservadas, que "
       "son <b>caminos de estados</b>. El scanner avanza carácter por carácter (subcadena más larga) y el <b>estado "
       "final</b> decide el token; nunca compara el lexema contra una lista. Si se bloquea en un estado no final "
       "apila un error léxico (E101–E105) y sigue.</p>"))
w(caja("Qué mostrar: tokens con su estado y su ID", pre(TOKENS), "mostrar"))
w("<h3>5.3 Tabla de símbolos y pila de errores</h3>")
w(caja("Conceptos clave", "<ul><li><b>Palabras reservadas</b> precargadas con ID 1–38 (el léxico consulta el ID).</li>"
       "<li><b>Identificadores</b> con ID 39+: los inserta el léxico; el sintáctico registra su rol (base, colección, "
       "campo, alias).</li><li><b>Declaraciones</b> por ámbito: las inserta el semántico, con el mismo ID.</li>"
       "<li><b>Pila de errores</b> LIFO: todas las fases apilan; se desapila al final ordenada por línea; si tiene "
       "errores no se genera código.</li></ul>", "clave"))
w(caja("Qué mostrar: la pila del ejemplo de la propuesta", pre(PILA), "mostrar"))
w('<h3 class="salto">5.4 Sintáctico y semántico</h3>')
w(caja("Qué decir", "<p>El sintáctico es <b>descendente recursivo</b> (una función por no terminal); construye el "
       "árbol de derivación y el AST y se recupera en <b>modo pánico</b> sincronizando en «;». El semántico recorre "
       "en orden y valida base activa, colección y campo existentes, tipos, operaciones seguras (DONDE o TODO), "
       "funciones, agrupación, LIMITE, duplicados y ENTRE (E301–E310, W301–W303).</p>"))
w("<h3>5.5 Código intermedio y traducción</h3>")
w(caja("Qué decir", "<p>Cada sentencia válida se convierte en <b>cuádruplos</b> (operador, arg1, arg2, resultado) con "
       "temporales t (condiciones), r (resultados), d (documentos), e (esquemas) y s (asignaciones). El generador "
       "solo lee los cuádruplos y arma el comando de MongoDB: comparaciones → filtro con $and/$or/$nor; FIND + PROJ + "
       "SORT + LIMIT → find().sort().limit(); AGGR + GROUP + funciones → aggregate().</p>"))
w(caja("Qué mostrar", pre("SELECCIONAR nombre, precio DE productos DONDE precio >= 100 Y categoria = \"libros\"\n"
                          "ORDENAR POR precio DESC LIMITE 5;\n\n" + CUAD + "\n\n=> " + FIND), "mostrar"))
w("<h3>5.6 Ejecución: motor en memoria y MongoDB real</h3>")
w(tabla(["", "F6 · Motor en memoria", "F7 · MongoDB real"], [
    ["Qué hace", "Interpreta los cuádruplos dentro del programa", "Ejecuta el script con mongosh en el servidor"],
    ["¿Se guardan los datos?", "No: se pierden al cerrar", "Sí: la base, las colecciones (con $jsonSchema) y los "
                                                            "documentos quedan en el servidor"],
    ["Requiere", "Nada", "MongoDB Server y mongosh"],
    ["Uso", "Probar sin servidor", "Demostrar la base de datos real"],
], ["22%", "39%", "39%"]))
w(caja("Conceptos clave", "<p>El script que se envía a MongoDB imprime «> línea N» antes de cada sentencia, protege "
       "cada una con try/catch y no falla si la colección ya existe. Los 5 ejemplos se ejecutaron en MongoDB 9.0.8 "
       "sin errores y los resultados coinciden con el motor en memoria. El validador que genera CREAR COLECCION "
       "<b>rechaza</b> en el servidor documentos con tipos incorrectos.</p>", "clave"))
w(img(os.path.join(CAPT, "ide_mongodb.png"), "92%", "Ejecución en el servidor MongoDB real (F7)."))
w("<h3>5.7 Interfaz</h3>")
w(caja("Qué decir", "<p>Menú Archivo para <b>abrir, modificar o cargar un archivo de texto</b> (.docql o .txt); "
       "botón <b>Tabla de símbolos</b>; <b>consola</b> con los errores o el resultado de las consultas; botón "
       "<b>ⓘ Información</b> con lista desplegable: <b>Portada</b> (logos, docente, equipo con fotos), <b>Documento "
       "técnico</b> en PDF dentro del programa con descarga, y <b>Help</b> (manual de usuario, F1).</p>"))
w(img(os.path.join(CAPT, "info_menu.png"), "92%", "Botón Información con sus tres opciones."))

# ================================================================ 6 demo
w('<h2 class="salto">6. Demostración en vivo</h2>')
w(caja("Preparación (antes de entrar)", "<ol>"
       "<li>Verificar que el servicio <b>MongoDB</b> esté iniciado (Servicios de Windows → MongoDB → Iniciar).</li>"
       "<li>Empezar con bases limpias: en una terminal <code>mongosh</code>, luego <code>use tienda</code>, "
       "<code>db.dropDatabase()</code> (y lo mismo con <code>celaya</code> y <code>monitoreo</code>).</li>"
       "<li>Abrir <code>Ejecutable\\DOCQL.exe</code> (tarda unos 10 s la primera vez) y dejar una terminal con "
       "<code>mongosh</code> abierta aparte.</li>"
       "<li>En DOCQL: menú <b>MongoDB → Probar conexión</b> → debe decir «Conectado a MongoDB 9.0.8».</li></ol>",
       "clave"))
pasos = [
    ("1 · Portada", "Información ▾ → Portada del proyecto.", "Logos, docente y equipo con fotos.", None),
    ("2 · Tokens", "Archivo → Ejemplos → 01_tienda.docql; F5; pestaña Tokens.",
     "Cada token con el estado final del AFD y su ID en la tabla.", None),
    ("3 · Autómata", "Pestaña AFD; escribir SELECCIONAR y luego selecto; «Recorrer AFD».",
     "SELECCIONAR termina en q208 (PR_SELECCIONAR); selecto pasa a q1 (IDENTIFICADOR).", None),
    ("4 · Tabla de símbolos", "Botón Tabla de símbolos.", "Declaraciones, identificadores con rol y palabras "
     "reservadas con ID 1–38.", None),
    ("5 · Cuádruplos y traducción", "Pestañas Cuádruplos y Traducción.", "Los cuádruplos de la consulta y el find().",
     None),
    ("6 · Motor en memoria", "Archivo → Ejemplos → 02_agrupacion.docql; F6.",
     "La consola muestra el resultado de cada consulta:", SAL_MOTOR),
    ("7 · Errores", "Archivo → Ejemplos → errores/01_varios_errores.docql; F5; pestaña Pila de errores.",
     "Errores de tres fases en una ejecución; E305 en la cima y E101 en la base.", None),
    ("8 · MongoDB real", "Volver a 01_tienda.docql; F7. En la terminal: show dbs → use tienda → db.productos.find(). "
     "Luego insertar un documento con tipos incorrectos para ver el rechazo del validador.",
     "Salida real del servidor:", MONGO_01),
    ("8b · Insertar y consultar aparte", "Archivo → Ejemplos → mongodb/01_insertar_alumnos.docql; F7. Después "
     "mongodb/02_consultar_alumnos.docql (solo SELECCIONAR); F7; pestaña Resultados.",
     "MongoDB regresa los alumnos con calificación ≥ 8.5; DOCQL leyó del servidor la colección y su esquema:", CONSULTA),
    ("9 · Cargar archivo de texto", "Archivo → Cargar archivo de texto y analizar (un .txt con sentencias).",
     "Se analiza y ejecuta de inmediato; resultado en la consola.", None),
    ("10 · Documento técnico y Help", "Información ▾ → Documento técnico (PDF): cambiar de página, ⬇ Descargar. "
     "Luego Help (F1).", "El PDF completo dentro del programa y el manual de usuario.", None),
]
for t, accion, decir, salida in pasos:
    w('<div style="break-inside: avoid">' + f"<h4>Paso {t}</h4><p><b>Hacer:</b> {html.escape(accion)}</p>"
      f"<p><i>{html.escape(decir)}</i></p>" + (pre(salida) if salida else "") + "</div>")
w(pre('use tienda\ndb.productos.insertOne({ nombre: 1, precio: "x", categoria: "libros" })\n'
      '// MongoServerError: Document failed validation', "cmd"))

# ================================================================ 7 plan B
w("<h2>7. Plan B si algo falla</h2>")
w(tabla(["Problema", "Qué hacer"], [
    ["F7 dice «No se pudo conectar con MongoDB»", "Iniciar el servicio MongoDB (Servicios de Windows). Si no se "
                                                 "puede, mostrar F6 (motor en memoria) y la evidencia de la memoria "
                                                 "p. 56–58."],
    ["F7 dice «No se encontró mongosh»", "<code>winget install MongoDB.Shell</code>, o usar F6."],
    ["Los datos salen duplicados en MongoDB", "Se ejecutó dos veces el mismo programa (MongoDB sí guarda). Borrar "
                                              "la base con <code>db.dropDatabase()</code> y repetir."],
    ["DOCQL.exe no abre o Windows lo bloquea", "«Más información → Ejecutar de todas formas», o usar "
                                               "<code>iniciar_DOCQL.bat</code> / <code>py docql_ide.py</code>."],
    ["El PDF no se ve dentro del programa", "Botón «Abrir en visor externo»."],
    ["No hay computadora con la demo", "Mostrar las capturas de la memoria (sección 5.15) y la evidencia de MongoDB."],
], ["38%", "62%"]))

# ================================================================ 8 preguntas
w('<h2 class="salto">8. Preguntas probables y cómo responderlas</h2><div class="qa">')
QA = [
    ("¿De qué gramática emana su lenguaje?", "De una regular (tipo 3) para los tokens y una libre de contexto "
     "(tipo 2) para las sentencias; las restricciones de contexto las valida el semántico con la tabla de símbolos."),
    ("¿Cómo reconocen las palabras reservadas?", "Con el propio autómata: cada palabra es un camino de estados "
     "(q19–q208); el estado final decide si es palabra reservada o identificador. Después el léxico pide su ID a la "
     "tabla."),
    ("¿Para qué sirve la tabla de símbolos en cada fase?", "Léxico: ID de palabras reservadas e inserción de "
     "identificadores. Sintáctico: rol de cada identificador. Semántico: declarar y buscar colecciones y campos y "
     "comparar tipos. Generador: tipo_de para PARECIDO."),
    ("¿Por qué una pila para los errores?", "Cada fase apila en orden; la cima evita repetir errores en cascada; al "
     "final se desapila ordenada por línea y, si hay errores, no se genera código."),
    ("¿Qué son los cuádruplos y por qué usarlos?", "Código intermedio (operador, arg1, arg2, resultado). Separan el "
     "análisis del destino: el generador de MongoDB y el motor en memoria trabajan solo con los cuádruplos; se "
     "podría generar SQL sin cambiar los analizadores."),
    ("¿De verdad crea la base de datos?", "Sí, con F7: se ejecuta en un servidor MongoDB real y se crean la base, "
     "las colecciones con su validador $jsonSchema y los documentos; se puede comprobar con mongosh. F6 es solo una "
     "simulación en memoria."),
    ("¿Puedo consultar datos que insertaron antes, sin volver a crear la colección?", "Sí, con F7: DOCQL lee del "
     "servidor las colecciones y su esquema, los carga en la tabla de símbolos, valida la consulta y muestra lo que "
     "regresa MongoDB en la pestaña Resultados. Con F6 no, porque es una simulación en memoria."),
    ("¿Qué valida DOCQL que MongoDB no valida?", "Que la colección y los campos existan, los tipos, las funciones "
     "según el tipo, la agrupación y que no se borre o actualice todo sin DONDE. Además genera el validador que "
     "MongoDB sí aplica al insertar."),
    ("¿Por qué ELIMINAR sin DONDE es error?", "Para evitar borrar toda la colección por accidente; si es intencional "
     "se escribe TODO y queda como advertencia (W303)."),
    ("¿Qué pasa si ejecutan dos veces el programa en MongoDB?", "CREAR COLECCION detecta que ya existe y la "
     "conserva; los INSERTAR vuelven a insertar, como en cualquier base de datos."),
    ("¿Cómo probaron que funciona?", f"{N_PRUEBAS} pruebas automáticas (una contra el servidor real), 10 programas "
     "de ejemplo y la ejecución de los 5 ejemplos en MongoDB 9.0.8 sin errores."),
    ("¿El programa necesita instalar algo?", "DOCQL.exe no necesita Python. Para F7 se necesita MongoDB Server y "
     "mongosh (winget install MongoDB.Server / MongoDB.Shell)."),
    ("¿Qué mejorarían?", "Uniones entre colecciones ($lookup), índices, arreglos como valores y un resaltado de "
     "errores dentro del editor mientras se escribe."),
]
for q, a in QA:
    w(f"<h4>{html.escape(q)}</h4><p>{html.escape(a)}</p>")
w("</div>")

# ================================================================ 9 checklist
w("<h2>9. Lista de verificación</h2>")
w("<ul>"
  "<li>☐ Servicio MongoDB iniciado y «Probar conexión» correcto.</li>"
  "<li>☐ Bases tienda, celaya y monitoreo borradas antes de empezar.</li>"
  "<li>☐ DOCQL.exe abierto y una terminal con mongosh.</li>"
  f"<li>☐ <code>py -m unittest</code> en la carpeta del proyecto: OK ({N_PRUEBAS} pruebas).</li>"
  "<li>☐ Memoria (PDF) y esta guía a la mano; cada quien conoce su bloque y 3 preguntas.</li>"
  "<li>☐ Memoria y manual entregados también en Word/PDF si los piden por separado.</li>"
  "<li>☐ Anotar en la bitácora las observaciones del docente.</li></ul>")

documento = ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Guía exposición final DOCQL</title>'
             f"<style>{CSS}</style></head><body>{''.join(S)}</body></html>")
html_tmp = os.path.join(RAIZ, "guia_final_tmp.html")
with open(html_tmp, "w", encoding="utf-8") as f:
    f.write(documento)
salida = os.path.join(RAIZ, "Guia_Exposicion_Final.pdf")
subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={salida}", "file:///" + html_tmp.replace("\\", "/")], check=True, capture_output=True)
os.remove(html_tmp)
print("Guía:", salida)
