// Script generado por DOCQL. Ejecutar con: mongosh <archivo>.js
// Cada sentencia se ejecuta aunque otra falle; el resultado se imprime en la consola.
print("Servidor MongoDB " + db.version());

// línea 2
print("> línea 2: use tienda");
db = db.getSiblingDB("tienda");
print("  base de datos activa: tienda");

// línea 4
print("> línea 4: db.createCollection(\"productos\", { ...");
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
            categoria: { bsonType: "string" }
          }
        }
      }
    }));
  } catch (e) { print("  ERROR de MongoDB: " + e.message); }
}

// línea 10
print("> línea 10: db.productos.insertOne({ nombre: \"Compiladores\", precio: 450, categoria: \"libros\" })");
try {
  printjson(db.productos.insertOne({ nombre: "Compiladores", precio: 450, categoria: "libros" }));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 12
print("> línea 12: db.productos.find( ...");
try {
  printjson(db.productos.find(
    { $and: [ { precio: { $gte: 100 } }, { categoria: "libros" } ] },
    { nombre: 1, precio: 1, _id: 0 }
  ).sort({ precio: -1 }).limit(5).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }
