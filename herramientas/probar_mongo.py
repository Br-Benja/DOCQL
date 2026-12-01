"""Prueba los programas de ejemplo contra un servidor MongoDB real y guarda la evidencia.

    py herramientas/probar_mongo.py [URI]

1. Antes de cada ejemplo borra las bases de prueba (tienda, celaya, monitoreo).
2. Ejecuta el ejemplo con mongosh (igual que el botón «MongoDB (F7)»).
3. Consulta el servidor para comprobar lo que quedó creado (colecciones, validador y documentos).
4. Guarda todo en docs/mongodb/ (lo usa la memoria del proyecto).
"""

import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from docql import compilar, mongo  # noqa: E402

SALIDA = os.path.join(RAIZ, "docs", "mongodb")
EJEMPLOS = ["01_tienda.docql", "02_agrupacion.docql", "03_actualizar_eliminar.docql", "04_clientes.docql",
            "05_sin_esquema.docql"]
BASES = ["tienda", "celaya", "monitoreo"]

VERIFICAR = """
const r = {};
for (const base of %s) {
  const d = db.getSiblingDB(base);
  r[base] = {};
  for (const info of d.getCollectionInfos()) {
    r[base][info.name] = {
      documentos: d.getCollection(info.name).countDocuments(),
      validador: info.options && info.options.validator ? Object.keys(info.options.validator.$jsonSchema.properties) : null
    };
  }
}
print(JSON.stringify(r));
"""


def main():
    uri = sys.argv[1] if len(sys.argv) > 1 else mongo.leer_uri()
    os.makedirs(SALIDA, exist_ok=True)
    version = mongo.probar_conexion(uri)
    print("Servidor MongoDB", version, "-", uri)
    borrar = "".join(f'db.getSiblingDB("{b}").dropDatabase();' for b in BASES)
    resumen = {"servidor": version, "mongosh": os.path.basename(mongo.buscar_mongosh() or ""), "ejemplos": {},
               "estado": {}}
    for nombre in EJEMPLOS:
        mongo.ejecutar_script(borrar, uri)
        with open(os.path.join(RAIZ, "ejemplos", nombre), encoding="utf-8") as f:
            r = compilar(f.read())
        salida = mongo.ejecutar(r, uri)
        with open(os.path.join(SALIDA, nombre.replace(".docql", ".txt")), "w", encoding="utf-8") as f:
            f.write(salida + "\n")
        errores = sum("ERROR de MongoDB" in l for l in salida.splitlines())
        resumen["ejemplos"][nombre] = {"sentencias": len(r.comandos), "errores_mongodb": errores}
        print(f"{nombre}: {len(r.comandos)} sentencias, errores de MongoDB: {errores}")
        with open(os.path.join(SALIDA, nombre.replace(".docql", ".js")), "w", encoding="utf-8") as f:
            f.write(r.script_mongosh())
        estado = json.loads(mongo.ejecutar_script(VERIFICAR % json.dumps(BASES), uri).splitlines()[-1])
        resumen["estado"][nombre] = {b: c for b, c in estado.items() if c}
    with open(os.path.join(SALIDA, "resumen.json"), "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=1)
    print(json.dumps(resumen["estado"], ensure_ascii=False))
    # prueba de validación del servidor: un documento con tipo incorrecto debe ser rechazado por $jsonSchema
    mongo.ejecutar_script(borrar, uri)
    with open(os.path.join(RAIZ, "ejemplos", "01_tienda.docql"), encoding="utf-8") as f:
        mongo.ejecutar(compilar(f.read()), uri)
    rechazo = mongo.ejecutar_script('db = db.getSiblingDB("tienda"); try { db.productos.insertOne({ nombre: 1, '
                                    'precio: "x", categoria: "libros" }); print("aceptado"); } catch (e) '
                                    '{ print("rechazado: " + e.message); }', uri)
    with open(os.path.join(SALIDA, "validacion.txt"), "w", encoding="utf-8") as f:
        f.write(rechazo + "\n")
    print("validador del servidor:", rechazo)
    # programa que inserta y, aparte, programa que solo consulta (usa el catálogo del servidor)
    mongo.ejecutar_script('db.getSiblingDB("escuela").dropDatabase();', uri)
    with open(os.path.join(RAIZ, "ejemplos", "mongodb", "01_insertar_alumnos.docql"), encoding="utf-8") as f:
        mongo.ejecutar(compilar(f.read()), uri)
    with open(os.path.join(RAIZ, "ejemplos", "mongodb", "02_consultar_alumnos.docql"), encoding="utf-8") as f:
        fuente = f.read()
    sin = [e.codigo for e in compilar(fuente).errores]
    r = compilar(fuente, mongo.leer_catalogo(uri))
    salida = mongo.ejecutar(r, uri)
    with open(os.path.join(SALIDA, "consulta_separada.txt"), "w", encoding="utf-8") as f:
        f.write(salida + "\n")
    with open(os.path.join(SALIDA, "consulta_separada_simbolos.txt"), "w", encoding="utf-8") as f:
        f.write(r.tabla.texto(palabras=False) + "\n")
    print("consulta aparte: sin catálogo", sin, "| con catálogo:", "OK" if r.ok else r.reporte_errores())
    mongo.ejecutar_script('db.getSiblingDB("escuela").dropDatabase();', uri)


if __name__ == "__main__":
    main()
