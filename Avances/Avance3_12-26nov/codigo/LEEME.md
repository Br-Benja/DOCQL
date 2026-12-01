# DOCQL — Avance 3 (12 al 26 de noviembre de 2026)

Código del proyecto al corte del Avance 3. Además del léxico, sintáctico y semántico
del Avance 2, atiende las observaciones de la revisión:

* **IDs en la tabla de símbolos**: las 38 palabras reservadas se precargan con su ID
  (1–38), su token y el estado final del AFD que las reconoce.
* **Tabla conectada con el analizador léxico**: al aceptar una palabra reservada el
  token recibe su ID; al aceptar un identificador, el léxico lo inserta en la tabla
  (ID 39 en adelante, con las líneas donde aparece) y el token recibe ese ID.
* **Tabla conectada con el analizador sintáctico**: el parser registra el rol de cada
  identificador (base de datos, colección, campo o alias).
* El análisis semántico declara bases, colecciones, campos y alias conservando el mismo ID.

| Archivo | Contenido |
|---|---|
| `docql/tokens.py`, `automata.py`, `lexico.py` | Scanner (AFD) conectado con la tabla de símbolos |
| `docql/nodos.py`, `sintactico.py` | Análisis sintáctico LL(1); registra el rol de los identificadores |
| `docql/tabla_simbolos.py` | Palabras reservadas con ID, identificadores y declaraciones por ámbito |
| `docql/semantico.py` | Analizador semántico (E301–E310, W301–W303) |
| `docql/errores.py` | Pila de errores |
| `docql/compilador.py` | Crea la tabla y la comparte entre las tres fases |
| `docql.py` | Consola: tokens con ID, árboles, tabla de símbolos, pila y traza del AFD |
| `tests/test_docql.py` | 40 pruebas automáticas |
| `ejemplos/` | 5 programas correctos y programas con errores de cada fase |

## Uso (Python 3.10 o superior; en Windows usar `py`)

Tokens con su ID en la tabla de símbolos:

```bash
py docql.py ejemplos/01_tienda.docql --tokens
```

Tabla de símbolos completa (palabras reservadas, identificadores y declaraciones):

```bash
py docql.py ejemplos/01_tienda.docql --simbolos
```

Errores de cada analizador:

```bash
py docql.py ejemplos/errores/02_lexicos.docql
```

```bash
py docql.py ejemplos/errores/03_sintacticos.docql --pila
```

```bash
py docql.py ejemplos/errores/04_semanticos.docql
```

Pruebas automáticas:

```bash
py -m unittest -v
```
