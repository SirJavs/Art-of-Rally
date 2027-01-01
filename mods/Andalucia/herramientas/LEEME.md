# Herramientas de los tramos

Regeneran los archivos de `../datos`. No hacen falta para jugar ni para compilar.

Hacen falta Python 3 con `pip install numpy scipy pillow`, el SDK de .NET 8 y el juego instalado. Desde esta carpeta, para `andalucía`:

```
mkdir trabajo
cd trabajo
python ../trazado.py
python ../paisaje.py
python ../mallas.py
python ../decorado.py
dotnet run --project ../escribir -p:JuegoDir="C:\Program Files (x86)\Steam\steamapps\common\artofrally" -- . ../../datos/tramo
```

Para `hazas llanas`:

```
mkdir trabajo-hazas
cd trabajo-hazas
python ../hazas_trazado.py
python ../hazas_montana.py
python ../hazas_decorado.py
dotnet run --project ../escribir -p:JuegoDir="C:\Program Files (x86)\Steam\steamapps\common\artofrally" -- . ../../datos/hazas-llanas
```

`hazas_trazado.py` también necesita `pip install matplotlib` para dibujar una comparación con el mapa.

Para `lagos de covadonga` hacen falta también `pip install pyproj shapely scikit-learn matplotlib` y tres archivos que no están en el repositorio por su tamaño. Descárgalos en `trabajo-lagos` con estos nombres:

- `relieve.asc`: [relieve del IGN](https://servicios.idee.es/wcs-inspire/mdt?SERVICE=WCS&VERSION=1.0.0&REQUEST=GetCoverage&COVERAGE=Elevacion25830_5&CRS=EPSG:25830&BBOX=331500,4790600,340700,4798800&WIDTH=1840&HEIGHT=1640&FORMAT=ArcGrid) (CC-BY 4.0 scne.es)
- `mapa.osm`: [mapa de OpenStreetMap](https://www.openstreetmap.org/api/0.6/map?bbox=-5.075,43.250,-4.965,43.325) (© OpenStreetMap contributors, ODbL)
- `foto.png`: [foto aérea del PNOA](https://www.ign.es/wms-inspire/pnoa-ma?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=OI.OrthoimageCoverage&STYLES=&SRS=EPSG:25830&BBOX=331500,4790600,340700,4798800&WIDTH=4096&HEIGHT=3651&FORMAT=image/png) (CC-BY 4.0 scne.es)

```
cd trabajo-lagos
python ../lagos_datos.py
python ../lagos_trazado.py
python ../lagos_montana.py
python ../lagos_suelo.py
python ../lagos_decorado.py
dotnet run --project ../escribir -p:JuegoDir="C:\Program Files (x86)\Steam\steamapps\common\artofrally" -- . ../../datos/lagos
```

| Archivo | Qué decide |
| --- | --- |
| `trazado.py` | Recorrido, radios de las curvas y alturas |
| `paisaje.py` | Terreno, arroyo y dónde van olivos, casas y rocas |
| `mallas.py` | Mallas de carretera, terreno, puente y agua; salidas, puertas y puntos de paso. Comprueba que el terreno no tape la carretera |
| `decorado.py` | Forma y colores de cada pieza del decorado, con qué se choca y textura del suelo |
| `piezas.py` | Paleta y piezas del decorado, comunes a todos los tramos |
| `hazas-llanas.gpx` | Recorrido real de partida (© OpenStreetMap contributors, ODbL) |
| `hazas_trazado.py` | Pasa el recorrido a metros, abre las horquillas y suaviza las rampas |
| `hazas_montana.py` | Ladera, río, puente, muros y quitamiedos; salidas, puertas y comprobaciones |
| `hazas_decorado.py` | Árboles, rocas, nieve y casas según la altitud, y textura del suelo |
| `lagos_datos.py` | Lee relieve, mapa y foto, y los pasa a metros desde un mismo origen |
| `lagos_trazado.py` | Une la carretera del mapa, abre lo que no cabe y busca la altura de la calzada en el relieve |
| `lagos_montana.py` | Terreno, lagos, muros y quitamiedos; salidas, puertas, cámaras y comprobaciones |
| `lagos_suelo.py` | Distingue bosque, roca, brezal y pasto en la foto, aprendiendo de las zonas del mapa |
| `lagos_decorado.py` | Árboles, rocas, vacas, edificios del mapa y textura del suelo |
| `escribir/` | Guarda todo con las clases del propio juego y lo vuelve a leer para comprobarlo |

Cualquier cambio en el tramo cambia su huella, así que el juego lo trata como otro distinto.
