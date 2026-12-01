// Script generado por DOCQL. Ejecutar con: mongosh <archivo>.js
// Cada sentencia se ejecuta aunque otra falle; el resultado se imprime en la consola.
print("Servidor MongoDB " + db.version());

// línea 2
print("> línea 2: use monitoreo");
db = db.getSiblingDB("monitoreo");
print("  base de datos activa: monitoreo");

// línea 4
print("> línea 4: db.createCollection(\"logs\")");
if (db.getCollectionNames().includes("logs")) {
  print("  la colección " + "logs" + " ya existe; se conserva");
} else {
  try {
    printjson(db.createCollection("logs"));
  } catch (e) { print("  ERROR de MongoDB: " + e.message); }
}

// línea 6
print("> línea 6: db.logs.insertOne({ nivel: \"ERROR\", modulo: \"pagos\", codigo: 500 })");
try {
  printjson(db.logs.insertOne({ nivel: "ERROR", modulo: "pagos", codigo: 500 }));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 9
print("> línea 9: db.eventos.insertOne({ tipo: \"login\", usuario: \"ana\", exito: true })");
try {
  printjson(db.eventos.insertOne({ tipo: "login", usuario: "ana", exito: true }));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 11
print("> línea 11: db.logs.find({ codigo: { $gte: 500 } }, { nivel: 1, modulo: 1, _id: 0 })");
try {
  printjson(db.logs.find({ codigo: { $gte: 500 } }, { nivel: 1, modulo: 1, _id: 0 }).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 13
print("> línea 13: db.eventos.find({ $and: [ { exito: true }, { usuario: { $exists: true } } ] })");
try {
  printjson(db.eventos.find({ $and: [ { exito: true }, { usuario: { $exists: true } } ] }).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }
