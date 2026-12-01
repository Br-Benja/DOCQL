# DOCQL — Avance 1 (12 al 19 de noviembre de 2026)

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
