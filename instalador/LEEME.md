# Instalador de los tramos de España

Hay dos, con el mismo comportamiento: el de Windows (`Motor.cs` y `Ventana.cs`) y el de Linux (`instalador-linux.sh`). Un cambio en cómo se instala hay que hacerlo en los dos.

Busca en las versiones de este repositorio la etiqueta `andalucia-vX.Y.Z` más alta y descarga su zip. No hay que volver a compilarlo ni a repartirlo cuando se actualiza el mod: basta con publicar una versión nueva.

## Publicar una versión del mod

1. Sube `<Version>` en `mods/Andalucia/Andalucia.csproj` y el número de `Plugin.cs`, y añade una línea al historial del README. De ahí salen las novedades que enseña el instalador.
2. Compila el mod y ejecuta `python instalador/empaquetar.py`.
3. Crea en GitHub una versión con la etiqueta `andalucia-vX.Y.Z`, el texto de `publicar/novedades.md` y tres archivos: `publicar/Andalucia-X.Y.Z.zip`, `Instalador-Tramos-de-Espana.exe` e `instalador-linux.sh`.

El instalador no tiene en cuenta los borradores ni las versiones marcadas como previas: sirven para probar.

## Compilar el instalador de Windows

```
dotnet build -c Release
```

Queda en `bin/Release`. Solo hace falta el `.exe`; funciona con el .NET que ya trae Windows 10 y 11.

## Qué garantiza

- Descarga y comprueba la huella SHA-256 de todo antes de tocar el juego. Sin huella publicada, esa versión no cuenta.
- Cambia la carpeta del mod de una vez. Si se corta, la siguiente vez recupera la que había.
- BepInEx va fijado a la 5.4.23.6, con la huella de su archivo oficial. Si ya está instalado, no lo toca.
