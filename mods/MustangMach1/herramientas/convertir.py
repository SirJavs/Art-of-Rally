"""Convierte el Mustang de Sketchfab en el modelo ligero que carga el mod.

Uso: python convertir.py ford_mustang_mach_1_free_model.glb ../datos/modelo/mustang.obj
Necesita numpy y fast-simplification.

Resultado (en metros del juego, +Z hacia delante, origen en el del coche):
  objeto carroceria  material pintura  una sola textura para todo
  objeto faros       material faros    usa el material luminoso del juego
  objeto frenos      material frenos   ídem
  objeto rueda_izq / rueda_der         centradas en su buje
"""
import sys
import numpy as np
import fast_simplification
from glb import load, acc, walk

ESCALA = 0.70
DESPLAZAR = np.array([0.0, -0.0835, -0.062])

# Interior: los cristales son opacos, como en el resto de coches del juego.
FUERA = {'Cube.016', 'Cube.020', 'Plane.005', 'Plane.003', 'Cube.005'}
RUEDAS = {'Plane.004', 'Cylinder.014'}
# Triángulos a los que se reducen las piezas demasiado densas.
REDUCIR = {'Cube.010': 1400, 'Cube.007': 1300, 'Cylinder.001': 900, 'Cube.017': 600, 'Cylinder.009': 260,
           'Cube.012': 420, 'Cylinder.004': 420, 'Cube.021': 900, 'Cube.003': 1300, 'Cylinder.008': 300,
           'Cylinder.002': 360, 'Cube.002': 400, 'Cylinder.012': 400, 'Cube.009': 280, 'Cube.019': 120, 'Cube.023': 240}

# Reparto de la textura: 2048 px, 250 px por unidad del modelo original.
LADO = 2048.0
PX = 250.0
Z0, Z1, Y0, Y1, X1 = -3.32, 3.93, -0.58, 1.10, 1.44
ALTO, LARGO, ANCHO = (Y1 - Y0) * PX, (Z1 - Z0) * PX, 2 * X1 * PX
M = 12.0
REGION = {'izq': (M, M), 'der': (M, 2 * M + ALTO), 'arriba': (M, 3 * M + 2 * ALTO),
          'frente': (M, 4 * M + 2 * ALTO + ANCHO), 'atras': (2 * M + ANCHO, 4 * M + 2 * ALTO + ANCHO)}
# Muestras de color liso, a la derecha de la textura.
MUESTRAS = ['capo', 'franja', 'filete', 'cristal', 'cromo', 'goma', 'llanta', 'negro', 'oro', 'letras',
            'escape', 'matricula', 'bajos', 'naranja', 'rejilla', 'buje']
MX, MY, MT = 1900.0, 12.0, 96.0


def muestra(nombre):
    i = MUESTRAS.index(nombre)
    return MX + MT / 2, MY + MT * i + MT / 2


def color_de(objeto, material):
    """Qué muestra de color corresponde a cada pieza; None = pintura."""
    if objeto in ('Cube.021', 'Cube.024'):
        return {1: 'franja', 10: 'filete', 4: None}[material]
    if objeto == 'Cube' and material == 1 or objeto in ('Cube.003',) and material == 1:
        return 'capo'
    if objeto in ('Cylinder.005', 'Cylinder.006', 'Cube.004', 'Cube.015', 'Plane.001'):
        return 'bajos'
    if objeto == 'Cylinder.004':
        return 'escape'
    if objeto == 'Cube.018':
        return 'matricula'
    if objeto in ('Text', 'Text.001'):
        return 'letras'
    if objeto == 'Cube.022' and material == 11:
        return 'naranja'
    if objeto in ('Cube.008', 'Cube.009'):
        return 'rejilla'
    return {0: 'bajos', 1: 'negro', 2: 'negro', 3: 'cromo', 4: None, 5: 'bajos', 6: 'cromo', 7: 'matricula', 8: 'negro',
            9: 'cristal', 10: 'oro', 11: 'naranja', 13: 'cromo', 14: 'escape'}.get(material, 'negro')


def soldar(v, f, eps=1e-5):
    _, primero, inv = np.unique(np.round(v / eps).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    f = inv.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return v[primero], f


def reducir(v, f, objetivo):
    if len(f) <= objetivo:
        return v, f
    v2, f2 = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=1 - objetivo / len(f), agg=4)
    return soldar(v2.astype(float), f2.astype(int))


def normales(v, f, angulo=38):
    """Normal por esquina: suaviza salvo en aristas marcadas."""
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    u = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
    caras = [[] for _ in range(len(v))]
    for i, t in enumerate(f):
        for k in t:
            caras[k].append(i)
    c = np.cos(np.radians(angulo))
    out = np.empty((len(f), 3, 3))
    for i, t in enumerate(f):
        for j, k in enumerate(t):
            q = np.array(caras[k])
            s = n[q[u[q] @ u[i] > c]].sum(0)
            l = np.linalg.norm(s)
            out[i, j] = s / l if l > 1e-12 else u[i]
    return out


def visibles(T, tapan):
    """Triángulos que se ven desde algún ángulo exterior; el resto (caras interiores) se descarta."""
    rng = np.random.default_rng(1)
    paso = 0.018

    def puntos(Q, minimo):
        area = np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1) / 2
        n = np.maximum(minimo, np.ceil(area / paso ** 2 * 5)).astype(int)
        de = np.repeat(np.arange(len(Q)), n)
        a, b = rng.random(len(de)), rng.random(len(de))
        m = a + b > 1
        a[m], b[m] = 1 - a[m], 1 - b[m]
        return Q[de, 0] + a[:, None] * (Q[de, 1] - Q[de, 0]) + b[:, None] * (Q[de, 2] - Q[de, 0]), de

    P, de = puntos(T, 4)
    R, _ = puntos(tapan, 1)
    todo = np.concatenate([P, R])
    vistos = np.zeros(len(T), bool)
    for elevacion in (-25, 0, 20, 45, 70, 90):
        for giro in range(0, 360, 360 if elevacion == 90 else 20):
            e, g = np.radians(elevacion), np.radians(giro)
            hacia = np.array([np.sin(g) * np.cos(e), np.sin(e), np.cos(g) * np.cos(e)])
            dcha = np.array([np.cos(g), 0, -np.sin(g)])
            sube = np.cross(hacia, dcha)
            x = np.floor((todo @ dcha + 6) / paso).astype(int)
            y = np.floor((todo @ sube + 6) / paso).astype(int)
            z = todo @ hacia
            ancho = int(12 / paso) + 1
            clave = y * ancho + x
            fondo = np.full(ancho * ancho, -99.0)
            np.maximum.at(fondo, clave, z)
            bien = z[:len(P)] > fondo[clave[:len(P)]] - 0.03
            vistos[de[bien]] = True
    # Se conserva también el borde vecino, para no abrir huecos.
    claves = np.unique(np.round(T.reshape(-1, 3), 4), axis=0, return_inverse=True)[1].reshape(-1, 3)
    usados = np.zeros(claves.max() + 1, bool)
    usados[claves[vistos]] = True
    return vistos | (usados[claves].sum(1) >= 2)


def uv_pintura(T, N):
    """Proyección en caja: laterales, techo, frente y zaga."""
    m = N.mean(1)
    uv = np.empty((len(T), 3, 2))
    ax = np.abs(m)
    lado = (ax[:, 0] >= ax[:, 1] * 0.75) & (ax[:, 0] >= ax[:, 2] * 0.9)
    arriba = ~lado & (ax[:, 1] >= ax[:, 2] * 0.8)
    for i in range(len(T)):
        x, y, z = T[i].T
        if lado[i]:
            r = 'izq' if m[i, 0] > 0 else 'der'
            a, b = ((Z1 - z) if r == 'izq' else (z - Z0)), Y1 - y
        elif arriba[i]:
            r, a, b = 'arriba', z - Z0, x + X1
        else:
            r = 'frente' if m[i, 2] > 0 else 'atras'
            a, b = ((x + X1) if r == 'frente' else (X1 - x)), Y1 - y
        ox, oy = REGION[r]
        uv[i, :, 0], uv[i, :, 1] = ox + a * PX, oy + b * PX
    return uv


def tapa_bajos():
    """El modelo original trae un hueco en el bajo de la puerta."""
    v = np.array([[x, y, z] for x in (1.27, -1.27) for y, z in ((-0.44, -0.66), (-0.44, -0.22), (-0.18, -0.22), (-0.18, -0.66))])
    return v, np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7]])


def neumatico(radio=0.503, lados=40):
    """Neumático torneado; el original gasta 20.000 triángulos por rueda en el dibujo."""
    perfil = [(-0.150, 0.415), (-0.172, 0.440), (-0.176, 0.470), (-0.166, 0.494), (-0.140, radio)]
    perfil += [(-x, r) for x, r in reversed(perfil)]
    a = np.arange(lados) * 2 * np.pi / lados
    v = np.array([[x, r * np.cos(t), r * np.sin(t)] for t in a for x, r in perfil])
    n, f = len(perfil), []
    for i in range(lados):
        for j in range(n - 1):
            p, q = i * n + j, ((i + 1) % lados) * n + j
            f += [[p, q, p + 1], [p + 1, q, q + 1]]
    f = np.array(f)
    m = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    c = v[f].mean(1)
    if (m[:, 1:] * c[:, 1:]).sum() < 0:
        f = f[:, [0, 2, 1]]
    return v, f


def convertir(ruta):
    J, B = load(ruta)
    piezas, sueltas = [], []
    for camino, matriz, malla in walk(J):
        objeto = camino[-2]
        if objeto in FUERA:
            continue
        for pr in J['meshes'][malla]['primitives']:
            v = acc(J, B, pr['attributes']['POSITION']) @ matriz[:3, :3].T + matriz[:3, 3]
            f = acc(J, B, pr['indices']).reshape(-1, 3).astype(int)
            v, f = soldar(v, f)
            (sueltas if objeto in RUEDAS else piezas).append((objeto, pr['material'], v, f))

    piezas.append(('Tapa', 4) + tapa_bajos())
    salida = {}

    def anadir(nombre, material, v, f, muestra_color, uvs=None):
        N = normales(v, f)
        T = v[f]
        if uvs is None:
            uvs = uv_pintura(T, N) if muestra_color is None else np.tile(np.array(muestra(muestra_color)), (len(f), 3, 1))
        salida.setdefault((nombre, material), []).append((T, N, uvs))

    for objeto, material, v, f in piezas:
        if objeto in REDUCIR:
            total = sum(len(p[3]) for p in piezas if p[0] == objeto)
            v, f = reducir(v, f, max(8, int(REDUCIR[objeto] * len(f) / total)))
        if material in (16, 17):
            anadir('faros', 'faros', v, f, 'cristal')
        elif material == 15:
            anadir('frenos', 'frenos', v, f, 'cristal')
        else:
            anadir('carroceria', 'pintura', v, f, color_de(objeto, material))

    # Las dos ruedas delanteras sirven también para las traseras.
    todos = np.concatenate([v[f].reshape(-1, 3) for o, m, v, f in sueltas if o == 'Plane.004'])
    datos = {}
    for nombre, signo in (('rueda_izq', 1), ('rueda_der', -1)):
        cerca = todos[(todos[:, 0] * signo > 0) & (todos[:, 2] > 0)]
        centro = (cerca.min(0) + cerca.max(0)) / 2
        datos[nombre] = (centro, (cerca[:, 1].max() - cerca[:, 1].min()) / 2)
        anadir(nombre, 'pintura', *neumatico(), 'goma')
        for objeto, material, v, f in sueltas:
            if objeto == 'Plane.004':
                continue
            c = v[f].mean(1)
            g = f[(c[:, 0] * signo > 0) & (c[:, 2] > 0)]
            usados = np.unique(g)
            mapa = np.zeros(len(v), int)
            mapa[usados] = np.arange(len(usados))
            w, g = v[usados] - centro, mapa[g]
            w, g = reducir(w, g, {12: 1500, 1: 260}[material])
            anadir(nombre, 'pintura', w, g, {12: 'llanta', 1: 'buje'}[material])
    detras = todos[todos[:, 2] < 0]
    eje_tras = (detras[:, 2].min() + detras[:, 2].max()) / 2
    c, radio = datos['rueda_izq']
    ejes = dict(delantero=c[2] * ESCALA + DESPLAZAR[2], trasero=eje_tras * ESCALA + DESPLAZAR[2],
                via=(c[0] - datos['rueda_der'][0][0]) * ESCALA, radio=radio * ESCALA, alto=c[1] * ESCALA + DESPLAZAR[1])

    final = {}
    for (nombre, material), trozos in salida.items():
        T, N, U = (np.concatenate(x) for x in zip(*trozos))
        if nombre == 'carroceria':
            v = visibles(T, np.concatenate([w[f] for _, _, w, f in sueltas]))
            T, N, U = T[v], N[v], U[v]
        T = T * ESCALA + (0 if nombre.startswith('rueda') else DESPLAZAR)
        final[nombre] = (material, T, N, U / LADO)
    return final, ejes


def escribir(ruta, final):
    lineas = ['# Ford Mustang Mach 1 (free model), de Aidan6604 (https://sketchfab.com/Aidan6604)',
              '# https://sketchfab.com/3d-models/ford-mustang-mach-1-free-model-f16c3daf03e84b49b4075d51767226dd',
              '# Licencia CC BY 4.0. Modificado: escalado, aligerado, sin interior y con textura nueva.']
    nv = nt = nn = 0
    for nombre, (material, T, N, U) in final.items():
        lineas.append('o ' + nombre)
        listas = []
        for datos, etiqueta, dec in ((T, 'v', 4), (U, 'vt', 5), (N, 'vn', 3)):
            q = np.round(datos.reshape(-1, datos.shape[-1]).astype(float), dec)
            if etiqueta == 'vt':
                q[:, 1] = np.round(1 - q[:, 1], dec)
            u, inv = np.unique(q, axis=0, return_inverse=True)
            listas.append((len(u), inv.reshape(-1, 3)))
            lineas += [etiqueta + ' ' + ' '.join('%g' % (x + 0.0) for x in fila) for fila in u]
        lineas.append('usemtl ' + material)
        (cv, iv), (ct, it), (cn, i_n) = listas
        for a, b, c in zip(iv + nv + 1, it + nt + 1, i_n + nn + 1):
            lineas.append('f ' + ' '.join('%d/%d/%d' % x for x in zip(a, b, c)))
        nv, nt, nn = nv + cv, nt + ct, nn + cn
    open(ruta, 'w', encoding='utf-8', newline='\n').write('\n'.join(lineas) + '\n')


if __name__ == '__main__':
    final, ejes = convertir(sys.argv[1])
    escribir(sys.argv[2], final)
    print({k: len(v[1]) for k, v in final.items()}, 'total', sum(len(v[1]) for v in final.values()))
    print({k: round(float(v), 4) for k, v in ejes.items()})
