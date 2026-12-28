"""Publica la web de consulta en GitHub Pages: python publicar.py

Sube web/ a la rama gh-pages, que se rehace cada vez y no guarda historial.
"""
import subprocess
import sys
import tempfile

import servidor

REMOTO = "https://github.com/migurome/Mortadelo.git"


def subir(remoto):
    # Un clon del repositorio no trae ni datos ni portadas: publicar desde ahí vaciaría la web.
    if not servidor.DATOS.exists():
        sys.exit("Falta datos.json: publica desde la carpeta original del catálogo.")
    servidor.publicar(servidor.leer())
    with tempfile.TemporaryDirectory() as tmp:
        def git(*args):
            subprocess.run(["git", f"--git-dir={tmp}", "--work-tree=.", "-c", "core.autocrlf=false", *args], cwd=servidor.WEB, check=True)

        git("init", "-q", "-b", "gh-pages")
        git("add", "-A")
        # Firma genérica: el repositorio es público y no debe llevar el correo de nadie.
        git("-c", "user.name=Mortadelo", "-c", "user.email=mortadelo@users.noreply.github.com",
            "commit", "-q", "-m", f"Publicar catálogo {servidor.version()}")
        git("push", "-q", "--force", remoto, "gh-pages")


if __name__ == "__main__":
    subir(REMOTO)
    print("Publicado. En un par de minutos estará en https://migurome.github.io/Mortadelo/")
