# DOCQL — Proyecto final de Lenguajes y Autómatas II

Lenguaje de consultas tipo SQL en español que se **traduce a comandos de MongoDB**.
TecNM · Instituto Tecnológico de Celaya · Agosto–Diciembre 2026.

Equipo: Bautista Rojas Víctor Benjamín · Boyzo Rodríguez Alondra Yaneli ·
Hernández Luna Diego Leonardo · Zarza Rojas Javier.

Video demostrativo: https://youtu.be/1RIZqfzkruw

> **Sobre este repositorio:** contiene el código, los ejemplos, las pruebas, los diagramas y los avances.
> No incluye el ejecutable `DOCQL.exe` (se genera con PyInstaller, ver abajo), ni las fotos del equipo, ni los
> documentos finales que las contienen (memoria, manual de usuario y guía de exposición); esos se
> regeneran con los scripts de `herramientas/` y se entregaron por separado.

## Entrega final — martes 1 de diciembre de 2026

| Archivo | Contenido |
|---|---|
| `Ejecutable/DOCQL.exe` | **Programa listo para usar** (no requiere instalar Python) |
| `Memoria_Proyecto_DOCQL.pdf` / `.docx` | Documento técnico completo (formato de práctica del TecNM) |
| `docs/Manual_Usuario_DOCQL.pdf` | Manual de usuario (lo abre Información → Help) |
| `docql/` | Procesador DOCQL: léxico (AFD), sintáctico, semántico, tabla de símbolos, pila de errores, cuádruplos, generador MongoDB y motor en memoria |
| `docql_ide.py` | Interfaz gráfica: editor, carga de archivos .docql/.txt, pestañas por fase, tabla de símbolos y consola de errores/resultados |
| `docql/mongo.py` | Ejecución en un servidor MongoDB real (botón «MongoDB (F7)» del IDE y opción `--mongo`) |
| `docql_info.py` | Menú Información: portada (logos, docente, fotos del equipo), documento técnico en PDF con descarga y Help |
| `docql.py` | Uso desde la consola de comandos |
| `recursos/` | Logos (TecNM, ITC), ícono y `fotos/` del equipo |
| `iniciar_DOCQL.bat`, `requirements.txt` | Lanzador con Python y dependencias para ver PDF e imágenes |
| `ejemplos/` | 5 programas correctos y 5 con errores de cada fase |
| `tests/` | 54 pruebas automáticas |
| `Avances/` | Avances 1 (19-nov), 2 (24-nov) y 3 (26-nov): memoria, código parcial y guías de exposición |
| `docs/`, `herramientas/` | Diagramas, capturas y scripts que generan la documentación y el ejecutable |

### MongoDB (servidor real)
Para crear la base de datos de verdad se necesita MongoDB Server y mongosh:

```bash
winget install MongoDB.Server
```

```bash
winget install MongoDB.Shell
```

Luego, en el IDE, botón **🍃 MongoDB (F7)** (menú MongoDB → Probar / Configurar conexión), o en consola:

```bash
py docql.py ejemplos/01_tienda.docql --mongo
```

`py herramientas/probar_mongo.py` ejecuta todos los ejemplos contra el servidor y guarda la evidencia en `docs/mongodb/`.

### Fotos del equipo
Coloca las fotos en `recursos/fotos/` con estos nombres: `bautista.jpg`, `boyzo.jpg`, `hernandez.jpg`,
`zarza.jpg` (también .png). Después vuelve a generar el ejecutable (ver abajo) para que las incluya.

## Cómo ejecutarlo

En Windows usa `py` (el comando `python` abre la Microsoft Store).

Doble clic en `Ejecutable/DOCQL.exe`, o con Python:

```bash
py -m pip install -r requirements.txt
```

```bash
py docql_ide.py
```

F5 traduce; F6 traduce y ejecuta en el motor en memoria (no necesita MongoDB).

```bash
py docql.py ejemplos/01_tienda.docql --todo
```

```bash
py docql.py --traza SELECCIONAR selecto 12.5
```

```bash
py -m unittest -v
```

Para ejecutar contra un MongoDB real:

```bash
py docql.py ejemplos/01_tienda.docql --script tienda.js
```

```bash
mongosh tienda.js
```

## Arquitectura

```
.docql → Léxico (AFD de 209 estados, carácter por carácter)
       → Sintáctico (descendente recursivo LL(1), árbol de derivación + AST, modo pánico)
       → Semántico (tabla de símbolos por ámbitos)
       → Código intermedio (cuádruplos)
       → Generador MongoDB  /  Motor en memoria
         (todas las fases apilan sus errores en la pila de errores)
```

Las palabras reservadas se reconocen **por estados del autómata** (un árbol de prefijos de
190 estados, q19–q208), no comparando el lexema con una lista.

## Regenerar la documentación

```bash
py herramientas/generar_diagramas.py
```

```bash
node herramientas/render.mjs
```

(requiere `npm install @hpcc-js/wasm-graphviz @resvg/resvg-js railroad-diagrams`)

```bash
py -3.11 herramientas/cronograma.py
```

```bash
py herramientas/capturas_ide.py
```

```bash
py herramientas/generar_documento.py --etapa 2
```

`--etapa`: 2 = Avance 1 (19-nov), 3 = Avance 2 (24-nov), 4 = Avance 3 (26-nov), 6 = documento final (1-dic, valor por defecto). Los avances se guardan en `Avances/`. El cronograma, la bitácora y las
incidencias de cada etapa están en `herramientas/plan.py`. El código parcial de cada avance se arma con
`py herramientas/generar_codigo_avances.py`.

```bash
powershell -ExecutionPolicy Bypass -File herramientas/exportar_pdf.ps1 -docx "%CD%\Memoria_Proyecto_DOCQL.docx" -pdf "%CD%\Memoria_Proyecto_DOCQL.pdf"
```

Manual de usuario y ejecutable:

```bash
py herramientas/generar_manual.py
```

```bash
py -m PyInstaller DOCQL.spec --noconfirm --distpath Ejecutable
```
