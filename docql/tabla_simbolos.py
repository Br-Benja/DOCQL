"""Tabla de símbolos de DOCQL.

Está conectada con las tres fases de análisis y se organiza en tres secciones:

1. PALABRAS RESERVADAS (precargadas al crear la tabla)
       ID 1 a 38: cada palabra reservada con su token y el estado final del AFD que la
       reconoce. El analizador léxico, al aceptar una palabra reservada en el AFD, obtiene
       aquí su ID y lo guarda en el token.

2. IDENTIFICADORES (los inserta el analizador léxico)
       ID 39 en adelante: un registro por cada lexema distinto (productos, precio, ...)
       con las líneas donde aparece. El analizador sintáctico registra el ROL con el que
       se usa cada identificador (base de datos, colección, campo o alias).

3. DECLARACIONES POR ÁMBITO (las inserta el analizador semántico)
       Cada ámbito es una tabla hash (diccionario):
           "Global"             -> bases de datos           {tienda: Simbolo}
           "<base>"             -> colecciones de la base   {productos: Simbolo}
           "<base>.<coleccion>" -> campos de la colección   {nombre: Simbolo, ...}
           "Consulta@<linea>"   -> alias de una consulta    {total: Simbolo}
       Cada declaración conserva el ID que el léxico le dio al identificador.

Operaciones:
    insertar(simbolo)                 USAR, CREAR COLECCION, cada campo y cada alias (semántico)
    buscar(nombre, ambito)            colecciones y campos usados en las sentencias (semántico)
    tipo_de(campo, base, coleccion)   compatibilidad de tipos (semántico y generador)
    existe(nombre, ambito)            detectar duplicados (semántico)
    id_palabra(token)                 ID de una palabra reservada (léxico)
    insertar_identificador(...)       alta o nueva aparición de un identificador (léxico)
    registrar_rol(id, rol, linea)     rol sintáctico del identificador (sintáctico)
    id_de(nombre)                     ID del identificador de una declaración (semántico)
"""

from dataclasses import dataclass, field

from .tokens import PALABRAS_RESERVADAS

BASE = "Base de datos"
COLECCION = "Colección"
CAMPO = "Campo"
ALIAS = "Alias"
PALABRA = "Palabra reservada"
IDENT = "Identificador"


@dataclass
class Simbolo:
    nombre: str
    categoria: str
    tipo: str
    ambito: str
    linea: int
    info: str = ""
    esquema: bool = True          # solo para colecciones
    id: int = 0                   # ID en la tabla (palabras reservadas e identificadores)
    apariciones: list = field(default_factory=list)   # líneas donde aparece (identificadores)
    roles: list = field(default_factory=list)         # roles sintácticos (identificadores)
    externa: bool = False         # declarada en el servidor MongoDB (no en el programa)


class TablaSimbolos:
    def __init__(self):
        self.ambitos = {"Global": {}}
        self.base_activa = None
        self._orden = []          # orden de inserción de las declaraciones
        # 1. palabras reservadas precargadas: ID 1..38
        self.palabras = {}        # token (PR_USAR) -> Simbolo
        for i, p in enumerate(PALABRAS_RESERVADAS, 1):
            self.palabras[f"PR_{p}"] = Simbolo(p, PALABRA, f"PR_{p}", "Reservadas", 0, id=i,
                                               info=f"Estado final del AFD: {_estado_afd(p)}")
        # 2. identificadores: ID 39 en adelante
        self.identificadores = {}  # lexema -> Simbolo
        self._siguiente_id = len(PALABRAS_RESERVADAS) + 1

    # ============================================================ operaciones (semántico)
    def insertar(self, s: Simbolo):
        if not s.id:
            s.id = self.id_de(s.nombre)
        self.ambitos.setdefault(s.ambito, {})[s.nombre] = s
        self._orden.append(s)
        return s

    def buscar(self, nombre, ambito):
        return self.ambitos.get(ambito, {}).get(nombre)

    def existe(self, nombre, ambito) -> bool:
        return self.buscar(nombre, ambito) is not None

    def tipo_de(self, campo, base, coleccion):
        s = self.buscar(campo, f"{base}.{coleccion}")
        return s.tipo if s else None

    # ============================================================ conexión con el léxico
    def id_palabra(self, token_tipo):
        """ID de una palabra reservada a partir de su token (PR_SELECCIONAR -> 7)."""
        s = self.palabras.get(token_tipo)
        return s.id if s else 0

    def insertar_identificador(self, lexema, linea):
        """El léxico registra un identificador; si ya existe, agrega la línea. Devuelve su ID."""
        s = self.identificadores.get(lexema)
        if s is None:
            s = Simbolo(lexema, IDENT, "IDENTIFICADOR", "Programa", linea, id=self._siguiente_id)
            self._siguiente_id += 1
            self.identificadores[lexema] = s
        if linea not in s.apariciones:
            s.apariciones.append(linea)
        return s.id

    # ============================================================ conexión con el sintáctico
    def registrar_rol(self, id_simbolo, rol):
        """El sintáctico indica con qué rol se usa el identificador (colección, campo, ...)."""
        for s in self.identificadores.values():
            if s.id == id_simbolo:
                if rol not in s.roles:
                    s.roles.append(rol)
                return s
        return None

    def id_de(self, nombre):
        """ID del identificador (los campos anidados «a.b» devuelven el ID de cada parte)."""
        partes = [self.identificadores.get(p) for p in nombre.split(".")]
        if all(partes) and partes:
            return partes[0].id if len(partes) == 1 else 0
        return 0

    def ids_de(self, nombre):
        partes = [self.identificadores.get(p) for p in nombre.split(".")]
        return "/".join(str(p.id) for p in partes) if all(partes) else "—"

    # ============================================================ catálogo del servidor
    def cargar_catalogo(self, catalogo):
        """Registra las bases, colecciones y campos que ya existen en el servidor MongoDB.

        catalogo = {base: {coleccion: {campo: TIPO} | None}} (ver docql.mongo.leer_catalogo).
        """
        for base, colecciones in catalogo.items():
            if not self.existe(base, "Global"):
                self.insertar(Simbolo(base, BASE, "—", "Global", 0, "Existe en el servidor MongoDB", externa=True))
            for col, campos in colecciones.items():
                if self.existe(col, base):
                    continue
                self.insertar(Simbolo(col, COLECCION, "—", base, 0, esquema=campos is not None, externa=True))
                for pos, (campo, tipo) in enumerate((campos or {}).items(), 1):
                    self.insertar(Simbolo(campo, CAMPO, tipo, f"{base}.{col}", 0,
                                          f"Posición {pos} (servidor MongoDB)", externa=True))

    def quitar_coleccion(self, simbolo):
        """Quita una colección del servidor para que el programa la vuelva a declarar."""
        ambito = f"{simbolo.ambito}.{simbolo.nombre}"
        self.ambitos.get(simbolo.ambito, {}).pop(simbolo.nombre, None)
        self.ambitos.pop(ambito, None)
        self._orden = [s for s in self._orden if s is not simbolo and s.ambito != ambito]

    # ============================================================ atajos
    def coleccion(self, nombre, base=None):
        base = base or self.base_activa
        return self.buscar(nombre, base) if base else None

    def campos(self, coleccion, base=None):
        base = base or self.base_activa
        return self.ambitos.get(f"{base}.{coleccion}", {})

    # ============================================================ reportes
    def filas(self):
        """Declaraciones: (nombre, categoría, tipo, ámbito, línea, información adicional)."""
        filas = []
        for s in self._orden:
            info = s.info
            if s.categoria == BASE and s.nombre == self.base_activa:
                info = "Base activa al terminar"
            if s.categoria == COLECCION:
                n = len(self.campos(s.nombre, s.ambito))
                info = (f"Con esquema, {n} campo{'s' if n != 1 else ''}" if s.esquema
                        else f"Sin esquema{f', {n} campos inferidos' if n else ''}")
                if s.externa:
                    info += " (existe en el servidor MongoDB)"
            ambito = s.ambito
            if s.categoria == CAMPO:
                ambito = s.ambito.split(".", 1)[1]
            elif s.categoria == ALIAS:
                ambito = "Consulta"
            filas.append((s.nombre, s.categoria, s.tipo, ambito, "servidor" if s.externa else s.linea, info))
        return filas

    def filas_declaraciones(self):
        """Declaraciones con el ID del identificador: (ID, nombre, categoría, tipo, ámbito, línea, info)."""
        return [(self.ids_de(f[0]),) + tuple(f) for f in self.filas()]

    def filas_palabras(self):
        """(ID, palabra, token, información)."""
        return [(s.id, s.nombre, s.tipo, s.info) for s in self.palabras.values()]

    def filas_identificadores(self):
        """(ID, lexema, rol sintáctico, líneas donde aparece)."""
        return [(s.id, s.nombre, ", ".join(s.roles) or "—", ", ".join(map(str, s.apariciones)))
                for s in sorted(self.identificadores.values(), key=lambda x: x.id)]

    def texto(self, palabras=True):
        partes = []
        if palabras:
            partes.append("1) PALABRAS RESERVADAS (precargadas; las consulta el analizador léxico)\n" +
                          _tabla(("ID", "Palabra", "Token", "Información"), self.filas_palabras()))
        partes.append("2) IDENTIFICADORES (los inserta el analizador léxico; el sintáctico registra su rol)\n" +
                      _tabla(("ID", "Lexema", "Rol sintáctico", "Líneas"), self.filas_identificadores()))
        partes.append("3) DECLARACIONES POR ÁMBITO (las inserta el analizador semántico)\n" +
                      _tabla(("ID", "Nombre", "Categoría", "Tipo", "Ámbito", "Línea", "Información adicional"),
                             self.filas_declaraciones()))
        return "\n\n".join(partes)


def _estado_afd(palabra):
    from . import automata
    return automata.NUMERO_ESTADO[palabra]


def _tabla(encabezado, filas):
    filas = [tuple(str(c) for c in encabezado)] + [tuple(str(c) for c in f) for f in filas]
    anchos = [max(len(f[i]) for f in filas) for i in range(len(encabezado))]
    lineas = []
    for k, f in enumerate(filas):
        lineas.append("  ".join(c.ljust(anchos[i]) for i, c in enumerate(f)).rstrip())
        if k == 0:
            lineas.append("  ".join("-" * a for a in anchos))
    return "\n".join(lineas)
