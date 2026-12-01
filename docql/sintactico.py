"""Analizador sintáctico descendente recursivo (LL(1)) de DOCQL.

Una función por no terminal de la gramática. La recursión izquierda de
<expresion> y <termino> se eliminó escribiéndolas como repeticiones, por lo que
un solo token de anticipación basta para elegir cada producción:

    <expresion> ::= <termino> { O <termino> }
    <termino>   ::= <factor>  { Y <factor> }
    <factor>    ::= NO <factor> | ( <expresion> ) | <comparacion>

Mientras analiza, el parser construye dos árboles:
    * el árbol de DERIVACIÓN (concreto), con todos los no terminales y tokens;
    * el árbol sintáctico ABSTRACTO (AST), que usan las fases siguientes.

Recuperación de errores (modo pánico): ante un error se apila E2xx y se descartan
tokens hasta el siguiente ';' (o hasta una palabra que inicia sentencia) y el
análisis continúa con la siguiente sentencia.

Conexión con la tabla de símbolos: cada vez que el parser consume un IDENTIFICADOR
en una regla, registra en la tabla el ROL sintáctico con el que se usa (base de datos
en <usar>, colección en <crear>/<insertar>/..., campo en <campo>, alias en <item_proy>),
usando el ID que el analizador léxico guardó en el token.
"""

from contextlib import contextmanager

from .errores import PilaErrores
from .nodos import (
    Actualizar, Asignacion, Campo, Comparacion, Crear, DefCampo, Eliminar, En, Entre, Existe,
    Insertar, ItemCampo, ItemFuncion, Logica, Negacion, NodoDerivacion, Orden, Par, Parecido,
    Programa, Seleccionar, Usar, Valor,
)
from .tokens import DESCRIPCION

INICIO_SENTENCIA = {"PR_USAR", "PR_CREAR", "PR_INSERTAR", "PR_SELECCIONAR",
                    "PR_ACTUALIZAR", "PR_ELIMINAR"}
TIPOS = {"PR_TEXTO", "PR_NUMERO", "PR_BOOLEANO", "PR_FECHA"}
FUNCIONES = {"PR_SUMA", "PR_PROMEDIO", "PR_MAXIMO", "PR_MINIMO", "PR_CONTAR"}
INICIO_VALOR = {"NUMERO", "MENOS", "CADENA", "PR_VERDADERO", "PR_FALSO", "PR_NULO"}


class ErrorSintactico(Exception):
    pass


class AnalizadorSintactico:
    def __init__(self, tokens, pila: PilaErrores, tabla=None):
        self.tokens = tokens
        self.pila = pila
        self.tabla = tabla        # tabla de símbolos (opcional)
        self.i = 0
        self.raiz = NodoDerivacion("<programa>")
        self._pila_nodos = [self.raiz]
        self.sentencias_con_error = 0

    # ============================================================ utilidades
    @property
    def actual(self):
        return self.tokens[self.i]

    @property
    def anterior(self):
        return self.tokens[self.i - 1] if self.i > 0 else self.tokens[0]

    def _es(self, *tipos):
        return self.actual.tipo in tipos

    @contextmanager
    def _nt(self, nombre):
        """Abre un nodo no terminal en el árbol de derivación."""
        nodo = NodoDerivacion(nombre)
        self._pila_nodos[-1].agregar(nodo)
        self._pila_nodos.append(nodo)
        try:
            yield nodo
        finally:
            self._pila_nodos.pop()

    def _epsilon(self):
        self._pila_nodos[-1].agregar(NodoDerivacion("ε", terminal=True))

    def _consumir(self, tipo, esperado=None):
        """match(): si el token actual es del tipo indicado lo consume; si no, error."""
        if self.actual.tipo != tipo:
            self._esperaba(esperado or DESCRIPCION.get(tipo, tipo))
        tok = self.actual
        self._pila_nodos[-1].agregar(NodoDerivacion(tok.lexema, terminal=True, token=tok))
        self.i += 1
        return tok

    def _identificador(self, rol, esperado):
        """Consume un IDENTIFICADOR y registra su rol en la tabla de símbolos."""
        tok = self._consumir("IDENTIFICADOR", esperado)
        if self.tabla is not None and tok.id_simbolo:
            self.tabla.registrar_rol(tok.id_simbolo, rol)
        return tok

    def _esperaba(self, que, codigo="E201"):
        tok = self.actual
        self._registrar(codigo, tok.linea, tok.columna,
                        f"se esperaba {que} y se encontró {tok.describir()}")
        raise ErrorSintactico()

    def _registrar(self, codigo, linea, col, mensaje):
        cima = self.pila.cima()
        # cima(): no repetir el mismo error en cascada sobre la misma posición
        if cima and cima.fase == "Sintáctica" and (cima.linea, cima.columna) == (linea, col):
            return
        self.pila.registrar(codigo, linea, col, mensaje)

    def _sincronizar(self):
        """Modo pánico: descarta tokens hasta ';' o hasta el inicio de otra sentencia."""
        while not self._es("FIN", "PUNTO_Y_COMA") and self.actual.tipo not in INICIO_SENTENCIA:
            self.i += 1
        if self._es("PUNTO_Y_COMA"):
            self.i += 1

    # ============================================================ programa
    def analizar(self):
        """<programa> ::= { <sentencia> ; }"""
        sentencias = []
        while not self._es("FIN"):
            if self._es("PUNTO_Y_COMA"):          # ';' sobrante: se ignora
                self.i += 1
                continue
            inicio = self.i
            nodo_sentencia = NodoDerivacion("<sentencia>")
            self.raiz.agregar(nodo_sentencia)
            self._pila_nodos.append(nodo_sentencia)
            try:
                s = self._sentencia()
                self._pila_nodos = [self.raiz]    # el ';' pertenece a <programa>
                self._cierre()
                sentencias.append(s)
            except ErrorSintactico:
                self.sentencias_con_error += 1
                nodo_sentencia.etiqueta = "<sentencia>  ⚠ error sintáctico"
                self._pila_nodos = [self.raiz]
                if self.i == inicio:              # garantiza avance
                    self.i += 1
                self._sincronizar()
            finally:
                self._pila_nodos = [self.raiz]
        return Programa(sentencias)

    def _cierre(self):
        if self._es("PUNTO_Y_COMA"):
            self._consumir("PUNTO_Y_COMA")
            return
        ant = self.anterior
        if self.actual.tipo in INICIO_SENTENCIA or self._es("FIN"):
            self._registrar("E202", ant.linea, ant.columna + len(ant.lexema),
                            "se esperaba ';' al final de la sentencia")
        else:
            self._registrar("E201", self.actual.linea, self.actual.columna,
                            f"se esperaba ';' y se encontró {self.actual.describir()}")
        raise ErrorSintactico()

    def _sentencia(self):
        """<sentencia> ::= <usar> | <crear> | <insertar> | <seleccionar> | <actualizar> | <eliminar>"""
        t = self.actual.tipo
        if t == "PR_USAR":
            return self._usar()
        if t == "PR_CREAR":
            return self._crear()
        if t == "PR_INSERTAR":
            return self._insertar()
        if t == "PR_SELECCIONAR":
            return self._seleccionar()
        if t == "PR_ACTUALIZAR":
            return self._actualizar()
        if t == "PR_ELIMINAR":
            return self._eliminar()
        self._registrar("E203", self.actual.linea, self.actual.columna,
                        f"sentencia no reconocida: se encontró {self.actual.describir()}; "
                        "se esperaba USAR, CREAR, INSERTAR, SELECCIONAR, ACTUALIZAR o ELIMINAR")
        raise ErrorSintactico()

    # ============================================================ sentencias
    def _usar(self):
        """<usar> ::= USAR IDENTIFICADOR"""
        with self._nt("<usar>"):
            t = self._consumir("PR_USAR")
            base = self._identificador("base de datos", "el nombre de la base de datos")
            return Usar(t.linea, t.columna, base.lexema)

    def _crear(self):
        """<crear> ::= CREAR COLECCION IDENTIFICADOR [ ( <lista_campo_tipo> ) ]"""
        with self._nt("<crear>"):
            t = self._consumir("PR_CREAR")
            self._consumir("PR_COLECCION")
            nombre = self._identificador("colección", "el nombre de la colección")
            campos = None
            if self._es("PAR_ABRE"):
                self._consumir("PAR_ABRE")
                campos = self._lista_campo_tipo()
                self._consumir("PAR_CIERRA", "')' o ','")
            else:
                self._epsilon()
            return Crear(t.linea, t.columna, nombre.lexema, campos)

    def _lista_campo_tipo(self):
        """<lista_campo_tipo> ::= <campo_tipo> { , <campo_tipo> }"""
        with self._nt("<lista_campo_tipo>"):
            campos = [self._campo_tipo()]
            while self._es("COMA"):
                self._consumir("COMA")
                campos.append(self._campo_tipo())
            return campos

    def _campo_tipo(self):
        """<campo_tipo> ::= <campo> <tipo>"""
        with self._nt("<campo_tipo>"):
            campo = self._campo()
            with self._nt("<tipo>"):
                if self.actual.tipo not in TIPOS:
                    self._esperaba("un tipo (TEXTO, NUMERO, BOOLEANO o FECHA)")
                tipo = self._consumir(self.actual.tipo).palabra
            return DefCampo(campo, tipo)

    def _insertar(self):
        """<insertar> ::= INSERTAR EN IDENTIFICADOR VALORES <documento> { , <documento> }"""
        with self._nt("<insertar>"):
            t = self._consumir("PR_INSERTAR")
            self._consumir("PR_EN")
            nombre = self._identificador("colección", "el nombre de la colección")
            self._consumir("PR_VALORES")
            documentos = [self._documento()]
            while self._es("COMA"):
                self._consumir("COMA")
                documentos.append(self._documento())
            return Insertar(t.linea, t.columna, nombre.lexema, documentos)

    def _documento(self):
        """<documento> ::= { <par> { , <par> } }"""
        with self._nt("<documento>"):
            self._consumir("LLAVE_ABRE", "'{' (inicio del documento)")
            pares = []
            with self._nt("<lista_pares>"):
                pares.append(self._par())
                while self._es("COMA"):
                    self._consumir("COMA")
                    pares.append(self._par())
            self._consumir("LLAVE_CIERRA", "'}' o ','")
            return pares

    def _par(self):
        """<par> ::= <campo> : <valor>"""
        with self._nt("<par>"):
            campo = self._campo()
            self._consumir("DOS_PUNTOS")
            return Par(campo, self._valor())

    def _seleccionar(self):
        """<seleccionar> ::= SELECCIONAR <proyeccion> DE IDENTIFICADOR
                             <filtro> <agrupacion> <orden> <limite>"""
        with self._nt("<seleccionar>"):
            t = self._consumir("PR_SELECCIONAR")
            proyeccion = self._proyeccion()
            self._consumir("PR_DE")
            col = self._identificador("colección", "el nombre de la colección")
            s = Seleccionar(t.linea, t.columna, proyeccion, col.lexema, col.linea, col.columna)
            s.filtro = self._filtro()
            with self._nt("<agrupacion>"):
                if self._es("PR_AGRUPAR"):
                    self._consumir("PR_AGRUPAR")
                    self._consumir("PR_POR")
                    s.agrupar = self._lista_campos()
                else:
                    self._epsilon()
            with self._nt("<orden>"):
                if self._es("PR_ORDENAR"):
                    self._consumir("PR_ORDENAR")
                    self._consumir("PR_POR")
                    s.orden.append(self._item_orden())
                    while self._es("COMA"):
                        self._consumir("COMA")
                        s.orden.append(self._item_orden())
                else:
                    self._epsilon()
            with self._nt("<limite>"):
                if self._es("PR_LIMITE"):
                    self._consumir("PR_LIMITE")
                    s.limite = self._numero()
                else:
                    self._epsilon()
            return s

    def _proyeccion(self):
        """<proyeccion> ::= * | <item_proy> { , <item_proy> }"""
        with self._nt("<proyeccion>"):
            if self._es("ASTERISCO"):
                self._consumir("ASTERISCO")
                return "*"
            items = [self._item_proy()]
            while self._es("COMA"):
                self._consumir("COMA")
                items.append(self._item_proy())
            return items

    def _item_proy(self):
        """<item_proy> ::= <campo> | <funcion> ( * | <campo> ) ALIAS IDENTIFICADOR"""
        with self._nt("<item_proy>"):
            if self.actual.tipo in FUNCIONES:
                with self._nt("<funcion>"):
                    f = self._consumir(self.actual.tipo)
                self._consumir("PAR_ABRE")
                campo = None
                if self._es("ASTERISCO"):
                    if f.tipo != "PR_CONTAR":
                        self._esperaba(f"un campo dentro de {f.palabra}( ) (solo CONTAR admite '*')")
                    self._consumir("ASTERISCO")
                else:
                    campo = self._campo()
                self._consumir("PAR_CIERRA")
                self._consumir("PR_ALIAS", "ALIAS (toda función debe tener un alias)")
                alias = self._identificador("alias", "el nombre del alias")
                return ItemFuncion(f.palabra, campo, alias.lexema, f.linea, f.columna,
                                   alias.linea, alias.columna)
            if self._es("IDENTIFICADOR"):
                return ItemCampo(self._campo())
            self._esperaba("un campo, una función de agregación o '*'")

    def _filtro(self):
        """<filtro> ::= DONDE <expresion> | ε"""
        with self._nt("<filtro>"):
            if self._es("PR_DONDE"):
                self._consumir("PR_DONDE")
                return self._expresion()
            self._epsilon()
            return None

    def _lista_campos(self):
        """<lista_campos> ::= <campo> { , <campo> }"""
        with self._nt("<lista_campos>"):
            campos = [self._campo()]
            while self._es("COMA"):
                self._consumir("COMA")
                campos.append(self._campo())
            return campos

    def _item_orden(self):
        """<item_orden> ::= <campo> <direccion> ;  <direccion> ::= ASC | DESC | ε"""
        campo = self._campo()
        with self._nt("<direccion>"):
            if self._es("PR_ASC", "PR_DESC"):
                return Orden(campo, self._consumir(self.actual.tipo).palabra)
            self._epsilon()
            return Orden(campo, "ASC")

    def _actualizar(self):
        """<actualizar> ::= ACTUALIZAR IDENTIFICADOR ESTABLECER <lista_asig> <condicion>"""
        with self._nt("<actualizar>"):
            t = self._consumir("PR_ACTUALIZAR")
            col = self._identificador("colección", "el nombre de la colección")
            self._consumir("PR_ESTABLECER")
            asignaciones = []
            with self._nt("<lista_asig>"):
                asignaciones.append(self._asig())
                while self._es("COMA"):
                    self._consumir("COMA")
                    asignaciones.append(self._asig())
            filtro, todo = self._condicion_masiva()
            return Actualizar(t.linea, t.columna, col.lexema, col.linea, col.columna,
                              asignaciones, filtro, todo)

    def _asig(self):
        """<asig> ::= <campo> = <valor>"""
        with self._nt("<asig>"):
            campo = self._campo()
            if not (self._es("OP_RELACIONAL") and self.actual.lexema == "="):
                self._esperaba("'=' en la asignación")
            self._consumir("OP_RELACIONAL")
            return Asignacion(campo, self._valor())

    def _condicion_masiva(self):
        """<condicion> ::= DONDE <expresion> | TODO | ε"""
        if self._es("PR_TODO"):
            with self._nt("<condicion>"):
                self._consumir("PR_TODO")
            return None, True
        return self._filtro(), False

    def _eliminar(self):
        """<eliminar> ::= ELIMINAR DE IDENTIFICADOR <condicion>"""
        with self._nt("<eliminar>"):
            t = self._consumir("PR_ELIMINAR")
            self._consumir("PR_DE")
            col = self._identificador("colección", "el nombre de la colección")
            filtro, todo = self._condicion_masiva()
            return Eliminar(t.linea, t.columna, col.lexema, col.linea, col.columna, filtro, todo)

    # ============================================================ expresiones
    def _expresion(self):
        """<expresion> ::= <termino> { O <termino> }"""
        with self._nt("<expresion>"):
            izq = self._termino()
            while self._es("PR_O"):
                self._consumir("PR_O")
                izq = Logica("O", izq, self._termino())
            return izq

    def _termino(self):
        """<termino> ::= <factor> { Y <factor> }"""
        with self._nt("<termino>"):
            izq = self._factor()
            while self._es("PR_Y"):
                self._consumir("PR_Y")
                izq = Logica("Y", izq, self._factor())
            return izq

    def _factor(self):
        """<factor> ::= NO <factor> | ( <expresion> ) | <comparacion>"""
        with self._nt("<factor>"):
            if self._es("PR_NO"):
                self._consumir("PR_NO")
                return Negacion(self._factor())
            if self._es("PAR_ABRE"):
                self._consumir("PAR_ABRE")
                e = self._expresion()
                self._consumir("PAR_CIERRA", "')' para cerrar la condición")
                return e
            if self._es("IDENTIFICADOR"):
                return self._comparacion()
            self._esperaba("una condición (campo, NO o '(')")

    def _comparacion(self):
        """<comparacion> ::= <campo> <op> <valor> | <campo> EN [ <lista_valores> ]
                           | <campo> ENTRE <valor> Y <valor> | <campo> PARECIDO CADENA
                           | <campo> EXISTE"""
        with self._nt("<comparacion>"):
            campo = self._campo()
            if self._es("OP_RELACIONAL"):
                with self._nt("<op>"):
                    op = self._consumir("OP_RELACIONAL").lexema
                return Comparacion(campo, op, self._valor())
            if self._es("PR_EN"):
                self._consumir("PR_EN")
                self._consumir("CORCHETE_ABRE", "'[' (inicio de la lista)")
                valores = []
                with self._nt("<lista_valores>"):
                    valores.append(self._valor())
                    while self._es("COMA"):
                        self._consumir("COMA")
                        valores.append(self._valor())
                self._consumir("CORCHETE_CIERRA", "']' o ','")
                return En(campo, valores)
            if self._es("PR_ENTRE"):
                self._consumir("PR_ENTRE")
                minimo = self._valor()
                self._consumir("PR_Y", "Y (ENTRE a Y b)")   # este Y pertenece a ENTRE
                return Entre(campo, minimo, self._valor())
            if self._es("PR_PARECIDO"):
                self._consumir("PR_PARECIDO")
                patron = self._consumir("CADENA", "una cadena con el patrón")
                return Parecido(campo, Valor("CADENA", patron.valor, patron.linea, patron.columna))
            if self._es("PR_EXISTE"):
                self._consumir("PR_EXISTE")
                return Existe(campo)
            self._esperaba("un operador (=, !=, >, <, >=, <=, EN, ENTRE, PARECIDO o EXISTE)")

    # ============================================================ elementos
    def _campo(self):
        """<campo> ::= IDENTIFICADOR { . IDENTIFICADOR }"""
        with self._nt("<campo>"):
            t = self._identificador("campo", "un nombre de campo")
            partes = [t.lexema]
            while self._es("PUNTO"):
                self._consumir("PUNTO")
                partes.append(self._identificador("campo", "un nombre de campo después de '.'").lexema)
            return Campo(".".join(partes), t.linea, t.columna)

    def _numero(self):
        """<numero> ::= [ - ] NUMERO"""
        with self._nt("<numero>"):
            negativo = False
            if self._es("MENOS"):
                m = self._consumir("MENOS")
                negativo = True
            if not self._es("NUMERO"):
                self._esperaba("un número", "E204")
            t = self._consumir("NUMERO")
            linea, col = (m.linea, m.columna) if negativo else (t.linea, t.columna)
            return Valor("NUMERO", -t.valor if negativo else t.valor, linea, col)

    def _valor(self):
        """<valor> ::= <numero> | CADENA | VERDADERO | FALSO | NULO"""
        with self._nt("<valor>"):
            t = self.actual
            if t.tipo in ("NUMERO", "MENOS"):
                return self._numero()
            if t.tipo == "CADENA":
                self._consumir("CADENA")
                return Valor("CADENA", t.valor, t.linea, t.columna)
            if t.tipo in ("PR_VERDADERO", "PR_FALSO"):
                self._consumir(t.tipo)
                return Valor("BOOLEANO", t.tipo == "PR_VERDADERO", t.linea, t.columna)
            if t.tipo == "PR_NULO":
                self._consumir("PR_NULO")
                return Valor("NULO", None, t.linea, t.columna)
            self._esperaba("un valor (número, cadena, VERDADERO, FALSO o NULO)", "E204")
