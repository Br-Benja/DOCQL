"""Tabla de símbolos de DOCQL.

Se organiza por ÁMBITOS y cada ámbito es una tabla hash (diccionario):

    "Global"            -> bases de datos           {tienda: Simbolo}
    "<base>"            -> colecciones de la base   {productos: Simbolo}
    "<base>.<coleccion>"-> campos de la colección   {nombre: Simbolo, precio: Simbolo}
    "Consulta@<linea>"  -> alias de una consulta    {total: Simbolo}

Operaciones (sección 2.9 de la propuesta):
    insertar(simbolo)          al procesar USAR, CREAR COLECCION y cada campo
    buscar(nombre, ambito)     al encontrar una colección o un campo
    tipo_de(campo, base, col)  para comprobar tipos en comparaciones y funciones
    existe(nombre, ambito)     para detectar duplicados
"""

from dataclasses import dataclass

BASE = "Base de datos"
COLECCION = "Colección"
CAMPO = "Campo"
ALIAS = "Alias"


@dataclass
class Simbolo:
    nombre: str
    categoria: str
    tipo: str
    ambito: str
    linea: int
    info: str = ""
    esquema: bool = True          # solo para colecciones


class TablaSimbolos:
    def __init__(self):
        self.ambitos = {"Global": {}}
        self.base_activa = None
        self._orden = []          # orden de inserción (para mostrar la tabla)

    # ------------------------------------------------------------ operaciones
    def insertar(self, s: Simbolo):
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

    # ------------------------------------------------------------ atajos
    def coleccion(self, nombre, base=None):
        base = base or self.base_activa
        return self.buscar(nombre, base) if base else None

    def campos(self, coleccion, base=None):
        base = base or self.base_activa
        return self.ambitos.get(f"{base}.{coleccion}", {})

    # ------------------------------------------------------------ reportes
    def filas(self):
        """Filas (nombre, categoría, tipo, ámbito, línea, información adicional)."""
        filas = []
        for s in self._orden:
            info = s.info
            if s.categoria == BASE and s.nombre == self.base_activa:
                info = "Base activa al terminar"
            if s.categoria == COLECCION:
                n = len(self.campos(s.nombre, s.ambito))
                info = (f"Con esquema, {n} campo{'s' if n != 1 else ''}" if s.esquema
                        else f"Sin esquema{f', {n} campos inferidos' if n else ''}")
            ambito = s.ambito
            if s.categoria == CAMPO:
                ambito = s.ambito.split(".", 1)[1]
            elif s.categoria == ALIAS:
                ambito = "Consulta"
            filas.append((s.nombre, s.categoria, s.tipo, ambito, s.linea, info))
        return filas

    def texto(self):
        encabezado = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea", "Información adicional")
        filas = [encabezado] + [tuple(str(c) for c in f) for f in self.filas()]
        anchos = [max(len(f[i]) for f in filas) for i in range(len(encabezado))]
        lineas = []
        for k, f in enumerate(filas):
            lineas.append("  ".join(c.ljust(anchos[i]) for i, c in enumerate(f)).rstrip())
            if k == 0:
                lineas.append("  ".join("-" * a for a in anchos))
        return "\n".join(lineas)
