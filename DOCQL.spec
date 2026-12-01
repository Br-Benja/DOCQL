# Especificación de PyInstaller para generar Ejecutable/DOCQL.exe
#   py -m PyInstaller DOCQL.spec --noconfirm --distpath Ejecutable
# (conviene usar un entorno virtual que solo tenga: pymupdf pillow pyinstaller)
import os

a = Analysis(
    ["docql_ide.py"],
    pathex=["."],
    datas=[("ejemplos", "ejemplos"), ("recursos", "recursos"),
           ("Memoria_Proyecto_DOCQL.pdf", "."), ("docs/Manual_Usuario_DOCQL.pdf", "docs")],
    hiddenimports=["pymupdf", "PIL.ImageTk"],
    excludes=["matplotlib", "numpy", "docx", "lxml", "reportlab", "pandas", "scipy", "cv2", "onnxruntime",
              "pymupdf4llm", "pymupdf.layout", "pymupdf_layout"],
)
# recursos que DOCQL no usa (modelos de análisis de diseño de PyMuPDF y códecs de imagen AVIF)
NO_USADOS = (os.path.join("pymupdf", "layout"), "_avif")
a.datas = [d for d in a.datas if not any(x in d[0] for x in NO_USADOS)]
a.binaries = [b for b in a.binaries if not any(x in b[0] for x in NO_USADOS)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="DOCQL", console=False, icon="recursos/docql.ico",
          upx=False)
