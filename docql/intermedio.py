"""Generador de código intermedio de DOCQL: cuádruplos (operador, arg1, arg2, resultado).

Temporales
    t1, t2 ...  condiciones parciales del filtro (resultado de CMP_*, AND, OR, NOT)
    r1, r2 ...  resultados intermedios de una consulta (FIND/AGGR, PROJ, SORT, LIMIT)
    d1, d2 ...  documentos que se van a insertar
    e1, e2 ...  esquemas de colección
    s1, s2 ...  conjuntos de asignaciones de ACTUALIZAR

Operadores
    USAR      base      —          —        selecciona la base
    CAMPO     campo     tipo       e        agrega un campo al esquema e
    CREATE    coleccion e | —      —        crea la colección (con o sin esquema)
    PAR       campo     valor      d        agrega campo:valor al documento d
    INSERT    coleccion d | [d..]  —        inserta uno o varios documentos
    CMP_EQ / CMP_NE / CMP_GT / CMP_GE / CMP_LT / CMP_LE   campo valor t
    CMP_IN    campo     [valores]  t        pertenencia (EN)
    CMP_BETWEEN campo   [a, b]     t        rango cerrado (ENTRE)
    CMP_LIKE  campo     "patrón"   t        expresión regular (PARECIDO)
    CMP_EXISTS campo    —          t        el campo existe (EXISTE)
    AND / OR  t1        t2         t        conjunción / disyunción
    NOT       t1        —          t        negación
    FIND      coleccion t | —      r        consulta simple
    AGGR      coleccion t | —      r        consulta con agregación
    GROUP     r         [campos]   r'       agrupa por campos (— = un solo grupo)
    SUM / AVG / MAX / MIN / COUNT  r  campo|*  alias   función de agregación
    PROJ      r         [campos]   r'       proyección
    SORT      r         campo dir  r'       ordenamiento
    LIMIT     r         n          r'       límite de documentos
    SET       campo     valor      s        asignación de ACTUALIZAR
    UPDATE    coleccion t | TODO   s        actualiza documentos
    DELETE    coleccion t | TODO   —        elimina documentos
"""

from dataclasses import dataclass

from .nodos import (
    Actualizar, Comparacion, Crear, Eliminar, En, Entre, Existe, Insertar, ItemCampo,
    ItemFuncion, Logica, Negacion, Parecido, Seleccionar, Usar, Valor,
)

OP_CMP = {"=": "CMP_EQ", "!=": "CMP_NE", ">": "CMP_GT", ">=": "CMP_GE", "<": "CMP_LT", "<=": "CMP_LE"}
OP_FUNCION = {"SUMA": "SUM", "PROMEDIO": "AVG", "MAXIMO": "MAX", "MINIMO": "MIN", "CONTAR": "COUNT"}


def mostrar(x) -> str:
    """Representación de un argumento de cuádruplo."""
    if x is None:
        return "—"
    if isinstance(x, list):
        return "[" + ", ".join(mostrar(v) for v in x) + "]"
    return str(x)


@dataclass
class Cuadruplo:
    num: int
    op: str
    arg1: object
    arg2: object
    res: object
    sentencia: int          # índice de la sentencia que lo generó
    linea: int

    def fila(self):
        return (self.num, self.op, mostrar(self.arg1), mostrar(self.arg2), mostrar(self.res))

    def __str__(self):
        n, op, a1, a2, r = self.fila()
        return f"({n:>3}) {op:<12} {a1:<18} {a2:<22} {r}"


class GeneradorIntermedio:
    def __init__(self, programa):
        self.programa = programa
        self.cuadruplos = []
        self._cont = {"t": 0, "r": 0, "d": 0, "e": 0, "s": 0}
        self._sentencia = 0
        self._linea = 0

    # ------------------------------------------------------------ utilidades
    def _nuevo(self, prefijo):
        self._cont[prefijo] += 1
        return f"{prefijo}{self._cont[prefijo]}"

    def _emitir(self, op, arg1=None, arg2=None, res=None):
        q = Cuadruplo(len(self.cuadruplos) + 1, op, arg1, arg2, res, self._sentencia, self._linea)
        self.cuadruplos.append(q)
        return q

    # ------------------------------------------------------------ programa
    def generar(self):
        for i, s in enumerate(self.programa.sentencias):
            self._sentencia, self._linea = i, s.linea
            if isinstance(s, Usar):
                self._emitir("USAR", s.base)
            elif isinstance(s, Crear):
                self._crear(s)
            elif isinstance(s, Insertar):
                self._insertar(s)
            elif isinstance(s, Seleccionar):
                self._seleccionar(s)
            elif isinstance(s, Actualizar):
                self._actualizar(s)
            elif isinstance(s, Eliminar):
                t = self._condicion(s.filtro) if s.filtro is not None else "TODO"
                self._emitir("DELETE", s.coleccion, t)
        return self.cuadruplos

    def _crear(self, s):
        if s.campos is None:
            self._emitir("CREATE", s.coleccion)
            return
        e = self._nuevo("e")
        for d in s.campos:
            self._emitir("CAMPO", d.campo.nombre, d.tipo, e)
        self._emitir("CREATE", s.coleccion, e)

    def _insertar(self, s):
        docs = []
        for doc in s.documentos:
            d = self._nuevo("d")
            for par in doc:
                self._emitir("PAR", par.campo.nombre, par.valor, d)
            docs.append(d)
        self._emitir("INSERT", s.coleccion, docs[0] if len(docs) == 1 else docs)

    def _seleccionar(self, s):
        t = self._condicion(s.filtro) if s.filtro is not None else None
        r = self._nuevo("r")
        if s.es_agregacion:
            self._emitir("AGGR", s.coleccion, t, r)
            g = self._nuevo("r")
            self._emitir("GROUP", r, [c.nombre for c in s.agrupar] or None, g)
            r = g
            for item in s.proyeccion:
                if isinstance(item, ItemFuncion):
                    self._emitir(OP_FUNCION[item.funcion], r,
                                 item.campo.nombre if item.campo else "*", item.alias)
            nombres = [p.campo.nombre if isinstance(p, ItemCampo) else p.alias for p in s.proyeccion]
        else:
            self._emitir("FIND", s.coleccion, t, r)
            nombres = None if s.proyeccion == "*" else [p.campo.nombre for p in s.proyeccion]
        if nombres is not None:
            r2 = self._nuevo("r")
            self._emitir("PROJ", r, nombres, r2)
            r = r2
        for o in s.orden:
            r2 = self._nuevo("r")
            self._emitir("SORT", r, f"{o.campo.nombre} {o.direccion}", r2)
            r = r2
        if s.limite is not None:
            r2 = self._nuevo("r")
            self._emitir("LIMIT", r, s.limite, r2)

    def _actualizar(self, s):
        conj = self._nuevo("s")
        for a in s.asignaciones:
            self._emitir("SET", a.campo.nombre, a.valor, conj)
        t = self._condicion(s.filtro) if s.filtro is not None else "TODO"
        self._emitir("UPDATE", s.coleccion, t, conj)

    # ------------------------------------------------------------ expresiones
    def _condicion(self, e):
        """Genera los cuádruplos de una condición y devuelve el temporal resultado."""
        if isinstance(e, Logica):
            t1 = self._condicion(e.izquierda)
            t2 = self._condicion(e.derecha)
            t = self._nuevo("t")
            self._emitir("AND" if e.op == "Y" else "OR", t1, t2, t)
            return t
        if isinstance(e, Negacion):
            t1 = self._condicion(e.expresion)
            t = self._nuevo("t")
            self._emitir("NOT", t1, None, t)
            return t
        t = self._nuevo("t")
        if isinstance(e, Comparacion):
            self._emitir(OP_CMP[e.op], e.campo.nombre, e.valor, t)
        elif isinstance(e, En):
            self._emitir("CMP_IN", e.campo.nombre, list(e.valores), t)
        elif isinstance(e, Entre):
            self._emitir("CMP_BETWEEN", e.campo.nombre, [e.minimo, e.maximo], t)
        elif isinstance(e, Parecido):
            self._emitir("CMP_LIKE", e.campo.nombre, e.patron, t)
        elif isinstance(e, Existe):
            self._emitir("CMP_EXISTS", e.campo.nombre, None, t)
        return t


def tabla_texto(cuadruplos):
    encabezado = ("#", "Operador", "Arg 1", "Arg 2", "Resultado")
    filas = [encabezado] + [tuple(str(c) for c in q.fila()) for q in cuadruplos]
    anchos = [max(len(f[i]) for f in filas) for i in range(5)]
    lineas = []
    for k, f in enumerate(filas):
        lineas.append("  ".join(c.ljust(anchos[i]) for i, c in enumerate(f)).rstrip())
        if k == 0:
            lineas.append("  ".join("-" * a for a in anchos))
    return "\n".join(lineas)
