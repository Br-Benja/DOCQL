"""Motor de ejecución en memoria: interpreta los CUÁDRUPLOS sin necesitar MongoDB.

Sirve para demostrar el caso de uso CU-07 (ver los documentos resultantes) en
cualquier computadora. Simula el subconjunto de MongoDB que genera DOCQL:
use, createCollection, insertOne/insertMany, find + sort + limit, aggregate
($match, $group, $project, $sort, $limit), updateMany y deleteMany.

Cada base de datos es un diccionario de colecciones y cada colección una lista de
documentos (diccionarios de Python).
"""

import copy
import re
from datetime import date, datetime
from itertools import groupby

from .generador import JS, anidar, compacto, js
from .nodos import Valor


class ObjectId(JS):
    def __init__(self, n):
        self.n = n
        super().__init__(f'ObjectId("{n:024x}")')

    def __eq__(self, otro):
        return isinstance(otro, ObjectId) and otro.n == self.n

    def __hash__(self):
        return hash(self.n)


def _valor(v):
    if isinstance(v, Valor):
        if v.tipo == "FECHA":
            return date.fromisoformat(v.valor)
        return v.valor
    return v


def _obtener(doc, campo):
    actual = doc
    for parte in campo.split("."):
        if not isinstance(actual, dict) or parte not in actual:
            return None
        actual = actual[parte]
    return actual


def _existe(doc, campo):
    actual = doc
    for parte in campo.split("."):
        if not isinstance(actual, dict) or parte not in actual:
            return False
        actual = actual[parte]
    return True


def _asignar(doc, campo, valor):
    partes = campo.split(".")
    actual = doc
    for p in partes[:-1]:
        actual = actual.setdefault(p, {})
    actual[partes[-1]] = valor


def _rango(v):
    """Orden de tipos de BSON: null < números < texto < objetos < booleanos < fechas."""
    if v is None:
        return (0, 0)
    if isinstance(v, bool):
        return (4, v)
    if isinstance(v, (int, float)):
        return (1, v)
    if isinstance(v, str):
        return (2, v)
    if isinstance(v, dict):
        return (3, str(v))
    if isinstance(v, (date, datetime)):
        return (5, v)
    return (6, str(v))


def _igual(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    return a == b


def _comparar(a, op, b):
    if op == "CMP_EQ":
        return _igual(a, b)
    if op == "CMP_NE":
        return not _comparar(a, "CMP_EQ", b)
    if a is None or b is None or _rango(a)[0] != _rango(b)[0]:
        return False
    return {"CMP_GT": a > b, "CMP_GE": a >= b, "CMP_LT": a < b, "CMP_LE": a <= b}[op]


def mostrar_doc(obj):
    """Documento -> texto con la sintaxis que muestra mongosh."""
    return js(_a_js(obj))


def _a_js(obj):
    if isinstance(obj, dict):
        return {k: _a_js(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_a_js(v) for v in obj]
    if isinstance(obj, (date, datetime)) and not isinstance(obj, ObjectId):
        return JS(f'ISODate("{obj.isoformat()}T00:00:00.000Z")')
    if isinstance(obj, float) and obj.is_integer():
        return obj
    if isinstance(obj, float):
        return round(obj, 4)
    return obj


class Grupos:
    """Resultado intermedio de GROUP: clave -> documentos, y valores de las funciones."""

    def __init__(self, campos, grupos):
        self.campos = campos
        self.grupos = grupos            # lista de (clave_tupla, [docs])
        self.funciones = {}             # alias -> [valor por grupo]


class MotorMemoria:
    def __init__(self):
        self.bases = {}
        self.base = None
        self._siguiente_id = 1

    def coleccion(self, nombre):
        return self.bases.setdefault(self.base, {}).setdefault(nombre, [])

    # ================================================================ ejecución
    def ejecutar(self, cuadruplos):
        """Ejecuta todos los cuádruplos. Devuelve [(indice, linea, texto_resultado)]."""
        salida = []
        for indice, grupo in groupby(cuadruplos, key=lambda q: q.sentencia):
            grupo = list(grupo)
            salida.append((indice, grupo[0].linea, self._sentencia(grupo)))
        return salida

    def _sentencia(self, quads):
        temp = {}
        orden = {}
        proy = {}
        resultado = None
        for q in quads:
            op = q.op
            if op == "USAR":
                self.base = q.arg1
                self.bases.setdefault(q.arg1, {})
                resultado = f"switched to db {q.arg1}"
            elif op in ("CAMPO", "PAR", "SET"):
                temp.setdefault(q.res, []).append((q.arg1, _valor(q.arg2)))
            elif op == "CREATE":
                self.coleccion(q.arg1)
                resultado = "{ ok: 1 }"
            elif op == "INSERT":
                docs = q.arg2 if isinstance(q.arg2, list) else [q.arg2]
                ids = []
                for d in docs:
                    nuevo = {"_id": ObjectId(self._siguiente_id)}
                    self._siguiente_id += 1
                    nuevo.update(anidar(temp[d]))
                    self.coleccion(q.arg1).append(nuevo)
                    ids.append(nuevo["_id"])
                if len(ids) == 1:
                    resultado = compacto({"acknowledged": True, "insertedId": ids[0]})
                else:
                    resultado = js({"acknowledged": True,
                                    "insertedIds": {str(i): x for i, x in enumerate(ids)}})
            elif op.startswith("CMP_"):
                temp[q.res] = self._predicado(q)
            elif op == "AND":
                a, b = temp[q.arg1], temp[q.arg2]
                temp[q.res] = lambda d, a=a, b=b: a(d) and b(d)
            elif op == "OR":
                a, b = temp[q.arg1], temp[q.arg2]
                temp[q.res] = lambda d, a=a, b=b: a(d) or b(d)
            elif op == "NOT":
                a = temp[q.arg1]
                temp[q.res] = lambda d, a=a: not a(d)
            elif op in ("FIND", "AGGR"):
                pred = temp.get(q.arg2, lambda d: True)
                temp[q.res] = [copy.deepcopy(d) for d in self.coleccion(q.arg1) if pred(d)]
                orden[q.res] = []
            elif op == "GROUP":
                temp[q.res] = self._agrupar(temp[q.arg1], q.arg2 or [])
            elif op in ("SUM", "AVG", "MAX", "MIN", "COUNT"):
                g = temp[q.arg1]
                g.funciones[q.res] = [self._funcion(op, docs, q.arg2) for _, docs in g.grupos]
            elif op == "PROJ":
                if isinstance(temp[q.arg1], Grupos):
                    temp[q.res] = self._proyectar(temp[q.arg1], q.arg2)
                else:                     # find: se proyecta al final (después de sort/limit)
                    temp[q.res] = temp[q.arg1]
                    proy[q.res] = q.arg2
                orden[q.res] = []
            elif op == "SORT":
                campo, direccion = q.arg2.rsplit(" ", 1)
                temp[q.res] = temp[q.arg1]
                orden[q.res] = orden.get(q.arg1, []) + [(campo, direccion == "DESC")]
                proy[q.res] = proy.get(q.arg1)
            elif op == "LIMIT":
                docs = self._ordenar(temp[q.arg1], orden.get(q.arg1, []))
                temp[q.res] = docs[: q.arg2.valor]
                orden[q.res] = []
                proy[q.res] = proy.get(q.arg1)
            elif op == "UPDATE":
                pred = (lambda d: True) if q.arg2 == "TODO" else temp[q.arg2]
                encontrados = modificados = 0
                for d in self.coleccion(q.arg1):
                    if pred(d):
                        encontrados += 1
                        antes = copy.deepcopy(d)
                        for campo, valor in temp[q.res]:
                            _asignar(d, campo, valor)
                        modificados += d != antes
                resultado = compacto({"acknowledged": True, "matchedCount": encontrados,
                                      "modifiedCount": modificados})
            elif op == "DELETE":
                pred = (lambda d: True) if q.arg2 == "TODO" else temp[q.arg2]
                col = self.coleccion(q.arg1)
                quedan = [d for d in col if not pred(d)]
                borrados = len(col) - len(quedan)
                col[:] = quedan
                resultado = compacto({"acknowledged": True, "deletedCount": borrados})
            ultimo = q.res
        if any(q.op in ("FIND", "AGGR") for q in quads):
            docs = temp[ultimo]
            if isinstance(docs, Grupos):
                docs = self._proyectar(docs, docs.campos + list(docs.funciones))
            docs = self._ordenar(docs, orden.get(ultimo, []))
            if proy.get(ultimo):
                docs = self._proyectar(docs, proy[ultimo])
            if not docs:
                return "(ningún documento coincide)"
            return "\n".join(mostrar_doc(d) for d in docs) + \
                f"\n({len(docs)} documento{'s' if len(docs) != 1 else ''})"
        return resultado

    # ================================================================ auxiliares
    def _predicado(self, q):
        op, campo = q.op, q.arg1
        if op == "CMP_EXISTS":
            return lambda d: _existe(d, campo)
        if op == "CMP_IN":
            valores = [_valor(v) for v in q.arg2]
            return lambda d: any(_comparar(_obtener(d, campo), "CMP_EQ", v) for v in valores)
        if op == "CMP_BETWEEN":
            a, b = _valor(q.arg2[0]), _valor(q.arg2[1])
            return lambda d: (_comparar(_obtener(d, campo), "CMP_GE", a) and
                              _comparar(_obtener(d, campo), "CMP_LE", b))
        if op == "CMP_LIKE":
            patron = re.compile(q.arg2.valor)
            return lambda d: isinstance(_obtener(d, campo), str) and \
                bool(patron.search(_obtener(d, campo)))
        valor = _valor(q.arg2)
        return lambda d: _comparar(_obtener(d, campo), op, valor)

    @staticmethod
    def _agrupar(docs, campos):
        grupos = {}
        for d in docs:
            clave = tuple(_obtener(d, c) for c in campos)
            grupos.setdefault(clave, []).append(d)
        return Grupos(list(campos), list(grupos.items()))

    @staticmethod
    def _funcion(op, docs, campo):
        if op == "COUNT":
            return len(docs) if campo == "*" else sum(_obtener(d, campo) is not None for d in docs)
        valores = [_obtener(d, campo) for d in docs]
        valores = [v for v in valores if v is not None]
        numeros = [v for v in valores if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if op == "SUM":
            return sum(numeros)
        if op == "AVG":
            return sum(numeros) / len(numeros) if numeros else None
        if not valores:
            return None
        return max(valores, key=_rango) if op == "MAX" else min(valores, key=_rango)

    @staticmethod
    def _proyectar(entrada, campos):
        if isinstance(entrada, Grupos):
            salida = []
            for i, (clave, _) in enumerate(entrada.grupos):
                doc = {}
                for c in campos:
                    if c in entrada.funciones:
                        doc[c] = entrada.funciones[c][i]
                    elif c in entrada.campos:
                        _asignar(doc, c, clave[entrada.campos.index(c)])
                salida.append(doc)
            return salida
        salida = []
        for d in entrada:
            nuevo = {}
            for c in campos:
                if _existe(d, c):
                    _asignar(nuevo, c, _obtener(d, c))
            salida.append(nuevo)
        return salida

    @staticmethod
    def _ordenar(docs, criterios):
        docs = list(docs)
        for campo, desc in reversed(criterios):      # ordenamientos estables
            docs.sort(key=lambda d: _rango(_obtener(d, campo)), reverse=desc)
        return docs

    def contenido(self):
        """Estado final de la base simulada (para mostrarlo en el IDE)."""
        lineas = []
        for base, cols in self.bases.items():
            lineas.append(f"Base de datos: {base}")
            for nombre, docs in cols.items():
                lineas.append(f"  Colección {nombre} ({len(docs)} documentos)")
                for d in docs:
                    lineas.append("    " + compacto(_a_js(d)))
        return "\n".join(lineas)
