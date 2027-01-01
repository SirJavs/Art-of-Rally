# Mods para art of rally

Colección de mods para [art of rally](https://artofrally.com/), hechos como plugins de BepInEx.

## Mods

| Mod | Versión | Estado | Qué hace |
| --- | --- | --- | --- |
| [Mustang Mach 1](#mustang-mach-1) | 0.2.0 | En pruebas | Añade un Ford Mustang Mach 1 de 1969 al Grupo 2 |
| [Andalucía](#andalucía) | 0.4.0 | En pruebas | Añade tres tramos españoles: uno de tierra, la subida a Hazas Llanas y la de los Lagos de Covadonga |

## Requisitos

- art of rally para Windows (Steam). El juego usa Unity 2019.4.38 (Mono).
- [BepInEx 5.4](https://github.com/BepInEx/BepInEx/releases) x64. Entorno de referencia: 5.4.23.6.

## Instalación

1. Cierra el juego.
2. Si no tienes BepInEx, descomprímelo en la carpeta del juego, junto a `artofrally.exe`, y abre el juego una vez para que cree sus carpetas.
3. Copia la carpeta del mod en `BepInEx/plugins/`.
4. Abre el juego. En `BepInEx/LogOutput.log` debe aparecer una línea `Loading [nombre del mod]`.

Los tramos de Andalucía tienen además un [instalador](#instalador) que hace todo esto y los actualiza.

Para quitar un mod, cierra el juego y borra su carpeta de `BepInEx/plugins/`.

## Mustang Mach 1

Añade un coche nuevo al final del Grupo 2, desbloqueado desde el principio. No sustituye a ninguno.

| | |
| --- | --- |
| Nombre en el juego | `mustang mach 1` |
| Motor | V8 atmosférico, 335 CV (428 Cobra Jet) |
| Transmisión | Trasera, 4 marchas (2.32 / 1.69 / 1.29 / 1.00) |
| Carácter | Más peso, par y velocidad punta que el resto del grupo; cuesta más frenarlo y girarlo |

La potencia de la ficha es la del coche real. La potencia y el peso de `fisica.txt` están en la escala interna del juego, que no usa valores reales: en ella, un Grupo 2 normal pesa 700 y tiene 350 de potencia, y el Mustang 1050 y 600.

### Carrocería y decoraciones

El coche lleva su propia carrocería, ruedas, faros y luces de freno, y se ensucia como los demás. Trae siete decoraciones: rojo, blanco, azul, amarillo, verde, negro y una de rally con el dorsal 69. El sonido es el del V8 del juego en un tono más grave.

El humo y las zonas de choque se basan en los de "the zetto" (Grupo 3), adaptados al tamaño del Mustang.

### Personalización

| Qué | Dónde | Cuándo se aplica |
| --- | --- | --- |
| Física | `MustangMach1/fisica.txt` | Al cargar el siguiente tramo |
| Decoraciones | `MustangMach1/decoraciones/1.png` a `7.png` | Al reiniciar el juego |
| Altura de la carrocería | `BepInEx/config/es.sirjavs.artofrally.mustangmach1.cfg` | Al reiniciar el juego |

### Clasificaciones y partidas guardadas

- Los tiempos hechos con este coche no se suben a las clasificaciones online ni se guardan como récord local. En los eventos diarios y semanales, por tanto, no puntúan.
- Kilómetros, eventos y podios se guardan en la configuración del mod, no en Steam.
- En la partida se guarda un coche del juego en su lugar. Si quitas el mod a mitad de temporada, sigues con "the esky v1".

### Créditos

Modelo 3D: [Ford Mustang Mach 1 (free model)](https://sketchfab.com/3d-models/ford-mustang-mach-1-free-model-f16c3daf03e84b49b4075d51767226dd), de [Aidan6604](https://sketchfab.com/Aidan6604), con licencia [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/). Está modificado: los cambios se detallan en `CREDITOS.txt`. Si redistribuyes el mod, conserva ese archivo.

### Historial

- **0.2.0**: carrocería y ruedas propias, siete decoraciones, suciedad, faros y luces de freno. Física retocada para las nuevas ruedas.
- **0.1.0**: primera versión, con la carrocería prestada de "the zetto".

## Andalucía

Añade un país nuevo, `españa`, con tres tramos. Van de un punto a otro y se corren en los dos sentidos. No sustituyen a ninguno.

| Tramo | Firme | Longitud | Carácter |
| --- | --- | --- | --- |
| `andalucía` | Tierra | 5,5 km | Inventado: olivares, pueblo blanco y cortijos |
| `hazas llanas` | Asfalto | 8,0 km | Carretera real de Güéjar Sierra hacia Sierra Nevada, con 709 m de desnivel |
| `lagos de covadonga` | Asfalto | 12,4 km | Carretera real CO-4, de Covadonga al lago Ercina, con el relieve oficial |

Como en los demás tramos, si te alejas de la carretera el juego te devuelve a ella con penalización.

### andalucía

El recorrido pasa por olivares, un pueblo blanco con su iglesia, una cresta con pinos, un puente y varios cortijos.

| Sección | Longitud | Carácter |
| --- | --- | --- |
| Olivar | 1.610 m | Rápida, con rasantes suaves |
| Horquillas | 830 m | Subida con curvas muy cerradas |
| Pueblo | 520 m | Estrecha, con ángulos rectos |
| Cresta | 970 m | La más rápida, con cambios de rasante |
| Bajada al arroyo | 680 m | Frenadas cuesta abajo |
| Cortijo | 900 m | Puente y final rápido |

### hazas llanas

Sale junto al puente del Genil y termina en el alto, a 1.677 m. Sube al 9 % de media, con rampas cortas de hasta el 19 %. Cambia con la altura: chopos en el río, encinas, pinar y, arriba, piedra y nieve. La nieve es decorado: la calzada está siempre limpia.

Qué es real y qué no:

- **Real**: el recorrido y las alturas de la carretera, sacados de OpenStreetMap con BRouter. La separación media con el mapa es de 0,6 m.
- **Retocado**: las horquillas más cerradas están algo abiertas (5 m como mucho) para poder tomarlas, y las rampas, suavizadas.
- **Inventado**: el relieve de la ladera, los últimos 250 m antes del puente, las casas, los árboles y las protecciones.

Trazado: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), con licencia [ODbL](https://opendatacommons.org/licenses/odbl/). El recorrido de partida está en `herramientas/hazas-llanas.gpx`. Si redistribuyes el tramo, conserva esta mención.

### lagos de covadonga

La CO-4, de la glorieta de Covadonga (226 m) al lago Ercina (1.123 m). Empieza entre bosque, sale a la ladera de la Huesera (kilómetro 5, al 13 % de media), sigue entre caliza y pastos con vacas, y bordea el lago Enol antes de la meta. La rampa máxima es del 16 %.

Qué es real y qué no:

- **Real**: el trazado, a 0,2 m de media del mapa; las alturas de la carretera; el relieve, con datos cada 5 m; el contorno y el nivel de los lagos; la planta y el sitio de 106 edificios; y dónde hay bosque, pasto, brezal y roca, según el mapa y la foto aérea.
- **Retocado**: la calzada mide 8 m, algo más que la real. Una curva, en el kilómetro 2,8, está abierta 1,6 m. Cuatro edificios pegados a la carretera están apartados entre 1 y 4 m.
- **Aproximado**: cada árbol y cada roca, la altura y los colores de los edificios, la basílica (de diseño simplificado) y los muros y quitamiedos, puestos donde el terreno cae. No están los ríos ni los arroyos.

Fuentes, que hay que citar si redistribuyes el tramo:

- Relieve (MDT05) y foto aérea (PNOA): Instituto Geográfico Nacional, [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) scne.es. Datos modificados.
- Carretera, lagos, edificios y usos del suelo: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL](https://opendatacommons.org/licenses/odbl/).

### Instalador

Descárgalo de la [página de versiones](https://github.com/SirJavs/Art-of-Rally/releases):

- **Windows**: abre `Instalador-Tramos-de-Espana.exe`.
- **Linux**, con el juego nativo o con Proton: ejecuta `bash instalador-linux.sh`. Necesita Python 3 (en NixOS lo consigue solo). La primera vez te dirá qué opciones de lanzamiento poner en Steam.

Encuentra el juego en tus bibliotecas de Steam, instala BepInEx si falta y pone los tramos.

Para actualizar, abre el mismo archivo: compara tu versión con la última publicada y, si hay una nueva, ofrece instalarla. Comprueba cada descarga antes de tocar nada y, si algo falla, deja la versión que tenías. También desinstala (en Linux, con `--desinstalar`), sin tocar BepInEx ni los demás mods.

El de Windows no está firmado, así que Windows puede avisar la primera vez: «Más información» y «Ejecutar de todas formas».

### Cómo jugarlos

En contrarreloj o en rally personalizado, elige el país `españa`, el último de la lista. Climas: mañana, tarde, atardecer, lluvia, noche y niebla.

- Los tiempos no se suben a las clasificaciones online, así que la tabla del menú sale vacía.
- No aparece en el modo carrera ni en conducción libre.
- Es independiente del mod multijugador: de momento no se puede elegir en sus carreras.

### Cómo funciona

El juego conserva un cargador de tramos propios que ya no usa. El mod le da la ficha de cada tramo y el juego lo monta por su cuenta. Los archivos están en `datos/tramo` (andalucía), `datos/hazas-llanas` y `datos/lagos`, y se regeneran con lo que hay en `herramientas`.

### Historial

- **0.4.0**: tramo nuevo, `lagos de covadonga`.
- **0.3.0**: tramo nuevo, `hazas llanas`. El mod admite varios tramos y los distingue al reanudar un rally guardado.
- **0.2.0**: decorado y suelo con textura. El juego vuelve a recolocar el coche al salirse, el menú ya no falla sin el DLC de Australia y funciona la presentación de la salida.
- **0.1.0**: primera versión, sin decorado.

## Compilación

Hace falta el SDK de .NET 8 y tener instalados el juego y BepInEx. Desde la carpeta del mod:

```
dotnet build -c Release -p:JuegoDir="C:\Program Files (x86)\Steam\steamapps\common\artofrally"
```

El resultado queda en `bin/Release/`. Copia su contenido en `BepInEx/plugins/`, en una carpeta con el nombre del mod.

Los mods se compilan contra las DLL de tu propia instalación (`artofrally_Data/Managed` y `BepInEx/core`). Esas DLL no se incluyen en el repositorio porque pertenecen al juego.
