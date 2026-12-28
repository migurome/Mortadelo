"""python pruebas_servidor.py: usa una carpeta temporal, no toca datos.json."""
import http.client
import json
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

import publicar
import servidor


class Pruebas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        (self.dir / "portadas").mkdir()
        self.addCleanup(setattr, servidor, "DATOS", servidor.DATOS)
        self.addCleanup(setattr, servidor, "WEB", servidor.WEB)
        servidor.DATOS, servidor.WEB = self.dir / "datos.json", self.dir
        self.s = servidor.Servidor(("127.0.0.1", 0), servidor.Manejador)
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)
        threading.Thread(target=self.s.serve_forever, args=(0.02,), daemon=True).start()

    def pide(self, metodo, ruta, cuerpo=None, host="localhost"):
        c = http.client.HTTPConnection("127.0.0.1", self.s.server_port, timeout=5)
        c.request(metodo, ruta, cuerpo, {"Host": host})
        r = c.getresponse()
        return r.status, r.read()

    def test_guarda_y_conserva_copia(self):
        ficha = {"tengo": True, "estado": {"lomo": 2}, "manual": "", "notas": "año"}
        self.assertEqual(self.pide("PUT", "/api/datos/b3-1", json.dumps(ficha))[0], 200)
        self.assertEqual(self.pide("PUT", "/api/datos/b3-2", '{"tengo": true}')[0], 200)
        datos = json.loads(self.pide("GET", "/api/datos")[1])
        self.assertEqual(datos, {"b3-1": ficha, "b3-2": {"tengo": True}})
        self.assertEqual(json.loads((self.dir / "datos.bak").read_text("utf-8")), {"b3-1": ficha})

    def test_rechaza_lo_que_no_vale(self):
        for malo in ("no es json", "[]", '{"estado": {"lomo": 9}}', '{"tengo": "si"}', '{"otro": 1}', '{"otras": "x"}', '{"otras": [1]}', '{"edicion": 1}'):
            self.assertEqual(self.pide("PUT", "/api/datos/b3-1", malo)[0], 400, malo)
        self.assertEqual(self.pide("PUT", "/api/datos/no-existe", "{}")[0], 404)
        self.assertEqual(self.pide("PUT", "/api/portada/otras-ediciones", b"\xff\xd8")[0], 404)
        self.assertEqual(self.pide("GET", "/api/datos", host="malo.example")[0], 403)
        self.assertEqual(self.pide("PUT", "/api/datos/b3-1", "{}", host="malo.example")[0], 403)
        self.assertFalse(servidor.DATOS.exists())

    def test_guarda_ediciones(self):
        self.assertEqual(self.pide("PUT", "/api/datos/b3-1", '{"tengo": true, "edicion": "1ª edición"}'.encode())[0], 200)
        self.assertEqual(self.pide("PUT", "/api/datos/otras-ediciones", '{"otras": ["Magos del Humor, n.º 1"]}'.encode())[0], 200)
        self.assertEqual(json.loads(servidor.DATOS.read_text("utf-8"))["otras-ediciones"]["otras"], ["Magos del Humor, n.º 1"])

    def test_guarda_lotes(self):
        lote = {"id": "x", "nombre": "Wallapop", "precio": 20.5, "tebeos": ["b3-1", "bru-5"]}
        self.assertEqual(self.pide("PUT", "/api/datos/lotes", json.dumps({"lotes": [lote]}))[0], 200)
        self.assertEqual(json.loads(self.pide("GET", "/api/datos")[1]), {"lotes": {"lotes": [lote]}})
        for malo in ({"precio": -1}, {"precio": "20"}, {"precio": True}, {"precio": float("nan")}, {"precio": float("inf")},
                     {"nombre": 1}, {"tebeos": ["no-existe"]}, {"tebeos": [["b3-1"]]}, {"tebeos": "b3-1"}, {"otro": 1}):
            self.assertEqual(self.pide("PUT", "/api/datos/lotes", json.dumps({"lotes": [{**lote, **malo}]}))[0], 400, malo)
        for malo in ('{"lotes": "x"}', '{"lotes": [1]}', '{"lotes": [{}]}'):
            self.assertEqual(self.pide("PUT", "/api/datos/lotes", malo)[0], 400, malo)
        self.assertEqual(self.pide("PUT", "/api/portada/lotes", b"\xff\xd8")[0], 404)
        self.assertEqual(json.loads(servidor.DATOS.read_text("utf-8")), {"lotes": {"lotes": [lote]}})

    def test_el_navegador_no_se_queda_con_la_pagina_vieja(self):
        (self.dir / "index.html").write_text("hola", "utf-8")
        for ruta in ("/", "/api/datos"):
            c = http.client.HTTPConnection("127.0.0.1", self.s.server_port, timeout=5)
            c.request("GET", ruta, headers={"Host": "localhost"})
            self.assertEqual(c.getresponse().headers.get_all("Cache-Control"), ["no-cache"], ruta)

    def test_lo_publico_no_lleva_notas_ni_lotes(self):
        ficha = {"tengo": True, "estado": {"lomo": 1}, "edicion": "2ª edición", "notas": "secreto"}
        lote = {"id": "x", "nombre": "secreto", "precio": 1, "tebeos": []}
        for clave, valor in (("b3-1", ficha), ("b3-2", {"notas": "secreto"}), ("lotes", {"lotes": [lote]}), ("otras-ediciones", {"otras": ["Magos"]})):
            self.assertEqual(self.pide("PUT", f"/api/datos/{clave}", json.dumps(valor))[0], 200)
        publico = (self.dir / "publico.json").read_text("utf-8")
        self.assertNotIn("secreto", publico)
        self.assertEqual(json.loads(publico), {"b3-1": {"tengo": True, "estado": {"lomo": 1}, "edicion": "2ª edición"}, "otras-ediciones": {"otras": ["Magos"]}})

    def test_publica_solo_la_web_y_sin_nada_privado(self):
        remoto = self.dir / "remoto.git"
        subprocess.run(["git", "init", "-q", "--bare", str(remoto)], check=True)
        git = lambda *a: subprocess.run(["git", f"--git-dir={remoto}", *a], check=True, capture_output=True, encoding="utf-8").stdout
        servidor.WEB = self.dir / "web"
        servidor.WEB.mkdir()
        (servidor.WEB / "index.html").write_text('<small id="version">v1.0</small>', "utf-8")
        with self.assertRaises(SystemExit):
            publicar.subir(str(remoto))
        servidor.DATOS.write_text('{"b3-1": {"tengo": true, "notas": "secreto"}}', "utf-8")
        publicar.subir(str(remoto))
        publicar.subir(str(remoto))
        self.assertEqual(git("ls-tree", "-r", "--name-only", "gh-pages").split(), ["index.html", "publico.json"])
        self.assertEqual(json.loads(git("show", "gh-pages:publico.json")), {"b3-1": {"tengo": True}})
        self.assertEqual(git("rev-list", "--count", "gh-pages").strip(), "1")

    def test_version(self):
        servidor.WEB = Path(servidor.__file__).parent / "web"
        self.assertRegex(servidor.version(), r"^v\d+\.\d+$")

    def test_portada_solo_si_faltaba(self):
        jpg = b"\xff\xd8\xff\xe0prueba"
        self.assertEqual(self.pide("PUT", "/api/portada/b3-20", jpg)[0], 200)
        self.assertEqual((self.dir / "portadas/b3-20.jpg").read_bytes(), jpg)
        self.assertEqual(self.pide("PUT", "/api/portada/b3-1", jpg)[0], 400)
        self.assertEqual(self.pide("PUT", "/api/portada/b3-20", b"GIF89a")[0], 400)


if __name__ == "__main__":
    unittest.main()
