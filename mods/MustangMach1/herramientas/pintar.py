"""Genera las siete decoraciones, la máscara de suciedad y la oclusión del Mustang.

Uso: python pintar.py ../datos    (necesita numpy y opencv-python)
"""
import os
import sys
import numpy as np
import cv2
from convertir import REGION, MUESTRAS, MX, MY, MT, PX, Z0, Z1, Y0, Y1, X1, ALTO, LARGO, ANCHO

S = 4   # bits fraccionarios para bordes suaves


def hexa(c):
    return tuple(int(c[i:i + 2], 16) for i in (4, 2, 0))   # BGR


COMUN = dict(cristal='22282d', cromo='c9cdcb', goma='1d1d1f', llanta='b9bcbd', negro='17181a', oro='c9a24a', letras='d9dbd8',
             escape='6d6f71', matricula='e6e1cf', bajos='1b1b1d', naranja='d8582a', rejilla='141517', buje='8d9092')

ESTILOS = [
    dict(pintura='b3202a', capo='1c1d20', franja='1c1d20', filete='d8b45a'),                    # 1 rojo
    dict(pintura='ece8dc', capo='1c1d20', franja='1c1d20', filete='c8432b'),                    # 2 blanco
    dict(pintura='1f5fa8', capo='1c1d20', franja='ece8dc', filete='1f5fa8'),                    # 3 azul
    dict(pintura='edb21f', capo='1c1d20', franja='1c1d20', filete='edb21f'),                    # 4 amarillo
    dict(pintura='23483a', capo='1b2a24', franja='d8b45a', filete='23483a', llanta='c9a24a'),   # 5 verde
    dict(pintura='1c1d20', capo='101113', franja='d8b45a', filete='1c1d20', llanta='c9a24a'),   # 6 negro
    dict(pintura='ece8dc', capo='16305c', franja='16305c', filete='e8642c', rally=True),        # 7 rally
]


def punto(region, x, y, z):
    ox, oy = REGION[region]
    a, b = {'izq': (Z1 - z, Y1 - y), 'der': (z - Z0, Y1 - y), 'arriba': (z - Z0, x + X1),
            'frente': (x + X1, Y1 - y), 'atras': (X1 - x, Y1 - y)}[region]
    return ox + a * PX, oy + b * PX


def poligono(im, pts, color):
    cv2.fillPoly(im, [np.round(np.array(pts) * (1 << S)).astype(np.int32)], color, cv2.LINE_AA, S)


def base(estilo):
    im = np.zeros((2048, 2048, 3), np.uint8)
    im[:] = hexa(estilo['pintura'])
    colores = dict(COMUN, **{k: v for k, v in estilo.items() if k in MUESTRAS})
    for i, nombre in enumerate(MUESTRAS):
        y = int(MY + i * MT)
        im[y:y + int(MT), int(MX):2048] = hexa(colores[nombre])
    return im


def rally(im):
    azul, naranja, negro = hexa('16305c'), hexa('e8642c'), hexa('1c1d20')
    # Bajos azules con una banda naranja que sube hacia la zaga y da la vuelta al coche.
    for lado in ('izq', 'der'):
        P = lambda z, y: punto(lado, 0, y, z)
        poligono(im, [P(4.0, -0.7), P(4.0, -0.02), P(-1.0, -0.02), P(-3.4, 0.22), P(-3.4, -0.7)], azul)
        poligono(im, [P(4.0, -0.02), P(4.0, 0.08), P(-0.97, 0.08), P(-3.4, 0.34), P(-3.4, 0.22), P(-1.0, -0.02)], naranja)
        cx, cy = P(0.42, 0.22)
        c, r = (int(cx * 16), int(cy * 16)), 0.27 * PX
        cv2.circle(im, c, int((r + 6) * 16), negro, -1, cv2.LINE_AA, S)
        cv2.circle(im, c, int(r * 16), (255, 255, 255), -1, cv2.LINE_AA, S)
        texto(im, '69', cx, cy, 2.5, negro)
    for lado, y in (('frente', -0.02), ('atras', 0.215)):
        P = lambda x, y: punto(lado, x, y, 0)
        poligono(im, [P(-1.5, -0.7), P(-1.5, y), P(1.5, y), P(1.5, -0.7)], azul)
        poligono(im, [P(-1.5, y), P(-1.5, y + 0.1), P(1.5, y + 0.1), P(1.5, y)], naranja)
    # Dos franjas del parabrisas a la zaga.
    for x0, x1, color in ((-0.62, -0.16, azul), (0.16, 0.62, naranja)):
        a, b = punto('arriba', x0, 0, 1.33), punto('arriba', x1, 0, -3.4)
        poligono(im, [a, (b[0], a[1]), b, (a[0], b[1])], color)


def texto(im, t, cx, cy, escala, color):
    f, g = cv2.FONT_HERSHEY_DUPLEX, 9
    (w, h), _ = cv2.getTextSize(t, f, escala, g)
    cv2.putText(im, t, (int(cx - w / 2), int(cy + h / 2)), f, escala, color, g, cv2.LINE_AA)


def suciedad():
    """Rojo = cuánta suciedad admite cada punto (0 a 255). Más abajo y detrás de las ruedas, más."""
    rng = np.random.default_rng(69)
    ruido = np.zeros((1024, 1024), np.float32)
    for n, peso in ((16, .5), (48, .3), (160, .2)):
        ruido += peso * cv2.resize(rng.random((n, n)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:1024, 0:1024].astype(np.float32) * 2 + 1
    m = np.full((1024, 1024), 0.45, np.float32)
    for r, (ancho, alto) in {'izq': (LARGO, ALTO), 'der': (LARGO, ALTO), 'arriba': (LARGO, ANCHO), 'frente': (ANCHO, ALTO), 'atras': (ANCHO, ALTO)}.items():
        ox, oy = REGION[r]
        d = (xx >= ox - 6) & (xx < ox + ancho + 6) & (yy >= oy - 6) & (yy < oy + alto + 6)
        if r == 'arriba':
            z = Z0 + (xx - ox) / PX
            v = 0.13 + 0.12 * np.clip((-z - 2.4) / 0.8, 0, 1)
        else:
            y = Y1 - (yy - oy) / PX
            v = np.clip(1.05 - (y + 0.5) * 0.85, 0.12, 1)
            if r in ('izq', 'der'):
                z = Z1 - (xx - ox) / PX if r == 'izq' else Z0 + (xx - ox) / PX
                for eje in (2.31, -1.70):
                    v = v + 0.45 * np.exp(-(((z - eje + 0.75) / 0.55) ** 2 + ((y + 0.15) / 0.45) ** 2))
            if r == 'atras':
                v = v + 0.2
        m[d] = v[d]
    fuerza = {'cristal': .28, 'goma': .8, 'llanta': .7, 'buje': .7, 'bajos': .9, 'capo': .25, 'franja': .6, 'filete': .6, 'cromo': .4, 'letras': .4}
    muestras = xx >= MX - 6
    m = np.clip(m * (0.62 + 0.76 * ruido), 0, 1)
    m[muestras] = 0.5
    for i, nombre in enumerate(MUESTRAS):
        m[muestras & (yy >= MY + i * MT) & (yy < MY + (i + 1) * MT)] = fuerza.get(nombre, 0.5)
    return cv2.merge([(m * 255).astype(np.uint8)] * 3)


if __name__ == '__main__':
    datos = sys.argv[1]
    for i, estilo in enumerate(ESTILOS, 1):
        im = base(estilo)
        if estilo.get('rally'):
            rally(im)
        cv2.imwrite(os.path.join(datos, 'decoraciones', '%d.png' % i), im)
    cv2.imwrite(os.path.join(datos, 'modelo', 'suciedad.png'), suciedad())
