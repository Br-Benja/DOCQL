"""DOCQL — Avance 1 (12 al 19 de noviembre de 2026).

Incluye: análisis léxico (AFD), análisis sintáctico descendente recursivo LL(1) con
árbol de derivación, AST y recuperación en modo pánico, pila de errores y tabla de
símbolos (estructura base). El análisis semántico se agrega en el Avance 2.
"""

from .compilador import Resultado, compilar

__all__ = ["compilar", "Resultado"]
__version__ = "0.1"
