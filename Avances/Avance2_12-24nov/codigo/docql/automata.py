"""Autómata finito determinista (AFD) del analizador léxico de DOCQL.

El analizador léxico NO compara el lexema contra una lista de palabras
reservadas ni usa expresiones regulares de Python: recorre el texto carácter por
carácter con la función de transición δ de este autómata, y el ESTADO en el que
termina decide si el lexema es una palabra reservada, un identificador, un
número, una cadena, un operador o un delimitador.

    M = (Q, Σ, δ, q0, F)

    Q  = {q0 ... q18}  ∪  {estados de palabras reservadas}
    Σ  = clases de caracteres (letra, digito, comilla, guion, igual, ...)
    δ  = TRANSICIONES  +  transiciones del autómata de palabras reservadas
    q0 = estado inicial
    F  = estados de aceptación (ACEPTACION y los estados de palabra completa)

Autómata de palabras reservadas
-------------------------------
Las 38 palabras reservadas forman un árbol de prefijos (trie) que sale de q0:
un estado por cada prefijo (U, US, USA, USAR, S, SE, SEL, ...). Se avanza por él
letra por letra (sin distinguir mayúsculas ni acentos). Si una letra o dígito no
continúa ninguna palabra, el autómata pasa a q1 (identificador). Los estados de
palabra completa (USAR, SELECCIONAR, ...) aceptan la palabra reservada; los de
prefijo (US, SEL, ...) aceptan IDENTIFICADOR.

Estados de error: si el autómata se bloquea en un estado NO final se reporta el
error de ERRORES_ESTADO (cadena sin cerrar, número mal formado, '!' sin '=').
"""

import unicodedata

from .tokens import PALABRAS_RESERVADAS

# --------------------------------------------------------------- alfabeto (Σ)
CLASES = [
    "letra", "digito", "comilla", "guion", "igual", "admiracion", "menor", "mayor",
    "punto", "delim", "asterisco", "blanco", "salto", "otro",
]

DESCRIPCION_CLASES = {
    "letra": "A-Z a-z _ y letras acentuadas (á é í ó ú ñ ü)",
    "digito": "0-9",
    "comilla": '"',
    "guion": "-",
    "igual": "=",
    "admiracion": "!",
    "menor": "<",
    "mayor": ">",
    "punto": ".",
    "delim": "( ) { } [ ] , ; :",
    "asterisco": "*",
    "blanco": "espacio, tabulador, retorno de carro",
    "salto": "salto de línea (\\n)",
    "otro": "cualquier otro carácter (#, @, $, %, ...)",
}


def clase(c: str) -> str:
    """Clasifica un carácter en uno de los símbolos del alfabeto del AFD."""
    if c == "_" or c.isalpha():
        return "letra"
    if "0" <= c <= "9":
        return "digito"
    if c == '"':
        return "comilla"
    if c == "-":
        return "guion"
    if c == "=":
        return "igual"
    if c == "!":
        return "admiracion"
    if c == "<":
        return "menor"
    if c == ">":
        return "mayor"
    if c == ".":
        return "punto"
    if c in "(){}[],;:":
        return "delim"
    if c == "*":
        return "asterisco"
    if c == "\n":
        return "salto"
    if c in " \t\r\f\v":
        return "blanco"
    return "otro"


def letra_base(c: str) -> str:
    """Letra en mayúscula y sin acento: 'ó' -> 'O'. Se usa en el autómata de palabras."""
    d = unicodedata.normalize("NFD", c.upper())
    return "".join(x for x in d if unicodedata.category(x) != "Mn")


# --------------------------------------------------------- estados (Q)
DESCRIPCION_ESTADOS = {
    "q0": "Estado inicial",
    "q1": "Identificador (no continúa ninguna palabra reservada)",
    "q2": "Número entero",
    "q3": "Dígitos seguidos de punto (falta la parte decimal)",
    "q4": "Número decimal",
    "q5": "Dentro de una cadena (falta la comilla de cierre)",
    "q6": "Cadena cerrada",
    "q7": "Signo menos '-'",
    "q8": "Comentario '-- ...' hasta fin de línea",
    "q9": "Operador '='",
    "q10": "Admiración '!' (falta '=')",
    "q11": "Operador '!='",
    "q12": "Operador '<'",
    "q13": "Operador '<='",
    "q14": "Operador '>'",
    "q15": "Operador '>='",
    "q16": "Delimitador ( ) { } [ ] , ; : .",
    "q17": "Comodín '*'",
    "q18": "Espacios en blanco y saltos de línea",
}
ESTADOS = list(DESCRIPCION_ESTADOS)
INICIAL = "q0"

# -------------------------------------------------- función de transición (δ)
# Transiciones de los estados "generales". "*" = cualquier otra clase.
# La transición de q0 con una letra y las de los estados de palabra se
# calculan con el autómata de palabras reservadas (función mover()).
TRANSICIONES = {
    "q0": {
        "letra": "P:<letra>", "digito": "q2", "comilla": "q5", "guion": "q7", "igual": "q9",
        "admiracion": "q10", "menor": "q12", "mayor": "q14", "punto": "q16",
        "delim": "q16", "asterisco": "q17", "blanco": "q18", "salto": "q18",
    },
    "q1": {"letra": "q1", "digito": "q1"},
    "q2": {"digito": "q2", "punto": "q3"},
    "q3": {"digito": "q4"},
    "q4": {"digito": "q4"},
    "q5": {"comilla": "q6", "salto": None, "*": "q5"},
    "q6": {},
    "q7": {"guion": "q8"},
    "q8": {"salto": None, "*": "q8"},
    "q9": {},
    "q10": {"igual": "q11"},
    "q11": {},
    "q12": {"igual": "q13"},
    "q13": {},
    "q14": {"igual": "q15"},
    "q15": {},
    "q16": {},
    "q17": {},
    "q18": {"blanco": "q18", "salto": "q18"},
}

# --------------------------------------------- estados de aceptación (F)
# None = el lexema se reconoce pero se ignora (blancos y comentarios).
ACEPTACION = {
    "q1": "IDENTIFICADOR",
    "q2": "NUMERO",
    "q4": "NUMERO",
    "q6": "CADENA",
    "q7": "MENOS",
    "q8": None,
    "q9": "OP_RELACIONAL",
    "q11": "OP_RELACIONAL",
    "q12": "OP_RELACIONAL",
    "q13": "OP_RELACIONAL",
    "q14": "OP_RELACIONAL",
    "q15": "OP_RELACIONAL",
    "q16": "DELIMITADOR",
    "q17": "ASTERISCO",
    "q18": None,
}

ERRORES_ESTADO = {
    "q3": "E103",   # "12."   número mal formado
    "q5": "E102",   # cadena sin cerrar
    "q10": "E104",  # '!' sin '='
}

# ============================================== autómata de palabras reservadas
PALABRAS = set(PALABRAS_RESERVADAS)
PREFIJOS = sorted({p[:i] for p in PALABRAS_RESERVADAS for i in range(1, len(p) + 1)},
                  key=lambda x: (len(x), x))
_PREFIJOS = set(PREFIJOS)
# Cada estado del autómata de palabras recibe un número consecutivo: q19 ... q208
NUMERO_ESTADO = {p: f"q{len(DESCRIPCION_ESTADOS) + i}" for i, p in enumerate(PREFIJOS)}


def estado_palabra(prefijo: str) -> str:
    return "P:" + prefijo


def es_estado_palabra(estado) -> bool:
    return isinstance(estado, str) and estado.startswith("P:")


def prefijo_de(estado: str) -> str:
    return estado[2:]


def transiciones_palabras():
    """Lista (origen, letra, destino) del autómata de palabras reservadas.

    origen 'q0' para la primera letra; destino 'P:<prefijo>'.
    """
    trans = []
    for p in PREFIJOS:
        origen = "q0" if len(p) == 1 else estado_palabra(p[:-1])
        trans.append((origen, p[-1], estado_palabra(p)))
    return trans


# ===================================================================== δ
def mover(estado: str, c: str):
    """δ(estado, c). Devuelve el estado destino o None si no hay transición."""
    k = clase(c)
    if estado == "q0" and k == "letra":
        L = letra_base(c)
        return estado_palabra(L) if L in _PREFIJOS else "q1"
    if es_estado_palabra(estado):
        if k not in ("letra", "digito"):
            return None
        siguiente = prefijo_de(estado) + letra_base(c)
        return estado_palabra(siguiente) if siguiente in _PREFIJOS else "q1"
    tabla = TRANSICIONES.get(estado, {})
    if k in tabla:
        return tabla[k]
    return tabla.get("*")


def es_final(estado: str) -> bool:
    return es_estado_palabra(estado) or estado in ACEPTACION


def token_de_estado(estado: str):
    """Token que reconoce un estado final (None para blancos/comentarios)."""
    if es_estado_palabra(estado):
        p = prefijo_de(estado)
        return f"PR_{p}" if p in PALABRAS else "IDENTIFICADOR"
    return ACEPTACION[estado]


def nombre_estado(estado: str) -> str:
    """Nombre legible: 'P:SEL' -> 'q37 (SEL)'."""
    if es_estado_palabra(estado):
        p = prefijo_de(estado)
        return f"{NUMERO_ESTADO[p]} ({p})"
    return estado


def recorrido(lexema: str):
    """Traza del AFD: devuelve (pasos, estado_final, aceptado, token).

    pasos = [(estado, caracter, siguiente), ...]
    """
    estado = INICIAL
    pasos = []
    for c in lexema:
        siguiente = mover(estado, c)
        pasos.append((estado, c, siguiente))
        if siguiente is None:
            return pasos, estado, False, None
        estado = siguiente
    aceptado = es_final(estado) and estado != INICIAL
    return pasos, estado, aceptado, (token_de_estado(estado) if aceptado else None)


def traza_texto(lexema: str) -> str:
    pasos, final, aceptado, token = recorrido(lexema)
    partes = [nombre_estado(INICIAL)]
    for _, c, sig in pasos:
        partes.append(f"--{c!r}--> {nombre_estado(sig) if sig else '∅'}")
    fin = f"ACEPTA {token}" if aceptado else "RECHAZA"
    return " ".join(partes) + f"   [{fin}]"


def tabla_transiciones():
    """Matriz Estado x Clase de los estados generales (celdas vacías = sin transición).

    La celda q0/letra se muestra como "trie/q1" (autómata de palabras reservadas).
    """
    filas = []
    for q in ESTADOS:
        t = TRANSICIONES[q]
        fila = []
        for k in CLASES:
            if k in t:
                destino = t[k]
            else:
                destino = t.get("*")
            if q == "q0" and k == "letra":
                destino = "PR / q1"
            fila.append(destino or "")
        filas.append(fila)
    return filas


def total_estados():
    return len(ESTADOS) + len(PREFIJOS)
