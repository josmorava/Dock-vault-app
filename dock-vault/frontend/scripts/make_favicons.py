"""Genera los iconos de la app (PNG y ICO) a partir del diseño «documento con candado».

El SVG maestro es `frontend/src/assets/brand/logo.svg` (es el que usa la interfaz y el favicon moderno). El contenedor
no trae un rasterizador de SVG, así que este script dibuja las MISMAS formas con Pillow; si cambias el diseño, cambia
ambos. Uso, desde `dock-vault/`:

    docker compose exec -T backend python - < frontend/scripts/make_favicons.py

Escribe en `backend/static/favicon/` (carpeta `static/favicon` dentro del contenedor, o la de OUT_DIR).
"""

import os

from PIL import Image, ImageDraw

INK, BRAND, WHITE = (24, 26, 27, 255), (255, 230, 0, 255), (255, 255, 255, 255)
OUT = os.environ.get("OUT_DIR", "static/favicon")


def dot(d, x, y, r):
    d.ellipse([x - r, y - r, x + r, y + r], fill=INK)


def draw_glyph(d, X, Y, u):
    """Hoja con la esquina doblada y un candado, en las coordenadas del SVG (32 x 32). `u` = píxeles por unidad."""
    w = max(1, round(2 * u))
    page = [(X(x), Y(y)) for x, y in [(9.5, 6.5), (18.5, 6.5), (23.5, 11.5), (23.5, 25.5), (9.5, 25.5)]]
    d.polygon(page, fill=WHITE)
    d.line(page + [page[0]], fill=INK, width=w, joint="curve")
    fold = [(X(18.5), Y(6.5)), (X(18.5), Y(11.5)), (X(23.5), Y(11.5))]
    d.line(fold, fill=INK, width=w, joint="curve")
    for point in page + fold:  # uniones y puntas redondeadas, como stroke-linejoin="round"
        dot(d, point[0], point[1], w / 2)
    d.arc([X(17.2), Y(13.7), X(22.8), Y(19.3)], 180, 360, fill=INK, width=w)
    d.line([(X(17.2), Y(16.5)), (X(17.2), Y(18.4))], fill=INK, width=w)
    d.line([(X(22.8), Y(16.5)), (X(22.8), Y(18.4))], fill=INK, width=w)
    d.rounded_rectangle([X(15.2), Y(18.2), X(24.8), Y(25.8)], radius=1.6 * u, fill=INK)


def tile(size):
    """El icono con su recuadro amarillo de esquinas redondeadas y borde oscuro (favicon, pestañas)."""
    ss = 8 if size <= 64 else 4
    s = size * ss
    u = s / 32
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=8 * u, fill=INK)
    d.rounded_rectangle([2 * u, 2 * u, s - 1 - 2 * u, s - 1 - 2 * u], radius=6 * u, fill=BRAND)
    draw_glyph(d, lambda x: x * u, lambda y: y * u, u)
    return img.resize((size, size), Image.LANCZOS)


def bleed(size, ratio=0.58):
    """Cuadrado amarillo hasta el borde con el dibujo centrado (iOS y Android le ponen su propia máscara)."""
    ss = 4
    s = size * ss
    u = s * ratio / 21  # el dibujo mide 21 unidades de alto
    img = Image.new("RGBA", (s, s), BRAND)
    d = ImageDraw.Draw(img)
    draw_glyph(d, lambda x: s / 2 + (x - 16.65) * u, lambda y: s / 2 + (y - 16) * u, u)
    return img.convert("RGB").resize((size, size), Image.LANCZOS)


os.makedirs(OUT, exist_ok=True)
tile(32).save(f"{OUT}/favicon-32.png")
tile(48).save(f"{OUT}/favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
bleed(180).save(f"{OUT}/apple-touch-icon.png")
bleed(192).save(f"{OUT}/icon-192.png")
bleed(512).save(f"{OUT}/icon-512.png")
print("iconos escritos en", OUT, sorted(os.listdir(OUT)))
