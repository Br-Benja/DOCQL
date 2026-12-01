"""Orquestador del Avance 2: análisis léxico + sintáctico + semántico.

    Código fuente -> Tokens -> Árbol sintáctico -> Validación semántica (tabla de símbolos)

Las tres fases se ejecutan completas para reportar todos los errores; la pila de
errores se desapila al final para mostrar el reporte ordenado por línea. Si la pila
queda sin errores, el programa está listo para generar código intermedio (Avance 3).
"""

from dataclasses import dataclass, field

from .errores import PilaErrores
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
    cuadruplos: list = field(default_factory=list)     # se generan a partir del Avance 3
    comandos: list = field(default_factory=list)       # se generan a partir del Avance 3
    estado_pila: list = field(default_factory=list)    # CIMA -> BASE
    errores: list = field(default_factory=list)        # ordenados por línea
    fases: dict = field(default_factory=dict)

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

    def reporte_tokens(self):
        filas = [("Lexema", "Token", "Categoría", "Línea", "Col", "Estado AFD")]
        filas += [(t.lexema, t.tipo, t.categoria, str(t.linea), str(t.columna), t.estado)
                  for t in self.tokens if t.tipo != "FIN"]
        return _tabla(filas)

    def reporte_derivacion(self):
        return "\n".join(self.derivacion.texto()) if self.derivacion else ""

    def reporte_arbol(self):
        return arbol_texto(self.programa) if self.programa else ""

    def reporte_simbolos(self):
        return self.tabla.texto() if self.tabla else ""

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

    def resumen(self):
        texto = (f"Sentencias reconocidas: {len(self.sentencias)} | "
                 f"Errores léxicos: {self.fases.get('Léxica', 0)} | "
                 f"Errores sintácticos: {self.fases.get('Sintáctica', 0)} | "
                 f"Errores semánticos: {self.fases.get('Semántica', 0)}")
        if self.num_advertencias:
            texto += f" | Advertencias: {self.num_advertencias}"
        if self.ok:
            texto += "\nPrograma válido: listo para generar código intermedio (Avance 3)."
        return texto


def _tabla(filas):
    anchos = [max(len(str(f[i])) for f in filas) for i in range(len(filas[0]))]
    lineas = []
    for k, f in enumerate(filas):
        lineas.append("  ".join(str(c).ljust(anchos[i]) for i, c in enumerate(f)).rstrip())
        if k == 0:
            lineas.append("  ".join("-" * a for a in anchos))
    return "\n".join(lineas)


def compilar(fuente: str) -> Resultado:
    pila = PilaErrores()
    r = Resultado(fuente=fuente)
    # 1. análisis léxico
    r.tokens = AnalizadorLexico(fuente, pila).analizar()
    r.fases["Léxica"] = pila.num_errores
    # 2. análisis sintáctico
    parser = AnalizadorSintactico(r.tokens, pila)
    r.programa = parser.analizar()
    r.derivacion = parser.raiz
    r.fases["Sintáctica"] = pila.num_errores - r.fases["Léxica"]
    # 3. análisis semántico (sobre las sentencias bien formadas)
    r.tabla = AnalizadorSemantico(r.programa, pila).analizar()
    r.fases["Semántica"] = pila.num_errores - r.fases["Léxica"] - r.fases["Sintáctica"]
    r.estado_pila = pila.estado()
    r.errores = pila.vaciar_para_reporte()
    return r
