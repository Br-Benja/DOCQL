"""Plantillas del código del Avance 2 (12 al 24 de noviembre): léxico + sintáctico + semántico.

Las usa herramientas/generar_codigo_avances.py.
"""

INIT = '''"""DOCQL — Avance 2 (12 al 24 de noviembre de 2026).

Incluye: análisis léxico (AFD), análisis sintáctico descendente recursivo LL(1) con
árbol de derivación, AST y modo pánico, y análisis semántico con la tabla de símbolos
completa (E301–E310, W301–W303). El código intermedio y la traducción a MongoDB se
agregan en el Avance 3.
"""

from .compilador import Resultado, compilar

__all__ = ["compilar", "Resultado"]
__version__ = "0.2"
'''

COMPILADOR = '''"""Orquestador del Avance 2: análisis léxico + sintáctico + semántico.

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
        return "\\n".join(self.derivacion.texto()) if self.derivacion else ""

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
        return "\\n".join(str(e) for e in self.errores)

    def resumen(self):
        texto = (f"Sentencias reconocidas: {len(self.sentencias)} | "
                 f"Errores léxicos: {self.fases.get('Léxica', 0)} | "
                 f"Errores sintácticos: {self.fases.get('Sintáctica', 0)} | "
                 f"Errores semánticos: {self.fases.get('Semántica', 0)}")
        if self.num_advertencias:
            texto += f" | Advertencias: {self.num_advertencias}"
        if self.ok:
            texto += "\\nPrograma válido: listo para generar código intermedio (Avance 3)."
        return texto


def _tabla(filas):
    anchos = [max(len(str(f[i])) for f in filas) for i in range(len(filas[0]))]
    lineas = []
    for k, f in enumerate(filas):
        lineas.append("  ".join(str(c).ljust(anchos[i]) for i, c in enumerate(f)).rstrip())
        if k == 0:
            lineas.append("  ".join("-" * a for a in anchos))
    return "\\n".join(lineas)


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
'''

CLI = '''"""DOCQL — Avance 2: análisis léxico, sintáctico y semántico desde la consola.

Uso:
    py docql.py ARCHIVO.docql [--tokens] [--derivacion] [--arbol] [--simbolos] [--pila] [--todo]
    py docql.py --traza LEXEMA [LEXEMA ...]

    --tokens      tabla de tokens con el estado final del AFD
    --derivacion  árbol de derivación (análisis sintáctico)
    --arbol       árbol sintáctico abstracto (AST)
    --simbolos    tabla de símbolos (análisis semántico)
    --pila        estado final de la pila de errores (CIMA -> BASE)
    --todo        todo lo anterior
    --traza       recorrido del AFD carácter por carácter para cada lexema
"""

import sys

from docql import compilar
from docql.automata import traza_texto


def titulo(texto):
    print()
    print("=" * 60)
    print(f"  {texto}")
    print("=" * 60)


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--traza" in argv:
        for lexema in argv[argv.index("--traza") + 1:]:
            print(traza_texto(lexema))
        return 0
    archivos = [a for a in argv if not a.startswith("--")]
    if not archivos:
        print(__doc__)
        return 1
    op = set(a for a in argv if a.startswith("--"))
    todo = "--todo" in op
    with open(archivos[0], encoding="utf-8") as f:
        r = compilar(f.read())
    if todo or "--tokens" in op:
        titulo("ANÁLISIS LÉXICO: TOKENS")
        print(r.reporte_tokens())
    if todo or "--derivacion" in op:
        titulo("ANÁLISIS SINTÁCTICO: ÁRBOL DE DERIVACIÓN")
        print(r.reporte_derivacion())
    if todo or "--arbol" in op:
        titulo("ÁRBOL SINTÁCTICO ABSTRACTO (AST)")
        print(r.reporte_arbol())
    if todo or "--simbolos" in op:
        titulo("ANÁLISIS SEMÁNTICO: TABLA DE SÍMBOLOS")
        print(r.reporte_simbolos())
    if todo or "--pila" in op:
        titulo("PILA DE ERRORES (CIMA -> BASE)")
        print(r.reporte_pila())
    if r.errores:
        titulo("ERRORES Y ADVERTENCIAS")
        print(r.reporte_errores())
    print()
    print(r.resumen())
    return 0 if r.ok else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
'''

ENCABEZADO = '''"""Pruebas del Avance 2 (léxico, AFD, sintáctico, semántico y pila de errores).   py -m unittest -v"""

import os
import unittest

from docql import compilar
from docql import automata as afd
from docql.errores import ErrorDocql, PilaErrores
from docql.lexico import tokenizar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ESQUEMA = "USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO, activo BOOLEANO);\\n"


def leer(*partes):
    with open(os.path.join(RAIZ, "ejemplos", *partes), encoding="utf-8") as f:
        return f.read()


def codigos(fuente):
    return [e.codigo for e in compilar(fuente).errores]


def tipos(fuente):
    return [t.tipo for t in tokenizar(fuente) if t.tipo != "FIN"]
'''

LEEME = """# DOCQL — Avance 2 (12 al 24 de noviembre de 2026)

Código del proyecto al corte del Avance 2. Además del scanner y del análisis
sintáctico del Avance 1, incluye el **análisis semántico**:

* Recorre las sentencias **en orden** y llena la **tabla de símbolos** (bases de datos,
  colecciones, campos con su tipo y alias de las consultas).
* Valida: base activa (E301), colección declarada (E302), campo existente (E303), tipos
  compatibles (E304), ELIMINAR/ACTUALIZAR sin DONDE (E305), funciones de agregación
  (E306), agrupación coherente (E307), LIMITE (E308), duplicados (E309) y rango de
  ENTRE (E310).
* Advertencias: colección sin esquema (W301), colección creada al insertar (W302) y
  operación masiva con TODO (W303).
* Los errores de **todas las fases** se acumulan en la pila de errores; el ejemplo de
  la propuesta se reproduce exactamente (E305, E303, E201, E101).

| Archivo | Contenido |
|---|---|
| `docql/tokens.py`, `automata.py`, `lexico.py` | Scanner: clasificador de caracteres, AFD, reconocedor de tokens |
| `docql/nodos.py`, `sintactico.py` | Análisis sintáctico LL(1), árbol de derivación y AST |
| `docql/tabla_simbolos.py` | Tabla de símbolos por ámbitos (insertar, buscar, tipo_de, existe) |
| `docql/semantico.py` | Analizador semántico (E301–E310, W301–W303) |
| `docql/errores.py` | Pila de errores |
| `docql/compilador.py` | Une las fases léxica, sintáctica y semántica |
| `docql.py` | Consola: tokens, árboles, tabla de símbolos, pila de errores y traza del AFD |
| `tests/test_docql.py` | 35 pruebas automáticas |
| `ejemplos/` | 5 programas correctos y programas con errores léxicos, sintácticos, semánticos y de varias fases |

## Uso (Python 3.10 o superior; en Windows usar `py`)

Tabla de símbolos de un programa correcto:

```bash
py docql.py ejemplos/02_agrupacion.docql --simbolos
```

Errores semánticos y pila de errores:

```bash
py docql.py ejemplos/errores/04_semanticos.docql --pila
```

Ejemplo de la propuesta (errores de tres fases):

```bash
py docql.py ejemplos/errores/01_varios_errores.docql --pila
```

Todo junto (tokens, árboles, tabla de símbolos y pila):

```bash
py docql.py ejemplos/01_tienda.docql --todo
```

Pruebas automáticas:

```bash
py -m unittest -v
```
"""

MODULOS = ["tokens.py", "automata.py", "lexico.py", "errores.py", "tabla_simbolos.py", "nodos.py",
           "sintactico.py", "semantico.py"]
EJEMPLOS = ["01_tienda.docql", "02_agrupacion.docql", "03_actualizar_eliminar.docql", "04_clientes.docql",
            "05_sin_esquema.docql", "errores/01_varios_errores.docql", "errores/02_lexicos.docql",
            "errores/03_sintacticos.docql", "errores/04_semanticos.docql"]
PRUEBAS = [("TestAutomata", None), ("TestLexico", None), ("TestSintactico", None), ("TestSemantico", None),
           ("TestPila", None)]
