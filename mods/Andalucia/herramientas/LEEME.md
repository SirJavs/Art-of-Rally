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

| Archivo | Qué decide |
| --- | --- |
| `trazado.py` | Recorrido, radios de las curvas y alturas |
| `paisaje.py` | Terreno, arroyo y dónde van olivos, casas y rocas |
| `mallas.py` | Mallas de carretera, terreno, puente y agua; salidas, puertas y puntos de paso. Comprueba que el terreno no tape la carretera |
| `decorado.py` | Forma y colores de cada pieza del decorado, con qué se choca y textura del suelo |
| `piezas.py` | Paleta y piezas del decorado, comunes a los dos tramos |
| `hazas-llanas.gpx` | Recorrido real de partida (© OpenStreetMap contributors, ODbL) |
| `hazas_trazado.py` | Pasa el recorrido a metros, abre las horquillas y suaviza las rampas |
| `hazas_montana.py` | Ladera, río, puente, muros y quitamiedos; salidas, puertas y comprobaciones |
| `hazas_decorado.py` | Árboles, rocas, nieve y casas según la altitud, y textura del suelo |
| `escribir/` | Guarda todo con las clases del propio juego y lo vuelve a leer para comprobarlo |

Cualquier cambio en el tramo cambia su huella, así que el juego lo trata como otro distinto.
