"""Arma la carpeta de cada avance con el código parcial de esa etapa.

    py herramientas/generar_codigo_avances.py

Avances/Avance1_12-19nov/codigo   análisis léxico (AFD), pila de errores, tabla de símbolos base
                                  y análisis sintáctico (árbol de derivación, AST, modo pánico)

Los módulos compartidos se copian de docql/ (son los mismos de la versión final); la
consola, el orquestador y las pruebas se escriben con lo que existe en cada etapa.
"""

import ast
import os
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
from plan import ETAPAS  # noqa: E402

CARPETAS = {2: "Avance1_12-19nov", 3: "Avance2_12-24nov", 4: "Avance3_12-26nov", 5: "Avance4_12nov-01dic"}

MODULOS = {
    1: ["tokens.py", "automata.py", "lexico.py", "errores.py", "tabla_simbolos.py"],
    2: ["tokens.py", "automata.py", "lexico.py", "errores.py", "tabla_simbolos.py", "nodos.py", "sintactico.py"],
}
EJEMPLOS = {
    1: ["01_tienda.docql", "errores/02_lexicos.docql"],
    2: ["01_tienda.docql", "02_agrupacion.docql", "03_actualizar_eliminar.docql", "04_clientes.docql",
        "05_sin_esquema.docql", "errores/02_lexicos.docql", "errores/03_sintacticos.docql"],
}
PRUEBAS = {
    1: [("TestAutomata", None), ("TestLexico", None), ("TestPila", ["test_operaciones"])],
    2: [("TestAutomata", None), ("TestLexico", None), ("TestSintactico", None), ("TestPila", ["test_operaciones"])],
}

# ============================================================================ plantillas
INIT = {
    1: '''"""DOCQL — Avance 1 (12 al 17 de noviembre de 2026).

Incluye: analizador léxico guiado por el AFD, pila de errores y tabla de símbolos
(estructura base). Las siguientes fases se agregan en los próximos avances.
"""

from .lexico import AnalizadorLexico, tokenizar

__all__ = ["AnalizadorLexico", "tokenizar"]
__version__ = "0.1"
''',
    2: '''"""DOCQL — Avance 1 (12 al 19 de noviembre de 2026).

Incluye: análisis léxico (AFD), análisis sintáctico descendente recursivo LL(1) con
árbol de derivación, AST y recuperación en modo pánico, pila de errores y tabla de
símbolos (estructura base). El análisis semántico se agrega en el Avance 2.
"""

from .compilador import Resultado, compilar

__all__ = ["compilar", "Resultado"]
__version__ = "0.1"
''',
}

COMPILADOR_2 = '''"""Orquestador del Avance 1: análisis léxico + análisis sintáctico.

    Código fuente -> Tokens -> Árbol de derivación / AST

Ambas fases se ejecutan completas para reportar todos los errores; la pila de
errores se desapila al final para mostrar el reporte ordenado por línea.
"""

from dataclasses import dataclass, field

from .errores import PilaErrores
from .lexico import AnalizadorLexico
from .nodos import arbol_texto
from .sintactico import AnalizadorSintactico


@dataclass
class Resultado:
    fuente: str
    tokens: list = field(default_factory=list)
    programa: object = None
    derivacion: object = None
    estado_pila: list = field(default_factory=list)   # CIMA -> BASE
    errores: list = field(default_factory=list)       # ordenados por línea
    fases: dict = field(default_factory=dict)

    @property
    def ok(self):
        return not any(not e.es_advertencia for e in self.errores)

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
        return (f"Sentencias reconocidas: {len(self.sentencias)} | "
                f"Errores léxicos: {self.fases.get('Léxica', 0)} | "
                f"Errores sintácticos: {self.fases.get('Sintáctica', 0)}")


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
    r.tokens = AnalizadorLexico(fuente, pila).analizar()
    r.fases["Léxica"] = pila.num_errores
    parser = AnalizadorSintactico(r.tokens, pila)
    r.programa = parser.analizar()
    r.derivacion = parser.raiz
    r.fases["Sintáctica"] = pila.num_errores - r.fases["Léxica"]
    r.estado_pila = pila.estado()
    r.errores = pila.vaciar_para_reporte()
    return r
'''

CLI = {
    1: '''"""DOCQL — Avance 1: análisis léxico desde la consola.

Uso:
    py docql.py ARCHIVO.docql [--tokens] [--pila]
    py docql.py --traza LEXEMA [LEXEMA ...]

    --tokens   tabla de tokens con el estado final del AFD que reconoció cada lexema
    --pila     estado final de la pila de errores (CIMA -> BASE)
    --traza    recorrido del AFD carácter por carácter para cada lexema
"""

import sys

from docql.automata import traza_texto
from docql.errores import PilaErrores
from docql.lexico import tokenizar


def tabla(filas):
    anchos = [max(len(str(f[i])) for f in filas) for i in range(len(filas[0]))]
    salida = []
    for k, f in enumerate(filas):
        salida.append("  ".join(str(c).ljust(anchos[i]) for i, c in enumerate(f)).rstrip())
        if k == 0:
            salida.append("  ".join("-" * a for a in anchos))
    return "\\n".join(salida)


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
    with open(archivos[0], encoding="utf-8") as f:
        fuente = f.read()
    pila = PilaErrores()
    tokens = [t for t in tokenizar(fuente, pila) if t.tipo != "FIN"]
    estado = pila.estado()

    if "--tokens" in argv or "--pila" not in argv:
        print("=" * 60)
        print("  ANÁLISIS LÉXICO: TOKENS")
        print("=" * 60)
        print(tabla([("Lexema", "Token", "Categoría", "Línea", "Col", "Estado AFD")] +
                    [(t.lexema, t.tipo, t.categoria, t.linea, t.columna, t.estado) for t in tokens]))
    if "--pila" in argv:
        print()
        print("PILA DE ERRORES (CIMA -> BASE)")
        if not estado:
            print("La pila de errores está vacía.")
        for i, e in enumerate(estado):
            pos = "CIMA ->" if i == 0 else ("BASE ->" if i == len(estado) - 1 else "       ")
            print(f"{pos} {e.codigo} {e.fase:<10} {e.linea}:{e.columna}  {e.mensaje}")
    errores = pila.vaciar_para_reporte()
    if errores:
        print()
        for e in errores:
            print(e)
    print()
    print(f"Tokens reconocidos: {len(tokens)} | Errores léxicos: {len(errores)}")
    return 0 if not errores else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
''',
    2: '''"""DOCQL — Avance 1: análisis léxico y sintáctico desde la consola.

Uso:
    py docql.py ARCHIVO.docql [--tokens] [--derivacion] [--arbol] [--pila] [--todo]
    py docql.py --traza LEXEMA [LEXEMA ...]

    --tokens      tabla de tokens con el estado final del AFD
    --derivacion  árbol de derivación (análisis sintáctico)
    --arbol       árbol sintáctico abstracto (AST)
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
    if todo or "--pila" in op:
        titulo("PILA DE ERRORES (CIMA -> BASE)")
        print(r.reporte_pila())
    if r.errores:
        titulo("ERRORES")
        print(r.reporte_errores())
    print()
    print(r.resumen())
    return 0 if r.ok else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
''',
}

ENCABEZADO_PRUEBAS = {
    1: '''"""Pruebas del Avance 1 (análisis léxico, AFD y pila de errores).   py -m unittest -v"""

import unittest

from docql import automata as afd
from docql.errores import ErrorDocql, PilaErrores
from docql.lexico import tokenizar


def tipos(fuente):
    return [t.tipo for t in tokenizar(fuente) if t.tipo != "FIN"]
''',
    2: '''"""Pruebas del Avance 1 (léxico, AFD, sintáctico y pila de errores).   py -m unittest -v"""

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
''',
}

LEEME = {
    1: """# DOCQL — Avance 1 (12 al 17 de noviembre de 2026)

Código del proyecto al corte del Avance 1: **análisis léxico** con un autómata finito
determinista que reconoce carácter por carácter las palabras reservadas, identificadores,
números, cadenas, operadores y delimitadores; **pila de errores** y **tabla de símbolos**
(estructura base).

| Archivo | Contenido |
|---|---|
| `docql/tokens.py` | Palabras reservadas, delimitadores y la clase Token |
| `docql/automata.py` | AFD: alfabeto, estados, δ, estados finales y autómata de palabras reservadas (q19–q208) |
| `docql/lexico.py` | Analizador léxico guiado por el AFD (con recuperación de errores) |
| `docql/errores.py` | Registro de error y pila de errores (apilar, cima, desapilar, vacía, tamaño) |
| `docql/tabla_simbolos.py` | Tabla de símbolos por ámbitos (insertar, buscar, tipo_de, existe) |
| `docql.py` | Consola: tokens, pila de errores y traza del AFD |
| `tests/test_docql.py` | 13 pruebas automáticas |
| `ejemplos/` | Programa principal y programa con errores léxicos |

## Uso (Python 3.10 o superior; en Windows usar `py`)

```bash
py docql.py ejemplos/01_tienda.docql --tokens
```

```bash
py docql.py ejemplos/errores/02_lexicos.docql --tokens --pila
```

```bash
py docql.py --traza SELECCIONAR selecto Colección 12.5 12.
```

```bash
py -m unittest -v
```
""",
    2: """# DOCQL — Avance 1 (12 al 19 de noviembre de 2026)

Código del proyecto para la primera revisión (jueves 19-nov, cubículo):

* **Análisis léxico (scanner)**: autómata finito determinista que reconoce carácter por
  carácter palabras reservadas, identificadores, números, cadenas, operadores y
  delimitadores (209 estados), con recuperación de errores E101–E105.
* **Estructuras de soporte**: pila de errores y tabla de símbolos.
* **Análisis sintáctico** descendente recursivo LL(1), que construye el **árbol de
  derivación** y el **árbol sintáctico abstracto (AST)** y se recupera de los errores en
  **modo pánico** (se sincroniza en `;`).

| Archivo | Contenido |
|---|---|
| `docql/tokens.py`, `automata.py`, `lexico.py` | Scanner: clasificador de caracteres, AFD, reconocedor de tokens |
| `docql/errores.py`, `tabla_simbolos.py` | Pila de errores y tabla de símbolos (estructuras de soporte) |
| `docql/nodos.py` | Nodos del AST y del árbol de derivación |
| `docql/sintactico.py` | Analizador sintáctico descendente recursivo con modo pánico |
| `docql/compilador.py` | Une las fases léxica y sintáctica y genera los reportes |
| `docql.py` | Consola: tokens, árbol de derivación, AST, pila de errores y traza del AFD |
| `tests/test_docql.py` | 23 pruebas automáticas |
| `ejemplos/` | 5 programas correctos, errores léxicos y errores sintácticos |

## Uso (Python 3.10 o superior; en Windows usar `py`)

```bash
py docql.py ejemplos/01_tienda.docql --derivacion --arbol
```

```bash
py docql.py ejemplos/errores/03_sintacticos.docql --pila
```

```bash
py docql.py --traza SELECCIONAR selecto
```

```bash
py -m unittest -v
```
""",
}


import etapa_avance2 as _a2  # noqa: E402

MODULOS[3] = _a2.MODULOS
EJEMPLOS[3] = _a2.EJEMPLOS
PRUEBAS[3] = _a2.PRUEBAS
INIT[3] = _a2.INIT
CLI[3] = _a2.CLI
ENCABEZADO_PRUEBAS[3] = _a2.ENCABEZADO
LEEME[3] = _a2.LEEME
import etapa_avance3 as _a3  # noqa: E402

MODULOS[4] = _a3.MODULOS
EJEMPLOS[4] = _a3.EJEMPLOS
PRUEBAS[4] = _a3.PRUEBAS
INIT[4] = _a3.INIT
CLI[4] = _a3.CLI
ENCABEZADO_PRUEBAS[4] = _a3.ENCABEZADO
LEEME[4] = _a3.LEEME
COMPILADORES = {2: COMPILADOR_2, 3: _a2.COMPILADOR, 4: _a3.COMPILADOR}


def extraer_pruebas(etapa):
    fuente = open(os.path.join(RAIZ, "tests", "test_docql.py"), encoding="utf-8").read()
    arbol = ast.parse(fuente)
    lineas = fuente.split("\n")
    partes = [ENCABEZADO_PRUEBAS[etapa]]
    for nombre, metodos in PRUEBAS[etapa]:
        clase = next(n for n in arbol.body if isinstance(n, ast.ClassDef) and n.name == nombre)
        if metodos is None:
            partes.append("\n".join(lineas[clase.lineno - 1:clase.end_lineno]))
        else:
            cuerpo = [f"class {nombre}(unittest.TestCase):"]
            for m in clase.body:
                if isinstance(m, ast.FunctionDef) and m.name in metodos:
                    cuerpo.append("\n".join(lineas[m.lineno - 1:m.end_lineno]))
            partes.append("\n".join(cuerpo))
    partes.append('if __name__ == "__main__":\n    unittest.main()')
    return "\n\n\n".join(partes) + "\n"


def armar(etapa):
    destino = os.path.join(RAIZ, "Avances", CARPETAS[etapa], "codigo")
    if os.path.isdir(destino):
        shutil.rmtree(destino)
    os.makedirs(os.path.join(destino, "docql"))
    os.makedirs(os.path.join(destino, "tests"))
    for m in MODULOS[etapa]:
        shutil.copy2(os.path.join(RAIZ, "docql", m), os.path.join(destino, "docql", m))
    with open(os.path.join(destino, "docql", "__init__.py"), "w", encoding="utf-8") as f:
        f.write(INIT[etapa])
    if etapa >= 2:
        with open(os.path.join(destino, "docql", "compilador.py"), "w", encoding="utf-8") as f:
            f.write(COMPILADORES[etapa])
    with open(os.path.join(destino, "docql.py"), "w", encoding="utf-8") as f:
        f.write(CLI[etapa])
    with open(os.path.join(destino, "tests", "__init__.py"), "w", encoding="utf-8") as f:
        f.write("")
    with open(os.path.join(destino, "tests", "test_docql.py"), "w", encoding="utf-8") as f:
        f.write(extraer_pruebas(etapa))
    for e in EJEMPLOS[etapa]:
        ruta = os.path.join(destino, "ejemplos", e)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        shutil.copy2(os.path.join(RAIZ, "ejemplos", e), ruta)
    with open(os.path.join(destino, "LEEME.md"), "w", encoding="utf-8") as f:
        f.write(LEEME[etapa])
    print("código del", ETAPAS[etapa][0], "->", destino)


if __name__ == "__main__":
    for e in (sys.argv[1:] or [4]):
        armar(int(e))
