"""DOCQL — Avance 3 (12 al 26 de noviembre de 2026).

Incluye: análisis léxico (AFD), análisis sintáctico LL(1) con árbol de derivación, AST
y modo pánico, análisis semántico, y la tabla de símbolos CONECTADA con las tres fases:
palabras reservadas precargadas con su ID (1–38), identificadores insertados por el
analizador léxico (ID 39 en adelante) y rol sintáctico registrado por el parser.
El código intermedio y la traducción a MongoDB se agregan en el Avance 4.
"""

from .compilador import Resultado, compilar

__all__ = ["compilar", "Resultado"]
__version__ = "0.3"
