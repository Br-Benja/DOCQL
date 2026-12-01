"""Plan del proyecto DOCQL: cronograma, etapas de entrega (avances) y bitácora.

Lo usan herramientas/cronograma.py (diagrama de Gantt) y herramientas/generar_documento.py
(cada avance de la memoria incluye solo lo realizado hasta su fecha de corte).
"""

from datetime import date

D = lambda dia, mes=11: date(2026, mes, dia)  # noqa: E731
DIC = lambda dia: date(2026, 12, dia)  # noqa: E731

# Etapas de la memoria: número -> (nombre, fecha de corte, versión)
# (la etapa 1 —corte 17-nov— se fusionó con la 2: el primer avance se entregó el 19-nov;
#  el 21-nov la entrega final se movió del 26-nov al jueves 3-dic)
ETAPAS = {
    2: ("Avance 1", D(19), "0.1"),
    3: ("Avance 2", D(24), "0.2"),
    4: ("Avance 3", D(26), "0.3"),
    6: ("Documento final", DIC(1), "1.0"),   # el 26-nov la entrega final se fijó para el martes 1-dic
}
INICIO = D(12)   # aceptación de la propuesta
ENTREGA = DIC(1)

# (actividad, inicio, fin, etapa en la que queda concluida)
ACTIVIDADES = [
    ("Aceptación de la propuesta e indicaciones del docente", D(12), D(12), 2),
    ("Especificación: tipo de gramática, alfabeto, símbolos y BNF", D(13), D(13), 2),
    ("Subconjunto del lenguaje y diagramas sintácticos", D(13), D(14), 2),
    ("Diseño de autómatas (AFD general y palabras reservadas)", D(14), D(15), 2),
    ("Estructuras base: tabla de símbolos y pila de errores", D(15), D(16), 2),
    ("Analizador léxico (AFD) y casos de uso léxicos", D(16), D(17), 2),
    ("Arquitectura del analizador léxico (scanner)", D(17), D(18), 2),
    ("Analizador sintáctico LL(1), árboles y modo pánico", D(18), D(19), 2),
    ("Primera revisión (cubículo) y entrega del Avance 1", D(19), D(19), 2),
    ("Analizador semántico y tabla de símbolos completa", D(20), D(23), 3),
    ("Casos de uso semánticos y pruebas", D(23), D(24), 3),
    ("Entrega del Avance 2", D(24), D(24), 3),
    ("IDs en la tabla de símbolos y conexión con el léxico y el sintáctico", D(25), D(26), 4),
    ("Casos de uso de los tres analizadores con captura de errores", D(25), D(26), 4),
    ("Entrega del Avance 3", D(26), D(26), 4),
    ("Código intermedio (cuádruplos) y generador de comandos MongoDB", D(27), D(28), 6),
    ("Motor de ejecución en memoria y pruebas integrales", D(28), D(28), 6),
    ("Interfaz: carga de archivos, tabla de símbolos y consola", D(29), D(29), 6),
    ("Menú Información: portada, documento técnico (PDF) y Help", D(29), D(30), 6),
    ("Manual de usuario, ejecutable y memoria final", D(30), D(30), 6),
    ("Entrega final del proyecto", DIC(1), DIC(1), 6),
]

# Bitácora de avances: (fecha, avance, cambios y mejoras, incidencias)
BITACORA = [
    (D(4), "Se elaboraron tres propuestas de lenguaje (DOCQL, NEXUS y TRAMA), cada una con un prototipo en Python "
           "(antecedente).", "Se compararon alcances y complejidad de las tres.", "—"),
    (D(11), "Se seleccionó DOCQL y se redactó el documento de propuesta (versión completa y resumida) (antecedente).",
     "Palabras reservadas, tokens, gramática BNF, tabla de símbolos, cuádruplos y pila de errores propuestos.", "—"),
    (D(12), "El docente aceptó la propuesta DOCQL y dio indicaciones (mensaje de voz) para el documento del proyecto.",
     "Se acordó incluir: tipo de gramática y sus características, alfabeto, reglas de producción, símbolos, "
     "subconjunto, diagramas sintácticos y BNF, cronograma, memoria en formato de práctica, casos de uso de cada "
     "análisis, tabla de símbolos, pila de errores y autómatas carácter por carácter.", "—"),
    (D(13), "Especificación formal: se clasificó la gramática (tipo 3 léxico, tipo 2 sintáctico), se definieron "
            "el alfabeto Σ, los terminales T, los no terminales N, el símbolo inicial y las 40 reglas BNF.",
     "Se eliminó la recursión por la izquierda de <expresion> y <termino> y se factorizó <item_proy> (LL(1)).",
     "—"),
    (D(14), "Se delimitó el subconjunto del lenguaje y se dibujaron los 26 diagramas sintácticos. Se diseñó el AFD "
            "general del analizador léxico (19 estados).",
     "Se agregaron al diseño: esquema opcional en CREAR, varios documentos en INSERTAR, TODO, números negativos "
     "y campos anidados.", "—"),
    (D(15), "Se diseñó el autómata de palabras reservadas: árbol de prefijos de 190 estados (q19–q208).",
     "Las 38 palabras reservadas se reconocen por estados, sin distinguir mayúsculas ni acentos.", "Incidencia 1."),
    (D(16), "Se implementaron las estructuras base (tabla de símbolos por ámbitos y pila de errores con su catálogo) "
            "y el analizador léxico guiado por el AFD.",
     "El analizador léxico registra en cada token el estado final del AFD que lo reconoció.", "Incidencia 2."),
    (D(17), "Se probaron el léxico y el autómata (13 pruebas), se documentaron los casos de uso léxicos y se agregó "
            "la opción --traza para mostrar el recorrido del AFD. El docente publicó la agenda de la primera revisión "
            "(jueves 19-nov).",
     "Recuperación léxica: el lexema inválido se descarta y el análisis continúa.", "Incidencia 3."),
    (D(18), "Se documentó la arquitectura del analizador léxico (scanner), solicitada en la agenda del 17-nov. "
            "Se implementó el analizador sintáctico descendente recursivo con árbol de derivación, AST y "
            "recuperación en modo pánico.", "El ';' se usa como símbolo de sincronización; también las palabras "
            "que inician sentencia.", "Incidencia 4."),
    (D(19), "Se documentaron los casos de uso sintácticos, se crearon los programas de prueba y 10 pruebas "
            "sintácticas. Primera revisión del proyecto en el cubículo del docente y entrega del Avance 1.", "Mensajes «se esperaba X y se encontró Y» con línea y columna.",
     "—"),
    (D(20), "Se inició el analizador semántico: recorrido de las sentencias en orden, llenado de la tabla de "
            "símbolos con USAR y CREAR COLECCION, y validaciones de base activa, colección y campo (E301–E303).",
     "Ámbitos de la tabla: Global, base, base.colección y consulta (alias).", "—"),
    (D(21), "Se agregaron la compatibilidad de tipos, las operaciones seguras y las validaciones de agregación "
            "(E304–E310). Se cambió la fecha de entrega final al jueves 3-dic y se actualizó el cronograma.",
     "Advertencias W301–W303 para colecciones sin esquema, colecciones creadas al insertar y operaciones con TODO.",
     "Incidencia 5."),
    (D(23), "Se documentaron los casos de uso semánticos y se crearon los programas de errores semánticos y de "
            "errores de varias fases.", "Los valores FECHA se validan con el formato «AAAA-MM-DD».", "—"),
    (D(24), "11 pruebas semánticas y reproducción exacta de la pila de errores de la propuesta. Entrega del Avance 2.",
     "La tabla de símbolos se muestra desde la consola (--simbolos).", "—"),
    (D(25), "Se atendieron las observaciones de la revisión del Avance 2: las palabras reservadas se precargan en la "
            "tabla de símbolos con su ID (1–38) y la tabla se conectó con el analizador léxico (asigna el ID a cada "
            "token e inserta los identificadores, ID 39 en adelante) y con el sintáctico (registra el rol de cada "
            "identificador).", "Las declaraciones del semántico conservan el ID que el léxico dio al identificador. "
            "5 pruebas nuevas (50 en total).", "—"),
    (D(26), "Se redibujó la arquitectura con flechas continuas y la tabla de símbolos conectada a las tres fases; "
            "se agregaron los diagramas de casos de uso de los analizadores léxico, sintáctico y semántico con la "
            "evidencia de cada error capturado. Entrega del Avance 3.", "Pestaña Símbolos del IDE con las tres "
            "secciones de la tabla y columna «ID TS» en los tokens.", "—"),
    (D(27), "Se implementaron el generador de código intermedio (cuádruplos) y el generador de comandos MongoDB.",
     "Temporales t, r, d, e y s; aplanado de $and/$or.", "—"),
    (D(28), "Se implementó el motor de ejecución en memoria y se completaron las pruebas integrales (50 pruebas).",
     "Formato de salida igual al de mongosh.", "Incidencias 6 y 7."),
    (D(28), "Se instalaron MongoDB Server 9.0 y mongosh y se agregó la ejecución en el servidor real (módulo "
            "docql/mongo.py, botón «MongoDB (F7)» y opción --mongo). Se probaron los cinco ejemplos contra el "
            "servidor partiendo de bases vacías.",
     "El script de mongosh imprime la línea de cada sentencia, protege cada una con try/catch y no falla si la "
     "colección ya existe.", "Incidencia 9."),
    (D(29), "Interfaz: menú Archivo para abrir, modificar o cargar archivos de texto (.docql/.txt), botón «Tabla de "
            "símbolos» y consola inferior con los errores del análisis o el resultado de las consultas.",
     "La consola registra hora, archivo, resumen por fase, errores en rojo y resultados en verde.", "—"),
    (D(30), "Menú Información (lista desplegable): portada con logos, docente y fotos del equipo; documento técnico "
            "en PDF dentro del programa con descarga; Help con el manual de usuario. Ejecutable DOCQL.exe.",
     "Visor de PDF con zoom, cambio de página y descarga; manual de usuario con capturas de cada pantalla.", "Incidencia 8."),
    (D(30), "Al probar en equipo se detectó que un programa que solo consultaba una colección creada antes no "
            "regresaba datos. Se agregó la lectura del catálogo del servidor (bases, colecciones y esquemas) a la tabla "
            "de símbolos antes del análisis semántico; F7 muestra lo que regresa MongoDB en la pestaña Resultados.",
     "Ejemplos ejemplos/mongodb (insertar y, aparte, consultar); 54 pruebas.", "Incidencia 10."),
    (DIC(1), "Entrega final del proyecto y de la memoria (versión 1.0).", "—", "—"),
]

# Incidencias: (número, fecha, incidencia, causa, solución)
INCIDENCIAS = [
    (1, D(15), "Los diagramas del autómata de palabras reservadas eran ilegibles al imprimirse.",
     "Cada estado se etiquetaba con el prefijo completo (p. ej. «SELECCIONA»).",
     "Se numeraron los estados (q19–q208) y la tabla de prefijos se movió al Anexo B."),
    (2, D(16), "El prototipo del 4-nov reconocía las palabras reservadas leyendo el identificador completo y "
               "buscándolo en una lista.", "No se usaba un autómata, como indicó el docente.",
     "Se implementó el autómata de palabras reservadas: el estado final decide si es PR o identificador."),
    (3, D(17), "Los errores léxicos no aparecían en el reporte.",
     "Una pila vacía se evaluaba como «falsa» y se creaba otra pila.", "Se comparó explícitamente con None."),
    (4, D(18), "El alias «promedio» producía un error sintáctico.",
     "PROMEDIO es palabra reservada (no se distinguen mayúsculas).",
     "Se documentó que las palabras reservadas no pueden ser identificadores; se corrigió el ejemplo."),
    (5, D(21), "La tabla de símbolos mostraba la base de datos como «None».",
     "El semántico guardaba la base activa en el mismo atributo «base» del nodo USAR.",
     "Se renombró la anotación a «base_activa»."),
    (6, D(28), "Ordenar por un campo no proyectado daba un orden incorrecto en el motor.",
     "La proyección se aplicaba antes del ordenamiento.",
     "La proyección de find se aplica después de sort/limit; en agregaciones se agregó la validación E307."),
    (7, D(28), "Objetos largos de la traducción con sangría desalineada.",
     "El formateador sumaba el ancho de la clave a la sangría.",
     "Se reescribió el formateador (una línea si cabe; si no, sangría de 2 espacios)."),
    (8, D(30), "En el visor del PDF los botones de navegación no cabían en la barra.",
     "Todos los controles estaban en una sola fila alineada a la derecha.",
     "Se dividió en dos barras: título y descarga arriba; página y zoom abajo."),
    (9, D(28), "Al volver a ejecutar un programa en MongoDB, CREAR COLECCION fallaba y el script se detenía.",
     "MongoDB rechaza createCollection si la colección ya existe y mongosh termina en el primer error.",
     "El script comprueba si la colección existe y protege cada sentencia con try/catch."),
    (10, D(30), "Una consulta sobre una colección creada en una ejecución anterior no regresaba nada al IDE.",
     "El análisis semántico solo conocía las colecciones declaradas en el mismo programa (E302) y no enviaba nada "
     "a MongoDB; además el resultado de F7 solo se mostraba en la consola.",
     "F7 lee el catálogo del servidor y lo carga en la tabla de símbolos; el resultado también se muestra en la "
     "pestaña Resultados."),
]

# Sesiones con el docente: (fecha o semana, medio, elementos presentados, indicaciones)
SESIONES = [
    (D(12), "Mensaje de voz", "Propuesta DOCQL (aceptada)",
     "Documento con gramática, alfabeto, reglas, símbolos, subconjunto, diagramas sintácticos y BNF; cronograma; "
     "memoria en formato de práctica; casos de uso por análisis; tabla de símbolos, pila de errores y autómatas "
     "carácter por carácter."),
    (D(17), "Agenda en clase (pizarrón)", "—",
     "Primera revisión del proyecto final el jueves 19-nov en el cubículo. Elementos a revisar: sustento formal "
     "de la gramática; definición formal del lenguaje basada en la gramática elegida; estructuras de soporte "
     "(tabla de símbolos y pila de errores); funcionamiento preliminar de generación de lexemas; definiciones de "
     "autómatas para la tokenización; arquitectura del scanner (A. Lex)."),
    (D(19), "Revisión en cubículo", "Avance 1: memoria y programa (scanner y análisis sintáctico)",
     "(registrar aquí las observaciones del docente)"),
    (D(24), "Revisión del Avance 2", "Avance 2: memoria y programa (léxico, sintáctico y semántico)",
     "Observaciones para el Avance 3: dar ID a las palabras reservadas en la tabla de símbolos; cambiar las flechas "
     "punteadas del diagrama de los analizadores por flechas normales; agregar casos de uso de los tres analizadores "
     "donde se vea la captura de errores; conectar la tabla de símbolos con el analizador léxico y el sintáctico."),
    (D(26), "Revisión del Avance 3", "Avance 3: memoria y programa (tabla de símbolos conectada, casos de uso)",
     "Entrega final el martes 1-dic. La interfaz debe tener: menú para modificar o cargar un archivo de texto; tabla "
     "de símbolos visible; consola con los errores o el resultado de la consulta; botón de Información con lista "
     "desplegable: portada (logos del TecNM, docente y fotos del equipo), documento técnico en PDF con opción de "
     "descarga y Help (manual de usuario)."),
]
