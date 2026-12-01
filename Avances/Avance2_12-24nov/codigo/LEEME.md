# DOCQL — Avance 2 (12 al 24 de noviembre de 2026)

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
