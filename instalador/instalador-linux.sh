#!/usr/bin/env bash
# Instala y actualiza los tramos de España para art of rally en Linux (juego nativo o con Proton).
# Uso:  bash instalador-linux.sh [--juego RUTA] [--nativo|--proton] [--desinstalar] [--si]
# Para actualizar, se ejecuta otra vez: busca la última versión publicada en GitHub.
set -euo pipefail
IFS= read -r -d '' CODIGO <<'PYTHON' || true
import argparse, hashlib, io, json, os, re, shutil, struct, sys, urllib.error, urllib.request, zipfile

MOD, ETIQUETA, APPID = 'Andalucia', 'andalucia-v', '550320'
PAGINA = 'https://github.com/SirJavs/Art-of-Rally/releases'
API = os.environ.get('TRAMOS_API', 'https://api.github.com/repos/SirJavs/Art-of-Rally/releases?per_page=100')
BEP = 'https://github.com/BepInEx/BepInEx/releases/download/v5.4.23.6/'
# BepInEx va fijado a la versión con la que se prueba el mod, con la huella de sus archivos oficiales.
CARGADOR = {
    'nativo': (BEP + 'BepInEx_linux_x64_5.4.23.6.zip', 'f8ac87a97fb1ef85451c04ace1fddb7dd7eb0b079c179b989d6bc462c98bd365', ['run_bepinex.sh', 'libdoorstop.so'], './run_bepinex.sh %command%'),
    'proton': (BEP + 'BepInEx_win_x64_5.4.23.6.zip', '6c57a714a892efb4e9e1fef63d608a3391f30ec984031c465404e4ee381a0755', ['winhttp.dll'], 'WINEDLLOVERRIDES="winhttp=n,b" %command%'),
}
color = sys.stdout.isatty()
c = lambda n, t: f'\033[{n}m{t}\033[0m' if color else t


class Aviso(Exception):
    """Fallo que se puede contar tal cual."""


def bien(t): print('  ' + c(32, 'OK') + '  ' + t)
def nota(t): print('  ' + c(33, '!!') + '  ' + t)


def preguntar(t, defecto):
    if A.si or not sys.stdin.isatty(): return defecto
    r = input(f'  {t} [{"S/n" if defecto else "s/N"}] ').strip().lower()
    return defecto if not r else r[0] in 'sy'


# ---------------------------------------------------------------- juego
def es_el_juego(d): return bool(d) and os.path.isdir(os.path.join(d, 'artofrally_Data'))


def buscar():
    casa = os.path.expanduser('~')
    for r in ('.local/share/Steam', '.steam/steam', '.steam/root', '.var/app/com.valvesoftware.Steam/.local/share/Steam', 'snap/steam/common/.local/share/Steam'):
        raiz = os.path.join(casa, r); bibliotecas = [raiz]; lista = os.path.join(raiz, 'steamapps', 'libraryfolders.vdf')
        if os.path.isfile(lista): bibliotecas += re.findall(r'"path"\s+"([^"]+)"', open(lista, encoding='utf8', errors='replace').read())
        for b in bibliotecas:
            nombre, ficha = 'artofrally', os.path.join(b, 'steamapps', f'appmanifest_{APPID}.acf')
            if os.path.isfile(ficha): nombre = (re.findall(r'"installdir"\s+"([^"]+)"', open(ficha, encoding='utf8', errors='replace').read()) or [nombre])[0]
            d = os.path.join(b, 'steamapps', 'common', nombre)
            if es_el_juego(d): return os.path.realpath(d)


def abierto():
    for p in filter(str.isdigit, os.listdir('/proc')):
        if int(p) == os.getpid(): continue
        try: orden = open(f'/proc/{p}/cmdline', 'rb').read().split(b'\0')
        except OSError: continue
        # Con Proton la ruta es de Windows (Z:\...), y el ejecutable puede no ser el primer argumento.
        if any(re.split(rb'[/\\]', a)[-1].lower() in (b'artofrally.x64', b'artofrally.exe') for a in orden[:4]): return True
    return False


def exigir_cerrado():
    if abierto(): raise Aviso('El juego está abierto. Ciérralo y vuelve a intentarlo.')


def version_dll(ruta):
    """Número de versión guardado en la DLL, o None si no existe."""
    if not os.path.isfile(ruta): return None
    d = open(ruta, 'rb').read(); i = d.find(struct.pack('<I', 0xFEEF04BD))
    if i < 0: return None
    alto, bajo = struct.unpack_from('<II', d, i + 8); return (alto >> 16, alto & 65535, bajo >> 16)


texto_v = lambda v: '.'.join(map(str, v))


# ---------------------------------------------------------------- descargas
def descargar(url, que=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Instalador-Tramos-de-Espana'}), timeout=30) as r:
        total = int(r.headers.get('Content-Length') or 0); o = io.BytesIO()
        while True:
            t = r.read(1 << 18)
            if not t: break
            o.write(t)
            if que and color and total: print(f'\r  ..  {que}: {o.tell() * 100 // total} %', end='', flush=True)
        if que and color and total: print('\r' + ' ' * 60 + '\r', end='')
        if total and o.tell() != total: raise OSError('descarga incompleta')
        return o.getvalue()


def comprobado(url, que, huella):
    try: d = descargar(url, que)
    except OSError as e: raise Aviso(f'La descarga se ha cortado. No se ha cambiado nada; vuelve a intentarlo.\n  ({e})')
    if hashlib.sha256(d).hexdigest() != huella.lower(): raise Aviso('El archivo descargado no coincide con el publicado, así que no se ha instalado. Vuelve a intentarlo.')
    bien(que + ' (comprobado)'); return d


def ultima():
    try: lista = json.loads(descargar(API))
    except urllib.error.HTTPError as e:
        raise Aviso('GitHub limita las consultas por hora y ya se han agotado. Prueba dentro de un rato.' if e.code == 403 else f'GitHub ha respondido con un error ({e.code}).')
    except (OSError, ValueError) as e: raise Aviso(f'No se ha podido consultar GitHub. Comprueba la conexión a internet.\n  ({e})')
    mejor = None
    for p in lista:   # el repositorio tiene más mods: los tramos se reconocen por la etiqueta
        m = re.fullmatch(re.escape(ETIQUETA) + r'(\d+)\.(\d+)(?:\.(\d+))?', p['tag_name'])
        if not m or p['draft'] or p['prerelease']: continue
        v = tuple(int(x or 0) for x in m.groups()); z = next((a for a in p['assets'] if a['name'].lower().endswith('.zip')), None)
        # Sin huella no se puede comprobar la descarga, así que esa versión no cuenta.
        if z and (z.get('digest') or '').startswith('sha256:') and (mejor is None or v > mejor[0]): mejor = (v, z['browser_download_url'], z['digest'][7:], (p.get('body') or '').strip())
    if not mejor: raise Aviso('Todavía no hay ninguna versión publicada.\n  ' + PAGINA)
    return mejor


# ---------------------------------------------------------------- instalar
def extraer(datos, destino, pisar):
    raiz = os.path.realpath(destino)
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        for e in z.infolist():
            ruta = os.path.realpath(os.path.join(raiz, e.filename))
            if '\\' in e.filename or not ruta.startswith(raiz + os.sep): raise Aviso('El archivo descargado contiene rutas no válidas.')
            if e.is_dir() or (not pisar and os.path.exists(ruta)): continue
            os.makedirs(os.path.dirname(ruta), exist_ok=True)
            with z.open(e) as de, open(ruta, 'wb') as a: shutil.copyfileobj(de, a)


def recuperar(destino, anterior):
    """Si una instalación anterior se cortó a medias, devuelve a su sitio la versión que había."""
    if not os.path.isdir(anterior): return
    if os.path.isdir(destino): shutil.rmtree(anterior)
    else: os.rename(anterior, destino)


def borrar(d):
    if os.path.isdir(d): shutil.rmtree(d)


def instalar(juego, modo, v, url, huella):
    exigir_cerrado(); bep = os.path.join(juego, 'BepInEx'); zb, hb, piezas, _ = CARGADOR[modo]
    falta = not all(os.path.isfile(os.path.join(juego, f)) for f in piezas + ['BepInEx/core/BepInEx.dll'])
    # Primero se descarga y se comprueba todo; hasta entonces no se toca el juego.
    cargador = comprobado(zb, 'BepInEx 5.4.23.6', hb) if falta else None
    datos = comprobado(url, 'Tramos ' + texto_v(v), huella); exigir_cerrado()
    if cargador: extraer(cargador, juego, False)
    if modo == 'nativo':
        g = os.path.join(juego, 'run_bepinex.sh'); t = open(g, encoding='utf8').read(); n = re.sub(r'^executable_name=""', 'executable_name="artofrally.x64"', t, flags=re.M)
        if n != t: open(g, 'w', encoding='utf8').write(n)
        os.chmod(g, os.stat(g).st_mode | 0o100)
    # Fuera de «plugins»: BepInEx cargaría también las copias que encontrara dentro.
    destino, nueva, anterior = os.path.join(bep, 'plugins', MOD), os.path.join(bep, MOD + '.nuevo'), os.path.join(bep, MOD + '.anterior')
    os.makedirs(os.path.join(bep, 'plugins'), exist_ok=True); recuperar(destino, anterior); borrar(nueva)
    try:
        extraer(datos, nueva, True)
        if version_dll(os.path.join(nueva, MOD, MOD + '.dll')) != v: raise Aviso('La versión publicada está mal empaquetada. No se ha cambiado nada.')
        if os.path.isdir(destino): os.rename(destino, anterior)
        try: os.rename(os.path.join(nueva, MOD), destino)
        except BaseException: recuperar(destino, anterior); raise
    finally: borrar(nueva)
    borrar(anterior)


def opciones_puestas(modo):
    clave = 'run_bepinex.sh' if modo == 'nativo' else 'winhttp'; casa = os.path.expanduser('~')
    for r in ('.local/share/Steam', '.steam/steam', '.var/app/com.valvesoftware.Steam/.local/share/Steam'):
        u = os.path.join(casa, r, 'userdata')
        for d in os.listdir(u) if os.path.isdir(u) else []:
            f = os.path.join(u, d, 'config', 'localconfig.vdf')
            if not os.path.isfile(f): continue
            # Solo cuenta si está en el apartado de este juego.
            for m in re.finditer(r'"%s"\s*\{' % APPID, open(f, encoding='utf8', errors='replace').read()):
                n, i = 1, m.end()
                while n and i < len(m.string): n += {'{': 1, '}': -1}.get(m.string[i], 0); i += 1
                if clave in m.string[m.end():i]: return True
    return False


def principal():
    print('\n  ' + c(1, 'Tramos de España para art of rally') + '\n')
    juego = os.path.realpath(os.path.expanduser(A.juego)) if A.juego else buscar()
    if not juego and sys.stdin.isatty():
        nota('No encuentro el juego. En Steam: Propiedades > Archivos instalados > Explorar.'); juego = os.path.expanduser(input('  Ruta de la carpeta del juego: ').strip().strip('"\''))
    if not es_el_juego(juego): raise Aviso('No encuentro el juego. Indica su carpeta con --juego RUTA.')
    bien('Juego: ' + juego); destino = os.path.join(juego, 'BepInEx', 'plugins', MOD); hay = version_dll(os.path.join(destino, MOD + '.dll'))
    if A.desinstalar:
        exigir_cerrado(); borrar(os.path.join(juego, 'BepInEx', MOD + '.anterior'))
        if os.path.isdir(destino): borrar(destino); bien('Tramos desinstalados. BepInEx y los demás mods se quedan como están.')
        else: nota('No estaban instalados.')
        return
    nativo, windows = (os.path.isfile(os.path.join(juego, f)) for f in ('artofrally.x64', 'artofrally.exe'))
    if A.modo: modo = A.modo
    elif nativo and windows: modo = 'proton' if preguntar('Están las versiones de Linux y de Windows. ¿Usas Proton?', False) else 'nativo'
    elif nativo or windows: modo = 'nativo' if nativo else 'proton'
    else: raise Aviso('No encuentro el ejecutable del juego.')
    bien('Modo: ' + ('Linux nativo' if modo == 'nativo' else 'Proton')); v, url, huella, novedades = ultima()
    bien('Instalada: ' + (texto_v(hay) if hay else 'ninguna') + '   Disponible: ' + texto_v(v))
    if hay and hay >= v:
        if not preguntar('Ya tienes la última versión. ¿Reinstalar?', False): return
    elif novedades: print('\n' + '\n'.join('      ' + l for l in novedades.splitlines()) + '\n')
    if not (hay and hay >= v) and not preguntar('¿Actualizar?' if hay else '¿Instalar?', True): return
    instalar(juego, modo, v, url, huella); bien(('Actualizado a la ' if hay else 'Instalada la ') + texto_v(v))
    if not opciones_puestas(modo):
        nota('Falta un paso, solo la primera vez. En Steam: art of rally > Propiedades > General > Opciones de lanzamiento:'); print('\n      ' + c(1, CARGADOR[modo][3]) + '\n')
    print('\n  Abre el juego y, en contrarreloj, busca el país «españa».\n  Si algo falla, envía ' + os.path.join(juego, 'BepInEx', 'LogOutput.log') + '\n')


p = argparse.ArgumentParser(prog='instalador-linux.sh', description='Instala y actualiza los tramos de España para art of rally.')
p.add_argument('--juego', help='carpeta del juego, si no la encuentra'); p.add_argument('--nativo', dest='modo', action='store_const', const='nativo', help='juego de Linux'); p.add_argument('--proton', dest='modo', action='store_const', const='proton', help='juego de Windows con Proton')
p.add_argument('--desinstalar', action='store_true', help='quita los tramos'); p.add_argument('--si', action='store_true', help='no pregunta nada'); A = p.parse_args()
try: principal()
except Aviso as e: print('\n  ' + c(31, 'No se ha podido completar. ') + str(e) + '\n'); sys.exit(1)
except PermissionError as e: print('\n  ' + c(31, 'Sin permiso para escribir: ') + str(e.filename) + '\n'); sys.exit(1)
except (KeyboardInterrupt, EOFError): print('\n  Cancelado.\n'); sys.exit(130)
PYTHON
if command -v python3 >/dev/null 2>&1; then exec python3 -c "$CODIGO" "$@"; fi
# NixOS no trae Python de serie, pero puede usarlo sin instalarlo.
if command -v nix-shell >/dev/null 2>&1; then
  T="$(mktemp)"; trap 'rm -f "$T"' EXIT; printf '%s' "$CODIGO" >"$T"
  nix-shell -p python3 --run "$(printf '%q ' python3 "$T" "$@")"; exit
fi
echo "Hace falta Python 3. Instálalo con el gestor de paquetes de tu distribución y vuelve a probar."; exit 1
