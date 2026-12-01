"""Generador final: traduce los CUÁDRUPLOS a comandos del shell de MongoDB.

El generador no vuelve a mirar el árbol sintáctico: recorre la lista lineal de
cuádruplos (agrupados por sentencia) y va construyendo los documentos de filtro,
proyección, orden, etc. a partir de los temporales.

    USAR bd                     use bd
    CREATE                      db.createCollection(..., { validator: { $jsonSchema } })
    INSERT                      insertOne / insertMany
    FIND + PROJ + SORT + LIMIT  find(filtro, proyección).sort().limit()
    AGGR + GROUP + funciones    aggregate([$match, $group, $project, $sort, $limit])
    UPDATE                      updateMany(filtro, { $set: ... })
    DELETE                      deleteMany(filtro)

Errores de traducción (E4xx):
    E401  PARECIDO aplicado a un campo que no es TEXTO
    E402  patrón de PARECIDO que no es una expresión regular válida
"""

import json
import re
from itertools import groupby

from .errores import PilaErrores
from .nodos import Valor

CMP_MONGO = {"CMP_NE": "$ne", "CMP_GT": "$gt", "CMP_GE": "$gte", "CMP_LT": "$lt", "CMP_LE": "$lte"}
BSON = {"TEXTO": "string", "NUMERO": "number", "BOOLEANO": "bool", "FECHA": "date"}
ACUMULADOR = {"SUM": "$sum", "AVG": "$avg", "MAX": "$max", "MIN": "$min"}
ANCHO = 92
IDENT_JS = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")


class JS:
    """Fragmento de JavaScript que se escribe tal cual, p. ej. ISODate("2026-11-14")."""

    def __init__(self, texto):
        self.texto = texto


# ===================================================== serializador a sintaxis JS
def _clave(k):
    return k if IDENT_JS.fullmatch(k) else json.dumps(k, ensure_ascii=False)


def compacto(obj):
    if isinstance(obj, JS):
        return obj.texto
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        return "{ " + ", ".join(f"{_clave(k)}: {compacto(v)}" for k, v in obj.items()) + " }"
    if isinstance(obj, list):
        return "[ " + ", ".join(compacto(v) for v in obj) + " ]" if obj else "[]"
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if obj is None:
        return "null"
    if isinstance(obj, float):
        return str(int(obj)) if obj.is_integer() and abs(obj) < 1e15 else repr(obj)
    if isinstance(obj, int):
        return str(obj)
    return json.dumps(obj, ensure_ascii=False)


def js(obj, sangria=0, inicio=None):
    """Texto JS: una línea si cabe; si no, parte el objeto en varias líneas.

    sangria = espacios de la línea donde empieza el objeto;
    inicio  = columna donde empieza el objeto en su primera línea.
    """
    inicio = sangria if inicio is None else inicio
    linea = compacto(obj)
    if len(linea) + inicio <= ANCHO or not isinstance(obj, (dict, list)) or not obj:
        return linea
    interior = " " * (sangria + 2)
    if isinstance(obj, dict):
        partes = []
        for k, v in obj.items():
            prefijo = f"{interior}{_clave(k)}: "
            partes.append(prefijo + js(v, sangria + 2, len(prefijo)))
        return "{\n" + ",\n".join(partes) + "\n" + " " * sangria + "}"
    partes = [interior + js(v, sangria + 2) for v in obj]
    return "[\n" + ",\n".join(partes) + "\n" + " " * sangria + "]"


def valor_js(v):
    if isinstance(v, Valor):
        if v.tipo == "FECHA":
            return JS(f"ISODate({json.dumps(v.valor)})")
        return v.valor
    return v


def anidar(pares):
    """[("direccion.ciudad", x)] -> {"direccion": {"ciudad": x}}"""
    doc = {}
    for nombre, valor in pares:
        partes = nombre.split(".")
        actual = doc
        for p in partes[:-1]:
            actual = actual.setdefault(p, {})
        actual[partes[-1]] = valor
    return doc


# ============================================================== generador
class Consulta:
    """Estado de una consulta mientras se recorren sus cuádruplos."""

    def __init__(self, coleccion, filtro, agregacion):
        self.coleccion = coleccion
        self.filtro = filtro
        self.agregacion = agregacion
        self.grupo = None            # lista de campos o [] (un solo grupo)
        self.acumuladores = []       # (alias, op, campo)
        self.proyeccion = None
        self.orden = []
        self.limite = None


class GeneradorMongo:
    def __init__(self, cuadruplos, tabla, pila: PilaErrores, modo_script=False):
        self.cuadruplos = cuadruplos
        self.tabla = tabla
        self.pila = pila
        self.modo_script = modo_script   # True: salida para "mongosh archivo.js"
        self.base = None
        self.temp = {}                   # t -> filtro, d -> documento, e -> esquema, s -> $set
        self.comandos = []               # (indice_sentencia, linea, comando)

    def generar(self):
        for indice, grupo in groupby(self.cuadruplos, key=lambda q: q.sentencia):
            grupo = list(grupo)
            comando = self._sentencia(grupo)
            if comando is not None:
                self.comandos.append((indice, grupo[0].linea, comando))
        return self.comandos

    # ------------------------------------------------------------ sentencia
    def _sentencia(self, quads):
        coleccion = next((q.arg1 for q in quads if q.op in
                          ("FIND", "AGGR", "UPDATE", "DELETE", "INSERT", "CREATE")), None)
        consulta = None
        comando = None
        for q in quads:
            op = q.op
            if op == "USAR":
                self.base = q.arg1
                comando = (f"db = db.getSiblingDB({json.dumps(q.arg1)})" if self.modo_script
                           else f"use {q.arg1}")
            elif op == "CAMPO":
                self.temp.setdefault(q.res, []).append((q.arg1, q.arg2))
            elif op == "CREATE":
                comando = self._crear(q)
            elif op == "PAR":
                self.temp.setdefault(q.res, []).append((q.arg1, valor_js(q.arg2)))
            elif op == "INSERT":
                docs = q.arg2 if isinstance(q.arg2, list) else [q.arg2]
                objetos = [anidar(self.temp[d]) for d in docs]
                if len(objetos) == 1:
                    comando = self._llamada(q.arg1, "insertOne", [objetos[0]])
                else:
                    comando = self._llamada(q.arg1, "insertMany", [objetos])
            elif op.startswith("CMP_") or op in ("AND", "OR", "NOT"):
                filtro = self._condicion(q, coleccion)
                if filtro is None:
                    return None
                self.temp[q.res] = filtro
            elif op in ("FIND", "AGGR"):
                consulta = Consulta(q.arg1, self.temp.get(q.arg2), op == "AGGR")
            elif op == "GROUP":
                consulta.grupo = q.arg2 or []
            elif op in ("SUM", "AVG", "MAX", "MIN", "COUNT"):
                consulta.acumuladores.append((q.res, op, q.arg2))
            elif op == "PROJ":
                consulta.proyeccion = q.arg2
            elif op == "SORT":
                campo, direccion = q.arg2.rsplit(" ", 1)
                consulta.orden.append((campo, -1 if direccion == "DESC" else 1))
            elif op == "LIMIT":
                consulta.limite = q.arg2.valor
            elif op == "SET":
                self.temp.setdefault(q.res, []).append((q.arg1, valor_js(q.arg2)))
            elif op == "UPDATE":
                filtro = {} if q.arg2 == "TODO" else self.temp[q.arg2]
                cambios = dict(self.temp[q.res])
                comando = self._llamada(q.arg1, "updateMany", [filtro, {"$set": cambios}])
            elif op == "DELETE":
                filtro = {} if q.arg2 == "TODO" else self.temp[q.arg2]
                comando = self._llamada(q.arg1, "deleteMany", [filtro])
        if consulta is not None:
            comando = self._aggregate(consulta) if consulta.agregacion else self._find(consulta)
        if self.modo_script and comando and not comando.startswith("db = "):
            comando = f"printjson({comando}{'.toArray()' if consulta else ''})"
        return comando

    # ------------------------------------------------------------ comandos
    def _base_coleccion(self, coleccion):
        return f"db.{coleccion}" if IDENT_JS.fullmatch(coleccion) else \
            f"db.getCollection({json.dumps(coleccion)})"

    def _llamada(self, coleccion, metodo, argumentos, cadena=""):
        base = self._base_coleccion(coleccion)
        linea = f"{base}.{metodo}({', '.join(compacto(a) for a in argumentos)}){cadena}"
        if len(linea) <= ANCHO:
            return linea
        if len(argumentos) == 1 and isinstance(argumentos[0], list):   # insertMany([...])
            partes = ",\n".join("  " + js(a, 2) for a in argumentos[0])
            return f"{base}.{metodo}([\n{partes}\n]){cadena}"
        partes = ",\n".join("  " + js(a, 2) for a in argumentos)
        return f"{base}.{metodo}(\n{partes}\n){cadena}"

    def _crear(self, q):
        if q.arg2 is None:
            return f"db.createCollection({json.dumps(q.arg1)})"
        propiedades = {}
        for campo, tipo in self.temp[q.arg2]:
            partes = campo.split(".")
            actual = propiedades
            for p in partes[:-1]:
                nodo = actual.setdefault(p, {"bsonType": "object", "properties": {}})
                actual = nodo["properties"]
            actual[partes[-1]] = {"bsonType": BSON[tipo]}
        opciones = {"validator": {"$jsonSchema": {"bsonType": "object", "properties": propiedades}}}
        prefijo = f"db.createCollection({json.dumps(q.arg1)}, "
        return prefijo + js(opciones, 0, len(prefijo)) + ")"

    def _find(self, c: Consulta):
        filtro = c.filtro
        proyeccion = None
        if c.proyeccion is not None:
            proyeccion = {campo: 1 for campo in c.proyeccion}
            if "_id" not in proyeccion:
                proyeccion["_id"] = 0
        argumentos = []
        if filtro is not None or proyeccion is not None:
            argumentos.append(filtro if filtro is not None else {})
        if proyeccion is not None:
            argumentos.append(proyeccion)
        cadena = ""
        if c.orden:
            cadena += f".sort({compacto(dict(c.orden))})"
        if c.limite is not None:
            cadena += f".limit({c.limite})"
        return self._llamada(c.coleccion, "find", argumentos, cadena)

    def _aggregate(self, c: Consulta):
        etapas = []
        if c.filtro is not None:
            etapas.append({"$match": c.filtro})
        if len(c.grupo) == 0:
            id_grupo = None
        elif len(c.grupo) == 1:
            id_grupo = "$" + c.grupo[0]
        else:
            id_grupo = {g.replace(".", "_"): "$" + g for g in c.grupo}
        grupo = {"_id": id_grupo}
        for alias, op, campo in c.acumuladores:
            if op == "COUNT":
                if campo == "*":
                    grupo[alias] = {"$sum": 1}
                else:
                    grupo[alias] = {"$sum": {"$cond": [
                        {"$eq": [{"$ifNull": ["$" + campo, None]}, None]}, 0, 1]}}
            else:
                grupo[alias] = {ACUMULADOR[op]: "$" + campo}
        etapas.append({"$group": grupo})
        proyeccion = {"_id": 0}
        alias = {a for a, _, _ in c.acumuladores}
        for nombre in c.proyeccion or []:
            if nombre in alias:
                proyeccion[nombre] = 1
            elif len(c.grupo) == 1:
                proyeccion[nombre] = "$_id"
            else:
                proyeccion[nombre] = "$_id." + nombre.replace(".", "_")
        etapas.append({"$project": proyeccion})
        if c.orden:
            etapas.append({"$sort": dict(c.orden)})
        if c.limite is not None:
            etapas.append({"$limit": c.limite})
        base = self._base_coleccion(c.coleccion)
        cuerpo = ",\n".join("  " + js(e, 2) for e in etapas)
        return f"{base}.aggregate([\n{cuerpo}\n])"

    # ------------------------------------------------------------ condiciones
    def _condicion(self, q, coleccion):
        op = q.op
        if op == "CMP_EQ":
            return {q.arg1: valor_js(q.arg2)}
        if op in CMP_MONGO:
            return {q.arg1: {CMP_MONGO[op]: valor_js(q.arg2)}}
        if op == "CMP_IN":
            return {q.arg1: {"$in": [valor_js(v) for v in q.arg2]}}
        if op == "CMP_BETWEEN":
            return {q.arg1: {"$gte": valor_js(q.arg2[0]), "$lte": valor_js(q.arg2[1])}}
        if op == "CMP_EXISTS":
            return {q.arg1: {"$exists": True}}
        if op == "CMP_LIKE":
            tipo = self.tabla.tipo_de(q.arg1, self.base, coleccion) if self.tabla else None
            if tipo is not None and tipo != "TEXTO":
                self.pila.registrar("E401", q.arg2.linea, q.arg2.columna,
                                    f"PARECIDO solo se aplica a campos de texto; "
                                    f"'{q.arg1}' es {tipo}")
                return None
            try:
                re.compile(q.arg2.valor)
            except re.error as e:
                self.pila.registrar("E402", q.arg2.linea, q.arg2.columna,
                                    f"el patrón {q.arg2} no es una expresión regular válida ({e.msg})")
                return None
            return {q.arg1: {"$regex": q.arg2.valor}}
        if op in ("AND", "OR"):
            clave = "$and" if op == "AND" else "$or"
            partes = []
            for t in (q.arg1, q.arg2):
                f = self.temp[t]
                # aplanar: (a Y b) Y c  ->  { $and: [a, b, c] }
                if list(f.keys()) == [clave]:
                    partes.extend(f[clave])
                else:
                    partes.append(f)
            return {clave: partes}
        if op == "NOT":
            return {"$nor": [self.temp[q.arg1]]}
        raise ValueError(op)
