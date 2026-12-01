"""DOCQL desde la consola.

Uso:
    py docql.py ARCHIVO.docql [opciones]

Opciones:
    --tokens       tabla de tokens (análisis léxico)
    --arbol        árbol sintáctico abstracto
    --derivacion   árbol de derivación (análisis sintáctico)
    --simbolos     tabla de símbolos
    --cuadruplos   código intermedio
    --pila         estado final de la pila de errores (CIMA -> BASE)
    --ejecutar     ejecuta los cuádruplos en el motor en memoria y muestra los resultados
    --todo         todo lo anterior
    --script X.js  guarda los comandos en un script para "mongosh X.js"
    --mongo [URI]  ejecuta el programa en un servidor MongoDB real (por omisión mongodb://localhost:27017)
    --traza LEX    muestra el recorrido del AFD léxico para un lexema
"""

import sys

from docql import compilar
from docql.automata import traza_texto
from docql.motor import MotorMemoria


def titulo(texto):
    print()
    print("=" * 60)
    print(f"  {texto}")
    print("=" * 60)


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--traza" in argv:
        i = argv.index("--traza")
        for lexema in argv[i + 1:]:
            print(traza_texto(lexema))
        return 0
    archivos = [a for a in argv if not a.startswith("--")]
    if not archivos:
        print(__doc__)
        return 1
    opciones = set(a for a in argv if a.startswith("--"))
    script = None
    uri_mongo = None
    if "--mongo" in argv:
        i = argv.index("--mongo")
        siguiente = argv[i + 1] if i + 1 < len(argv) else ""
        uri_mongo = siguiente if siguiente.startswith("mongodb") else ""
        if uri_mongo in archivos:
            archivos.remove(uri_mongo)
    if "--script" in argv:
        i = argv.index("--script")
        script = argv[i + 1] if i + 1 < len(argv) else "salida.js"
        if script in archivos:
            archivos.remove(script)
    todo = "--todo" in opciones

    with open(archivos[0], encoding="utf-8") as f:
        fuente = f.read()
    catalogo = None
    if uri_mongo is not None:            # con --mongo se usan las colecciones que ya existen en el servidor
        from docql import mongo
        try:
            catalogo = mongo.leer_catalogo(uri_mongo or None)
        except mongo.ErrorMongo as e:
            print(f"No se pudo leer el servidor MongoDB: {e}")
    r = compilar(fuente, catalogo)

    if todo or "--tokens" in opciones:
        titulo("ANÁLISIS LÉXICO: TOKENS")
        print(r.reporte_tokens())
    if todo or "--derivacion" in opciones:
        titulo("ANÁLISIS SINTÁCTICO: ÁRBOL DE DERIVACIÓN")
        print(r.reporte_derivacion())
    if todo or "--arbol" in opciones:
        titulo("ÁRBOL SINTÁCTICO ABSTRACTO")
        print(r.reporte_arbol())
    if todo or "--simbolos" in opciones:
        titulo("TABLA DE SÍMBOLOS")
        print(r.reporte_simbolos())
    if todo or "--cuadruplos" in opciones:
        titulo("CÓDIGO INTERMEDIO (CUÁDRUPLOS)")
        print(r.reporte_cuadruplos())
    if todo or "--pila" in opciones:
        titulo("PILA DE ERRORES (CIMA -> BASE)")
        print(r.reporte_pila())

    print()
    print(r.traduccion())

    if r.ok and (todo or "--ejecutar" in opciones):
        titulo("EJECUCIÓN EN EL MOTOR EN MEMORIA")
        motor = MotorMemoria()
        for i, linea, salida in motor.ejecutar(r.cuadruplos):
            print(f"> sentencia {i + 1} (línea {linea})")
            print(salida)
            print()

    if uri_mongo is not None and r.ok:
        from docql import mongo
        titulo("EJECUCIÓN EN MONGODB")
        try:
            print(mongo.ejecutar(r, uri_mongo or None))
        except mongo.ErrorMongo as e:
            print(f"No se pudo ejecutar en MongoDB: {e}")
            return 3

    if script:
        texto = r.script_mongosh()
        if texto is None:
            print("\nNo se generó el script: el programa tiene errores.")
        else:
            with open(script, "w", encoding="utf-8") as f:
                f.write(texto)
            print(f"\nScript para mongosh guardado en: {script}")
    return 0 if r.ok else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
