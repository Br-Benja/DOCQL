"""Toma capturas de pantalla del IDE para la documentación y el manual de usuario.

    py herramientas/capturas_ide.py

Abre el IDE, carga ejemplos, ejecuta F5/F6, cambia de pestaña, abre las ventanas del
menú Información y guarda cada captura en docs/capturas/. Todo se cierra solo al terminar.
"""

import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

from PIL import ImageGrab  # noqa: E402

import docql_info as info  # noqa: E402
from docql_ide import DocqlIDE  # noqa: E402

SALIDA = os.path.join(RAIZ, "docs", "capturas")
EJ = os.path.join(RAIZ, "ejemplos")

# (archivo, acción, pestaña, nombre, extra)
#   acción: "F5" traducir, "F6" traducir y ejecutar
#   extra: lexema para la pestaña AFD, o "portada" / "pdf" / "help" / "menu" para el menú Información
PASOS = [
    ("01_tienda.docql", "F6", 0, "ide_principal", None),
    ("01_tienda.docql", "F5", 0, "ide_traduccion", None),
    ("01_tienda.docql", "F5", 1, "ide_tokens", None),
    ("01_tienda.docql", "F5", 2, "ide_derivacion", None),
    ("01_tienda.docql", "F5", 3, "ide_ast", None),
    ("01_tienda.docql", "F5", 4, "ide_simbolos", None),
    ("02_agrupacion.docql", "F5", 5, "ide_cuadruplos", None),
    ("02_agrupacion.docql", "F6", 7, "ide_resultados", None),
    ("errores/01_varios_errores.docql", "F5", 6, "ide_pila", None),
    ("errores/04_semanticos.docql", "F5", 6, "ide_semanticos", None),
    ("errores/03_sintacticos.docql", "F5", 6, "ide_sintacticos", None),
    ("errores/02_lexicos.docql", "F5", 6, "ide_lexicos", None),
    ("01_tienda.docql", "F5", 8, "ide_automata", "SELECCIONAR"),
    ("01_tienda.docql", "F5", 8, "ide_automata_id", "selecto"),
    ("mongodb/02_consultar_alumnos.docql", "F7", 7, "ide_mongodb", "mongodb/01_insertar_alumnos.docql"),
    ("01_tienda.docql", "F5", 0, "info_menu", "menu"),
    ("01_tienda.docql", "F5", 0, "info_portada", "portada"),
    ("01_tienda.docql", "F5", 0, "info_pdf", "pdf"),
    ("01_tienda.docql", "F5", 0, "info_help", "help"),
]


def grab(w, nombre, extra_alto=0):
    w.update()
    x, y = w.winfo_rootx(), w.winfo_rooty()
    img = ImageGrab.grab(bbox=(x, y, x + w.winfo_width(), y + w.winfo_height() + extra_alto), all_screens=True)
    img.save(os.path.join(SALIDA, f"{nombre}.png"))
    print("captura:", nombre, img.size)


def main():
    os.makedirs(SALIDA, exist_ok=True)
    app = DocqlIDE()
    app.geometry("1680x960+10+10")
    app.attributes("-topmost", True)
    estado = {"i": 0, "ventana": None}

    def siguiente():
        if estado["ventana"] is not None:
            estado["ventana"].destroy()
            estado["ventana"] = None
        estado["i"] += 1
        app.after(200, preparar)

    def preparar():
        if estado["i"] >= len(PASOS):
            os._exit(0)   # terminar aunque quede alguna ventana secundaria abierta
        archivo, accion, pestana, nombre, extra = PASOS[estado["i"]]
        app.limpiar_consola()
        app._cargar(os.path.join(EJ, archivo))
        if accion == "F7":
            def consultar():
                app._cargar(os.path.join(EJ, archivo))
                app.ejecutar_mongo()
                app.after(9000, lambda: (app.consola.see("end"), grab(app, nombre), siguiente()))
            if extra:                       # primero el programa que inserta
                app._cargar(os.path.join(EJ, extra))
                app.ejecutar_mongo()
                app.after(9000, consultar)
            else:
                consultar()
            return
        app.traducir(ejecutar=accion == "F6")
        app.tabs.select(pestana)
        app.lift()
        app.update()
        if extra in (None,) or extra.isupper() or extra == "selecto":
            if extra:
                app.ent_lexema.delete(0, "end")
                app.ent_lexema.insert(0, extra)
                app._trazar()
            app.after(900, lambda: (grab(app, nombre), siguiente()))
        elif extra == "menu":
            menu = app._menu_informacion(app)
            app.after(700, lambda: menu.post(app.winfo_rootx() + app.winfo_width() - 330, app.winfo_rooty() + 52))
            app.after(1500, lambda: (grab(app, nombre), menu.unpost(), siguiente()))
        else:
            ventana = {"portada": lambda: info.Portada(app), "pdf": lambda: info.documento_tecnico(app),
                       "help": lambda: info.manual_usuario(app)}[extra]()
            if ventana is None:
                siguiente()
                return
            estado["ventana"] = ventana
            ventana.attributes("-topmost", True)
            ventana.geometry("+120+40")
            app.after(1800, lambda: (grab(ventana, nombre), siguiente()))

    app.after(800, preparar)
    app.mainloop()
    os._exit(0)   # cierra aunque quede alguna ventana secundaria abierta


if __name__ == "__main__":
    main()
