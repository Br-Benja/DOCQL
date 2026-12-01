"""DOCQL: lenguaje de consultas tipo SQL en español que se traduce a comandos de MongoDB.

Proyecto final de Lenguajes y Autómatas II (TecNM - Instituto Tecnológico de Celaya).
"""

from .compilador import Resultado, compilar

__all__ = ["compilar", "Resultado"]
__version__ = "1.0"
