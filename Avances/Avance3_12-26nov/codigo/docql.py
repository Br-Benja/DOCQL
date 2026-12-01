"""DOCQL — Avance 3: análisis léxico, sintáctico y semántico con la tabla de símbolos conectada.

Uso:
    py docql.py ARCHIVO.docql [--tokens] [--derivacion] [--arbol] [--simbolos] [--pila] [--todo]
    py docql.py --traza LEXEMA [LEXEMA ...]

    --tokens      tabla de tokens con el estado final del AFD y su ID en la tabla de símbolos
    --derivacion  árbol de derivación (análisis sintáctico)
    --arbol       árbol sintáctico abstracto (AST)
    --simbolos    tabla de símbolos: palabras reservadas, identificadores y declaraciones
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
        titulo("TABLA DE SÍMBOLOS")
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
