# Herramientas del tramo

Regeneran los archivos de `../datos/tramo`. No hacen falta para jugar ni para compilar.

Hacen falta Python 3 con `pip install numpy scipy pillow`, el SDK de .NET 8 y el juego instalado. Desde esta carpeta:

```
mkdir trabajo
cd trabajo
python ../trazado.py
python ../paisaje.py
python ../mallas.py
python ../decorado.py
dotnet run --project ../escribir -p:JuegoDir="C:\Program Files (x86)\Steam\steamapps\common\artofrally" -- . ../../datos/tramo
```

| Archivo | Qué decide |
| --- | --- |
| `trazado.py` | Recorrido, radios de las curvas y alturas |
| `paisaje.py` | Terreno, arroyo y dónde van olivos, casas y rocas |
| `mallas.py` | Mallas de carretera, terreno, puente y agua; salidas, puertas y puntos de paso. Comprueba que el terreno no tape la carretera |
| `decorado.py` | Forma y colores de cada pieza del decorado, con qué se choca y textura del suelo |
| `escribir/` | Guarda todo con las clases del propio juego y lo vuelve a leer para comprobarlo |

Cualquier cambio en el tramo cambia su huella, así que el juego lo trata como otro distinto.
