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
            categoria: { bsonType: "string" },
            stock: { bsonType: "number" }
          }
        }
      }
    }));
  } catch (e) { print("  ERROR de MongoDB: " + e.message); }
}

// línea 6
print("> línea 6: db.productos.insertMany([ ...");
try {
  printjson(db.productos.insertMany([
    { nombre: "Compiladores", precio: 450, categoria: "libros", stock: 3 },
    { nombre: "Autómatas", precio: 380, categoria: "libros", stock: 5 },
    { nombre: "Teclado", precio: 250, categoria: "computo", stock: 10 },
    { nombre: "Mouse", precio: 120, categoria: "computo", stock: 0 },
    { nombre: "Cuaderno", precio: 35.5, categoria: "papeleria", stock: 40 }
  ]));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 14
print("> línea 14: db.productos.aggregate([ ...");
try {
  printjson(db.productos.aggregate([
    { $group: { _id: "$categoria", total: { $sum: "$precio" } } },
    { $project: { _id: 0, categoria: "$_id", total: 1 } },
    { $sort: { total: -1 } }
  ]).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 20
print("> línea 20: db.productos.aggregate([ ...");
try {
  printjson(db.productos.aggregate([
    { $match: { stock: { $gt: 0 } } },
    {
      $group: {
        _id: "$categoria",
        cantidad: { $sum: 1 },
        precio_promedio: { $avg: "$precio" },
        mas_caro: { $max: "$precio" },
        mas_barato: { $min: "$precio" }
      }
    },
    {
      $project: {
        _id: 0,
        categoria: "$_id",
        cantidad: 1,
        precio_promedio: 1,
        mas_caro: 1,
        mas_barato: 1
      }
    },
    { $sort: { cantidad: -1, categoria: 1 } },
    { $limit: 2 }
  ]).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 29
print("> línea 29: db.productos.aggregate([ ...");
try {
  printjson(db.productos.aggregate([
    { $group: { _id: null, productos_registrados: { $sum: 1 }, piezas: { $sum: "$stock" } } },
    { $project: { _id: 0, productos_registrados: 1, piezas: 1 } }
  ]).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }
