"""Definición de los tokens de DOCQL.

Cada lexema reconocido por el analizador léxico se convierte en un ``Token`` con:
    tipo       nombre del token (PR_SELECCIONAR, IDENTIFICADOR, NUMERO, ...)
    categoria  clase general (PALABRA_RESERVADA, IDENTIFICADOR, NUMERO, ...)
    lexema     texto tal como aparece en el programa fuente
    valor      valor ya convertido (número, cadena sin comillas, ...)
    linea, columna  posición del primer carácter (empiezan en 1)
"""

import unicodedata
from dataclasses import dataclass
from typing import Any

# ------------------------------------------------------------------ palabras reservadas
# Se reconocen sin distinguir mayúsculas/minúsculas ni acentos
# (SELECCIONAR, seleccionar, Colección, LÍMITE ... son válidas).
PALABRAS_RESERVADAS = [
    "USAR", "CREAR", "COLECCION", "INSERTAR", "EN", "VALORES",
    "SELECCIONAR", "DE", "DONDE", "AGRUPAR", "POR", "ORDENAR", "ASC", "DESC", "LIMITE",
    "ACTUALIZAR", "ESTABLECER", "ELIMINAR", "TODO",
    "Y", "O", "NO", "ENTRE", "PARECIDO", "EXISTE",
    "SUMA", "PROMEDIO", "MAXIMO", "MINIMO", "CONTAR", "ALIAS",
    "TEXTO", "NUMERO", "BOOLEANO", "FECHA",
    "VERDADERO", "FALSO", "NULO",
]

# Función de cada palabra reservada (se usa en reportes y en la documentación).
FUNCION_PALABRA = {
    "USAR": "Selecciona la base de datos de trabajo",
    "CREAR": "Inicia la creación de una colección (CREAR COLECCION)",
    "COLECCION": "Indica que se crea una colección",
    "INSERTAR": "Inicia la inserción de documentos (INSERTAR EN ... VALORES)",
    "EN": "Colección destino en INSERTAR / operador de pertenencia",
    "VALORES": "Introduce los documentos a insertar",
    "SELECCIONAR": "Inicia una consulta de lectura",
    "DE": "Colección consultada o de la que se elimina",
    "DONDE": "Introduce la condición de filtro",
    "AGRUPAR": "Agrupa documentos (AGRUPAR POR)",
    "POR": "Complemento de AGRUPAR POR y ORDENAR POR",
    "ORDENAR": "Define el orden del resultado (ORDENAR POR)",
    "ASC": "Orden ascendente",
    "DESC": "Orden descendente",
    "LIMITE": "Restringe la cantidad de documentos devueltos",
    "ACTUALIZAR": "Modifica documentos (ACTUALIZAR ... ESTABLECER)",
    "ESTABLECER": "Lista de asignaciones de ACTUALIZAR",
    "ELIMINAR": "Borra documentos (ELIMINAR DE)",
    "TODO": "Permite ACTUALIZAR/ELIMINAR sin DONDE de forma explícita",
    "Y": "Conjunción lógica (y separador de ENTRE)",
    "O": "Disyunción lógica",
    "NO": "Negación lógica",
    "ENTRE": "Rango cerrado: campo ENTRE a Y b",
    "PARECIDO": "Coincidencia con un patrón (expresión regular)",
    "EXISTE": "El campo está presente en el documento",
    "SUMA": "Función de agregación: suma",
    "PROMEDIO": "Función de agregación: promedio",
    "MAXIMO": "Función de agregación: máximo",
    "MINIMO": "Función de agregación: mínimo",
    "CONTAR": "Función de agregación: conteo",
    "ALIAS": "Da nombre a un resultado calculado",
    "TEXTO": "Tipo de dato cadena",
    "NUMERO": "Tipo de dato numérico",
    "BOOLEANO": "Tipo de dato lógico",
    "FECHA": "Tipo de dato fecha (\"AAAA-MM-DD\")",
    "VERDADERO": "Literal lógico verdadero",
    "FALSO": "Literal lógico falso",
    "NULO": "Literal nulo",
}

# Delimitadores de un solo carácter -> nombre del token
DELIMITADORES = {
    "(": "PAR_ABRE", ")": "PAR_CIERRA",
    "{": "LLAVE_ABRE", "}": "LLAVE_CIERRA",
    "[": "CORCHETE_ABRE", "]": "CORCHETE_CIERRA",
    ",": "COMA", ";": "PUNTO_Y_COMA", ":": "DOS_PUNTOS", ".": "PUNTO",
}

OPERADORES_RELACIONALES = ["=", "!=", ">", "<", ">=", "<="]

# Descripción legible de cada tipo de token (para mensajes "se esperaba ...").
DESCRIPCION = {
    "IDENTIFICADOR": "un identificador",
    "NUMERO": "un número",
    "CADENA": "una cadena",
    "OP_RELACIONAL": "un operador relacional",
    "ASTERISCO": "'*'",
    "MENOS": "'-'",
    "FIN": "el fin del programa",
    **{v: f"'{k}'" for k, v in DELIMITADORES.items()},
    **{f"PR_{p}": p for p in PALABRAS_RESERVADAS},
}


def normalizar(lexema: str) -> str:
    """Pasa a mayúsculas y quita acentos: 'Colección' -> 'COLECCION'."""
    descompuesto = unicodedata.normalize("NFD", lexema.upper())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def tipo_palabra(lexema: str):
    """Devuelve PR_x si el lexema es palabra reservada, o None."""
    clave = normalizar(lexema)
    return f"PR_{clave}" if clave in PALABRAS_RESERVADAS else None


@dataclass
class Token:
    tipo: str
    lexema: str
    linea: int
    columna: int
    valor: Any = None
    estado: str = ""         # estado final del AFD que reconoció el lexema
    id_simbolo: int = 0      # ID en la tabla de símbolos (palabras reservadas e identificadores)

    @property
    def categoria(self) -> str:
        if self.tipo.startswith("PR_"):
            return "PALABRA_RESERVADA"
        if self.tipo in DELIMITADORES.values():
            return "DELIMITADOR"
        if self.tipo == "ASTERISCO":
            return "COMODIN"
        if self.tipo == "MENOS":
            return "SIGNO"
        return self.tipo

    @property
    def palabra(self) -> str:
        """Nombre de la palabra reservada sin prefijo (SELECCIONAR)."""
        return self.tipo[3:] if self.tipo.startswith("PR_") else self.tipo

    def describir(self) -> str:
        """Texto para mensajes de error: "el identificador 'productos'"."""
        if self.tipo == "FIN":
            return "el fin del programa"
        if self.tipo.startswith("PR_"):
            return f"la palabra reservada {self.palabra}"
        if self.tipo == "IDENTIFICADOR":
            return f"el identificador '{self.lexema}'"
        if self.tipo == "NUMERO":
            return f"el número {self.lexema}"
        if self.tipo == "CADENA":
            return f"la cadena {self.lexema}"
        return f"'{self.lexema}'"

    def __repr__(self):
        return f"Token({self.tipo}, {self.lexema!r}, {self.linea}:{self.columna})"
