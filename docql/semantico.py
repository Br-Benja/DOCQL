"""Analizador semántico de DOCQL.

Recorre las sentencias en orden (una declaración debe aparecer antes de usarse),
llena la tabla de símbolos y valida el significado de cada sentencia. Todo error
se APILA en la pila de errores y el análisis continúa.

Validaciones
    E301  base de datos activa (USAR antes de cualquier colección)
    E302  colección declarada
    E303  campo existente en el esquema
    E304  tipos compatibles (valor vs. tipo del campo, operador vs. tipo, FECHA válida)
    E305  ELIMINAR / ACTUALIZAR deben llevar DONDE (o TODO de forma explícita)
    E306  función de agregación válida para el tipo del campo
    E307  agrupación coherente
    E308  LIMITE entero mayor que cero
    E309  declaraciones duplicadas (colección, campo, clave, alias, asignación)
    E310  ENTRE con el límite inferior mayor que el superior
    W301  colección sin esquema: se aceptan todos los campos
    W302  INSERTAR en una colección no declarada (MongoDB la crea sin esquema)
    W303  ACTUALIZAR / ELIMINAR con TODO (operación masiva intencional)
"""

from datetime import date

from .errores import PilaErrores
from .nodos import (
    Actualizar, Comparacion, Crear, Eliminar, En, Entre, Existe, Insertar, ItemCampo,
    ItemFuncion, Logica, Negacion, Parecido, Seleccionar, Usar,
)
from .tabla_simbolos import ALIAS, BASE, CAMPO, COLECCION, Simbolo, TablaSimbolos

# tipo de un literal -> tipo DOCQL
TIPO_LITERAL = {"NUMERO": "NUMERO", "CADENA": "TEXTO", "BOOLEANO": "BOOLEANO", "NULO": "NULO"}
FUNCIONES_NUMERICAS = {"SUMA", "PROMEDIO"}
FUNCIONES_ORDEN = {"MAXIMO", "MINIMO"}


def es_fecha(texto) -> bool:
    try:
        date.fromisoformat(texto)
        return len(texto) == 10
    except (TypeError, ValueError):
        return False


class AnalizadorSemantico:
    def __init__(self, programa, pila: PilaErrores, tabla: TablaSimbolos = None):
        self.programa = programa
        self.pila = pila
        self.tabla = tabla if tabla is not None else TablaSimbolos()
        self._avisados_sin_esquema = set()

    def _error(self, codigo, linea, col, mensaje):
        self.pila.registrar(codigo, linea, col, mensaje)

    # ================================================================ recorrido
    def analizar(self):
        for s in self.programa.sentencias:
            s.base_activa = self.tabla.base_activa
            errores_antes = self.pila.num_errores
            if isinstance(s, Usar):
                self._usar(s)
            elif isinstance(s, Crear):
                self._crear(s)
            elif isinstance(s, Insertar):
                self._insertar(s)
            elif isinstance(s, Seleccionar):
                self._seleccionar(s)
            elif isinstance(s, Actualizar):
                self._actualizar(s)
            elif isinstance(s, Eliminar):
                self._eliminar(s)
            s.valida = self.pila.num_errores == errores_antes
        return self.tabla

    # ================================================================ utilidades
    def _base(self, s):
        """E301: comprueba que haya base activa."""
        if self.tabla.base_activa is None:
            self._error("E301", s.linea, s.columna,
                        "no hay base de datos activa; use USAR antes de trabajar con colecciones")
            return False
        return True

    def _coleccion(self, nombre, linea, col):
        """E302: busca la colección en la base activa."""
        c = self.tabla.coleccion(nombre)
        if c is None:
            self._error("E302", linea, col,
                        f"la colección '{nombre}' no existe en la base '{self.tabla.base_activa}' "
                        "(declárela con CREAR COLECCION)")
        return c

    def _aviso_sin_esquema(self, col_simbolo, linea, col):
        clave = (col_simbolo.ambito, col_simbolo.nombre)
        if clave not in self._avisados_sin_esquema:
            self._avisados_sin_esquema.add(clave)
            self._error("W301", linea, col,
                        f"'{col_simbolo.nombre}' no tiene esquema; no se validan sus campos")

    def _tipo_campo(self, col_simbolo, campo, avisar=True):
        """Devuelve el tipo del campo; E303 si no existe. None si no se puede saber."""
        if not col_simbolo.esquema:
            if avisar:
                self._aviso_sin_esquema(col_simbolo, campo.linea, campo.columna)
            s = self.tabla.buscar(campo.nombre, f"{col_simbolo.ambito}.{col_simbolo.nombre}")
            return s.tipo if s else None
        s = self.tabla.buscar(campo.nombre, f"{col_simbolo.ambito}.{col_simbolo.nombre}")
        if s is None:
            self._error("E303", campo.linea, campo.columna,
                        f"el campo '{campo.nombre}' no existe en '{col_simbolo.nombre}'")
            return None
        return s.tipo

    def _compatible(self, tipo_campo, valor, campo, verbo="se compara con"):
        """E304: valor literal compatible con el tipo del campo."""
        if tipo_campo is None or valor.tipo == "NULO":
            return True
        if tipo_campo == "FECHA":
            if valor.tipo == "CADENA" and es_fecha(valor.valor):
                valor.tipo = "FECHA"           # se traducirá como ISODate("...")
                return True
            if valor.tipo == "CADENA":
                self._error("E304", valor.linea, valor.columna,
                            f"'{campo.nombre}' es FECHA y {valor} no es una fecha válida "
                            "(formato \"AAAA-MM-DD\")")
                return False
        elif TIPO_LITERAL.get(valor.tipo) == tipo_campo:
            return True
        self._error("E304", valor.linea, valor.columna,
                    f"'{campo.nombre}' es {tipo_campo} y {verbo} {TIPO_LITERAL.get(valor.tipo)}")
        return False

    # ================================================================ sentencias
    def _usar(self, s: Usar):
        if not self.tabla.existe(s.base, "Global"):
            self.tabla.insertar(Simbolo(s.base, BASE, "—", "Global", s.linea, "Base de datos"))
        self.tabla.base_activa = s.base
        s.base_destino = s.base

    def _crear(self, s: Crear):
        if not self._base(s):
            return
        base = self.tabla.base_activa
        previa = self.tabla.coleccion(s.coleccion)
        if previa is not None and previa.externa:
            # ya existe en el servidor: el programa la vuelve a declarar (el script la conserva)
            self.tabla.quitar_coleccion(previa)
            previa = None
        if previa is not None:
            self._error("E309", s.linea, s.columna,
                        f"la colección '{s.coleccion}' ya fue declarada en la línea {previa.linea}")
            return
        col = self.tabla.insertar(Simbolo(s.coleccion, COLECCION, "—", base, s.linea,
                                          esquema=s.campos is not None))
        if s.campos is None:
            return
        ambito = f"{base}.{s.coleccion}"
        for pos, d in enumerate(s.campos, 1):
            if self.tabla.existe(d.campo.nombre, ambito):
                self._error("E309", d.campo.linea, d.campo.columna,
                            f"el campo '{d.campo.nombre}' está declarado dos veces en '{s.coleccion}'")
                continue
            self.tabla.insertar(Simbolo(d.campo.nombre, CAMPO, d.tipo, ambito, d.campo.linea,
                                        f"Posición {pos}"))
        return col

    def _insertar(self, s: Insertar):
        if not self._base(s):
            return
        col = self.tabla.coleccion(s.coleccion)
        if col is None:
            self._error("W302", s.linea, s.columna,
                        f"la colección '{s.coleccion}' no fue declarada; MongoDB la creará sin esquema")
            col = self.tabla.insertar(Simbolo(s.coleccion, COLECCION, "—", self.tabla.base_activa,
                                              s.linea, esquema=False))
            self._avisados_sin_esquema.add((col.ambito, col.nombre))
        ambito = f"{col.ambito}.{col.nombre}"
        for doc in s.documentos:
            vistos = set()
            for par in doc:
                if par.campo.nombre in vistos:
                    self._error("E309", par.campo.linea, par.campo.columna,
                                f"la clave '{par.campo.nombre}' aparece dos veces en el documento")
                    continue
                vistos.add(par.campo.nombre)
                if col.esquema:
                    tipo = self._tipo_campo(col, par.campo)
                    self._compatible(tipo, par.valor, par.campo, "se le asigna")
                else:
                    # colección sin esquema: se registran los campos inferidos
                    if par.valor.tipo != "NULO" and not self.tabla.existe(par.campo.nombre, ambito):
                        self.tabla.insertar(Simbolo(par.campo.nombre, CAMPO,
                                                    TIPO_LITERAL[par.valor.tipo], ambito,
                                                    par.campo.linea, "Inferido de INSERTAR"))

    def _seleccionar(self, s: Seleccionar):
        if not self._base(s):
            return
        col = self._coleccion(s.coleccion, s.linea_coleccion, s.columna_coleccion)
        if col is None:
            return
        agregacion = s.es_agregacion
        alias = {}
        campos_proy = []
        if s.proyeccion == "*":
            if s.agrupar:
                self._error("E307", s.linea, s.columna,
                            "no se puede usar '*' junto con AGRUPAR POR; indique los campos agrupados")
        else:
            for item in s.proyeccion:
                if isinstance(item, ItemCampo):
                    self._tipo_campo(col, item.campo)
                    campos_proy.append(item.campo)
                else:
                    self._funcion(col, item, s, alias, campos_proy)

        if s.filtro is not None:
            self._expresion(col, s.filtro)

        grupo = set()
        for c in s.agrupar:
            if c.nombre in grupo:
                self._error("E309", c.linea, c.columna,
                            f"el campo '{c.nombre}' aparece dos veces en AGRUPAR POR")
                continue
            grupo.add(c.nombre)
            self._tipo_campo(col, c)
        if agregacion:
            for c in campos_proy:
                if c.nombre not in {g.nombre for g in s.agrupar}:
                    self._error("E307", c.linea, c.columna,
                                f"'{c.nombre}' se selecciona junto con funciones de agregación "
                                f"pero no aparece en AGRUPAR POR")

        for o in s.orden:
            if agregacion:
                visibles = set(alias) | {c.nombre for c in campos_proy}
                if o.campo.nombre not in visibles:
                    self._error("E307", o.campo.linea, o.campo.columna,
                                f"en una consulta agrupada solo se puede ordenar por los campos "
                                f"agrupados o alias que aparecen en SELECCIONAR; "
                                f"'{o.campo.nombre}' no es ninguno")
            else:
                self._tipo_campo(col, o.campo)

        if s.limite is not None:
            v = s.limite.valor
            if not isinstance(v, int) or v <= 0:
                self._error("E308", s.limite.linea, s.limite.columna,
                            f"LIMITE debe ser un entero mayor que cero (se encontró {s.limite})")

    def _funcion(self, col, item: ItemFuncion, s, alias, campos_proy):
        if item.campo is not None:
            tipo = self._tipo_campo(col, item.campo)
            if tipo is not None:
                if item.funcion in FUNCIONES_NUMERICAS and tipo != "NUMERO":
                    self._error("E306", item.linea, item.columna,
                                f"{item.funcion}({item.campo}) no es válida: '{item.campo}' es {tipo} "
                                "y la función requiere NUMERO")
                elif item.funcion in FUNCIONES_ORDEN and tipo == "BOOLEANO":
                    self._error("E306", item.linea, item.columna,
                                f"{item.funcion}({item.campo}) no es válida sobre un campo BOOLEANO")
        nombres_proy = {c.nombre for c in campos_proy}
        if item.alias in alias or item.alias in nombres_proy:
            self._error("E309", item.linea_alias, item.columna_alias,
                        f"el alias '{item.alias}' ya se usa en esta consulta")
            return
        if item.funcion in FUNCIONES_ORDEN and item.campo is not None:
            tipo_alias = self._tipo_campo(col, item.campo, avisar=False) or "NUMERO"
        else:
            tipo_alias = "NUMERO"
        alias[item.alias] = tipo_alias
        self.tabla.insertar(Simbolo(item.alias, ALIAS, tipo_alias, f"Consulta@{s.linea}",
                                    item.linea_alias, f"{item.funcion}({item.campo or '*'})"))

    def _actualizar(self, s: Actualizar):
        if not self._base(s):
            return
        col = self._coleccion(s.coleccion, s.linea_coleccion, s.columna_coleccion)
        if col is None:
            return
        vistos = set()
        for a in s.asignaciones:
            if a.campo.nombre in vistos:
                self._error("E309", a.campo.linea, a.campo.columna,
                            f"el campo '{a.campo.nombre}' se asigna dos veces")
                continue
            vistos.add(a.campo.nombre)
            tipo = self._tipo_campo(col, a.campo)
            self._compatible(tipo, a.valor, a.campo, "se le asigna")
        self._condicion_masiva(s, col, "ACTUALIZAR", "modificar")

    def _eliminar(self, s: Eliminar):
        if not self._base(s):
            return
        col = self._coleccion(s.coleccion, s.linea_coleccion, s.columna_coleccion)
        if col is None:
            return
        self._condicion_masiva(s, col, "ELIMINAR", "borrar")

    def _condicion_masiva(self, s, col, palabra, verbo):
        if s.filtro is not None:
            self._expresion(col, s.filtro)
        elif s.todo:
            self._error("W303", s.linea, s.columna,
                        f"{palabra} ... TODO afectará a todos los documentos de '{s.coleccion}'")
        else:
            self._error("E305", s.linea, s.columna,
                        f"{palabra} requiere DONDE para evitar {verbo} toda la colección "
                        f"'{s.coleccion}' (escriba TODO si es intencional)")

    # ================================================================ expresiones
    def _expresion(self, col, e):
        if isinstance(e, Logica):
            self._expresion(col, e.izquierda)
            self._expresion(col, e.derecha)
        elif isinstance(e, Negacion):
            self._expresion(col, e.expresion)
        elif isinstance(e, Comparacion):
            tipo = self._tipo_campo(col, e.campo)
            if e.valor.tipo == "NULO" and e.op not in ("=", "!="):
                self._error("E304", e.valor.linea, e.valor.columna,
                            f"NULO solo puede compararse con = o != (se usó '{e.op}')")
            elif tipo == "BOOLEANO" and e.op not in ("=", "!="):
                self._error("E304", e.campo.linea, e.campo.columna,
                            f"el operador '{e.op}' no se aplica a '{e.campo.nombre}' (BOOLEANO); "
                            "use = o !=")
            else:
                self._compatible(tipo, e.valor, e.campo)
            e.tipo_campo = tipo
        elif isinstance(e, En):
            tipo = self._tipo_campo(col, e.campo)
            for v in e.valores:
                self._compatible(tipo, v, e.campo)
            e.tipo_campo = tipo
        elif isinstance(e, Entre):
            tipo = self._tipo_campo(col, e.campo)
            if tipo == "BOOLEANO":
                self._error("E304", e.campo.linea, e.campo.columna,
                            f"ENTRE no se aplica a '{e.campo.nombre}' (BOOLEANO)")
            ok = self._compatible(tipo, e.minimo, e.campo) & self._compatible(tipo, e.maximo, e.campo)
            if ok and e.minimo.tipo == e.maximo.tipo and e.minimo.tipo != "NULO" \
                    and e.minimo.valor > e.maximo.valor:
                self._error("E310", e.minimo.linea, e.minimo.columna,
                            f"rango de ENTRE invertido: {e.minimo} es mayor que {e.maximo}")
            e.tipo_campo = tipo
        elif isinstance(e, Parecido):
            # el tipo se guarda; la restricción "solo TEXTO" se valida al traducir (E401)
            e.tipo_campo = self._tipo_campo(col, e.campo)
        elif isinstance(e, Existe):
            e.tipo_campo = self._tipo_campo(col, e.campo)
