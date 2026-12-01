"""Nodos del árbol sintáctico abstracto (AST) de DOCQL y del árbol de derivación."""

from dataclasses import dataclass, field
from typing import List, Optional


# ======================================================== árbol de derivación
class NodoDerivacion:
    """Nodo del árbol de derivación (árbol de análisis concreto).

    Los no terminales se escriben <asi>; las hojas son los tokens consumidos.
    """

    def __init__(self, etiqueta, terminal=False, token=None):
        self.etiqueta = etiqueta
        self.terminal = terminal
        self.token = token
        self.hijos = []

    def agregar(self, hijo):
        self.hijos.append(hijo)
        return hijo

    def texto(self, prefijo="", ultimo=True, raiz=True):
        lineas = []
        conector = "" if raiz else ("└── " if ultimo else "├── ")
        lineas.append(prefijo + conector + self.etiqueta)
        nuevo = prefijo + ("" if raiz else ("    " if ultimo else "│   "))
        for i, h in enumerate(self.hijos):
            lineas.extend(h.texto(nuevo, i == len(self.hijos) - 1, False))
        return lineas

    def hojas(self):
        if self.terminal:
            return [self.etiqueta]
        r = []
        for h in self.hijos:
            r.extend(h.hojas())
        return r


# ============================================================ AST: auxiliares
@dataclass
class Campo:
    nombre: str              # puede ser anidado: "direccion.ciudad"
    linea: int
    columna: int

    def __str__(self):
        return self.nombre


@dataclass
class Valor:
    tipo: str                # NUMERO | CADENA | BOOLEANO | NULO
    valor: object
    linea: int
    columna: int

    def __str__(self):
        if self.tipo in ("CADENA", "FECHA"):
            return f'"{self.valor}"'
        if self.tipo == "BOOLEANO":
            return "VERDADERO" if self.valor else "FALSO"
        if self.tipo == "NULO":
            return "NULO"
        return _num(self.valor)


def _num(v):
    if isinstance(v, float) and v.is_integer():
        return str(int(v)) if abs(v) < 1e15 else repr(v)
    return str(v)


# ============================================================ expresiones
@dataclass
class Comparacion:
    campo: Campo
    op: str                  # = != > < >= <=
    valor: Valor

    def etiqueta(self):
        return f"Comparación {self.op}"

    def hijos(self):
        return [f"campo: {self.campo}", f"valor: {self.valor}"]


@dataclass
class En:
    campo: Campo
    valores: List[Valor]

    def etiqueta(self):
        return "EN"

    def hijos(self):
        return [f"campo: {self.campo}", "lista: [" + ", ".join(map(str, self.valores)) + "]"]


@dataclass
class Entre:
    campo: Campo
    minimo: Valor
    maximo: Valor

    def etiqueta(self):
        return "ENTRE"

    def hijos(self):
        return [f"campo: {self.campo}", f"desde: {self.minimo}", f"hasta: {self.maximo}"]


@dataclass
class Parecido:
    campo: Campo
    patron: Valor

    def etiqueta(self):
        return "PARECIDO"

    def hijos(self):
        return [f"campo: {self.campo}", f"patrón: {self.patron}"]


@dataclass
class Existe:
    campo: Campo

    def etiqueta(self):
        return "EXISTE"

    def hijos(self):
        return [f"campo: {self.campo}"]


@dataclass
class Logica:
    op: str                  # Y | O
    izquierda: object
    derecha: object

    def etiqueta(self):
        return f"Lógica {self.op}"

    def hijos(self):
        return [self.izquierda, self.derecha]


@dataclass
class Negacion:
    expresion: object

    def etiqueta(self):
        return "NO"

    def hijos(self):
        return [self.expresion]


# ============================================================ sentencias
@dataclass
class Sentencia:
    linea: int
    columna: int


@dataclass
class Usar(Sentencia):
    base: str = ""

    def etiqueta(self):
        return "USAR"

    def hijos(self):
        return [f"base: {self.base}"]


@dataclass
class DefCampo:
    campo: Campo
    tipo: str

    def __str__(self):
        return f"{self.campo} {self.tipo}"


@dataclass
class Crear(Sentencia):
    coleccion: str = ""
    campos: Optional[List[DefCampo]] = None   # None = colección sin esquema

    def etiqueta(self):
        return "CREAR COLECCION"

    def hijos(self):
        r = [f"colección: {self.coleccion}"]
        if self.campos is None:
            r.append("esquema: (sin esquema)")
        else:
            r.append(("esquema", [f"{c.campo}: {c.tipo}" for c in self.campos]))
        return r


@dataclass
class Par:
    campo: Campo
    valor: Valor


@dataclass
class Insertar(Sentencia):
    coleccion: str = ""
    documentos: List[List[Par]] = field(default_factory=list)

    def etiqueta(self):
        return "INSERTAR"

    def hijos(self):
        r = [f"colección: {self.coleccion}"]
        for i, doc in enumerate(self.documentos, 1):
            r.append((f"documento {i}", [f"{p.campo}: {p.valor}" for p in doc]))
        return r


@dataclass
class ItemCampo:
    campo: Campo

    def __str__(self):
        return str(self.campo)


@dataclass
class ItemFuncion:
    funcion: str             # SUMA PROMEDIO MAXIMO MINIMO CONTAR
    campo: Optional[Campo]   # None => CONTAR(*)
    alias: str
    linea: int
    columna: int
    linea_alias: int = 0
    columna_alias: int = 0

    def __str__(self):
        return f"{self.funcion}({self.campo or '*'}) ALIAS {self.alias}"


@dataclass
class Orden:
    campo: Campo
    direccion: str = "ASC"

    def __str__(self):
        return f"{self.campo} {self.direccion}"


@dataclass
class Seleccionar(Sentencia):
    proyeccion: object = "*"                  # "*" o lista de ItemCampo/ItemFuncion
    coleccion: str = ""
    linea_coleccion: int = 0
    columna_coleccion: int = 0
    filtro: object = None
    agrupar: List[Campo] = field(default_factory=list)
    orden: List[Orden] = field(default_factory=list)
    limite: Optional[Valor] = None

    @property
    def es_agregacion(self):
        return bool(self.agrupar) or (self.proyeccion != "*" and
                                      any(isinstance(p, ItemFuncion) for p in self.proyeccion))

    def etiqueta(self):
        return "SELECCIONAR"

    def hijos(self):
        proy = "*" if self.proyeccion == "*" else ", ".join(map(str, self.proyeccion))
        r = [f"proyección: {proy}", f"colección: {self.coleccion}"]
        if self.filtro is not None:
            r.append(("DONDE", [self.filtro]))
        if self.agrupar:
            r.append("AGRUPAR POR: " + ", ".join(map(str, self.agrupar)))
        if self.orden:
            r.append("ORDENAR POR: " + ", ".join(map(str, self.orden)))
        if self.limite is not None:
            r.append(f"LIMITE: {self.limite}")
        return r


@dataclass
class Asignacion:
    campo: Campo
    valor: Valor

    def __str__(self):
        return f"{self.campo} = {self.valor}"


@dataclass
class Actualizar(Sentencia):
    coleccion: str = ""
    linea_coleccion: int = 0
    columna_coleccion: int = 0
    asignaciones: List[Asignacion] = field(default_factory=list)
    filtro: object = None
    todo: bool = False

    def etiqueta(self):
        return "ACTUALIZAR"

    def hijos(self):
        r = [f"colección: {self.coleccion}",
             ("ESTABLECER", [str(a) for a in self.asignaciones])]
        if self.filtro is not None:
            r.append(("DONDE", [self.filtro]))
        if self.todo:
            r.append("TODO")
        return r


@dataclass
class Eliminar(Sentencia):
    coleccion: str = ""
    linea_coleccion: int = 0
    columna_coleccion: int = 0
    filtro: object = None
    todo: bool = False

    def etiqueta(self):
        return "ELIMINAR"

    def hijos(self):
        r = [f"colección: {self.coleccion}"]
        if self.filtro is not None:
            r.append(("DONDE", [self.filtro]))
        if self.todo:
            r.append("TODO")
        return r


@dataclass
class Programa:
    sentencias: list

    def etiqueta(self):
        return "Programa"

    def hijos(self):
        return list(self.sentencias)


# ================================================================ utilidades
def estructura(nodo):
    """Convierte cualquier nodo del AST en (etiqueta, [hijos]) para mostrarlo."""
    if isinstance(nodo, str):
        return (nodo, [])
    if isinstance(nodo, tuple):
        etiqueta, hijos = nodo
        return (etiqueta, [estructura(h) for h in hijos])
    etiqueta = nodo.etiqueta()
    if isinstance(nodo, Sentencia):
        etiqueta += f"  (línea {nodo.linea})"
    return (etiqueta, [estructura(h) for h in nodo.hijos()])


def arbol_texto(nodo):
    """Árbol del AST en texto con conectores ├── └──."""
    lineas = []

    def rec(est, prefijo, ultimo, raiz):
        etiqueta, hijos = est
        conector = "" if raiz else ("└── " if ultimo else "├── ")
        lineas.append(prefijo + conector + etiqueta)
        nuevo = prefijo + ("" if raiz else ("    " if ultimo else "│   "))
        for i, h in enumerate(hijos):
            rec(h, nuevo, i == len(hijos) - 1, False)

    rec(estructura(nodo), "", True, True)
    return "\n".join(lineas)
