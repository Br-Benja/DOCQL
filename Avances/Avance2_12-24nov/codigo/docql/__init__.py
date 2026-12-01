"""DOCQL — Avance 2 (12 al 24 de noviembre de 2026).

Incluye: análisis léxico (AFD), análisis sintáctico descendente recursivo LL(1) con
árbol de derivación, AST y modo pánico, y análisis semántico con la tabla de símbolos
completa (E301–E310, W301–W303). El código intermedio y la traducción a MongoDB se
agregan en el Avance 3.
"""

from .compilador import Resultado, compilar

__all__ = ["compilar", "Resultado"]
__version__ = "0.2"
