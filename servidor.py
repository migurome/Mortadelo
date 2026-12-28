"""Catálogo Olé! de Mortadelo y Filemón. Solo accesible desde este PC."""
import json
import os
import re
import shutil
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
WEB = RAIZ / "web"
DATOS = RAIZ / "datos.json"
PUERTO = 8123
CATALOGO = {t["id"]: t for t in json.loads((WEB / "catalogo.json").read_text("utf-8"))}
CERROJO = threading.Lock()


def leer():
    return json.loads(DATOS.read_text("utf-8")) if DATOS.exists() else {}


def escribir(ruta, contenido):
    """Escribe en un temporal y lo cambia de golpe: un corte de luz no deja el fichero a medias."""
    tmp = ruta.with_suffix(".tmp")
    tmp.write_bytes(contenido)
    os.replace(tmp, ruta)


def publicar(datos):
    """Copia para la web pública, que lee cualquiera: sin notas ni lotes, que llevan nombres de vendedores."""
    publico = {i: {k: v for k, v in f.items() if k in ("tengo", "estado", "manual", "edicion", "otras")} for i, f in datos.items()}
    escribir(WEB / "publico.json", json.dumps({i: f for i, f in publico.items() if f}, ensure_ascii=False).encode())


def version():
    return re.search(r'id="version">([^<]+)<', (WEB / "index.html").read_text("utf-8"))[1]


def lote_valido(x):
    return (
        isinstance(x, dict)
        and set(x) == {"id", "nombre", "precio", "tebeos"}
        and isinstance(x["id"], str)
        and isinstance(x["nombre"], str)
        and type(x["precio"]) in (int, float)
        and 0 <= x["precio"] < 100_000
        and isinstance(x["tebeos"], list)
        and all(isinstance(t, str) and t in CATALOGO for t in x["tebeos"])
    )


def ficha_valida(f):
    return (
        isinstance(f, dict)
        and set(f) <= {"tengo", "estado", "manual", "notas", "edicion", "otras", "lotes"}
        and isinstance(f.get("tengo", False), bool)
        and isinstance(f.get("manual", ""), str)
        and isinstance(f.get("notas", ""), str)
        and isinstance(f.get("edicion", ""), str)
        and isinstance(f.get("otras", []), list)
        and all(isinstance(o, str) for o in f.get("otras", []))
        and isinstance(f.get("lotes", []), list)
        and all(lote_valido(x) for x in f.get("lotes", []))
        and isinstance(f.get("estado", {}), dict)
        and all(type(v) is int and 0 <= v <= 3 for v in f.get("estado", {}).values())
    )


class Manejador(SimpleHTTPRequestHandler):
    # En Windows el registro puede asociar .js a text/plain y el navegador no lo ejecutaría.
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}

    def __init__(self, *args, **kw):
        super().__init__(*args, directory=str(WEB), **kw)

    def log_message(self, *args):
        pass

    def end_headers(self):
        # Sin esto el navegador reutiliza la página vieja sin preguntar cuando se actualiza el catálogo.
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def host_ajeno(self):
        """Corta el DNS rebinding: otra web no puede hacerse pasar por este servidor."""
        if self.headers.get("Host", "").split(":")[0] in ("localhost", "127.0.0.1"):
            return False
        self.send_error(403)
        return True

    def json(self, obj):
        cuerpo = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if self.host_ajeno():
            return
        if self.path == "/api/datos":
            with CERROJO:
                return self.json(leer())
        super().do_GET()

    def do_PUT(self):
        largo = int(self.headers.get("Content-Length") or 0)
        if largo > 5_000_000:
            return self.send_error(413)
        # Se lee antes de rechazar nada: si queda sin leer, Windows corta la conexión y el error no llega.
        cuerpo = self.rfile.read(largo)
        if self.host_ajeno():
            return
        m = re.fullmatch(r"/api/(datos|portada)/([\w-]+)", self.path)
        # "otras-ediciones" no es un tebeo: guarda los Magos, Súper Humor, etc. que tenéis, comunes a varias fichas.
        # "lotes" tampoco: guarda la lista de lotes.
        if not m or (m[2] not in CATALOGO and m[0] not in ("/api/datos/otras-ediciones", "/api/datos/lotes")):
            return self.send_error(404)
        if m[1] == "portada":
            if CATALOGO[m[2]]["portada"] or not cuerpo.startswith(b"\xff\xd8"):
                return self.send_error(400)
            escribir(WEB / "portadas" / f"{m[2]}.jpg", cuerpo)
        else:
            try:
                ficha = json.loads(cuerpo)
            except ValueError:
                return self.send_error(400)
            if not ficha_valida(ficha):
                return self.send_error(400)
            with CERROJO:
                datos = leer()
                datos[m[2]] = ficha
                if DATOS.exists():
                    shutil.copy2(DATOS, DATOS.with_suffix(".bak"))
                escribir(DATOS, json.dumps(datos, ensure_ascii=False, indent=1).encode())
                publicar(datos)
        self.json({"ok": True})


class Servidor(ThreadingHTTPServer):
    # En Windows, reutilizar la dirección dejaría arrancar dos servidores en el mismo puerto.
    allow_reuse_address = False


if __name__ == "__main__":
    # Con 127.0.0.1 y no localhost: ahí Chrome aún puede tener guardada la página de antes de «no-cache».
    url = f"http://127.0.0.1:{PUERTO}/"
    publicar(leer())  # si datos.json está dañado, mejor fallar aquí que pisarlo
    try:
        servidor = Servidor(("127.0.0.1", PUERTO), Manejador)
    except OSError:
        print("El catálogo ya estaba abierto (o el puerto está ocupado):", url)
        webbrowser.open(url)
    else:
        print(f"Catálogo {version()} abierto en", url, "\nPara apagarlo, cierra esta ventana o pulsa Ctrl+C.")
        try:
            webbrowser.open(url)
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("Catálogo cerrado.")
