"""Escreve texto com acentos nas imagens do OpenCV (o OpenCV sozinho não escreve "ç" nem "ã")."""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

_FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arial.ttf",
)
_fonts = {}


def _font(size):
    if size not in _fonts:
        for path in _FONT_CANDIDATES:
            try:
                _fonts[size] = ImageFont.truetype(path, size)
                break
            except OSError:
                continue
        else:
            _fonts[size] = ImageFont.load_default(size=size)
    return _fonts[size]


def draw_texts(img, items):
    """Desenha vários textos de uma vez.

    items: lista de (texto, (x, y), tamanho, cor BGR, alinhamento), alinhamento
    "left" ou "center" (x é o centro do texto). Altera `img` e devolve ela.
    """
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil)
    for text, (x, y), size, color, align in items:
        anchor = "mt" if align == "center" else "lt"
        draw.text((x, y), text, font=_font(size), fill=(color[2], color[1], color[0]), anchor=anchor)
    img[:] = cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)
    return img
