"""Genera el MANUAL DE USUARIO de DOCQL (HTML -> PDF con Microsoft Edge).

    py herramientas/generar_manual.py

Salida: docs/Manual_Usuario_DOCQL.pdf  (es el que abre Información → Help en el IDE)
Usa las capturas de docs/capturas (py herramientas/capturas_ide.py).
"""

import html
import os
import re
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from docql.errores import CATALOGO  # noqa: E402

CAPT = os.path.join(RAIZ, "docs", "capturas")
LOGOS = os.path.join(RAIZ, "recursos", "logos")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CSS = re.search(r'CSS = """(.*?)"""', open(os.path.join(RAIZ, "herramientas", "generar_guia.py"),
                                           encoding="utf-8").read(), re.S).group(1)
CSS += """
.kbd { font-family: Consolas, monospace; background:#eee; border:1px solid #bbb; border-radius:3px;
       padding:0 4px; font-size:9pt; }
.num { display:inline-block; background:#BF9000; color:white; border-radius:50%; width:18px; height:18px;
       text-align:center; font-weight:700; font-size:9pt; line-height:18px; margin-right:4px; }
.logos { display:flex; justify-content:space-between; align-items:center; }
"""

S = []
w = S.append


def img(nombre, ancho="100%", pie=""):
    ruta = os.path.join(CAPT, nombre).replace("\\", "/")
    return (f'<figure><img src="file:///{ruta}" style="width:{ancho};border:1px solid #BFCBE0"/>'
            + (f"<figcaption>{pie}</figcaption>" if pie else "") + "</figure>")


def tabla(enc, filas, anchos=None):
    col = "".join(f'<col style="width:{a}">' for a in anchos) if anchos else ""
    h = "".join(f"<th>{c}</th>" for c in enc)
    cuerpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas)
    return f'<table><colgroup>{col}</colgroup><thead><tr>{h}</tr></thead><tbody>{cuerpo}</tbody></table>'


def caja(titulo, contenido, tipo="decir"):
    return f'<div class="caja {tipo}"><div class="etq">{titulo}</div>{contenido}</div>'


def pre(t, clase=""):
    return f'<pre class="{clase}">{html.escape(t)}</pre>'


def k(t):
    return f'<span class="kbd">{t}</span>'


def n(i):
    return f'<span class="num">{i}</span>'


tecnm = os.path.join(LOGOS, "tecnm.png").replace("\\", "/")
itc = os.path.join(LOGOS, "itc.png").replace("\\", "/")

# ============================================================== portada
w(f'''<div class="portada">
<div class="logos"><img src="file:///{tecnm}" style="height:70px"/><img src="file:///{itc}" style="height:84px"/></div>
<div class="inst" style="margin-top:6px">TECNOLÓGICO NACIONAL DE MÉXICO</div>
<div class="esc">INSTITUTO TECNOLÓGICO DE CELAYA</div>
<div class="mini">Ingeniería en Sistemas Computacionales · Lenguajes y Autómatas II</div>
<h1>Manual de usuario</h1>
<div class="sub">DOCQL 1.0 — lenguaje de consultas en español traducido a MongoDB</div>
<table class="datos">
<tr><td><b>Docente</b></td><td>Ricardo González González</td></tr>
<tr><td><b>Equipo</b></td><td>Bautista Rojas Víctor Benjamín<br>Boyzo Rodríguez Alondra Yaneli<br>Hernández Luna Diego Leonardo<br>Zarza Rojas Javier</td></tr>
<tr><td><b>Fecha</b></td><td>1 de diciembre de 2026</td></tr>
</table></div>
<h3>Contenido</h3>
<ol>
<li>¿Qué es DOCQL?</li><li>Requisitos e instalación</li><li>La ventana principal</li>
<li>Trabajar con archivos</li><li>Escribir un programa DOCQL</li><li>Analizar, traducir y ejecutar</li>
<li>La consola</li><li>La tabla de símbolos</li><li>Las demás pestañas</li><li>Ejecutar en MongoDB (servidor real)</li>
<li>Menú Información</li><li>Mensajes de error y cómo corregirlos</li><li>Atajos de teclado</li>
<li>Solución de problemas</li></ol>''')

# ============================================================== 1
w('<h2 class="salto">1. ¿Qué es DOCQL?</h2>')
w("<p>DOCQL es un lenguaje para consultar bases de datos <b>con palabras en español y estilo SQL</b>. El programa "
  "revisa lo que escribes (que las palabras estén bien escritas, que las sentencias estén completas y que las "
  "colecciones, campos y tipos tengan sentido) y lo <b>traduce a comandos de MongoDB</b>. También puede "
  "<b>ejecutar</b> las consultas en un motor en memoria para que veas el resultado sin instalar MongoDB.</p>")
w(pre('''USAR tienda;
CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO);
INSERTAR EN productos VALORES { nombre: "Compiladores", precio: 450, categoria: "libros" };
SELECCIONAR nombre, precio DE productos DONDE precio >= 100 ORDENAR POR precio DESC;'''))

# ============================================================== 2
w("<h2>2. Requisitos e instalación</h2>")
w(tabla(["Forma", "Qué necesitas", "Cómo iniciar"], [
    ["<b>Ejecutable</b> (recomendada)", "Windows 10/11. No necesita instalar nada (para F7 se necesita MongoDB).",
     "Doble clic en <code>DOCQL.exe</code> (carpeta <code>Ejecutable</code>)."],
    ["Con Python", "Python 3.10 o superior. Para ver los PDF dentro del programa: "
                   "<code>py -m pip install -r requirements.txt</code>",
     "Doble clic en <code>iniciar_DOCQL.bat</code> o, en una terminal: <code>py docql_ide.py</code>"],
    ["Consola (sin ventana)", "Python 3.10 o superior.", "<code>py docql.py ejemplos/01_tienda.docql --todo</code>"],
], ["22%", "40%", "38%"]))
w(caja("Nota", "<p>El análisis y la traducción solo usan Python. Las librerías de <code>requirements.txt</code> "
       "(Pillow y PyMuPDF) se usan para mostrar la portada con imágenes y los documentos PDF dentro del programa.</p>",
       "clave"))

# ============================================================== 3
w('<h2 class="salto">3. La ventana principal</h2>')
w(img("ide_principal.png", "100%", "Ventana principal de DOCQL."))
w(tabla(["#", "Parte", "Para qué sirve"], [
    [n(1), "Menú (Archivo, Ejecutar, Ver, Información)", "Todas las opciones del programa."],
    [n(2), "Barra de botones", "Abrir, Guardar, Traducir (F5), Traducir y ejecutar (F6), MongoDB (F7), Exportar .js, Tabla de "
                               "símbolos y la lista desplegable <b>ⓘ Información</b>."],
    [n(3), "Editor (izquierda)", "Aquí se escribe o modifica el programa. Las palabras reservadas, números, "
                                 "cadenas y comentarios se colorean; las líneas con error se marcan en rojo."],
    [n(4), "Pestañas (derecha)", "Traducción, Tokens, Derivación, AST, Símbolos, Cuádruplos, Pila de errores, "
                                 "Resultados y AFD."],
    [n(5), "Consola (abajo)", "Muestra los <b>errores</b> del análisis o el <b>resultado de las consultas</b>."],
    [n(6), "Barra de estado", "Resumen de la última ejecución."],
], ["6%", "30%", "64%"]))
w("<p>Los separadores entre el editor, las pestañas y la consola se pueden arrastrar para cambiar su tamaño.</p>")

# ============================================================== 4
w("<h2>4. Trabajar con archivos</h2>")
w(tabla(["Opción (menú Archivo)", "Atajo", "Qué hace"], [
    ["Nuevo", k("Ctrl+N"), "Limpia el editor para escribir un programa nuevo."],
    ["Abrir archivo (.docql / .txt)…", k("Ctrl+O"), "Abre un programa guardado. Acepta archivos <b>.docql</b> y "
                                                     "<b>archivos de texto .txt</b>. Después se puede modificar."],
    ["Cargar archivo de texto y analizar…", "—", "Abre el archivo y lo analiza y ejecuta de inmediato; el "
                                                "resultado aparece en la consola."],
    ["Guardar / Guardar como…", k("Ctrl+S"), "Guarda el programa (.docql o .txt)."],
    ["Ejemplos", "—", "Programas listos para probar, incluidos programas con errores de cada fase."],
    ["Exportar script para mongosh…", "—", "Guarda los comandos traducidos en un archivo .js."],
], ["34%", "12%", "54%"]))
w(caja("Paso a paso: analizar un archivo de texto", "<ol><li>Menú <b>Archivo → Cargar archivo de texto y "
       "analizar…</b></li><li>Elige tu archivo <code>.txt</code> o <code>.docql</code>.</li><li>Revisa la "
       "<b>consola</b>: verás los errores o el resultado de cada consulta.</li><li>Si hay errores, corrígelos en "
       "el editor y presiona " + k("F6") + " para volver a ejecutar.</li></ol>", "mostrar"))

# ============================================================== 5
w('<h2 class="salto">5. Escribir un programa DOCQL</h2>')
w("<p>Cada sentencia termina en <code>;</code>. Las palabras reservadas pueden ir en mayúsculas o minúsculas y con "
  "o sin acento. Los comentarios empiezan con <code>--</code>.</p>")
w(tabla(["Sentencia", "Ejemplo"], [
    ["Elegir base de datos", "<code>USAR tienda;</code>"],
    ["Crear colección (con esquema)", "<code>CREAR COLECCION productos (nombre TEXTO, precio NUMERO);</code>"],
    ["Crear colección sin esquema", "<code>CREAR COLECCION logs;</code>"],
    ["Insertar", "<code>INSERTAR EN productos VALORES { nombre: \"Mouse\", precio: 120 };</code>"],
    ["Consultar", "<code>SELECCIONAR nombre, precio DE productos DONDE precio &gt; 100 ORDENAR POR precio DESC LIMITE 5;</code>"],
    ["Agrupar", "<code>SELECCIONAR categoria, SUMA(precio) ALIAS total DE productos AGRUPAR POR categoria;</code>"],
    ["Actualizar", "<code>ACTUALIZAR productos ESTABLECER precio = 99 DONDE nombre = \"Mouse\";</code>"],
    ["Eliminar", "<code>ELIMINAR DE productos DONDE precio &lt; 10;</code>"],
], ["30%", "70%"]))
w(tabla(["Elemento", "Valores"], [
    ["Tipos", "TEXTO, NUMERO, BOOLEANO, FECHA (\"AAAA-MM-DD\")"],
    ["Comparaciones", "= &nbsp; != &nbsp; &gt; &nbsp; &lt; &nbsp; &gt;= &nbsp; &lt;="],
    ["Especiales", "<code>EN [\"a\", \"b\"]</code>, <code>ENTRE 10 Y 50</code>, <code>PARECIDO \"^An\"</code>, "
                   "<code>EXISTE</code>"],
    ["Lógicos", "Y, O, NO y paréntesis"],
    ["Funciones", "SUMA, PROMEDIO, MAXIMO, MINIMO, CONTAR (siempre con ALIAS)"],
    ["Valores", "números, \"cadenas\", VERDADERO, FALSO, NULO"],
], ["22%", "78%"]))
w(caja("Importante", "<p><code>ELIMINAR</code> y <code>ACTUALIZAR</code> sin <code>DONDE</code> son un error (para "
       "no borrar toda la colección por accidente). Si de verdad quieres afectar todo, escribe <code>TODO</code>: "
       "<code>ELIMINAR DE productos TODO;</code></p>", "pregunta"))

# ============================================================== 6
w('<h2 class="salto">6. Analizar, traducir y ejecutar</h2>')
w(tabla(["Botón", "Atajo", "Resultado"], [
    ["▶ Traducir", k("F5"), "Analiza el programa (léxico, sintáctico y semántico). Si no hay errores muestra los "
                            "comandos de MongoDB en la pestaña <b>Traducción</b> y en la consola."],
    ["▶▶ Traducir y ejecutar", k("F6"), "Además ejecuta las consultas en el motor en memoria y muestra el "
                                        "<b>resultado de cada consulta</b> en la consola y en la pestaña Resultados."],
], ["24%", "10%", "66%"]))
w("<p>Si el programa tiene errores no se traduce: la consola los lista con su línea y columna, las líneas se marcan "
  "en rojo en el editor y la pestaña <b>Pila de errores</b> muestra la pila completa. Haz <b>doble clic</b> en un "
  "error de la pila para ir a esa línea.</p>")
w(img("ide_pila.png", "100%", "Programa con errores: la consola los lista y la pestaña Pila de errores los muestra."))

# ============================================================== 7
w("<h2>7. La consola</h2>")
w("<p>La consola (parte inferior, fondo negro) registra cada análisis con la hora y el archivo:</p><ul>"
  "<li><b style='color:#C0392B'>Rojo</b>: errores (no se generó código).</li>"
  "<li><b style='color:#9C7600'>Amarillo</b>: advertencias (no impiden la traducción).</li>"
  "<li><b style='color:#2E7D32'>Verde</b>: programa válido y resultado de las consultas.</li>"
  "<li><b style='color:#1F77B4'>Azul</b>: el comando ejecutado y cada sentencia (<code>&gt; línea 12: db.productos.find(…</code>).</li></ul>"
  "<p>El botón <b>Limpiar</b> (o <b>Ver → Limpiar consola</b>) borra su contenido.</p>")
w(img("ide_resultados.png", "100%", "Resultado de las consultas en la consola (F6)."))

# ============================================================== 8
w('<h2 class="salto">8. La tabla de símbolos</h2>')
w("<p>Se abre con el botón <b>Tabla de símbolos</b>, con <b>Ver → Tabla de símbolos</b> o con la pestaña "
  "<b>Símbolos</b>. Muestra en una sola lista:</p><ul>"
  "<li><b>Declaraciones</b>: bases de datos, colecciones, campos (con su tipo) y alias.</li>"
  "<li><b>Identificadores</b>: cada nombre usado en el programa con su ID, su rol y las líneas donde aparece.</li>"
  "<li><b>Palabras reservadas</b>: las 38 palabras del lenguaje con su ID (1 a 38).</li></ul>")
w(img("ide_simbolos.png", "100%", "Pestaña Símbolos."))

# ============================================================== 9
w("<h2>9. Las demás pestañas</h2>")
w(tabla(["Pestaña", "Contenido"], [
    ["Traducción", "Comandos de MongoDB generados."],
    ["Tokens", "Cada palabra del programa con su tipo, línea, columna, estado del autómata e ID en la tabla."],
    ["Derivación / AST", "Árbol de derivación y árbol sintáctico de cada sentencia."],
    ["Cuádruplos", "Código intermedio (operador, argumento 1, argumento 2, resultado)."],
    ["Pila de errores", "Errores y advertencias de todas las fases (doble clic para ir a la línea)."],
    ["Resultados", "Resultado de las consultas y estado final de la base simulada (F6)."],
    ["AFD", "Escribe una palabra y presiona «Recorrer AFD» para ver, estado por estado, cómo la reconoce el autómata."],
], ["22%", "78%"]))
w(img("ide_automata.png", "100%", "Pestaña AFD: recorrido del autómata para SELECCIONAR."))

# ============================================================== 10
w('<h2 class="salto">10. Ejecutar en MongoDB (servidor real)</h2>')
w("<p>Con <b>F6</b> las consultas se ejecutan en un motor en memoria (no se guarda nada al cerrar). Para crear la base "
  "de datos <b>de verdad</b>, usa el botón verde <b>🍃 MongoDB (F7)</b>: el programa se envía a un servidor MongoDB y "
  "se crean la base, las colecciones (con su esquema) y los documentos. La respuesta del servidor aparece en la "
  "pestaña <b>Resultados</b> y en la consola.</p>")
w(tabla(["Paso", "Qué hacer"], [
    ["1. Instalar (una sola vez)", "<code>winget install MongoDB.Server</code> y <code>winget install MongoDB.Shell</code> "
                                   "(o desde mongodb.com). El servidor queda como servicio de Windows y arranca solo."],
    ["2. Probar la conexión", "Menú <b>MongoDB → Probar conexión</b>. Debe decir «Conectado a MongoDB 9.0…»."],
    ["3. Ejecutar", "Escribe o abre tu programa y presiona " + k("F7") + "."],
    ["Otro servidor", "Menú <b>MongoDB → Configurar conexión…</b> (por ejemplo <code>mongodb://otro-equipo:27017</code> "
                      "o una dirección de MongoDB Atlas)."],
], ["28%", "72%"]))
if os.path.exists(os.path.join(CAPT, "ide_mongodb.png")):
    w(img("ide_mongodb.png", "100%", "Ejecución en el servidor MongoDB real (F7)."))
w(caja("Insertar y después consultar", "<p>No necesitas repetir <code>CREAR COLECCION</code> para consultar "
       "datos que ya están en MongoDB. Ejemplo (menú <b>Archivo → Ejemplos → mongodb</b>):</p><ol>"
       "<li>Abre <code>01_insertar_alumnos.docql</code> y presiona " + k("F7") + ": se crean la colección y 3 alumnos.</li>"
       "<li>Abre <code>02_consultar_alumnos.docql</code> (solo tiene SELECCIONAR) y presiona " + k("F7") + ".</li>"
       "<li>La pestaña <b>Resultados</b> muestra lo que regresó MongoDB: los alumnos con calificación ≥ 8.5 y el "
       "conteo por carrera.</li></ol><p>DOCQL lee del servidor qué colecciones existen y sus campos, así que "
       "también avisa si consultas un campo que no existe o comparas con un tipo incorrecto. Con " + k("F6") +
       " esto no funciona: F6 es una simulación y no ve los datos guardados en MongoDB.</p>", "mostrar"))
w("<p>Para ver los datos fuera de DOCQL abre una terminal y escribe <code>mongosh</code>, luego "
  "<code>use tienda</code> y <code>db.productos.find()</code>. También puedes guardar los comandos con "
  "<b>Exportar .js</b> y ejecutarlos con:</p>" + pre("mongosh mi_programa.js", "cmd"))

# ============================================================== 11
w("<h2>11. Menú Información</h2>")
w("<p>El botón dorado <b>ⓘ Información ▾</b> (o el menú <b>Información</b>) despliega una lista con tres opciones:</p>")
w(img("info_menu.png", "100%", "Lista desplegable del botón Información."))
w(tabla(["Opción", "Qué muestra"], [
    ["🎓 Portada del proyecto", "Logos del TecNM y del Instituto Tecnológico de Celaya, materia, docente, "
                               "proyecto y la foto y nombre de cada integrante del equipo."],
    ["📄 Documento técnico (PDF)", "El documento técnico completo del proyecto dentro del programa: cambio de "
                                   "página, zoom, <b>⬇ Descargar PDF</b> (guarda una copia) y <b>Abrir en visor externo</b>."],
    ["❓ Help — Manual de usuario", "Este manual, con las mismas opciones de navegación y descarga (también con " + k("F1") + ")."],
], ["30%", "70%"]))
w(img("info_portada.png", "78%", "Portada del proyecto."))
w(img("info_pdf.png", "78%", "Documento técnico dentro del programa, con opción de descarga."))
if os.path.exists(os.path.join(CAPT, "info_help.png")):
    w(img("info_help.png", "78%", "Help: manual de usuario dentro del programa."))

# ============================================================== 12
w('<h2 class="salto">12. Mensajes de error y cómo corregirlos</h2>')
SOLUCION = {
    "E101": "Quita el carácter (#, @, $…); no forma parte del lenguaje.",
    "E102": "Cierra la cadena con comillas dobles.",
    "E103": "Escribe el número con un solo punto decimal (12.5).",
    "E104": "Usa «!=» para «distinto de».",
    "E105": "Los nombres deben empezar con letra o guion bajo.",
    "E201": "Revisa el orden de la sentencia; el mensaje dice qué se esperaba.",
    "E202": "Agrega «;» al final de la sentencia.",
    "E203": "La sentencia debe empezar con USAR, CREAR, INSERTAR, SELECCIONAR, ACTUALIZAR o ELIMINAR.",
    "E204": "Escribe un valor: número, \"cadena\", VERDADERO, FALSO o NULO.",
    "E301": "Escribe USAR nombre_base; al inicio del programa.",
    "E302": "Crea la colección con CREAR COLECCION antes de usarla.",
    "E303": "Usa un campo declarado en el esquema (o agrégalo en CREAR COLECCION).",
    "E304": "Compara cada campo con un valor de su mismo tipo.",
    "E305": "Agrega DONDE con una condición, o TODO si es intencional.",
    "E306": "SUMA y PROMEDIO solo van con campos NUMERO.",
    "E307": "Agrega los campos simples a AGRUPAR POR (o quítalos de SELECCIONAR).",
    "E308": "LIMITE debe ser un entero mayor que cero.",
    "E309": "No repitas nombres de colecciones, campos, claves o alias.",
    "E310": "En ENTRE el primer valor debe ser el menor.",
    "E401": "PARECIDO solo se usa con campos TEXTO.",
    "E402": "Corrige el patrón de PARECIDO (expresión regular).",
    "W301": "Solo es aviso: la colección no tiene esquema.",
    "W302": "Solo es aviso: crea la colección antes si quieres validar sus campos.",
    "W303": "Solo es aviso: la operación afecta a toda la colección.",
}
w(tabla(["Código", "Fase", "Qué significa", "Cómo corregirlo"],
        [[f"<b>{c}</b>", f, html.escape(s), html.escape(SOLUCION.get(c, ""))] for c, (f, s) in CATALOGO.items()],
        ["9%", "13%", "35%", "43%"]))

# ============================================================== 13
w("<h2>13. Atajos de teclado</h2>")
w(tabla(["Atajo", "Acción"], [
    [k("F5"), "Analizar y traducir"], [k("F6"), "Traducir y ejecutar en memoria"],
    [k("F7"), "Ejecutar en el servidor MongoDB real"], [k("F1"), "Manual de usuario"],
    [k("Ctrl+N"), "Nuevo"], [k("Ctrl+O"), "Abrir archivo"], [k("Ctrl+S"), "Guardar"],
    [k("Ctrl+Z"), "Deshacer en el editor"], [k("RePág / AvPág"), "Cambiar de página en el visor de PDF"],
], ["30%", "70%"]))

# ============================================================== 14
w("<h2>14. Solución de problemas</h2>")
w(tabla(["Problema", "Solución"], [
    ["Al escribir <code>python</code> se abre la Microsoft Store", "En Windows usa <code>py</code> en lugar de "
                                                                   "<code>python</code>."],
    ["No se ven los PDF o las imágenes en Información", "Instala las dependencias: "
                                                        "<code>py -m pip install -r requirements.txt</code> "
                                                        "(o usa <code>DOCQL.exe</code>)."],
    ["Al correr <code>docql.py</code> solo aparecen instrucciones", "Indica el archivo: "
                                                                    "<code>py docql.py ejemplos/01_tienda.docql</code>."],
    ["Un archivo .txt muestra caracteres raros", "Guárdalo con codificación UTF-8."],
    ["F7 dice «No se encontró mongosh»", "Instala el shell: <code>winget install MongoDB.Shell</code>."],
    ["F7 dice «No se pudo conectar con MongoDB»", "Inicia el servicio «MongoDB» (Servicios de Windows) o revisa "
                                                  "la dirección en <b>MongoDB → Configurar conexión</b>."],
    ["No aparecen las fotos del equipo", "Coloca las fotos en <code>recursos/fotos</code> con los nombres "
                                         "bautista.jpg, boyzo.jpg, hernandez.jpg y zarza.jpg."],
], ["40%", "60%"]))

documento = ('<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Manual de usuario DOCQL</title>'
             f"<style>{CSS}</style></head><body>{''.join(S)}</body></html>")
html_tmp = os.path.join(RAIZ, "docs", "manual_tmp.html")
with open(html_tmp, "w", encoding="utf-8") as f:
    f.write(documento)
salida = os.path.join(RAIZ, "docs", "Manual_Usuario_DOCQL.pdf")
subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                f"--print-to-pdf={salida}", "file:///" + html_tmp.replace("\\", "/")], check=True, capture_output=True)
os.remove(html_tmp)
print("Manual:", salida)
