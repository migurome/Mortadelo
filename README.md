# Mortadelo

Catálogo de los Olé! de Mortadelo y Filemón: cuáles tenemos, en qué estado y cuáles faltan.

- **En el PC:** `abrir.bat` (o `python servidor.py`) abre el catálogo completo en `http://127.0.0.1:8123/`.
- **En la web:** <https://migurome.github.io/Mortadelo/>, solo consulta. En el móvil: menú del navegador → «Añadir a pantalla de inicio».

Requisitos: Python 3.12 (solo librería estándar).

## Publicar

```bash
python publicar.py
```

Sube `web/` a la rama `gh-pages`. Hay que ejecutarlo cada vez que se quieran ver en la web los últimos cambios.
Las notas y los lotes no se publican: se quedan en `datos.json`, que no está en el repositorio.

## Pruebas

```bash
python pruebas_servidor.py
node pruebas_lotes.mjs
node pruebas_nota.mjs
```
