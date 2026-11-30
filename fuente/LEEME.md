# Fuente de las imágenes del perfil

Regenera `assets/*.svg` a partir de la carpeta local del portfolio (fuentes, logos, foto y capturas):

```
uv run --python 3.11 --with fonttools --with brotli --with pillow python fuente/generar_svgs.py assets
```

Los textos de las tarjetas están dentro del script; al cambiar el CV o la web, cámbialos aquí y regenera.
