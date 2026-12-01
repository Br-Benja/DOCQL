"""Ejecución de un programa DOCQL en un servidor MongoDB real.

El programa se traduce al script de mongosh (Resultado.script_mongosh(), el mismo que
genera «Exportar .js») y se ejecuta con el shell oficial de MongoDB:

    mongosh <URI> --quiet --file script.js

Así la base de datos, las colecciones (con su validador $jsonSchema) y los documentos
se crean de verdad en el servidor, y la salida que se muestra es la de MongoDB.

Requisitos: MongoDB Server en ejecución y mongosh instalado
(winget install MongoDB.Server  y  winget install MongoDB.Shell).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

URI_PREDETERMINADA = "mongodb://localhost:27017"
CONFIG = os.path.join(os.path.expanduser("~"), ".docql.json")
_RUTAS_MONGOSH = [
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\mongosh\mongosh.exe"),
    r"C:\Program Files\mongosh\mongosh.exe",
    r"C:\Program Files\MongoDB\mongosh\mongosh.exe",
    "/usr/local/bin/mongosh", "/usr/bin/mongosh", "/opt/homebrew/bin/mongosh",
]


class ErrorMongo(Exception):
    pass


def buscar_mongosh():
    """Ruta de mongosh (PATH o carpetas de instalación habituales) o None."""
    ruta = shutil.which("mongosh")
    if ruta:
        return ruta
    return next((r for r in _RUTAS_MONGOSH if os.path.exists(r)), None)


def leer_uri():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            return json.load(f).get("uri", URI_PREDETERMINADA)
    except (OSError, ValueError):
        return URI_PREDETERMINADA


def guardar_uri(uri):
    try:
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump({"uri": uri}, f)
    except OSError:
        pass


def _correr(args, timeout):
    mongosh = buscar_mongosh()
    if not mongosh:
        raise ErrorMongo("No se encontró mongosh. Instálelo con:  winget install MongoDB.Shell")
    opciones = {}
    if sys.platform.startswith("win"):
        opciones["creationflags"] = 0x08000000      # CREATE_NO_WINDOW: sin ventana de consola
    try:
        r = subprocess.run([mongosh, *args], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, **opciones)
    except subprocess.TimeoutExpired:
        raise ErrorMongo(f"MongoDB no respondió en {timeout} s. ¿Está iniciado el servidor?")
    salida = (r.stdout + ("\n" + r.stderr if r.stderr.strip() else "")).strip()
    if r.returncode != 0:
        if "ECONNREFUSED" in salida or "connect" in salida.lower():
            raise ErrorMongo("No se pudo conectar con MongoDB. Verifique que el servidor esté iniciado "
                             "(servicio «MongoDB») y la dirección de conexión.\n" + salida.splitlines()[-1])
        raise ErrorMongo(salida or f"mongosh terminó con código {r.returncode}")
    return salida


def probar_conexion(uri=None):
    """Devuelve la versión del servidor; lanza ErrorMongo si no hay conexión."""
    uri = uri or leer_uri()
    if "serverSelectionTimeoutMS" not in uri:      # no esperar 30 s si el servidor no responde
        uri += ("&" if "?" in uri else ("?" if uri.rstrip("/").count("/") > 2 else "/?")) + "serverSelectionTimeoutMS=4000"
    return _correr([uri, "--quiet", "--eval", "db.version()"], 20).strip()


_SCRIPT_CATALOGO = """
const r = {};
for (const d of db.adminCommand({ listDatabases: 1, nameOnly: true }).databases) {
  if (["admin", "config", "local"].includes(d.name)) continue;
  const base = db.getSiblingDB(d.name);
  r[d.name] = {};
  for (const info of base.getCollectionInfos({ type: "collection" })) {
    const v = info.options && info.options.validator && info.options.validator.$jsonSchema;
    r[d.name][info.name] = v ? (v.properties || {}) : null;
  }
}
print(JSON.stringify(r));
"""
_TIPOS_BSON = {"string": "TEXTO", "number": "NUMERO", "double": "NUMERO", "int": "NUMERO", "long": "NUMERO",
               "decimal": "NUMERO", "bool": "BOOLEANO", "date": "FECHA"}


def _campos(propiedades, prefijo=""):
    """Convierte las propiedades de un $jsonSchema en {campo: TIPO_DOCQL} (anidados con punto)."""
    campos = {}
    for nombre, regla in (propiedades or {}).items():
        tipo = regla.get("bsonType") if isinstance(regla, dict) else None
        if isinstance(tipo, list):
            tipo = next((t for t in tipo if t != "null"), None)
        if tipo == "object" and "properties" in regla:
            campos.update(_campos(regla["properties"], f"{prefijo}{nombre}."))
        elif tipo in _TIPOS_BSON:
            campos[f"{prefijo}{nombre}"] = _TIPOS_BSON[tipo]
    return campos


def leer_catalogo(uri=None):
    """Bases y colecciones que ya existen en el servidor, con su esquema.

    Devuelve {base: {coleccion: {campo: TIPO} | None}}; None = colección sin validador (sin esquema).
    El analizador semántico usa este catálogo para aceptar consultas sobre colecciones que no se
    declararon en el programa.
    """
    salida = ejecutar_script(_SCRIPT_CATALOGO, uri, timeout=30)
    datos = json.loads(salida.strip().splitlines()[-1])
    return {base: {col: (None if props is None else _campos(props)) for col, props in cols.items()}
            for base, cols in datos.items()}


def ejecutar_script(script, uri=None, timeout=120):
    """Ejecuta un script de mongosh y devuelve su salida (texto)."""
    uri = uri or leer_uri()
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(script)
        ruta = f.name
    try:
        return _correr([uri, "--quiet", "--file", ruta], timeout)
    finally:
        os.remove(ruta)


def ejecutar(resultado, uri=None):
    """Ejecuta en MongoDB un Resultado de compilar() sin errores."""
    script = resultado.script_mongosh()
    if script is None:
        raise ErrorMongo("El programa tiene errores; corríjalos antes de ejecutarlo en MongoDB.")
    return ejecutar_script(script, uri)
