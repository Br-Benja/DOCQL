"""Pruebas del Avance 3 (léxico, AFD, sintáctico, semántico, tabla de símbolos y pila).   py -m unittest -v"""

import os
import unittest

from docql import compilar
from docql import automata as afd
from docql.errores import ErrorDocql, PilaErrores
from docql.lexico import tokenizar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ESQUEMA = "USAR tienda; CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO, activo BOOLEANO);\n"


def leer(*partes):
    with open(os.path.join(RAIZ, "ejemplos", *partes), encoding="utf-8") as f:
        return f.read()


def codigos(fuente):
    return [e.codigo for e in compilar(fuente).errores]


def tipos(fuente):
    return [t.tipo for t in tokenizar(fuente) if t.tipo != "FIN"]



class TestAutomata(unittest.TestCase):
    def test_palabra_reservada_por_estados(self):
        pasos, final, ok, token = afd.recorrido("SELECCIONAR")
        self.assertTrue(ok)
        self.assertEqual(token, "PR_SELECCIONAR")
        self.assertEqual([afd.nombre_estado(s) for _, _, s in pasos][:3], ["q31 (S)", "q61 (SE)", "q94 (SEL)"])

    def test_prefijo_de_palabra_es_identificador(self):
        for lexema in ("selecto", "SEL", "dond", "precio", "us", "y2"):
            _, _, ok, token = afd.recorrido(lexema)
            self.assertTrue(ok)
            self.assertEqual(token, "IDENTIFICADOR", lexema)

    def test_sin_distinguir_mayusculas_ni_acentos(self):
        for lexema, esperado in (("colección", "PR_COLECCION"), ("Límite", "PR_LIMITE"),
                                 ("máximo", "PR_MAXIMO"), ("y", "PR_Y"), ("NúMeRo", "PR_NUMERO")):
            self.assertEqual(afd.recorrido(lexema)[3], esperado)

    def test_numeros(self):
        self.assertEqual(afd.recorrido("450")[3], "NUMERO")
        self.assertEqual(afd.recorrido("19.99")[3], "NUMERO")
        self.assertFalse(afd.recorrido("12.")[2])          # q3 no es final

    def test_todas_las_palabras_se_reconocen(self):
        from docql.tokens import PALABRAS_RESERVADAS
        for p in PALABRAS_RESERVADAS:
            self.assertEqual(afd.recorrido(p)[3], f"PR_{p}")
            self.assertEqual(afd.recorrido(p.lower())[3], f"PR_{p}")


class TestLexico(unittest.TestCase):
    def test_tokens_basicos(self):
        self.assertEqual(tipos("SELECCIONAR nombre DE productos;"),
                         ["PR_SELECCIONAR", "IDENTIFICADOR", "PR_DE", "IDENTIFICADOR", "PUNTO_Y_COMA"])

    def test_operadores_y_delimitadores(self):
        self.assertEqual(tipos("= != > < >= <= ( ) { } [ ] , ; : . * -"),
                         ["OP_RELACIONAL"] * 6 + ["PAR_ABRE", "PAR_CIERRA", "LLAVE_ABRE", "LLAVE_CIERRA",
                                                  "CORCHETE_ABRE", "CORCHETE_CIERRA", "COMA", "PUNTO_Y_COMA",
                                                  "DOS_PUNTOS", "PUNTO", "ASTERISCO", "MENOS"])

    def test_comentario_se_ignora(self):
        self.assertEqual(tipos("USAR x; -- esto es un comentario\n"), ["PR_USAR", "IDENTIFICADOR", "PUNTO_Y_COMA"])

    def test_valores(self):
        toks = tokenizar('19.99 "libros" 7')
        self.assertEqual(toks[0].valor, 19.99)
        self.assertEqual(toks[1].valor, "libros")
        self.assertEqual(toks[2].valor, 7)

    def test_posiciones(self):
        t = tokenizar("USAR\n  tienda;")[1]
        self.assertEqual((t.linea, t.columna), (2, 3))

    def test_errores_lexicos(self):
        pila = PilaErrores()
        tokenizar('# 12.3.4 ! 12abc "abc', pila)
        self.assertEqual([e.codigo for e in pila.ordenados()], ["E101", "E103", "E104", "E105", "E102"])

    def test_recuperacion_lexica(self):
        pila = PilaErrores()
        toks = tokenizar("SELECCIONAR @ nombre", pila)
        self.assertEqual([t.tipo for t in toks], ["PR_SELECCIONAR", "IDENTIFICADOR", "FIN"])
        self.assertEqual(pila.tamano(), 1)


class TestSintactico(unittest.TestCase):
    def test_programa_valido(self):
        r = compilar(leer("01_tienda.docql"))
        self.assertTrue(r.ok)
        self.assertEqual(len(r.sentencias), 4)

    def test_falta_de(self):
        r = compilar(ESQUEMA + "SELECCIONAR * productos DE DONDE precio > 100;")
        self.assertEqual(r.errores[0].codigo, "E201")
        self.assertIn("se esperaba DE", r.errores[0].mensaje)

    def test_falta_punto_y_coma(self):
        self.assertEqual(codigos(ESQUEMA + "ELIMINAR DE productos DONDE precio < 5\nSELECCIONAR * DE productos;"),
                         ["E202"])

    def test_sentencia_no_reconocida(self):
        self.assertEqual(codigos("MOSTRAR productos;"), ["E203"])

    def test_falta_valor(self):
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR * DE productos DONDE precio >;"), ["E204"])

    def test_modo_panico_reporta_todos(self):
        r = compilar(ESQUEMA + "SELECCIONAR * productos;\nSELECCIONAR nombre DE;\nSELECCIONAR * DE productos;")
        self.assertEqual([e.codigo for e in r.errores], ["E201", "E201"])
        self.assertEqual(len(r.sentencias), 3)          # USAR, CREAR y la última

    def test_entre_consume_su_y(self):
        r = compilar(ESQUEMA + "SELECCIONAR * DE productos DONDE precio ENTRE 10 Y 50 Y activo = VERDADERO;")
        self.assertTrue(r.ok)
        filtro = r.sentencias[2].filtro
        self.assertEqual(filtro.op, "Y")              # el Y lógico une ENTRE con la comparación
        self.assertEqual(type(filtro.izquierda).__name__, "Entre")

    def test_precedencia_no_y_o(self):
        r = compilar(ESQUEMA + 'SELECCIONAR * DE productos DONDE precio > 1 O precio < 0 Y NO activo = FALSO;')
        f = r.sentencias[2].filtro
        self.assertEqual(f.op, "O")                     # O tiene la menor precedencia
        self.assertEqual(f.derecha.op, "Y")
        self.assertEqual(type(f.derecha.derecha).__name__, "Negacion")

    def test_solo_contar_admite_asterisco(self):
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR SUMA(*) ALIAS t DE productos;"), ["E201"])

    def test_arbol_de_derivacion(self):
        r = compilar("USAR tienda;")
        self.assertEqual(r.derivacion.hojas(), ["USAR", "tienda", ";"])


class TestSemantico(unittest.TestCase):
    def test_sin_base(self):
        self.assertEqual(codigos("SELECCIONAR * DE productos;"), ["E301"])

    def test_coleccion_no_declarada(self):
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR * DE ventas;"), ["E302"])

    def test_campo_inexistente(self):
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR stock DE productos;"), ["E303"])

    def test_tipos(self):
        self.assertEqual(codigos(ESQUEMA + 'SELECCIONAR * DE productos DONDE precio = "barato";'), ["E304"])
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR * DE productos DONDE activo > FALSO;"), ["E304"])
        self.assertEqual(codigos(ESQUEMA + 'INSERTAR EN productos VALORES { precio: "x" };'), ["E304"])

    def test_operaciones_seguras(self):
        self.assertEqual(codigos(ESQUEMA + "ELIMINAR DE productos;"), ["E305"])
        self.assertEqual(codigos(ESQUEMA + "ACTUALIZAR productos ESTABLECER precio = 1;"), ["E305"])
        self.assertEqual(codigos(ESQUEMA + "ELIMINAR DE productos TODO;"), ["W303"])

    def test_funciones_y_agrupacion(self):
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR SUMA(nombre) ALIAS t DE productos;"), ["E306"])
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR categoria, SUMA(precio) ALIAS t DE productos;"), ["E307"])
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR * DE productos AGRUPAR POR categoria;"), ["E307"])

    def test_limite(self):
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR * DE productos LIMITE 0;"), ["E308"])
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR * DE productos LIMITE -3;"), ["E308"])
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR * DE productos LIMITE 2.5;"), ["E308"])

    def test_duplicados(self):
        self.assertEqual(codigos("USAR t; CREAR COLECCION a (x TEXTO, x NUMERO);"), ["E309"])
        self.assertEqual(codigos(ESQUEMA + "CREAR COLECCION productos;"), ["E309"])

    def test_entre_invertido(self):
        self.assertEqual(codigos(ESQUEMA + "SELECCIONAR * DE productos DONDE precio ENTRE 50 Y 10;"), ["E310"])

    def test_sin_esquema_solo_advierte(self):
        r = compilar("USAR m; CREAR COLECCION logs; SELECCIONAR a, b DE logs DONDE c > 1;")
        self.assertTrue(r.ok)
        self.assertEqual([e.codigo for e in r.errores], ["W301"])

    def test_tabla_de_simbolos(self):
        r = compilar(leer("01_tienda.docql"))
        filas = r.tabla.filas()
        self.assertEqual([f[0] for f in filas], ["tienda", "productos", "nombre", "precio", "categoria"])
        self.assertEqual(r.tabla.tipo_de("precio", "tienda", "productos"), "NUMERO")
        self.assertTrue(r.tabla.existe("productos", "tienda"))


class TestPila(unittest.TestCase):
    def test_operaciones(self):
        p = PilaErrores()
        self.assertTrue(p.vacia())
        p.apilar(ErrorDocql("W301", "Semántica", 1, 1, "aviso"))
        self.assertTrue(p.vacia())                     # las advertencias no bloquean
        p.apilar(ErrorDocql("E101", "Léxica", 5, 3, "x"))
        p.apilar(ErrorDocql("E201", "Sintáctica", 2, 1, "y"))
        self.assertEqual(p.cima().codigo, "E201")
        self.assertEqual(p.tamano(), 3)
        self.assertFalse(p.vacia())
        self.assertEqual([e.linea for e in p.vaciar_para_reporte()], [1, 2, 5])
        self.assertEqual(p.tamano(), 0)

    def test_ejemplo_de_la_propuesta(self):
        r = compilar(leer("errores", "01_varios_errores.docql"))
        self.assertEqual([(e.codigo, e.linea, e.columna) for e in r.estado_pila],
                         [("E305", 4, 1), ("E303", 3, 13), ("E201", 2, 20), ("E101", 5, 33)])
        self.assertEqual(r.cuadruplos, [])              # con errores no hay código intermedio
        self.assertEqual(r.comandos, [])


class TestTablaSimbolos(unittest.TestCase):
    def test_palabras_reservadas_precargadas_con_id(self):
        from docql.tabla_simbolos import TablaSimbolos
        from docql.tokens import PALABRAS_RESERVADAS
        t = TablaSimbolos()
        self.assertEqual([f[0] for f in t.filas_palabras()], list(range(1, len(PALABRAS_RESERVADAS) + 1)))
        self.assertEqual(t.id_palabra("PR_USAR"), 1)
        self.assertEqual(t.id_palabra("PR_SELECCIONAR"), 7)

    def test_lexico_asigna_ids(self):
        from docql.tabla_simbolos import TablaSimbolos
        t = TablaSimbolos()
        toks = tokenizar("SELECCIONAR precio DE productos DONDE precio > 5;", tabla=t)
        self.assertEqual([k.id_simbolo for k in toks if k.tipo != "FIN"][:6], [7, 39, 8, 40, 9, 39])
        self.assertEqual(t.identificadores["precio"].apariciones, [1])

    def test_identificador_repetido_conserva_id(self):
        from docql.tabla_simbolos import TablaSimbolos
        t = TablaSimbolos()
        tokenizar("USAR tienda;\nUSAR tienda;", tabla=t)
        self.assertEqual(len(t.identificadores), 1)
        self.assertEqual(t.identificadores["tienda"].apariciones, [1, 2])

    def test_sintactico_registra_roles(self):
        r = compilar(leer("01_tienda.docql"))
        ids = r.tabla.identificadores
        self.assertEqual(ids["tienda"].roles, ["base de datos"])
        self.assertEqual(ids["productos"].roles, ["colección"])
        self.assertEqual(ids["precio"].roles, ["campo"])

    def test_declaraciones_conservan_el_id_del_lexico(self):
        r = compilar(leer("01_tienda.docql"))
        decl = {f[1]: f[0] for f in r.tabla.filas_declaraciones()}
        self.assertEqual(decl["tienda"], str(r.tabla.identificadores["tienda"].id))
        self.assertEqual(decl["precio"], str(r.tabla.identificadores["precio"].id))


if __name__ == "__main__":
    unittest.main()
