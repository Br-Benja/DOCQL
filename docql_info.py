"""Ventanas del menú «Información» del IDE de DOCQL.

    Portada del proyecto     logos del TecNM y del ITC, docente, proyecto y fotos del equipo
    Documento técnico (PDF)  visor del PDF técnico dentro de la aplicación, con descarga
    Help                     manual de usuario (PDF) en el mismo visor, con descarga

Las fotos del equipo se leen de recursos/fotos/<apellido>.jpg|jpeg|png (bautista, boyzo,
hernandez, zarza). Si una foto no existe se dibuja un círculo con las iniciales.

Requiere Pillow y PyMuPDF (py -m pip install -r requirements.txt). Si faltan, el
visor ofrece abrir el PDF con el programa predeterminado del sistema.
"""

import os
import shutil
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    from PIL import Image, ImageDraw, ImageFont, ImageTk
except ImportError:   # pragma: no cover
    Image = None

try:
    import pymupdf
except ImportError:   # pragma: no cover
    try:
        import fitz as pymupdf
    except ImportError:
        pymupdf = None

AZUL = "#1F3864"
AZUL2 = "#2F5597"
VERDE = "#548235"
GUINDA = "#7B3F00"


def ruta_recurso(*partes):
    """Ruta a un archivo del proyecto (funciona también dentro del ejecutable)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *partes)


PDF_TECNICO = ruta_recurso("Memoria_Proyecto_DOCQL.pdf")
PDF_MANUAL = ruta_recurso("docs", "Manual_Usuario_DOCQL.pdf")

PROYECTO = {
    "institucion": "TECNOLÓGICO NACIONAL DE MÉXICO",
    "campus": "INSTITUTO TECNOLÓGICO DE CELAYA",
    "carrera": "Ingeniería en Sistemas Computacionales",
    "materia": "Lenguajes y Autómatas II",
    "docente": "Ricardo González González",
    "titulo": "DOCQL",
    "subtitulo": "Lenguaje de consultas en español traducido a MongoDB",
    "periodo": "Agosto – Diciembre 2026",
    "entrega": "Entrega final: martes 1 de diciembre de 2026",
    "version": "Versión 1.0",
}
EQUIPO = [
    ("bautista", "Bautista Rojas", "Víctor Benjamín"),
    ("boyzo", "Boyzo Rodríguez", "Alondra Yaneli"),
    ("hernandez", "Hernández Luna", "Diego Leonardo"),
    ("zarza", "Zarza Rojas", "Javier"),
]


# ============================================================================ imágenes
def _imagen(ruta, alto):
    if Image is None or not os.path.exists(ruta):
        return None
    im = Image.open(ruta).convert("RGBA")
    ancho = round(im.width * alto / im.height)
    fondo = Image.new("RGBA", (ancho, alto), "white")
    fondo.alpha_composite(im.resize((ancho, alto), Image.LANCZOS))
    return ImageTk.PhotoImage(fondo.convert("RGB"))


def _foto(clave, apellidos, nombres, lado=132):
    """Foto circular del integrante o un círculo con sus iniciales."""
    if Image is None:
        return None
    ruta = next((ruta_recurso("recursos", "fotos", f"{clave}.{ext}") for ext in ("jpg", "jpeg", "png", "JPG", "PNG")
                 if os.path.exists(ruta_recurso("recursos", "fotos", f"{clave}.{ext}"))), None)
    escala = 3
    L = lado * escala
    mascara = Image.new("L", (L, L), 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, L - 1, L - 1), fill=255)
    if ruta:
        im = Image.open(ruta).convert("RGB")
        m = min(im.size)
        im = im.crop(((im.width - m) // 2, (im.height - m) // 2, (im.width + m) // 2, (im.height + m) // 2))
        im = im.resize((L, L), Image.LANCZOS)
    else:
        im = Image.new("RGB", (L, L), "#D9E2F3")
        d = ImageDraw.Draw(im)
        iniciales = (nombres[0] + apellidos[0]).upper()
        try:
            fuente = ImageFont.truetype("segoeuib.ttf", int(L * 0.36))
        except OSError:
            fuente = ImageFont.load_default()
        d.text((L / 2, L / 2), iniciales, fill=AZUL, font=fuente, anchor="mm")
    salida = Image.new("RGB", (L, L), "white")
    salida.paste(im, (0, 0), mascara)
    borde = ImageDraw.Draw(salida)
    borde.ellipse((4, 4, L - 5, L - 5), outline=AZUL, width=3 * escala)
    return ImageTk.PhotoImage(salida.resize((lado, lado), Image.LANCZOS)), ruta is not None


# ============================================================================ portada
class Portada(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master, bg="white")
        self.title("Información — Portada del proyecto DOCQL")
        self.geometry("980x760")
        self.minsize(820, 640)
        self.transient(master)
        self._imgs = []
        P = PROYECTO

        cab = tk.Frame(self, bg="white", padx=24, pady=14)
        cab.pack(fill="x")
        izq = _imagen(ruta_recurso("recursos", "logos", "tecnm.png"), 92)
        der = _imagen(ruta_recurso("recursos", "logos", "itc.png"), 104)
        self._imgs += [izq, der]
        if izq:
            tk.Label(cab, image=izq, bg="white").pack(side="left")
        if der:
            tk.Label(cab, image=der, bg="white").pack(side="right")
        centro = tk.Frame(cab, bg="white")
        centro.pack(side="left", expand=True)
        tk.Label(centro, text=P["institucion"], font=("Segoe UI", 15, "bold"), fg=GUINDA, bg="white").pack()
        tk.Label(centro, text=P["campus"], font=("Segoe UI", 13, "bold"), fg=VERDE, bg="white").pack()
        tk.Label(centro, text=P["carrera"], font=("Segoe UI", 11), fg="#333", bg="white").pack(pady=(2, 0))
        tk.Frame(self, bg=AZUL, height=4).pack(fill="x", padx=24)

        cuerpo = tk.Frame(self, bg="white", padx=24, pady=10)
        cuerpo.pack(fill="both", expand=True)
        tk.Label(cuerpo, text=P["titulo"], font=("Segoe UI", 34, "bold"), fg=AZUL, bg="white").pack(pady=(6, 0))
        tk.Label(cuerpo, text=P["subtitulo"], font=("Segoe UI", 14), fg=AZUL2, bg="white").pack()
        tk.Label(cuerpo, text=f"Proyecto final — {P['materia']}", font=("Segoe UI", 12, "bold"), fg="#333",
                 bg="white").pack(pady=(10, 0))
        tk.Label(cuerpo, text=f"Docente: {P['docente']}", font=("Segoe UI", 12), fg="#333", bg="white").pack(pady=(2, 8))

        tk.Label(cuerpo, text="EQUIPO", font=("Segoe UI", 11, "bold"), fg="white", bg=AZUL, padx=14,
                 pady=2).pack(pady=(6, 10))
        fila = tk.Frame(cuerpo, bg="white")
        fila.pack()
        faltan = []
        for clave, apellidos, nombres in EQUIPO:
            tarjeta = tk.Frame(fila, bg="white", padx=14)
            tarjeta.pack(side="left")
            foto = _foto(clave, apellidos, nombres)
            if foto:
                img, real = foto
                self._imgs.append(img)
                tk.Label(tarjeta, image=img, bg="white").pack()
                if not real:
                    faltan.append(clave)
            tk.Label(tarjeta, text=apellidos, font=("Segoe UI", 11, "bold"), fg="#222", bg="white").pack(pady=(6, 0))
            tk.Label(tarjeta, text=nombres, font=("Segoe UI", 11), fg="#222", bg="white").pack()

        pie = tk.Frame(self, bg="#F2F5FA", padx=24, pady=10)
        pie.pack(fill="x", side="bottom")
        tk.Label(pie, text=f"{P['periodo']}   ·   Celaya, Guanajuato   ·   {P['entrega']}   ·   {P['version']}",
                 font=("Segoe UI", 10), fg="#333", bg="#F2F5FA").pack(side="left")
        ttk.Button(pie, text="Cerrar", command=self.destroy).pack(side="right")
        if faltan:
            tk.Label(cuerpo, text="(Para mostrar las fotos coloque los archivos en recursos/fotos/: "
                                  + ", ".join(f"{c}.jpg" for c in faltan) + ")",
                     font=("Segoe UI", 8), fg="#888", bg="white").pack(side="bottom", pady=4)


# ============================================================================ visor de PDF
class VisorPDF(tk.Toplevel):
    """Muestra un PDF dentro de la aplicación (desplazamiento continuo, zoom y descarga)."""
    SEP = 14

    def __init__(self, master, ruta, titulo):
        super().__init__(master, bg="#525659")
        self.title(f"Información — {titulo}")
        self.geometry("1120x880")
        self.minsize(700, 500)
        self.ruta = ruta
        self.titulo = titulo
        self.doc = pymupdf.open(ruta)
        self.tamanos = [(p.rect.width, p.rect.height) for p in self.doc]
        self.zoom = 1.3
        self.cache = {}            # página -> (PhotoImage, id en el canvas)
        self.offsets = []
        self._pendiente = None

        barra = tk.Frame(self, bg=AZUL, padx=10, pady=6)
        barra.pack(fill="x")
        tk.Label(barra, text=titulo, font=("Segoe UI", 11, "bold"), fg="white", bg=AZUL).pack(side="left")
        tk.Label(barra, text=f"   {os.path.basename(ruta)}  ·  {len(self.doc)} páginas", font=("Segoe UI", 9),
                 fg="#C9D6EE", bg=AZUL).pack(side="left")
        ttk.Button(barra, text="⬇  Descargar PDF", command=self.descargar).pack(side="right", padx=3)
        ttk.Button(barra, text="Abrir en visor externo", command=self.externo).pack(side="right", padx=3)

        nav = tk.Frame(self, bg=AZUL2, padx=10, pady=4)
        nav.pack(fill="x")
        tk.Label(nav, text="Página", fg="white", bg=AZUL2, font=("Segoe UI", 10)).pack(side="left", padx=(0, 4))
        ttk.Button(nav, text="◀", width=3, command=lambda: self.ir(self.pagina_actual() - 1)).pack(side="left")
        self.ent_pag = ttk.Entry(nav, width=5, justify="center")
        self.ent_pag.pack(side="left", padx=3)
        self.ent_pag.bind("<Return>", lambda e: self.ir(int(self.ent_pag.get() or 1) - 1))
        ttk.Button(nav, text="▶", width=3, command=lambda: self.ir(self.pagina_actual() + 1)).pack(side="left")
        self.lbl_total = tk.Label(nav, text=f"de {len(self.doc)}", fg="white", bg=AZUL2, font=("Segoe UI", 10))
        self.lbl_total.pack(side="left", padx=(4, 18))
        tk.Label(nav, text="Zoom", fg="white", bg=AZUL2, font=("Segoe UI", 10)).pack(side="left", padx=(0, 4))
        ttk.Button(nav, text="－", width=3, command=lambda: self.cambiar_zoom(1 / 1.15)).pack(side="left")
        ttk.Button(nav, text="＋", width=3, command=lambda: self.cambiar_zoom(1.15)).pack(side="left", padx=2)
        ttk.Button(nav, text="Ajustar ancho", command=self.ajustar).pack(side="left", padx=6)

        cont = tk.Frame(self, bg="#525659")
        cont.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(cont, bg="#525659", highlightthickness=0)
        sy = ttk.Scrollbar(cont, command=self._yview)
        self.canvas.configure(yscrollcommand=lambda *a: (sy.set(*a), self._programar()))
        sy.pack(side="right", fill="y")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._layout())
        self.canvas.bind("<MouseWheel>", self._rueda)
        self.bind("<Prior>", lambda e: self.ir(self.pagina_actual() - 1))
        self.bind("<Next>", lambda e: self.ir(self.pagina_actual() + 1))
        self.after(80, self.ajustar)

    # ---------------------------------------------------------------- disposición
    def _layout(self):
        ancho_canvas = max(self.canvas.winfo_width(), 200)
        y = self.SEP
        self.offsets = []
        self.canvas.delete("all")
        self.cache.clear()
        for w, h in self.tamanos:
            W, H = w * self.zoom, h * self.zoom
            x = max((ancho_canvas - W) / 2, self.SEP)
            self.offsets.append((x, y, W, H))
            self.canvas.create_rectangle(x, y, x + W, y + H, fill="white", outline="#3A3D3F")
            y += H + self.SEP
        ancho_total = max(ancho_canvas, max(o[2] for o in self.offsets) + 2 * self.SEP)
        self.canvas.configure(scrollregion=(0, 0, ancho_total, y))
        self._render()

    def _programar(self):
        if self._pendiente:
            self.after_cancel(self._pendiente)
        self._pendiente = self.after(30, self._render)

    def _visibles(self):
        top = self.canvas.canvasy(0)
        bottom = top + self.canvas.winfo_height()
        return [i for i, (x, y, W, H) in enumerate(self.offsets) if y + H >= top - 300 and y <= bottom + 300]

    def _render(self):
        self._pendiente = None
        vis = self._visibles()
        for i in list(self.cache):
            if i not in vis:
                self.canvas.delete(self.cache.pop(i)[1])
        for i in vis:
            if i in self.cache:
                continue
            x, y, W, H = self.offsets[i]
            pix = self.doc[i].get_pixmap(matrix=pymupdf.Matrix(self.zoom, self.zoom), alpha=False)
            img = ImageTk.PhotoImage(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
            self.cache[i] = (img, self.canvas.create_image(x, y, image=img, anchor="nw"))
        self.ent_pag.delete(0, "end")
        self.ent_pag.insert(0, str(self.pagina_actual() + 1))

    # ---------------------------------------------------------------- navegación
    def _yview(self, *args):
        self.canvas.yview(*args)
        self._programar()

    def _rueda(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120 * 3), "units")
        self._programar()

    def pagina_actual(self):
        top = self.canvas.canvasy(0) + self.canvas.winfo_height() * 0.3
        for i, (x, y, W, H) in enumerate(self.offsets):
            if y + H + self.SEP > top:
                return i
        return len(self.offsets) - 1

    def ir(self, i):
        i = max(0, min(i, len(self.offsets) - 1))
        total = float(self.canvas.cget("scrollregion").split()[3])
        self.canvas.yview_moveto((self.offsets[i][1] - self.SEP / 2) / total)
        self._render()

    def cambiar_zoom(self, factor):
        pag = self.pagina_actual()
        self.zoom = max(0.4, min(self.zoom * factor, 4))
        self._layout()
        self.ir(pag)

    def ajustar(self):
        self.update_idletasks()
        if self.canvas.winfo_width() < 300:        # la ventana aún no tiene su tamaño final
            self.after(100, self.ajustar)
            return
        ancho = self.canvas.winfo_width() - 3 * self.SEP
        self.zoom = ancho / max(w for w, _ in self.tamanos)
        self._layout()

    # ---------------------------------------------------------------- archivo
    def descargar(self):
        destino = filedialog.asksaveasfilename(parent=self, initialfile=os.path.basename(self.ruta),
                                               defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if destino:
            shutil.copyfile(self.ruta, destino)
            messagebox.showinfo("Descarga", f"Se guardó una copia en:\n{destino}", parent=self)

    def externo(self):
        abrir_externo(self.ruta)


def abrir_externo(ruta):
    if sys.platform.startswith("win"):
        os.startfile(ruta)  # noqa: S606
    else:
        import subprocess
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", ruta])


def mostrar_pdf(master, ruta, titulo):
    if not os.path.exists(ruta):
        messagebox.showwarning("DOCQL", f"No se encontró el archivo:\n{ruta}", parent=master)
        return None
    if pymupdf is None or Image is None:
        if messagebox.askyesno("DOCQL", "Para ver el PDF dentro del programa instale las dependencias:\n"
                                        "py -m pip install -r requirements.txt\n\n¿Abrirlo con el visor del sistema?",
                               parent=master):
            abrir_externo(ruta)
        return None
    return VisorPDF(master, ruta, titulo)


def documento_tecnico(master):
    return mostrar_pdf(master, PDF_TECNICO, "Documento técnico del proyecto (memoria completa)")


def manual_usuario(master):
    return mostrar_pdf(master, PDF_MANUAL, "Help — Manual de usuario")
