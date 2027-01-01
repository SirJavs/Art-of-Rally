"""Prepara los archivos de una versión del mod para publicarla en GitHub.

Uso, después de compilar el mod:  python empaquetar.py
Deja en «publicar» el zip que descarga el instalador y las novedades, sacadas del historial del README."""
import hashlib,os,re,sys,zipfile
AQUI=os.path.dirname(os.path.abspath(__file__)); RAIZ=os.path.dirname(AQUI); MOD=os.path.join(RAIZ,'mods','Andalucia'); SALIDA=os.path.join(MOD,'bin','Release')
version=re.search(r'<Version>([\d.]+)</Version>',open(os.path.join(MOD,'Andalucia.csproj'),encoding='utf8').read())[1]
dll=open(os.path.join(SALIDA,'Andalucia.dll'),'rb').read()
if (version+'.0').encode('utf-16-le') not in dll: sys.exit(f'La DLL compilada no es la {version}: compila el mod antes de empaquetar.')
seccion=open(os.path.join(RAIZ,'README.md'),encoding='utf8').read().split('\n## Andalucía\n')[1].split('\n## ')[0]
nota=re.search(rf'^- \*\*{re.escape(version)}\*\*: (.+)$',seccion,re.M)
if not nota: sys.exit(f'Falta la {version} en el historial del README.')
novedades=nota[1][0].upper()+nota[1][1:].replace('`','')+'\n\nRelieve y foto aérea: CC-BY 4.0 scne.es. Mapas: © OpenStreetMap contributors (ODbL).\n'
destino=os.path.join(AQUI,'publicar'); os.makedirs(destino,exist_ok=True); zp=os.path.join(destino,f'Andalucia-{version}.zip')
with zipfile.ZipFile(zp,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for c,_,fs in sorted(os.walk(SALIDA)):
        for f in sorted(fs): r=os.path.join(c,f); z.write(r,'Andalucia/'+os.path.relpath(r,SALIDA).replace(os.sep,'/'))
open(os.path.join(destino,'novedades.md'),'w',encoding='utf8').write(novedades)
print(f'andalucia-v{version}: {zp}, {os.path.getsize(zp)/1048576:.1f} MB, sha256 {hashlib.sha256(open(zp,"rb").read()).hexdigest()}'); print(novedades)
