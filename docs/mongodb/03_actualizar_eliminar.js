// Script generado por DOCQL. Ejecutar con: mongosh <archivo>.js
// Cada sentencia se ejecuta aunque otra falle; el resultado se imprime en la consola.
print("Servidor MongoDB " + db.version());

// línea 2
print("> línea 2: use tienda");
db = db.getSiblingDB("tienda");
print("  base de datos activa: tienda");

// línea 3
print("> línea 3: db.createCollection(\"productos\", { ...");
if (db.getCollectionNames().includes("productos")) {
  print("  la colección " + "productos" + " ya existe; se conserva");
} else {
  try {
    printjson(db.createCollection("productos", {
      validator: {
        $jsonSchema: {
          bsonType: "object",
          properties: {
            nombre: { bsonType: "string" },
            precio: { bsonType: "number" },
            categoria: { bsonType: "string" },
            activo: { bsonType: "bool" }
          }
        }
      }
    }));
  } catch (e) { print("  ERROR de MongoDB: " + e.message); }
}

// línea 5
print("> línea 5: db.productos.insertMany([ ...");
try {
  printjson(db.productos.insertMany([
    { nombre: "Compiladores", precio: 300, categoria: "libros", activo: true },
    { nombre: "Redes", precio: 280, categoria: "libros", activo: true },
    { nombre: "Lápiz", precio: 5, categoria: "papeleria", activo: true },
    { nombre: "Calculadora", precio: 8, categoria: "descontinuado", activo: false }
  ]));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 11
print("> línea 11: db.productos.updateMany( ...");
try {
  printjson(db.productos.updateMany(
    { $and: [ { precio: { $gte: 250, $lte: 350 } }, { $nor: [ { categoria: "ofertas" } ] } ] },
    { $set: { precio: 300, categoria: "ofertas" } }
  ));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 15
print("> línea 15: db.productos.updateMany( ...");
try {
  printjson(db.productos.updateMany(
    { categoria: { $in: [ "descontinuado", "agotado" ] } },
    { $set: { activo: false } }
  ));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 18
print("> línea 18: db.productos.deleteMany( ...");
try {
  printjson(db.productos.deleteMany(
    { $or: [ { precio: { $lt: 10 } }, { categoria: "descontinuado" } ] }
  ));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 21
print("> línea 21: db.productos.updateMany({}, { $set: { activo: true } })");
try {
  printjson(db.productos.updateMany({}, { $set: { activo: true } }));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 23
print("> línea 23: db.productos.find().sort({ nombre: 1 })");
try {
  printjson(db.productos.find().sort({ nombre: 1 }).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }
