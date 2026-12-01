"""Analizador léxico de DOCQL guiado por el AFD de ``automata.py``.

Algoritmo (principio de la subcadena más larga):
    1. Desde q0 se avanza carácter por carácter con δ mientras exista transición.
    2. Cuando el autómata se bloquea:
         - si el estado es final, se emite el token que ese estado reconoce
           (las palabras reservadas se distinguen de los identificadores por el
           estado al que llegó el autómata, no comparando el lexema con una lista);
         - si no es final, se apila el error léxico del estado (E102, E103, E104).
    3. Desde q0, un carácter sin transición (#, @, $ ...) produce E101 y se descarta.
    4. Si después de un número aparece otro punto o una letra (12.3.4, 12abc) el
       lexema completo se reporta como mal formado (E103 / E105).

El análisis nunca se detiene: tras un error se descarta el lexema inválido y se
sigue leyendo (recuperación del analizador léxico).

Conexión con la tabla de símbolos: si el AFD acepta una palabra reservada, el token
recibe el ID que esa palabra tiene en la tabla (1 a 38); si acepta un identificador,
el léxico lo inserta en la tabla (o agrega la línea si ya existía) y el token recibe
su ID (39 en adelante).
"""

from . import automata as afd
from .errores import PilaErrores
from .tokens import DELIMITADORES, Token


class AnalizadorLexico:
    def __init__(self, fuente: str, pila: PilaErrores, tabla=None):
        self.fuente = fuente
        self.pila = pila
        self.tabla = tabla        # tabla de símbolos (opcional)
        self.tokens = []
        self.pos = 0
        self.linea = 1
        self.col = 1

    # ------------------------------------------------------------ utilidades
    def _car(self, i):
        return self.fuente[i] if i < len(self.fuente) else ""

    def _avanzar_hasta(self, fin):
        """Mueve la posición hasta 'fin' actualizando línea y columna."""
        while self.pos < fin:
            if self.fuente[self.pos] == "\n":
                self.linea += 1
                self.col = 1
            else:
                self.col += 1
            self.pos += 1

    def _error(self, codigo, linea, col, mensaje):
        self.pila.registrar(codigo, linea, col, mensaje)

    # ------------------------------------------------------------- análisis
    def analizar(self):
        n = len(self.fuente)
        while self.pos < n:
            inicio, linea, col = self.pos, self.linea, self.col
            estado = afd.INICIAL
            i = self.pos
            # 1. recorrer el AFD mientras haya transición
            while i < n:
                siguiente = afd.mover(estado, self.fuente[i])
                if siguiente is None:
                    break
                estado = siguiente
                i += 1
            lexema = self.fuente[inicio:i]

            # 3. ningún carácter consumido: símbolo fuera del alfabeto
            if i == inicio:
                c = self.fuente[i]
                self._error("E101", linea, col, f"carácter '{c}' no reconocido")
                self._avanzar_hasta(i + 1)
                continue

            # 2. bloqueo en estado NO final
            if not afd.es_final(estado):
                codigo = afd.ERRORES_ESTADO[estado]
                if codigo == "E102":
                    self._error("E102", linea, col,
                                f"cadena sin comillas de cierre: {lexema.strip()}")
                elif codigo == "E103":
                    i = self._fin_numero_mal_formado(i)
                    lexema = self.fuente[inicio:i]
                    self._error("E103", linea, col, f"número inválido '{lexema}'")
                elif codigo == "E104":
                    self._error("E104", linea, col,
                                "operador incompleto '!': se esperaba '!='")
                self._avanzar_hasta(i)
                continue

            # 4. número seguido de punto o letra -> lexema mal formado
            if estado in ("q2", "q4"):
                sig = self._car(i)
                if sig == "." or afd.clase(sig) == "letra":
                    j = self._fin_numero_mal_formado(i)
                    lexema = self.fuente[inicio:j]
                    if "." in lexema:
                        self._error("E103", linea, col, f"número inválido '{lexema}'")
                    else:
                        self._error("E105", linea, col,
                                    f"identificador inválido '{lexema}': no puede iniciar con dígito")
                    self._avanzar_hasta(j)
                    continue

            # el estado final decide el token (palabra reservada, identificador, ...)
            tipo = afd.token_de_estado(estado)
            self._avanzar_hasta(i)
            if tipo is None:          # blancos y comentarios se ignoran
                continue
            tok = self._crear_token(tipo, estado, lexema, linea, col)
            tok.estado = afd.nombre_estado(estado)
            if self.tabla is not None:          # conexión con la tabla de símbolos
                if tok.tipo.startswith("PR_"):
                    tok.id_simbolo = self.tabla.id_palabra(tok.tipo)
                elif tok.tipo == "IDENTIFICADOR":
                    tok.id_simbolo = self.tabla.insertar_identificador(tok.lexema, linea)
            self.tokens.append(tok)

        self.tokens.append(Token("FIN", "", self.linea, self.col))
        return self.tokens

    def _fin_numero_mal_formado(self, i):
        while i < len(self.fuente) and (self.fuente[i] == "." or
                                        afd.clase(self.fuente[i]) in ("letra", "digito")):
            i += 1
        return i

    @staticmethod
    def _crear_token(tipo, estado, lexema, linea, col):
        if tipo == "IDENTIFICADOR" or tipo.startswith("PR_"):
            return Token(tipo, lexema, linea, col)
        if tipo == "NUMERO":
            valor = float(lexema) if estado == "q4" else int(lexema)
            return Token("NUMERO", lexema, linea, col, valor)
        if tipo == "CADENA":
            return Token("CADENA", lexema, linea, col, lexema[1:-1])
        if tipo == "DELIMITADOR":
            return Token(DELIMITADORES[lexema], lexema, linea, col)
        return Token(tipo, lexema, linea, col, lexema)


def tokenizar(fuente: str, pila: PilaErrores = None, tabla=None):
    """Atajo: devuelve la lista de tokens (incluye FIN)."""
    return AnalizadorLexico(fuente, pila if pila is not None else PilaErrores(), tabla).analizar()
