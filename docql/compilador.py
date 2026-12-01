"""Une todas las fases del procesador de DOCQL.

    Código fuente -> Tokens -> Árbol sintáctico -> Validación semántica
                  -> Código intermedio (cuádruplos) -> Comandos MongoDB

Las fases léxica, sintáctica y semántica siempre se ejecutan completas para
reportar TODOS los errores. Si la pila de errores no queda vacía (las
advertencias no cuentan) no se generan cuádruplos ni comandos.
"""

import json
import re
from dataclasses import dataclass, field

from .errores import PilaErrores
from .generador import GeneradorMongo
from .intermedio import GeneradorIntermedio, tabla_texto
from .lexico import AnalizadorLexico
from .nodos import arbol_texto
from .semantico import AnalizadorSemantico
from .sintactico import AnalizadorSintactico
from .tabla_simbolos import TablaSimbolos


@dataclass
class Resultado:
    fuente: str
    tokens: list = field(default_factory=list)
    programa: object = None
    derivacion: object = None
    tabla: TablaSimbolos = None
    cuadruplos: list = field(default_factory=list)
    comandos: list = field(default_factory=list)      # (indice_sentencia, linea, comando)
    pila: PilaErrores = None
    estado_pila: list = field(default_factory=list)   # contenido CIMA -> BASE al terminar
    errores: list = field(default_factory=list)       # reporte ordenado por línea
    fases: dict = field(default_factory=dict)         # nombre de fase -> nº de errores

    @property
    def ok(self):
        return not any(not e.es_advertencia for e in self.errores)

    @property
    def num_errores(self):
        return sum(not e.es_advertencia for e in self.errores)

    @property
    def num_advertencias(self):
        return sum(e.es_advertencia for e in self.errores)

    @property
    def sentencias(self):
        return self.programa.sentencias if self.programa else []

    # ------------------------------------------------------------ reportes
    def reporte_tokens(self):
        filas = [("Lexema", "Token", "Categoría", "Línea", "Col", "Estado AFD", "ID TS")]
        for t in self.tokens:
            if t.tipo != "FIN":
                filas.append((t.lexema, t.tipo, t.categoria, str(t.linea), str(t.columna), t.estado,
                              str(t.id_simbolo) if t.id_simbolo else "—"))
        return _tabla(filas)

    def reporte_arbol(self):
        return arbol_texto(self.programa) if self.programa else ""

    def reporte_derivacion(self):
        return "\n".join(self.derivacion.texto()) if self.derivacion else ""

    def reporte_simbolos(self):
        return self.tabla.texto() if self.tabla else ""

    def reporte_cuadruplos(self):
        return tabla_texto(self.cuadruplos) if self.cuadruplos else "(no se generaron cuádruplos)"

    def reporte_pila(self):
        if not self.estado_pila:
            return "La pila de errores está vacía."
        filas = [("Posición", "Código", "Fase", "Línea:Col", "Mensaje")]
        n = len(self.estado_pila)
        for i, e in enumerate(self.estado_pila):
            pos = "CIMA ->" if i == 0 else ("BASE ->" if i == n - 1 else "")
            filas.append((pos, e.codigo, e.fase, f"{e.linea}:{e.columna}", e.mensaje))
        return _tabla(filas)

    def reporte_errores(self):
        return "\n".join(str(e) for e in self.errores)

    def traduccion(self):
        lineas = ["=" * 48, "  TRADUCCION DE DOCQL", "=" * 48]
        if self.ok:
            for _, _, comando in self.comandos:
                lineas.append(comando)
                lineas.append("")
        else:
            lineas.append("No se generaron comandos: la pila de errores no está vacía.")
            lineas.append("")
            lineas.extend(str(e) for e in self.errores)
            lineas.append("")
        if self.ok and self.num_advertencias:
            lineas.extend(str(e) for e in self.errores if e.es_advertencia)
            lineas.append("")
        lineas.append(self.resumen())
        return "\n".join(lineas)

    def resumen(self):
        traducidas = len(self.comandos) if self.ok else 0
        texto = f"Sentencias traducidas: {traducidas} | Errores: {self.num_errores}"
        if self.num_advertencias:
            texto += f" | Advertencias: {self.num_advertencias}"
        return texto

    def script_mongosh(self):
        """Comandos listos para ejecutarse con: mongosh archivo.js"""
        if not self.ok:
            return None
        gen = GeneradorMongo(self.cuadruplos, self.tabla, PilaErrores(), modo_script=True)
        visibles = {i: c for i, _, c in self.comandos}       # comandos tal como se muestran al usuario
        lineas = ["// Script generado por DOCQL. Ejecutar con: mongosh <archivo>.js",
                  "// Cada sentencia se ejecuta aunque otra falle; el resultado se imprime en la consola.",
                  'print("Servidor MongoDB " + db.version());', ""]
        for i, linea, comando in gen.generar():
            etiqueta = visibles.get(i, comando).split("\n")[0]
            if "\n" in visibles.get(i, ""):
                etiqueta += " ..."
            lineas.append(f"// línea {linea}")
            lineas.append(f"print({json.dumps(f'> línea {linea}: {etiqueta}', ensure_ascii=False)});")
            if comando.startswith("db = "):                    # USAR
                base = re.search(r'getSiblingDB\("(.*)"\)', comando).group(1)
                lineas.append(comando + ";")
                lineas.append(f"print({json.dumps('  base de datos activa: ' + base, ensure_ascii=False)});")
            elif "db.createCollection(" in comando:            # CREAR COLECCION: no falla si ya existe
                nombre = re.search(r'db\.createCollection\(("(?:[^"\\]|\\.)*")', comando).group(1)
                lineas.append(f"if (db.getCollectionNames().includes({nombre})) {{")
                lineas.append(f'  print("  la colección " + {nombre} + " ya existe; se conserva");')
                lineas.append("} else {")
                lineas.append("  try {")
                lineas.append("    " + comando.replace("\n", "\n    ") + ";")
                lineas.append('  } catch (e) { print("  ERROR de MongoDB: " + e.message); }')
                lineas.append("}")
            else:
                lineas.append("try {")
                lineas.append("  " + comando.replace("\n", "\n  ") + ";")
                lineas.append('} catch (e) { print("  ERROR de MongoDB: " + e.message); }')
            lineas.append("")
        return "\n".join(lineas)


def _tabla(filas):
    anchos = [max(len(str(f[i])) for f in filas) for i in range(len(filas[0]))]
    lineas = []
    for k, f in enumerate(filas):
        lineas.append("  ".join(str(c).ljust(anchos[i]) for i, c in enumerate(f)).rstrip())
        if k == 0:
            lineas.append("  ".join("-" * a for a in anchos))
    return "\n".join(lineas)


def compilar(fuente: str, catalogo=None) -> Resultado:
    """catalogo: bases y colecciones que ya existen en el servidor (docql.mongo.leer_catalogo).

    Con catálogo, el análisis semántico acepta consultas, inserciones, actualizaciones y borrados sobre
    colecciones que no se declararon en el programa pero que ya existen en MongoDB.
    """
    pila = PilaErrores()
    r = Resultado(fuente=fuente, pila=pila)

    # 1. análisis léxico
    tabla = TablaSimbolos()      # la comparten las fases léxica, sintáctica y semántica
    r.tokens = AnalizadorLexico(fuente, pila, tabla).analizar()
    r.fases["Léxica"] = pila.num_errores

    # 2. análisis sintáctico
    parser = AnalizadorSintactico(r.tokens, pila, tabla)
    r.programa = parser.analizar()
    r.derivacion = parser.raiz
    r.fases["Sintáctica"] = pila.num_errores - r.fases["Léxica"]

    # 3. análisis semántico (sobre las sentencias bien formadas)
    if catalogo:
        from .nodos import Usar
        bases = {s.base for s in r.programa.sentencias if isinstance(s, Usar)}
        tabla.cargar_catalogo({b: catalogo[b] for b in bases if b in catalogo})
    r.tabla = AnalizadorSemantico(r.programa, pila, tabla).analizar()
    r.fases["Semántica"] = pila.num_errores - r.fases["Léxica"] - r.fases["Sintáctica"]

    # 4. código intermedio y traducción solo si la pila no tiene errores
    if pila.vacia():
        r.cuadruplos = GeneradorIntermedio(r.programa).generar()
        r.comandos = GeneradorMongo(r.cuadruplos, r.tabla, pila).generar()
        r.fases["Traducción"] = pila.num_errores
        if not pila.vacia():
            r.comandos = []

    r.estado_pila = pila.estado()
    r.errores = pila.vaciar_para_reporte()   # desapilar para el reporte final
    return r
