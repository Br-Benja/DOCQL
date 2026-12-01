"""Genera las fuentes de los diagramas de la documentación a partir del código.

    py herramientas/generar_diagramas.py

Escribe en docs/diagramas/:
    *.dot           autómatas, árboles, arquitectura, casos de uso (Graphviz)
    sintaxis.json   especificación de los diagramas sintácticos (railroad)
Después se convierten a PNG con:   node herramientas/render.mjs
"""

import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from docql import automata as afd  # noqa: E402
from docql import compilar  # noqa: E402
from docql.nodos import estructura  # noqa: E402

SALIDA = os.path.join(RAIZ, "docs", "diagramas")
AZUL = "#1F3864"
AZUL2 = "#2F5597"
CLARO = "#D9E2F3"
VERDE = "#E2EFDA"
VERDE_OSC = "#548235"
NARANJA = "#FCE4D6"
GRIS = "#F2F2F2"
FUENTE = 'fontname="Arial"'


def escribir(nombre, texto):
    with open(os.path.join(SALIDA, nombre), "w", encoding="utf-8") as f:
        f.write(texto)


def esc(texto):
    return str(texto).replace("\\", "\\\\").replace('"', '\\"')


# ====================================================================== AFD general
def afd_general():
    finales = set(afd.ACEPTACION)
    etiquetas_token = {
        "q1": "IDENTIFICADOR", "q2": "NUMERO\\n(entero)", "q4": "NUMERO\\n(decimal)", "q6": "CADENA",
        "q7": "MENOS", "q8": "comentario\\n(se ignora)", "q9": "OP_REL =", "q11": "OP_REL !=",
        "q12": "OP_REL <", "q13": "OP_REL <=", "q14": "OP_REL >", "q15": "OP_REL >=",
        "q16": "DELIMITADOR", "q17": "ASTERISCO", "q18": "blancos\\n(se ignoran)",
    }
    L = [f'digraph AFD {{ rankdir=LR; nodesep=0.18; ranksep=0.55; bgcolor="white";',
         f'  node [{FUENTE}, fontsize=12, shape=circle, width=0.55, fixedsize=true, style=filled, fillcolor=white, color="{AZUL}"];',
         f'  edge [{FUENTE}, fontsize=10, color="#404040", arrowsize=0.7];',
         '  inicio [shape=point, width=0.08, color=black];',
         f'  q0 [fillcolor="{CLARO}", penwidth=1.6];',
         '  inicio -> q0;']
    for q in afd.ESTADOS[1:]:
        forma = "doublecircle" if q in finales else "circle"
        relleno = VERDE if q in finales else NARANJA
        tok = etiquetas_token.get(q, "").replace(chr(92) + "n", "<BR/>").replace("<=", "&lt;=").replace(">=", "&gt;=")
        tok = tok.replace("OP_REL <", "OP_REL &lt;").replace("OP_REL >", "OP_REL &gt;")
        etiqueta = f'<<B>{q}</B><BR/><FONT POINT-SIZE="7.5">{tok}</FONT>>' if tok else q
        L.append(f'  {q} [shape={forma}, fillcolor="{relleno}", label={etiqueta}, fixedsize=false, '
                 f'width=0.75, margin=0.02, fontsize=12];')
    L.append(f'  PR [shape=box, style="rounded,filled", fillcolor="{CLARO}", fixedsize=false, '
             f'label="Autómata de\\npalabras reservadas\\n(190 estados, fig. aparte)", fontsize=10, width=1.6];')
    L.append('  edge [fontsize=10];')
    aristas = [
        ("q0", "PR", r"letra que inicia\nuna palabra"), ("q0", "q1", "otra letra / _"),
        ("PR", "q1", r"letra o dígito que\nno continúa la palabra"),
        ("q1", "q1", "letra, dígito"), ("q0", "q2", "dígito"), ("q2", "q2", "dígito"),
        ("q2", "q3", "."), ("q3", "q4", "dígito"), ("q4", "q4", "dígito"),
        ("q0", "q5", r'\"'), ("q5", "q5", r'cualquiera excepto\n\" y salto de línea'), ("q5", "q6", r'\"'),
        ("q0", "q7", "-"), ("q7", "q8", "-"), ("q8", "q8", r"cualquiera excepto\nsalto de línea"),
        ("q0", "q9", "="), ("q0", "q10", "!"), ("q10", "q11", "="),
        ("q0", "q12", "<"), ("q12", "q13", "="), ("q0", "q14", ">"), ("q14", "q15", "="),
        ("q0", "q16", "( ) { } [ ] , ; : ."), ("q0", "q17", "*"),
        ("q0", "q18", r"espacio, tab,\nsalto de línea"), ("q18", "q18", r"espacio, tab,\nsalto de línea"),
    ]
    for a, b, et in aristas:
        L.append(f'  {a} -> {b} [label="{et}"];')
    L.append("}")
    escribir("afd_general.dot", "\n".join(L))


# ====================================================== AFD de palabras reservadas
GRUPOS_PALABRAS = [
    ("afd_pr_1", "AB"),
    ("afd_pr_2", "CD"),
    ("afd_pr_3", "EF"),
    ("afd_pr_4", "ILMN"),
    ("afd_pr_5", "OP"),
    ("afd_pr_6", "STUVY"),
]


def afd_palabras():
    for nombre, letras in GRUPOS_PALABRAS:
        prefijos = [p for p in afd.PREFIJOS if p[0] in letras]
        L = ['digraph PR { rankdir=LR; nodesep=0.06; ranksep=0.16; bgcolor="white";',
             f'  node [{FUENTE}, fontsize=9, shape=circle, width=0.36, fixedsize=true, margin=0.02, '
             f'style=filled, fillcolor=white, color="{AZUL}"];',
             f'  edge [{FUENTE}, fontsize=10, arrowsize=0.55, color="#404040"];',
             '  inicio [shape=point, width=0.07];',
             f'  q0 [fillcolor="{CLARO}", fontsize=11, width=0.5];',
             '  inicio -> q0;']
        for p in prefijos:
            nodo = f'"P_{p}"'
            q = afd.NUMERO_ESTADO[p]
            if p in afd.PALABRAS:
                L.append(f'  {nodo} [label="{q}", shape=doublecircle, fillcolor="{VERDE}", color="{VERDE_OSC}", '
                         f'penwidth=1.4, xlabel=<<FONT POINT-SIZE="8.5" COLOR="{VERDE_OSC}"><B>PR_{p}</B></FONT>>];')
            else:
                L.append(f'  {nodo} [label="{q}", shape=doublecircle];')
        for p in prefijos:
            origen = "q0" if len(p) == 1 else f'"P_{p[:-1]}"'
            L.append(f'  {origen} -> "P_{p}" [label="{p[-1]}"];')
        L.append("}")
        escribir(f"{nombre}.dot", "\n".join(L))


# ============================================================ sub-autómatas
def sub_automatas():
    def base(nombre, cuerpo, rankdir="LR"):
        return (f'digraph {nombre} {{ rankdir={rankdir}; bgcolor="white"; nodesep=0.35; ranksep=0.6;\n'
                f'  node [{FUENTE}, fontsize=12, shape=circle, width=0.55, fixedsize=true, style=filled, '
                f'fillcolor=white, color="{AZUL}"];\n'
                f'  edge [{FUENTE}, fontsize=11, color="#404040", arrowsize=0.7];\n'
                f'  inicio [shape=point, width=0.08]; inicio -> q0;\n  q0 [fillcolor="{CLARO}"];\n'
                + cuerpo + "\n}")

    fin = f'shape=doublecircle, fillcolor="{VERDE}"'
    no = f'fillcolor="{NARANJA}"'
    err = f'shape=box, style="rounded,filled", fillcolor="#F8CBAD", fixedsize=false, fontsize=10'
    escribir("afd_identificador.dot", base("ID", f"""
  q1 [{fin}, xlabel="IDENTIFICADOR"];
  q0 -> q1 [label="letra | _"]; q1 -> q1 [label="letra | dígito | _"];"""))
    escribir("afd_numero.dot", base("NUM", f"""
  q2 [{fin}, xlabel="NUMERO (entero)"]; q3 [{no}]; q4 [{fin}, xlabel="NUMERO (decimal)"];
  e103 [{err}, label="E103 número\\nmal formado"]; e105 [{err}, label="E105 identificador\\ninicia con dígito"];
  q0 -> q2 [label="dígito"]; q2 -> q2 [label="dígito"]; q2 -> q3 [label="."];
  q3 -> q4 [label="dígito"]; q4 -> q4 [label="dígito"];
  q3 -> e103 [label="otro", style=dashed]; q4 -> e103 [label=".", style=dashed];
  q2 -> e105 [label="letra", style=dashed];"""))
    escribir("afd_cadena.dot", base("CAD", f"""
  q5 [{no}]; q6 [{fin}, xlabel="CADENA"];
  e102 [{err}, label="E102 cadena\\nsin cerrar"];
  q0 -> q5 [label="\\""]; q5 -> q5 [label="cualquier carácter\\nexcepto \\" y salto de línea"];
  q5 -> q6 [label="\\""]; q5 -> e102 [label="salto de línea |\\nfin de archivo", style=dashed];"""))
    escribir("afd_comentario.dot", base("COM", f"""
  q7 [{fin}, xlabel="MENOS"]; q8 [{fin}, xlabel="comentario (se ignora)"];
  q0 -> q7 [label="-"]; q7 -> q8 [label="-"]; q8 -> q8 [label="cualquier carácter\\nexcepto salto de línea"];"""))
    escribir("afd_operadores.dot", base("OPS", f"""
  q9 [{fin}, xlabel="="]; q10 [{no}]; q11 [{fin}, xlabel="!="];
  q12 [{fin}, xlabel="<"]; q13 [{fin}, xlabel="<="]; q14 [{fin}, xlabel=">"]; q15 [{fin}, xlabel=">="];
  e104 [{err}, label="E104 operador\\nincompleto"];
  q0 -> q9 [label="="]; q0 -> q10 [label="!"]; q10 -> q11 [label="="];
  q10 -> e104 [label="otro", style=dashed];
  q0 -> q12 [label="<"]; q12 -> q13 [label="="]; q0 -> q14 [label=">"]; q14 -> q15 [label="="];"""))
    escribir("afd_delimitadores.dot", base("DEL", f"""
  q16 [{fin}, xlabel="DELIMITADOR"]; q17 [{fin}, xlabel="ASTERISCO"]; q18 [{fin}, xlabel="(se ignora)"];
  e101 [{err}, label="E101 carácter\\nno reconocido"];
  q0 -> q16 [label="( ) {{ }} [ ] , ; : ."]; q0 -> q17 [label="*"];
  q0 -> q18 [label="espacio | tab |\\nsalto de línea"]; q18 -> q18 [label="espacio | tab |\\nsalto de línea"];
  q0 -> e101 [label="# @ $ % ...", style=dashed];"""))


# ============================================================ autómata de pila
def automata_pila():
    escribir("ap_parentesis.dot", f"""digraph AP {{ rankdir=LR; bgcolor="white"; nodesep=0.5;
  node [{FUENTE}, fontsize=13, shape=circle, width=0.6, fixedsize=true, style=filled, fillcolor=white, color="{AZUL}"];
  edge [{FUENTE}, fontsize=11, color="#404040", arrowsize=0.7];
  inicio [shape=point, width=0.08]; inicio -> p0;
  p0 [fillcolor="{CLARO}"]; p1; p2 [shape=doublecircle, fillcolor="{VERDE}"];
  p0 -> p1 [label="ε, Z0 / E Z0"];
  p1 -> p1 [label="(, ( / ( (\\n(, Z0 / ( Z0\\n{{, {{ / {{ {{\\n{{, Z0 / {{ Z0\\n), ( / ε\\n}}, {{ / ε\\nx, X / X   (otro token)"];
  p1 -> p2 [label="ε, Z0 / Z0"];
}}""")


# ============================================================ árboles
def _buscar(nodo, etiqueta):
    if nodo.etiqueta == etiqueta:
        return nodo
    for h in nodo.hijos:
        x = _buscar(h, etiqueta)
        if x:
            return x
    return None


def arbol_derivacion(fuente, nombre, indice=0, podar=(), raiz_en=None):
    r = compilar(fuente)
    raiz = [h for h in r.derivacion.hijos if not h.terminal][indice]   # <sentencia>
    if raiz_en:
        raiz = _buscar(raiz, raiz_en)
    L = ['digraph D { rankdir=TB; bgcolor="white"; nodesep=0.12; ranksep=0.32; ordering=out;',
         f'  node [{FUENTE}, fontsize=11, shape=box, style="rounded,filled", fillcolor="{CLARO}", '
         f'color="{AZUL}", height=0.3, margin="0.06,0.03"];',
         '  edge [color="#555555", arrowhead=none];']
    cont = [0]

    def rec(n):
        cont[0] += 1
        nid = f"n{cont[0]}"
        if n.terminal:
            if n.etiqueta == "ε":
                L.append(f'  {nid} [label="ε", shape=plaintext, style="", fontsize=12];')
            else:
                tipo = n.token.tipo if n.token else ""
                L.append(f'  {nid} [label=<<B>{esc_html(n.etiqueta)}</B><BR/>'
                         f'<FONT POINT-SIZE="8" COLOR="#7F6000">{esc_html(tipo)}</FONT>>, '
                         f'fillcolor="#FFF2CC", color="#BF9000", shape=box, style="filled"];')
        elif n.etiqueta in podar and n.hijos and n.hijos[0].etiqueta != "ε":
            L.append(f'  {nid} [label="{esc(n.etiqueta)}"];')
            cont[0] += 1
            L.append(f'  n{cont[0]} [label="(subárbol desarrollado\nen figura aparte)", shape=plaintext, style="", '
                     f'fontsize=9, fontcolor="#555555"];')
            L.append(f'  {nid} -> n{cont[0]} [style=dashed];')
        else:
            L.append(f'  {nid} [label="{esc(n.etiqueta)}"];')
            for h in n.hijos:
                hid = rec(h)
                L.append(f'  {nid} -> {hid};')
        return nid

    rec(raiz)
    L.append("}")
    escribir(f"{nombre}.dot", "\n".join(L))


def esc_html(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def arbol_ast(fuente, nombre, indice):
    r = compilar(fuente)
    est = estructura(r.sentencias[indice])
    L = ['digraph A { rankdir=TB; bgcolor="white"; nodesep=0.2; ranksep=0.35; ordering=out;',
         f'  node [{FUENTE}, fontsize=11, shape=box, style="rounded,filled", fillcolor="{CLARO}", color="{AZUL}"];',
         '  edge [color="#555555", arrowsize=0.6];']
    cont = [0]

    def rec(e):
        etiqueta, hijos = e
        cont[0] += 1
        nid = f"a{cont[0]}"
        if hijos:
            L.append(f'  {nid} [label="{esc(etiqueta)}"];')
        else:
            L.append(f'  {nid} [label="{esc(etiqueta)}", fillcolor="#FFF2CC", color="#BF9000"];')
        for h in hijos:
            L.append(f"  {nid} -> {rec(h)};")
        return nid

    rec(est)
    L.append("}")
    escribir(f"{nombre}.dot", "\n".join(L))


# ============================================================ arquitectura
def flujo_compilacion():
    escribir("flujo.dot", f"""digraph F {{ rankdir=TB; bgcolor="white"; nodesep=0.4; ranksep=0.32;
  node [{FUENTE}, fontsize=11, shape=box, style="rounded,filled", fillcolor="{CLARO}", color="{AZUL}"];
  edge [{FUENTE}, fontsize=10, color="#404040", arrowsize=0.7];
  ini [label="Inicio", shape=oval, fillcolor="{AZUL}", fontcolor=white];
  a [label="Análisis léxico: recorrer el AFD;\\napilar E1xx y descartar el lexema inválido"];
  b [label="Análisis sintáctico: descenso recursivo;\\nE2xx → modo pánico hasta ';'"];
  c [label="Análisis semántico: tabla de símbolos;\\napilar E3xx / Wxxx"];
  d [label="¿La pila tiene errores?\\n(vacia())", shape=diamond, fillcolor="#FFF2CC", color="#BF9000"];
  e [label="Generar cuádruplos"];
  f [label="Traducir cuádruplos a MongoDB\\n(E4xx si la operación no se puede traducir)"];
  g [label="¿E4xx?", shape=diamond, fillcolor="#FFF2CC", color="#BF9000"];
  h [label="Mostrar comandos, tabla de símbolos,\\ncuádruplos y advertencias", fillcolor="{VERDE}", color="{VERDE_OSC}"];
  i [label="Desapilar y mostrar errores ordenados\\npor línea (no se traduce)", fillcolor="#F8CBAD", color="#C55A11"];
  fin [label="Fin", shape=oval, fillcolor="{AZUL}", fontcolor=white];
  ini -> a -> b -> c -> d;
  d -> e [label="no"]; d -> i [label="sí"];
  e -> f -> g; g -> h [label="no"]; g -> i [label="sí"];
  h -> fin; i -> fin;
}}""")


def casos_uso():
    casos = ["CU-01 Escribir o cargar programa", "CU-02 Ver tokens (léxico)",
             "CU-03 Validar estructura (sintáctico)", "CU-04 Validar significado\\ny ver tabla de símbolos",
             "CU-05 Ver código intermedio", "CU-06 Generar comando MongoDB",
             "CU-07 Ejecutar (motor en memoria\\no mongosh)", "CU-08 Consultar pila de errores",
             "CU-09 Recorrer el AFD\\ncon un lexema",
             "CU-10 Consultar información\\n(portada, PDF técnico, Help)"]
    L = [f'digraph CU {{ rankdir=LR; bgcolor="white"; nodesep=0.12; ranksep=0.7;',
         f'  node [{FUENTE}, fontsize=14];',
         '  edge [arrowhead=none, color="#404040"];',
         '  usuario [label="Usuario\\n(estudiante /\\ndesarrollador)", shape=none, '
         'image="", fontsize=12];',
         '  subgraph cluster_s { label="Sistema DOCQL"; fontname="Arial"; fontsize=13; color="#404040"; style=rounded;']
    for i, c in enumerate(casos, 1):
        L.append(f'    c{i} [label="{c}", shape=ellipse, style=filled, fillcolor="{VERDE}", '
                 f'color="{VERDE_OSC}", width=3.2];')
    L.append("  }")
    L.append('  mongo [label="Servidor MongoDB\\n(opcional)", shape=none, fontsize=12];')
    for i in range(1, len(casos) + 1):
        L.append(f"  usuario -> c{i};")
    L.insert(5, '  ordering=out;')
    L.append('  c7 -> mongo [style=dashed];')
    L.append("}")
    escribir("casos_uso.dot", "\n".join(L))


def pila_errores():
    r = compilar(open(os.path.join(RAIZ, "ejemplos", "errores", "01_varios_errores.docql"),
                      encoding="utf-8").read())
    filas = []
    for i, e in enumerate(r.estado_pila):
        pos = "CIMA -&gt;" if i == 0 else ("BASE -&gt;" if i == len(r.estado_pila) - 1 else "")
        color = "#F8CBAD" if i == 0 else "white"
        celda_pos = f'<B>{pos}</B>' if pos else ' '
        filas.append(f'<TR><TD BORDER="0" ALIGN="RIGHT">{celda_pos}</TD>'
                     f'<TD BGCOLOR="{color}"><B>{e.codigo}</B></TD><TD BGCOLOR="{color}">{e.fase}</TD>'
                     f'<TD BGCOLOR="{color}">{e.linea}:{e.columna}</TD></TR>')
    escribir("pila_errores.dot", f"""digraph P {{ bgcolor="white"; node [{FUENTE}, fontsize=12, shape=plaintext];
  p [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="7">
  <TR><TD BORDER="0"></TD><TD BGCOLOR="{AZUL}" COLSPAN="3"><FONT COLOR="white"><B>Pila de errores</B></FONT></TD></TR>
  {''.join(filas)}</TABLE>>];
  orden [label="Orden de apilado:\\n1) léxico  E101 (línea 5)\\n2) sintáctico  E201 (línea 2)\\n3) semántico  E303 (línea 3)\\n4) semántico  E305 (línea 4)", fontsize=11];
  orden -> p [style=invis];
}}""")


# ============================================================ diagramas sintácticos
def sintaxis():
    """Especificación de los diagramas sintácticos (se dibujan con railroad-diagrams)."""
    T = lambda x: ["T", x]          # noqa: E731  terminal
    N = lambda x: ["N", x]          # noqa: E731  no terminal
    S = lambda *x: ["S", *x]        # noqa: E731  secuencia
    C = lambda *x: ["C", *x]        # noqa: E731  alternativa
    O = lambda x: ["O", x]          # noqa: E731  opcional
    R = lambda x, sep=None: ["R", x, sep]   # noqa: E731  una o más (con separador)
    Z = lambda x, sep=None: ["Z", x, sep]   # noqa: E731  cero o más
    reglas = [
        ("programa", Z(S(N("sentencia"), T(";")))),
        ("sentencia", C(N("usar"), N("crear"), N("insertar"), N("seleccionar"), N("actualizar"), N("eliminar"))),
        ("usar", S(T("USAR"), N("IDENTIFICADOR"))),
        ("crear", S(T("CREAR"), T("COLECCION"), N("IDENTIFICADOR"),
                    O(S(T("("), R(S(N("campo"), N("tipo")), T(",")), T(")"))))),
        ("tipo", C(T("TEXTO"), T("NUMERO"), T("BOOLEANO"), T("FECHA"))),
        ("insertar", S(T("INSERTAR"), T("EN"), N("IDENTIFICADOR"), T("VALORES"), R(N("documento"), T(",")))),
        ("documento", S(T("{"), R(S(N("campo"), T(":"), N("valor")), T(",")), T("}"))),
        ("seleccionar", S(T("SELECCIONAR"), N("proyeccion"), T("DE"), N("IDENTIFICADOR"),
                          N("filtro"), N("agrupacion"), N("orden"), N("limite"))),
        ("filtro", O(S(T("DONDE"), N("expresion")))),
        ("agrupacion", O(S(T("AGRUPAR"), T("POR"), R(N("campo"), T(","))))),
        ("orden", O(S(T("ORDENAR"), T("POR"), R(S(N("campo"), O(C(T("ASC"), T("DESC")))), T(","))))),
        ("limite", O(S(T("LIMITE"), N("numero")))),
        ("proyeccion", C(T("*"), R(N("item_proy"), T(",")))),
        ("item_proy", C(N("campo"),
                        S(N("funcion"), T("("), C(T("*"), N("campo")), T(")"), T("ALIAS"), N("IDENTIFICADOR")))),
        ("funcion", C(T("SUMA"), T("PROMEDIO"), T("MAXIMO"), T("MINIMO"), T("CONTAR"))),
        ("actualizar", S(T("ACTUALIZAR"), N("IDENTIFICADOR"), T("ESTABLECER"),
                         R(S(N("campo"), T("="), N("valor")), T(",")), N("condicion"))),
        ("condicion", O(C(S(T("DONDE"), N("expresion")), T("TODO")))),
        ("eliminar", S(T("ELIMINAR"), T("DE"), N("IDENTIFICADOR"), N("condicion"))),
        ("expresion", R(N("termino"), T("O"))),
        ("termino", R(N("factor"), T("Y"))),
        ("factor", C(S(T("NO"), N("factor")), S(T("("), N("expresion"), T(")")), N("comparacion"))),
        ("comparacion", S(N("campo"), C(S(N("op"), N("valor")),
                                        S(T("EN"), T("["), R(N("valor"), T(",")), T("]")),
                                        S(T("ENTRE"), N("valor"), T("Y"), N("valor")),
                                        S(T("PARECIDO"), N("CADENA")),
                                        T("EXISTE")))),
        ("op", C(T("="), T("!="), T(">"), T("<"), T(">="), T("<="))),
        ("campo", R(N("IDENTIFICADOR"), T("."))),
        ("valor", C(N("numero"), N("CADENA"), T("VERDADERO"), T("FALSO"), T("NULO"))),
        ("numero", S(O(T("-")), N("NUMERO"))),
    ]
    escribir("sintaxis.json", json.dumps(reglas, ensure_ascii=False, indent=1))


def scanner_flujo():
    escribir("scanner_flujo.dot", f"""digraph SF {{ rankdir=TB; bgcolor="white"; nodesep=0.35; ranksep=0.28;
  node [{FUENTE}, fontsize=10.5, shape=box, style="rounded,filled", fillcolor="{CLARO}", color="{AZUL}"];
  edge [{FUENTE}, fontsize=9.5, color="#404040", arrowsize=0.65];
  ini [label="Inicio", shape=oval, fillcolor="{AZUL}", fontcolor=white];
  q1 [label="¿Quedan caracteres?", shape=diamond, fillcolor="#FFF2CC", color="#BF9000"];
  a [label="estado ← q0; inicio ← posición"];
  b [label="¿Existe δ(estado, c)\npara el carácter c?", shape=diamond, fillcolor="#FFF2CC", color="#BF9000"];
  c [label="estado ← δ(estado, c)\navanzar al siguiente carácter"];
  d [label="¿Se consumió algún\ncarácter?", shape=diamond, fillcolor="#FFF2CC", color="#BF9000"];
  e101 [label="apilar E101\n(carácter no reconocido)\ny descartarlo", fillcolor="#F8CBAD", color="#C55A11"];
  f [label="¿El estado es final?", shape=diamond, fillcolor="#FFF2CC", color="#BF9000"];
  ef [label="apilar el error del estado\n(q3→E103, q5→E102, q10→E104)\ny descartar el lexema", fillcolor="#F8CBAD", color="#C55A11"];
  g [label="¿Número seguido de\n'.' o de una letra?", shape=diamond, fillcolor="#FFF2CC", color="#BF9000"];
  e103 [label="apilar E103 / E105\ny descartar el lexema", fillcolor="#F8CBAD", color="#C55A11"];
  h [label="tipo ← token_de_estado(estado)"];
  i [label="¿Blanco o comentario?", shape=diamond, fillcolor="#FFF2CC", color="#BF9000"];
  j [label="crear Token(tipo, lexema, valor,\nlínea, columna, estado)\ny agregarlo a la lista", fillcolor="{VERDE}", color="{VERDE_OSC}"];
  fin [label="agregar FIN y entregar\nla lista al analizador sintáctico", fillcolor="{VERDE}", color="{VERDE_OSC}"];
  conA [label="A", shape=circle, width=0.35, fixedsize=true, fillcolor=white, fontsize=11];
  ini -> q1; conA -> q1; q1 -> a [label="sí"]; q1 -> fin [label="no"];
  a -> b; b -> c [label="sí"]; c -> b;
  b -> d [label="no"]; d -> e101 [label="no"]; d -> f [label="sí"];
  f -> ef [label="no"]; f -> g [label="sí"];
  g -> e103 [label="sí"]; g -> h [label="no"];
  h -> i; i -> j [label="no"];
  r1 [label="A", shape=circle, width=0.35, fixedsize=true, fillcolor=white, fontsize=11];
  r2 [label="A", shape=circle, width=0.35, fixedsize=true, fillcolor=white, fontsize=11];
  r3 [label="A", shape=circle, width=0.35, fixedsize=true, fillcolor=white, fontsize=11];
  r4 [label="A", shape=circle, width=0.35, fixedsize=true, fillcolor=white, fontsize=11];
  r5 [label="A", shape=circle, width=0.35, fixedsize=true, fillcolor=white, fontsize=11];
  e101 -> r1; ef -> r2; e103 -> r3; i -> r4 [label="sí (se ignora)"]; j -> r5;
  nota [label="A = volver a «¿Quedan caracteres?»", shape=plaintext, style="", fontsize=9.5];
  {{ rank=same; ini; nota; }}
  {{ rank=same; conA; q1; }}
}}""")


def arquitectura():
    """Arquitectura general: todas las flechas son continuas y la tabla de símbolos está
    conectada con los analizadores léxico, sintáctico y semántico."""
    escribir("arquitectura.dot", f"""digraph ARQ {{ rankdir=TB; bgcolor="white"; nodesep=0.55; ranksep=0.42; newrank=true;
  node [{FUENTE}, fontsize=11, shape=box, style="rounded,filled", fillcolor="{CLARO}", color="{AZUL}", penwidth=1.3];
  edge [{FUENTE}, fontsize=9, color="#404040", arrowsize=0.7, penwidth=1.1];
  fuente [label="Programa\\nDOCQL (.docql)", shape=note, fillcolor=white];
  lex [label="Analizador léxico\\n(AFD carácter\\npor carácter)"];
  sin [label="Analizador sintáctico\\n(descendente\\nrecursivo LL(1))"];
  sem [label="Analizador\\nsemántico"];
  ci [label="Generador de\\ncódigo intermedio\\n(cuádruplos)"];
  gen [label="Generador de\\ncomandos MongoDB"];
  sal [label="Comandos MongoDB\\n(find, aggregate,\\ninsertOne, ...)", shape=note, fillcolor="{VERDE}", color="{VERDE_OSC}"];
  ts [label=<<B>Tabla de símbolos</B><BR/><FONT POINT-SIZE="9">palabras reservadas (ID 1–38)<BR/>identificadores (ID 39+)<BR/>declaraciones por ámbito</FONT>>,
      shape=cylinder, fillcolor="#FFF2CC", color="#BF9000", penwidth=1.6];
  pe [label="Pila de errores\\n(E1xx-E4xx, Wxxx)", shape=box3d, fillcolor="#F8CBAD", color="#C55A11"];
  fuente -> lex [label="caracteres"];
  lex -> sin [label="tokens con ID", penwidth=1.8];
  sin -> sem [label="AST", penwidth=1.8];
  sem -> ci [label="AST validado", penwidth=1.8];
  ci -> gen [label="cuádruplos", penwidth=1.8];
  gen -> sal [penwidth=1.8];
  lex -> ts [label="consulta ID de palabra\\nreservada / inserta\\nidentificador", color="#BF9000", fontcolor="#7F6000"];
  sin -> ts [label="registra el rol del\\nidentificador", color="#BF9000", fontcolor="#7F6000"];
  sem -> ts [dir=both, label="declara / busca /\\ntipo_de", color="#BF9000", fontcolor="#7F6000"];
  gen -> ts [label="tipo_de", color="#BF9000", fontcolor="#7F6000"];
  lex -> pe [color="#C55A11", label="E1xx", fontcolor="#C55A11"];
  sin -> pe [color="#C55A11", label="E2xx", fontcolor="#C55A11"];
  sem -> pe [color="#C55A11", label="E3xx / Wxxx", fontcolor="#C55A11"];
  gen -> pe [color="#C55A11", label="E4xx", fontcolor="#C55A11"];
  {{ rank=same; sin; ts; }}
  {{ rank=same; sem; pe; }}
}}""")


def estructura_tabla():
    """Estructura de la tabla de símbolos con sus tres secciones y quién las llena."""
    from docql import compilar as _c
    r = _c(open(os.path.join(RAIZ, "ejemplos", "01_tienda.docql"), encoding="utf-8").read())
    t = r.tabla
    pal = "".join(f'<TR><TD>{i}</TD><TD>{p}</TD><TD>{tok}</TD></TR>'
                  for i, p, tok, _ in t.filas_palabras()[:6]) + '<TR><TD>…</TD><TD>…</TD><TD>…</TD></TR>' + \
        "".join(f'<TR><TD>{i}</TD><TD>{p}</TD><TD>{tok}</TD></TR>' for i, p, tok, _ in t.filas_palabras()[-2:])
    ide = "".join(f'<TR><TD>{i}</TD><TD>{lex}</TD><TD>{rol}</TD><TD>{lin}</TD></TR>'
                  for i, lex, rol, lin in t.filas_identificadores())
    dec = "".join(f'<TR><TD>{f[0]}</TD><TD>{f[1]}</TD><TD>{f[2]}</TD><TD>{f[3]}</TD><TD>{f[4]}</TD></TR>'
                  for f in t.filas_declaraciones())
    escribir("tabla_simbolos.dot", f"""digraph TS {{ rankdir=LR; bgcolor="white"; nodesep=0.35; ranksep=0.6;
  node [{FUENTE}, fontsize=10, shape=plaintext];
  edge [{FUENTE}, fontsize=9.5, color="#404040", arrowsize=0.7];
  lex [label="Analizador\\nléxico", shape=box, style="rounded,filled", fillcolor="{CLARO}", color="{AZUL}", fontsize=11];
  sin [label="Analizador\\nsintáctico", shape=box, style="rounded,filled", fillcolor="{CLARO}", color="{AZUL}", fontsize=11];
  sem [label="Analizador\\nsemántico", shape=box, style="rounded,filled", fillcolor="{CLARO}", color="{AZUL}", fontsize=11];
  pal [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">
    <TR><TD BGCOLOR="{AZUL}" COLSPAN="3"><FONT COLOR="white"><B>1) Palabras reservadas (precargadas)</B></FONT></TD></TR>
    <TR><TD BGCOLOR="{CLARO}"><B>ID</B></TD><TD BGCOLOR="{CLARO}"><B>Palabra</B></TD><TD BGCOLOR="{CLARO}"><B>Token</B></TD></TR>
    {pal}</TABLE>>];
  ide [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">
    <TR><TD BGCOLOR="#BF9000" COLSPAN="4"><FONT COLOR="white"><B>2) Identificadores</B></FONT></TD></TR>
    <TR><TD BGCOLOR="#FFF2CC"><B>ID</B></TD><TD BGCOLOR="#FFF2CC"><B>Lexema</B></TD><TD BGCOLOR="#FFF2CC"><B>Rol</B></TD><TD BGCOLOR="#FFF2CC"><B>Líneas</B></TD></TR>
    {ide}</TABLE>>];
  dec [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">
    <TR><TD BGCOLOR="{VERDE_OSC}" COLSPAN="5"><FONT COLOR="white"><B>3) Declaraciones por ámbito</B></FONT></TD></TR>
    <TR><TD BGCOLOR="{VERDE}"><B>ID</B></TD><TD BGCOLOR="{VERDE}"><B>Nombre</B></TD><TD BGCOLOR="{VERDE}"><B>Categoría</B></TD><TD BGCOLOR="{VERDE}"><B>Tipo</B></TD><TD BGCOLOR="{VERDE}"><B>Ámbito</B></TD></TR>
    {dec}</TABLE>>];
  lex -> pal [label="id_palabra(token)"];
  lex -> ide [label="insertar_identificador()"];
  sin -> ide [label="registrar_rol()"];
  sem -> dec [label="insertar / buscar / tipo_de"];
  ide -> dec [label="mismo ID", color="#BF9000", fontcolor="#7F6000"];
  {{ rank=same; lex; sin; sem; }}
}}""")


def scanner_arquitectura():
    escribir("scanner_arquitectura.dot", f"""digraph SCAN {{ rankdir=TB; bgcolor="white"; nodesep=0.45; ranksep=0.38; newrank=true;
  node [{FUENTE}, fontsize=11, shape=box, style="rounded,filled", fillcolor="{CLARO}", color="{AZUL}", penwidth=1.3];
  edge [{FUENTE}, fontsize=9.5, color="#404040", arrowsize=0.7];
  fuente [label="Programa fuente (.docql)", shape=note, fillcolor=white];
  lector [label=<<B>1. Lector de caracteres</B><BR/><FONT POINT-SIZE="9">texto completo en memoria; posición,<BR/>línea y columna (_avanzar_hasta)</FONT>>];
  clas [label=<<B>2. Clasificador de caracteres</B><BR/><FONT POINT-SIZE="9">clase(c) → símbolo de Σ<BR/>(letra, dígito, comilla, ...)</FONT>>];
  afd [label=<<B>3. Autómata finito determinista</B><BR/><FONT POINT-SIZE="9">mover(estado, c) = δ(estado, clase(c))<BR/>subcadena más larga</FONT>>, penwidth=2];
  tabla [label=<<B>Tabla de transiciones δ</B><BR/><FONT POINT-SIZE="9">q0–q18 + autómata de palabras<BR/>reservadas q19–q208</FONT>>, shape=cylinder, fillcolor="#F2F2F2", color="#7F7F7F"];
  rec [label=<<B>4. Reconocedor de tokens</B><BR/><FONT POINT-SIZE="9">token_de_estado(estado final) →<BR/>Token(tipo, lexema, valor, línea, col, estado, ID)</FONT>>];
  ts [label=<<B>Tabla de símbolos</B><BR/><FONT POINT-SIZE="9">ID de la palabra reservada /<BR/>alta del identificador</FONT>>, shape=cylinder, fillcolor="#FFF2CC", color="#BF9000", penwidth=1.6];
  ign [label=<<B>Filtro</B><BR/><FONT POINT-SIZE="9">blancos (q18) y<BR/>comentarios (q8) se descartan</FONT>>, fillcolor="#F2F2F2", color="#7F7F7F"];
  err [label=<<B>5. Manejador de errores léxicos</B><BR/><FONT POINT-SIZE="9">E101–E105; descarta el lexema<BR/>inválido y continúa</FONT>>, fillcolor="#F8CBAD", color="#C55A11"];
  pila [label="Pila de errores", shape=box3d, fillcolor="#F8CBAD", color="#C55A11"];
  lista [label=<<B>6. Lista de tokens</B><BR/><FONT POINT-SIZE="9">cada token con su ID de la tabla ... + FIN</FONT>>, shape=note, fillcolor="{VERDE}", color="{VERDE_OSC}"];
  parser [label="Analizador sintáctico\\n(consume un token a la vez)", fillcolor="{VERDE}", color="{VERDE_OSC}"];
  fuente -> lector [label="caracteres"];
  lector -> clas [label="c"];
  clas -> afd [label="clase(c)"];
  afd -> tabla [dir=both, label="consulta δ"];
  afd -> rec [label="bloqueo en\\nestado final"];
  afd -> err [label="bloqueo en estado\\nno final / sin transición", color="#C55A11", fontcolor="#C55A11"];
  rec -> ts [dir=both, label="ID", color="#BF9000", fontcolor="#7F6000"];
  rec -> ign;
  rec -> lista [label="token"];
  err -> pila [label="apilar(error)", color="#C55A11", fontcolor="#C55A11"];
  lista -> parser;
  afd -> lector [label="siguiente\\ncarácter", constraint=false];
  {{ rank=same; afd; tabla; }}
  {{ rank=same; rec; err; ts; }}
}}""")


def casos_uso_analizadores():
    """Diagramas de casos de uso de cada analizador: el caso base y los errores que captura."""
    datos = {
        "lexico": ("Analizador léxico", "Programador", [
            ("L1", "Reconocer tokens\\n(AFD carácter por carácter)", None),
            ("L2", "Asignar ID de la tabla\\nde símbolos al token", "L1"),
            ("L3", "Capturar carácter no\\nreconocido (E101)", "L1"),
            ("L4", "Capturar cadena\\nsin cerrar (E102)", "L1"),
            ("L5", "Capturar número\\nmal formado (E103)", "L1"),
            ("L6", "Capturar operador\\nincompleto (E104)", "L1"),
            ("L7", "Capturar identificador que\\ninicia con dígito (E105)", "L1"),
        ]),
        "sintactico": ("Analizador sintáctico", "Programador", [
            ("S1", "Validar la estructura\\n(descenso recursivo LL(1))", None),
            ("S2", "Construir árbol de\\nderivación y AST", "S1"),
            ("S3", "Registrar el rol del\\nidentificador en la tabla", "S1"),
            ("S4", "Capturar token faltante\\no inesperado (E201)", "S1"),
            ("S5", "Capturar sentencia\\nsin ';' (E202)", "S1"),
            ("S6", "Capturar sentencia no\\nreconocida (E203)", "S1"),
            ("S7", "Capturar falta de\\nvalor (E204)", "S1"),
            ("S8", "Recuperarse en modo\\npánico (sincronizar en ';')", "S1"),
        ]),
        "semantico": ("Analizador semántico", "Programador", [
            ("M1", "Validar el significado\\n(tabla de símbolos)", None),
            ("M2", "Declarar bases, colecciones,\\ncampos y alias", "M1"),
            ("M3", "Capturar base, colección o\\ncampo inexistente (E301–E303)", "M1"),
            ("M4", "Capturar tipos\\nincompatibles (E304)", "M1"),
            ("M5", "Capturar operación sin\\nDONDE (E305)", "M1"),
            ("M6", "Capturar funciones y agrupación\\nincorrectas (E306–E307)", "M1"),
            ("M7", "Capturar límite, duplicados y\\nrango ENTRE (E308–E310)", "M1"),
            ("M8", "Emitir advertencias\\n(W301–W303)", "M1"),
        ]),
    }
    for clave, (sistema, actor, casos) in datos.items():
        L = [f'digraph CU {{ rankdir=LR; bgcolor="white"; nodesep=0.12; ranksep=0.7; newrank=true;',
             f'  node [{FUENTE}, fontsize=11];',
             f'  edge [{FUENTE}, fontsize=9, color="#404040", arrowsize=0.7];',
             f'  actor [label=<<FONT POINT-SIZE="26">&#9786;</FONT><BR/>{actor}>, shape=none, fontsize=12];',
             f'  pila [label="Pila de\\nerrores", shape=box3d, style=filled, fillcolor="#F8CBAD", color="#C55A11", fontsize=11];',
             f'  subgraph cluster_s {{ label="{sistema}"; fontname="Arial"; fontsize=13; color="{AZUL}"; style="rounded"; penwidth=1.5;']
        for cid, texto, _ in casos:
            es_error = "Capturar" in texto
            relleno = "#FCE4D6" if es_error else VERDE
            borde = "#C55A11" if es_error else VERDE_OSC
            L.append(f'    {cid} [label="{cid}  {texto}", shape=ellipse, style=filled, fillcolor="{relleno}", '
                     f'color="{borde}", width=2.9];')
        L.append("  }")
        base = casos[0][0]
        L.append(f"  actor -> {base} [arrowhead=none, penwidth=1.3];")
        for cid, texto, padre in casos[1:]:
            # la flecha apunta al caso base (dir=back) pero conserva el orden izquierda -> derecha
            L.append(f'  {padre} -> {cid} [dir=back, label="«extiende»", fontcolor="#555555"];')
            if "Capturar" in texto:
                L.append(f'  {cid} -> pila [color="#C55A11", label="apilar"];')
        L.append("  { rank=min; actor; }")
        L.append("  { rank=max; pila; }")
        L.append("}")
        escribir(f"cu_{clave}.dot", "\n".join(L))


def main():
    os.makedirs(SALIDA, exist_ok=True)
    afd_general()
    afd_palabras()
    sub_automatas()
    automata_pila()
    arbol_derivacion('USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO);\n'
                     'SELECCIONAR nombre, precio DE productos DONDE precio >= 100 Y categoria = "libros" '
                     'ORDENAR POR precio DESC LIMITE 5;', "derivacion_seleccionar", 2, podar=("<filtro>", "<proyeccion>", "<orden>"))
    arbol_derivacion('USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO);\n'
                     'SELECCIONAR nombre, precio DE productos DONDE precio >= 100 Y categoria = "libros" '
                     'ORDENAR POR precio DESC LIMITE 5;', "derivacion_filtro", 2, raiz_en="<filtro>")
    for nt in ("proyeccion", "orden"):
        arbol_derivacion('USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO);\n'
                         'SELECCIONAR nombre, precio DE productos DONDE precio >= 100 Y categoria = "libros" '
                         'ORDENAR POR precio DESC LIMITE 5;', f"derivacion_{nt}", 2, raiz_en=f"<{nt}>")
    arbol_derivacion('USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO);\n'
                     'ELIMINAR DE productos DONDE precio < 10 O NO categoria = "libros";',
                     "derivacion_eliminar", 2)
    arbol_derivacion('CREAR COLECCION productos (nombre TEXTO, precio NUMERO);', "derivacion_crear", 0)
    arbol_ast('USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO);\n'
              'SELECCIONAR nombre, precio DE productos DONDE precio >= 100 Y categoria = "libros" '
              'ORDENAR POR precio DESC LIMITE 5;', "ast_seleccionar", 2)
    arquitectura()
    flujo_compilacion()
    scanner_arquitectura()
    scanner_flujo()
    casos_uso()
    estructura_tabla()
    pila_errores()
    casos_uso_analizadores()
    sintaxis()
    print("Fuentes de diagramas escritas en", SALIDA)


if __name__ == "__main__":
    main()
