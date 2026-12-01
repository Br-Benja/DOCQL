// Script generado por DOCQL. Ejecutar con: mongosh <archivo>.js
// Cada sentencia se ejecuta aunque otra falle; el resultado se imprime en la consola.
print("Servidor MongoDB " + db.version());

// línea 2
print("> línea 2: use celaya");
db = db.getSiblingDB("celaya");
print("  base de datos activa: celaya");

// línea 4
print("> línea 4: db.createCollection(\"clientes\", { ...");
if (db.getCollectionNames().includes("clientes")) {
  print("  la colección " + "clientes" + " ya existe; se conserva");
} else {
  try {
    printjson(db.createCollection("clientes", {
      validator: {
        $jsonSchema: {
          bsonType: "object",
          properties: {
            nombre: { bsonType: "string" },
            ciudad: { bsonType: "string" },
            edad: { bsonType: "number" },
            alta: { bsonType: "date" },
            direccion: {
              bsonType: "object",
              properties: { calle: { bsonType: "string" }, cp: { bsonType: "number" } }
            }
          }
        }
      }
    }));
  } catch (e) { print("  ERROR de MongoDB: " + e.message); }
}

// línea 13
print("> línea 13: db.clientes.insertMany([ ...");
try {
  printjson(db.clientes.insertMany([
    {
      nombre: "Ana López",
      ciudad: "Celaya",
      edad: 21,
      alta: ISODate("2026-08-20"),
      direccion: { calle: "Av. Tecnológico", cp: 38010 }
    },
    { nombre: "Andrés Ruiz", ciudad: "León", edad: 34, alta: ISODate("2025-12-01") },
    { nombre: "Beatriz Soto", ciudad: "Querétaro", edad: 28, alta: ISODate("2026-01-15") }
  ]));
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 20
print("> línea 20: db.clientes.find( ...");
try {
  printjson(db.clientes.find(
    { $and: [ { nombre: { $regex: "^An" } }, { ciudad: { $in: [ "Celaya", "León" ] } } ] },
    { nombre: 1, _id: 0 }
  ).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 24
print("> línea 24: db.clientes.find( ...");
try {
  printjson(db.clientes.find(
    {
      $or: [
        { alta: { $gte: ISODate("2026-01-01") } },
        { "direccion.calle": { $exists: true } }
      ]
    },
    { nombre: 1, "direccion.cp": 1, _id: 0 }
  ).sort({ nombre: 1 }).limit(10).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }

// línea 29
print("> línea 29: db.clientes.aggregate([ ...");
try {
  printjson(db.clientes.aggregate([
    { $group: { _id: "$ciudad", total: { $sum: 1 }, edad_promedio: { $avg: "$edad" } } },
    { $project: { _id: 0, ciudad: "$_id", total: 1, edad_promedio: 1 } }
  ]).toArray());
} catch (e) { print("  ERROR de MongoDB: " + e.message); }
