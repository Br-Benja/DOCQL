"""Plantillas del código del Avance 3 (12 al 26 de noviembre).

Igual que el Avance 2 (léxico + sintáctico + semántico), más la tabla de símbolos
conectada: palabras reservadas con ID, identificadores insertados por el léxico y
rol registrado por el sintáctico. Las usa herramientas/generar_codigo_avances.py.
"""

import etapa_avance2 as a2


def _cambiar(texto, pares):
    for viejo, nuevo in pares:
        assert viejo in texto, viejo[:60]
        texto = texto.replace(viejo, nuevo)
    return texto


INIT = '''"""DOCQL — Avance 3 (12 al 26 de noviembre de 2026).

Incluye: análisis léxico (AFD), análisis sintáctico LL(1) con árbol de derivación, AST
y modo pánico, análisis semántico, y la tabla de símbolos CONECTADA con las tres fases:
palabras reservadas precargadas con su ID (1–38), identificadores insertados por el
analizador léxico (ID 39 en adelante) y rol sintáctico registrado por el parser.
El código intermedio y la traducción a MongoDB se agregan en el Avance 4.
"""

from .compilador import Resultado, compilar

__all__ = ["compilar", "Resultado"]
__version__ = "0.3"
'''

COMPILADOR = _cambiar(a2.COMPILADOR, [
    ('"""Orquestador del Avance 2: análisis léxico + sintáctico + semántico.',
     '"""Orquestador del Avance 3: análisis léxico + sintáctico + semántico con la tabla de símbolos conectada.'),
    ('''    Código fuente -> Tokens -> Árbol sintáctico -> Validación semántica (tabla de símbolos)''',
     '''    Código fuente -> Tokens -> Árbol sintáctico -> Validación semántica

La MISMA tabla de símbolos se crea al inicio y la comparten las tres fases:
    léxico      consulta el ID de cada palabra reservada e inserta los identificadores
    sintáctico  registra el rol de cada identificador (base, colección, campo, alias)
    semántico   declara y busca bases, colecciones, campos y alias (conservan el ID)'''),
    ('''queda sin errores, el programa está listo para generar código intermedio (Avance 3).''',
     '''queda sin errores, el programa está listo para generar código intermedio (Avance 4).'''),
    ('''    cuadruplos: list = field(default_factory=list)     # se generan a partir del Avance 3
    comandos: list = field(default_factory=list)       # se generan a partir del Avance 3''',
     '''    cuadruplos: list = field(default_factory=list)     # se generan a partir del Avance 4
    comandos: list = field(default_factory=list)       # se generan a partir del Avance 4'''),
    ('''        filas = [("Lexema", "Token", "Categoría", "Línea", "Col", "Estado AFD")]
        filas += [(t.lexema, t.tipo, t.categoria, str(t.linea), str(t.columna), t.estado)
                  for t in self.tokens if t.tipo != "FIN"]''',
     '''        filas = [("Lexema", "Token", "Categoría", "Línea", "Col", "Estado AFD", "ID TS")]
        filas += [(t.lexema, t.tipo, t.categoria, str(t.linea), str(t.columna), t.estado,
                   str(t.id_simbolo) if t.id_simbolo else "—")
                  for t in self.tokens if t.tipo != "FIN"]'''),
    ('''            texto += "\\nPrograma válido: listo para generar código intermedio (Avance 3)."''',
     '''            texto += "\\nPrograma válido: listo para generar código intermedio (Avance 4)."'''),
    ('''    r = Resultado(fuente=fuente)
    # 1. análisis léxico
    r.tokens = AnalizadorLexico(fuente, pila).analizar()''',
     '''    r = Resultado(fuente=fuente)
    tabla = TablaSimbolos()      # la comparten las fases léxica, sintáctica y semántica
    # 1. análisis léxico (asigna IDs de la tabla a los tokens)
    r.tokens = AnalizadorLexico(fuente, pila, tabla).analizar()'''),
    ('''    # 2. análisis sintáctico
    parser = AnalizadorSintactico(r.tokens, pila)''',
     '''    # 2. análisis sintáctico (registra el rol de los identificadores en la tabla)
    parser = AnalizadorSintactico(r.tokens, pila, tabla)'''),
    ('''    r.tabla = AnalizadorSemantico(r.programa, pila).analizar()''',
     '''    r.tabla = AnalizadorSemantico(r.programa, pila, tabla).analizar()'''),
])

CLI = _cambiar(a2.CLI, [
    ('"""DOCQL — Avance 2: análisis léxico, sintáctico y semántico desde la consola.',
     '"""DOCQL — Avance 3: análisis léxico, sintáctico y semántico con la tabla de símbolos conectada.'),
    ('''    --tokens      tabla de tokens con el estado final del AFD''',
     '''    --tokens      tabla de tokens con el estado final del AFD y su ID en la tabla de símbolos'''),
    ('''    --simbolos    tabla de símbolos (análisis semántico)''',
     '''    --simbolos    tabla de símbolos: palabras reservadas, identificadores y declaraciones'''),
    ('''        titulo("ANÁLISIS SEMÁNTICO: TABLA DE SÍMBOLOS")''', '''        titulo("TABLA DE SÍMBOLOS")'''),
])

ENCABEZADO = a2.ENCABEZADO.replace('"""Pruebas del Avance 2 (léxico, AFD, sintáctico, semántico y pila de errores).',
                                   '"""Pruebas del Avance 3 (léxico, AFD, sintáctico, semántico, tabla de símbolos y pila).')

LEEME = """# DOCQL — Avance 3 (12 al 26 de noviembre de 2026)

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
"""

MODULOS = a2.MODULOS
EJEMPLOS = a2.EJEMPLOS
PRUEBAS = a2.PRUEBAS + [("TestTablaSimbolos", None)]
