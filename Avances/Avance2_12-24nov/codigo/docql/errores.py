"""Pila de errores de DOCQL.

Los errores no detienen el análisis: cada fase APILA un registro y continúa
(el analizador sintáctico se recupera en modo pánico). Al terminar, si la pila
contiene errores no se genera código intermedio ni se traduce; la pila se
desapila para mostrar el reporte ordenado por línea.

Códigos:
    E1xx  léxicos          E2xx  sintácticos
    E3xx  semánticos       E4xx  de traducción
    Wxxx  advertencias (no bloquean la traducción)
"""

from dataclasses import dataclass

LEXICA = "Léxica"
SINTACTICA = "Sintáctica"
SEMANTICA = "Semántica"
TRADUCCION = "Traducción"

# Catálogo de errores (código -> (fase, situación)). Se usa en reportes y documentación.
CATALOGO = {
    "E101": (LEXICA, "Carácter no reconocido"),
    "E102": (LEXICA, "Cadena sin comillas de cierre"),
    "E103": (LEXICA, "Número mal formado"),
    "E104": (LEXICA, "Operador incompleto ('!' sin '=')"),
    "E105": (LEXICA, "Identificador que inicia con dígito"),
    "E201": (SINTACTICA, "Token inesperado / token faltante"),
    "E202": (SINTACTICA, "Sentencia sin ';' de cierre"),
    "E203": (SINTACTICA, "Sentencia no reconocida"),
    "E204": (SINTACTICA, "Se esperaba un valor literal"),
    "E301": (SEMANTICA, "No hay base de datos activa"),
    "E302": (SEMANTICA, "Colección no declarada"),
    "E303": (SEMANTICA, "Campo inexistente en el esquema"),
    "E304": (SEMANTICA, "Tipos incompatibles"),
    "E305": (SEMANTICA, "ELIMINAR / ACTUALIZAR sin DONDE"),
    "E306": (SEMANTICA, "Función de agregación no válida para el tipo"),
    "E307": (SEMANTICA, "Agrupación incoherente"),
    "E308": (SEMANTICA, "LIMITE inválido"),
    "E309": (SEMANTICA, "Declaración duplicada"),
    "E310": (SEMANTICA, "Rango de ENTRE invertido"),
    "E401": (TRADUCCION, "PARECIDO sobre un campo que no es TEXTO"),
    "E402": (TRADUCCION, "Patrón de PARECIDO inválido"),
    "W301": (SEMANTICA, "Colección sin esquema (no se validan campos)"),
    "W302": (SEMANTICA, "Colección creada implícitamente por INSERTAR"),
    "W303": (SEMANTICA, "Operación masiva con TODO"),
}


@dataclass
class ErrorDocql:
    codigo: str
    fase: str
    linea: int
    columna: int
    mensaje: str

    @property
    def es_advertencia(self) -> bool:
        return self.codigo.startswith("W")

    @property
    def etiqueta(self) -> str:
        if self.es_advertencia:
            return "Advertencia"
        return {
            LEXICA: "Error léxico",
            SINTACTICA: "Error sintáctico",
            SEMANTICA: "Error semántico",
            TRADUCCION: "Error de traducción",
        }[self.fase]

    def __str__(self):
        return f"[{self.codigo}] {self.etiqueta} (línea {self.linea}, columna {self.columna}): {self.mensaje}"


class PilaErrores:
    """Pila (LIFO) que acumula los errores de todas las fases."""

    def __init__(self):
        self._elementos = []

    # ---- operaciones de la pila (sección 1.4 de la propuesta)
    def apilar(self, error: ErrorDocql):
        """La fase que detecta el problema registra el error en la cima."""
        self._elementos.append(error)

    def cima(self):
        """Último error registrado (None si la pila está vacía)."""
        return self._elementos[-1] if self._elementos else None

    def desapilar(self) -> ErrorDocql:
        """Extrae el error de la cima."""
        return self._elementos.pop()

    def vacia(self) -> bool:
        """True si no hay ERRORES (las advertencias no bloquean la traducción)."""
        return not any(not e.es_advertencia for e in self._elementos)

    def tamano(self) -> int:
        """Total de errores y advertencias."""
        return len(self._elementos)

    # ---- utilidades
    def registrar(self, codigo, linea, columna, mensaje):
        fase = CATALOGO[codigo][0]
        self.apilar(ErrorDocql(codigo, fase, linea, columna, mensaje))

    @property
    def num_errores(self) -> int:
        return sum(not e.es_advertencia for e in self._elementos)

    @property
    def num_advertencias(self) -> int:
        return sum(e.es_advertencia for e in self._elementos)

    def estado(self):
        """Copia del contenido de la CIMA a la BASE (para mostrar la pila)."""
        return list(reversed(self._elementos))

    def vaciar_para_reporte(self):
        """Desapila todos los elementos y los devuelve ordenados por línea y columna."""
        extraidos = []
        while self._elementos:
            extraidos.append(self.desapilar())
        return sorted(extraidos, key=lambda e: (e.linea, e.columna, e.codigo))

    def ordenados(self):
        """Igual que el reporte, pero sin vaciar la pila."""
        return sorted(self._elementos, key=lambda e: (e.linea, e.columna, e.codigo))

    def __len__(self):
        return len(self._elementos)

    def __iter__(self):
        return iter(self._elementos)
