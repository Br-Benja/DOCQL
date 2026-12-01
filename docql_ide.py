"""Entorno gráfico (IDE) de DOCQL hecho con tkinter.

    py docql_ide.py [archivo.docql]

F5  analiza y traduce el programa a comandos MongoDB.
F6  además ejecuta los cuádruplos en el motor en memoria y muestra los resultados.
F7  ejecuta el programa en un servidor MongoDB real (crea la base, las colecciones y los documentos).

Ventana principal
    Menú Archivo   nuevo, abrir/cargar archivos .docql o .txt, guardar, ejemplos, exportar .js
    Editor         el programa se puede modificar directamente (resaltado de sintaxis)
    Pestañas       Traducción, Tokens, Derivación, AST, Símbolos, Cuádruplos, Pila de errores,
                   Resultados y AFD
    Consola        parte inferior: errores del análisis o resultado de las consultas
    Información    lista desplegable: Portada del proyecto, Documento técnico (PDF) y Help
Doble clic en un error de la pila para ir a su línea.
"""

import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, font, messagebox, simpledialog, ttk

from docql import compilar
from docql import automata as afd
from docql.errores import CATALOGO
from docql.lexico import AnalizadorLexico
from docql.errores import PilaErrores
from docql.motor import MotorMemoria
from docql.nodos import estructura
from docql.tokens import FUNCION_PALABRA
from docql import mongo
import docql_info as info

CARPETA = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
CARPETA_EJEMPLOS = os.path.join(CARPETA, "ejemplos")
TIPOS_ARCHIVO = [("Programas DOCQL y texto", "*.docql *.dql *.txt"), ("Programas DOCQL", "*.docql *.dql"),
                 ("Archivos de texto", "*.txt"), ("Todos los archivos", "*.*")]
CONSOLA = {"fondo": "#1E1E1E", "texto": "#D4D4D4", "prompt": "#4FC1FF", "error": "#F48771",
           "aviso": "#DCDCAA", "ok": "#89D185", "titulo": "#C586C0", "dim": "#858585"}

AZUL = "#1F3864"
AZUL_CLARO = "#D9E2F3"
COLORES = {
    "PALABRA_RESERVADA": "#0B5CAD",
    "CADENA": "#2E7D32",
    "NUMERO": "#B35900",
    "OP_RELACIONAL": "#C2185B",
    "comentario": "#8A8A8A",
    "error": "#FFD7D7",
}

PLANTILLA = """-- Escribe aquí tus sentencias DOCQL y presiona F5 (traducir) o F6 (traducir y ejecutar)
USAR tienda;

CREAR COLECCION productos (nombre TEXTO, precio NUMERO, categoria TEXTO);

INSERTAR EN productos VALORES
  { nombre: "Compiladores", precio: 450, categoria: "libros" },
  { nombre: "Autómatas", precio: 380, categoria: "libros" },
  { nombre: "Mouse", precio: 120, categoria: "computo" };

SELECCIONAR nombre, precio
DE productos
DONDE precio >= 100 Y categoria = "libros"
ORDENAR POR precio DESC
LIMITE 5;
"""


class DocqlIDE(tk.Tk):
    def __init__(self, archivo=None):
        super().__init__()
        self.archivo = None
        self.resultado = None
        self._pendiente = None
        self.geometry("1500x900")
        try:
            self.iconbitmap(os.path.join(CARPETA, "recursos", "docql.ico"))
        except tk.TclError:
            pass
        self.minsize(960, 560)
        self.configure(bg="white")
        self.fuente_codigo = font.Font(family="Consolas", size=11)
        self.fuente_ui = font.Font(family="Segoe UI", size=10)
        self._estilos()
        self._menu()
        self._barra()
        self._paneles()
        self.estado = tk.Label(self, text="Listo", anchor="w", bg=AZUL, fg="white",
                               font=("Segoe UI", 10), padx=10, pady=3)
        self.estado.pack(fill="x", side="bottom")

        if archivo:
            self._cargar(archivo)
        else:
            self._poner_texto(PLANTILLA)
            self._titulo()
        self.bind("<F5>", lambda e: self.traducir())
        self.bind("<F6>", lambda e: self.traducir(ejecutar=True))
        self.bind("<Control-s>", lambda e: self.guardar())
        self.bind("<Control-o>", lambda e: self.abrir())
        self.bind("<Control-n>", lambda e: self.nuevo())
        self.bind("<F1>", lambda e: info.manual_usuario(self))
        self.bind("<F7>", lambda e: self.ejecutar_mongo())
        self._consola_bienvenida()

    # ================================================================ interfaz
    def _estilos(self):
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("TNotebook", background="white", borderwidth=0)
        st.configure("TNotebook.Tab", padding=(8, 4), font=("Segoe UI", 10))
        st.map("TNotebook.Tab", background=[("selected", AZUL)], foreground=[("selected", "white")])
        st.configure("Treeview", font=("Consolas", 10), rowheight=22)
        st.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"),
                     background=AZUL, foreground="white")
        st.map("Treeview.Heading", background=[("active", "#2F5597")])
        st.configure("Barra.TButton", font=("Segoe UI", 10), padding=(10, 4))
        st.configure("Accion.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 4),
                     background=AZUL, foreground="white")
        st.map("Accion.TButton", background=[("active", "#2F5597")])
        st.configure("Mongo.TButton", font=("Segoe UI", 10, "bold"), padding=(10, 4),
                     background="#00684A", foreground="white")
        st.map("Mongo.TButton", background=[("active", "#00513A")])
        st.configure("Info.TMenubutton", font=("Segoe UI", 10, "bold"), padding=(12, 4),
                     background="#BF9000", foreground="white", arrowcolor="white")
        st.map("Info.TMenubutton", background=[("active", "#9C7600")])

    def _menu(self):
        barra = tk.Menu(self)
        archivo = tk.Menu(barra, tearoff=False)
        archivo.add_command(label="Nuevo", accelerator="Ctrl+N", command=self.nuevo)
        archivo.add_command(label="Abrir archivo (.docql / .txt)...", accelerator="Ctrl+O", command=self.abrir)
        archivo.add_command(label="Cargar archivo de texto y analizar...", command=self.cargar_y_analizar)
        archivo.add_command(label="Guardar", accelerator="Ctrl+S", command=self.guardar)
        archivo.add_command(label="Guardar como...", command=self.guardar_como)
        ejemplos = tk.Menu(archivo, tearoff=False)
        for raiz, _, nombres in sorted(os.walk(CARPETA_EJEMPLOS)):
            for n in sorted(nombres):
                if n.endswith(".docql"):
                    ruta = os.path.join(raiz, n)
                    etiqueta = os.path.relpath(ruta, CARPETA_EJEMPLOS)
                    ejemplos.add_command(label=etiqueta, command=lambda r=ruta: self._cargar(r))
        archivo.add_cascade(label="Ejemplos", menu=ejemplos)
        archivo.add_separator()
        archivo.add_command(label="Exportar script para mongosh...", command=self.exportar)
        archivo.add_separator()
        archivo.add_command(label="Salir", command=self.destroy)
        barra.add_cascade(label="Archivo", menu=archivo)

        ejecutar = tk.Menu(barra, tearoff=False)
        ejecutar.add_command(label="Analizar y traducir", accelerator="F5", command=self.traducir)
        ejecutar.add_command(label="Traducir y ejecutar en memoria", accelerator="F6",
                             command=lambda: self.traducir(ejecutar=True))
        barra.add_cascade(label="Ejecutar", menu=ejecutar)

        menu_mongo = tk.Menu(barra, tearoff=False)
        menu_mongo.add_command(label="Ejecutar en MongoDB (servidor real)", accelerator="F7",
                               command=self.ejecutar_mongo)
        menu_mongo.add_command(label="Probar conexión", command=self.probar_mongo)
        menu_mongo.add_command(label="Configurar conexión...", command=self.configurar_mongo)
        barra.add_cascade(label="MongoDB", menu=menu_mongo)

        ver = tk.Menu(barra, tearoff=False)
        ver.add_command(label="Tabla de símbolos", command=self.ver_simbolos)
        ver.add_command(label="Pila de errores", command=lambda: self.tabs.select(6))
        ver.add_command(label="Limpiar consola", command=self.limpiar_consola)
        ver.add_separator()
        ver.add_command(label="Palabras reservadas", command=self._ayuda_palabras)
        ver.add_command(label="Catálogo de errores", command=self._ayuda_errores)
        barra.add_cascade(label="Ver", menu=ver)

        barra.add_cascade(label="Información", menu=self._menu_informacion(barra))
        self.config(menu=barra)

    def _menu_informacion(self, padre):
        """Lista desplegable con las tres opciones de información."""
        m = tk.Menu(padre, tearoff=False, font=("Segoe UI", 10))
        m.add_command(label="🎓  Portada del proyecto", command=lambda: info.Portada(self))
        m.add_command(label="📄  Documento técnico (PDF)", command=lambda: info.documento_tecnico(self))
        m.add_command(label="❓  Help — Manual de usuario", accelerator="F1", command=lambda: info.manual_usuario(self))
        return m

    def _barra(self):
        f = tk.Frame(self, bg="white", padx=8, pady=6)
        f.pack(fill="x")
        tk.Label(f, text="DOCQL", font=("Segoe UI", 15, "bold"), fg=AZUL, bg="white").pack(side="left")
        tk.Label(f, text="  lenguaje de consultas en español  →  MongoDB", font=("Segoe UI", 10),
                 fg="#555", bg="white").pack(side="left")
        boton_info = ttk.Menubutton(f, text="ⓘ  Información  ▾", style="Info.TMenubutton")
        boton_info["menu"] = self._menu_informacion(boton_info)
        boton_info.pack(side="right", padx=(10, 3))
        ttk.Button(f, text="Tabla de símbolos", style="Barra.TButton",
                   command=self.ver_simbolos).pack(side="right", padx=3)
        ttk.Button(f, text="Exportar .js", style="Barra.TButton",
                   command=self.exportar).pack(side="right", padx=3)
        ttk.Button(f, text="🍃 MongoDB (F7)", style="Mongo.TButton",
                   command=self.ejecutar_mongo).pack(side="right", padx=3)
        ttk.Button(f, text="▶▶ Traducir y ejecutar (F6)", style="Barra.TButton",
                   command=lambda: self.traducir(ejecutar=True)).pack(side="right", padx=3)
        ttk.Button(f, text="▶ Traducir (F5)", style="Accion.TButton",
                   command=self.traducir).pack(side="right", padx=3)
        ttk.Button(f, text="Guardar", style="Barra.TButton", command=self.guardar).pack(side="right", padx=3)
        ttk.Button(f, text="Abrir", style="Barra.TButton", command=self.abrir).pack(side="right", padx=3)

    def _paneles(self):
        vertical = ttk.PanedWindow(self, orient="vertical")
        vertical.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        panel = ttk.PanedWindow(vertical, orient="horizontal")
        vertical.add(panel, weight=4)
        vertical.add(self._crear_consola(vertical), weight=2)

        # ----- editor con números de línea
        izq = tk.Frame(panel, bg="white")
        tk.Label(izq, text="Programa fuente (.docql)", font=("Segoe UI", 10, "bold"),
                 bg=AZUL, fg="white", anchor="w", padx=8).pack(fill="x")
        cont = tk.Frame(izq)
        cont.pack(fill="both", expand=True)
        self.lineas = tk.Text(cont, width=4, font=self.fuente_codigo, bg="#F2F2F2", fg="#888",
                              state="disabled", relief="flat", padx=4, takefocus=0)
        self.lineas.pack(side="left", fill="y")
        self.editor = tk.Text(cont, font=self.fuente_codigo, undo=True, wrap="none", relief="flat",
                              padx=6, insertbackground="black")
        scroll = ttk.Scrollbar(cont, command=self._scroll_ambos)
        self.editor.configure(yscrollcommand=lambda *a: (scroll.set(*a), self._sincronizar_lineas()))
        scroll.pack(side="right", fill="y")
        self.editor.pack(side="left", fill="both", expand=True)
        for tipo, color in COLORES.items():
            if tipo == "error":
                self.editor.tag_configure(tipo, background=color)
            else:
                self.editor.tag_configure(tipo, foreground=color)
        self.editor.tag_configure("PALABRA_RESERVADA", font=("Consolas", 11, "bold"))
        self.editor.bind("<<Modified>>", self._modificado)
        panel.add(izq, weight=2)

        # ----- pestañas de resultados
        der = tk.Frame(panel, bg="white")
        self.tabs = ttk.Notebook(der)
        self.tabs.pack(fill="both", expand=True)
        panel.add(der, weight=3)

        self.txt_traduccion = self._pestana_texto("Traducción")
        self.tv_tokens = self._pestana_tabla(
            "Tokens", [("#", 40), ("Lexema", 140), ("Token", 150), ("Categoría", 150),
                       ("Línea", 50), ("Col", 45), ("Estado AFD", 130), ("ID TS", 60)])
        self.tv_derivacion = self._pestana_arbol("Derivación")
        self.tv_ast = self._pestana_arbol("AST")
        self.tv_simbolos = self._pestana_tabla(
            "Símbolos", [("ID", 45), ("Nombre", 130), ("Categoría", 130), ("Tipo / token", 120),
                         ("Ámbito / rol", 120), ("Línea(s)", 90), ("Información adicional", 220)])
        self.tv_cuadruplos = self._pestana_tabla(
            "Cuádruplos", [("#", 40), ("Operador", 100), ("Arg 1", 140),
                                  ("Arg 2", 200), ("Resultado", 100)])
        self.tv_pila = self._pestana_tabla(
            "Pila de errores", [("Posición", 90), ("Código", 75), ("Fase", 110),
                                ("Línea:Col", 90), ("Mensaje", 520)])
        self.tv_pila.bind("<Double-1>", self._ir_a_error)
        self.tv_pila.tag_configure("advertencia", background="#FFF4CE")
        self.tv_pila.tag_configure("error", background="#FDE2E2")
        self.txt_resultados = self._pestana_texto("Resultados")
        self._pestana_automata()

    def _crear_consola(self, padre):
        f = tk.Frame(padre, bg=CONSOLA["fondo"])
        cab = tk.Frame(f, bg="#333333")
        cab.pack(fill="x")
        tk.Label(cab, text="  CONSOLA  —  errores del análisis y resultado de las consultas", bg="#333333",
                 fg="white", font=("Segoe UI", 9, "bold"), pady=3).pack(side="left")
        tk.Button(cab, text="Limpiar", command=self.limpiar_consola, bg="#444", fg="white", relief="flat",
                  font=("Segoe UI", 9), padx=10, activebackground="#555").pack(side="right", padx=4, pady=2)
        self.consola = tk.Text(f, bg=CONSOLA["fondo"], fg=CONSOLA["texto"], insertbackground="white",
                               font=("Consolas", 10), relief="flat", padx=10, pady=6, height=11, wrap="none")
        sy = ttk.Scrollbar(f, command=self.consola.yview)
        self.consola.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        self.consola.pack(fill="both", expand=True)
        for tag, color in CONSOLA.items():
            if tag != "fondo":
                self.consola.tag_configure(tag, foreground=color)
        self.consola.tag_configure("negrita", font=("Consolas", 10, "bold"))
        self.consola.configure(state="disabled")
        return f

    # ---------------------------------------------------------------- consola
    def escribir(self, texto, *tags):
        self.consola.configure(state="normal")
        self.consola.insert("end", texto, tags)
        self.consola.configure(state="disabled")
        self.consola.see("end")

    def limpiar_consola(self):
        self.consola.configure(state="normal")
        self.consola.delete("1.0", "end")
        self.consola.configure(state="disabled")

    def _consola_bienvenida(self):
        self.escribir("DOCQL 1.0 — lenguaje de consultas en español traducido a MongoDB\n", "titulo", "negrita")
        self.escribir("F5 analizar y traducir · F6 ejecutar en memoria · F7 ejecutar en MongoDB · F1 manual · "
                      "menú Archivo para abrir o cargar un archivo de texto\n\n", "dim")

    def _consola_resultado(self, r, ejecutar):
        nombre = os.path.basename(self.archivo) if self.archivo else "programa sin título"
        accion = "ejecutar" if ejecutar else "analizar"
        self.escribir(f"[{time.strftime('%H:%M:%S')}] ", "dim")
        self.escribir(f"docql> {accion} {nombre}\n", "prompt", "negrita")
        self.escribir(f"  léxico: {r.fases.get('Léxica', 0)} errores · {len(r.tokens) - 1} tokens   |   "
                      f"sintáctico: {r.fases.get('Sintáctica', 0)} errores · {len(r.sentencias)} sentencias   |   "
                      f"semántico: {r.fases.get('Semántica', 0)} errores\n", "dim")
        if not r.ok:
            self.escribir(f"  ✘ Se encontraron {r.num_errores} error(es); no se generó código:\n", "error", "negrita")
            for e in r.errores:
                self.escribir(f"    {e}\n", "aviso" if e.es_advertencia else "error")
            self.escribir("  (doble clic en la pestaña «Pila de errores» para ir a la línea)\n\n", "dim")
            return
        for e in r.errores:
            self.escribir(f"    {e}\n", "aviso")
        if not ejecutar:
            self.escribir(f"  ✔ Programa válido. Sentencias traducidas: {len(r.comandos)}\n", "ok", "negrita")
            for _, linea, comando in r.comandos:
                self.escribir(f"  línea {linea}: ", "dim")
                self.escribir(comando.replace("\n", "\n           ") + "\n")
            self.escribir("  (F6 para ejecutar las consultas y ver sus resultados)\n\n", "dim")
            return
        self.escribir("  ✔ Resultado de las consultas (motor en memoria):\n", "ok", "negrita")
        comandos = {i: c for i, _, c in r.comandos}
        for i, linea, salida in MotorMemoria().ejecutar(r.cuadruplos):
            primera = comandos.get(i, "").split("\n")[0]
            self.escribir(f"  > línea {linea}: ", "prompt")
            self.escribir(primera + (" ..." if "\n" in comandos.get(i, "") else "") + "\n", "dim")
            self.escribir("    " + salida.replace("\n", "\n    ") + "\n", "ok" if "documento" in salida else "")
        self.escribir("\n")

    # ---------------------------------------------------------------- MongoDB real
    def ejecutar_mongo(self):
        """Ejecuta el programa en el servidor MongoDB configurado (en segundo plano).

        1. Lee del servidor las bases y colecciones que ya existen (con su esquema).
        2. Analiza el programa con ese catálogo: así se pueden consultar colecciones creadas antes,
           sin volver a escribir CREAR COLECCION.
        3. Ejecuta el script con mongosh y muestra lo que regresa MongoDB en la consola y en la
           pestaña Resultados.
        """
        texto = self.editor.get("1.0", "end-1c")
        uri = mongo.leer_uri()
        self.escribir(f"[{time.strftime('%H:%M:%S')}] ", "dim")
        self.escribir(f"docql> ejecutar en MongoDB ({uri})\n", "prompt", "negrita")
        self.estado.config(text=f"Ejecutando en MongoDB ({uri})...")

        def trabajo():
            try:
                catalogo = mongo.leer_catalogo(uri)
            except mongo.ErrorMongo as e:
                cola.put((str(e), False, None))
                return
            r = compilar(texto, catalogo)
            if not r.ok:
                cola.put(("El programa tiene errores; no se envió nada a MongoDB.", False, r))
                return
            try:
                cola.put((mongo.ejecutar(r, uri), True, r))
            except mongo.ErrorMongo as e:
                cola.put((str(e), False, r))

        cola = queue.Queue()
        threading.Thread(target=trabajo, daemon=True).start()
        self._esperar(cola, lambda res: self._mostrar_salida_mongo(*res, uri))

    def _esperar(self, cola, al_terminar):
        """Revisa (desde la ventana) si el trabajo en segundo plano ya dejó su resultado."""
        try:
            resultado = cola.get_nowait()
        except queue.Empty:
            self.after(100, lambda: self._esperar(cola, al_terminar))
            return
        al_terminar(resultado)

    def _mostrar_salida_mongo(self, salida, ok, r, uri):
        if r is not None:
            self.traducir(resultado=r, consola=False)     # tokens, árboles, símbolos (con el catálogo), etc.
        t = self.txt_resultados
        t.delete("1.0", "end")
        if not ok:
            if r is not None and not r.ok:
                for e in r.errores:
                    self.escribir(f"    {e}\n", "aviso" if e.es_advertencia else "error")
            self.escribir("  ✘ " + salida.replace("\n", "\n    ") + "\n\n", "error")
            t.insert("end", "No se ejecutó en MongoDB:\n" + salida + "\n", ("error",))
            self.estado.config(text="No se pudo ejecutar en MongoDB")
            return
        t.insert("end", f"RESULTADO OBTENIDO DEL SERVIDOR MONGODB  ({uri})\n\n", ("titulo",))
        for linea in salida.splitlines():
            if linea.startswith("Servidor MongoDB"):
                self.escribir("  " + linea + "\n", "titulo")
                t.insert("end", linea + "\n\n", ("titulo",))
            elif linea.startswith("> línea"):
                self.escribir("  " + linea + "\n", "prompt")
                t.insert("end", "\n" + linea + "\n", ("titulo",))
            elif "ERROR" in linea:
                self.escribir("  " + linea + "\n", "error")
                t.insert("end", linea + "\n", ("error",))
            else:
                self.escribir("  " + linea + "\n", "ok")
                t.insert("end", linea + "\n")
        self.escribir("  ✔ Ejecutado en el servidor MongoDB (el resultado también está en la pestaña "
                      "Resultados).\n\n", "ok", "negrita")
        self.tabs.select(7)
        self.estado.config(text="Programa ejecutado en MongoDB — resultado en la pestaña Resultados y en la consola")

    def probar_mongo(self):
        uri = mongo.leer_uri()
        self.escribir(f"docql> probar conexión con {uri}\n", "prompt")

        def trabajo():
            try:
                version = mongo.probar_conexion(uri)
                cola.put((f"  ✔ Conectado a MongoDB {version} (mongosh: {mongo.buscar_mongosh()})\n\n", "ok"))
            except mongo.ErrorMongo as e:
                cola.put(("  ✘ " + str(e) + "\n\n", "error"))

        cola = queue.Queue()
        threading.Thread(target=trabajo, daemon=True).start()
        self._esperar(cola, lambda res: self.escribir(*res))

    def configurar_mongo(self):
        uri = simpledialog.askstring("Conexión a MongoDB", "Dirección del servidor (URI):",
                                     initialvalue=mongo.leer_uri(), parent=self)
        if uri:
            mongo.guardar_uri(uri.strip())
            self.escribir(f"docql> conexión configurada: {uri.strip()}\n", "prompt")

    def ver_simbolos(self):
        if self.resultado is None:
            self.traducir()
        self.tabs.select(4)

    def _pestana_texto(self, titulo):
        f = tk.Frame(self.tabs, bg="white")
        t = tk.Text(f, font=self.fuente_codigo, wrap="none", relief="flat", padx=8, pady=6)
        sy = ttk.Scrollbar(f, command=t.yview)
        sx = ttk.Scrollbar(f, orient="horizontal", command=t.xview)
        t.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        t.pack(fill="both", expand=True)
        t.tag_configure("titulo", foreground=AZUL, font=("Consolas", 11, "bold"))
        t.tag_configure("error", foreground="#B00020")
        t.tag_configure("aviso", foreground="#8A6100")
        t.tag_configure("ok", foreground="#2E7D32", font=("Consolas", 11, "bold"))
        self.tabs.add(f, text=titulo)
        return t

    def _pestana_tabla(self, titulo, columnas):
        f = tk.Frame(self.tabs, bg="white")
        tv = ttk.Treeview(f, columns=[c for c, _ in columnas], show="headings")
        for c, ancho in columnas:
            tv.heading(c, text=c)
            tv.column(c, width=ancho, anchor="w", stretch=c == columnas[-1][0])
        sy = ttk.Scrollbar(f, command=tv.yview)
        tv.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        tv.pack(fill="both", expand=True)
        tv.tag_configure("par", background="#F5F8FC")
        self.tabs.add(f, text=titulo)
        return tv

    def _pestana_arbol(self, titulo):
        f = tk.Frame(self.tabs, bg="white")
        tv = ttk.Treeview(f, show="tree")
        sy = ttk.Scrollbar(f, command=tv.yview)
        tv.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        tv.pack(fill="both", expand=True)
        tv.tag_configure("nt", foreground=AZUL)
        tv.tag_configure("t", foreground="#B35900")
        tv.tag_configure("err", foreground="#B00020")
        self.tabs.add(f, text=titulo)
        return tv

    def _pestana_automata(self):
        f = tk.Frame(self.tabs, bg="white", padx=8, pady=8)
        arriba = tk.Frame(f, bg="white")
        arriba.pack(fill="x")
        tk.Label(arriba, text="Lexema:", font=("Segoe UI", 10, "bold"), bg="white").pack(side="left")
        self.ent_lexema = ttk.Entry(arriba, font=("Consolas", 12), width=28)
        self.ent_lexema.pack(side="left", padx=6)
        self.ent_lexema.insert(0, "SELECCIONAR")
        self.ent_lexema.bind("<Return>", lambda e: self._trazar())
        ttk.Button(arriba, text="Recorrer AFD", style="Accion.TButton",
                   command=self._trazar).pack(side="left")
        self.lbl_traza = tk.Label(f, text="", font=("Segoe UI", 11, "bold"), bg="white", anchor="w")
        self.lbl_traza.pack(fill="x", pady=(8, 4))
        self.tv_traza = ttk.Treeview(f, columns=("Paso", "Estado", "Carácter", "Clase", "Siguiente"),
                                     show="headings", height=12)
        for c, a in (("Paso", 50), ("Estado", 140), ("Carácter", 80), ("Clase", 110), ("Siguiente", 140)):
            self.tv_traza.heading(c, text=c)
            self.tv_traza.column(c, width=a, anchor="w")
        self.tv_traza.pack(fill="x")
        tk.Label(f, text=f"Tabla de transiciones δ de los estados generales "
                         f"(Q = {afd.total_estados()} estados: {len(afd.ESTADOS)} generales + "
                         f"{len(afd.PREFIJOS)} del autómata de palabras reservadas)",
                 font=("Segoe UI", 10, "bold"), bg="white", fg=AZUL, anchor="w").pack(fill="x", pady=(10, 2))
        cols = ["Estado"] + afd.CLASES + ["Acepta"]
        tv = ttk.Treeview(f, columns=cols, show="headings", height=19)
        for c in cols:
            tv.heading(c, text=c)
            tv.column(c, width=58 if c not in ("Estado", "Acepta") else 110, anchor="center")
        for i, (q, fila) in enumerate(zip(afd.ESTADOS, afd.tabla_transiciones())):
            acepta = afd.ACEPTACION.get(q, "—") if q in afd.ACEPTACION else "—"
            acepta = "(ignora)" if acepta is None else acepta
            tv.insert("", "end", values=[q] + fila + [acepta], tags=("par",) if i % 2 else ())
        tv.tag_configure("par", background="#F5F8FC")
        tv.pack(fill="both", expand=True)
        self.tabs.add(f, text="AFD")
        self._trazar()

    # ================================================================ editor
    def _scroll_ambos(self, *args):
        self.editor.yview(*args)
        self.lineas.yview(*args)

    def _sincronizar_lineas(self):
        self.lineas.yview_moveto(self.editor.yview()[0])

    def _actualizar_lineas(self):
        n = int(self.editor.index("end-1c").split(".")[0])
        self.lineas.configure(state="normal")
        self.lineas.delete("1.0", "end")
        self.lineas.insert("1.0", "\n".join(str(i) for i in range(1, n + 1)))
        self.lineas.configure(state="disabled")
        self._sincronizar_lineas()

    def _modificado(self, _=None):
        if self.editor.edit_modified():
            self.editor.edit_modified(False)
            if self._pendiente:
                self.after_cancel(self._pendiente)
            self._pendiente = self.after(250, self._resaltar)

    def _resaltar(self):
        self._pendiente = None
        texto = self.editor.get("1.0", "end-1c")
        for tag in COLORES:
            self.editor.tag_remove(tag, "1.0", "end")
        for t in AnalizadorLexico(texto, PilaErrores()).analizar():
            if t.categoria in COLORES:
                ini = f"{t.linea}.{t.columna - 1}"
                self.editor.tag_add(t.categoria, ini, f"{ini}+{len(t.lexema)}c")
        # comentarios
        for n, linea in enumerate(texto.split("\n"), 1):
            pos = self._inicio_comentario(linea)
            if pos is not None:
                self.editor.tag_add("comentario", f"{n}.{pos}", f"{n}.end")
        self._actualizar_lineas()

    @staticmethod
    def _inicio_comentario(linea):
        dentro = False
        for i, c in enumerate(linea):
            if c == '"':
                dentro = not dentro
            elif not dentro and linea.startswith("--", i):
                return i
        return None

    def _poner_texto(self, texto):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", texto)
        self.editor.edit_reset()
        self._resaltar()

    # ================================================================ archivos
    def _titulo(self):
        nombre = os.path.basename(self.archivo) if self.archivo else "sin título"
        self.title(f"DOCQL IDE — {nombre}")

    def _cargar(self, ruta):
        try:
            with open(ruta, encoding="utf-8") as f:
                texto = f.read()
        except UnicodeDecodeError:
            with open(ruta, encoding="latin-1") as f:
                texto = f.read()
        self._poner_texto(texto)
        self.archivo = ruta
        self._titulo()
        self.estado.config(text=f"Abierto: {ruta}")
        if hasattr(self, "consola"):
            self.escribir(f"docql> archivo cargado: {ruta}\n", "prompt")

    def nuevo(self):
        self.archivo = None
        self._poner_texto("")
        self._titulo()

    def abrir(self):
        ruta = filedialog.askopenfilename(initialdir=CARPETA_EJEMPLOS, filetypes=TIPOS_ARCHIVO)
        if ruta:
            self._cargar(ruta)
        return ruta

    def cargar_y_analizar(self):
        if self.abrir():
            self.traducir(ejecutar=True)

    def guardar(self):
        if not self.archivo:
            return self.guardar_como()
        with open(self.archivo, "w", encoding="utf-8") as f:
            f.write(self.editor.get("1.0", "end-1c"))
        self.estado.config(text=f"Guardado: {self.archivo}")

    def guardar_como(self):
        ruta = filedialog.asksaveasfilename(defaultextension=".docql",
                                            filetypes=[("Programas DOCQL", "*.docql"), ("Archivos de texto", "*.txt")])
        if ruta:
            self.archivo = ruta
            self.guardar()
            self._titulo()

    def exportar(self):
        r = compilar(self.editor.get("1.0", "end-1c"))
        if not r.ok:
            messagebox.showwarning("DOCQL", "El programa tiene errores; corríjalos antes de exportar.")
            return
        ruta = filedialog.asksaveasfilename(defaultextension=".js", filetypes=[("JavaScript", "*.js")])
        if ruta:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(r.script_mongosh())
            self.estado.config(text=f"Script guardado: {ruta}  (ejecutar con: mongosh {os.path.basename(ruta)})")

    # ================================================================ análisis
    def traducir(self, ejecutar=False, resultado=None, consola=True):
        texto = self.editor.get("1.0", "end-1c")
        r = self.resultado = resultado or compilar(texto)
        self._llenar_traduccion(r)
        self._llenar_tokens(r)
        self._llenar_derivacion(r)
        self._llenar_ast(r)
        self._llenar_tabla(self.tv_simbolos, self._filas_simbolos(r.tabla) if r.tabla else [])
        self._llenar_tabla(self.tv_cuadruplos, [q.fila() for q in r.cuadruplos])
        self._llenar_pila(r)
        self._marcar_errores(r)
        self._llenar_resultados(r, ejecutar)
        if consola:
            self._consola_resultado(r, ejecutar)
        self.estado.config(text=r.resumen() + ("" if r.ok else "   —   revise la pestaña 'Pila de errores'"))
        if ejecutar and r.ok:
            self.tabs.select(7)
        elif not r.ok:
            self.tabs.select(6)
        else:
            self.tabs.select(0)

    def _llenar_traduccion(self, r):
        t = self.txt_traduccion
        t.delete("1.0", "end")
        for linea in r.traduccion().split("\n"):
            tag = ()
            if linea.startswith("[E"):
                tag = ("error",)
            elif linea.startswith("[W"):
                tag = ("aviso",)
            elif linea.startswith("=") or "TRADUCCION" in linea:
                tag = ("titulo",)
            elif linea.startswith("Sentencias traducidas"):
                tag = ("ok",) if r.ok else ("error",)
            t.insert("end", linea + "\n", tag)

    def _llenar_tabla(self, tv, filas):
        tv.delete(*tv.get_children())
        for i, f in enumerate(filas):
            tv.insert("", "end", values=list(f), tags=("par",) if i % 2 else ())

    @staticmethod
    def _filas_simbolos(tabla):
        """Las tres secciones de la tabla: declaraciones, identificadores y palabras reservadas."""
        filas = [(f[0], f[1], f[2], f[3], f[4], f[5], f[6]) for f in tabla.filas_declaraciones()]
        filas += [(i, lex, "Identificador", "IDENTIFICADOR", rol, lineas, "Insertado por el léxico")
                  for i, lex, rol, lineas in tabla.filas_identificadores()]
        filas += [(i, p, "Palabra reservada", tok, "Reservadas", "—", info)
                  for i, p, tok, info in tabla.filas_palabras()]
        return filas

    def _llenar_tokens(self, r):
        filas = [(i, t.lexema, t.tipo, t.categoria, t.linea, t.columna, t.estado, t.id_simbolo or "—")
                 for i, t in enumerate((t for t in r.tokens if t.tipo != "FIN"), 1)]
        self._llenar_tabla(self.tv_tokens, filas)

    def _llenar_derivacion(self, r):
        tv = self.tv_derivacion
        tv.delete(*tv.get_children())

        def agregar(padre, nodo, abrir):
            if nodo.terminal:
                etiqueta = nodo.etiqueta if not nodo.token else \
                    f"{nodo.etiqueta}      [{nodo.token.tipo}]" if nodo.etiqueta != "ε" else "ε"
                tv.insert(padre, "end", text=etiqueta, tags=("t",))
                return
            tag = "err" if "error" in nodo.etiqueta else "nt"
            iid = tv.insert(padre, "end", text=nodo.etiqueta, open=abrir, tags=(tag,))
            for h in nodo.hijos:
                agregar(iid, h, abrir)

        if r.derivacion:
            agregar("", r.derivacion, True)

    def _llenar_ast(self, r):
        tv = self.tv_ast
        tv.delete(*tv.get_children())

        def agregar(padre, est):
            etiqueta, hijos = est
            iid = tv.insert(padre, "end", text=etiqueta, open=True, tags=("nt" if hijos else "t",))
            for h in hijos:
                agregar(iid, h)

        if r.programa:
            agregar("", estructura(r.programa))

    def _llenar_pila(self, r):
        tv = self.tv_pila
        tv.delete(*tv.get_children())
        n = len(r.estado_pila)
        for i, e in enumerate(r.estado_pila):
            pos = "CIMA →" if i == 0 else ("BASE →" if i == n - 1 else "")
            tv.insert("", "end", values=(pos, e.codigo, e.fase, f"{e.linea}:{e.columna}", e.mensaje),
                      tags=("advertencia" if e.es_advertencia else "error",))

    def _marcar_errores(self, r):
        self.editor.tag_remove("error", "1.0", "end")
        for e in r.errores:
            if not e.es_advertencia:
                self.editor.tag_add("error", f"{e.linea}.0", f"{e.linea}.end")

    def _llenar_resultados(self, r, ejecutar):
        t = self.txt_resultados
        t.delete("1.0", "end")
        if not r.ok:
            t.insert("end", "No hay resultados: el programa tiene errores.\n", ("error",))
            return
        if not ejecutar:
            t.insert("end", "F6: ejecutar en el motor en memoria (simulación).\n"
                            "F7: ejecutar en el servidor MongoDB real y ver aquí lo que regresa.\n")
            return
        motor = MotorMemoria()
        comandos = {i: c for i, _, c in r.comandos}
        for i, linea, salida in motor.ejecutar(r.cuadruplos):
            t.insert("end", f"> línea {linea}:  ", ("titulo",))
            t.insert("end", comandos.get(i, "").split("\n")[0] + ("  ..." if "\n" in comandos.get(i, "") else "") + "\n", ("titulo",))
            t.insert("end", salida + "\n\n")
        t.insert("end", "Estado final de la base simulada\n", ("titulo",))
        t.insert("end", motor.contenido() + "\n")

    def _ir_a_error(self, _):
        sel = self.tv_pila.selection()
        if not sel:
            return
        linea = self.tv_pila.item(sel[0], "values")[3].split(":")[0]
        self.editor.see(f"{linea}.0")
        self.editor.mark_set("insert", f"{linea}.0")
        self.editor.focus_set()

    def _trazar(self):
        lexema = self.ent_lexema.get()
        pasos, final, aceptado, token = afd.recorrido(lexema)
        tv = self.tv_traza
        tv.delete(*tv.get_children())
        for i, (q, c, sig) in enumerate(pasos, 1):
            tv.insert("", "end", values=(i, afd.nombre_estado(q), repr(c), afd.clase(c),
                                         afd.nombre_estado(sig) if sig else "∅ (bloqueo)"))
        if aceptado:
            self.lbl_traza.config(text=f"✔ ACEPTADO en el estado {afd.nombre_estado(final)} → token {token}",
                                  fg="#2E7D32")
        else:
            self.lbl_traza.config(text=f"✘ RECHAZADO: el autómata se detuvo en "
                                       f"{afd.nombre_estado(final)} (estado no final o sin transición)",
                                  fg="#B00020")

    # ================================================================ ayuda
    def _ayuda_palabras(self):
        texto = "\n".join(f"{p:<12} {d}" for p, d in FUNCION_PALABRA.items())
        self._ventana_texto("Palabras reservadas de DOCQL", texto)

    def _ayuda_errores(self):
        texto = "\n".join(f"{c}  {f:<11} {s}" for c, (f, s) in CATALOGO.items())
        self._ventana_texto("Catálogo de errores", texto)

    def _ventana_texto(self, titulo, texto):
        v = tk.Toplevel(self)
        v.title(titulo)
        t = tk.Text(v, font=self.fuente_codigo, width=90, height=40, padx=8, pady=8)
        t.insert("1.0", texto)
        t.configure(state="disabled")
        t.pack(fill="both", expand=True)



def main():
    try:  # nitidez en pantallas con escalado (Windows)
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    app = DocqlIDE(sys.argv[1] if len(sys.argv) > 1 else None)
    app.mainloop()


if __name__ == "__main__":
    main()
